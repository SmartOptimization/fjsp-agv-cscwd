#!/usr/bin/env python3
"""Ablation: GA → LNS-v1 → v2 → v3 (+ v3 module knockouts) on Bilge+Mk01."""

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

from fjsp_agv.ga_v0 import GAConfig, run_ga
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v1 import LNS1Config, run_lns_v1
from fjsp_agv.lns_v2 import LNS2Config, run_lns_v2
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
BRAND = ROOT / "data/instances/Brandimarte"
SEEDS = [1, 2, 3, 4, 5, 42]
SEED42 = 42


def tasks():
    jobsets = sorted(p.stem for p in BILGE.glob("Jobset*.txt"))
    out = [(js, "Layout1", BILGE, 50, 80, 10000, 40000, 110000) for js in jobsets]
    out.append(("Mk01", "Layout", BRAND, 60, 100, 15000, 45000, 130000))
    return out


def run_ladder(inst, seed, pop, ngen, v1b, v2b, v3b):
    ga = run_ga(inst, GAConfig(pop_size=pop, n_gen=ngen, seed=seed))
    v1 = run_lns_v1(
        inst,
        LNS1Config(
            seed=seed,
            max_evaluations=v1b,
            ga_warmstart=True,
            warm_pop=pop,
            warm_gen=ngen,
            critical_bias=0.9,
            destroy_frac=0.35,
        ),
    )
    v2 = run_lns_v2(
        inst,
        LNS2Config(
            seed=seed,
            max_evaluations=v2b,
            v1_budget=v1b,
            warm_pop=pop,
            warm_gen=ngen,
        ),
    )
    variants = {
        "v3_full": LNS3Config(
            seed=seed,
            max_evaluations=v3b,
            v2_budget=v2b,
            v1_budget=v1b,
            warm_pop=pop,
            warm_gen=ngen,
        ),
        "v3_no_agv_wait": LNS3Config(
            seed=seed,
            max_evaluations=v3b,
            v2_budget=v2b,
            v1_budget=v1b,
            warm_pop=pop,
            warm_gen=ngen,
            use_agv_wait=False,
        ),
        "v3_no_adaptive": LNS3Config(
            seed=seed,
            max_evaluations=v3b,
            v2_budget=v2b,
            v1_budget=v1b,
            warm_pop=pop,
            warm_gen=ngen,
            use_adaptive_destroy=False,
        ),
        "v3_no_population": LNS3Config(
            seed=seed,
            max_evaluations=v3b,
            v2_budget=v2b,
            v1_budget=v1b,
            warm_pop=pop,
            warm_gen=ngen,
            use_population=False,
        ),
    }
    v3s = {k: run_lns_v3(inst, cfg) for k, cfg in variants.items()}
    return ga, v1, v2, v3s


