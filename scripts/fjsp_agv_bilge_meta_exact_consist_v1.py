#!/usr/bin/env python3
"""Soft multi-seed LNS3 + dual-pop Exact-hit consistency on certified Bilge Jobsets.

Targets (Exact OPTIMAL Layout1): J01=70, J05=59, J07=81.
Skip J08 (residual +2 frozen). Soft budgets between Table II protocol (110k)
and hit81 intensify (260k). Consistency evidence — do NOT rewrite Table II
unless a fair protocol rerun clearly improves published cells.
"""
from __future__ import annotations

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

from fjsp_agv.dual_pop_v0 import DualPopConfig, run_dual_pop_v0
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
LAYOUT = "Layout1"

# Soft seed set: Table II six + six more (same as mean-push v4; not hit81's 24)
SEEDS = [1, 2, 3, 4, 5, 42, 7, 8, 9, 10, 11, 12]

JOBSETS = [
    # name, exact, published Table II LNS3 best/mean (6-seed 110k)
    ("Jobset01", 70, 70.0, 73.3333),
    ("Jobset05", 59, 61.0, 61.6667),
    ("Jobset07", 81, 82.0, 84.5),
]

# Soft budgets: between protocol 110k and hit81 260k
LNS3_TOTAL = 180000
LNS3_V2_BOOT = 60000
LNS3_V1 = 12000
WARM_POP = 50
WARM_GEN = 90
N_RESTARTS = 4
DUAL_MAX = 180000
DUAL_LNS = 100000
DUAL_V2 = 45000
DUAL_POP = 24
DUAL_GEN = 70

N_WORKERS = 3  # leave headroom for sibling ALNS


def run_one(jobset: str, exact: float, seed: int) -> dict:
    inst = load_nsga_instance(BILGE, jobset, LAYOUT)
    t0 = time.perf_counter()

    t1 = time.perf_counter()
    l3 = run_lns_v3(
        inst,
        LNS3Config(
            seed=seed,
            max_evaluations=LNS3_TOTAL,
            v2_budget=LNS3_V2_BOOT,
            v1_budget=LNS3_V1,
            ga_warmstart=True,
            warm_pop=WARM_POP,
            warm_gen=WARM_GEN,
            n_restarts=N_RESTARTS,
            restart_stagnate=40,
            pool_size=12,
            n_extra_random=8,
            sa_t0=10.0,
            destroy_frac_max=0.95,
        ),
    )
    w3 = time.perf_counter() - t1

    t2 = time.perf_counter()
    dp = run_dual_pop_v0(
        inst,
        DualPopConfig(
            seed=seed,
            max_evaluations=DUAL_MAX,
            pop_m=DUAL_POP,
            pop_a=DUAL_POP,
            n_gen=DUAL_GEN,
            exchange_every=5,
            n_exchange=3,
            lns_budget=DUAL_LNS,
            v2_budget=DUAL_V2,
        ),
    )
    wd = time.perf_counter() - t2

    best = min(l3.best_cmax, dp.best_cmax)
    hit = best <= exact + 1e-9
    method = "lns3" if l3.best_cmax <= dp.best_cmax else "dual"
    return {
        "jobset": jobset,
        "label": f"{jobset}+{LAYOUT}",
        "exact": exact,
        "seed": seed,
        "lns3": float(l3.best_cmax),
        "dual": float(dp.best_cmax),
        "best": float(best),
        "hit_exact": bool(hit),
        "lns3_hit": bool(l3.best_cmax <= exact + 1e-9),
        "dual_hit": bool(dp.best_cmax <= exact + 1e-9),
        "method": method,
        "lns3_wall_s": round(w3, 3),
        "dual_wall_s": round(wd, 3),
        "wall_s": round(time.perf_counter() - t0, 3),
        "lns3_evals": int(l3.evaluations),
        "dual_evals": int(dp.evaluations),
    }


def summarize(rows: list[dict], jobset: str, exact: float, pub_best: float, pub_mean: float) -> dict:
    js = [r for r in rows if r["jobset"] == jobset]
    bests = [r["best"] for r in js]
    lns3s = [r["lns3"] for r in js]
    duals = [r["dual"] for r in js]
    n = len(js)
    n_hit = sum(1 for r in js if r["hit_exact"])
    n_lns3 = sum(1 for r in js if r["lns3_hit"])
    n_dual = sum(1 for r in js if r["dual_hit"])
    return {
        "jobset": jobset,
        "label": f"{jobset}+{LAYOUT}",
        "exact": exact,
        "n_seeds": n,
        "best": min(bests) if bests else None,
        "mean": statistics.mean(bests) if bests else None,
        "std": statistics.pstdev(bests) if len(bests) > 1 else 0.0,
        "hit_exact_n": n_hit,
        "hit_exact_rate": (n_hit / n) if n else 0.0,
        "lns3_best": min(lns3s) if lns3s else None,
        "lns3_mean": statistics.mean(lns3s) if lns3s else None,
        "lns3_hit_n": n_lns3,
        "lns3_hit_rate": (n_lns3 / n) if n else 0.0,
        "dual_best": min(duals) if duals else None,
        "dual_mean": statistics.mean(duals) if duals else None,
        "dual_hit_n": n_dual,
        "dual_hit_rate": (n_dual / n) if n else 0.0,
        "table_ii_pub_best": pub_best,
        "table_ii_pub_mean": pub_mean,
        "beats_table_ii_best": (min(bests) + 1e-12 < pub_best) if bests else False,
        "beats_table_ii_mean": (statistics.mean(bests) + 1e-12 < pub_mean) if bests else False,
        # fair-protocol rewrite gate: only if LNS3-alone at soft budget still needs
        # a separate fair 110k/6-seed rerun to change Table II — flag soft-only here
        "soft_budget_not_table_ii_protocol": True,
    }


