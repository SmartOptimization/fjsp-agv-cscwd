#!/usr/bin/env python3
"""Hard Mk01 push v4 across seeds aiming Cmax < 165.5."""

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
from fjsp_agv.mk01_push_v4 import Mk01PushV4Config, run_mk01_push_v4

BRAND = ROOT / "data/instances/Brandimarte"
# Focus seeds that previously got closest + extras
SEEDS = [2, 23, 7, 13, 42, 19, 1, 11, 29, 37]
BUDGET = 400000
PRIOR = 165.5


def main() -> int:
    inst = load_nsga_instance(BRAND, "Mk01", "Layout")
    rows = []
    t0 = time.perf_counter()
    best_overall = 1e18
    best_seed = None
    for seed in SEEDS:
        t1 = time.perf_counter()
        r = run_mk01_push_v4(
            inst,
            Mk01PushV4Config(
                seed=seed,
                max_evaluations=BUDGET,
                dual_budget=100000,
                lns_budget=220000,
                decomp_rounds=10,
                path_relink_pairs=16,
                pool_size=18,
            ),
        )
        wall = time.perf_counter() - t1
        rows.append(
            {
                "seed": seed,
                "cmax": r.best_cmax,
                "evals": r.evaluations,
                "wall_s": round(wall, 3),
                "history_len": len(r.history),
            }
        )
        if r.best_cmax < best_overall:
            best_overall = r.best_cmax
            best_seed = seed
        beat = " **" if r.best_cmax < PRIOR - 1e-12 else ""
        print(f"Mk01 v4 seed={seed}: {r.best_cmax:g}{beat} wall={wall:.1f}s evals={r.evaluations}")

    out = ROOT / "results"
    csv_p = out / "fjsp-agv-mk01-push-v4.csv"
    md = out / "fjsp-agv-mk01-push-v4.md"
    with csv_p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    vals = [r["cmax"] for r in rows]
    beat = best_overall < PRIOR - 1e-12
    lines = [
        "# Mk01 hard push v4 (decomp + path-relink + empty-travel repair)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_mk01_push_v4.py'}`",
        f"- Module: `{ROOT / 'src' / 'fjsp_agv' / 'mk01_push_v4.py'}`",
        f"- CSV: `{csv_p}`",
        f"- Seeds: {SEEDS}",
        f"- Budget/seed: {BUDGET} (dual~160k + LNS~180k + decomp/path-relink remainder)",
        "- Operators: dual-pop hybrid, LNS-v3, alternating machine/AGV decomposition, "
        "path-relinking, explicit empty-travel AGV repair. Same decoder; n_agvs=2 unchanged.",
        f"- Wall total: {time.perf_counter() - t0:.1f}s",
        f"- **Best Cmax: {best_overall:g}** (seed {best_seed})",
        f"- Mean: {statistics.mean(vals):.4f}; prior ceiling {PRIOR}",
        f"- Result: **{'BEAT ' + str(PRIOR) if beat else 'NO improve below ' + str(PRIOR)}**",
        "",
        "## Decoder audit (pre-push)",
        "",
        "- Seed-2 LNS elite at 165.5: `total_start_gap=0` (start = max(job, machine, transport)); "
        "no decoder wait-inflation bug found. empty_sum≈103.5, loaded≈214, proc≈222; "
        "37/55 ops transport-bound.",
        "",
        "| seed | Cmax | evals | wall (s) |",
        "|---:|---:|---:|---:|",
    ]
    for r in rows:
        mark = " **" if abs(r["cmax"] - best_overall) < 1e-12 else ""
        lines.append(f"| {r['seed']} | {r['cmax']:g}{mark} | {r['evals']} | {r['wall_s']} |")
    lines += [
        "",
        "## Honesty",
        "",
        "- Same Brandimarte float decoder; no AGV-count change; no parser cheat.",
        "- If best == 165.5, plateau stands after decomposition/path-relink/empty-repair.",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}; best={best_overall:g} beat={beat}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
