#!/usr/bin/env python3
"""Soft Exact-hit sweep v1 on remaining Layout1 Bilge Exact OPTIMALs.

hit81-style dual/LNS + struct polish on J02/J04/J09 (≥12 seeds).
Fold prior evidence for J01/J05/J07 (no redo). Skip J08 thrash.
No CP-warm. Consistency evidence — prefer md-only; do NOT rewrite Table II.
"""
from __future__ import annotations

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
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.dual_pop_v0 import DualPopConfig, run_dual_pop_v0
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import (
    LNS3Config,
    _crit_machine_agv_rebind,
    _job_globals,
    _ruin_recreate,
    run_lns_v3,
)

BILGE = ROOT / "data/instances/Bilge"
LAYOUT = "Layout1"

# ≥12 seeds; same first-12 as consist / mean-push (not full hit81 24)
SEEDS = [1, 2, 3, 4, 5, 42, 7, 8, 9, 10, 11, 12]

# Remaining Exact OPTIMAL Layout1 not yet hit81-swept (ledger). Skip J08.
# (name, exact, Table II LNS3 best, Table II LNS3 mean)
SWEEP = [
    ("Jobset02", 74.0, 74.0, 75.6667),
    ("Jobset04", 72.0, 72.0, 72.8333),
    ("Jobset09", 82.0, 82.0, 85.0),
]

# Prior campaigns folded into report (not re-run)
PRIOR = [
    {
        "jobset": "Jobset01",
        "exact": 70.0,
        "source": "consist-v1 soft 12-seed (180k LNS3+dual)",
        "n_seeds": 12,
        "best": 70.0,
        "mean": 70.6667,
        "n_hit": 7,
        "table_ii_best": 70.0,
        "table_ii_mean": 73.3333,
        "ref": "results/fjsp-agv-bilge-meta-exact-consist-v1.md",
        "rerun": False,
    },
    {
        "jobset": "Jobset05",
        "exact": 59.0,
        "source": "hit59-v1 hit81-style 24-seed",
        "n_seeds": 24,
        "best": 59.0,
        "mean": 60.375,
        "n_hit": 6,
        "table_ii_best": 61.0,
        "table_ii_mean": 61.6667,
        "ref": "results/fjsp-agv-j05-hit59-v1.md",
        "rerun": False,
    },
    {
        "jobset": "Jobset07",
        "exact": 81.0,
        "source": "hit81-v1 hit81-style 24-seed",
        "n_seeds": 24,
        "best": 81.0,
        "mean": 82.54,
        "n_hit": 3,
        "table_ii_best": 82.0,
        "table_ii_mean": 84.5,
        "ref": "results/fjsp-agv-j07-hit81-v1.md",
        "rerun": False,
    },
]

N_WORKERS = 3  # memory headroom


def eval_c(inst, chrom):
    return decode(inst, chrom, validate=False).cmax


def sticky_chain_machines(inst, mach, rng, rate=1.0):
    out = list(mach)
    for job in inst.jobs:
        ops = job.operations
        for i in range(len(ops) - 1):
            if rng.random() > rate:
                continue
            g1, g2 = ops[i].global_index, ops[i + 1].global_index
            common = set(ops[i].machines()) & set(ops[i + 1].machines())
            if not common:
                continue
            if out[g1] in common:
                out[g2] = out[g1]
            elif out[g2] in common:
                out[g1] = out[g2]
            else:
                best_m, best_s = None, 1e18
                for m in common:
                    s = ops[i].processing_time(m) + ops[i + 1].processing_time(m)
                    if s < best_s:
                        best_m, best_s = m, s
                out[g1] = out[g2] = best_m
    return out


def alt_agv(n_ops, n_agvs, phase=0):
    return tuple(1 + ((i + phase) % n_agvs) for i in range(n_ops))


