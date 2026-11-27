#!/usr/bin/env python3
"""Paired LNS v4 vs v4.1 polish on one LNS3 elite per Table II seed.

v4.1 adds a plateau archive (equal-Cmax walks), brief +1 escapes, and
critical-machine / critical-reinsert operators. Same 30k polish budget,
Exact-oracle-free. Writes only under /workspace/fjsp-agv-cscwd/.
Not Han official.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3
from fjsp_agv.lns_v4 import LNS4Config, polish_both

BILGE = ROOT / "data/instances/Bilge"
SEEDS = [1, 2, 3, 4, 5, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
N_WORKERS = 4

V3_PUB_BEST = {
    "Jobset01+Layout1": 70.0,
    "Jobset02+Layout1": 74.0,
    "Jobset04+Layout1": 72.0,
    "Jobset05+Layout1": 61.0,
    "Jobset07+Layout1": 82.0,
    "Jobset08+Layout1": 95.0,
    "Jobset09+Layout1": 82.0,
}
V3_PUB_MEAN = {
    "Jobset01+Layout1": 73.3333,
    "Jobset02+Layout1": 75.6667,
    "Jobset04+Layout1": 72.8333,
    "Jobset05+Layout1": 61.6667,
    "Jobset07+Layout1": 84.5,
    "Jobset08+Layout1": 100.333,
    "Jobset09+Layout1": 85.0,
}
EXACT = {
    "Jobset01+Layout1": 70.0,
    "Jobset02+Layout1": 74.0,
    "Jobset04+Layout1": 72.0,
    "Jobset05+Layout1": 59.0,
    "Jobset07+Layout1": 81.0,
    "Jobset08+Layout1": 91.0,
    "Jobset09+Layout1": 82.0,
}
# Six-seed NSGA max_fe=10000 bests (nsga2-multiseed-v1)
NSGA6 = {
    "Jobset01+Layout1": 70.0,
    "Jobset02+Layout1": 74.0,
    "Jobset04+Layout1": 72.0,
    "Jobset05+Layout1": 60.0,
    "Jobset07+Layout1": 83.0,
    "Jobset08+Layout1": 96.0,
    "Jobset09+Layout1": 85.0,
}


def run_one(jobset: str, seed: int, struct_budget: int) -> dict:
    inst = load_nsga_instance(BILGE, jobset, "Layout1")
    t0 = time.perf_counter()
    v3 = run_lns_v3(
        inst,
        LNS3Config(
            seed=seed,
            max_evaluations=110000,
            v2_budget=40000,
            v1_budget=10000,
            ga_warmstart=True,
            warm_pop=50,
            warm_gen=80,
        ),
    )
    t_v3 = time.perf_counter()
    both = polish_both(inst, v3.best, seed, budget=struct_budget)
    wall = time.perf_counter() - t0
    label = f"{jobset}+Layout1"
    _, c4, u4 = both["v4"]
    _, c41, u41 = both["v41"]
    # elitist vs this-run LNS3
    if c4 > v3.best_cmax + 1e-12:
        c4 = float(v3.best_cmax)
    if c41 > v3.best_cmax + 1e-12:
        c41 = float(v3.best_cmax)
    exact = EXACT[label]
    return {
        "label": label,
        "jobset": jobset,
        "layout": "Layout1",
        "seed": seed,
        "lns3_cmax": float(v3.best_cmax),
        "v4_cmax": float(c4),
        "v41_cmax": float(c41),
        "delta_v4_vs_v3": float(c4 - v3.best_cmax),
        "delta_v41_vs_v3": float(c41 - v3.best_cmax),
        "delta_v41_vs_v4": float(c41 - c4),
        "v4_improves_v3": bool(c4 + 1e-12 < v3.best_cmax),
        "v41_improves_v3": bool(c41 + 1e-12 < v3.best_cmax),
        "v41_improves_v4": bool(c41 + 1e-12 < c4),
        "lns3_evals": int(v3.evaluations),
        "v4_polish_evals": int(u4),
        "v41_polish_evals": int(u41),
        "wall_s": round(wall, 4),
        "v3_wall_s": round(t_v3 - t0, 4),
        "exact": exact,
        "v4_hit_exact": bool(c4 <= exact + 1e-9),
        "v41_hit_exact": bool(c41 <= exact + 1e-9),
    }


def summarize(raw, jobsets, seeds):
    summary = []
    for js in jobsets:
        label = f"{js}+Layout1"
        rows = [r for r in raw if r["label"] == label]
        if not rows:
            continue
        v3_vals = [r["lns3_cmax"] for r in rows]
        v4_vals = [r["v4_cmax"] for r in rows]
        v41_vals = [r["v41_cmax"] for r in rows]
        summary.append(
            {
                "label": label,
                "n_seeds": len(rows),
                "exact": EXACT[label],
                "nsga6_best": NSGA6[label],
                "v3_pub_best": V3_PUB_BEST[label],
                "v3_pub_mean": V3_PUB_MEAN[label],
                "v3_run_best": min(v3_vals),
                "v3_run_mean": round(statistics.mean(v3_vals), 4),
                "v4_best": min(v4_vals),
                "v4_mean": round(statistics.mean(v4_vals), 4),
                "v41_best": min(v41_vals),
                "v41_mean": round(statistics.mean(v41_vals), 4),
                "mean_delta_v41_vs_v3pub": round(statistics.mean(v41_vals) - V3_PUB_MEAN[label], 4),
                "mean_delta_v41_vs_v3run": round(statistics.mean(v41_vals) - statistics.mean(v3_vals), 4),
                "mean_delta_v41_vs_v4": round(statistics.mean(v41_vals) - statistics.mean(v4_vals), 4),
                "n_v4_improve_v3": sum(1 for r in rows if r["v4_improves_v3"]),
                "n_v41_improve_v3": sum(1 for r in rows if r["v41_improves_v3"]),
                "n_v41_improve_v4": sum(1 for r in rows if r["v41_improves_v4"]),
                "n_v4_exact": sum(1 for r in rows if r["v4_hit_exact"]),
                "n_v41_exact": sum(1 for r in rows if r["v41_hit_exact"]),
                "v41_minus_nsga6": min(v41_vals) - NSGA6[label],
                "mean_wall_s": round(statistics.mean(r["wall_s"] for r in rows), 4),
            }
        )
    return summary


def paper_trigger(summary):
    reasons = []
    for s in summary:
        # Genuine v41-vs-v4 or v41-vs-this-run-LNS3 gains only (not LNS3-alone bests).
        if s["n_v41_improve_v4"] > 0 or s["mean_delta_v41_vs_v4"] <= -1e-12:
            if s["label"] == "Jobset05+Layout1" and s["n_v41_exact"] > s["n_v4_exact"]:
                reasons.append(
                    f"J05 v41 Exact-hit {s['n_v41_exact']}/{s['n_seeds']} "
                    f"(v4 {s['n_v4_exact']}/{s['n_seeds']}); best {s['v41_best']:g}"
                )
            if s["v41_best"] + 1e-12 < s["v4_best"]:
                reasons.append(f"{s['label']} best v4 {s['v4_best']:g}→v41 {s['v41_best']:g}")
            if s["mean_delta_v41_vs_v4"] <= -0.5 - 1e-12:
                reasons.append(f"{s['label']} mean Δv41-v4={s['mean_delta_v41_vs_v4']:+.4f}")
            if (
                s["v41_minus_nsga6"] < -1e-12
                and s["v41_best"] + 1e-12 < s["v3_pub_best"]
                and s["n_v41_improve_v4"] > 0
            ):
                reasons.append(
                    f"{s['label']} v41 best {s['v41_best']:g} beats NSGA6 {s['nsga6_best']:g} "
                    f"and Table II {s['v3_pub_best']:g} (v41 improved {s['n_v41_improve_v4']}/{s['n_seeds']} vs v4)"
                )
    uniq = []
    for r in reasons:
        if r not in uniq:
            uniq.append(r)
    return bool(uniq), uniq


def write_md(path, now, wall, workers, jobsets, seeds, budget, triggered, reasons, summary, raw, paths):
    lines = [
        "# Multi-seed LNS v4.1 (plateau-aware struct polish) vs LNS v4",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_lns_v41_multiseed.py'}`",
        f"- Source: `{ROOT / 'src' / 'fjsp_agv' / 'lns_v4.py'}` (`struct_polish_v41`)",
        f"- Raw CSV: `{paths['raw_csv']}`",
        f"- Summary CSV: `{paths['sum_csv']}`",
        f"- JSON: `{paths['js']}`",
        f"- Seeds: {seeds}",
        f"- Jobsets: {jobsets}",
        "- Method: one LNS v3 protocol run (110k, v2-boot 40k) per seed, then **paired**",
        f"  Exact-oracle-free polish ({budget} evals each): published LNS v4 (elitist-from-best)",
        "  vs LNS v4.1 (sticky 0/1-break partition search, equal-Cmax elite pool, brief +1 escapes, critical-machine escape",
        "  and critical reinsert). No CP chromosome, no Hamming-to-Exact guide.",
        f"- Wall total: {wall:.1f}s  workers={workers}",
        f"- Paper trigger: **{triggered}**"
        + (f" ({'; '.join(reasons)})" if reasons else ""),
        "",
        "## Summary",
        "",
        "| instance | Exact | NSGA6 | v3 pub best/mean | v3 run best/mean | v4 best/mean | v41 best/mean | Δmean v41−v4 | v41 improve v3 | v41 Exact-hit | v41−NSGA6 | mean wall (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['label']} | {s['exact']:g} | {s['nsga6_best']:g} | "
            f"{s['v3_pub_best']:g}/{s['v3_pub_mean']:g} | "
            f"{s['v3_run_best']:g}/{s['v3_run_mean']:g} | "
            f"**{s['v4_best']:g}**/{s['v4_mean']:g} | "
            f"**{s['v41_best']:g}**/{s['v41_mean']:g} | "
            f"{s['mean_delta_v41_vs_v4']:+g} | "
            f"{s['n_v41_improve_v3']}/{s['n_seeds']} | "
            f"{s['n_v41_exact']}/{s['n_seeds']} | "
            f"{s['v41_minus_nsga6']:+g} | {s['mean_wall_s']:g} |"
        )
    lines += [
        "",
        "## Per-seed LNS3 / v4 / v4.1",
        "",
        "| instance | seed | LNS3 | v4 | v41 | Δv41−v3 | Δv41−v4 | v41 Exact | wall (s) |",
        "|---|---:|---:|---:|---:|---:|---:|:---:|---:|",
    ]
    for r in raw:
        lines.append(
            f"| {r['label']} | {r['seed']} | {r['lns3_cmax']:g} | {r['v4_cmax']:g} | "
            f"{r['v41_cmax']:g} | {r['delta_v41_vs_v3']:+g} | {r['delta_v41_vs_v4']:+g} | "
            f"{'yes' if r['v41_hit_exact'] else 'no'} | {r['wall_s']:g} |"
        )
    lines += [
        "",
        "## Honesty",
        "",
        "- Self reimplementation; **not** Han official.",
        "- Both polishes use no Exact/CP chromosome and no Hamming toward a CP guide.",
        "- LNS3 is run once per seed; v4 and v4.1 polish that same elite (paired).",
        "- Returned Cmax is elitist vs this-run LNS3. Table II stays frozen unless a",
        "  separately justified protocol rewrite is approved (bit-stability v1).",
        "- NSGA6 column is six-seed third-party NSGA-II [4] best at max_fe=10000",
        "  (`results/fjsp-agv-nsga2-multiseed-v1.md`), not Han [1].",
        "- No EasyChair / no PR #1 / no Mk01 thrash / no writes outside this project.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobsets", nargs="+", default=JOBSETS)
    ap.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    ap.add_argument("--workers", type=int, default=N_WORKERS)
    ap.add_argument("--struct-budget", type=int, default=30000)
    ap.add_argument("--tag", default="v41")
    args = ap.parse_args(argv)

    jobsets = args.jobsets
    seeds = args.seeds
    workers = args.workers
    budget = args.struct_budget
    tag = args.tag

    out = ROOT / "results"
    out.mkdir(parents=True, exist_ok=True)
    stem = f"fjsp-agv-lns-{tag}-multiseed"
    log_path = out / f"{stem}-console.log"
    tasks = [(js, seed) for js in jobsets for seed in seeds]
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    header = (
        f"lns-{tag}-multiseed start {now}\n"
        f"jobsets={jobsets} seeds={seeds} n={len(tasks)} workers={workers}\n"
        f"budgets: LNS3=110k (v2boot=40k) + paired polish v4/v41={budget}; no Exact oracle\n"
    )
    print(header, end="", flush=True)
    log_path.write_text(header, encoding="utf-8")

    raw: list[dict] = []
    t_all = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(run_one, js, seed, budget): (js, seed) for js, seed in tasks}
        for fut in as_completed(futs):
            js, seed = futs[fut]
            row = fut.result()
            raw.append(row)
            line = (
                f"{row['label']} seed={seed}: LNS3={row['lns3_cmax']:g} "
                f"v4={row['v4_cmax']:g} v41={row['v41_cmax']:g} "
                f"Δ41-3={row['delta_v41_vs_v3']:+g} Δ41-4={row['delta_v41_vs_v4']:+g} "
                f"hit41={row['v41_hit_exact']} wall={row['wall_s']:.2f}s\n"
            )
            print(line, end="", flush=True)
            with log_path.open("a", encoding="utf-8") as f:
                f.write(line)

    raw.sort(key=lambda r: (jobsets.index(r["jobset"]), seeds.index(r["seed"])))
    summary = summarize(raw, jobsets, seeds)
    triggered, reasons = paper_trigger(summary)
    wall = time.perf_counter() - t_all
    now2 = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")

    raw_csv = out / f"{stem}.csv"
    sum_csv = out / f"{stem}-summary.csv"
    md = out / f"{stem}.md"
    js_path = out / f"{stem}.json"
    with raw_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(raw[0].keys()))
        w.writeheader()
        w.writerows(raw)
    with sum_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)
    payload = {
        "generated": now2,
        "wall_s": wall,
        "triggered": triggered,
        "reasons": reasons,
        "seeds": seeds,
        "jobsets": jobsets,
        "struct_budget": budget,
        "summary": summary,
        "raw": raw,
    }
    js_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    write_md(
        md,
        now2,
        wall,
        workers,
        jobsets,
        seeds,
        budget,
        triggered,
        reasons,
        summary,
        raw,
        {"raw_csv": raw_csv, "sum_csv": sum_csv, "js": js_path},
    )
    footer = (
        f"done {now2} wall={wall:.1f}s trigger={triggered} reasons={reasons}\n"
        f"wrote {md}\n"
    )
    print(footer, end="", flush=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(footer)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
