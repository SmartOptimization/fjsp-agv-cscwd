#!/usr/bin/env python3
"""v7 P0 audit: tight critical-path rule, SA walk, and old-vs-new search."""
from __future__ import annotations

import importlib.util
import json
import math
import random
import sys
import time
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.critical import critical_operations
from fjsp_agv.decoder import decode, use_agv_mode
from fjsp_agv.ga_v0 import random_chromosome
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
OUT = ROOT / "results/v7_diag"
EPS = 1e-9


def load_module(name: str, path: Path):
    # Load a sibling module under the fjsp_agv package so relative imports work.
    pkg = "fjsp_agv"
    full = f"{pkg}.{name}"
    spec = importlib.util.spec_from_file_location(full, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    mod.__package__ = pkg
    sys.modules[full] = mod
    spec.loader.exec_module(mod)
    return mod


def jaccard(a, b) -> float:
    A, B = set(a), set(b)
    if not A and not B:
        return 1.0
    return len(A & B) / len(A | B)


def tight_predecessors(sched):
    """Reference implementation of the reviewer rule, used as a witness."""
    from collections import defaultdict

    by_g = {e.global_index: e for e in sched.events}
    job_pred = {}
    by_job_op = {(e.job_id, e.op_index): e.global_index for e in sched.events}
    for e in sched.events:
        job_pred[e.global_index] = (
            None if e.op_index == 0 else by_job_op.get((e.job_id, e.op_index - 1))
        )
    mach = defaultdict(list)
    for e in sched.events:
        mach[e.machine_id].append(e)
    for mid in mach:
        mach[mid].sort(key=lambda x: (x.finish, x.start, x.global_index))
    mach_pred = {}
    for ops in mach.values():
        for i, e in enumerate(ops):
            mach_pred[e.global_index] = ops[i - 1].global_index if i > 0 else None
    agv = defaultdict(list)
    for e in sched.events:
        if e.agv_id is not None:
            agv[e.agv_id].append(e)
    for aid in agv:
        agv[aid].sort(key=lambda x: (x.transport_finish, x.seq_pos, x.global_index))
    agv_pred = {}
    for ops in agv.values():
        for i, e in enumerate(ops):
            agv_pred[e.global_index] = ops[i - 1].global_index if i > 0 else None

    def empty_arrival(e):
        ap = agv_pred.get(e.global_index)
        if ap is None:
            return float(e.empty_travel)
        return float(by_g[ap].transport_finish + e.empty_travel)

    seeds = [e for e in sched.events if abs(e.finish - sched.cmax) <= EPS]
    if not seeds:
        seeds = [max(sched.events, key=lambda e: e.finish)]
    crit = set()
    stack = [e.global_index for e in seeds]
    false_agv = 0
    transport_binds = 0
    while stack:
        g = stack.pop()
        if g in crit:
            continue
        crit.add(g)
        e = by_g[g]
        jp, mp, ap = job_pred.get(g), mach_pred.get(g), agv_pred.get(g)
        cands = []
        if mp is not None and abs(by_g[mp].finish - e.start) <= EPS:
            cands.append(mp)
        binds = e.agv_id is not None and e.loaded_travel > EPS and abs(e.transport_finish - e.start) <= EPS
        if binds:
            transport_binds += 1
            ea, rj = empty_arrival(e), float(e.job_ready)
            # v6-style false AGV pred: would have added ap whenever transport binds
            if ap is not None and ea + EPS < rj:
                false_agv += 1
            if ea > rj + EPS:
                if ap is not None:
                    cands.append(ap)
            elif ea + EPS < rj:
                if jp is not None:
                    cands.append(jp)
            else:
                if ap is not None:
                    cands.append(ap)
                if jp is not None:
                    cands.append(jp)
        else:
            if jp is not None and abs(by_g[jp].finish - e.start) <= EPS:
                cands.append(jp)
        for pred in cands:
            if pred not in crit:
                stack.append(pred)
    return set(crit), transport_binds, false_agv


def audit_critical(n_sched: int = 120) -> dict:
    old = load_module("crit_v6", ROOT / "docs/v7-notes/critical_v6.py")
    inst = load_nsga_instance(BILGE, "Jobset05", "Layout2")
    jac, dsize, false_agv_total, binds_total = [], [], 0, 0
    mismatches_ref = 0
    rng = random.Random(20261128)
    with use_agv_mode("dynamic"):
        for i in range(n_sched):
            chrom = random_chromosome(inst, random.Random(rng.randrange(1_000_000)))
            sched = decode(inst, chrom, validate=False, agv_mode="dynamic")
            new = set(critical_operations(sched).critical_globals)
            # old module expects the same Schedule type
            oldu = set(old.critical_operations(sched).critical_globals)
            ref, binds, false_agv = tight_predecessors(sched)
            jac.append(jaccard(new, oldu))
            dsize.append(len(oldu) - len(new))
            false_agv_total += false_agv
            binds_total += binds
            if new != ref:
                mismatches_ref += 1
    out = {
        "n_sched": n_sched,
        "instance": "Jobset05/Layout2",
        "mean_jaccard_vs_v6": round(sum(jac) / len(jac), 4),
        "mean_v6_minus_v7_size": round(sum(dsize) / len(dsize), 4),
        "schedules_with_false_agv_pred_under_v6_rule": int(false_agv_total),
        "transport_bind_events": int(binds_total),
        "new_vs_reference_mismatches": mismatches_ref,
        "min_jaccard": round(min(jac), 4),
        "max_size_delta": max(dsize),
    }
    return out


def audit_fig1() -> dict:
    inst = load_nsga_instance(BILGE, "Jobset05", "Layout2")
    # Official Fig. 1 chromosome from the v6/v5 witness
    # M = [2,4,4,3,3,1,3,3,3,2,2,2,2], job 5 ops are the last two? Job 5 has 2 ops.
    # Use the verified JSON if present.
    p = ROOT / "results/literature/fig1-dynamic-matrix.json"
    data = json.loads(p.read_text()) if p.exists() else None
    return {"fig1_matrix_file": str(p), "exists": p.exists(), "payload_keys": list(data) if data else []}


def audit_search(budget: int = 20000) -> dict:
    """Old (v6 modules) vs new TR-LNS on a few short runs."""
    import subprocess, tempfile, os, shutil

    cases = [
        ("Jobset01", "Layout1", 1),
        ("Jobset01", "Layout1", 42),
        ("Jobset05", "Layout2", 1),
        ("Jobset08", "Layout1", 11),
    ]
    rows = []
    # New code
    for js, lay, seed in cases:
        inst = load_nsga_instance(BILGE, js, lay)
        t0 = time.perf_counter()
        res = run_lns_v3(
            inst,
            LNS3Config(
                seed=seed,
                max_evaluations=budget,
                v2_budget=min(8000, budget),
                v1_budget=min(2000, budget),
                ga_warmstart=True,
                warm_pop=50,
                warm_gen=80,
                repair_mode="joint",
                agv_mode="dynamic",
                use_job_route=True,
                job_route_prob=0.30,
                diag={},
            ),
        )
        wall = time.perf_counter() - t0
        d = res  # no, diag is on config - need to pass and keep
        rows.append({
            "side": "v7",
            "jobset": js, "layout": lay, "seed": seed,
            "best": res.best_cmax, "evals": res.evaluations, "wall_s": round(wall, 3),
        })

    # Old code via isolated package
    v6src = Path("/tmp/v6pkg")
    if v6src.exists():
        shutil.rmtree(v6src)
    v6src.mkdir(parents=True)
    shutil.copytree(Path("/tmp/fjsp-agv-cscwd-git/src/fjsp_agv"), v6src / "fjsp_agv")
    script = v6src / "run_old.py"
    script.write_text(
        "import json,sys,time\n"
        "sys.path.insert(0, r'%s')\n"
        "from fjsp_agv.instance import load_nsga_instance\n"
        "from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3\n"
        "js,lay,seed,budget=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])\n"
        "inst=load_nsga_instance(%r, js, lay)\n"
        "t0=time.perf_counter()\n"
        "res=run_lns_v3(inst, LNS3Config(seed=seed,max_evaluations=budget,"
        "v2_budget=min(8000,budget),v1_budget=min(2000,budget),ga_warmstart=True,"
        "warm_pop=50,warm_gen=80,repair_mode='joint',agv_mode='dynamic',"
        "use_job_route=True,job_route_prob=0.30))\n"
        "print(json.dumps({'side':'v6','jobset':js,'layout':lay,'seed':seed,"
        "'best':res.best_cmax,'evals':res.evaluations,'wall_s':round(time.perf_counter()-t0,3)}))\n"
        % (v6src, str(BILGE))
    )
    for js, lay, seed in cases:
        out = subprocess.check_output(
            [sys.executable, str(script), js, lay, str(seed), str(budget)],
            cwd="/tmp",
            text=True,
        )
        rows.append(json.loads(out.strip().splitlines()[-1]))

    # Pairwise compare
    pairs = []
    for js, lay, seed in cases:
        a = next(r for r in rows if r["side"] == "v7" and r["jobset"] == js and r["layout"] == lay and r["seed"] == seed)
        b = next(r for r in rows if r["side"] == "v6" and r["jobset"] == js and r["layout"] == lay and r["seed"] == seed)
        pairs.append({
            "case": f"{js}/{lay}/s{seed}",
            "v6_best": b["best"], "v7_best": a["best"],
            "changed": abs(float(a["best"]) - float(b["best"])) > 1e-9 or int(a["evals"]) != int(b["evals"]),
        })
    return {"budget": budget, "rows": rows, "pairs": pairs, "any_changed": any(p["changed"] for p in pairs)}


def audit_sa_walk(budget: int = 15000) -> dict:
    inst = load_nsga_instance(BILGE, "Jobset05", "Layout2")
    diag = {}
    res = run_lns_v3(
        inst,
        LNS3Config(
            seed=1,
            max_evaluations=budget,
            v2_budget=min(5000, budget),
            v1_budget=min(1500, budget),
            ga_warmstart=True,
            warm_pop=50,
            warm_gen=40,
            repair_mode="joint",
            agv_mode="dynamic",
            use_job_route=True,
            job_route_prob=0.30,
            diag=diag,
        ),
    )
    return {
        "best": res.best_cmax,
        "evals": res.evaluations,
        "diag": {k: diag.get(k) for k in (
            "n_accept", "n_sa_worse_accept", "n_sa_worse_dropped",
            "n_sa_worse_kept", "n_sa_worse_walked", "n_accept_improve_parent", "n_reject",
        )},
        "note": "n_sa_worse_walked counts worse accepts that became the next current parent even if evicted from the elite pool.",
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    report = {"critical": audit_critical(), "fig1": audit_fig1()}
    print(json.dumps(report["critical"], indent=2), flush=True)
    print("running SA walk...", flush=True)
    report["sa_walk"] = audit_sa_walk()
    print(json.dumps(report["sa_walk"], indent=2), flush=True)
    print("running old-vs-new short search...", flush=True)
    report["search"] = audit_search()
    print(json.dumps(report["search"], indent=2), flush=True)
    (OUT / "p0-audit.json").write_text(json.dumps(report, indent=2))
    print("wrote", OUT / "p0-audit.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
