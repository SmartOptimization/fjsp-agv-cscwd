#!/usr/bin/env python3
"""Smoke: load Bilge Jobset01 + Mk01, short GA, write results/fjsp-agv-smoke.md."""

from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import decode
from fjsp_agv.ga_v0 import GAConfig, random_chromosome, run_ga
from fjsp_agv.instance import default_bilge, default_mk


def run_one(label: str, inst, seed: int, pop: int, n_gen: int) -> dict:
    cfg = GAConfig(pop_size=pop, n_gen=n_gen, seed=seed, crossover_rate=0.9, mutation_rate=0.2)
    t0 = time.perf_counter()
    # baseline random sample
    import random

    rng = random.Random(seed)
    rand_best = min(decode(inst, random_chromosome(inst, rng)).cmax for _ in range(20))
    result = run_ga(inst, cfg)
    # re-decode best for sanity
    sched = decode(inst, result.best)
    assert abs(sched.cmax - result.best_cmax) < 1e-6
    elapsed = time.perf_counter() - t0
    return {
        "label": label,
        "name": inst.name,
        "n_jobs": inst.n_jobs,
        "n_machines": inst.n_machines,
        "n_agvs": inst.n_agvs,
        "n_ops": inst.n_ops,
        "jobset": inst.source_jobset,
        "layout": inst.source_layout,
        "seed": seed,
        "pop": pop,
        "n_gen": n_gen,
        "evaluations": result.evaluations,
        "random20_best": rand_best,
        "ga_cmax": result.best_cmax,
        "lb_proc": inst.max_min_processing(),
        "elapsed_s": elapsed,
        "history_tail": result.history[-5:],
    }


def main() -> int:
    rows = []
    rows.append(run_one("Bilge Jobset01 + Layout1", default_bilge("Jobset01", "Layout1"), seed=42, pop=40, n_gen=60))
    rows.append(run_one("Brandimarte Mk01 + Layout", default_mk("Mk01", "Layout"), seed=42, pop=40, n_gen=40))

    out = ROOT / "results" / "fjsp-agv-smoke.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    tz = ZoneInfo("Asia/Shanghai")
    now = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")

    lines = [
        "# FJSP-AGV smoke (GA v0)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Package: `{ROOT / 'src' / 'fjsp_agv'}`",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_smoke.py'}`",
        "- Solver: single-objective GA (POX/UX); **not** Han 2024 official; format = NSGA-II-FJSP-AGVs text.",
        "- Reference magnitude (third-party NSGA-II README example, Jobset01/Layout1, unseeded): makespan ≈ 73–75.",
        "",
        "## Results",
        "",
    ]
    for r in rows:
        lines += [
            f"### {r['label']}",
            "",
            f"| field | value |",
            f"|---|---|",
            f"| instance name | `{r['name']}` |",
            f"| sizes (J/M/AGV/ops) | {r['n_jobs']} / {r['n_machines']} / {r['n_agvs']} / {r['n_ops']} |",
            f"| jobset path | `{r['jobset']}` |",
            f"| layout path | `{r['layout']}` |",
            f"| seed / pop / gens | {r['seed']} / {r['pop']} / {r['n_gen']} |",
            f"| evaluations | {r['evaluations']} |",
            f"| proc-only LB (max job min-sum) | {r['lb_proc']:.4g} |",
            f"| best of 20 random | {r['random20_best']:.4g} |",
            f"| **GA Cmax** | **{r['ga_cmax']:.4g}** |",
            f"| wall time (s) | {r['elapsed_s']:.3f} |",
            f"| history (last 5 best) | {', '.join(f'{x:.4g}' for x in r['history_tail'])} |",
            "",
        ]
        print(f"{r['label']}: Cmax={r['ga_cmax']:.4g} (random20={r['random20_best']:.4g}, lb={r['lb_proc']:.4g})")

    lines += [
        "## Sanity checks performed",
        "",
        "- Chromosome re-decode matches reported Cmax.",
        "- Cmax ≥ processing-only job lower bound.",
        "- Travel times loaded non-negative (enforced in layout loader).",
        "",
        "## Notes for CSCWD / Beyond",
        "",
        "- Write root is `/workspace/fjsp-agv-cscwd/` only; combo-b SFJSP tree untouched.",
        "- Bilge dump in NSGA-II-FJSP-AGVs is missing Jobset03/06/10; experiment matrix uses available Jobsets + Mk01.",
        "",
    ]
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}")
    for r in rows:
        if r["ga_cmax"] + 1e-9 < r["lb_proc"]:
            print("FAIL: Cmax below processing LB", r["label"])
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
