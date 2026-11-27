#!/usr/bin/env python3
"""LNS v1 smoke: Jobset01+Layout1 seed=42 vs GA 74."""

from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import decode
from fjsp_agv.ga_v0 import GAConfig, run_ga
from fjsp_agv.instance import default_bilge
from fjsp_agv.lns_v1 import LNS1Config, run_lns_v1


def main() -> int:
    inst = default_bilge("Jobset01", "Layout1")
    seed = 42

    t0 = time.perf_counter()
    ga = run_ga(inst, GAConfig(pop_size=40, n_gen=60, seed=seed))
    ga_wall = time.perf_counter() - t0
    sched = decode(inst, ga.best)

    t1 = time.perf_counter()
    cold = run_lns_v1(
        inst,
        LNS1Config(seed=seed, max_evaluations=6000, n_init_random=60, ga_warmstart=False, greedy_repair=True),
    )
    cold_wall = time.perf_counter() - t1

    t2 = time.perf_counter()
    warm = run_lns_v1(
        inst,
        LNS1Config(
            seed=seed,
            max_evaluations=8000,
            ga_warmstart=True,
            warm_pop=40,
            warm_gen=60,
            greedy_repair=True,
            critical_bias=0.9,
        ),
    )
    warm_wall = time.perf_counter() - t2

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    out = ROOT / "results" / "fjsp-agv-lns-v1-smoke.md"
    lines = [
        "# FJSP-AGV LNS v1 smoke (critical-path destroy) — Jobset01+Layout1",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_lns_v1_smoke.py'}`",
        f"- Modules: `lns_v1.py`, `critical.py`",
        f"- Seed: **{seed}**",
        f"- GA elite critical globals: `{list(sched.critical_globals)}` (n={len(sched.critical_globals)})",
        "",
        "| method | Cmax | evals | accepted | wall (s) |",
        "|---|---:|---:|---:|---:|",
        f"| GA smoke pop40/gen60 | **{ga.best_cmax:g}** | {ga.evaluations} | — | {ga_wall:.3f} |",
        f"| LNS v1 cold | **{cold.best_cmax:g}** | {cold.evaluations} | {cold.accepted_moves} | {cold_wall:.3f} |",
        f"| LNS v1 warm (GA→critical LNS) | **{warm.best_cmax:g}** | {warm.evaluations} | {warm.accepted_moves} | {warm_wall:.3f} |",
        "",
        f"- Δ(warm−GA) = **{warm.best_cmax - ga.best_cmax:+g}**",
        f"- Δ(cold−GA) = **{cold.best_cmax - ga.best_cmax:+g}**",
        "",
    ]
    if warm.best_cmax + 1e-12 < ga.best_cmax:
        lines.append("- **Strict improve** over GA smoke on Jobset01.")
    elif abs(warm.best_cmax - ga.best_cmax) <= 1e-12:
        lines.append("- Warm LNS v1 matches GA smoke; no strict improve on this instance/seed.")
    else:
        lines.append("- Warm LNS v1 worse than GA (unexpected if warmstart preserves elite).")
    lines.append("")
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print("Wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
