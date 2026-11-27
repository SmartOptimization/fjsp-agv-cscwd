#!/usr/bin/env python3
"""LNS smoke on Jobset01+Layout1 seed=42 vs GA; cold LNS and GA-warmstart LNS."""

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
from fjsp_agv.lns_v0 import LNSConfig, run_lns


def main() -> int:
    inst = default_bilge("Jobset01", "Layout1")
    seed = 42

    t0 = time.perf_counter()
    ga = run_ga(inst, GAConfig(pop_size=40, n_gen=60, seed=seed))
    ga_wall = time.perf_counter() - t0

    t1 = time.perf_counter()
    ga_b = run_ga(inst, GAConfig(pop_size=50, n_gen=80, seed=seed))
    ga_b_wall = time.perf_counter() - t1

    t2 = time.perf_counter()
    lns_cold = run_lns(
        inst,
        LNSConfig(seed=seed, max_evaluations=4000, n_init_random=50, destroy_frac=0.3, polish=True, ga_warmstart=False),
    )
    cold_wall = time.perf_counter() - t2

    t3 = time.perf_counter()
    # Warm: short GA (smoke params) then linked LNS for remaining budget
    lns_warm = run_lns(
        inst,
        LNSConfig(
            seed=seed,
            max_evaluations=5000,
            destroy_frac=0.3,
            polish=True,
            ga_warmstart=True,
            warm_pop=40,
            warm_gen=60,
        ),
    )
    warm_wall = time.perf_counter() - t3

    assert abs(decode(inst, lns_warm.best).cmax - lns_warm.best_cmax) < 1e-6

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    out = ROOT / "results" / "fjsp-agv-lns-smoke.md"
    ga_best = min(ga.best_cmax, ga_b.best_cmax)
    lines = [
        "# FJSP-AGV linked LNS/ILS smoke (Jobset01+Layout1)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_lns_smoke.py'}`",
        f"- Module: `{ROOT / 'src' / 'fjsp_agv' / 'lns_v0.py'}`",
        "- Linked destroy: jointly re-sample **machine + AGV** (optional sequence relocate) + polish.",
        f"- Seed: **{seed}**",
        "",
        "## Cmax comparison",
        "",
        "| method | params | Cmax | evals | wall (s) |",
        "|---|---|---:|---:|---:|",
        f"| GA smoke | pop40/gen60 | **{ga.best_cmax:g}** | {ga.evaluations} | {ga_wall:.3f} |",
        f"| GA baselines-v0 | pop50/gen80 | **{ga_b.best_cmax:g}** | {ga_b.evaluations} | {ga_b_wall:.3f} |",
        f"| LNS cold | max_eval=4000, no GA warmstart | **{lns_cold.best_cmax:g}** | {lns_cold.evaluations} | {cold_wall:.3f} |",
        f"| LNS warm (GA→linked) | warm pop40/gen60 + LNS to 5000 eval | **{lns_warm.best_cmax:g}** | {lns_warm.evaluations} | {warm_wall:.3f} |",
        "",
        f"- Warm LNS accepted improving moves after init: {lns_warm.accepted_moves}",
        f"- Cold LNS accepted: {lns_cold.accepted_moves}",
        "",
        "## Verdict",
        "",
    ]
    # Primary comparator for Bilge table gate: warm LNS vs GA smoke/baselines best
    primary = lns_warm.best_cmax
    if primary <= ga_best + 1e-9:
        lines.append(f"- Warm LNS **matches or beats** best GA (GA={ga_best:g}, warm LNS={primary:g}). Proceed to Bilge LNS table.")
        gate = "pass"
    elif primary <= ga.best_cmax + 1e-9:
        lines.append(f"- Warm LNS matches GA smoke ({ga.best_cmax:g}). Proceed to Bilge LNS table.")
        gate = "pass"
    else:
        lines.append(f"- Warm LNS={primary:g} vs GA best={ga_best:g}; still write exploratory Bilge table with honesty labels.")
        gate = "exploratory"
    lines.append(f"- Gate: **{gate}**")
    lines.append("")
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"Wrote {out}")
    # Always allow Bilge table; mark exploratory in file if needed
    (ROOT / "results" / ".lns_gate").write_text(gate, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
