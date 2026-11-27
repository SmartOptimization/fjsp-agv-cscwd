#!/usr/bin/env python3
"""LNS mean-push v4: Jobset07+08 Layout1 only — 12 seeds, ~2× LNS3 budgets.

Focus: stabilize / improve multi-seed mean Cmax vs published LNS v3
(Jobset07 mean 84.5 / best 82; Jobset08 mean 100.333 / best 95).
Budget/seed expansion over new metaheuristic. Self reimpl; not Han.
"""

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
from fjsp_agv.lns_v2 import LNS2Config, run_lns_v2
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
# v3 six + six more for stabler mean
SEEDS = [1, 2, 3, 4, 5, 42, 7, 8, 9, 10, 11, 12]
JOBSETS = ["Jobset07", "Jobset08"]
LAYOUT = "Layout1"

# ~2× documented Bilge v3 budgets
V2_ALONE = 80000  # was 40000
V3_TOTAL = 220000  # was 110000
V3_V2_BOOT = 80000  # was 40000
V1_BUDGET = 20000  # was 10000
WARM_POP = 50
WARM_GEN = 80

# Published LNS v3 (6 seeds) baselines for Δ reporting
V3_PUB = {
    "Jobset07+Layout1": {"best": 82.0, "mean": 84.5, "n_seeds": 6},
    "Jobset08+Layout1": {"best": 95.0, "mean": 100.3333, "n_seeds": 6},
}
EXACT = {
    "Jobset07+Layout1": 81,  # OPTIMAL prove-v5
    "Jobset08+Layout1": 91,  # OPTIMAL
}
NSGA = {
    "Jobset07+Layout1": 92,  # compare-v0
    "Jobset08+Layout1": 110,
}


