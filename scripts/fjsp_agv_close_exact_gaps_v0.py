#!/usr/bin/env python3
"""Close LNS↔exact gaps on Jobset05/07/08; extract CP chrom; intensify metaheuristics.

Targets (from exact-bilge-v1): J05*=59, J08*=91, J07 feasible 81.
Also re-runs longer CP-SAT on Jobset07 toward OPTIMAL.
"""
from __future__ import annotations

import importlib.util
import json
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from ortools.sat.python import cp_model

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.dual_pop_v0 import DualPopConfig, run_dual_pop_v0
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3, _ruin_recreate, _job_globals, _crit_machine_agv_rebind
from fjsp_agv.ga_v0 import random_chromosome

BILGE = ROOT / "data/instances/Bilge"

TARGETS = {
    "Jobset05": {"exact": 59.0, "lns_prior": 61.0, "exact_status": "OPTIMAL"},
    "Jobset07": {"exact": 81.0, "lns_prior": 82.0, "exact_status": "FEASIBLE"},
    "Jobset08": {"exact": 91.0, "lns_prior": 95.0, "exact_status": "OPTIMAL"},
}


def travel(inst, a, b):
    return float(inst.layout.time(a, b))


def solve_cpsat_extract(inst, time_limit_s=180.0, cmax_ub=None, workers=8):
    """CP-SAT matching exact-bilge-v0; also returns chrom reconstructed from solution."""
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
    if cmax_ub is not None:
        model.Add(cmax <= S(cmax_ub))
    model.Minimize(cmax)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(time_limit_s)
    solver.parameters.num_search_workers = int(workers)
    t0 = time.perf_counter()
    status = solver.Solve(model)
    wall = time.perf_counter() - t0
    out = {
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
        "chrom": None,
        "decode_cmax": None,
        "decode_match": False,
    }
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return out

    # Extract machines, AGVs, starts
    mach_asg = []
    agv_of = []
    starts = []
    for g in range(n_ops):
        mach_asg.append(int(solver.Value(mach[g])))
        a_chosen = None
        for a in range(1, n_a + 1):
            if solver.Value(agv_pres[g, a]):
                a_chosen = a
                break
        agv_of.append(int(a_chosen))
        starts.append(int(solver.Value(start[g])))

    # Sequence: ops sorted by start time (then global index)
    order = sorted(range(n_ops), key=lambda g: (starts[g], g))
    op_sequence = [inst.operations[g].job_id for g in order]
    # agv_assign by sequence position
    agv_seq = [agv_of[g] for g in order]
    chrom = Chromosome(tuple(op_sequence), tuple(mach_asg), tuple(agv_seq))
    try:
        sched = decode(inst, chrom, validate=True)
        out["chrom"] = chrom
        out["decode_cmax"] = float(sched.cmax)
        out["decode_match"] = abs(sched.cmax - out["obj"]) < 1e-6
    except Exception as e:
        out["decode_error"] = str(e)
        # try without validate
        try:
            sched = decode(inst, chrom, validate=False)
            out["chrom"] = chrom
            out["decode_cmax"] = float(sched.cmax)
            out["decode_match"] = abs(sched.cmax - out["obj"]) < 1e-6
        except Exception as e2:
            out["decode_error"] = f"{e} | {e2}"
    return out


def intensify_from_chrom(inst, chrom, seed, budget=80000, target=None):
    """Local LNS ruin/recreate + crit-rebind starting from a seed chromosome."""
    rng = random.Random(seed)
    jg = _job_globals(inst)
    best = chrom
    best_c = decode(inst, best, validate=False).cmax
    if target is not None and best_c <= target + 1e-9:
        return best, best_c, 0
    used = 0
    step = 0
    while used < budget:
        left = budget - used
        frac = 0.35 + 0.5 * (step % 7) / 6.0
        cand, c, u = _ruin_recreate(
            inst, best, rng, jg, min(left, 400), frac, 4,
            allow_agv_wait=True, allow_empty_travel=True,
        )
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
        if step % 5 == 0 and used < budget:
            left = budget - used
            best, best_c, u, _ = _crit_machine_agv_rebind(
                inst, best, best_c, rng, min(left, 200)
            )
            used += u
        step += 1
        if target is not None and best_c <= target + 1e-9:
            break
    return best, best_c, used


