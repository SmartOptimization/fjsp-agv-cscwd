#!/usr/bin/env python3
"""Multi-instance GA v0 baseline table (Bilge Jobsets × Layout1 + Mk01)."""

from __future__ import annotations

import csv
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import decode
from fjsp_agv.ga_v0 import GAConfig, random_chromosome, run_ga
from fjsp_agv.instance import load_nsga_instance

BILGE = ROOT / "data/instances/Bilge"
BRAND = ROOT / "data/instances/Brandimarte"


def discover_jobsets(directory: Path) -> list[str]:
    names = sorted(p.stem for p in directory.glob("Jobset*.txt"))
    return names


def eval_instance(
    label: str,
    dataset_dir: Path,
    instance_name: str,
    layout_name: str,
    *,
    seed: int,
    pop: int,
    n_gen: int,
    random_samples: int = 20,
) -> dict:
    inst = load_nsga_instance(dataset_dir, instance_name, layout_name)
    rng = random.Random(seed)
    t0 = time.perf_counter()
    random_best = min(
        decode(inst, random_chromosome(inst, rng)).cmax for _ in range(random_samples)
    )
    cfg = GAConfig(
        pop_size=pop,
        n_gen=n_gen,
        seed=seed,
        crossover_rate=0.9,
        mutation_rate=0.2,
    )
    result = run_ga(inst, cfg)
    sched = decode(inst, result.best)
    assert abs(sched.cmax - result.best_cmax) < 1e-6
    elapsed = time.perf_counter() - t0
    row = {
        "label": label,
        "instance": inst.name,
        "family": dataset_dir.name,
        "jobset": instance_name,
        "layout": layout_name,
        "n_jobs": inst.n_jobs,
        "n_machines": inst.n_machines,
        "n_agvs": inst.n_agvs,
        "n_ops": inst.n_ops,
        "seed": seed,
        "pop": pop,
        "n_gen": n_gen,
        "evaluations": result.evaluations,
        "proc_lb": round(inst.max_min_processing(), 6),
        "random20_best": round(random_best, 6),
        "ga_cmax": round(result.best_cmax, 6),
        "wall_s": round(elapsed, 4),
        "jobset_path": inst.source_jobset,
        "layout_path": inst.source_layout,
        "ok": result.best_cmax + 1e-9 >= inst.max_min_processing(),
    }
    print(
        f"{label}: Cmax={row['ga_cmax']} random20={row['random20_best']} "
        f"lb={row['proc_lb']} wall={row['wall_s']}s ops={row['n_ops']}"
    )
    return row