def main() -> int:
    out = ROOT / "results"
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "fjsp-agv-lns-mean-push-v4-run.log"
    raw_csv = out / "fjsp-agv-lns-mean-push-v4.csv"
    sum_csv = out / "fjsp-agv-lns-mean-push-v4-summary.csv"
    md_path = out / "fjsp-agv-lns-mean-push-v4.md"

    raw: list[dict] = []
    t_all = time.perf_counter()
    now0 = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    header = (
        f"mean-push-v4 start {now0}\n"
        f"jobsets={JOBSETS} layout={LAYOUT} seeds={SEEDS}\n"
        f"budgets: LNS2-alone={V2_ALONE}; LNS3 total={V3_TOTAL} "
        f"(v2-boot={V3_V2_BOOT}, v1={V1_BUDGET}); warm GA pop={WARM_POP} gen={WARM_GEN}\n"
        f"paired LNS2-alone at 2× for mean Δ vs LNS2\n"
    )
    print(header, end="")
    log_lines = [header]

    for name in JOBSETS:
        for seed in SEEDS:
            inst = load_nsga_instance(BILGE, name, LAYOUT)
            label = f"{name}+{LAYOUT}"

            t1 = time.perf_counter()
            lns2 = run_lns_v2(
                inst,
                LNS2Config(
                    seed=seed,
                    max_evaluations=V2_ALONE,
                    v1_budget=V1_BUDGET,
                    ga_warmstart=True,
                    warm_pop=WARM_POP,
                    warm_gen=WARM_GEN,
                ),
            )
            lns2_wall = time.perf_counter() - t1

            t2 = time.perf_counter()
            lns3 = run_lns_v3(
                inst,
                LNS3Config(
                    seed=seed,
                    max_evaluations=V3_TOTAL,
                    v2_budget=V3_V2_BOOT,
                    v1_budget=V1_BUDGET,
                    ga_warmstart=True,
                    warm_pop=WARM_POP,
                    warm_gen=WARM_GEN,
                    # tiny safe use of existing restart knob under 2× budget
                    n_restarts=2,
                ),
            )
            lns3_wall = time.perf_counter() - t2

            d_v2 = lns3.best_cmax - lns2.best_cmax
            row = {
                "label": label,
                "jobset": name,
                "layout": LAYOUT,
                "seed": seed,
                "lns2_cmax": lns2.best_cmax,
                "lns3_cmax": lns3.best_cmax,
                "delta_vs_lns2": round(d_v2, 6),
                "strict_improve_vs_lns2": d_v2 < -1e-12,
                "lns2_evals": lns2.evaluations,
                "lns3_evals": lns3.evaluations,
                "lns2_wall_s": round(lns2_wall, 4),
                "lns3_wall_s": round(lns3_wall, 4),
                "lns2_budget": V2_ALONE,
                "lns3_budget": V3_TOTAL,
                "lns3_v2_bootstrap": V3_V2_BOOT,
                "v1_budget": V1_BUDGET,
                "n_restarts": 2,
                "pop": WARM_POP,
                "n_gen": WARM_GEN,
            }
            raw.append(row)
            line = (
                f"{label} seed={seed}: LNS2={lns2.best_cmax:g} LNS3={lns3.best_cmax:g} "
                f"Δv2={d_v2:+g} wall2={lns2_wall:.2f}s wall3={lns3_wall:.2f}s"
            )
            print(line, flush=True)
            log_lines.append(line + "\n")

    summary: list[dict] = []
    for name in JOBSETS:
        label = f"{name}+{LAYOUT}"
        rows = [r for r in raw if r["label"] == label]
        v2_vals = [r["lns2_cmax"] for r in rows]
        v3_vals = [r["lns3_cmax"] for r in rows]
        d_v2 = [r["delta_vs_lns2"] for r in rows]
        n_imp = sum(1 for r in rows if r["strict_improve_vs_lns2"])
        pub = V3_PUB[label]
        exact = EXACT[label]
        nsga = NSGA[label]
        best4 = min(v3_vals)
        mean4 = statistics.mean(v3_vals)
        mean_delta_vs_v3pub = mean4 - pub["mean"]
        best_delta_vs_v3pub = best4 - pub["best"]
        mean_delta_vs_exact = mean4 - exact
        best_delta_vs_exact = best4 - exact
        summary.append(
            {
                "label": label,
                "n_seeds": len(rows),
                "lns2_best": min(v2_vals),
                "lns2_mean": round(statistics.mean(v2_vals), 4),
                "lns3_best": best4,
                "lns3_mean": round(mean4, 4),
                "lns3_std": round(statistics.pstdev(v3_vals), 4) if len(v3_vals) > 1 else 0.0,
                "lns3_median": round(statistics.median(v3_vals), 4),
                "mean_delta_vs_lns2": round(statistics.mean(d_v2), 4),
                "best_delta_vs_lns2": min(d_v2),
                "n_strict_improve_vs_lns2": n_imp,
                "v3_pub_best": pub["best"],
                "v3_pub_mean": pub["mean"],
                "mean_delta_vs_v3pub": round(mean_delta_vs_v3pub, 4),
                "best_delta_vs_v3pub": round(best_delta_vs_v3pub, 4),
                "exact_cmax": exact,
                "best_minus_exact": round(best_delta_vs_exact, 4),
                "mean_minus_exact": round(mean_delta_vs_exact, 4),
                "nsga_cmax": nsga,
                "lns3_best_minus_nsga": best4 - nsga,
                "mean_lns2_wall_s": round(statistics.mean(r["lns2_wall_s"] for r in rows), 4),
                "mean_lns3_wall_s": round(statistics.mean(r["lns3_wall_s"] for r in rows), 4),
                "hit_exact": int(best4 <= exact + 1e-12),
            }
        )

    with raw_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(raw[0].keys()))
        w.writeheader()
        w.writerows(raw)
    with sum_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    wall = time.perf_counter() - t_all
    total_imp = sum(s["n_strict_improve_vs_lns2"] for s in summary)

    # trigger thresholds from task
    j07 = next(s for s in summary if s["label"] == "Jobset07+Layout1")
    j08 = next(s for s in summary if s["label"] == "Jobset08+Layout1")
    trigger_j07 = (j07["mean_delta_vs_v3pub"] <= -0.5) or (j07["lns3_best"] <= 81 + 1e-12)
    trigger_j08 = j08["mean_delta_vs_v3pub"] <= -1.0
    trigger = trigger_j07 or trigger_j08

    lines = [
        "# LNS mean-push v4 (Jobset07/08 Layout1, 12 seeds, ~2× budget)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_lns_mean_push_v4.py'}`",
        f"- Raw CSV: `{raw_csv}`",
        f"- Summary CSV: `{sum_csv}`",
        f"- Run log: `{log_path}`",
        f"- Seeds ({len(SEEDS)}): {SEEDS}",
        "- Method: same `fjsp_agv.lns_v3` as multiseed-v3; budget/seed expansion +",
        "  `n_restarts=2` (existing knob under 2× budget). Same three-layer decoder.",
        f"- Budgets: LNS2-alone **{V2_ALONE}**; LNS3 total **{V3_TOTAL}**",
        f"  (v2-bootstrap **{V3_V2_BOOT}**, v1 **{V1_BUDGET}**); warm GA pop={WARM_POP} gen={WARM_GEN}.",
        "  (v3 published: LNS2-alone 40000; LNS3 110000 / v2-boot 40000 / v1 10000.)",
        f"- Wall total: **{wall:.1f}s**",
        f"- Strict improves vs paired LNS2-alone: **{total_imp}/{len(raw)}**",
        f"- Paper-trigger (≥0.5 mean drop J07 or best≤81; ≥1.0 mean drop J08): **{trigger}**",
        "  "
        f"(J07 meanΔvs_v3pub={j07['mean_delta_vs_v3pub']:+g}, best={j07['lns3_best']:g}; "
        f"J08 meanΔvs_v3pub={j08['mean_delta_vs_v3pub']:+g})",
        "",
        "## Summary vs LNS v3 published + Exact",
        "",
        "| instance | Exact | v3 best | v3 mean | v4 best | v4 mean | mean Δv3 | best Δv3 | mean ΔExact | LNS2 mean | mean Δv2 | #Δv2<0 | NSGA | mean wall3 (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['label']} | {s['exact_cmax']} | {s['v3_pub_best']:g} | {s['v3_pub_mean']:g} | "
            f"**{s['lns3_best']:g}** | **{s['lns3_mean']:g}** | {s['mean_delta_vs_v3pub']:+g} | "
            f"{s['best_delta_vs_v3pub']:+g} | {s['mean_minus_exact']:+g} | {s['lns2_mean']:g} | "
            f"{s['mean_delta_vs_lns2']:+g} | **{s['n_strict_improve_vs_lns2']}/{s['n_seeds']}** | "
            f"{s['nsga_cmax']} | {s['mean_lns3_wall_s']:g} |"
        )

    lines += [
        "",
        "## Per-seed LNS3 Cmax",
        "",
        "| instance | seed | LNS2 | LNS3 | Δv2 | wall3 (s) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in raw:
        lines.append(
            f"| {r['label']} | {r['seed']} | {r['lns2_cmax']:g} | {r['lns3_cmax']:g} | "
            f"{r['delta_vs_lns2']:+g} | {r['lns3_wall_s']:g} |"
        )

    lines += [
        "",
        "## Honesty",
        "",
        "- Self reimplementation; **not** Han official.",
        "- NSGA from `fjsp-agv-nsga2-compare-v0` (Jobset07=92, Jobset08=110).",
        "- Exact: Jobset07 **OPTIMAL 81** (prove-v5); Jobset08 **OPTIMAL 91**.",
        "- v3 published means/bests from `results/fjsp-agv-lns-v3.md` (6 seeds,",
        "  budgets 40k/110k). v4 uses 12 seeds and ~2× budgets — means are not",
        "  apples-to-apples equal-effort; report both.",
        "- Paired LNS2-alone re-run at 2× (80000) for mean Δ vs LNS2.",
        "- Elitist guarantee of LNS3 is vs its internal v2-bootstrap only.",
        "- No Exact CP-SAT thrash; no EasyChair/PR.",
        "",
    ]
    text = "\n".join(lines)
    md_path.write_text(text, encoding="utf-8")
    log_lines.append(f"\nwall_total={wall:.1f}s trigger={trigger}\n")
    log_lines.append(f"wrote {md_path}\n")
    log_path.write_text("".join(log_lines), encoding="utf-8")
    print(f"Wrote {md_path}")
    print(f"trigger={trigger} wall={wall:.1f}s")
    for s in summary:
        print(
            f"  {s['label']}: best={s['lns3_best']:g} mean={s['lns3_mean']:g} "
            f"Δmean_v3={s['mean_delta_vs_v3pub']:+g} Exact={s['exact_cmax']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