def intensify_metaheuristic(inst, target, seeds, lns_budget=200000, dual_budget=220000):
    rows = []
    best_overall = float("inf")
    hit = False
    for seed in seeds:
        t0 = time.perf_counter()
        l3 = run_lns_v3(
            inst,
            LNS3Config(
                seed=seed,
                max_evaluations=lns_budget,
                v2_budget=min(60000, lns_budget // 2),
                v1_budget=15000,
                warm_pop=60,
                warm_gen=120,
                n_restarts=4,
                restart_stagnate=40,
                pool_size=14,
                n_extra_random=8,
            ),
        )
        w3 = time.perf_counter() - t0
        t1 = time.perf_counter()
        dp = run_dual_pop_v0(
            inst,
            DualPopConfig(
                seed=seed,
                max_evaluations=dual_budget,
                pop_m=28,
                pop_a=28,
                n_gen=80,
                exchange_every=4,
                n_exchange=4,
                lns_budget=min(140000, dual_budget),
                v2_budget=50000,
            ),
        )
        wd = time.perf_counter() - t1
        b = min(l3.best_cmax, dp.best_cmax)
        best_overall = min(best_overall, b)
        if b <= target + 1e-9:
            hit = True
        rows.append(
            {
                "seed": seed,
                "lns3": l3.best_cmax,
                "dual": dp.best_cmax,
                "best": b,
                "hit_target": b <= target + 1e-9,
                "lns3_wall": round(w3, 2),
                "dual_wall": round(wd, 2),
            }
        )
        print(
            f"  seed={seed}: LNS3={l3.best_cmax:g} dual={dp.best_cmax:g} "
            f"best={b:g} hit={b <= target + 1e-9} ({w3:.1f}+{wd:.1f}s)",
            flush=True,
        )
        if hit:
            break  # early stop once target hit
    return rows, best_overall, hit


def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    SEEDS = [1, 2, 3, 7, 11, 42, 99, 123]
    results = {}

    # --- Phase A: CP extract + decode verify ---
    print("=== Phase A: CP-SAT extract ===", flush=True)
    for js, meta in TARGETS.items():
        inst = load_nsga_instance(BILGE, js, "Layout1")
        # tag name for logging
        print(f"\n{js} extract (target {meta['exact']})...", flush=True)
        # For OPTIMAL instances use short time; for J07 use longer with UB
        tlim = 120.0 if js != "Jobset07" else 300.0
        r = solve_cpsat_extract(inst, time_limit_s=tlim, cmax_ub=None)
        print(
            f"  CP: status={r['status']} obj={r['obj']} lb={r['lb']} "
            f"decode={r.get('decode_cmax')} match={r.get('decode_match')} "
            f"wall={r['wall_s']:.2f}",
            flush=True,
        )
        warm_hit = False
        warm_c = None
        if r.get("chrom") is not None:
            # intensified polish from CP chrom (should stay at optimum if match)
            _, wc, _ = intensify_from_chrom(inst, r["chrom"], seed=42, budget=5000, target=meta["exact"])
            warm_c = wc
            warm_hit = wc <= meta["exact"] + 1e-9
            print(f"  warm-polish cmax={wc:g} hit={warm_hit}", flush=True)
        results[js] = {
            "target": meta["exact"],
            "lns_prior": meta["lns_prior"],
            "exact_status_prior": meta["exact_status"],
            "cp_extract": {
                "status": r["status"],
                "obj": r["obj"],
                "lb": r["lb"],
                "wall_s": r["wall_s"],
                "optimal": r["optimal"],
                "decode_cmax": r.get("decode_cmax"),
                "decode_match": r.get("decode_match"),
                "decode_error": r.get("decode_error"),
            },
            "warm_from_cp": {"cmax": warm_c, "hit": warm_hit},
        }

    # --- Phase B: pure intensified metaheuristic ---
    print("\n=== Phase B: intensified LNS/dual-pop ===", flush=True)
    for js, meta in TARGETS.items():
        inst = load_nsga_instance(BILGE, js, "Layout1")
        print(f"\n{js} metaheuristic → {meta['exact']}...", flush=True)
        rows, best, hit = intensify_metaheuristic(
            inst, meta["exact"], SEEDS,
            lns_budget=180000 if js != "Jobset07" else 220000,
            dual_budget=200000 if js != "Jobset07" else 240000,
        )
        results[js]["meta"] = {
            "rows": rows,
            "best": best,
            "hit": hit,
            "n_seeds_tried": len(rows),
        }
        print(f"  META best={best:g} hit={hit}", flush=True)

    # --- Phase C: longer Jobset07 CP-SAT push ---
    print("\n=== Phase C: Jobset07 long CP-SAT ===", flush=True)
    inst7 = load_nsga_instance(BILGE, "Jobset07", "Layout1")
    # free with 600s
    r7 = solve_cpsat_extract(inst7, time_limit_s=600.0, cmax_ub=None, workers=8)
    print(f"  free600: {r7['status']} obj={r7['obj']} lb={r7['lb']} wall={r7['wall_s']:.1f}", flush=True)
    # try prove <=80 infeasible if we have 81
    r7_80 = solve_cpsat_extract(inst7, time_limit_s=300.0, cmax_ub=80, workers=8)
    print(f"  ub80: {r7_80['status']} obj={r7_80['obj']} lb={r7_80['lb']} wall={r7_80['wall_s']:.1f}", flush=True)
    results["Jobset07"]["cp_long"] = {
        "free600": {
            "status": r7["status"],
            "obj": r7["obj"],
            "lb": r7["lb"],
            "wall_s": r7["wall_s"],
            "optimal": r7["optimal"],
            "decode_cmax": r7.get("decode_cmax"),
            "decode_match": r7.get("decode_match"),
        },
        "ub80": {
            "status": r7_80["status"],
            "obj": r7_80["obj"],
            "lb": r7_80["lb"],
            "wall_s": r7_80["wall_s"],
            "infeasible": r7_80["infeasible"],
        },
    }
    j07_exact_status = "OPTIMAL" if r7["optimal"] else (
        "OPTIMAL" if r7_80["infeasible"] and r7.get("obj") == 81 else
        ("FEASIBLE" if r7.get("obj") is not None else r7["status"])
    )
    if r7_80["infeasible"] and r7.get("obj") is not None and abs(r7["obj"] - 81) < 1e-9:
        j07_exact_status = "OPTIMAL"
    results["Jobset07"]["exact_status_new"] = j07_exact_status

    # Write md
    md = ROOT / "results" / "fjsp-agv-close-exact-gaps-v0.md"
    lines = [
        "# Close exact gaps v0 — Jobset05 / 07 / 08",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `scripts/fjsp_agv_close_exact_gaps_v0.py`",
        "- Targets: J05*=59 (was LNS 61), J08*=91 (was 95), J07 feasible 81 (was LNS 82)",
        "",
        "## Summary",
        "",
        "| instance | target | CP extract decode | warm-from-CP hit | metaheur best | meta hit |",
        "|---|---:|---:|---|---:|---|",
    ]
    for js in TARGETS:
        r = results[js]
        ce = r["cp_extract"]
        dec = ce.get("decode_cmax")
        lines.append(
            f"| {js} | {r['target']:g} | {dec if dec is not None else '—'} "
            f"(match={ce.get('decode_match')}) | "
            f"{r['warm_from_cp'].get('hit')} ({r['warm_from_cp'].get('cmax')}) | "
            f"{r['meta']['best']:g} | **{r['meta']['hit']}** |"
        )

    lines += ["", "## Per-instance detail", ""]
    for js in TARGETS:
        r = results[js]
        ce = r["cp_extract"]
        lines += [
            f"### {js}",
            "",
            f"- Prior LNS: {r['lns_prior']:g}; target exact: **{r['target']:g}** ({r['exact_status_prior']})",
            f"- CP extract: status={ce['status']} obj={ce['obj']} lb={ce['lb']} "
            f"decode={ce.get('decode_cmax')} match={ce.get('decode_match')} wall={ce['wall_s']:.2f}s",
        ]
        if ce.get("decode_error"):
            lines.append(f"- Decode error: `{ce['decode_error']}`")
        lines.append(
            f"- Warm-from-CP polish: cmax={r['warm_from_cp'].get('cmax')} hit={r['warm_from_cp'].get('hit')}"
        )
        lines.append(
            f"- Metaheur (LNS-v3+dual-pop, up to {r['meta']['n_seeds_tried']} seeds): "
            f"best=**{r['meta']['best']:g}** hit=**{r['meta']['hit']}**"
        )
        lines.append("")
        lines.append("| seed | LNS3 | dual | best | hit |")
        lines.append("|---:|---:|---:|---:|---|")
        for row in r["meta"]["rows"]:
            lines.append(
                f"| {row['seed']} | {row['lns3']:g} | {row['dual']:g} | {row['best']:g} | {row['hit_target']} |"
            )
        lines.append("")

    cl = results["Jobset07"]["cp_long"]
    lines += [
        "## Jobset07 longer CP-SAT",
        "",
        f"- Free 600s: **{cl['free600']['status']}** obj={cl['free600']['obj']} "
        f"lb={cl['free600']['lb']} wall={cl['free600']['wall_s']:.1f}s "
        f"decode_match={cl['free600'].get('decode_match')}",
        f"- UB≤80 (300s): **{cl['ub80']['status']}** obj={cl['ub80']['obj']} "
        f"lb={cl['ub80']['lb']} infeasible={cl['ub80']['infeasible']}",
        f"- **Updated exact status: {results['Jobset07']['exact_status_new']}**",
        "",
        "## Honesty",
        "",
        "- CP-extract decode_match=True means the reconstructed chromosome reproduces CP Cmax under our decoder.",
        "- Meta hit = pure LNS-v3 / dual-pop reached the exact (or feasible) target without needing the CP chrom.",
        "- Residual gaps (if any) are documented above; no invented optima.",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    (ROOT / "results" / "fjsp-agv-close-exact-gaps-v0.json").write_text(
        json.dumps(results, indent=2, default=str), encoding="utf-8"
    )
    print(f"\nWrote {md}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