def main() -> int:
    t_all = time.perf_counter()
    raw = []
    # Seed-42 full ladder + knockouts on all instances
    print("=== seed42 ladder + knockouts ===")
    for name, layout, d, pop, ngen, v1b, v2b, v3b in tasks():
        inst = load_nsga_instance(d, name, layout)
        t0 = time.perf_counter()
        ga, v1, v2, v3s = run_ladder(inst, SEED42, pop, ngen, v1b, v2b, v3b)
        wall = time.perf_counter() - t0
        row = {
            "label": f"{name}+{layout}",
            "seed": SEED42,
            "ga": ga.best_cmax,
            "lns1": v1.best_cmax,
            "lns2": v2.best_cmax,
            "v3_full": v3s["v3_full"].best_cmax,
            "v3_no_agv_wait": v3s["v3_no_agv_wait"].best_cmax,
            "v3_no_adaptive": v3s["v3_no_adaptive"].best_cmax,
            "v3_no_population": v3s["v3_no_population"].best_cmax,
            "wall_s": round(wall, 3),
        }
        raw.append(row)
        print(
            f"{row['label']}: GA={row['ga']:g} v1={row['lns1']:g} v2={row['lns2']:g} "
            f"v3={row['v3_full']:g} −AGV={row['v3_no_agv_wait']:g} "
            f"−adapt={row['v3_no_adaptive']:g} −pop={row['v3_no_population']:g}"
        )

    # Multi-seed summary for GA/v1/v2/v3_full on Jobset01 + Jobset09 + Mk01 (key)
    focus = {"Jobset01", "Jobset09", "Mk01", "Jobset04"}
    ms_raw = []
    print("=== multi-seed focus ladder ===")
    for name, layout, d, pop, ngen, v1b, v2b, v3b in tasks():
        if name not in focus:
            continue
        for seed in SEEDS:
            inst = load_nsga_instance(d, name, layout)
            ga = run_ga(inst, GAConfig(pop_size=pop, n_gen=ngen, seed=seed))
            v1 = run_lns_v1(
                inst,
                LNS1Config(
                    seed=seed,
                    max_evaluations=v1b,
                    ga_warmstart=True,
                    warm_pop=pop,
                    warm_gen=ngen,
                    critical_bias=0.9,
                    destroy_frac=0.35,
                ),
            )
            v2 = run_lns_v2(
                inst,
                LNS2Config(
                    seed=seed,
                    max_evaluations=v2b,
                    v1_budget=v1b,
                    warm_pop=pop,
                    warm_gen=ngen,
                ),
            )
            v3 = run_lns_v3(
                inst,
                LNS3Config(
                    seed=seed,
                    max_evaluations=v3b,
                    v2_budget=v2b,
                    v1_budget=v1b,
                    warm_pop=pop,
                    warm_gen=ngen,
                ),
            )
            # knockouts only for Jobset01 (drives 70 claim)
            knock = {}
            if name == "Jobset01":
                for tag, kw in [
                    ("no_agv_wait", {"use_agv_wait": False}),
                    ("no_adaptive", {"use_adaptive_destroy": False}),
                    ("no_population", {"use_population": False}),
                ]:
                    knock[tag] = run_lns_v3(
                        inst,
                        LNS3Config(
                            seed=seed,
                            max_evaluations=v3b,
                            v2_budget=v2b,
                            v1_budget=v1b,
                            warm_pop=pop,
                            warm_gen=ngen,
                            **kw,
                        ),
                    ).best_cmax
            ms_raw.append(
                {
                    "label": f"{name}+{layout}",
                    "seed": seed,
                    "ga": ga.best_cmax,
                    "lns1": v1.best_cmax,
                    "lns2": v2.best_cmax,
                    "v3_full": v3.best_cmax,
                    "v3_no_agv_wait": knock.get("no_agv_wait", ""),
                    "v3_no_adaptive": knock.get("no_adaptive", ""),
                    "v3_no_population": knock.get("no_population", ""),
                }
            )
            print(
                f"{name} seed={seed}: GA={ga.best_cmax:g} v1={v1.best_cmax:g} "
                f"v2={v2.best_cmax:g} v3={v3.best_cmax:g} knock={knock}"
            )

    out = ROOT / "results"
    csv_path = out / "fjsp-agv-ablation-v3.csv"
    ms_csv = out / "fjsp-agv-ablation-v3-multiseed.csv"
    md = out / "fjsp-agv-ablation-v3.md"

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(raw[0].keys()))
        w.writeheader()
        w.writerows(raw)
    with ms_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ms_raw[0].keys()))
        w.writeheader()
        w.writerows(ms_raw)

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")

    # Jobset01 multi-seed knockout means
    j01 = [r for r in ms_raw if r["label"].startswith("Jobset01")]
    def mean(xs):
        return round(statistics.mean(xs), 4)

    lines = [
        "# Ablation: GA → LNS v1 → v2 → v3 (+ module knockouts)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_ablation_v3.py'}`",
        f"- Seed-42 CSV: `{csv_path}`",
        f"- Multi-seed CSV: `{ms_csv}`",
        "- Budgets: Bilge GA warm + LNS1 **10000** / LNS2 **40000** / LNS3 **110000**; "
        "Mk01 15k / 45k / 130k.",
        "- Knockouts (from full v3): `no_agv_wait` disables AGV-wait ruin; "
        "`no_adaptive` fixes destroy_frac; `no_population` uses pool_size=1 (no extra randoms).",
        f"- Wall total: {time.perf_counter() - t_all:.1f}s",
        "",
        "## Seed-42 ladder (all instances)",
        "",
        "| Instance | GA | LNS1 | LNS2 | LNS3 | −AGV-wait | −adaptive | −population |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in raw:
        lines.append(
            f"| {r['label']} | {r['ga']:g} | {r['lns1']:g} | {r['lns2']:g} | "
            f"**{r['v3_full']:g}** | {r['v3_no_agv_wait']:g} | {r['v3_no_adaptive']:g} | "
            f"{r['v3_no_population']:g} |"
        )

    lines += [
        "",
        "## Multi-seed summary (focus set)",
        "",
        "| Instance | GA best/mean | LNS1 best/mean | LNS2 best/mean | LNS3 best/mean |",
        "|---|---:|---:|---:|---:|",
    ]
    for label in sorted({r["label"] for r in ms_raw}):
        rows = [r for r in ms_raw if r["label"] == label]
        def bm(key):
            xs = [r[key] for r in rows]
            return f"{min(xs):g}/{mean(xs):g}"
        lines.append(
            f"| {label} | {bm('ga')} | {bm('lns1')} | {bm('lns2')} | **{bm('v3_full')}** |"
        )

    lines += [
        "",
        "## Jobset01: which module drives 70?",
        "",
        f"- Seeds: {SEEDS}",
        f"- LNS3 full best/mean: **{min(r['v3_full'] for r in j01):g}** / "
        f"{mean([r['v3_full'] for r in j01]):g}",
        f"- −AGV-wait best/mean: {min(r['v3_no_agv_wait'] for r in j01):g} / "
        f"{mean([r['v3_no_agv_wait'] for r in j01]):g}",
        f"- −adaptive best/mean: {min(r['v3_no_adaptive'] for r in j01):g} / "
        f"{mean([r['v3_no_adaptive'] for r in j01]):g}",
        f"- −population best/mean: {min(r['v3_no_population'] for r in j01):g} / "
        f"{mean([r['v3_no_population'] for r in j01]):g}",
        "",
        "### Reading",
        "",
        "- If −AGV-wait best rises above 70 while full keeps 70, AGV-wait ruin is necessary for the 70 elite.",
        "- If −adaptive loses 70, adaptive destroy radius matters.",
        "- If −population loses 70, the elite-pool / random injects matter.",
        "- Seed-42 row alone is not enough; multi-seed bests above quantify necessity.",
        "",
        "## Honesty",
        "",
        "- Self reimplementation; not Han official.",
        "- Knockouts share the same v2 bootstrap then differ only in the v3 phase flags.",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