def main() -> int:
    seed = 42
    # Modest bump vs smoke (smoke: pop40/gen60 Bilge, pop40/gen40 Mk01)
    bilge_pop, bilge_gen = 50, 80
    mk_pop, mk_gen = 60, 100

    rows: list[dict] = []
    failures: list[str] = []

    jobsets = discover_jobsets(BILGE)
    layouts = sorted(p.stem for p in BILGE.glob("Layout*.txt"))
    print(f"Discovered Jobsets: {jobsets}")
    print(f"Discovered Layouts: {layouts}")
    print(f"Protocol: each Jobset × Layout1, seed={seed}, pop={bilge_pop}, n_gen={bilge_gen}")

    layout1 = "Layout1"
    if layout1 not in layouts:
        print("ERROR: Layout1 missing")
        return 1

    for js in jobsets:
        try:
            rows.append(
                eval_instance(
                    f"{js}+{layout1}",
                    BILGE,
                    js,
                    layout1,
                    seed=seed,
                    pop=bilge_pop,
                    n_gen=bilge_gen,
                )
            )
        except Exception as exc:  # noqa: BLE001 — collect per-instance failures
            msg = f"{js}+{layout1}: {type(exc).__name__}: {exc}"
            print("FAIL", msg)
            failures.append(msg)

    # Mk01 larger budget
    try:
        rows.append(
            eval_instance(
                "Mk01+Layout",
                BRAND,
                "Mk01",
                "Layout",
                seed=seed,
                pop=mk_pop,
                n_gen=mk_gen,
            )
        )
    except Exception as exc:  # noqa: BLE001
        msg = f"Mk01+Layout: {type(exc).__name__}: {exc}"
        print("FAIL", msg)
        failures.append(msg)

    # Jobset01 sanity vs smoke band
    j01 = next((r for r in rows if r["jobset"] == "Jobset01"), None)
    if j01 and not (70 <= j01["ga_cmax"] <= 95):
        failures.append(
            f"Jobset01 Cmax={j01['ga_cmax']} outside expected ~74 band (70–95 with this budget)"
        )

    results_dir = ROOT / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    csv_path = results_dir / "fjsp-agv-baselines-v0.csv"
    md_path = results_dir / "fjsp-agv-baselines-v0.md"

    fieldnames = [
        "label",
        "family",
        "jobset",
        "layout",
        "n_jobs",
        "n_machines",
        "n_agvs",
        "n_ops",
        "seed",
        "pop",
        "n_gen",
        "evaluations",
        "proc_lb",
        "random20_best",
        "ga_cmax",
        "wall_s",
        "jobset_path",
        "layout_path",
        "ok",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    tz = ZoneInfo("Asia/Shanghai")
    now = datetime.now(tz).strftime("%Y-%m-%d %H:%M:%S %Z")
    lines = [
        "# FJSP-AGV baselines v0 (GA, single-objective Cmax)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_baselines_v0.py'}`",
        f"- CSV: `{csv_path}`",
        f"- Package: `{ROOT / 'src' / 'fjsp_agv'}`",
        "- Solver: GA v0 (POX/UX); **not** Han 2024 official.",
        "- Instance format: NSGA-II-FJSP-AGVs text (copied under `data/instances/`).",
        "- Third-party NSGA-II README magnitude for Jobset01/Layout1 (unseeded): ≈73–75.",
        "",
        "## Protocol",
        "",
        f"- Seed: **{seed}**",
        f"- Bilge: each available `Jobset*` × **Layout1**; pop={bilge_pop}, n_gen={bilge_gen}, cr=0.9, mu=0.2",
        f"- Mk01: Layout; pop={mk_pop}, n_gen={mk_gen} (slightly larger than smoke)",
        "- Also report best of 20 random chromosomes (same seed stream start) and processing-only LB",
        f"- Available Bilge Jobsets in dump: {', '.join(jobsets)} (03/06/10 missing upstream)",
        f"- Available Bilge Layouts: {', '.join(layouts)}",
        "",
        "## Results",
        "",
        "| instance | J/M/AGV/ops | proc LB | random20 | **GA Cmax** | evals | wall (s) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        sizes = f"{r['n_jobs']}/{r['n_machines']}/{r['n_agvs']}/{r['n_ops']}"
        lines.append(
            f"| {r['label']} | {sizes} | {r['proc_lb']:g} | {r['random20_best']:g} | "
            f"**{r['ga_cmax']:g}** | {r['evaluations']} | {r['wall_s']} |"
        )

    lines += [
        "",
        "## Paths",
        "",
    ]
    for r in rows:
        lines.append(f"- `{r['label']}`: `{r['jobset_path']}` + `{r['layout_path']}`")

    lines += [
        "",
        "## Failures / notes",
        "",
    ]
    if failures:
        for fmsg in failures:
            lines.append(f"- FAIL: {fmsg}")
    else:
        lines.append("- None.")
    lines.append("")
    lines.append(
        "Honesty: numbers are self reimplementation under fixed seed; "
        "cite third-party NSGA-II only as reference magnitude, never as Han official."
    )
    lines.append("")

    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md_path}")
    print(f"Wrote {csv_path}")
    if failures:
        print("FAILURES:")
        for fmsg in failures:
            print(" ", fmsg)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
