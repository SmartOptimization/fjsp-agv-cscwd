#!/usr/bin/env python3
"""Multi-seed + higher-budget third-party NSGA-II makespan check (v1).

READ-ONLY baseline tree. Writes only under /workspace/fjsp-agv-cscwd/results/.
Arms:
  A) protocol: seeds {1,2,3,4,5,42}, max_fe=10000 (same as compare-v0)
  B) wall-band: same seeds, max_fe=25000 (~2.5x FE, aimed near LNS3 wall)
Not Han official. No Gantt. No writes into combo-b.
"""

from __future__ import annotations

import csv
import json
import random
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
NSGA_ROOT = Path("/workspace/fjsp-combo-b/baselines/NSGA-II-FJSP-AGVs")
sys.path.insert(0, str(NSGA_ROOT))

from nsga_fjsp_agvs.NSGA_II import NSGA_II  # noqa: E402
from nsga_fjsp_agvs.problem import FJSPAGVSProblem  # noqa: E402
from utils.recorder import get_final_pareto_front  # noqa: E402

BILGE = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
SEEDS = [1, 2, 3, 4, 5, 42]
POP = 100
CR = 0.9
MU = 0.15
N_WORKERS = 2

# Current camera LNS3 protocol (Table II) and broader pure-meta / Exact
LNS3_BEST = {
    "Jobset01+Layout1": 70,
    "Jobset02+Layout1": 74,
    "Jobset04+Layout1": 72,
    "Jobset05+Layout1": 61,
    "Jobset07+Layout1": 82,
    "Jobset08+Layout1": 95,
    "Jobset09+Layout1": 82,
}
META_BEST = {
    "Jobset01+Layout1": 70,
    "Jobset02+Layout1": 74,
    "Jobset04+Layout1": 72,
    "Jobset05+Layout1": 59,
    "Jobset07+Layout1": 81,
    "Jobset08+Layout1": 93,
    "Jobset09+Layout1": 82,
}
EXACT = {
    "Jobset01+Layout1": 70,
    "Jobset02+Layout1": 74,
    "Jobset04+Layout1": 72,
    "Jobset05+Layout1": 59,
    "Jobset07+Layout1": 81,
    "Jobset08+Layout1": 91,
    "Jobset09+Layout1": 82,
}
PUB_NSGA_SEED42 = {
    "Jobset01+Layout1": 74,
    "Jobset02+Layout1": 81,
    "Jobset04+Layout1": 72,
    "Jobset05+Layout1": 67,
    "Jobset07+Layout1": 92,
    "Jobset08+Layout1": 110,
    "Jobset09+Layout1": 87,
}


def run_one(name: str, seed: int, max_fe: int) -> dict:
    random.seed(seed)
    t0 = time.perf_counter()
    problem = FJSPAGVSProblem("Bilge and Ulusoy", name, "Layout1", max_fe=max_fe)
    problem.enable_local_search = True
    alg = NSGA_II(problem)
    alg.pop_size = POP
    alg.cr = CR
    alg.mu = MU
    population = alg.run()
    front = get_final_pareto_front(population)
    wall = time.perf_counter() - t0
    best_cmax = min(s[0] for s in front) if front else float("nan")
    label = f"{name}+Layout1"
    return {
        "instance": label,
        "jobset": name,
        "seed": seed,
        "max_fe": max_fe,
        "nsga_best_makespan": float(best_cmax),
        "nsga_pareto_size": len(front),
        "nsga_fe": int(problem.fe),
        "nsga_wall_s": round(wall, 4),
        "pub_nsga_seed42": PUB_NSGA_SEED42[label],
        "lns3_best": LNS3_BEST[label],
        "meta_best": META_BEST[label],
        "exact": EXACT[label],
        "beats_lns3_best": bool(best_cmax + 1e-12 < LNS3_BEST[label]),
        "beats_meta_best": bool(best_cmax + 1e-12 < META_BEST[label]),
    }


