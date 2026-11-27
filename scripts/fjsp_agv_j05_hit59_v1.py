#!/usr/bin/env python3
"""Jobset05 pure-meta hit-Exact-59 campaign v1.

Goal: raise Exact OPTIMAL 59 hit-rate vs soft consist-v1 (2/12) using hit81-style
budgets (LNS-v3 intensified + dual-pop + sticky/struct polish). No CP-warm seeding.

Prior: Table II LNS3 protocol best 61 / mean 61.67; consist-v1 soft 12-seed hit
Exact 59 on 2/12 (seeds 3 dual, 9 LNS3). This run expands to ≥24 seeds + hit81-style budgets.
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
PRIOR_BEST = 61.0  # Table II LNS3 protocol best
PRIOR_MEAN_V3 = 61.6667  # published 6-seed LNS3 Table II
PRIOR_MEAN_V4 = 60.6667  # consist-v1 soft 12-seed combined mean

# ≥24 seeds; includes consist-v1 hits (3 dual, 9 LNS3)
SEEDS = [
    1, 2, 3, 4, 5, 42, 7, 8, 9, 10, 11, 12,
    13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59,
]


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


def struct_polish(inst, chrom, seed, budget=25000):
    """Sticky / greedy-AGV / ruin polish from an elite (no CP chrom)."""
    rng = random.Random(seed + 91711)
    jg = _job_globals(inst)
    best = chrom
    best_c = eval_c(inst, best)
    used = 1
    if best_c <= TARGET + 1e-9:
        return best, best_c, used
    # sticky remachine + greedy AGV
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
            if best_c <= TARGET + 1e-9:
                return best, best_c, used
        step += 1
    return best, best_c, used


def run_one_seed(seed: int) -> dict:
    inst = load_nsga_instance(BILGE, "Jobset05", "Layout1")
    t0 = time.perf_counter()

    # 1) Intensified LNS3 (beyond mean-push v4)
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

    # 2) Dual-pop (known path to 81 on seed 42)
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

    # 3) Struct polish from better of the two
    elite = l3.best if l3.best_cmax <= dp.best_cmax else dp.best
    elite_c = min(l3.best_cmax, dp.best_cmax)
    source = "lns3" if l3.best_cmax <= dp.best_cmax else "dual"
    t3 = time.perf_counter()
    pol, pol_c, pol_used = struct_polish(inst, elite, seed, budget=30000)
    wp = time.perf_counter() - t3

    best_c = min(l3.best_cmax, dp.best_cmax, pol_c)
    hit = best_c <= TARGET + 1e-9
    method = source
    if pol_c + 1e-12 < elite_c:
        method = f"{source}+struct"
    if abs(best_c - l3.best_cmax) < 1e-9 and l3.best_cmax <= dp.best_cmax and l3.best_cmax <= pol_c:
        method = "lns3"
    elif abs(best_c - dp.best_cmax) < 1e-9 and dp.best_cmax <= l3.best_cmax and dp.best_cmax <= pol_c:
        method = "dual"
    elif abs(best_c - pol_c) < 1e-9:
        method = f"{source}+struct"

    chrom = None
    if hit:
        if pol_c <= TARGET + 1e-9:
            chrom = pol
        elif dp.best_cmax <= TARGET + 1e-9:
            chrom = dp.best
        else:
            chrom = l3.best

    row = {
        "seed": seed,
        "lns3": float(l3.best_cmax),
        "dual": float(dp.best_cmax),
        "struct": float(pol_c),
        "best": float(best_c),
        "hit59": hit,
        "method": method,
        "lns3_wall_s": round(w3, 3),
        "dual_wall_s": round(wd, 3),
        "struct_wall_s": round(wp, 3),
        "struct_evals": pol_used,
        "wall_s": round(time.perf_counter() - t0, 3),
        "lns3_evals": l3.evaluations,
        "dual_evals": dp.evaluations,
    }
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
    log_path = out / "fjsp-agv-j05-hit59-v1-run.log"
    json_path = out / "fjsp-agv-j05-hit59-v1.json"
    md_path = out / "fjsp-agv-j05-hit59-v1.md"
    chrom_path = out / "_j05_hit59_chrom_v1.json"

    # keep ~5 workers; leave headroom for sibling alns ablation
    n_workers = 4
    header = (
        f"j05-hit59-v1 start {now}\n"
        f"seeds={SEEDS} n={len(SEEDS)} workers={n_workers}\n"
        f"target={TARGET} prior_best={PRIOR_BEST} consist_v1_hit=2/12\n"
        f"budgets: LNS3=260k (v2boot=90k,restarts=5); dual=260k; struct polish=30k\n"
    )
    print(header, end="", flush=True)
    log_lines = [header]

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
                f"struct={row.get('struct')} best={row.get('best')} "
                f"hit={row.get('hit59')} method={row.get('method')} "
                f"wall={row.get('wall_s')}s"
            )
            print(line, flush=True)
            log_lines.append(line + "\n")
            # incremental save
            log_path.write_text("".join(log_lines))

    rows.sort(key=lambda r: r["seed"])
    bests = [r["best"] for r in rows if "best" in r and r["best"] < 1e8]
    lns3s = [r["lns3"] for r in rows if "lns3" in r]
    duals = [r["dual"] for r in rows if "dual" in r]
    structs = [r["struct"] for r in rows if "struct" in r]
    overall_best = min(bests) if bests else None
    overall_mean = statistics.mean(bests) if bests else None
    n_hit = sum(1 for r in rows if r.get("hit59"))
    hit = overall_best is not None and overall_best <= TARGET + 1e-9
    wall = round(time.perf_counter() - t_all, 2)

    # save first hitting chrom
    for r in rows:
        if r.get("hit59") and r.get("chrom"):
            chrom_path.write_text(json.dumps(r["chrom"], indent=2))
            break

    payload = {
        "generated": now,
        "instance": "Jobset05+Layout1",
        "exact": 59,
        "prior_lns_best": PRIOR_BEST,
        "prior_lns_v3_mean6": PRIOR_MEAN_V3,
        "prior_mean_push_v4_mean12": PRIOR_MEAN_V4,
        "n_seeds": len(rows),
        "seeds": SEEDS,
        "best": overall_best,
        "mean": overall_mean,
        "lns3_best": min(lns3s) if lns3s else None,
        "lns3_mean": statistics.mean(lns3s) if lns3s else None,
        "dual_best": min(duals) if duals else None,
        "dual_mean": statistics.mean(duals) if duals else None,
        "struct_best": min(structs) if structs else None,
        "struct_mean": statistics.mean(structs) if structs else None,
        "n_hit59": n_hit,
        "hit59": hit,
        "wall_s": wall,
        "n_workers": n_workers,
        "rows": [{k: v for k, v in r.items() if k != "chrom"} for r in rows],
        "pdf_rebuild": False,  # J05 Exact already in Table III; hit-rate md only
        "consist_v1_hit_rate": "2/12",
        "honesty": (
            "Pure meta only (LNS-v3 + dual-pop + sticky/struct polish). "
            "No CP chromosome seeded into search. Self reimpl; not Han official. "
            "Exact Jobset05 OPTIMAL 59 (Bilge Layout1)."
        ),
    }
    # strip chroms from json rows already done; keep one chrom path note
    if chrom_path.exists():
        payload["hit_chrom_path"] = str(chrom_path)
    json_path.write_text(json.dumps(payload, indent=2))

    md = [
        f"# Jobset05 pure-meta hit59 v1",
        f"",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `scripts/fjsp_agv_j05_hit59_v1.py`",
        f"- Instance: Jobset05+Layout1",
        f"- Exact: **OPTIMAL 59** (Bilge Layout1 7/7)",
        f"- Prior pure-meta best (LNS v3 / mean-push v4): **{PRIOR_BEST}**",
        f"- Prior LNS3 mean (6-seed published): **{PRIOR_MEAN_V3}**",
        f"- Prior mean-push v4 mean (12-seed): **{PRIOR_MEAN_V4}**",
        f"- Seeds ({len(SEEDS)}): `{SEEDS}`",
        f"- Workers: {n_workers}; wall **{wall}s**",
        f"",
        f"## Headline",
        f"",
        f"| metric | value |",
        f"|---|---:|",
        f"| **best** | **{overall_best}** |",
        f"| **mean** (seed-bests) | **{overall_mean:.4f}** |" if overall_mean is not None else "| mean | n/a |",
        f"| hit Exact 59? | **{hit}** ({n_hit}/{len(rows)} seeds) |",
        f"| LNS3 alone best/mean | {payload['lns3_best']} / {payload['lns3_mean']:.4f} |"
        if payload["lns3_mean"] is not None
        else "| LNS3 alone | n/a |",
        f"| dual-pop alone best/mean | {payload['dual_best']} / {payload['dual_mean']:.4f} |"
        if payload["dual_mean"] is not None
        else "| dual-pop alone | n/a |",
        f"| after struct polish best/mean | {payload['struct_best']} / {payload['struct_mean']:.4f} |"
        if payload["struct_mean"] is not None
        else "| struct | n/a |",
        f"| Δbest vs Table II 61 | {overall_best - PRIOR_BEST if overall_best is not None else 'n/a'} |",
        f"| Δmean vs Table II 61.67 | {overall_mean - PRIOR_MEAN_V3 if overall_mean is not None else 'n/a'} |",
        f"| PDF rebuild? | **False** (hit-rate only; Table II/III unchanged) |",
        f"",
        f"## Method (pure meta)",
        f"",
        f"1. Intensified LNS-v3: 260k evals, v2-boot 90k, 5 restarts, pop=60/gen=120",
        f"2. Dual-pop v0: 260k evals, pop_m=pop_a=28, n_gen=90, LNS intensify 150k",
        f"3. Sticky-chain + greedy-AGV + ruin struct polish (≤30k) from better elite",
        f"4. **No CP-warm seed** into the search population",
        f"",
        f"## Per-seed",
        f"",
        f"| seed | LNS3 | dual | struct | best | hit | method | wall (s) |",
        f"|---:|---:|---:|---:|---:|:---:|---|---:|",
    ]
    for r in rows:
        if "error" in r:
            md.append(f"| {r['seed']} | ERR | | | | | {r['error'][:40]} | |")
        else:
            md.append(
                f"| {r['seed']} | {r['lns3']:g} | {r['dual']:g} | {r['struct']:g} | "
                f"**{r['best']:g}** | {r['hit59']} | {r['method']} | {r['wall_s']} |"
            )
    md += [
        f"",
        f"## Verdict",
        f"",
    ]
    if hit:
        md.append(
            f"Pure-meta **best={overall_best}** reaches Exact **59** "
            f"(mean={overall_mean:.4f} over {len(bests)} seeds). "
            f"Hit-rate campaign; Table II protocol stays 61/61.67; PDF rebuild **no** unless Table II/III cells change."
        )
    else:
        md.append(
            f"Pure-meta best remains **{overall_best}** (prior **82**). "
            f"Mean={overall_mean}. Exact 59 not hit this campaign. "
            f"**No PDF rebuild**; STATUS honesty only."
        )
    md += [
        f"",
        f"## Honesty",
        f"",
        f"- {payload['honesty']}",
        f"- Table II published LNS3 (6-seed, 110k) best/mean stay separate from this "
        f"focused higher-budget multi-method campaign unless LNS3-alone also ≤81.",
        f"- No EasyChair submit; no PR merge; no J08/Mk01 thrash; no Deroussi Exact.",
        f"",
    ]
    md_path.write_text("\n".join(md))
    log_lines.append(f"FINAL best={overall_best} mean={overall_mean} hit={hit} wall={wall}\n")
    log_path.write_text("".join(log_lines))
    print(
        f"FINAL best={overall_best} mean={overall_mean} hit={hit} "
        f"n_hit={n_hit}/{len(rows)} wall={wall}s",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
