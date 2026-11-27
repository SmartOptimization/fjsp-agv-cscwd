#!/usr/bin/env python3
"""Mk01 longer-budget / multi-restart LNS-v3 push aiming best < 165.5."""

from __future__ import annotations

import csv
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BRAND = ROOT / "data/instances/Brandimarte"
# Extra seeds + longer budget
SEEDS = [1, 2, 3, 4, 5, 42, 7, 11, 13, 17, 19, 23]
BUDGET = 250000
V2B = 60000


def main() -> int:
    inst = load_nsga_instance(BRAND, "Mk01", "Layout")
    rows = []
    t0 = time.perf_counter()
    best_overall = 1e18
    best_seed = None
    for seed in SEEDS:
        t1 = time.perf_counter()
        r = run_lns_v3(
            inst,
            LNS3Config(
                seed=seed,
                max_evaluations=BUDGET,
                v2_budget=V2B,
                v1_budget=15000,
                warm_pop=60,
                warm_gen=100,
                pool_size=12,
                n_extra_random=8,
                sa_t0=12.0,
                destroy_frac_max=0.98,
                stagnate_grow=6,
            ),
        )
        wall = time.perf_counter() - t1
        rows.append(
            {
                "seed": seed,
                "cmax": r.best_cmax,
                "evals": r.evaluations,
                "wall_s": round(wall, 3),
                "accepted": r.accepted_moves,
            }
        )
        if r.best_cmax < best_overall:
            best_overall = r.best_cmax
            best_seed = seed
        print(f"Mk01 seed={seed}: {r.best_cmax:g} wall={wall:.1f}s")

    out = ROOT / "results"
    csv_p = out / "fjsp-agv-mk01-push-v3.csv"
    md = out / "fjsp-agv-mk01-push-v3.md"
    with csv_p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    beat = best_overall < 165.5 - 1e-12
    lines = [
        "# Mk01 LNS-v3 longer-budget / multi-restart push",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_mk01_push_v3.py'}`",
        f"- CSV: `{csv_p}`",
        f"- Seeds: {SEEDS}",
        f"- Budget: max_evaluations={BUDGET}, v2_bootstrap={V2B}, warm 60/100",
        f"- Wall total: {time.perf_counter()-t0:.1f}s",
        f"- **Best Cmax: {best_overall:g}** (seed {best_seed}); prior multi-seed best 165.5; "
        f"{'IMPROVED' if beat else 'no strict improve below 165.5'}",
        "",
        "| seed | Cmax | evals | wall (s) |",
        "|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(f"| {r['seed']} | {r['cmax']:g} | {r['evals']} | {r['wall_s']:g} |")
    lines += [
        "",
        "## Honesty",
        "",
        "- Same travel-aware decoder; no Brandimarte float cheating.",
        "- Longer budget ≠ comparable to NSGA (corrupt travel under their parser).",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}; best={best_overall}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