def main() -> int:
    out = ROOT / "results"
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    tasks = []
    for js in BILGE:
        for seed in SEEDS:
            tasks.append((js, seed, 10000))
            tasks.append((js, seed, 25000))
    header = (
        f"nsga2-multiseed-v1 start {now}\n"
        f"jobsets={BILGE} seeds={SEEDS} arms=10000/25000 n={len(tasks)} workers={N_WORKERS}\n"
        f"read-only baseline={NSGA_ROOT}\n"
    )
    print(header, end="", flush=True)
    log_path = out / "fjsp-agv-nsga2-multiseed-v1-console.log"
    log_path.write_text(header, encoding="utf-8")

    raw: list[dict] = []
    t_all = time.perf_counter()
    with ProcessPoolExecutor(max_workers=N_WORKERS) as ex:
        futs = {ex.submit(run_one, js, seed, fe): (js, seed, fe) for js, seed, fe in tasks}
        for fut in as_completed(futs):
            js, seed, fe = futs[fut]
            row = fut.result()
            raw.append(row)
            line = (
                f"{row['instance']} seed={seed} fe={fe}: "
                f"NSGA={row['nsga_best_makespan']:g} "
                f"LNS3={row['lns3_best']} meta={row['meta_best']} "
                f"beats_LNS3={row['beats_lns3_best']} wall={row['nsga_wall_s']:.2f}s\n"
            )
            print(line, end="", flush=True)
            with log_path.open("a", encoding="utf-8") as f:
                f.write(line)

    raw.sort(key=lambda r: (BILGE.index(r["jobset"]), r["max_fe"], SEEDS.index(r["seed"])))
    summary = []
    losses = []
    for js in BILGE:
        label = f"{js}+Layout1"
        for fe in (10000, 25000):
            rows = [r for r in raw if r["instance"] == label and r["max_fe"] == fe]
            vals = [r["nsga_best_makespan"] for r in rows]
            best = min(vals)
            mean = statistics.mean(vals)
            rec = {
                "instance": label,
                "max_fe": fe,
                "n_seeds": len(rows),
                "nsga_best": best,
                "nsga_mean": round(mean, 4),
                "nsga_std": round(statistics.pstdev(vals), 4) if len(vals) > 1 else 0.0,
                "pub_nsga_seed42": PUB_NSGA_SEED42[label],
                "best_delta_vs_pub_seed42": best - PUB_NSGA_SEED42[label],
                "lns3_best": LNS3_BEST[label],
                "meta_best": META_BEST[label],
                "exact": EXACT[label],
                "nsga_best_minus_lns3": best - LNS3_BEST[label],
                "nsga_best_minus_meta": best - META_BEST[label],
                "n_beats_lns3": sum(1 for r in rows if r["beats_lns3_best"]),
                "n_beats_meta": sum(1 for r in rows if r["beats_meta_best"]),
                "mean_wall_s": round(statistics.mean(r["nsga_wall_s"] for r in rows), 4),
            }
            summary.append(rec)
            if best + 1e-12 < LNS3_BEST[label]:
                losses.append(
                    f"{label} fe={fe}: NSGA best {best:g} < LNS3 {LNS3_BEST[label]}"
                )

    wall = time.perf_counter() - t_all
    now2 = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    raw_csv = out / "fjsp-agv-nsga2-multiseed-v1.csv"
    sum_csv = out / "fjsp-agv-nsga2-multiseed-v1-summary.csv"
    md = out / "fjsp-agv-nsga2-multiseed-v1.md"
    js_path = out / "fjsp-agv-nsga2-multiseed-v1.json"

    with raw_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(raw[0].keys()))
        w.writeheader()
        w.writerows(raw)
    with sum_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)
    js_path.write_text(
        json.dumps(
            {"generated": now2, "wall_s": wall, "losses_vs_lns3": losses, "summary": summary, "raw": raw},
            indent=2,
        ),
        encoding="utf-8",
    )

    lines = [
        "# Third-party NSGA-II multi-seed / higher-budget makespan check (v1)",
        "",
        f"- Generated: **{now2}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_nsga2_multiseed_v1.py'}`",
        f"- Baseline (READ-ONLY): `{NSGA_ROOT}`",
        f"- Raw CSV: `{raw_csv}`",
        f"- Summary CSV: `{sum_csv}`",
        f"- Seeds: {SEEDS}; arms max_fe=10000 (protocol) and 25000 (wall-band).",
        f"- Params: pop={POP}, cr={CR}, mu={MU}; min Pareto makespan.",
        f"- Wall total: {wall:.1f}s  workers={N_WORKERS}",
        f"- Losses vs Table II LNS3 best: **{len(losses)}**"
        + (f" ({'; '.join(losses)})" if losses else " (none)"),
        "",
        "## Summary",
        "",
        "| instance | max_fe | NSGA best | NSGA mean | pub seed42 | Δpub | LNS3 best | meta best | Exact | NSGA−LNS3 | #beats LNS3 | mean wall (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['instance']} | {s['max_fe']} | **{s['nsga_best']:g}** | {s['nsga_mean']:g} | "
            f"{s['pub_nsga_seed42']:g} | {s['best_delta_vs_pub_seed42']:+g} | {s['lns3_best']:g} | "
            f"{s['meta_best']:g} | {s['exact']:g} | {s['nsga_best_minus_lns3']:+g} | "
            f"{s['n_beats_lns3']}/{s['n_seeds']} | {s['mean_wall_s']:g} |"
        )
    lines += [
        "",
        "## Honesty",
        "",
        "- Third-party NSGA-II-FJSP-AGVs [4], **not** Han official [1].",
        "- NSGA co-optimizes energy; we take min makespan on the final Pareto.",
        "- max_fe=25000 is a wall-band / effort increase, not identical operators to LNS.",
        "- No writes into the baseline tree; Gantt not invoked.",
        "- Mk01 omitted (corrupt travel under their float-splitting parser).",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md} losses={losses} wall={wall:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
