#!/usr/bin/env python3
"""Multi-seed warm LNS v2 vs LNS v1 / GA: seeds {1,2,3,4,5,42}, Bilge Layout1 + Mk01."""

from __future__ import annotations

import csv
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.ga_v0 import GAConfig, run_ga
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v1 import LNS1Config, run_lns_v1
from fjsp_agv.lns_v2 import LNS2Config, run_lns_v2

BILGE = ROOT / "data/instances/Bilge"
BRAND = ROOT / "data/instances/Brandimarte"
SEEDS = [1, 2, 3, 4, 5, 42]

# NSGA-II comparable Bilge makespans (seed42, max_fe=10000) from nsga2-compare-v0
NSGA = {
    "Jobset01+Layout1": 74,
    "Jobset02+Layout1": 81,
    "Jobset04+Layout1": 72,
    "Jobset05+Layout1": 67,
    "Jobset07+Layout1": 92,
    "Jobset08+Layout1": 110,
    "Jobset09+Layout1": 87,
}


def main() -> int:
    jobsets = sorted(p.stem for p in BILGE.glob("Jobset*.txt"))
    # (name, layout, dir, pop, ngen, v1_budget, v2_budget)
    tasks = [(js, "Layout1", BILGE, 50, 80, 10000, 40000) for js in jobsets]
    tasks.append(("Mk01", "Layout", BRAND, 60, 100, 15000, 45000))

    raw: list[dict] = []
    t_all = time.perf_counter()
    print(f"tasks={len(tasks)} seeds={SEEDS}")

    for name, layout, d, pop, ngen, v1b, v2b in tasks:
        for seed in SEEDS:
            inst = load_nsga_instance(d, name, layout)
            t0 = time.perf_counter()
            ga = run_ga(inst, GAConfig(pop_size=pop, n_gen=ngen, seed=seed))
            ga_wall = time.perf_counter() - t0

            t1 = time.perf_counter()
            lns1 = run_lns_v1(
                inst,
                LNS1Config(
                    seed=seed,
                    max_evaluations=v1b,
                    ga_warmstart=True,
                    warm_pop=pop,
                    warm_gen=ngen,
                    greedy_repair=True,
                    critical_bias=0.9,
                    destroy_frac=0.35,
                ),
            )
            lns1_wall = time.perf_counter() - t1

            t2 = time.perf_counter()
            lns2 = run_lns_v2(
                inst,
                LNS2Config(
                    seed=seed,
                    max_evaluations=v2b,
                    v1_budget=v1b,
                    ga_warmstart=True,
                    warm_pop=pop,
                    warm_gen=ngen,
                ),
            )
            lns2_wall = time.perf_counter() - t2

            label = f"{name}+{layout}"
            d_v1 = lns2.best_cmax - lns1.best_cmax
            d_ga = lns2.best_cmax - ga.best_cmax
            raw.append(
                {
                    "label": label,
                    "jobset": name,
                    "layout": layout,
                    "seed": seed,
                    "ga_cmax": ga.best_cmax,
                    "lns1_cmax": lns1.best_cmax,
                    "lns2_cmax": lns2.best_cmax,
                    "delta_vs_lns1": round(d_v1, 6),
                    "delta_vs_ga": round(d_ga, 6),
                    "strict_improve_vs_lns1": d_v1 < -1e-12,
                    "lns2_accepted": lns2.accepted_moves,
                    "ga_evals": ga.evaluations,
                    "lns1_evals": lns1.evaluations,
                    "lns2_evals": lns2.evaluations,
                    "ga_wall_s": round(ga_wall, 4),
                    "lns1_wall_s": round(lns1_wall, 4),
                    "lns2_wall_s": round(lns2_wall, 4),
                    "pop": pop,
                    "n_gen": ngen,
                    "lns1_budget": v1b,
                    "lns2_budget": v2b,
                }
            )
            print(
                f"{label} seed={seed}: GA={ga.best_cmax:g} LNS1={lns1.best_cmax:g} "
                f"LNS2={lns2.best_cmax:g} Δv1={d_v1:+g} wall2={lns2_wall:.2f}s"
            )

    summary: list[dict] = []
    labels = [f"{n}+{lay}" for n, lay, *_ in tasks]
    for label in labels:
        rows = [r for r in raw if r["label"] == label]
        ga_vals = [r["ga_cmax"] for r in rows]
        v1_vals = [r["lns1_cmax"] for r in rows]
        v2_vals = [r["lns2_cmax"] for r in rows]
        d_v1 = [r["delta_vs_lns1"] for r in rows]
        n_imp = sum(1 for r in rows if r["strict_improve_vs_lns1"])
        nsga = NSGA.get(label)
        summary.append(
            {
                "label": label,
                "n_seeds": len(rows),
                "ga_best": min(ga_vals),
                "ga_mean": round(statistics.mean(ga_vals), 4),
                "lns1_best": min(v1_vals),
                "lns1_mean": round(statistics.mean(v1_vals), 4),
                "lns2_best": min(v2_vals),
                "lns2_mean": round(statistics.mean(v2_vals), 4),
                "lns2_std": round(statistics.pstdev(v2_vals), 4) if len(v2_vals) > 1 else 0.0,
                "mean_delta_vs_lns1": round(statistics.mean(d_v1), 4),
                "best_delta_vs_lns1": min(d_v1),
                "n_strict_improve_vs_lns1": n_imp,
                "nsga_cmax": nsga if nsga is not None else "",
                "lns2_best_minus_nsga": (min(v2_vals) - nsga) if nsga is not None else "",
                "mean_lns2_wall_s": round(statistics.mean(r["lns2_wall_s"] for r in rows), 4),
            }
        )

    out = ROOT / "results"
    raw_csv = out / "fjsp-agv-lns-v2-multiseed.csv"
    sum_csv = out / "fjsp-agv-lns-v2-multiseed-summary.csv"
    md = out / "fjsp-agv-lns-v2.md"
    # also alias requested pattern
    md2 = out / "fjsp-agv-lns-v2-multiseed.md"

    with raw_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(raw[0].keys()))
        w.writeheader()
        w.writerows(raw)
    with sum_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    total_imp = sum(s["n_strict_improve_vs_lns1"] for s in summary)
    total_runs = len(raw)
    wall = time.perf_counter() - t_all

    lines = [
        "# Multi-seed warm LNS v2 (SA + job-consolidation)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_lns_multiseed_v2.py'}`",
        f"- Raw CSV: `{raw_csv}`",
        f"- Summary CSV: `{sum_csv}`",
        f"- Seeds: {SEEDS}",
        "- Method: LNS-v2 = LNS-v1 bootstrap (exact v1 params) then SA acceptance,",
        "  job-machine consolidation destroy, block/slack destroy, diversified restarts,",
        "  critical intensifiers. Same three-layer decoder as GA/LNS-v1.",
        "- Budgets (decoder evals, incl. warmstart): Bilge LNS1 **10000** / LNS2 **40000**;",
        "  Mk01 LNS1 **15000** / LNS2 **45000**. GA warm: Bilge pop=50 n_gen=80; Mk01 60/100.",
        "- Fairness vs third-party NSGA-II: NSGA `max_fe=10000` (energy+makespan Pareto);",
        "  our LNS2 uses more single-objective evals — report wall seconds; do not claim identical budget.",
        f"- Wall total: {wall:.1f}s",
        f"- Strict improves vs LNS-v1 across runs: **{total_imp}/{total_runs}**",
        "",
        "## Summary",
        "",
        "| instance | GA best | LNS1 best | LNS1 mean | LNS2 best | LNS2 mean | mean Δv1 | #Δv1<0 | NSGA | LNS2−NSGA | mean wall2 (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        nsga = s["nsga_cmax"]
        delta_n = s["lns2_best_minus_nsga"]
        nsga_s = f"{nsga:g}" if nsga != "" else "—"
        dn_s = f"{delta_n:+g}" if delta_n != "" else "—"
        lines.append(
            f"| {s['label']} | {s['ga_best']:g} | {s['lns1_best']:g} | {s['lns1_mean']:g} | "
            f"**{s['lns2_best']:g}** | {s['lns2_mean']:g} | {s['mean_delta_vs_lns1']:+g} | "
            f"**{s['n_strict_improve_vs_lns1']}/{s['n_seeds']}** | {nsga_s} | {dn_s} | "
            f"{s['mean_lns2_wall_s']:g} |"
        )
    lines += [
        "",
        "## Honesty",
        "",
        "- Self reimplementation; not Han official; NSGA baseline is third-party NSGA-II-FJSP-AGVs.",
        "- Mk01 Brandimarte travel under NSGA parser is corrupt → NSGA Mk01 not comparable.",
        "- LNS2 eval budget > NSGA max_fe; wall-time column is the fair practical comparison.",
        "- Elitist vs LNS1 bootstrap: per-seed LNS2 Cmax ≤ LNS1 Cmax (same seed, v1_budget).",
        "",
    ]
    text = "\n".join(lines)
    md.write_text(text, encoding="utf-8")
    md2.write_text(text, encoding="utf-8")
    print(f"Wrote {md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
