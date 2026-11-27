#!/usr/bin/env python3
"""LNS v0 (GA warmstart + linked destroy) on Bilge+Mk01, seed=42."""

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
from fjsp_agv.lns_v0 import LNSConfig, run_lns

BILGE = ROOT / "data/instances/Bilge"
BRAND = ROOT / "data/instances/Brandimarte"


def main() -> int:
    seed = 42
    rows = []
    jobsets = sorted(p.stem for p in BILGE.glob("Jobset*.txt"))
    tasks = [(js, "Layout1", BILGE, 50, 80, 5000) for js in jobsets]
    tasks.append(("Mk01", "Layout", BRAND, 60, 100, 8000))

    for name, layout, d, pop, ngen, budget in tasks:
        inst = load_nsga_instance(d, name, layout)
        t0 = time.perf_counter()
        ga = run_ga(inst, GAConfig(pop_size=pop, n_gen=ngen, seed=seed))
        ga_wall = time.perf_counter() - t0
        t1 = time.perf_counter()
        lns = run_lns(
            inst,
            LNSConfig(
                seed=seed,
                max_evaluations=budget,
                destroy_frac=0.3,
                polish=True,
                ga_warmstart=True,
                warm_pop=pop,
                warm_gen=ngen,
            ),
        )
        lns_wall = time.perf_counter() - t1
        rows.append(
            {
                "label": f"{name}+{layout}",
                "jobset": name,
                "layout": layout,
                "seed": seed,
                "ga_cmax": ga.best_cmax,
                "ga_evals": ga.evaluations,
                "ga_wall_s": round(ga_wall, 4),
                "lns_cmax": lns.best_cmax,
                "lns_evals": lns.evaluations,
                "lns_wall_s": round(lns_wall, 4),
                "lns_accepted": lns.accepted_moves,
                "delta_lns_minus_ga": round(lns.best_cmax - ga.best_cmax, 6),
                "budget": budget,
                "warm_pop": pop,
                "warm_gen": ngen,
            }
        )
        print(
            f"{name}+{layout}: GA={ga.best_cmax:g} LNS={lns.best_cmax:g} "
            f"delta={lns.best_cmax - ga.best_cmax:+g} accepted={lns.accepted_moves}"
        )

    out_dir = ROOT / "results"
    csv_path = out_dir / "fjsp-agv-lns-v0.csv"
    md_path = out_dir / "fjsp-agv-lns-v0.md"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    wins = sum(1 for r in rows if r["lns_cmax"] <= r["ga_cmax"] + 1e-12)
    improve = sum(1 for r in rows if r["lns_cmax"] + 1e-12 < r["ga_cmax"])
    lines = [
        "# FJSP-AGV linked LNS/ILS v0 vs GA (seed 42)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_lns_v0.py'}`",
        f"- CSV: `{csv_path}`",
        "- LNS = **GA warmstart** (baselines-v0 pop/gen) + linked machine–AGV destroy/repair/polish for remaining eval budget",
        "- Bilge budget=5000 eval; Mk01 budget=8000 eval",
        "",
        "| instance | GA Cmax | LNS Cmax | Δ(LNS−GA) | LNS accepted | LNS evals |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['label']} | {r['ga_cmax']:g} | **{r['lns_cmax']:g}** | "
            f"{r['delta_lns_minus_ga']:+g} | {r['lns_accepted']} | {r['lns_evals']} |"
        )
    lines += [
        "",
        f"- LNS ≤ GA: **{wins}/{len(rows)}**; LNS strict improve: **{improve}/{len(rows)}** (seed 42).",
        "- Self reimplementation; not Han official.",
        "",
    ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
