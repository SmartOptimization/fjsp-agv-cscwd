#!/usr/bin/env python3
"""Jobset08 pure-meta path-map GRASP/ILS campaign v1.

Goal: adapt the Jobset09 path-map load-balancing GRASP + 1-3 job path ILS
+ list-schedule/greedy AGV decode (scripts/fjsp_agv_j09_hit82_v1.py; Exact 82
at 24/24) to Jobset08+Layout1. Target Exact OPTIMAL 91, closing the frozen
pure-meta residual 93 (struct-v3 ceiling). Exact-oracle-free: no CP chromosome
is seeded into search. Not a plain LNS budget thrash.

Why 93 persists: prior structure-guided ops (struct-v3 corridors, coordinated
Hamming, from-93 push) stay at 93; LNS v4.1 six-seed best stays 95. The J09
operator enumerates *all* eligible job paths, constructs load-balanced maps
(GRASP), and ILS-mutates 1-3 job paths. Jobset08 per-job pools are comparable
(27 or 81 paths; 6 jobs / 20 ops vs J09's 5/17).

Protocol: Table-II-like LNS3 110k (current defaults) + v4.1 30k polish, then
path-map GRASP/ILS (<=90k). Combined seed-best is the headline. Table II stays
frozen. Not Han official. PDF rebuild only if best hits Exact 91; 93 or 92
is md+STATUS honesty only (no extra budget).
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
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3
from fjsp_agv.lns_v4 import (
    apply_job_paths,
    greedy_agv,
    path_map_lb,
    struct_polish_v41,
)

BILGE = ROOT / "data/instances/Bilge"
TARGET = 91.0
PRIOR_RESIDUAL_BEST = 93.0
PRIOR_STRUCT_V3_BEST = 93.0
PRIOR_STRUCT_V3_MEAN = 93.0
PRIOR_V41_BEST = 95.0
PRIOR_V41_MEAN6 = 100.0
PRIOR_LNS3_PUB_BEST = 95.0
PRIOR_LNS3_PUB_MEAN = 100.33
PRIOR_NOTE = (
    "struct-v3 ceiling 93/93 (12 seeds); v4.1 six-seed 95/100; "
    "Table II LNS3 95/100.33 frozen"
)

SEEDS = [
    1, 2, 3, 4, 5, 42, 7, 8, 9, 10, 11, 12,
    13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59,
]


def eval_c(inst, chrom):
    return decode(inst, chrom, validate=False).cmax


def all_job_paths(job):
    ops = job.operations
    elig = [list(op.machines()) for op in ops]
    k = len(ops)
    out: list[tuple[int, ...]] = []

    def rec(i, cur):
        if i == k:
            out.append(tuple(cur))
            return
        for m in elig[i]:
            cur.append(m)
            rec(i + 1, cur)
            cur.pop()

    rec(0, [])
    return out


def chrom_map(inst, chrom):
    return {
        job.job_id: tuple(chrom.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }


def list_seq(inst, mach, rng, policy="earliest"):
    next_k = [0] * inst.n_jobs
    counts = [len(j.operations) for j in inst.jobs]
    t_mach = [0.0] * inst.n_machines
    t_job = [0.0] * inst.n_jobs
    seq: list[int] = []
    while len(seq) < inst.n_ops:
        ready = [j for j in range(inst.n_jobs) if next_k[j] < counts[j]]
        scores = []
        for j in ready:
            op = inst.jobs[j].operations[next_k[j]]
            m = mach[op.global_index]
            p = op.processing_time(m)
            start_loc = (
                0
                if next_k[j] == 0
                else mach[inst.jobs[j].operations[next_k[j] - 1].global_index]
            )
            tr = 0.0 if start_loc == m else inst.layout.time(start_loc, m)
            est = max(t_job[j], t_mach[m - 1]) + tr
            rem = sum(
                inst.jobs[j].operations[k].processing_time(
                    mach[inst.jobs[j].operations[k].global_index]
                )
                for k in range(next_k[j], counts[j])
            )
            if policy == "earliest":
                sc = (est, p, rng.random())
            elif policy == "spt":
                sc = (p, est, rng.random())
            elif policy == "mwr":
                sc = (-rem, est, rng.random())
            elif policy == "leastload":
                sc = (t_mach[m - 1], est, rng.random())
            else:
                sc = (rng.random(),)
            scores.append((sc, j))
        scores.sort()
        j = scores[0][1]
        op = inst.jobs[j].operations[next_k[j]]
        m = mach[op.global_index]
        p = op.processing_time(m)
        start_loc = (
            0
            if next_k[j] == 0
            else mach[inst.jobs[j].operations[next_k[j] - 1].global_index]
        )
        tr = 0.0 if start_loc == m else inst.layout.time(start_loc, m)
        start = max(t_job[j], t_mach[m - 1]) + tr
        t_job[j] = start + p
        t_mach[m - 1] = start + p
        seq.append(j + 1)
        next_k[j] += 1
    return tuple(seq)


def construct_map(inst, pools, jids, rng, alpha=0.3):
    order = list(jids)
    rng.shuffle(order)
    mapping: dict[int, tuple[int, ...]] = {}
    load = [0.0] * inst.n_machines
    for jid in order:
        job = inst.jobs[jid - 1]
        scored = []
        for path in pools[jid]:
            t = inst.layout.time(0, path[0]) + job.operations[0].processing_time(path[0])
            nload = list(load)
            nload[path[0] - 1] += job.operations[0].processing_time(path[0])
            for i in range(1, len(job.operations)):
                a, b = path[i - 1], path[i]
                tr = 0.0 if a == b else inst.layout.time(a, b)
                t += tr + job.operations[i].processing_time(b)
                nload[b - 1] += job.operations[i].processing_time(b)
            scored.append((max(t, max(nload)), path, nload))
        scored.sort(key=lambda x: x[0])
        best_s, worst = scored[0][0], scored[-1][0]
        thr = best_s + alpha * (worst - best_s + 1e-12)
        rcl = [x for x in scored if x[0] <= thr + 1e-12]
        rcl = rcl[: max(3, int(0.2 * len(scored)) + 1)]
        pick = rng.choice(rcl)
        mapping[jid] = pick[1]
        load = pick[2]
    return mapping


def random_map(pools, jids, rng):
    return {j: rng.choice(pools[j]) for j in jids}


def mutate_map(pools, jids, mp, rng, n_jobs=1):
    out = dict(mp)
    for j in rng.sample(jids, k=min(n_jobs, len(jids))):
        alts = [p for p in pools[j] if p != out[j]] or pools[j]
        out[j] = rng.choice(alts)
    return out


def eval_map(inst, pools, mp, rng, n_seq=8, best_c_cut=1e18):
    lb = path_map_lb(inst, mp)
    if lb > best_c_cut + 1e-12:
        return lb, None, 0, lb
    mach = apply_job_paths(inst, mp)
    if mach is None:
        return 1e18, None, 0, lb
    best_ch, best, used = None, 1e18, 0
    policies = ["earliest", "spt", "mwr", "leastload", "random", "random"]
    n_try = max(n_seq, 1)
    for i in range(n_try):
        if i < len(policies):
            seq = list_seq(inst, mach, rng, policies[i])
        else:
            seq = list_seq(inst, mach, rng, "random")
            s = list(seq)
            rng.shuffle(s)
            seq = tuple(s)
        agv = greedy_agv(inst, seq, mach)
        ch = Chromosome(seq, tuple(mach), tuple(agv))
        c = eval_c(inst, ch)
        used += 1
        if c < best:
            best, best_ch = c, ch
            if best <= TARGET + 1e-9:
                return best, best_ch, used, lb
    return best, best_ch, used, lb


def path_grasp_ils(inst, seed, budget=90000, start_maps=None, start_chroms=None):
    """Structure-guided path-map GRASP/ILS. Multi-start if the first stream stalls."""
    rng = random.Random(seed + 271828)
    pools = {job.job_id: all_job_paths(job) for job in inst.jobs}
    jids = [job.job_id for job in inst.jobs]
    best_ch, best_c, used = None, 1e18, 0
    if start_chroms:
        for ch in start_chroms:
            c = eval_c(inst, ch)
            used += 1
            if c + 1e-12 < best_c:
                best_c, best_ch = c, ch
                if best_c <= TARGET + 1e-9:
                    return best_ch, best_c, used

    def run_stream(stream_budget, stream_rng):
        nonlocal best_ch, best_c, used
        maps = []
        if start_maps:
            maps.extend(start_maps)
        for _ in range(40):
            maps.append(
                construct_map(
                    inst, pools, jids, stream_rng, alpha=stream_rng.choice([0.05, 0.15, 0.3, 0.5])
                )
            )
        for _ in range(10):
            maps.append(random_map(pools, jids, stream_rng))
        elite_maps: list[tuple[float, dict]] = []
        start_used = used
        for mp in maps:
            if used - start_used >= stream_budget:
                break
            c, ch, u, lb = eval_map(inst, pools, mp, stream_rng, n_seq=6, best_c_cut=best_c)
            used += u
            if ch is not None and c + 1e-12 < best_c:
                best_c, best_ch = c, ch
                if best_c <= TARGET + 1e-9:
                    return True
            if ch is not None:
                elite_maps.append((c, mp))
        elite_maps.sort(key=lambda x: x[0])
        elite_maps = elite_maps[:20]
        stall = 0
        while used - start_used < stream_budget:
            if elite_maps and stream_rng.random() < 0.7:
                base = elite_maps[stream_rng.randrange(min(8, len(elite_maps)))][1]
                nmut = 1 if stream_rng.random() < 0.6 else (2 if stream_rng.random() < 0.8 else 3)
                mp = mutate_map(pools, jids, base, stream_rng, n_jobs=nmut)
            else:
                mp = construct_map(
                    inst, pools, jids, stream_rng, alpha=stream_rng.choice([0.05, 0.15, 0.3, 0.6])
                )
            nseq = 5 if stall < 8 else 10
            c, ch, u, lb = eval_map(
                inst, pools, mp, stream_rng, n_seq=nseq, best_c_cut=best_c + 2
            )
            used += u
            if ch is not None and c + 1e-12 < best_c:
                best_c, best_ch = c, ch
                stall = 0
                if best_c <= TARGET + 1e-9:
                    return True
            if ch is not None and c <= best_c + 1 + 1e-12:
                elite_maps.append((c, mp))
                elite_maps.sort(key=lambda x: x[0])
                elite_maps = elite_maps[:24]
            else:
                stall += 1
            if stall > 0 and stall % 80 == 0 and elite_maps:
                mp = mutate_map(pools, jids, elite_maps[0][1], stream_rng, n_jobs=3)
                c, ch, u, lb = eval_map(
                    inst, pools, mp, stream_rng, n_seq=12, best_c_cut=best_c + 3
                )
                used += u
                if ch is not None and c + 1e-12 < best_c:
                    best_c, best_ch = c, ch
                    stall = 0
                    if best_c <= TARGET + 1e-9:
                        return True
        return False

    # up to three independent streams within the budget (helps 93 plateaus)
    remain = budget
    stream_id = 0
    while remain >= 800 and (best_ch is None or best_c > TARGET + 1e-9):
        chunk = remain if stream_id == 2 else min(remain, max(25000, budget // 3))
        before = used
        hit = run_stream(chunk, random.Random(seed * 10007 + stream_id * 17 + 3))
        spent = used - before
        remain = budget - used
        stream_id += 1
        if hit or stream_id >= 3:
            break
        if spent <= 0:
            break
    return best_ch, best_c, used


def run_one_seed(seed: int) -> dict:
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    t0 = time.perf_counter()

    t1 = time.perf_counter()
    l3 = run_lns_v3(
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
    w3 = time.perf_counter() - t1

    t2 = time.perf_counter()
    v41_ch, v41_c, v41_used = struct_polish_v41(inst, l3.best, seed, budget=30000)
    if v41_c > l3.best_cmax + 1e-12:
        v41_ch, v41_c = l3.best, float(l3.best_cmax)
    w41 = time.perf_counter() - t2

    start_maps = [chrom_map(inst, l3.best), chrom_map(inst, v41_ch)]
    t3 = time.perf_counter()
    g_ch, g_c, g_used = path_grasp_ils(
        inst,
        seed,
        budget=90000,
        start_maps=start_maps,
        start_chroms=[l3.best, v41_ch],
    )
    wg = time.perf_counter() - t3
    if g_ch is None:
        g_ch, g_c = v41_ch, v41_c

    best_c = min(float(l3.best_cmax), float(v41_c), float(g_c))
    hit = best_c <= TARGET + 1e-9
    if abs(best_c - g_c) < 1e-9 and g_c + 1e-12 < min(l3.best_cmax, v41_c):
        method = "pathgrasp"
    elif abs(best_c - v41_c) < 1e-9 and v41_c + 1e-12 < l3.best_cmax:
        method = "v41"
    elif abs(best_c - l3.best_cmax) < 1e-9:
        method = "lns3"
    else:
        method = "pathgrasp"

    chrom = None
    if hit:
        if g_c <= TARGET + 1e-9:
            chrom = g_ch
        elif v41_c <= TARGET + 1e-9:
            chrom = v41_ch
        else:
            chrom = l3.best

    row = {
        "seed": seed,
        "lns3": float(l3.best_cmax),
        "v41": float(v41_c),
        "pathgrasp": float(g_c),
        "best": float(best_c),
        "hit91": hit,
        "method": method,
        "lns3_wall_s": round(w3, 3),
        "v41_wall_s": round(w41, 3),
        "pathgrasp_wall_s": round(wg, 3),
        "v41_evals": int(v41_used),
        "pathgrasp_evals": int(g_used),
        "wall_s": round(time.perf_counter() - t0, 3),
        "lns3_evals": int(l3.evaluations),
        "pathgrasp_improves_v41": bool(g_c + 1e-12 < v41_c),
        "v41_improves_lns3": bool(v41_c + 1e-12 < l3.best_cmax),
        "v41_hit91": bool(v41_c <= TARGET + 1e-9),
        "lns3_hit91": bool(l3.best_cmax <= TARGET + 1e-9),
        "pathgrasp_hit91": bool(g_c <= TARGET + 1e-9),
        "beats93": bool(best_c + 1e-12 < PRIOR_RESIDUAL_BEST),
    }
    if chrom is not None:
        row["chrom"] = {
            "op_sequence": list(chrom.op_sequence),
            "machine_assign": list(chrom.machine_assign),
            "agv_assign": list(chrom.agv_assign),
            "cmax": float(best_c),
        }
    return row


def write_md(path, payload, rows):
    now = payload["generated"]
    finished = payload.get("finished", now)
    overall_best = payload["best"]
    overall_mean = payload["mean"]
    n_hit = payload["n_hit91"]
    hit = payload["hit91"]
    wall = payload["wall_s"]
    lines = [
        "# Jobset08 pure-meta path-map GRASP/ILS v1",
        "",
        f"- Generated: **{now}** (Asia/Shanghai); finished **{finished}**",
        f"- Script: `scripts/fjsp_agv_j08_pathmap_v1.py`",
        f"- Instance: Jobset08+Layout1",
        f"- Exact: **OPTIMAL 91** (Bilge Layout1 7/7)",
        f"- Prior frozen residual (pure meta): **{PRIOR_RESIDUAL_BEST}** vs Exact 91 (+2)",
        f"- Prior struct-v3 best/mean (12 seeds): **{PRIOR_STRUCT_V3_BEST}/{PRIOR_STRUCT_V3_MEAN}** (0/12 Exact)",
        f"- Prior LNS v4.1 six-seed best/mean: **{PRIOR_V41_BEST}/{PRIOR_V41_MEAN6}** (0/6 Exact)",
        f"- Prior Table II LNS3 best/mean: **{PRIOR_LNS3_PUB_BEST}/{PRIOR_LNS3_PUB_MEAN}** (frozen)",
        f"- Prior note: {PRIOR_NOTE}",
        f"- Seeds ({payload['n_seeds']}): `{payload['seeds']}`",
        f"- Workers: {payload['n_workers']}; wall **{wall}s**",
        "",
        "## Headline",
        "",
        "| metric | value |",
        "|---|---:|",
        f"| **best** | **{overall_best}** |",
        f"| **mean** (seed-bests) | **{overall_mean:.4f}** |",
        f"| hit Exact 91? | **{hit}** ({n_hit}/{payload['n_seeds']} seeds) |",
        f"| seeds beating frozen 93 | {payload['n_beats93']}/{payload['n_seeds']} |",
        f"| LNS3 110k alone best/mean | {payload['lns3_best']} / {payload['lns3_mean']:.4f} |",
        f"| v4.1 30k polish best/mean | {payload['v41_best']} / {payload['v41_mean']:.4f} |",
        f"| path-GRASP best/mean | {payload['pathgrasp_best']} / {payload['pathgrasp_mean']:.4f} |",
        f"| v4.1 Exact-hit | {payload['n_v41_hit']}/{payload['n_seeds']} |",
        f"| path-GRASP Exact-hit | {payload['n_pathgrasp_hit']}/{payload['n_seeds']} |",
        f"| path-GRASP improves v4.1 | {payload['n_grasp_improves_v41']}/{payload['n_seeds']} |",
        f"| Δbest vs frozen residual 93 | {overall_best - PRIOR_RESIDUAL_BEST:+.1f} |",
        f"| PDF rebuild trigger (best=91 Exact only) | **{payload['pdf_rebuild']}** |",
        "",
        "## Method (pure meta, Exact-oracle-free)",
        "",
        "1. LNS-v3 at the Table II budget (110k, v2-boot 40k, current defaults) — not a 260k thrash.",
        "2. LNS v4.1 sticky 0/1-break polish (30k) on that elite (paired).",
        "3. **Adapted J09 structure-guided polish:** path-map GRASP/ILS (≤90k, 3 streams).",
        "   All eligible job-level machine paths (not just sticky 0/1-break); load-balanced",
        "   RCL construction; 1–3 job path mutations; list-schedule + greedy AGV decode.",
        "4. **No CP-warm seed** into the search. Table II stays frozen.",
        "",
        "## Per-seed",
        "",
        "| seed | LNS3 | v41 | pathgrasp | best | hit | method | wall (s) |",
        "|---:|---:|---:|---:|---:|:---:|---|---:|",
    ]
    for r in rows:
        if "error" in r and "best" not in r:
            lines.append(f"| {r['seed']} |  |  |  | error |  | {r.get('error')} |  |")
            continue
        star = "**" if r.get("hit91") else ""
        b = r.get("best")
        lines.append(
            f"| {r['seed']} | {r.get('lns3')} | {r.get('v41')} | {r.get('pathgrasp')} | "
            f"{star}{b}{star} | {r.get('hit91')} | {r.get('method')} | {r.get('wall_s')} |"
        )
    lines += [
        "",
        "## Verdict",
        "",
        f"Pure-meta **best={overall_best}** "
        + (
            f"reaches Exact **91** (mean={overall_mean:.4f}; Exact-hit **{n_hit}/{payload['n_seeds']}**)."
            if hit
            else f"does **not** reach Exact 91 (mean={overall_mean:.4f}; vs frozen residual 93)."
        ),
        "Table II published LNS3 protocol cells stay **95/100.33**. "
        + (
            "PDF rebuild **yes** if a tight ≤5-page Experiments sentence fits."
            if payload["pdf_rebuild"]
            else "PDF rebuild **no**; md+STATUS honesty only (93 or 92 does not trigger a rebuild; no extra budget)."
        ),
        "",
        "## Honesty",
        "",
        "- Pure meta only (LNS-v3 110k + v4.1 30k + path-map GRASP/ILS adapted from J09 hit82-v1). "
        "No CP chromosome seeded into search. Self reimpl; not Han official. "
        "Exact Jobset08 OPTIMAL 91 (Bilge Layout1).",
        "- Table II stays frozen (LNS3 bit-stability: a current-default rewrite would worsen "
        "published Jobset08 mean 100.33→101 and Jobset09 best 82→83). This campaign is a "
        "*soft* structure-guided polish of the frozen 93 residual, not a Table II rewrite "
        "and not a plain LNS budget thrash.",
        "- Prior struct-v3 / coordinated / from-93 push stayed at 93; LNS v4.1 six-seed best 95. "
        "Headline here is the adapted path-map GRASP/ILS method vs that 93 residual.",
        "- No EasyChair submit; no PR #1 merge; no Mk01 thrash; no plain J08 budget thrash; "
        "no Deroussi Exact. If best stays 93 or 92: no extra budget.",
        "",
    ]
    path.write_text("\n".join(lines))


def main() -> int:
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    out = ROOT / "results"
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "fjsp-agv-j08-pathmap-v1-run.log"
    console_path = out / "fjsp-agv-j08-pathmap-v1-console.log"
    json_path = out / "fjsp-agv-j08-pathmap-v1.json"
    md_path = out / "fjsp-agv-j08-pathmap-v1.md"
    chrom_path = out / "_j08_pathmap_chrom_v1.json"

    n_workers = 4
    header = (
        f"j08-pathmap-v1 start {now}\n"
        f"seeds={SEEDS} n={len(SEEDS)} workers={n_workers}\n"
        f"target={TARGET} prior_residual={PRIOR_RESIDUAL_BEST} struct-v3={PRIOR_STRUCT_V3_BEST}\n"
        f"budgets: LNS3=110k (Table II-like); v4.1=30k; path-GRASP/ILS=90k (3 streams)\n"
        f"no CP chrom; no Table II rewrite; no EasyChair / no PR#1; no extra budget if 93/92\n"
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
                row = {"seed": seed, "error": str(e), "best": 1e9, "hit91": False}
            rows.append(row)
            line = (
                f"seed={seed}: LNS3={row.get('lns3')} v41={row.get('v41')} "
                f"grasp={row.get('pathgrasp')} best={row.get('best')} "
                f"hit={row.get('hit91')} method={row.get('method')} "
                f"wall={row.get('wall_s')}s"
            )
            print(line, flush=True)
            log_lines.append(line + "\n")
            log_path.write_text("".join(log_lines))

    rows.sort(key=lambda r: r["seed"])
    ok = [r for r in rows if "best" in r and r["best"] < 1e8]
    bests = [r["best"] for r in ok]
    lns3s = [r["lns3"] for r in ok if "lns3" in r]
    v41s = [r["v41"] for r in ok if "v41" in r]
    grasps = [r["pathgrasp"] for r in ok if "pathgrasp" in r]
    overall_best = min(bests) if bests else None
    overall_mean = statistics.mean(bests) if bests else None
    n_hit = sum(1 for r in ok if r.get("hit91"))
    hit = overall_best is not None and overall_best <= TARGET + 1e-9
    wall = round(time.perf_counter() - t_all, 2)
    finished = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")

    for r in rows:
        if r.get("hit91") and r.get("chrom"):
            chrom_path.write_text(json.dumps(r["chrom"], indent=2))
            break

    # PDF only if Exact 91 is hit (92 or 93 is md+STATUS only; no extra budget)
    pdf_rebuild = bool(hit)

    payload = {
        "generated": now,
        "finished": finished,
        "instance": "Jobset08+Layout1",
        "exact": 91,
        "prior_residual_best": PRIOR_RESIDUAL_BEST,
        "prior_struct_v3_best": PRIOR_STRUCT_V3_BEST,
        "prior_struct_v3_mean": PRIOR_STRUCT_V3_MEAN,
        "prior_v41_best6": PRIOR_V41_BEST,
        "prior_v41_mean6": PRIOR_V41_MEAN6,
        "prior_lns3_pub_best": PRIOR_LNS3_PUB_BEST,
        "prior_lns3_pub_mean": PRIOR_LNS3_PUB_MEAN,
        "prior_note": PRIOR_NOTE,
        "n_seeds": len(rows),
        "seeds": SEEDS,
        "best": overall_best,
        "mean": overall_mean,
        "lns3_best": min(lns3s) if lns3s else None,
        "lns3_mean": statistics.mean(lns3s) if lns3s else None,
        "v41_best": min(v41s) if v41s else None,
        "v41_mean": statistics.mean(v41s) if v41s else None,
        "pathgrasp_best": min(grasps) if grasps else None,
        "pathgrasp_mean": statistics.mean(grasps) if grasps else None,
        "n_hit91": n_hit,
        "hit91": hit,
        "n_beats93": sum(1 for r in ok if r.get("beats93")),
        "n_v41_hit": sum(1 for r in ok if r.get("v41_hit91")),
        "n_pathgrasp_hit": sum(1 for r in ok if r.get("pathgrasp_hit91")),
        "n_lns3_hit": sum(1 for r in ok if r.get("lns3_hit91")),
        "n_grasp_improves_v41": sum(1 for r in ok if r.get("pathgrasp_improves_v41")),
        "wall_s": wall,
        "n_workers": n_workers,
        "rows": [{k: v for k, v in r.items() if k != "chrom"} for r in rows],
        "pdf_rebuild": pdf_rebuild,
        "honesty": (
            "Pure meta only (LNS-v3 110k + v4.1 30k + path-map GRASP/ILS adapted from J09 hit82-v1). "
            "No CP chromosome seeded into search. Self reimpl; not Han official. "
            "Exact Jobset08 OPTIMAL 91 (Bilge Layout1). Table II frozen. "
            "PDF only if best=91; 93 or 92 is md+STATUS only."
        ),
    }
    if chrom_path.exists():
        payload["hit_chrom_path"] = str(chrom_path)
    json_path.write_text(json.dumps(payload, indent=2))
    write_md(md_path, payload, rows)
    console_path.write_text("".join(log_lines) + f"\nfinished {finished} wall={wall}s best={overall_best} hit={n_hit}/{len(rows)}\n")
    log_path.write_text("".join(log_lines) + f"\nfinished {finished} wall={wall}s best={overall_best} hit={n_hit}/{len(rows)}\n")
    print(
        f"DONE best={overall_best} mean={overall_mean} hit={n_hit}/{len(rows)} "
        f"pdf={pdf_rebuild} wall={wall}s",
        flush=True,
    )
    print(f"md={md_path}\njson={json_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
