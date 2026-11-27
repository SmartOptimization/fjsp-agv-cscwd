#!/usr/bin/env python3
"""Replay published machine/AGV sequences from Meng et al.'s GitHub docx
on our Jobset+Layout files, using earliest-start evaluation under the same
travel/depot/no-transport-when-already-at-machine assumptions as our decoder.

This does not use a chromosome: it respects the published machine orders and
AGV orders as disjunctive constraints.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.instance import load_jobset_layout  # noqa: E402

EX_MAP = {
    # EXjl = Jobset 0j + Layout l
    "EX72": ("Jobset07", "Layout2"),
    "EX84": ("Jobset08", "Layout4"),
}

PAIR = re.compile(r"\(\s*(\d+)\s+(\d+)\s*\)")


def parse_solution(text: str):
    name_m = re.search(r"^([A-Za-z][A-Za-z0-9]*)\s*:", text, re.M)
    ms_m = re.search(r"Makespan:([0-9.]+)", text)
    machine_order: dict[int, list[tuple[int, int]]] = {}
    agv_order: dict[int, list[tuple[int, int]]] = {}
    section = None
    section_id = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.match(r"machine:\s*(\d+)", line, re.I)
        if m:
            section, section_id = "machine", int(m.group(1))
            machine_order.setdefault(section_id, [])
            # remaining pairs on same line
            for j, o in PAIR.findall(line):
                machine_order[section_id].append((int(j), int(o)))
            continue
        a = re.match(r"AGV\s*(\d+)\s*:", line, re.I)
        if a:
            section, section_id = "agv", int(a.group(1))
            agv_order.setdefault(section_id, [])
            for j, o in PAIR.findall(line):
                agv_order[section_id].append((int(j), int(o)))
            continue
        if section == "machine" and section_id is not None:
            for j, o in PAIR.findall(line):
                machine_order[section_id].append((int(j), int(o)))
        elif section == "agv" and section_id is not None:
            for j, o in PAIR.findall(line):
                agv_order[section_id].append((int(j), int(o)))
    return {
        "name": name_m.group(1) if name_m else None,
        "claimed": float(ms_m.group(1)) if ms_m else None,
        "machine_order": machine_order,
        "agv_order": agv_order,
    }


def replay(inst, sol, eps=1e-9):
    """Earliest-start evaluation with published machine and AGV sequences."""
    # machine assignment: (job, op_index_1based) -> machine
    mach = {}
    for mid, seq in sol["machine_order"].items():
        for job, op1 in seq:
            key = (job, op1)
            if key in mach:
                raise ValueError(f"duplicate machine assignment for {key}")
            mach[key] = mid

    expected = {(op.job_id, op.op_index + 1) for op in inst.operations}
    if set(mach) != expected:
        missing = expected - set(mach)
        extra = set(mach) - expected
        raise ValueError(f"machine map mismatch missing={missing} extra={extra}")

    # AGV assignment for transported tasks
    agv = {}
    for aid, seq in sol["agv_order"].items():
        for job, op1 in seq:
            key = (job, op1)
            if key in agv:
                raise ValueError(f"duplicate AGV assignment for {key}")
            agv[key] = aid

    # Validate no-transport ops are exactly those already at previous machine/depot
    notes = []
    for op in inst.operations:
        key = (op.job_id, op.op_index + 1)
        mid = mach[key]
        if op.op_index == 0:
            prev_loc = 0  # depot
        else:
            prev = (op.job_id, op.op_index)  # 1-based previous
            prev_loc = mach[prev]
        need = prev_loc != mid
        has = key in agv
        if need and not has:
            notes.append(f"NEED_AGV_MISSING {key} from={prev_loc} to={mid}")
        if (not need) and has:
            notes.append(f"UNEXPECTED_AGV {key} already at {mid}")

    # Disjunctive predecessors
    job_pred = {}
    for job in inst.jobs:
        prev = None
        for op in job.operations:
            key = (op.job_id, op.op_index + 1)
            job_pred[key] = prev
            prev = key

    mach_pred = {}
    for mid, seq in sol["machine_order"].items():
        prev = None
        for key in seq:
            mach_pred[key] = prev
            prev = key

    agv_pred = {}
    for aid, seq in sol["agv_order"].items():
        prev = None
        for key in seq:
            agv_pred[key] = prev
            prev = key

    # Event times
    start = {}
    finish = {}
    delivery = {}
    pickup = {}
    empty_t = {}
    loaded_t = {}
    from_loc = {}
    to_loc = {}
    remaining = set(expected)
    guard = 0
    max_iter = len(expected) * 5 + 10
    while remaining:
        guard += 1
        if guard > max_iter:
            raise RuntimeError(f"deadlock, remaining={sorted(remaining)}")
        progress = False
        for key in list(remaining):
            jp = job_pred[key]
            mp = mach_pred[key]
            if jp is not None and jp not in finish:
                continue
            if mp is not None and mp not in finish:
                continue
            job_id, op1 = key
            op = inst.op_of_job(job_id, op1 - 1)
            mid = mach[key]
            proc = op.processing_time(mid)
            job_ready = 0.0 if jp is None else finish[jp]
            machine_ready = 0.0 if mp is None else finish[mp]
            if jp is None:
                sloc = 0
            else:
                sloc = mach[jp]
            eloc = mid
            need = sloc != eloc
            tf = job_ready
            et = 0.0
            lt = 0.0
            pk = job_ready
            if need:
                if key not in agv:
                    continue  # should already be flagged
                ap = agv_pred.get(key)
                # Previous AGV drop location / time: depot at 0 if first
                if ap is None:
                    agv_free, agv_loc = 0.0, 0
                else:
                    if ap not in delivery:
                        continue
                    agv_free, agv_loc = delivery[ap], to_loc[ap]
                et = inst.layout.time(agv_loc, sloc)
                lt = inst.layout.time(sloc, eloc)
                arrive = agv_free + et
                pk = max(arrive, job_ready)
                tf = pk + lt
            st = max(job_ready, machine_ready, tf)
            fn = st + proc
            start[key] = st
            finish[key] = fn
            delivery[key] = tf
            pickup[key] = pk
            empty_t[key] = et
            loaded_t[key] = lt
            from_loc[key] = sloc
            to_loc[key] = eloc
            remaining.remove(key)
            progress = True
        if not progress:
            raise RuntimeError(f"no progress, remaining={sorted(remaining)}")

    cmax = max(finish.values()) if finish else 0.0
    return {
        "cmax": cmax,
        "start": start,
        "finish": finish,
        "notes": notes,
        "n_ops": len(expected),
        "n_transport": sum(1 for k in expected if from_loc[k] != to_loc[k]),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--solutions", type=Path, default=ROOT / "docs/literature/meng-github-solutions")
    ap.add_argument("--data", type=Path, default=ROOT / "data/instances/Bilge")
    args = ap.parse_args()
    rows = []
    for ex, (jobset, layout) in EX_MAP.items():
        path = args.solutions / f"{ex}.txt"
        sol = parse_solution(path.read_text())
        inst = load_jobset_layout(args.data / f"{jobset}.txt", args.data / f"{layout}.txt", name=ex)
        ev = replay(inst, sol)
        ok_notes = [n for n in ev["notes"] if n.startswith("NEED") or n.startswith("UNEXP")]
        match = abs(ev["cmax"] - sol["claimed"]) < 1e-6
        rows.append((ex, jobset, layout, inst.n_ops, sol["claimed"], ev["cmax"], match, ok_notes, ev["n_transport"]))
        print(f"{ex} {jobset}+{layout} n_ops={inst.n_ops} claimed={sol['claimed']} replay={ev['cmax']} match={match} transport={ev['n_transport']}")
        for n in ev["notes"]:
            print("  ", n)
        if not match:
            # print last finishing ops
            fin = sorted(ev["finish"].items(), key=lambda x: -x[1])[:8]
            print("  latest finishes:", fin)
    return 0 if all(r[6] and not r[7] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
