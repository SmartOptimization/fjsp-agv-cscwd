#!/usr/bin/env python3
"""Jobset01 × Layout1–4 multi-seed LNS-v3 sensitivity."""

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

from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
SEEDS = [1, 2, 3, 4, 5, 42]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]


def main() -> int:
    raw = []
    t0 = time.perf_counter()
    for layout in LAYOUTS:
        for seed in SEEDS:
            inst = load_nsga_instance(BILGE, "Jobset01", layout)
            r = run_lns_v3(
                inst,
                LNS3Config(
                    seed=seed,
                    max_evaluations=110000,
                    v2_budget=40000,
                    v1_budget=10000,
                    warm_pop=50,
                    warm_gen=80,
                ),
            )
            raw.append(
                {
                    "jobset": "Jobset01",
                    "layout": layout,
                    "seed": seed,
                    "lns3_cmax": r.best_cmax,
                    "evals": r.evaluations,
                }
            )
            print(f"Jobset01+{layout} seed={seed}: {r.best_cmax:g}")

    summary = []
    for layout in LAYOUTS:
        xs = [r["lns3_cmax"] for r in raw if r["layout"] == layout]
        summary.append(
            {
                "layout": layout,
                "best": min(xs),
                "mean": round(statistics.mean(xs), 4),
                "std": round(statistics.pstdev(xs), 4) if len(xs) > 1 else 0.0,
                "worst": max(xs),
            }
        )

    out = ROOT / "results"
    csv_p = out / "fjsp-agv-layout-sensitivity-v3.csv"
    md = out / "fjsp-agv-layout-sensitivity-v3.md"
    with csv_p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(raw[0].keys()))
        w.writeheader()
        w.writerows(raw)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    lines = [
        "# Jobset01 Layout1–4 sensitivity (LNS v3 multi-seed)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_layout_sensitivity_v3.py'}`",
        f"- CSV: `{csv_p}`",
        f"- Seeds: {SEEDS}; LNS3 budget 110000 (v2-bootstrap 40000)",
        f"- Wall: {time.perf_counter()-t0:.1f}s",
        "",
        "| Layout | best | mean | std | worst |",
        "|---|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['layout']} | **{s['best']:g}** | {s['mean']:g} | {s['std']:g} | {s['worst']:g} |"
        )
    lines += [
        "",
        "## Honesty",
        "",
        "- Same decoder/jobset; only travel matrix changes across Layout1–4.",
        "- Not claimed as Han official.",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
