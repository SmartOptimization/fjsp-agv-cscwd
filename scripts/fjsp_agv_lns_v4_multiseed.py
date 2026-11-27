#!/usr/bin/env python3
"""Multi-seed LNS v4 (v3 + structure-guided polish) vs published LNS v3.

Same Table II seeds {1,2,3,4,5,42} and LNS3 110k budget, plus 30k Exact-oracle-free
struct polish. Bilge Layout1 only. Writes only under /workspace/fjsp-agv-cscwd/.
Not Han official.
"""

from __future__ import annotations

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
from fjsp_agv.lns_v4 import LNS4Config, run_lns_v4

BILGE = ROOT / "data/instances/Bilge"
SEEDS = [1, 2, 3, 4, 5, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
N_WORKERS = 4  # leave headroom for combo-b job

# Published Table II LNS v3 protocol (results/fjsp-agv-lns-v3.md)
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
NSGA = {
    "Jobset01+Layout1": 74,
    "Jobset02+Layout1": 81,
    "Jobset04+Layout1": 72,
    "Jobset05+Layout1": 67,
    "Jobset07+Layout1": 92,
    "Jobset08+Layout1": 110,
    "Jobset09+Layout1": 87,
}


def run_one(jobset: str, seed: int) -> dict:
    inst = load_nsga_instance(BILGE, jobset, "Layout1")
    t0 = time.perf_counter()
    v4, v3 = run_lns_v4(
        inst,
        LNS4Config(
            seed=seed,
            v3_budget=110000,
            struct_budget=30000,
            v2_budget=40000,
            v1_budget=10000,
            ga_warmstart=True,
            warm_pop=50,
            warm_gen=80,
        ),
    )
    wall = time.perf_counter() - t0
    label = f"{jobset}+Layout1"
    return {
        "label": label,
        "jobset": jobset,
        "layout": "Layout1",
        "seed": seed,
        "lns3_cmax": float(v3.best_cmax),
        "lns4_cmax": float(v4.best_cmax),
        "delta_vs_v3_run": float(v4.best_cmax - v3.best_cmax),
        "strict_improve_vs_v3_run": bool(v4.best_cmax + 1e-12 < v3.best_cmax),
        "lns3_evals": int(v3.evaluations),
        "lns4_evals": int(v4.evaluations),
        "wall_s": round(wall, 4),
        "exact": EXACT[label],
        "hit_exact": bool(v4.best_cmax <= EXACT[label] + 1e-9),
    }


def paper_trigger(summary: list[dict]) -> tuple[bool, list[str]]:
    reasons = []
    by = {s["label"]: s for s in summary}
    j07 = by.get("Jobset07+Layout1")
    j08 = by.get("Jobset08+Layout1")
    j05 = by.get("Jobset05+Layout1")
    if j07 and (j07["lns4_best"] <= 81 + 1e-9 or j07["mean_delta_vs_v3pub"] <= -0.5):
        reasons.append(
            f"J07 best={j07['lns4_best']:g} meanΔ={j07['mean_delta_vs_v3pub']:+.4f}"
        )
    if j08 and (j08["lns4_best"] <= 93 + 1e-9 or j08["mean_delta_vs_v3pub"] <= -1.0):
        reasons.append(
            f"J08 best={j08['lns4_best']:g} meanΔ={j08['mean_delta_vs_v3pub']:+.4f}"
        )
    if j05 and (j05["lns4_best"] <= 59 + 1e-9 or j05["mean_delta_vs_v3pub"] <= -0.5):
        reasons.append(
            f"J05 best={j05['lns4_best']:g} meanΔ={j05['mean_delta_vs_v3pub']:+.4f}"
        )
    for s in summary:
        if s["lns4_best"] + 1e-12 < s["v3_pub_best"]:
            reasons.append(f"{s['label']} best {s['v3_pub_best']:g}→{s['lns4_best']:g}")
        if s["mean_delta_vs_v3pub"] <= -0.5 and s["label"] not in (
            "Jobset07+Layout1",
            "Jobset08+Layout1",
            "Jobset05+Layout1",
        ):
            reasons.append(f"{s['label']} meanΔ={s['mean_delta_vs_v3pub']:+.4f}")
    # unique
    uniq = []
    for r in reasons:
        if r not in uniq:
            uniq.append(r)
    return bool(uniq), uniq


def main() -> int:
    out = ROOT / "results"
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "fjsp-agv-lns-v4-multiseed-console.log"
    tasks = [(js, seed) for js in JOBSETS for seed in SEEDS]
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    header = (
        f"lns-v4-multiseed start {now}\n"
        f"jobsets={JOBSETS} seeds={SEEDS} n={len(tasks)} workers={N_WORKERS}\n"
        f"budgets: LNS3=110k (v2boot=40k) + struct polish=30k; no Exact oracle\n"
    )
    print(header, end="", flush=True)
    log_path.write_text(header, encoding="utf-8")

    raw: list[dict] = []
    t_all = time.perf_counter()
    with ProcessPoolExecutor(max_workers=N_WORKERS) as ex:
        futs = {ex.submit(run_one, js, seed): (js, seed) for js, seed in tasks}
        for fut in as_completed(futs):
            js, seed = futs[fut]
            row = fut.result()
            raw.append(row)
            line = (
                f"{row['label']} seed={seed}: LNS3={row['lns3_cmax']:g} "
                f"LNS4={row['lns4_cmax']:g} Δ={row['delta_vs_v3_run']:+g} "
                f"exact={row['exact']:g} hit={row['hit_exact']} wall={row['wall_s']:.2f}s\n"
            )
            print(line, end="", flush=True)
            with log_path.open("a", encoding="utf-8") as f:
                f.write(line)

    raw.sort(key=lambda r: (JOBSETS.index(r["jobset"]), SEEDS.index(r["seed"])))
    summary = []
    for js in JOBSETS:
        label = f"{js}+Layout1"
        rows = [r for r in raw if r["label"] == label]
        v3_vals = [r["lns3_cmax"] for r in rows]
        v4_vals = [r["lns4_cmax"] for r in rows]
        d_run = [r["delta_vs_v3_run"] for r in rows]
        n_imp = sum(1 for r in rows if r["strict_improve_vs_v3_run"])
        n_hit = sum(1 for r in rows if r["hit_exact"])
        v3_pub_best = V3_PUB_BEST[label]
        v3_pub_mean = V3_PUB_MEAN[label]
        v4_best = min(v4_vals)
        v4_mean = statistics.mean(v4_vals)
        summary.append(
            {
                "label": label,
                "n_seeds": len(rows),
                "exact": EXACT[label],
                "v3_pub_best": v3_pub_best,
                "v3_pub_mean": v3_pub_mean,
                "v3_run_best": min(v3_vals),
                "v3_run_mean": round(statistics.mean(v3_vals), 4),
                "lns4_best": v4_best,
                "lns4_mean": round(v4_mean, 4),
                "lns4_std": round(statistics.pstdev(v4_vals), 4) if len(v4_vals) > 1 else 0.0,
                "mean_delta_vs_v3pub": round(v4_mean - v3_pub_mean, 4),
                "best_delta_vs_v3pub": round(v4_best - v3_pub_best, 4),
                "mean_delta_vs_v3run": round(statistics.mean(d_run), 4),
                "n_strict_improve_vs_v3_run": n_imp,
                "n_exact_hit": n_hit,
                "nsga_cmax": NSGA[label],
                "lns4_best_minus_nsga": v4_best - NSGA[label],
                "mean_wall_s": round(statistics.mean(r["wall_s"] for r in rows), 4),
            }
        )

    triggered, reasons = paper_trigger(summary)
    wall = time.perf_counter() - t_all
    now2 = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")

    raw_csv = out / "fjsp-agv-lns-v4-multiseed.csv"
    sum_csv = out / "fjsp-agv-lns-v4-multiseed-summary.csv"
    md = out / "fjsp-agv-lns-v4-multiseed.md"
    js_path = out / "fjsp-agv-lns-v4-multiseed.json"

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
        "seeds": SEEDS,
        "summary": summary,
        "raw": raw,
    }
    js_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "# Multi-seed LNS v4 (LNS v3 + structure-guided polish)",
        "",
        f"- Generated: **{now2}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_lns_v4_multiseed.py'}`",
        f"- Source: `{ROOT / 'src' / 'fjsp_agv' / 'lns_v4.py'}`",
        f"- Raw CSV: `{raw_csv}`",
        f"- Summary CSV: `{sum_csv}`",
        f"- JSON: `{js_path}`",
        f"- Seeds: {SEEDS} (same Table II protocol set)",
        "- Method: LNS v4 = published LNS v3 protocol (110k, v2-boot 40k) then",
        "  Exact-oracle-free structure-guided polish (30k): sticky-chain machines,",
        "  travel+proc DP job paths, greedy AGV rendezvous, critical conflict-pair",
        "  remap, critical-chain window, mixed ruin-recreate / crit rebind.",
        "  No CP chromosome, no Hamming-to-Exact guide.",
        "- Elitist vs the internal LNS v3 run on the same seed.",
        f"- Wall total: {wall:.1f}s  workers={N_WORKERS}",
        f"- Paper trigger: **{triggered}**"
        + (f" ({'; '.join(reasons)})" if reasons else " (no Table II rewrite)"),
        "",
        "## Summary vs published LNS v3 + Exact + NSGA",
        "",
        "| instance | Exact | v3 best | v3 mean | v4 best | v4 mean | mean Δv3pub | best Δv3pub | #polish<v3 | Exact-hit | NSGA | v4−NSGA | mean wall (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['label']} | {s['exact']:g} | {s['v3_pub_best']:g} | {s['v3_pub_mean']:g} | "
            f"**{s['lns4_best']:g}** | {s['lns4_mean']:g} | {s['mean_delta_vs_v3pub']:+g} | "
            f"{s['best_delta_vs_v3pub']:+g} | **{s['n_strict_improve_vs_v3_run']}/{s['n_seeds']}** | "
            f"**{s['n_exact_hit']}/{s['n_seeds']}** | {s['nsga_cmax']:g} | "
            f"{s['lns4_best_minus_nsga']:+g} | {s['mean_wall_s']:g} |"
        )

    lines += [
        "",
        "## Per-seed LNS3 (this run) vs LNS4",
        "",
        "| instance | seed | LNS3 | LNS4 | Δ | Exact-hit | wall (s) |",
        "|---|---:|---:|---:|---:|:---:|---:|",
    ]
    for r in raw:
        lines.append(
            f"| {r['label']} | {r['seed']} | {r['lns3_cmax']:g} | {r['lns4_cmax']:g} | "
            f"{r['delta_vs_v3_run']:+g} | {'yes' if r['hit_exact'] else 'no'} | {r['wall_s']:g} |"
        )
    lines += [
        "",
        "## Honesty",
        "",
        "- Self reimplementation; **not** Han official.",
        "- Struct polish uses no Exact/CP chromosome and no Hamming toward a CP guide.",
        "- LNS v4 total effort is LNS3 110k **plus** 30k polish — not equal-eval vs Table II;",
        "  paired same-seed LNS3 is re-run at the published protocol and reported.",
        "- Internal LNS3 may differ slightly from published Table II cells (re-run variance",
        "  should be zero if deterministic); both v3_pub and v3_run columns are shown.",
        "- NSGA column from `fjsp-agv-nsga2-compare-v0` (seed 42, max_fe=10000).",
        "- Exact: Bilge Layout1 7/7 OPTIMAL (J07=81, J08=91, J05=59).",
        "- No EasyChair / no PR #1 / no Mk01 thrash / no writes outside this project.",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md} trigger={triggered} reasons={reasons} wall={wall:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
