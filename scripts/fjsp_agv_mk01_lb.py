#!/usr/bin/env python3
"""Mk01 lower bounds: constructive + optional CP-SAT relaxation (OR-Tools)."""

from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.instance import load_nsga_instance

BRAND = ROOT / "data/instances/Brandimarte"
BEST_KNOWN = 165.5


def job_path_lb(inst) -> float:
    """Per-job: sum min processing + min loaded travel between consecutive ops (+ depot→first)."""
    best = 0.0
    details = []
    for job in inst.jobs:
        ops = job.operations
        # depot -> first machine
        first = ops[0]
        t0 = min(inst.layout.time(0, m) + first.processing_time(m) for m in first.machines())
        # also track ending machine choices via DP
        # state: min cost to finish op i ending on machine m
        dp = {}
        for m in first.machines():
            dp[m] = inst.layout.time(0, m) + first.processing_time(m)
        for op in ops[1:]:
            ndp = {}
            for m2 in op.machines():
                best_m = 1e18
                for m1, c1 in dp.items():
                    best_m = min(best_m, c1 + inst.layout.time(m1, m2) + op.processing_time(m2))
                ndp[m2] = best_m
            dp = ndp
        job_lb = min(dp.values())
        details.append((job.job_id, job_lb))
        best = max(best, job_lb)
    return best, details


def machine_load_lb(inst) -> float:
    """Assign each op to its min-time machine; LB = max machine load (proc only)."""
    load = {m: 0.0 for m in range(1, inst.n_machines + 1)}
    for op in inst.operations:
        m_star = min(op.options, key=lambda o: o.processing_time)
        load[m_star.machine_id] += m_star.processing_time
    return max(load.values()), load


def processing_only_lb(inst) -> float:
    return inst.max_min_processing()


def cpsat_relaxation(inst, time_limit_s: float = 60.0):
    """CP-SAT: machine capacity + job precedence + loaded travel between consecutive ops.
    Ignores AGV fleet contention and empty travel — a valid relaxation (LB).
    """
    from ortools.sat.python import cp_model

    model = cp_model.CpModel()
    # Scale times to integers (Brandimarte halves → *2)
    SCALE = 2
    def S(x):
        return int(round(float(x) * SCALE))

    horizon = S(sum(min(o.processing_time for o in op.options) for op in inst.operations) * 3 + 500)
    # For each op: machine choice, start, end
    mach = {}
    start = {}
    end = {}
    interval = {}
    presence = {}
    for op in inst.operations:
        g = op.global_index
        start[g] = model.NewIntVar(0, horizon, f"s{g}")
        end[g] = model.NewIntVar(0, horizon, f"e{g}")
        alts = []
        for opt in op.options:
            m = opt.machine_id
            pres = model.NewBoolVar(f"p{g}_{m}")
            presence[g, m] = pres
            p = S(opt.processing_time)
            iv = model.NewOptionalIntervalVar(start[g], p, end[g], pres, f"iv{g}_{m}")
            alts.append(pres)
            interval[g, m] = iv
        model.AddExactlyOne(alts)
        # link end = start + proc via optional (handled by intervals)

    # Machine no-overlap
    for m in range(1, inst.n_machines + 1):
        ivs = [interval[op.global_index, m] for op in inst.operations if (op.global_index, m) in interval]
        model.AddNoOverlap(ivs)

    # Job precedence + loaded travel (relaxation: travel depends on chosen machines)
    for job in inst.jobs:
        ops = job.operations
        for i in range(len(ops) - 1):
            a, b = ops[i], ops[i + 1]
            # for each machine pair, if both selected, end_a + travel <= start_b
            for oa in a.options:
                for ob in b.options:
                    tr = S(inst.layout.time(oa.machine_id, ob.machine_id))
                    # presence both => end[a] + tr <= start[b]
                    model.Add(
                        end[a.global_index] + tr <= start[b.global_index]
                    ).OnlyEnforceIf([presence[a.global_index, oa.machine_id], presence[b.global_index, ob.machine_id]])
        # depot to first
        first = ops[0]
        for oa in first.options:
            tr = S(inst.layout.time(0, oa.machine_id))
            model.Add(start[first.global_index] >= tr).OnlyEnforceIf(
                presence[first.global_index, oa.machine_id]
            )

    cmax = model.NewIntVar(0, horizon, "cmax")
    for op in inst.operations:
        model.Add(cmax >= end[op.global_index])
    model.Minimize(cmax)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_search_workers = 4
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0
    status_name = solver.StatusName(status)
    lb = solver.BestObjectiveBound() / SCALE if solver.BestObjectiveBound() is not None else None
    ub = solver.ObjectiveValue() / SCALE if status in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None
    return {
        "status": status_name,
        "lb": lb,
        "ub_relaxation": ub,
        "wall_s": wall,
        "note": "Ignores AGV contention & empty travel; valid relaxation LB for full FJSP-AGV.",
    }