def greedy_agv(inst, seq, mach):
    n_agvs = inst.n_agvs
    t_agv = [0.0] * n_agvs
    agv_pos = [0] * n_agvs
    t_mach = [0.0] * inst.n_machines
    t_job = [0.0] * inst.n_jobs
    job_count: dict[int, int] = {}
    agv_assign: list[int] = []
    for seq_pos, jid in enumerate(seq):
        k = job_count.get(jid, 0)
        job_count[jid] = k + 1
        op = inst.jobs[jid - 1].operations[k]
        g = op.global_index
        m = mach[g]
        m_idx = m - 1
        start_loc = 0 if k == 0 else mach[inst.jobs[jid - 1].operations[k - 1].global_index]
        if start_loc == m:
            agv_assign.append(1 + (seq_pos % n_agvs))
            ready = max(t_job[jid - 1], t_mach[m_idx])
            fin = ready + op.processing_time(m)
            t_job[jid - 1] = fin
            t_mach[m_idx] = fin
        else:
            best_a, best_drop = 0, 1e18
            for a in range(n_agvs):
                empty = inst.layout.time(agv_pos[a], start_loc)
                pickup = max(t_agv[a] + empty, t_job[jid - 1])
                drop = pickup + inst.layout.time(start_loc, m)
                if drop < best_drop:
                    best_drop = drop
                    best_a = a
            agv_assign.append(best_a + 1)
            a = best_a
            empty = inst.layout.time(agv_pos[a], start_loc)
            pickup = max(t_agv[a] + empty, t_job[jid - 1])
            drop = pickup + inst.layout.time(start_loc, m)
            t_agv[a] = drop
            agv_pos[a] = m
            ready = max(drop, t_mach[m_idx])
            fin = ready + op.processing_time(m)
            t_job[jid - 1] = fin
            t_mach[m_idx] = fin
    return tuple(agv_assign)


def struct_polish(inst, chrom, seed, target, budget=30000):
    rng = random.Random(seed + 91711)
    jg = _job_globals(inst)
    best = chrom
    best_c = eval_c(inst, best)
    used = 1
    if best_c <= target + 1e-9:
        return best, best_c, used
    for rate in (1.0, 0.7, 0.4):
        mach = sticky_chain_machines(inst, best.machine_assign, rng, rate=rate)
        for agv in (
            greedy_agv(inst, best.op_sequence, mach),
            alt_agv(inst.n_ops, inst.n_agvs, 0),
            alt_agv(inst.n_ops, inst.n_agvs, 1),
            best.agv_assign,
        ):
            cand = Chromosome(best.op_sequence, tuple(mach), tuple(agv))
            c = eval_c(inst, cand)
            used += 1
            if c + 1e-12 < best_c:
                best, best_c = cand, c
                if best_c <= target + 1e-9:
                    return best, best_c, used
    step = 0
    while used < budget:
        left = budget - used
        if left < 30:
            break
        r = rng.random()
        if r < 0.45:
            cand, c, u = _ruin_recreate(
                inst, best, rng, jg, min(left, 500), 0.35 + 0.5 * (step % 5) / 4.0, 4,
                allow_agv_wait=True, allow_empty_travel=True,
            )
        elif r < 0.7:
            mach = sticky_chain_machines(inst, best.machine_assign, rng, rate=0.6)
            seq = list(best.op_sequence)
            if len(seq) > 4 and rng.random() < 0.5:
                a = rng.randrange(0, len(seq) - 2)
                L = rng.randint(2, min(5, len(seq) - a))
                w = seq[a : a + L]
                rng.shuffle(w)
                seq[a : a + L] = w
            agv = greedy_agv(inst, tuple(seq), mach)
            cand = Chromosome(tuple(seq), tuple(mach), agv)
            c = eval_c(inst, cand)
            u = 1
        else:
            cand, c, u, _ = _crit_machine_agv_rebind(inst, best, best_c, rng, min(left, 300))
        used += max(1, u)
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            if best_c <= target + 1e-9:
                return best, best_c, used
        step += 1
    return best, best_c, used


