#!/usr/bin/env python3
"""CP-SAT exact / dual bounds for Bilge Jobset01; Mk01 LB tighten.

Travel-aware FJSP-AGV matching our decoder:
  depot start; empty then loaded; skip transport if same location;
  machine no-overlap; AGV circuit over active transports.

Not Han official.
"""
from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from ortools.sat.python import cp_model

from fjsp_agv.instance import load_nsga_instance

BILGE = ROOT / "data/instances/Bilge"
BRAND = ROOT / "data/instances/Brandimarte"
HEUR_J01 = 70.0
HEUR_MK01 = 165.5


def travel(inst, a, b):
    return float(inst.layout.time(a, b))


def solve_cpsat(inst, time_limit_s=180.0, cmax_ub=None, workers=8):
    """Full CP-SAT. Returns dict with status/obj/lb/wall/optimal."""
    model = cp_model.CpModel()

    def S(x):
        return int(round(float(x)))

    n_ops = inst.n_ops
    n_m = inst.n_machines
    n_a = inst.n_agvs
    locs = inst.layout.n_locations
    sum_p = sum(max(o.processing_time for o in op.options) for op in inst.operations)
    max_tr = max(S(travel(inst, i, j)) for i in range(locs) for j in range(locs))
    horizon = S(sum_p) + n_ops * 2 * max_tr + 500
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
        # op i -> op j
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
        # depot -> op
        for j in range(n_ops):
            lit = model.NewBoolVar(f"arc{a}_d_{j}")
            model.AddImplication(lit, agv_pres[j, a])
            model.AddImplication(lit, need_tr[j])
            ed = model.NewIntVar(0, max_tr, f"edd{a}_{j}")
            eidx = model.NewIntVar(0, locs * locs - 1, f"eidd{a}_{j}")
            model.Add(eidx == from_loc[j])  # 0*locs + from
            model.AddElement(eidx, travel_flat, ed)
            model.Add(empty_arr[j] >= ed).OnlyEnforceIf(lit)
            arcs.append((0, j + 1, lit))
        # op -> depot
        for i in range(n_ops):
            lit = model.NewBoolVar(f"arc{a}_{i}_d")
            model.AddImplication(lit, agv_pres[i, a])
            model.AddImplication(lit, need_tr[i])
            arcs.append((i + 1, 0, lit))
        # self-loops for inactive ops
        for g in range(n_ops):
            self_lit = model.NewBoolVar(f"self{a}_{g}")
            active = model.NewBoolVar(f"act{a}_{g}")
            model.AddBoolAnd([agv_pres[g, a], need_tr[g]]).OnlyEnforceIf(active)
            model.AddBoolOr(
                [agv_pres[g, a].Not(), need_tr[g].Not(), active]
            )
            model.AddImplication(active, self_lit.Not())
            model.AddImplication(active.Not(), self_lit)
            arcs.append((g + 1, g + 1, self_lit))
        # depot self-loop (AGV unused or returns)
        arcs.append((0, 0, model.NewBoolVar(f"depself{a}")))
        model.AddCircuit(arcs)

    cmax = model.NewIntVar(0, horizon, "cmax")
    for g in range(n_ops):
        model.Add(cmax >= end[g])
    if cmax_ub is not None:
        model.Add(cmax <= S(cmax_ub))
        # feasibility / prove mode — still minimize for dual info
    model.Minimize(cmax)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit_s)
    solver.parameters.num_search_workers = int(workers)
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0
    return {
        "status": solver.StatusName(status),
        "obj": (
            float(solver.ObjectiveValue())
            if status in (cp_model.OPTIMAL, cp_model.FEASIBLE)
            else None
        ),
        "lb": float(solver.BestObjectiveBound()),
        "wall_s": wall,
        "optimal": status == cp_model.OPTIMAL,
        "infeasible": status == cp_model.INFEASIBLE,
    }


def tighten_mk01_lb(inst):
    job_best = 0.0
    for job in inst.jobs:
        ops = job.operations
        dp = {
            m: inst.layout.time(0, m) + ops[0].processing_time(m)
            for m in ops[0].machines()
        }
        for op in ops[1:]:
            ndp = {}
            for m2 in op.machines():
                ndp[m2] = min(
                    c1 + inst.layout.time(m1, m2) + op.processing_time(m2)
                    for m1, c1 in dp.items()
                )
            dp = ndp
        job_best = max(job_best, min(dp.values()))

    load = {m: 0.0 for m in range(1, inst.n_machines + 1)}
    for op in inst.operations:
        m_star = min(op.options, key=lambda o: o.processing_time)
        load[m_star.machine_id] += m_star.processing_time
    mach_lb = max(load.values()) if load else 0.0

    sum_min_p = sum(min(o.processing_time for o in op.options) for op in inst.operations)
    pack = sum_min_p / inst.n_machines

    total_tr = 0.0
    for job in inst.jobs:
        ops = job.operations
        total_tr += min(inst.layout.time(0, m) for m in ops[0].machines())
        for i in range(len(ops) - 1):
            a, b = ops[i], ops[i + 1]
            total_tr += min(
                inst.layout.time(oa.machine_id, ob.machine_id)
                for oa in a.options
                for ob in b.options
            )
    agv_lb = total_tr / inst.n_agvs
    best = max(inst.max_min_processing(), job_best, mach_lb, pack, agv_lb)
    return {
        "proc_only": inst.max_min_processing(),
        "job_path": job_best,
        "mach_load": mach_lb,
        "pack": pack,
        "agv_work": agv_lb,
        "best_lb": best,
        "gap_to_heur": HEUR_MK01 - best,
    }