def main() -> int:
    inst = load_nsga_instance(BRAND, "Mk01", "Layout")
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    proc = processing_only_lb(inst)
    job_lb, job_details = job_path_lb(inst)
    mach_lb, loads = machine_load_lb(inst)
    constructive = max(proc, job_lb, mach_lb)

    print(f"proc_only={proc} job_path={job_lb} mach_load={mach_lb} constructive={constructive}")
    cpsat = cpsat_relaxation(inst, time_limit_s=90.0)
    print("cpsat", cpsat)

    best_lb = constructive
    if cpsat["lb"] is not None:
        best_lb = max(best_lb, cpsat["lb"])
    gap = BEST_KNOWN - best_lb
    near = gap <= 5.0  # within 5 units → "near" soft; stronger if gap/BEST < 3%
    rel_gap = gap / BEST_KNOWN * 100.0

    md = ROOT / "results" / "fjsp-agv-mk01-lb.md"
    lines = [
        "# Mk01 lower bounds vs best 165.5",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_mk01_lb.py'}`",
        f"- Instance: Mk01+Layout (Brandimarte floats), n_jobs={inst.n_jobs}, n_ops={inst.n_ops}, n_m={inst.n_machines}, n_agv={inst.n_agvs}",
        f"- Heuristic best (LNS-v3): **{BEST_KNOWN}**",
        "",
        "## Constructive LBs",
        "",
        f"- Processing-only (max job sum min p): **{proc:g}**",
        f"- Job path (min proc + loaded travel along job, DP): **{job_lb:g}**",
        f"- Machine load (assign each op to min-p machine): **{mach_lb:g}**",
        f"- Constructive max: **{constructive:g}**",
        "",
        "Per-job path LB:",
        "",
        "| job | path LB |",
        "|---:|---:|",
    ]
    for jid, v in job_details:
        lines.append(f"| {jid} | {v:g} |")
    lines += [
        "",
        "## CP-SAT relaxation (OR-Tools)",
        "",
        f"- Status: **{cpsat['status']}**",
        f"- BestObjectiveBound (LB): **{cpsat['lb']}**",
        f"- Feasible relaxation UB: **{cpsat['ub_relaxation']}**",
        f"- Wall: {cpsat['wall_s']:.1f}s",
        f"- {cpsat['note']}",
        "",
        "## Diagnosis",
        "",
        f"- Strongest LB obtained: **{best_lb:g}**",
        f"- Gap to heuristic best {BEST_KNOWN}: **{gap:g}** ({rel_gap:.2f}%)",
        f"- Near-optimal claim: **{'PLAUSIBLE' if near else 'NOT supported'}** "
        f"(threshold: absolute gap ≤5 or use judgment; relative {rel_gap:.2f}%)",
        "",
        "### Reading",
        "",
        "- If LB ≈ 165.5, heuristic is near-optimal under the model.",
        "- If LB ≪ 165.5, gap may be AGV contention / empty travel not in relaxation, or search shortfall.",
        "- CP-SAT relaxation still omits AGV fleet limits—full model LB could be higher.",
        "",
        "## Honesty",
        "",
        "- Same layout floats as decoder; no parser cheat.",
        "- Relaxation LB is valid for the full problem only as a lower bound (constraints dropped).",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}; best_lb={best_lb} gap={gap} near={near}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