def main() -> int:
    out = ROOT / "results"
    out.mkdir(parents=True, exist_ok=True)
    stamp = "fjsp-agv-bilge-meta-exact-consist-v1"
    log_path = out / f"{stamp}-run.log"
    json_path = out / f"{stamp}.json"
    md_path = out / f"{stamp}.md"

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    tasks = [(js, exact, seed) for js, exact, _, _ in JOBSETS for seed in SEEDS]
    header = (
        f"bilge-meta-exact-consist-v1 start {now}\n"
        f"jobsets={[j[0] for j in JOBSETS]} exact={[j[1] for j in JOBSETS]}\n"
        f"seeds={SEEDS} n_tasks={len(tasks)} workers={N_WORKERS}\n"
        f"soft budgets: LNS3={LNS3_TOTAL} (v2boot={LNS3_V2_BOOT}, v1={LNS3_V1}, "
        f"restarts={N_RESTARTS}); dual={DUAL_MAX} (lns={DUAL_LNS}, v2={DUAL_V2})\n"
        f"skip Jobset08; no Mk01; no EasyChair; no PR merge\n"
    )
    print(header, end="", flush=True)
    log_lines = [header]

    rows: list[dict] = []
    t_all = time.perf_counter()
    with ProcessPoolExecutor(max_workers=N_WORKERS) as ex:
        futs = {ex.submit(run_one, js, exact, seed): (js, seed) for js, exact, seed in tasks}
        for fut in as_completed(futs):
            js, seed = futs[fut]
            try:
                row = fut.result()
            except Exception as e:
                row = {
                    "jobset": js,
                    "seed": seed,
                    "error": str(e),
                    "best": 1e9,
                    "hit_exact": False,
                    "lns3": 1e9,
                    "dual": 1e9,
                }
            rows.append(row)
            line = (
                f"{js} seed={seed}: LNS3={row.get('lns3')} dual={row.get('dual')} "
                f"best={row.get('best')} hit={row.get('hit_exact')} "
                f"method={row.get('method')} wall={row.get('wall_s')}s"
            )
            print(line, flush=True)
            log_lines.append(line + "\n")
            log_path.write_text("".join(log_lines))

    rows.sort(key=lambda r: (r.get("jobset", ""), r.get("seed", 0)))
    wall = round(time.perf_counter() - t_all, 2)
    end = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")

    summaries = [
        summarize(rows, js, exact, pub_b, pub_m)
        for js, exact, pub_b, pub_m in JOBSETS
    ]

    # PDF gate: only if soft run clearly beats published protocol cells AND
    # we'd claim a fair Table II rewrite — we do NOT (soft ≠ protocol).
    any_soft_beat_best = any(s["beats_table_ii_best"] for s in summaries)
    # Fair rewrite would need protocol 110k/6-seed LNS3-alone improvement.
    # Soft multi-seed dual+LNS3 hit rates are consistency evidence only.
    pdf_rebuild = False
    table_ii_rewrite = False

    payload = {
        "generated": now,
        "finished": end,
        "stamp": stamp,
        "layout": LAYOUT,
        "seeds": SEEDS,
        "n_seeds": len(SEEDS),
        "n_workers": N_WORKERS,
        "wall_s": wall,
        "budgets": {
            "lns3_total": LNS3_TOTAL,
            "lns3_v2_boot": LNS3_V2_BOOT,
            "lns3_v1": LNS3_V1,
            "lns3_restarts": N_RESTARTS,
            "dual_max": DUAL_MAX,
            "dual_lns": DUAL_LNS,
            "dual_v2": DUAL_V2,
            "dual_pop": DUAL_POP,
            "dual_gen": DUAL_GEN,
            "note": "soft between Table II 110k and hit81 260k; not Table II protocol",
        },
        "skipped": ["Jobset08", "Mk01"],
        "summaries": summaries,
        "rows": rows,
        "pdf_rebuild": pdf_rebuild,
        "table_ii_rewrite": table_ii_rewrite,
        "any_soft_beat_table_ii_best": any_soft_beat_best,
        "honesty": (
            "Pure meta LNS-v3 + dual-pop soft multi-seed on certified Exact Bilge "
            "Layout1 (J01=70, J05=59, J07=81). Soft budgets ≠ Table II protocol "
            "(110k / 6 seeds LNS3-alone). Consistency hit-Exact rates only; "
            "do not rewrite Table II from this run. Skip J08 residual. "
            "Self reimpl; not Han official. No EasyChair; no PR merge."
        ),
    }
    json_path.write_text(json.dumps(payload, indent=2))

    # Markdown
    lines = [
        f"# Bilge pure-meta Exact consistency v1 (soft LNS3 + dual)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai); finished **{end}**",
        f"- Script: `scripts/fjsp_agv_bilge_meta_exact_consist_v1.py`",
        f"- JSON: `results/{stamp}.json`",
        f"- Layout1 Exact targets: J01=**70**, J05=**59**, J07=**81** (certified OPTIMAL)",
        f"- Seeds ({len(SEEDS)}): `{SEEDS}`",
        f"- Soft budgets: LNS3 **{LNS3_TOTAL}** (v2-boot {LNS3_V2_BOOT}, restarts={N_RESTARTS}); "
        f"dual **{DUAL_MAX}** (lns {DUAL_LNS})",
        f"- Workers: {N_WORKERS}; wall **{wall}s**",
        f"- Skipped: Jobset08 (residual +2 frozen), Mk01",
        "",
        "## Headline hit-Exact rates",
        "",
        "| jobset | Exact | best | mean | hit Exact | LNS3 hit | dual hit | Table II pub best/mean | soft beat pub best? |",
        "|---|---:|---:|---:|---:|---:|---:|---|:---:|",
    ]
    for s in summaries:
        lines.append(
            f"| {s['jobset']} | {s['exact']} | **{s['best']}** | {s['mean']:.4f} | "
            f"**{s['hit_exact_n']}/{s['n_seeds']}** ({100*s['hit_exact_rate']:.1f}%) | "
            f"{s['lns3_hit_n']}/{s['n_seeds']} | {s['dual_hit_n']}/{s['n_seeds']} | "
            f"{s['table_ii_pub_best']:g} / {s['table_ii_pub_mean']:.4f} | "
            f"{'yes' if s['beats_table_ii_best'] else 'no'} |"
        )

    lines += [
        "",
        "## Method best/mean by solver",
        "",
        "| jobset | LNS3 best/mean | dual best/mean | combined best/mean |",
        "|---|---|---|---|",
    ]
    for s in summaries:
        lines.append(
            f"| {s['jobset']} | {s['lns3_best']:g} / {s['lns3_mean']:.4f} | "
            f"{s['dual_best']:g} / {s['dual_mean']:.4f} | "
            f"**{s['best']:g}** / {s['mean']:.4f} |"
        )

    lines += ["", "## Per-seed", ""]
    for js, exact, _, _ in JOBSETS:
        lines += [
            f"### {js}+{LAYOUT} (Exact {exact})",
            "",
            "| seed | LNS3 | dual | best | hit | method | wall (s) |",
            "|---:|---:|---:|---:|:---:|---|---:|",
        ]
        for r in rows:
            if r.get("jobset") != js:
                continue
            hit = "True" if r.get("hit_exact") else "False"
            best = r.get("best")
            best_s = f"**{best:g}**" if r.get("hit_exact") else f"{best:g}"
            lines.append(
                f"| {r['seed']} | {r.get('lns3')} | {r.get('dual')} | {best_s} | "
                f"{hit} | {r.get('method','')} | {r.get('wall_s','')} |"
            )
        lines.append("")

    lines += [
        "## Table II / PDF gate",
        "",
        f"- Soft budgets beat published Table II best on ≥1 jobset? **{any_soft_beat_best}**",
        f"- Fair Table II rewrite (protocol 110k / 6-seed LNS3-alone)? **{table_ii_rewrite}** "
        "(this run is soft ≠ protocol; dual included — consistency only)",
        f"- PDF rebuild? **{pdf_rebuild}** (md/json/STATUS only; freeze ≤5p left alone)",
        "",
        "## Honesty",
        "",
        "- Pure meta LNS-v3 + dual-pop; no CP-warm seed.",
        "- Soft budgets between Table II protocol (110k) and hit81 (260k); **not** a fair "
        "Table II protocol rerun — published cells stay **J01 70/73.33, J05 61/61.67, J07 82/84.50**.",
        "- J07 Exact OPTIMAL 81 already hit by hit81-v1 (3/24); this run re-measures soft hit rate.",
        "- Skip J08 (+2 frozen). Self reimpl; not Han official.",
        "- No EasyChair submit; no PR #1 merge; no Mk01 thrash; no Deroussi Exact.",
        "",
    ]
    md_path.write_text("\n".join(lines))
    log_lines.append(f"DONE wall={wall}s pdf={pdf_rebuild} table_ii_rewrite={table_ii_rewrite}\n")
    log_path.write_text("".join(log_lines))
    print(f"DONE wall={wall}s -> {md_path}", flush=True)
    for s in summaries:
        print(
            f"  {s['jobset']}: best={s['best']} mean={s['mean']:.4f} "
            f"hit={s['hit_exact_n']}/{s['n_seeds']}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