def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    j01 = load_nsga_instance(BILGE, "Jobset01", "Layout1")
    print(
        f"Jobset01: jobs={j01.n_jobs} m={j01.n_machines} agv={j01.n_agvs} ops={j01.n_ops}",
        flush=True,
    )

    print("CP-SAT hint<=70 (120s)...", flush=True)
    r70 = solve_cpsat(j01, time_limit_s=120.0, cmax_ub=70)
    print(r70, flush=True)

    print("CP-SAT hint<=69 (120s)...", flush=True)
    r69 = solve_cpsat(j01, time_limit_s=120.0, cmax_ub=69)
    print(r69, flush=True)

    print("CP-SAT free minimize (180s)...", flush=True)
    rfree = solve_cpsat(j01, time_limit_s=180.0, cmax_ub=None)
    print(rfree, flush=True)

    mk = load_nsga_instance(BRAND, "Mk01", "Layout")
    mk_lb = tighten_mk01_lb(mk)
    print("Mk01 LB:", mk_lb, flush=True)

    opt_cert = False
    claim = "unresolved"
    if r69.get("infeasible") and (r70.get("obj") == 70 or rfree.get("obj") == 70):
        opt_cert = True
        claim = "OPTIMAL Cmax*=70: Cmax<=69 INFEASIBLE and 70 feasible"
    elif r70.get("optimal") and r70.get("obj") == 70:
        opt_cert = True
        claim = "OPTIMAL Cmax*=70 (hint model OPTIMAL)"
    elif rfree.get("optimal"):
        opt_cert = True
        claim = f"OPTIMAL free obj={rfree.get('obj')}"
    elif rfree.get("lb") is not None and rfree["lb"] >= HEUR_J01 - 1e-9:
        claim = f"LB={rfree['lb']} >= UB={HEUR_J01}"
        if abs(rfree["lb"] - HEUR_J01) < 1e-9:
            opt_cert = True
            claim = "OPTIMAL by bound LB==70==UB"

    md = ROOT / "results" / "fjsp-agv-exact-bilge-v0.md"
    lines = [
        "# Exact / dual bounds — Bilge Jobset01 + Mk01 LB",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `scripts/fjsp_agv_exact_bilge_v0.py`",
        "- Solver: OR-Tools CP-SAT (circuit AGV + optional machine intervals).",
        f"- Heuristic UB: Jobset01 **{HEUR_J01:g}**, Mk01 **{HEUR_MK01:g}**",
        "",
        "## Jobset01 Layout1",
        "",
        f"- **Claim:** {claim}",
        f"- **Optimality certificate:** `{opt_cert}`",
        "",
        "| run | status | obj | LB | wall(s) |",
        "|---|---|---:|---:|---:|",
        f"| Cmax≤70 | {r70['status']} | {r70['obj']} | {r70['lb']} | {r70['wall_s']:.2f} |",
        f"| Cmax≤69 | {r69['status']} | {r69['obj']} | {r69['lb']} | {r69['wall_s']:.2f} |",
        f"| free min | {rfree['status']} | {rfree['obj']} | {rfree['lb']} | {rfree['wall_s']:.2f} |",
        "",
        "## Mk01 constructive LB tighten",
        "",
        f"| component | value |",
        f"|---|---:|",
        f"| proc_only | {mk_lb['proc_only']:g} |",
        f"| job_path (DP+min travel) | {mk_lb['job_path']:g} |",
        f"| mach_load | {mk_lb['mach_load']:g} |",
        f"| pack | {mk_lb['pack']:g} |",
        f"| agv_work | {mk_lb['agv_work']:g} |",
        f"| **best_lb** | **{mk_lb['best_lb']:g}** |",
        f"| gap to 165.5 | {mk_lb['gap_to_heur']:g} |",
        "",
        "## Notes",
        "",
        "- Certificate requires OPTIMAL status or ≤69 INFEASIBLE with feasible 70.",
        "- Model semantics intended to match `decoder.py` (empty+loaded, depot, skip).",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
