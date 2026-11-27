#!/usr/bin/env python3
"""Multi-seed GA vs warm LNS v1: seeds {1,2,3,4,5,42}, Bilge Layout1 + Mk01."""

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

BILGE = ROOT / "data/instances/Bilge"
BRAND = ROOT / "data/instances/Brandimarte"
SEEDS = [1, 2, 3, 4, 5, 42]


def main() -> int:
    jobsets = sorted(p.stem for p in BILGE.glob("Jobset*.txt"))
    tasks = [(js, "Layout1", BILGE, 50, 80, 10000) for js in jobsets]
    tasks.append(("Mk01", "Layout", BRAND, 60, 100, 15000))

    raw: list[dict] = []
    t_all = time.perf_counter()
    print(f"tasks={len(tasks)} seeds={SEEDS}")

    for name, layout, d, pop, ngen, budget in tasks:
        for seed in SEEDS:
            inst = load_nsga_instance(d, name, layout)
            t0 = time.perf_counter()
            ga = run_ga(inst, GAConfig(pop_size=pop, n_gen=ngen, seed=seed))
            ga_wall = time.perf_counter() - t0
            t1 = time.perf_counter()
            lns = run_lns_v1(
                inst,
                LNS1Config(
                    seed=seed,
                    max_evaluations=budget,
                    ga_warmstart=True,
                    warm_pop=pop,
                    warm_gen=ngen,
                    greedy_repair=True,
                    critical_bias=0.9,
                    destroy_frac=0.35,
                ),
            )
            lns_wall = time.perf_counter() - t1
            delta = lns.best_cmax - ga.best_cmax
            raw.append(
                {
                    "label": f"{name}+{layout}",
                    "jobset": name,
                    "layout": layout,
                    "seed": seed,
                    "ga_cmax": ga.best_cmax,
                    "lns_cmax": lns.best_cmax,
                    "delta": round(delta, 6),
                    "strict_improve": delta < -1e-12,
                    "lns_accepted": lns.accepted_moves,
                    "ga_evals": ga.evaluations,
                    "lns_evals": lns.evaluations,
                    "ga_wall_s": round(ga_wall, 4),
                    "lns_wall_s": round(lns_wall, 4),
                    "pop": pop,
                    "n_gen": ngen,
                    "lns_budget": budget,
                }
            )
            print(
                f"{name}+{layout} seed={seed}: GA={ga.best_cmax:g} LNS={lns.best_cmax:g} "
                f"Δ={delta:+g} acc={lns.accepted_moves}"
            )

    # summaries
    summary: list[dict] = []
    labels = []
    for name, layout, *_rest in tasks:
        labels.append(f"{name}+{layout}")
    for label in labels:
        rows = [r for r in raw if r["label"] == label]
        ga_vals = [r["ga_cmax"] for r in rows]
        lns_vals = [r["lns_cmax"] for r in rows]
        deltas = [r["delta"] for r in rows]
        n_imp = sum(1 for r in rows if r["strict_improve"])
        summary.append(
            {
                "label": label,
                "n_seeds": len(rows),
                "ga_best": min(ga_vals),
                "ga_mean": round(statistics.mean(ga_vals), 4),
                "ga_std": round(statistics.pstdev(ga_vals), 4) if len(ga_vals) > 1 else 0.0,
                "lns_best": min(lns_vals),
                "lns_mean": round(statistics.mean(lns_vals), 4),
                "lns_std": round(statistics.pstdev(lns_vals), 4) if len(lns_vals) > 1 else 0.0,
                "mean_delta": round(statistics.mean(deltas), 4),
                "best_delta": min(deltas),
                "n_strict_improve": n_imp,
                "frac_improve": round(n_imp / len(rows), 4),
            }
        )

    out = ROOT / "results"
    raw_csv = out / "fjsp-agv-lns-multiseed-v1.csv"
    sum_csv = out / "fjsp-agv-lns-multiseed-v1-summary.csv"
    md = out / "fjsp-agv-lns-multiseed-v1.md"
    with raw_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(raw[0].keys()))
        w.writeheader()
        w.writerows(raw)
    with sum_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    total_imp = sum(s["n_strict_improve"] for s in summary)
    total_runs = len(raw)
    lines = [
        "# Multi-seed GA vs warm LNS v1",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_lns_multiseed_v1.py'}`",
        f"- Raw CSV: `{raw_csv}`",
        f"- Summary CSV: `{sum_csv}`",
        f"- Seeds: {SEEDS}",
        "- GA: Bilge pop=50 n_gen=80; Mk01 pop=60 n_gen=100 (same as baselines-v0)",
        "- Warm LNS v1: GA warmstart with same pop/gen; remaining budget to max_evaluations "
        "(Bilge **10000**, Mk01 **15000** decoder evals including warmstart); "
        "critical_bias=0.9, destroy_frac=0.35, greedy linked repair + pairwise/2-op intensifiers",
        f"- Wall total: {time.perf_counter() - t_all:.1f}s",
        f"- Strict improves across all runs: **{total_imp}/{total_runs}**",
        "",
        "## Summary",
        "",
        "| instance | GA best | GA mean | LNS best | LNS mean | mean Δ | #seeds Δ<0 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['label']} | {s['ga_best']:g} | {s['ga_mean']:g} | "
            f"**{s['lns_best']:g}** | {s['lns_mean']:g} | {s['mean_delta']:+g} | "
            f"**{s['n_strict_improve']}/{s['n_seeds']}** |"
        )
    lines += [
        "",
        "## Honesty",
        "",
        "- Self reimplementation; not Han official.",
        "- Gains remain instance- and seed-selective (see per-seed CSV).",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
