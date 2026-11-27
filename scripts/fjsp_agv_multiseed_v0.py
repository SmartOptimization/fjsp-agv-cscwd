#!/usr/bin/env python3
"""Multi-seed GA v0 table: seeds {1..5,42}, Bilge Jobset*+Layout1 + Mk01 + Jobset01 Layout2-4."""

from __future__ import annotations

import csv
import math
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

BILGE = ROOT / "data/instances/Bilge"
BRAND = ROOT / "data/instances/Brandimarte"
SEEDS = [1, 2, 3, 4, 5, 42]


def mean_std(xs: list[float]) -> tuple[float, float]:
    if len(xs) == 1:
        return xs[0], 0.0
    return statistics.mean(xs), statistics.pstdev(xs)


def main() -> int:
    jobsets = sorted(p.stem for p in BILGE.glob("Jobset*.txt"))
    rows_raw: list[dict] = []
    summary: list[dict] = []

    tasks: list[tuple[str, Path, str, str, int, int]] = []
    for js in jobsets:
        tasks.append((f"{js}+Layout1", BILGE, js, "Layout1", 50, 80))
    tasks.append(("Mk01+Layout", BRAND, "Mk01", "Layout", 60, 100))
    # sensitivity
    for lay in ("Layout2", "Layout3", "Layout4"):
        if (BILGE / f"{lay}.txt").exists():
            tasks.append((f"Jobset01+{lay}", BILGE, "Jobset01", lay, 50, 80))

    print(f"Tasks={len(tasks)} seeds={SEEDS}")
    t_all = time.perf_counter()
    for label, d, name, layout, pop, ngen in tasks:
        vals: list[float] = []
        for seed in SEEDS:
            cfg = GAConfig(pop_size=pop, n_gen=ngen, seed=seed, crossover_rate=0.9, mutation_rate=0.2)
            inst = load_nsga_instance(d, name, layout)
            t0 = time.perf_counter()
            res = run_ga(inst, cfg)
            wall = time.perf_counter() - t0
            vals.append(res.best_cmax)
            rows_raw.append(
                {
                    "label": label,
                    "jobset": name,
                    "layout": layout,
                    "seed": seed,
                    "pop": pop,
                    "n_gen": ngen,
                    "ga_cmax": res.best_cmax,
                    "evaluations": res.evaluations,
                    "wall_s": round(wall, 4),
                    "n_ops": inst.n_ops,
                }
            )
            print(f"  {label} seed={seed}: {res.best_cmax}")
        mu, sd = mean_std(vals)
        summary.append(
            {
                "label": label,
                "jobset": name,
                "layout": layout,
                "n_seeds": len(SEEDS),
                "best": min(vals),
                "mean": round(mu, 4),
                "std": round(sd, 4),
                "worst": max(vals),
                "seed42": next(r["ga_cmax"] for r in rows_raw if r["label"] == label and r["seed"] == 42),
                "pop": pop,
                "n_gen": ngen,
            }
        )

    out_dir = ROOT / "results"
    raw_csv = out_dir / "fjsp-agv-multiseed-v0.csv"
    sum_csv = out_dir / "fjsp-agv-multiseed-v0-summary.csv"
    md = out_dir / "fjsp-agv-multiseed-v0.md"

    with raw_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_raw[0].keys()))
        w.writeheader()
        w.writerows(rows_raw)
    with sum_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    lines = [
        "# FJSP-AGV multi-seed GA v0",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_multiseed_v0.py'}`",
        f"- Raw CSV: `{raw_csv}`",
        f"- Summary CSV: `{sum_csv}`",
        f"- Seeds: {SEEDS}",
        "- Params: Bilge/Jobset01-Layout2–4 pop=50 n_gen=80; Mk01 pop=60 n_gen=100 (same as baselines-v0)",
        f"- Wall total: {time.perf_counter() - t_all:.2f}s",
        "",
        "## Summary (mean / best / std)",
        "",
        "| instance | best | mean | std | worst | seed42 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['label']} | **{s['best']:g}** | {s['mean']:g} | {s['std']:g} | {s['worst']:g} | {s['seed42']:g} |"
        )
    lines += ["", "## Notes", "", "- Self reimplementation; not Han official.", ""]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
