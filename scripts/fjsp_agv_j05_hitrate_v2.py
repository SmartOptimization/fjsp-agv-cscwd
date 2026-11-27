#!/usr/bin/env python3
"""Jobset05 Exact-hit-rate campaign v2.

Raise hit rate vs hit59-v1 (6/24 → target ≥12/48 or ≥25%) with stronger
budgets + near-miss secondary restarts (j07-hitrate-v2 style). Best must
remain Exact 59. No CP-warm seeding. No J08/Mk01/Deroussi thrash.
Table II protocol cells stay 61/61.67.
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
TARGET = 59.0
PRIOR_BEST = 59.0  # hit59-v1 already closed Exact
PRIOR_HIT_V1 = "6/24"
PRIOR_MEAN_V1 = 60.375
PRIOR_HIT_SEEDS_V1 = [8, 9, 10, 11, 47, 59]
PRIOR_TABLE_II = "61/61.67"

# 48 seeds: hit59-v1's 24 + 24 new primes/odds
SEEDS_V1 = [
    1, 2, 3, 4, 5, 42, 7, 8, 9, 10, 11, 12,
    13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59,
]
SEEDS_NEW = [
    61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109,
    113, 127, 131, 137, 139, 149, 151, 157, 163, 167, 173, 179,
]
SEEDS = SEEDS_V1 + SEEDS_NEW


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


def struct_polish(inst, chrom, seed, budget=50000):
    """Sticky / greedy-AGV / ruin polish from an elite (no CP chrom)."""
    rng = random.Random(seed + 91711)
    jg = _job_globals(inst)
    best = chrom
    best_c = eval_c(inst, best)
    used = 1
    if best_c <= TARGET + 1e-9:
        return best, best_c, used
    for rate in (1.0, 0.85, 0.7, 0.5, 0.3):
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
                if best_c <= TARGET + 1e-9:
                    return best, best_c, used
    step = 0
    while used < budget:
        left = budget - used
        if left < 30:
            break
        r = rng.random()
        if r < 0.45:
            cand, c, u = _ruin_recreate(
                inst, best, rng, jg, min(left, 600), 0.35 + 0.5 * (step % 5) / 4.0, 4,
                allow_agv_wait=True, allow_empty_travel=True,
            )
        elif r < 0.7:
            mach = sticky_chain_machines(inst, best.machine_assign, rng, rate=0.6)
            seq = list(best.op_sequence)
            if len(seq) > 4 and rng.random() < 0.55:
                a = rng.randrange(0, len(seq) - 2)
                L = rng.randint(2, min(6, len(seq) - a))
                w = seq[a : a + L]
                rng.shuffle(w)
                seq[a : a + L] = w
            agv = greedy_agv(inst, tuple(seq), mach)
            cand = Chromosome(tuple(seq), tuple(mach), agv)
            c = eval_c(inst, cand)
            u = 1
        else:
            cand, c, u, _ = _crit_machine_agv_rebind(inst, best, best_c, rng, min(left, 400))
        used += max(1, u)
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            if best_c <= TARGET + 1e-9:
                return best, best_c, used
        step += 1
    return best, best_c, used


def run_lns3(inst, seed, max_evals, v2_budget, n_restarts):
    return run_lns_v3(
        inst,
        LNS3Config(
            seed=seed,
            max_evaluations=max_evals,
            v2_budget=v2_budget,
            v1_budget=22000,
            warm_pop=72,
            warm_gen=140,
            n_restarts=n_restarts,
            restart_stagnate=30,
            pool_size=16,
            n_extra_random=10,
            sa_t0=14.0,
            destroy_frac_max=0.98,
        ),
    )


def run_dual(inst, seed, max_evals, lns_budget, v2_budget, n_gen):
    return run_dual_pop_v0(
        inst,
        DualPopConfig(
            seed=seed,
            max_evaluations=max_evals,
            pop_m=32,
            pop_a=32,
            n_gen=n_gen,
            exchange_every=3,
            n_exchange=5,
            lns_budget=lns_budget,
            v2_budget=v2_budget,
        ),
    )


def run_one_seed(seed: int) -> dict:
    inst = load_nsga_instance(BILGE, "Jobset05", "Layout1")
    t0 = time.perf_counter()

    # Primary: stronger than hit59-v1 (~1.5×; j07-hitrate-v2 budgets)
    t1 = time.perf_counter()
    l3 = run_lns3(inst, seed, max_evals=400000, v2_budget=130000, n_restarts=7)
    w3 = time.perf_counter() - t1

    t2 = time.perf_counter()
    dp = run_dual(inst, seed, max_evals=380000, lns_budget=220000, v2_budget=80000, n_gen=110)
    wd = time.perf_counter() - t2

    # Polish BOTH elites (not only the better) — raises chance of closing 60→59
    t3 = time.perf_counter()
    pol_l, pol_l_c, used_l = struct_polish(inst, l3.best, seed, budget=50000)
    pol_d, pol_d_c, used_d = struct_polish(inst, dp.best, seed + 333, budget=50000)
    wp = time.perf_counter() - t3

    best_c = min(l3.best_cmax, dp.best_cmax, pol_l_c, pol_d_c)
    method_parts = []
    if l3.best_cmax <= TARGET + 1e-9:
        method_parts.append("lns3")
    if dp.best_cmax <= TARGET + 1e-9:
        method_parts.append("dual")
    if pol_l_c <= TARGET + 1e-9 and l3.best_cmax > TARGET + 1e-9:
        method_parts.append("lns3+struct")
    if pol_d_c <= TARGET + 1e-9 and dp.best_cmax > TARGET + 1e-9:
        method_parts.append("dual+struct")

    bonus = None
    wb = 0.0
    # Near-miss secondary restarts (offset seeds) if Exact not yet hit
    if best_c > TARGET + 1e-9:
        t4 = time.perf_counter()
        l3b = run_lns3(inst, seed + 30011, max_evals=220000, v2_budget=80000, n_restarts=4)
        dpb = run_dual(inst, seed + 7919, max_evals=220000, lns_budget=140000, v2_budget=55000, n_gen=70)
        pol_b1, pol_b1_c, u_b1 = struct_polish(inst, l3b.best, seed + 501, budget=40000)
        pol_b2, pol_b2_c, u_b2 = struct_polish(inst, dpb.best, seed + 777, budget=40000)
        wb = time.perf_counter() - t4
        bonus = {
            "lns3b": float(l3b.best_cmax),
            "dualb": float(dpb.best_cmax),
            "struct_lns3b": float(pol_b1_c),
            "struct_dualb": float(pol_b2_c),
            "lns3b_evals": l3b.evaluations,
            "dualb_evals": dpb.evaluations,
            "struct_evals_b": u_b1 + u_b2,
        }
        cand_best = min(l3b.best_cmax, dpb.best_cmax, pol_b1_c, pol_b2_c)
        if cand_best + 1e-12 < best_c:
            best_c = cand_best
        if l3b.best_cmax <= TARGET + 1e-9:
            method_parts.append("lns3-bonus")
        if dpb.best_cmax <= TARGET + 1e-9:
            method_parts.append("dual-bonus")
        if pol_b1_c <= TARGET + 1e-9 and l3b.best_cmax > TARGET + 1e-9:
            method_parts.append("lns3-bonus+struct")
        if pol_b2_c <= TARGET + 1e-9 and dpb.best_cmax > TARGET + 1e-9:
            method_parts.append("dual-bonus+struct")

    hit = best_c <= TARGET + 1e-9
    if not method_parts:
        # attribute to best primary source
        elite_c = min(l3.best_cmax, dp.best_cmax, pol_l_c, pol_d_c)
        if abs(elite_c - l3.best_cmax) < 1e-9:
            method_parts.append("lns3")
        elif abs(elite_c - dp.best_cmax) < 1e-9:
            method_parts.append("dual")
        elif abs(elite_c - pol_l_c) < 1e-9:
            method_parts.append("lns3+struct")
        else:
            method_parts.append("dual+struct")
    method = "+".join(method_parts) if hit else method_parts[0]

    chrom = None
    if hit:
        # prefer any chrom that hits; reconstruct via re-eval of elites
        candidates = [
            (l3.best, l3.best_cmax),
            (dp.best, dp.best_cmax),
            (pol_l, pol_l_c),
            (pol_d, pol_d_c),
        ]
        if bonus is not None:
            # re-run polish not available; stash None unless primary hit
            pass
        for ch, c in candidates:
            if c <= TARGET + 1e-9:
                chrom = ch
                break

    row = {
        "seed": seed,
        "lns3": float(l3.best_cmax),
        "dual": float(dp.best_cmax),
        "struct_lns3": float(pol_l_c),
        "struct_dual": float(pol_d_c),
        "best": float(best_c),
        "hit59": hit,
        "method": method,
        "lns3_wall_s": round(w3, 3),
        "dual_wall_s": round(wd, 3),
        "struct_wall_s": round(wp, 3),
        "bonus_wall_s": round(wb, 3),
        "struct_evals": used_l + used_d,
        "wall_s": round(time.perf_counter() - t0, 3),
        "lns3_evals": l3.evaluations,
        "dual_evals": dp.evaluations,
        "used_bonus": bonus is not None,
        "in_v1_seedset": seed in SEEDS_V1,
    }
    if bonus is not None:
        row["bonus"] = bonus
    if chrom is not None:
        row["chrom"] = {
            "op_sequence": list(chrom.op_sequence),
            "machine_assign": list(chrom.machine_assign),
            "agv_assign": list(chrom.agv_assign),
            "cmax": float(best_c),
        }
    return row


def main() -> int:
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    out = ROOT / "results"
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "fjsp-agv-j05-hitrate-v2-run.log"
    console_path = out / "fjsp-agv-j05-hitrate-v2-console.log"
    json_path = out / "fjsp-agv-j05-hitrate-v2.json"
    md_path = out / "fjsp-agv-j05-hitrate-v2.md"
    chrom_path = out / "_j05_hitrate_v2_chrom.json"

    n_workers = 3  # leave headroom (mem tight; sibling alns running @99%)
    header = (
        f"j05-hitrate-v2 start {now}\n"
        f"seeds={SEEDS} n={len(SEEDS)} workers={n_workers}\n"
        f"target={TARGET} prior_hit59_v1={PRIOR_HIT_V1} prior_mean_v1={PRIOR_MEAN_V1}\n"
        f"budgets: LNS3=400k (v2boot=130k,restarts=7); dual=380k; "
        f"struct polish=50k×2 elites; near-miss bonus LNS3=220k+dual=220k+struct40k×2\n"
    )
    print(header, end="", flush=True)
    log_lines = [header]
    console_lines = [header]

    rows: list[dict] = []
    t_all = time.perf_counter()
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        futs = {ex.submit(run_one_seed, s): s for s in SEEDS}
        for fut in as_completed(futs):
            seed = futs[fut]
            try:
                row = fut.result()
            except Exception as e:
                row = {"seed": seed, "error": str(e), "best": 1e9, "hit59": False}
            rows.append(row)
            line = (
                f"seed={seed}: LNS3={row.get('lns3')} dual={row.get('dual')} "
                f"sl={row.get('struct_lns3')} sd={row.get('struct_dual')} "
                f"best={row.get('best')} hit={row.get('hit59')} "
                f"method={row.get('method')} bonus={row.get('used_bonus')} "
                f"wall={row.get('wall_s')}s"
            )
            print(line, flush=True)
            log_lines.append(line + "\n")
            console_lines.append(line + "\n")
            log_path.write_text("".join(log_lines))
            console_path.write_text("".join(console_lines))

    rows.sort(key=lambda r: r["seed"])
    bests = [r["best"] for r in rows if "best" in r and r["best"] < 1e8]
    overall_best = min(bests) if bests else None
    overall_mean = statistics.mean(bests) if bests else None
    n_hit = sum(1 for r in rows if r.get("hit59"))
    hit = overall_best is not None and overall_best <= TARGET + 1e-9
    wall = round(time.perf_counter() - t_all, 2)

    # Overlap with v1 seed set for fair rate compare
    v1_rows = [r for r in rows if r.get("in_v1_seedset")]
    v1_hits = sum(1 for r in v1_rows if r.get("hit59"))
    v1_bests = [r["best"] for r in v1_rows if "best" in r and r["best"] < 1e8]
    v1_mean = statistics.mean(v1_bests) if v1_bests else None
    new_rows = [r for r in rows if not r.get("in_v1_seedset")]
    new_hits = sum(1 for r in new_rows if r.get("hit59"))

    rate_all = n_hit / len(rows) if rows else 0.0
    rate_v1_overlap = v1_hits / len(v1_rows) if v1_rows else 0.0
    # Clear improve (per brief): ≥12/48 overall OR rate ≥25% (with ≥12 hits preferred)
    # Also count v1-overlap ≥12/24 as clear (double prior 6/24).
    clear_improve = (n_hit >= 12) or (rate_all >= 0.25 and n_hit >= 12) or (v1_hits >= 12)
    pdf_rebuild = bool(clear_improve and hit and overall_best is not None and abs(overall_best - TARGET) < 1e-9)

    for r in rows:
        if r.get("hit59") and r.get("chrom"):
            chrom_path.write_text(json.dumps(r["chrom"], indent=2))
            break

    hit_seeds = [r["seed"] for r in rows if r.get("hit59")]
    payload = {
        "generated": now,
        "instance": "Jobset05+Layout1",
        "exact": 59,
        "prior_hit59_v1": PRIOR_HIT_V1,
        "prior_mean_v1": PRIOR_MEAN_V1,
        "prior_hit_seeds_v1": PRIOR_HIT_SEEDS_V1,
        "n_seeds": len(rows),
        "seeds": SEEDS,
        "seeds_v1_overlap": SEEDS_V1,
        "seeds_new": SEEDS_NEW,
        "best": overall_best,
        "mean": overall_mean,
        "n_hit59": n_hit,
        "hit_rate": f"{n_hit}/{len(rows)}",
        "hit_seeds": hit_seeds,
        "v1_overlap_hits": v1_hits,
        "v1_overlap_n": len(v1_rows),
        "v1_overlap_rate": f"{v1_hits}/{len(v1_rows)}",
        "v1_overlap_mean": v1_mean,
        "new_seeds_hits": new_hits,
        "new_seeds_n": len(new_rows),
        "clear_improve_vs_v1_6_24": clear_improve,
        "hit59": hit,
        "wall_s": wall,
        "n_workers": n_workers,
        "rows": [{k: v for k, v in r.items() if k != "chrom"} for r in rows],
        "pdf_rebuild": pdf_rebuild,
        "table_ii_unchanged": PRIOR_TABLE_II,
        "honesty": (
            "Pure meta only (stronger LNS-v3 + dual-pop + dual-elite sticky/struct polish "
            "+ near-miss offset restarts; j07-hitrate-v2-style). No CP chromosome seeded. "
            "Self reimpl; not Han official. Exact Jobset05 OPTIMAL 59 (Bilge Layout1). "
            "Table II protocol cells stay 61/61.67."
        ),
    }
    if chrom_path.exists():
        payload["hit_chrom_path"] = str(chrom_path)
    json_path.write_text(json.dumps(payload, indent=2))

    md = [
        f"# Jobset05 Exact hit-rate v2",
        f"",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `scripts/fjsp_agv_j05_hitrate_v2.py`",
        f"- Instance: Jobset05+Layout1",
        f"- Exact: **OPTIMAL 59** (Bilge Layout1)",
        f"- Prior hit59-v1: **{PRIOR_HIT_V1}**, mean **{PRIOR_MEAN_V1}**, seeds {PRIOR_HIT_SEEDS_V1}",
        f"- Seeds ({len(SEEDS)}): v1-overlap 24 + new 24",
        f"- Workers: {n_workers}; wall **{wall}s**",
        f"",
        f"## Headline",
        f"",
        f"| metric | value |",
        f"|---|---:|",
        f"| **best** | **{overall_best}** |",
        f"| **mean** (seed-bests) | **{overall_mean:.4f}** |" if overall_mean is not None else "| mean | n/a |",
        f"| hit Exact 59 | **{n_hit}/{len(rows)}** ({rate_all:.1%}) |",
        f"| hit seeds | `{hit_seeds}` |",
        f"| v1-overlap rate | **{v1_hits}/{len(v1_rows)}** (prior 6/24) |",
        f"| v1-overlap mean | {v1_mean:.4f} |" if v1_mean is not None else "| v1-overlap mean | n/a |",
        f"| new-seed hits | **{new_hits}/{len(new_rows)}** |",
        f"| clear improve (≥12/48 or ≥25% with ≥12 hits or ≥12/24 overlap) | **{clear_improve}** |",
        f"| PDF rebuild | **{pdf_rebuild}** |",
        f"| Table II protocol | **unchanged {PRIOR_TABLE_II}** |",
        f"",
        f"## Method (pure meta, stronger than hit59-v1; j07-hitrate-v2-style)",
        f"",
        f"1. Intensified LNS-v3: **400k** evals, v2-boot 130k, **7** restarts, pop=72/gen=140",
        f"2. Dual-pop v0: **380k** evals, pop_m=pop_a=32, n_gen=110, LNS intensify 220k",
        f"3. Sticky/struct polish **50k on BOTH** LNS3 and dual elites",
        f"4. If still >59: near-miss **bonus** offset LNS3(seed+30011, 220k) + dual(seed+7919, 220k) + polish 40k×2",
        f"5. **No CP-warm seed**",
        f"",
        f"## Per-seed",
        f"",
        f"| seed | LNS3 | dual | structL | structD | best | hit | method | bonus | wall (s) |",
        f"|---:|---:|---:|---:|---:|---:|:---:|---|:---:|---:|",
    ]
    for r in rows:
        if "error" in r:
            md.append(f"| {r['seed']} | ERR | | | | | | {r['error'][:40]} | | |")
        else:
            md.append(
                f"| {r['seed']} | {r['lns3']:g} | {r['dual']:g} | "
                f"{r.get('struct_lns3', float('nan')):g} | {r.get('struct_dual', float('nan')):g} | "
                f"**{r['best']:g}** | {r['hit59']} | {r['method']} | "
                f"{r.get('used_bonus')} | {r['wall_s']} |"
            )
    md += [
        f"",
        f"## Verdict",
        f"",
    ]
    if clear_improve:
        md.append(
            f"Hit-rate **clearly improved** vs hit59-v1 6/24: now **{n_hit}/{len(rows)}** "
            f"(v1-overlap **{v1_hits}/24**). best={overall_best}, mean={overall_mean:.4f}. "
            f"Paper J05 fraction should update; PDF rebuild **{pdf_rebuild}** if ≤5 pages. "
            f"Table II stays {PRIOR_TABLE_II}."
        )
    else:
        md.append(
            f"Hit-rate **not** clearly improved enough (need ≥12/48 or ≥25% with ≥12 hits or ≥12/24 overlap). "
            f"Got **{n_hit}/{len(rows)}** (v1-overlap **{v1_hits}/24**). best={overall_best}, "
            f"mean={overall_mean}. **No PDF rebuild**; md+STATUS + camera-ready-delta only. "
            f"Table II stays {PRIOR_TABLE_II}."
        )
    md += [
        f"",
        f"## Honesty",
        f"",
        f"- {payload['honesty']}",
        f"- No EasyChair submit; no PR merge; no J08/Mk01/Deroussi Exact thrash.",
        f"- Table II protocol cells stay **{PRIOR_TABLE_II}**.",
        f"",
    ]
    md_path.write_text("\n".join(md))
    final = (
        f"FINAL best={overall_best} mean={overall_mean} "
        f"hits={n_hit}/{len(rows)} v1_overlap={v1_hits}/24 "
        f"clear_improve={clear_improve} pdf={pdf_rebuild} wall={wall}\n"
    )
    log_lines.append(final)
    console_lines.append(final)
    log_path.write_text("".join(log_lines))
    console_path.write_text("".join(console_lines))
    print(final, end="", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
