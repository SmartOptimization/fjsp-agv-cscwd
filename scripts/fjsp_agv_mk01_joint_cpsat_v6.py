#!/usr/bin/env python3
"""Mk01 joint AGV–machine CP-SAT (v6) with SCALE=2 Brandimarte halves.

Prior `_mk01_cpsat_strong` reused Bilge int(round) scaling and lost 0.5 travel
ticks — invalid for Mk01. This script:
  * scales all times ×2 (preserves halves)
  * optional solution hints from elite 165.5 chrom
  * free minimize then optional prove/search under UB < 165.5
  * versions artifacts; does not overwrite teammate logs

Not Han official. Do not thrash metaheuristics if this fails.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from ortools.sat.python import cp_model

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.instance import load_nsga_instance

BRAND = ROOT / "data/instances/Brandimarte"
HEUR_UB = 165.5
SCALE = 2
ELITE_PATH = ROOT / "results/_mk01_elite1655_chrom.json"
OUT_JSON = ROOT / "results/fjsp-agv-mk01-joint-cpsat-v6.json"
OUT_MD = ROOT / "results/fjsp-agv-mk01-joint-cpsat-v6.md"
LOG = ROOT / "results/_mk01_joint_cpsat_v6.log"


def S(x: float) -> int:
    return int(round(float(x) * SCALE))


def U(x) -> float:
    """Unscale CP objective/bound back to real time."""
    if x is None:
        return None
    return float(x) / SCALE


def travel(inst, a, b) -> float:
    return float(inst.layout.time(a, b))


def load_elite(inst):
    if not ELITE_PATH.exists():
        return None, None
    raw = json.loads(ELITE_PATH.read_text(encoding="utf-8"))
    chrom = Chromosome(
        tuple(raw["op_sequence"]),
        tuple(raw["machine_assign"]),
        tuple(raw["agv_assign"]),
    )
    sched = decode(inst, chrom, validate=True)
    return chrom, sched


def seq_pos_to_global(inst, chrom: Chromosome) -> list[int]:
    """Map sequence position → global_index (same as decoder)."""
    counts = {j.job_id: 0 for j in inst.jobs}
    out = []
    for job_id in chrom.op_sequence:
        op_idx = counts[job_id]
        counts[job_id] += 1
        g = inst.jobs[job_id - 1].operations[op_idx].global_index
        out.append(g)
    return out


def build_model(inst, cmax_ub_real=None):
    model = cp_model.CpModel()
    n_ops = inst.n_ops
    n_m = inst.n_machines
    n_a = inst.n_agvs
    locs = inst.layout.n_locations
    sum_p = sum(max(o.processing_time for o in op.options) for op in inst.operations)
    max_tr = max(S(travel(inst, i, j)) for i in range(locs) for j in range(locs))
    # Generous horizon in scaled units (heuristic ~165.5 → leave headroom)
    horizon = S(sum_p) + n_ops * 2 * max_tr + S(500)
    travel_flat = [S(travel(inst, i, j)) for i in range(locs) for j in range(locs)]

    presence = {}
    start, end = {}, {}
    proc_iv = {}
    mach = {}
    for op in inst.operations:
        g = op.global_index
        start[g] = model.NewIntVar(0, horizon, f"s{g}")
        end[g] = model.NewIntVar(0, horizon, f"e{g}")
        mvar = model.NewIntVarFromDomain(
            cp_model.Domain.FromValues(op.machines()), f"m{g}"
        )
        mach[g] = mvar
        alts = []
        for opt in op.options:
            m = opt.machine_id
            pr = model.NewBoolVar(f"pm{g}_{m}")
            presence[g, m] = pr
            alts.append(pr)
            model.Add(mvar == m).OnlyEnforceIf(pr)
            p = S(opt.processing_time)
            model.Add(end[g] == start[g] + p).OnlyEnforceIf(pr)
            proc_iv[g, m] = model.NewOptionalIntervalVar(
                start[g], p, end[g], pr, f"piv{g}_{m}"
            )
        model.AddExactlyOne(alts)

    for m in range(1, n_m + 1):
        ivs = [proc_iv[g, m] for g in range(n_ops) if (g, m) in proc_iv]
        if ivs:
            model.AddNoOverlap(ivs)

    prev_g = {}
    for job in inst.jobs:
        ops = job.operations
        for i, op in enumerate(ops):
            g = op.global_index
            if i == 0:
                prev_g[g] = None
            else:
                prev_g[g] = ops[i - 1].global_index
                model.Add(start[g] >= end[ops[i - 1].global_index])

    from_loc = {
        g: (model.NewConstant(0) if prev_g[g] is None else mach[prev_g[g]])
        for g in range(n_ops)
    }
    to_loc = mach

    need_tr = {}
    for g in range(n_ops):
        nt = model.NewBoolVar(f"nt{g}")
        need_tr[g] = nt
        model.Add(from_loc[g] != to_loc[g]).OnlyEnforceIf(nt)
        model.Add(from_loc[g] == to_loc[g]).OnlyEnforceIf(nt.Not())

    loaded_dur = {}
    for g in range(n_ops):
        ld = model.NewIntVar(0, max_tr, f"ld{g}")
        loaded_dur[g] = ld
        idx = model.NewIntVar(0, locs * locs - 1, f"lidx{g}")
        model.Add(idx == from_loc[g] * locs + to_loc[g])
        model.AddElement(idx, travel_flat, ld)

    agv_pres = {}
    for g in range(n_ops):
        alts = []
        for a in range(1, n_a + 1):
            pr = model.NewBoolVar(f"ap{g}_{a}")
            agv_pres[g, a] = pr
            alts.append(pr)
        model.AddExactlyOne(alts)

    pickup, drop, empty_arr = {}, {}, {}
    for g in range(n_ops):
        pickup[g] = model.NewIntVar(0, horizon, f"pu{g}")
        drop[g] = model.NewIntVar(0, horizon, f"dr{g}")
        empty_arr[g] = model.NewIntVar(0, horizon, f"ea{g}")
        job_ready = (
            end[prev_g[g]] if prev_g[g] is not None else model.NewConstant(0)
        )
        model.Add(drop[g] == job_ready).OnlyEnforceIf(need_tr[g].Not())
        model.Add(pickup[g] == job_ready).OnlyEnforceIf(need_tr[g].Not())
        model.Add(empty_arr[g] == 0).OnlyEnforceIf(need_tr[g].Not())
        model.Add(pickup[g] >= empty_arr[g]).OnlyEnforceIf(need_tr[g])
        model.Add(pickup[g] >= job_ready).OnlyEnforceIf(need_tr[g])
        model.Add(drop[g] == pickup[g] + loaded_dur[g]).OnlyEnforceIf(need_tr[g])
        model.Add(start[g] >= drop[g])
        model.Add(start[g] >= job_ready)

    for a in range(1, n_a + 1):
        arcs = []
        for i in range(n_ops):
            for j in range(n_ops):
                if i == j:
                    continue
                lit = model.NewBoolVar(f"arc{a}_{i}_{j}")
                model.AddImplication(lit, agv_pres[i, a])
                model.AddImplication(lit, agv_pres[j, a])
                model.AddImplication(lit, need_tr[i])
                model.AddImplication(lit, need_tr[j])
                ed = model.NewIntVar(0, max_tr, f"ed{a}_{i}_{j}")
                eidx = model.NewIntVar(0, locs * locs - 1, f"eidx{a}_{i}_{j}")
                model.Add(eidx == to_loc[i] * locs + from_loc[j])
                model.AddElement(eidx, travel_flat, ed)
                model.Add(empty_arr[j] >= drop[i] + ed).OnlyEnforceIf(lit)
                arcs.append((i + 1, j + 1, lit))
        for j in range(n_ops):
            lit = model.NewBoolVar(f"arc{a}_d_{j}")
            model.AddImplication(lit, agv_pres[j, a])
            model.AddImplication(lit, need_tr[j])
            ed = model.NewIntVar(0, max_tr, f"edd{a}_{j}")
            eidx = model.NewIntVar(0, locs * locs - 1, f"eidd{a}_{j}")
            model.Add(eidx == from_loc[j])
            model.AddElement(eidx, travel_flat, ed)
            model.Add(empty_arr[j] >= ed).OnlyEnforceIf(lit)
            arcs.append((0, j + 1, lit))
        for i in range(n_ops):
            lit = model.NewBoolVar(f"arc{a}_{i}_d")
            model.AddImplication(lit, agv_pres[i, a])
            model.AddImplication(lit, need_tr[i])
            arcs.append((i + 1, 0, lit))
        for g in range(n_ops):
            self_lit = model.NewBoolVar(f"self{a}_{g}")
            active = model.NewBoolVar(f"act{a}_{g}")
            model.AddBoolAnd([agv_pres[g, a], need_tr[g]]).OnlyEnforceIf(active)
            model.AddBoolOr([agv_pres[g, a].Not(), need_tr[g].Not(), active])
            model.AddImplication(active, self_lit.Not())
            model.AddImplication(active.Not(), self_lit)
            arcs.append((g + 1, g + 1, self_lit))
        arcs.append((0, 0, model.NewBoolVar(f"depself{a}")))
        model.AddCircuit(arcs)

    cmax = model.NewIntVar(0, horizon, "cmax")
    for g in range(n_ops):
        model.Add(cmax >= end[g])
    if cmax_ub_real is not None:
        model.Add(cmax <= S(cmax_ub_real))
    model.Minimize(cmax)

    vars_pack = {
        "start": start,
        "end": end,
        "mach": mach,
        "presence": presence,
        "agv_pres": agv_pres,
        "need_tr": need_tr,
        "pickup": pickup,
        "drop": drop,
        "empty_arr": empty_arr,
        "cmax": cmax,
        "horizon": horizon,
    }
    return model, vars_pack


def add_hints(model, vars_pack, inst, chrom: Chromosome, sched):
    """Partial hints: machines, AGVs, start/end from decoded elite."""
    start = vars_pack["start"]
    end = vars_pack["end"]
    presence = vars_pack["presence"]
    agv_pres = vars_pack["agv_pres"]
    cmax = vars_pack["cmax"]

    # machines by global_index
    for g, m in enumerate(chrom.machine_assign):
        if (g, m) in presence:
            model.AddHint(presence[g, m], 1)

    # AGV by sequence position → global
    g_of_pos = seq_pos_to_global(inst, chrom)
    for pos, a in enumerate(chrom.agv_assign):
        g = g_of_pos[pos]
        if (g, a) in agv_pres:
            model.AddHint(agv_pres[g, a], 1)

    for ev in sched.events:
        g = ev.global_index
        model.AddHint(start[g], S(ev.start))
        model.AddHint(end[g], S(ev.finish))

    model.AddHint(cmax, S(sched.cmax))


def solve(inst, time_limit_s, cmax_ub_real=None, workers=2, hint=None, label=""):
    model, vp = build_model(inst, cmax_ub_real=cmax_ub_real)
    if hint is not None:
        chrom, sched = hint
        add_hints(model, vp, inst, chrom, sched)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit_s)
    solver.parameters.num_search_workers = int(workers)
    # Prefer feasible improvements when hinted
    solver.parameters.relative_gap_limit = 0.0

    print(
        f"{label} build_ok horizon={vp['horizon']} ub={cmax_ub_real} "
        f"t={time_limit_s}s workers={workers} hint={hint is not None}",
        flush=True,
    )
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0
    st = solver.StatusName(status)
    obj_s = (
        float(solver.ObjectiveValue())
        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE)
        else None
    )
    lb_s = float(solver.BestObjectiveBound())
    out = {
        "label": label,
        "status": st,
        "obj_scaled": obj_s,
        "lb_scaled": lb_s,
        "obj": U(obj_s),
        "lb": U(lb_s),
        "wall_s": wall,
        "optimal": status == cp_model.OPTIMAL,
        "infeasible": status == cp_model.INFEASIBLE,
        "cmax_ub_real": cmax_ub_real,
        "time_limit_s": time_limit_s,
        "workers": workers,
        "hinted": hint is not None,
        "scale": SCALE,
    }
    print(
        f"{label} → {st} obj={out['obj']} lb={out['lb']} wall={wall:.1f}s",
        flush=True,
    )
    return out


def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(BRAND, "Mk01", "Layout")
    print(
        f"Mk01 joint CP-SAT v6 SCALE={SCALE} n_ops={inst.n_ops} "
        f"n_m={inst.n_machines} n_agv={inst.n_agvs} locs={inst.layout.n_locations}",
        flush=True,
    )
    print(f"started {now}", flush=True)

    chrom, sched = load_elite(inst)
    hint = None
    elite_c = None
    if chrom is not None:
        elite_c = float(sched.cmax)
        print(f"elite chrom cmax={elite_c}", flush=True)
        if abs(elite_c - HEUR_UB) < 1e-6:
            hint = (chrom, sched)
        else:
            print(f"WARN elite {elite_c} != {HEUR_UB}; still hinting", flush=True)
            hint = (chrom, sched)
    else:
        print("no elite chrom; free solve without hints", flush=True)

    # Phase A: free minimize with hints (serious budget)
    FREE_T = 2700.0
    r_free = solve(
        inst,
        time_limit_s=FREE_T,
        cmax_ub_real=None,
        workers=2,
        hint=hint,
        label="FREE",
    )

    # Phase B: search strictly below heuristic (165.0) if free did not beat it
    r_beat = None
    beat_ub = HEUR_UB - 0.5  # 165.0 with SCALE=2 → 330
    if r_free.get("obj") is None or r_free["obj"] > beat_ub + 1e-9:
        r_beat = solve(
            inst,
            time_limit_s=900.0,
            cmax_ub_real=beat_ub,
            workers=2,
            hint=hint,
            label="BEAT165",
        )

    best_ub = None
    for r in (r_free, r_beat):
        if r and r.get("obj") is not None:
            best_ub = r["obj"] if best_ub is None else min(best_ub, r["obj"])
    # Prefer heuristic if CP never found feasible better/equal
    report_ub = best_ub if best_ub is not None else None
    # Best LB across runs
    best_lb = None
    for r in (r_free, r_beat):
        if r and r.get("lb") is not None:
            best_lb = r["lb"] if best_lb is None else max(best_lb, r["lb"])

    beat_heur = report_ub is not None and report_ub + 1e-9 < HEUR_UB
    freeze_limitations = not beat_heur

    payload = {
        "generated": now,
        "script": "scripts/fjsp_agv_mk01_joint_cpsat_v6.py",
        "scale": SCALE,
        "heur_ub": HEUR_UB,
        "elite_cmax": elite_c,
        "free": r_free,
        "beat165": r_beat,
        "best_ub": report_ub,
        "best_lb": best_lb,
        "beat_heur_1655": beat_heur,
        "freeze_limitations": freeze_limitations,
        "prior_wrong_model_note": (
            "results/_mk01_cpsat_strong.log used int(round) without SCALE=2; "
            "half travel ticks corrupted — superseded by this v6 run."
        ),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "# Mk01 joint AGV–machine CP-SAT v6 (SCALE=2)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `scripts/fjsp_agv_mk01_joint_cpsat_v6.py`",
        f"- SCALE={SCALE} (Brandimarte half-integer travel preserved)",
        f"- Heuristic plateau: **{HEUR_UB:g}**; elite hint cmax={elite_c}",
        "",
        "## Results",
        "",
        "| phase | status | UB (real) | LB (real) | wall(s) | hinted |",
        "|---|---|---:|---:|---:|:---:|",
        (
            f"| FREE {FREE_T:g}s | {r_free['status']} | {r_free['obj']} | "
            f"{r_free['lb']} | {r_free['wall_s']:.1f} | {r_free['hinted']} |"
        ),
    ]
    if r_beat:
        lines.append(
            f"| BEAT≤{beat_ub:g} 1200s | {r_beat['status']} | {r_beat['obj']} | "
            f"{r_beat['lb']} | {r_beat['wall_s']:.1f} | {r_beat['hinted']} |"
        )
    lines += [
        "",
        f"- **Best UB:** {report_ub}",
        f"- **Best LB:** {best_lb}",
        f"- **Beat 165.5?** `{beat_heur}`",
        f"- **Freeze Limitations / stop thrashing?** `{freeze_limitations}`",
        "",
        "## Honesty",
        "",
        "- Joint circuit AGV + optional machine intervals; semantics aim to match `decoder.py`.",
        "- Supersedes invalid unscaled `_mk01_cpsat_strong` (188 @1800s).",
        "- If still stuck above/at 165.5 with weak LB: do not thrash LNS/v5 again; keep paper Limitations honest.",
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_JSON} and {OUT_MD}", flush=True)
    print(
        f"SUMMARY ub={report_ub} lb={best_lb} beat={beat_heur} freeze={freeze_limitations}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
