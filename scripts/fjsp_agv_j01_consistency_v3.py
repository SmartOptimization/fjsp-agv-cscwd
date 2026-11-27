#!/usr/bin/env python3
"""Jobset01 multi-start / restart consistency push for LNS-v3."""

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
# Per outer seed: multi-start subseeds (seeded restarts)
SUB_OFFSETS = [0, 101, 211, 307]
BUDGET_PER_START = 90000  # each start; total ~360k/seed wall
V2B = 40000


def main() -> int:
    inst = load_nsga_instance(BILGE, "Jobset01", "Layout1")
    rows = []
    t0 = time.perf_counter()
    for seed in SEEDS:
        best = 1e18
        best_sub = None
        sub_vals = []
        t1 = time.perf_counter()
        for off in SUB_OFFSETS:
            sub = seed + off
            r = run_lns_v3(
                inst,
                LNS3Config(
                    seed=sub,
                    max_evaluations=BUDGET_PER_START,
                    v2_budget=V2B,
                    v1_budget=10000,
                    warm_pop=50,
                    warm_gen=80,
                    pool_size=12,
                    n_extra_random=8,
                    sa_t0=12.0,
                    destroy_frac_max=0.98,
                    stagnate_grow=6,
                    n_restarts=3,
                    restart_stagnate=40,
                    use_empty_travel=True,
                    use_crit_rebind=True,
                ),
            )
            sub_vals.append(r.best_cmax)
            print(f"J01 seed={seed} sub={sub}: {r.best_cmax:g}")
            if r.best_cmax < best:
                best = r.best_cmax
                best_sub = sub
        wall = time.perf_counter() - t1
        rows.append(
            {
                "seed": seed,
                "best": best,
                "mean_starts": round(statistics.mean(sub_vals), 4),
                "n_starts": len(sub_vals),
                "n_le_70": sum(1 for x in sub_vals if x <= 70 + 1e-12),
                "best_subseed": best_sub,
                "subs": ";".join(f"{v:g}" for v in sub_vals),
                "wall_s": round(wall, 3),
            }
        )
        print(
            f"== seed={seed} best={best:g} mean_starts={rows[-1]['mean_starts']} "
            f"n≤70={rows[-1]['n_le_70']}/{len(sub_vals)}"
        )

    out = ROOT / "results"
    csv_p = out / "fjsp-agv-j01-consistency-v3.csv"
    md = out / "fjsp-agv-j01-consistency-v3.md"
    with csv_p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    bests = [r["best"] for r in rows]
    n_seeds_le70 = sum(1 for b in bests if b <= 70 + 1e-12)
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    prior_mean = 73.3333
    prior_best = 70
    lines = [
        "# Jobset01 LNS-v3 multi-start consistency push",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_j01_consistency_v3.py'}`",
        f"- CSV: `{csv_p}`",
        f"- Outer seeds: {SEEDS}",
        f"- Per seed: {len(SUB_OFFSETS)} starts (offsets {SUB_OFFSETS}), "
        f"budget/start={BUDGET_PER_START}, v2-bootstrap={V2B}, n_restarts=3",
        f"- Operators: empty-travel ruin + crit machine×AGV rebind (same decoder)",
        f"- Wall total: {time.perf_counter() - t0:.1f}s",
        "",
        "## Headline",
        "",
        f"- **Best over seeds:** {min(bests):g}",
        f"- **Mean of per-seed bests:** {statistics.mean(bests):.4f}",
        f"- **#seeds with best ≤70:** {n_seeds_le70}/{len(SEEDS)}",
        f"- Prior multi-seed (single-start 110k): best {prior_best}, mean {prior_mean}",
        f"- Δ mean (lower better): {statistics.mean(bests) - prior_mean:+.4f}",
        "",
        "| seed | best | mean(starts) | #starts≤70 | best subseed | wall(s) |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['seed']} | **{r['best']:g}** | {r['mean_starts']} | "
            f"{r['n_le_70']}/{r['n_starts']} | {r['best_subseed']} | {r['wall_s']} |"
        )
    lines += [
        "",
        "## Honesty",
        "",
        "- Same travel-aware decoder; more search effort via multi-start + restarts.",
        "- Not Han official; not claimed identical budget to prior Table II single-start.",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}; seeds≤70={n_seeds_le70}/{len(SEEDS)} mean={statistics.mean(bests):.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