def run_one(jobset: str, exact: float, seed: int) -> dict:
    inst = load_nsga_instance(BILGE, jobset, LAYOUT)
    t0 = time.perf_counter()

    t1 = time.perf_counter()
    l3 = run_lns_v3(
        inst,
        LNS3Config(
            seed=seed,
            max_evaluations=260000,
            v2_budget=90000,
            v1_budget=18000,
            warm_pop=60,
            warm_gen=120,
            n_restarts=5,
            restart_stagnate=35,
            pool_size=14,
            n_extra_random=8,
            sa_t0=12.0,
            destroy_frac_max=0.98,
        ),
    )
    w3 = time.perf_counter() - t1

    t2 = time.perf_counter()
    dp = run_dual_pop_v0(
        inst,
        DualPopConfig(
            seed=seed,
            max_evaluations=260000,
            pop_m=28,
            pop_a=28,
            n_gen=90,
            exchange_every=4,
            n_exchange=4,
            lns_budget=150000,
            v2_budget=55000,
        ),
    )
    wd = time.perf_counter() - t2

    elite = l3.best if l3.best_cmax <= dp.best_cmax else dp.best
    elite_c = min(l3.best_cmax, dp.best_cmax)
    source = "lns3" if l3.best_cmax <= dp.best_cmax else "dual"
    t3 = time.perf_counter()
    pol, pol_c, pol_used = struct_polish(inst, elite, seed, exact, budget=30000)
    wp = time.perf_counter() - t3

    best_c = min(l3.best_cmax, dp.best_cmax, pol_c)
    hit = best_c <= exact + 1e-9
    if abs(best_c - l3.best_cmax) < 1e-9 and l3.best_cmax <= dp.best_cmax and l3.best_cmax <= pol_c:
        method = "lns3"
    elif abs(best_c - dp.best_cmax) < 1e-9 and dp.best_cmax <= l3.best_cmax and dp.best_cmax <= pol_c:
        method = "dual"
    elif abs(best_c - pol_c) < 1e-9:
        method = f"{source}+struct"
    else:
        method = source
    if pol_c + 1e-12 < elite_c and abs(best_c - pol_c) < 1e-9:
        method = f"{source}+struct"

    return {
        "jobset": jobset,
        "exact": exact,
        "seed": seed,
        "lns3": float(l3.best_cmax),
        "dual": float(dp.best_cmax),
        "struct": float(pol_c),
        "best": float(best_c),
        "hit": hit,
        "method": method,
        "lns3_wall_s": round(w3, 3),
        "dual_wall_s": round(wd, 3),
        "struct_wall_s": round(wp, 3),
        "struct_evals": pol_used,
        "wall_s": round(time.perf_counter() - t0, 3),
        "lns3_evals": l3.evaluations,
        "dual_evals": dp.evaluations,
    }


def summarize(rows: list[dict], exact: float) -> dict:
    bests = [r["best"] for r in rows if "best" in r and r["best"] < 1e8]
    lns3s = [r["lns3"] for r in rows if "lns3" in r]
    duals = [r["dual"] for r in rows if "dual" in r]
    structs = [r["struct"] for r in rows if "struct" in r]
    n_hit = sum(1 for r in rows if r.get("hit"))
    return {
        "n_seeds": len(rows),
        "best": min(bests) if bests else None,
        "mean": statistics.mean(bests) if bests else None,
        "n_hit": n_hit,
        "hit_rate": n_hit / len(rows) if rows else 0.0,
        "lns3_best": min(lns3s) if lns3s else None,
        "lns3_mean": statistics.mean(lns3s) if lns3s else None,
        "dual_best": min(duals) if duals else None,
        "dual_mean": statistics.mean(duals) if duals else None,
        "struct_best": min(structs) if structs else None,
        "struct_mean": statistics.mean(structs) if structs else None,
        "hit_exact": bool(bests) and min(bests) <= exact + 1e-9,
    }


