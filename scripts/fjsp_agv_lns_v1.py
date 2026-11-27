#!/usr/bin/env python3
"""LNS v1 vs GA on Bilge Jobset*+Layout1 + Mk01 (seed=42)."""

from __future__ import annotations

import csv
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


def main() -> int:
    seed = 42
    rows = []
    jobsets = sorted(p.stem for p in BILGE.glob("Jobset*.txt"))
    tasks = [(js, "Layout1", BILGE, 50, 80, 10000) for js in jobsets]
    tasks.append(("Mk01", "Layout", BRAND, 60, 100, 15000))

    for name, layout, d, pop, ngen, budget in tasks:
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
        # Also a cold run with same budget for Bilge only (skip Mk if slow — still run)
        t2 = time.perf_counter()
        cold_budget = min(budget, 8000 if name != "Mk01" else 12000)
        cold = run_lns_v1(
            inst,
            LNS1Config(
                seed=seed,
                max_evaluations=cold_budget,
                ga_warmstart=False,
                n_init_random=80,
                greedy_repair=True,
                critical_bias=0.9,
            ),
        )
        cold_wall = time.perf_counter() - t2
        rows.append(
            {
                "label": f"{name}+{layout}",
                "seed": seed,
                "ga_cmax": ga.best_cmax,
                "lns_v1_warm_cmax": lns.best_cmax,
                "delta_warm": round(lns.best_cmax - ga.best_cmax, 6),
                "lns_v1_warm_accepted": lns.accepted_moves,
                "lns_v1_warm_evals": lns.evaluations,
                "lns_v1_cold_cmax": cold.best_cmax,
                "delta_cold": round(cold.best_cmax - ga.best_cmax, 6),
                "lns_v1_cold_accepted": cold.accepted_moves,
                "ga_wall_s": round(ga_wall, 4),
                "warm_wall_s": round(lns_wall, 4),
                "cold_wall_s": round(cold_wall, 4),
                "budget": budget,
            }
        )
        print(
            f"{name}+{layout}: GA={ga.best_cmax:g} warm={lns.best_cmax:g} "
            f"Δw={lns.best_cmax-ga.best_cmax:+g} (acc={lns.accepted_moves}) "
            f"cold={cold.best_cmax:g} Δc={cold.best_cmax-ga.best_cmax:+g}"
        )

    out_dir = ROOT / "results"
    csv_path = out_dir / "fjsp-agv-lns-v1.csv"
    md_path = out_dir / "fjsp-agv-lns-v1.md"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    strict = [r for r in rows if r["delta_warm"] < -1e-12]
    lines = [
        "# FJSP-AGV LNS v1 (critical-path destroy) vs GA — seed 42",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_lns_v1.py'}`",
        f"- CSV: `{csv_path}`",
        "- Warm: GA baselines-v0 pop/gen warmstart + critical linked LNS for remaining evals",
        "- Cold: multi-start random + critical LNS (no GA)",
        "- Destroy prefers ops on decoded Cmax-critical chain; repair = linked machine×AGV greedy",
        "",
        "| instance | GA | LNS v1 warm | Δwarm | acc | LNS v1 cold | Δcold |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['label']} | {r['ga_cmax']:g} | **{r['lns_v1_warm_cmax']:g}** | "
            f"{r['delta_warm']:+g} | {r['lns_v1_warm_accepted']} | "
            f"{r['lns_v1_cold_cmax']:g} | {r['delta_cold']:+g} |"
        )
    lines += [
        "",
        f"- Strict warm improvements (Δ<0): **{len(strict)}/{len(rows)}**"
        + (f" → {', '.join(r['label'] for r in strict)}" if strict else " (none)"),
        "- Self reimplementation; not Han official.",
        "",
    ]
    if not strict:
        lines += [
            "## Note on no strict gains",
            "",
            "Critical-path destroy correctly identifies binding ops, but under these budgets the",
            "GA elite may already sit in a tight local basin where linked machine×AGV reassignment",
            "of critical ops does not reduce Cmax. Sequence neighborhood on critical ops is light",
            "(single relocate). Stronger multi-op sequence rebuild remains future work.",
            "",
        ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