def main() -> int:
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    out = ROOT / "results"
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "fjsp-agv-bilge-hit-sweep-v1-run.log"
    json_path = out / "fjsp-agv-bilge-hit-sweep-v1.json"
    md_path = out / "fjsp-agv-bilge-hit-sweep-v1.md"

    tasks = [(js, ex, s) for js, ex, _, _ in SWEEP for s in SEEDS]
    header = (
        f"bilge-hit-sweep-v1 start {now}\n"
        f"sweep={[js for js,_,_,_ in SWEEP]} seeds={SEEDS} n_tasks={len(tasks)} "
        f"workers={N_WORKERS}\n"
        f"budgets: LNS3=260k (v2boot=90k,restarts=5); dual=260k; struct=30k\n"
        f"skip: J08 thrash; redo J01/J05/J07 (fold prior)\n"
    )
    print(header, end="", flush=True)
    log_lines = [header]

    rows: list[dict] = []
    t_all = time.perf_counter()
    with ProcessPoolExecutor(max_workers=N_WORKERS) as ex:
        futs = {ex.submit(run_one, js, exact, seed): (js, exact, seed) for js, exact, seed in tasks}
        for fut in as_completed(futs):
            js, exact, seed = futs[fut]
            try:
                row = fut.result()
            except Exception as e:
                row = {
                    "jobset": js,
                    "exact": exact,
                    "seed": seed,
                    "error": str(e),
                    "best": 1e9,
                    "hit": False,
                }
            rows.append(row)
            line = (
                f"{js} seed={seed}: LNS3={row.get('lns3')} dual={row.get('dual')} "
                f"struct={row.get('struct')} best={row.get('best')} "
                f"hit={row.get('hit')} method={row.get('method')} wall={row.get('wall_s')}s"
            )
            print(line, flush=True)
            log_lines.append(line + "\n")
            log_path.write_text("".join(log_lines))

    wall = round(time.perf_counter() - t_all, 2)
    rows.sort(key=lambda r: (r["jobset"], r["seed"]))

    sweep_summaries = []
    for js, exact, t2b, t2m in SWEEP:
        js_rows = [r for r in rows if r["jobset"] == js]
        sm = summarize(js_rows, exact)
        sweep_summaries.append(
            {
                "jobset": js,
                "exact": exact,
                "table_ii_best": t2b,
                "table_ii_mean": t2m,
                "source": "hit-sweep-v1 hit81-style 12-seed",
                "rerun": True,
                **sm,
                "rows": [{k: v for k, v in r.items() if k != "chrom"} for r in js_rows],
            }
        )

    # Combined headline: prior fold + new sweep
    headline = []
    for p in PRIOR:
        headline.append(
            {
                "jobset": p["jobset"],
                "exact": p["exact"],
                "best": p["best"],
                "mean": p["mean"],
                "n_hit": p["n_hit"],
                "n_seeds": p["n_seeds"],
                "hit_rate": p["n_hit"] / p["n_seeds"],
                "source": p["source"],
                "ref": p["ref"],
                "rerun": False,
                "table_ii_best": p["table_ii_best"],
                "table_ii_mean": p["table_ii_mean"],
            }
        )
    for sm in sweep_summaries:
        headline.append(
            {
                "jobset": sm["jobset"],
                "exact": sm["exact"],
                "best": sm["best"],
                "mean": sm["mean"],
                "n_hit": sm["n_hit"],
                "n_seeds": sm["n_seeds"],
                "hit_rate": sm["hit_rate"],
                "source": sm["source"],
                "ref": "results/fjsp-agv-bilge-hit-sweep-v1.md",
                "rerun": True,
                "table_ii_best": sm["table_ii_best"],
                "table_ii_mean": sm["table_ii_mean"],
            }
        )
    # order J01,J02,J04,J05,J07,J09
    order = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset09"]
    headline.sort(key=lambda h: order.index(h["jobset"]) if h["jobset"] in order else 99)

    finished = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    payload = {
        "generated": now,
        "finished": finished,
        "protocol": (
            "hit81-style: LNS3 260k (v2boot 90k, restarts=5) + dual 260k + struct polish 30k; "
            "no CP-warm"
        ),
        "seeds_sweep": SEEDS,
        "n_workers": N_WORKERS,
        "wall_s": wall,
        "skipped": ["Jobset08 (+2 residual frozen)", "Jobset03/06/10 (no Exact row)"],
        "prior_folded": PRIOR,
        "headline": headline,
        "sweep": sweep_summaries,
        "pdf_rebuild": False,
        "honesty": (
            "Soft Exact-hit evidence only. Soft/hit81 budgets ≠ Table II protocol "
            "(110k/6-seed LNS3-alone). Do not rewrite Table II. Self reimpl; Bilge Layout1 "
            "Exact 7/7 OPTIMAL. No EasyChair; no PR merge; no Mk01/J08 thrash; no Deroussi Exact."
        ),
    }
    json_path.write_text(json.dumps(payload, indent=2))

    md = [
        "# Bilge Exact-hit sweep v1 (soft hit81-style)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai); finished **{finished}**",
        f"- Script: `scripts/fjsp_agv_bilge_hit_sweep_v1.py`",
        f"- JSON: `results/fjsp-agv-bilge-hit-sweep-v1.json`",
        f"- New sweep: Jobset02 / Jobset04 / Jobset09 (Layout1 Exact OPTIMAL)",
        f"- Seeds ({len(SEEDS)}): `{SEEDS}`",
        f"- Budgets: LNS3 **260k** (v2-boot 90k, restarts=5); dual **260k**; struct polish **30k**",
        f"- Workers: {N_WORKERS}; wall **{wall}s**",
        f"- Folded prior (no redo): J01 consist-v1 **7/12**; J05 hit59 **6/24**; J07 hit81 **3/24**",
        f"- Skipped: Jobset08 thrash; Jobset03/06/10 (no Exact row)",
        f"- PDF rebuild: **no** (consistency evidence; soft ≠ Table II protocol)",
        "",
        "## Headline (Exact / best / mean / hit-rate)",
        "",
        "| jobset | Exact | best | mean | hit Exact | source | Table II pub best/mean | soft beat pub best? |",
        "|---|---:|---:|---:|---:|---|---|:---:|",
    ]
    for h in headline:
        beat = "yes" if h["best"] is not None and h["best"] + 1e-9 < h["table_ii_best"] else "no"
        mean_s = f"{h['mean']:.4f}" if h["mean"] is not None else "n/a"
        md.append(
            f"| {h['jobset']} | {h['exact']:g} | **{h['best']}** | {mean_s} | "
            f"**{h['n_hit']}/{h['n_seeds']}** ({100*h['hit_rate']:.1f}%) | "
            f"{h['source']} | {h['table_ii_best']:g} / {h['table_ii_mean']:g} | {beat} |"
        )

    md += [
        "",
        "## New sweep method best/mean",
        "",
        "| jobset | Exact | LNS3 best/mean | dual best/mean | after struct best/mean | combined best/mean | hit |",
        "|---|---:|---|---|---|---|---:|",
    ]
    for sm in sweep_summaries:
        md.append(
            f"| {sm['jobset']} | {sm['exact']:g} | "
            f"{sm['lns3_best']:g} / {sm['lns3_mean']:.4f} | "
            f"{sm['dual_best']:g} / {sm['dual_mean']:.4f} | "
            f"{sm['struct_best']:g} / {sm['struct_mean']:.4f} | "
            f"**{sm['best']}** / {sm['mean']:.4f} | "
            f"**{sm['n_hit']}/{sm['n_seeds']}** |"
        )

    for sm in sweep_summaries:
        md += [
            "",
            f"### {sm['jobset']}+Layout1 (Exact {sm['exact']:g})",
            "",
            "| seed | LNS3 | dual | struct | best | hit | method | wall (s) |",
            "|---:|---:|---:|---:|---:|:---:|---|---:|",
        ]
        for r in sm["rows"]:
            if "error" in r:
                md.append(f"| {r['seed']} | ERR | | | | | {r['error'][:40]} | |")
            else:
                md.append(
                    f"| {r['seed']} | {r['lns3']:g} | {r['dual']:g} | {r['struct']:g} | "
                    f"**{r['best']:g}** | {r['hit']} | {r['method']} | {r['wall_s']} |"
                )

    md += [
        "",
        "## Verdict",
        "",
        "Soft Exact-hit coverage across Bilge Layout1 Exact OPTIMALs (excl. J08 residual):",
    ]
    for h in headline:
        md.append(
            f"- **{h['jobset']}**: Exact {h['exact']:g}; best **{h['best']}**; "
            f"mean {h['mean']:.4f}; hit **{h['n_hit']}/{h['n_seeds']}** ({h['source']})"
        )
    md += [
        "",
        "Table II published LNS3 protocol cells unchanged (soft/hit81 ≠ 110k/6-seed LNS3-alone).",
        "**No PDF rebuild.** Package remains READY.",
        "",
        "## Honesty",
        "",
        f"- {payload['honesty']}",
        "- No EasyChair submit; no PR #1 merge; no Mk01 thrash; no plain J08 budget thrash; no Deroussi Exact.",
        "",
    ]
    md_path.write_text("\n".join(md))
    log_lines.append(f"FINAL wall={wall}s finished={finished}\n")
    for sm in sweep_summaries:
        log_lines.append(
            f"  {sm['jobset']}: best={sm['best']} mean={sm['mean']:.4f} "
            f"hit={sm['n_hit']}/{sm['n_seeds']}\n"
        )
    log_path.write_text("".join(log_lines))
    print(f"FINAL wall={wall}s", flush=True)
    for sm in sweep_summaries:
        print(
            f"  {sm['jobset']}: best={sm['best']} mean={sm['mean']:.4f} "
            f"hit={sm['n_hit']}/{sm['n_seeds']}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
