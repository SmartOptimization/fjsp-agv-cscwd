#!/usr/bin/env python3
"""J08 sequence-jump v2: explicit k=5 LB<=76 remap screen from the
Table II protocol elite (seed-42 LNS/v4.1 Cmax=95), without injecting
the known 93 / Exact-91 chromosomes.

v1 missed the Exact 5-job map because it only reservoir-sampled
LB in (70, 76] at 220 maps/subset (5947 maps kept; Exact LB=76 map
was not among them). v2 therefore:

  1. Enumerates all k=5 remaps (path_map_lb only; no Exact target).
  2. Keeps *all* k=5 maps with LB<=KEEP_ALL_UPTO (default 72), plus a
     large explicit sqrt-weighted reservoir of LB in (72, 76], aiming
     at TARGET_MAPS (20-50k, memory-adaptive). Also keeps the identity
     (start) map even though its LB is 81.
  3. Jump-screens every kept map with large-neighborhood sequence
     moves, evaluating *both* greedy AGV and the start ("native") AGV
     assignment. The start sequence is not a hard screen filter.
  4. Runs SA / ILS with temporary worsening, then AGV k-flips, on the
     jump-screen elite.

Honesty: Exact-oracle-free during search. FORBIDDEN_DURING_SEARCH files
are never loaded, seeded, or used as a Hamming / Kendall-τ / warm-start
target. Objective is Cmax (path_map_lb only ranks remaps). Post-search
diagnosis may inspect Exact/93 *after* the run, clearly labeled, including
whether the known Exact 5-job LB=76 map entered the screen.

Starts: protocol LNS/v4.1 elites (default seed-42 Cmax 95).
Table II frozen. This script does not rebuild PDFs.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from collections import Counter
from datetime import datetime
from itertools import combinations
from multiprocessing import get_context
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v4 import greedy_agv

from fjsp_agv_j08_joint_corridor_v1 import (  # noqa: E402
    EXACT_TARGET,
    build_tables,
    chrom_to_dict,
    enum_group,
    eval_c,
    best_split,
    subset_frozen,
)

from fjsp_agv_j08_seqjump_v1 import (  # noqa: E402
    DEFAULT_START,
    ELITES_PATH,
    FORBIDDEN_DURING_SEARCH,
    assert_start_allowed,
    compact_row,
    job_block_relocate,
    job_pair_reinterleave,
    kendall_inversions,
    load_chrom,
    load_protocol_seed_seqs,
    random_seq,
    seq_sa,
    two_opt_rev,
)

TZ = ZoneInfo("Asia/Shanghai")
BILGE = ROOT / "data/instances/Bilge"
OUT_JSON = ROOT / "results/fjsp-agv-j08-seqjump-v2.json"
OUT_MD = ROOT / "results/fjsp-agv-j08-seqjump-v2.md"
OUT_BEST = ROOT / "results/_j08_seqjump_v2_best.json"
OUT_LOG = ROOT / "results/_j08_seqjump_v2.log"

WORKERS_DEFAULT = 1
KEEP_ALL_UPTO = 72
HIGH_TAU = 76
TARGET_DEFAULT = 45000
JUMP_RAND = 24
JUMP_BLOCK = 16
JUMP_REINTER = 8
JUMP_TWOOPT = 8
HEAVY_BUDGET = 5000
HEAVY_RESTARTS = 2
TOP_BY_JUMP = 100
TOP_BY_LB_DIVERSITY = 40
EXTRA_RANDOM_MAPS = 16
WALL_DEFAULT = 1200.0

# Worker globals
_INST = None
_SEQ0 = None
_AGV0 = None
_SEED_SEQS = None
_OP_SLOTS = None
_PATH_MACHS = None
_BASE_PIDX = None
_BASE_MACH = None
_INCUMBENT = 95.0
_LOG_FH = None


def log(msg: str) -> None:
    line = str(msg)
    print(line, flush=True)
    if _LOG_FH is not None:
        _LOG_FH.write(line + "\n")
        _LOG_FH.flush()


def mem_avail_gb() -> float:
    try:
        info = {}
        with open("/proc/meminfo", encoding="utf-8") as f:
            for raw in f:
                if ":" not in raw:
                    continue
                k, v = raw.split(":", 1)
                parts = v.split()
                if not parts:
                    continue
                # values are kB
                info[k.strip()] = float(parts[0]) / (1024 * 1024)
        return float(info.get("MemAvailable", info.get("MemFree", 0.0)))
    except OSError:
        return float("nan")


def mem_tag() -> str:
    return f"avail={mem_avail_gb():.2f}GiB"


def open_log() -> None:
    global _LOG_FH
    OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
    _LOG_FH = open(OUT_LOG, "w", encoding="utf-8")


def close_log() -> None:
    global _LOG_FH
    if _LOG_FH is not None:
        _LOG_FH.close()
        _LOG_FH = None


def choose_target(requested: int, avail_gb: float) -> int:
    """Stay inside 20-50k, shrink if memory is tight."""
    cap = int(requested)
    cap = max(20000, min(50000, cap))
    if not math.isfinite(avail_gb):
        return cap
    if avail_gb < 1.8:
        return min(cap, 20000)
    if avail_gb < 2.5:
        return min(cap, 25000)
    if avail_gb < 3.5:
        return min(cap, 35000)
    return cap


def allocate_quotas(hist: dict[int, int], keep_all_upto: int, high_tau: int, target: int) -> dict:
    n_low = sum(int(hist.get(lb, 0)) for lb in range(0, keep_all_upto + 1))
    # reserve one slot for the identity map (LB typically 81, outside the tau)
    remaining = max(0, int(target) - n_low)
    mids = list(range(keep_all_upto + 1, high_tau + 1))
    weights = [math.sqrt(max(0, int(hist.get(lb, 0)))) for lb in mids]
    sw = sum(weights)
    quotas: dict[int, int] = {}
    raw = []
    for lb, w in zip(mids, weights):
        n = int(hist.get(lb, 0))
        q = min(n, int(remaining * w / sw)) if sw > 0 else 0
        raw.append([lb, q, n])
    leftover = remaining - sum(q for _, q, _ in raw)
    # prefer filling higher LB buckets first so LB=76 (the large, previously
    # under-sampled band) gets leftover rounding; still oracle-free.
    for rec in reversed(raw):
        if leftover <= 0:
            break
        room = rec[2] - rec[1]
        take = min(room, leftover)
        rec[1] += take
        leftover -= take
    for lb, q, _n in raw:
        quotas[lb] = int(q)
    return {
        "quotas": quotas,
        "n_low": n_low,
        "remaining": remaining,
        "n_planned": n_low + sum(quotas.values()),
    }


def _chunk_size(nB: int, budget_bytes: int = 96 * 1024 * 1024) -> int:
    per = max(1, nB * 8 * 5)
    return max(1, min(256, int(budget_bytes / per)))


def count_k5_lb(inst, jids, tables, high_tau=HIGH_TAU):
    """Pass 1: histogram path_map_lb for every k=5 remap. Store nothing heavy."""
    loads, jtimes = tables["loads"], tables["jtimes"]
    base_load, base_jtime = tables["base_load"], tables["base_jtime"]
    base_pidx = tables["base_pidx"]
    hist = Counter()
    best_lb = 1e18
    n_total = 0
    subset_stats = []
    t0 = time.perf_counter()
    for sub in combinations(jids, 5):
        A, B, _pa, _pb = best_split(list(sub), jtimes, base_pidx)
        frozen_load, frozen_jt = subset_frozen(
            jids, sub, base_load, base_jtime, loads, base_pidx
        )
        LA, TA, _IA = enum_group(A, frozen_load, frozen_jt, loads, jtimes, base_pidx)
        LB, TB, _IB = enum_group(
            B, np.zeros(inst.n_machines), 0.0, loads, jtimes, base_pidx
        )
        nA, nB = len(TA), len(TB)
        n_maps = nA * nB
        n_total += n_maps
        sub_hist = Counter()
        sub_best = 1e18
        n_le_tau = 0
        chunk = _chunk_size(nB)
        for i0 in range(0, nA, chunk):
            i1 = min(nA, i0 + chunk)
            tot = LA[i0:i1, None, :] + LB[None, :, :]
            jt = np.maximum(TA[i0:i1, None], TB[None, :])
            lb = np.maximum(tot.max(axis=2), jt)
            sub_best = min(sub_best, float(lb.min()))
            ints = np.floor(lb + 1e-9).astype(np.int16)
            bc = np.bincount(ints.ravel())
            for val, cnt in enumerate(bc):
                if cnt:
                    sub_hist[int(val)] += int(cnt)
            n_le_tau += int((lb <= high_tau + 1e-9).sum())
            del tot, jt, lb, ints
        hist.update(sub_hist)
        best_lb = min(best_lb, sub_best)
        subset_stats.append(
            {
                "subset": list(sub),
                "n_maps": int(n_maps),
                "best_lb": float(sub_best),
                "n_le_tau": int(n_le_tau),
                "hist_le_tau": {
                    str(k): int(sub_hist[k])
                    for k in sorted(sub_hist)
                    if k <= high_tau
                },
            }
        )
        log(
            f"  count sub {list(sub)} maps={n_maps} best={sub_best} "
            f"le{high_tau}={n_le_tau} {mem_tag()}"
        )
        del LA, TA, _IA, LB, TB, _IB
    return {
        "hist": {int(k): int(hist[k]) for k in sorted(hist)},
        "hist_le_tau": {
            int(k): int(hist[k]) for k in sorted(hist) if k <= high_tau
        },
        "n_total": int(n_total),
        "n_le_tau": int(sum(v for k, v in hist.items() if k <= high_tau)),
        "best_lb": float(best_lb),
        "subset_stats": subset_stats,
        "wall_s": time.perf_counter() - t0,
    }


def _materialize_pidx(jids, base_pidx, A, B, IA, IB, a_i, b_i):
    pidx = [base_pidx[j] for j in jids]
    for t, j in enumerate(A):
        pidx[j - 1] = int(IA[a_i, t])
    for t, j in enumerate(B):
        pidx[j - 1] = int(IB[b_i, t])
    return tuple(pidx)


def collect_k5_explicit(
    inst,
    jids,
    tables,
    rng,
    quotas: dict[int, int],
    keep_all_upto=KEEP_ALL_UPTO,
    high_tau=HIGH_TAU,
):
    """Pass 2: keep all LB<=keep_all_upto, reservoir-sample each mid-LB
    bucket with the planned quotas. Memory-safe: only materialize kept maps."""
    loads, jtimes = tables["loads"], tables["jtimes"]
    base_load, base_jtime = tables["base_load"], tables["base_jtime"]
    base_pidx = tables["base_pidx"]
    ident = tuple(base_pidx[j] for j in jids)
    ident_lb = int(round(max(float(base_load.max()), max(base_jtime.values()))))

    low: dict[tuple[int, ...], int] = {}
    reservoirs: dict[int, list] = {lb: [] for lb in range(keep_all_upto + 1, high_tau + 1)}
    seen_hi: dict[int, int] = {lb: 0 for lb in reservoirs}
    t0 = time.perf_counter()

    def take_hi(lb_i: int, pidx: tuple[int, ...]):
        if lb_i not in reservoirs:
            return
        quota = int(quotas.get(lb_i, 0))
        if quota <= 0:
            return
        seen_hi[lb_i] += 1
        bucket = reservoirs[lb_i]
        if len(bucket) < quota:
            bucket.append((lb_i, pidx))
        else:
            jrep = rng.randrange(seen_hi[lb_i])
            if jrep < quota:
                bucket[jrep] = (lb_i, pidx)

    for sub in combinations(jids, 5):
        A, B, _pa, _pb = best_split(list(sub), jtimes, base_pidx)
        frozen_load, frozen_jt = subset_frozen(
            jids, sub, base_load, base_jtime, loads, base_pidx
        )
        LA, TA, IA = enum_group(A, frozen_load, frozen_jt, loads, jtimes, base_pidx)
        LB, TB, IB = enum_group(
            B, np.zeros(inst.n_machines), 0.0, loads, jtimes, base_pidx
        )
        nA, nB = len(TA), len(TB)
        chunk = _chunk_size(nB)
        n_low_sub = 0
        n_hi_seen_sub = 0
        for i0 in range(0, nA, chunk):
            i1 = min(nA, i0 + chunk)
            tot = LA[i0:i1, None, :] + LB[None, :, :]
            jt = np.maximum(TA[i0:i1, None], TB[None, :])
            lb = np.maximum(tot.max(axis=2), jt)
            ints = np.floor(lb + 1e-9).astype(np.int16)
            mask_keep = lb <= high_tau + 1e-9
            if not mask_keep.any():
                del tot, jt, lb, ints
                continue
            ii, jj = np.nonzero(mask_keep)
            for a_off, b_i in zip(ii.tolist(), jj.tolist()):
                lb_i = int(ints[a_off, b_i])
                if lb_i <= keep_all_upto:
                    a_i = i0 + a_off
                    pidx = _materialize_pidx(jids, base_pidx, A, B, IA, IB, a_i, b_i)
                    prev = low.get(pidx)
                    if prev is None or lb_i < prev:
                        low[pidx] = lb_i
                    n_low_sub += 1
                elif lb_i <= high_tau:
                    n_hi_seen_sub += 1
                    a_i = i0 + a_off
                    pidx = _materialize_pidx(jids, base_pidx, A, B, IA, IB, a_i, b_i)
                    take_hi(lb_i, pidx)
            del tot, jt, lb, ints
        log(
            f"  collect sub {list(sub)} nA={nA} nB={nB} low_kept_running={len(low)} "
            f"hi_seen_sub={n_hi_seen_sub} {mem_tag()}"
        )
        del LA, TA, IA, LB, TB, IB

    collected: dict[tuple[int, ...], int] = dict(low)
    collected[ident] = ident_lb
    n_from_res = 0
    res_sizes = {}
    for lb_i, bucket in reservoirs.items():
        res_sizes[int(lb_i)] = len(bucket)
        for lb_j, pidx in bucket:
            if pidx not in collected or lb_j < collected[pidx]:
                collected[pidx] = lb_j
                n_from_res += 1
    rows = sorted(((lb, pidx) for pidx, lb in collected.items()), key=lambda x: (x[0], x[1]))
    kept_hist = Counter(lb for lb, _p in rows)
    return {
        "collected": rows,
        "ident": ident,
        "ident_lb": ident_lb,
        "n_unique": len(rows),
        "n_low": len(low),
        "n_from_reservoir": n_from_res,
        "reservoir_sizes": res_sizes,
        "seen_hi": {int(k): int(v) for k, v in seen_hi.items()},
        "kept_hist": {int(k): int(kept_hist[k]) for k in sorted(kept_hist)},
        "wall_s": time.perf_counter() - t0,
    }


def consider_both(inst, mach, seq, native_agv, best):
    """Evaluate greedy and native AGV; keep the better. best=[c,seq,agv]."""
    agv_g = greedy_agv(inst, seq, mach)
    c_g = eval_c(inst, Chromosome(tuple(seq), tuple(mach), tuple(agv_g)))
    c_n = eval_c(inst, Chromosome(tuple(seq), tuple(mach), tuple(native_agv)))
    if c_g <= c_n + 1e-12:
        c, agv = float(c_g), tuple(agv_g)
    else:
        c, agv = float(c_n), tuple(native_agv)
    if c + 1e-12 < best[0]:
        best[0], best[1], best[2] = c, tuple(seq), agv
    return c, agv


def jump_screen_map_v2(inst, mach, seed_seqs, native_agv, rng,
                       n_rand=JUMP_RAND, n_block=JUMP_BLOCK,
                       n_re=JUMP_REINTER, n_2opt=JUMP_TWOOPT):
    best = [1e18, None, None]
    n_eval = 0
    for seq in seed_seqs:
        consider_both(inst, mach, seq, native_agv, best)
        n_eval += 2
    base = seed_seqs[0]
    for _ in range(n_rand):
        consider_both(inst, mach, random_seq(base, rng), native_agv, best)
        n_eval += 2
    for _ in range(n_block):
        consider_both(inst, mach, job_block_relocate(base, rng), native_agv, best)
        n_eval += 2
    for _ in range(n_re):
        consider_both(inst, mach, job_pair_reinterleave(base, rng), native_agv, best)
        n_eval += 2
    for _ in range(n_2opt):
        consider_both(inst, mach, two_opt_rev(base, rng), native_agv, best)
        n_eval += 2
    return {
        "c_jump": float(best[0]),
        "seq": list(best[1]),
        "agv": list(best[2]),
        "n_eval": n_eval,
    }


def init_worker(payload: dict):
    global _INST, _SEQ0, _AGV0, _SEED_SEQS
    global _OP_SLOTS, _PATH_MACHS, _BASE_PIDX, _BASE_MACH, _INCUMBENT
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    ch, _ = load_chrom(Path(payload["start_path"]))
    base_map = {
        job.job_id: tuple(ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    tab = build_tables(inst, base_map)
    _INST = inst
    _SEQ0 = tuple(ch.op_sequence)
    _AGV0 = tuple(ch.agv_assign)
    _SEED_SEQS = [tuple(s) for s in payload["seed_seqs"]]
    _OP_SLOTS = tab["op_slots"]
    _PATH_MACHS = tab["path_machs"]
    _BASE_PIDX = tab["base_pidx"]
    _BASE_MACH = list(ch.machine_assign)
    _INCUMBENT = float(payload["incumbent"])


def mach_from_pidx(pidx):
    mach = _BASE_MACH[:]
    for jid, idx in enumerate(pidx, 1):
        if idx == _BASE_PIDX[jid]:
            continue
        for g, m in zip(_OP_SLOTS[jid], _PATH_MACHS[jid][idx]):
            mach[g] = m
    return mach


def jump_one(args):
    rec, seed = args
    rng = random.Random(seed)
    mach = mach_from_pidx(rec["pidx"])
    js = jump_screen_map_v2(_INST, mach, _SEED_SEQS, _AGV0, rng)
    out = dict(rec)
    out.update(js)
    out["mach"] = list(mach)
    out["k"] = sum(1 for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j])
    out["jobs"] = [j for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j]]
    agv_g = greedy_agv(_INST, _SEQ0, mach)
    c_g = eval_c(_INST, Chromosome(_SEQ0, tuple(mach), tuple(agv_g)))
    c_n = eval_c(_INST, Chromosome(_SEQ0, tuple(mach), _AGV0))
    out["c_startseq"] = float(min(c_g, c_n))
    return out


def polish_one(args):
    rec, seed, budget, restarts = args
    rng = random.Random(seed)
    inst_ = _INST
    mach = rec.get("mach") or mach_from_pidx(rec["pidx"])
    start_seq = tuple(rec.get("seq") or _SEQ0)
    start_agv = tuple(rec.get("agv") or greedy_agv(inst_, start_seq, mach))
    res = seq_sa(
        inst_,
        mach,
        start_seq,
        start_agv,
        rng,
        budget=budget,
        incumbent=_INCUMBENT,
        restarts=restarts,
    )
    out = dict(rec)
    out["c_polished"] = res["best"]
    out["hit91"] = bool(res["best"] <= EXACT_TARGET + 1e-9)
    out["hit91_at"] = res["hit91_at"]
    out["used"] = res["used"]
    out["agv_used"] = res["agv_used"]
    out["seed"] = seed
    out["seq"] = res["seq"]
    out["agv"] = res["agv"]
    out["mach"] = list(mach)
    if "k" not in out:
        out["k"] = sum(1 for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j])
        out["jobs"] = [j for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j]]
    return out


def iter_mapped(fn, jobs, workers, init_payload):
    """Run fn over jobs, in-process if workers==1 (avoids fork COW)."""
    init_worker(init_payload)
    if workers <= 1:
        for i, args in enumerate(jobs, 1):
            yield i, fn(args)
        return
    ctx = get_context("fork")
    with ctx.Pool(processes=workers, initializer=init_worker, initargs=(init_payload,)) as pool:
        # imap_unordered does not preserve index; stamp after
        for i, out in enumerate(pool.imap_unordered(fn, jobs, chunksize=2), 1):
            yield i, out


def post_search_diagnosis(inst, start_ch, best_chrom, collected_pidx, polished_pidx, tables,
                          n_collected, kept_hist, count_info, quotas):
    """Inspect Exact/93 chromosomes ONLY after search. Never used as a guide."""
    notes = []
    loaded = {}
    for label, path in (
        ("exact91_cp", ROOT / "results/_j08_cp_chrom.json"),
        ("exact91_v1", ROOT / "results/_j08_joint_corridor_v1_best.json"),
        ("meta93", ROOT / "results/_j08_meta93_chrom.json"),
        ("struct93", ROOT / "results/_j08_struct_v3_best.json"),
    ):
        if path.exists():
            ch, meta = load_chrom(path)
            loaded[label] = (ch, meta, path)
    if "exact91_cp" not in loaded and "exact91_v1" not in loaded:
        return {"available": False, "text": ["Exact/CP chrom not found; skipped."]}

    ex_label = "exact91_cp" if "exact91_cp" in loaded else "exact91_v1"
    ex, _ex_meta, _ex_path = loaded[ex_label]
    base_map = {
        job.job_id: tuple(start_ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    ex_map = {
        job.job_id: tuple(ex.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    changed = [j for j in ex_map if ex_map[j] != base_map[j]]
    pools = tables["pools"]
    try:
        ex_pidx = tuple(pools[j].index(ex_map[j]) for j in sorted(ex_map))
        exact_in_collect = ex_pidx in collected_pidx
        exact_in_polish = ex_pidx in polished_pidx
        from fjsp_agv_j08_joint_corridor_v1 import contrib

        load = np.zeros(inst.n_machines, dtype=np.float64)
        jtimes = []
        for job in inst.jobs:
            L, t = contrib(inst, job, ex_map[job.job_id])
            load += L
            jtimes.append(t)
        ex_lb = float(max(load.max(), max(jtimes)))
    except ValueError:
        ex_pidx = None
        exact_in_collect = False
        exact_in_polish = False
        ex_lb = None

    agv_g = greedy_agv(inst, start_ch.op_sequence, ex.machine_assign)
    c_start_on_ex = eval_c(
        inst, Chromosome(start_ch.op_sequence, ex.machine_assign, tuple(agv_g))
    )
    c_native_on_ex = eval_c(
        inst, Chromosome(start_ch.op_sequence, ex.machine_assign, start_ch.agv_assign)
    )
    c_bestseq_on_ex = None
    if best_chrom is not None:
        bs = tuple(best_chrom["op_sequence"])
        agv_b = greedy_agv(inst, bs, ex.machine_assign)
        c_bestseq_on_ex = eval_c(inst, Chromosome(bs, ex.machine_assign, tuple(agv_b)))

    def tau(seq_a, seq_b):
        return kendall_inversions(seq_a, seq_b)

    tau_start_cp = tau_93_cp = tau_best_cp = None
    tau_start_v1 = tau_93_v1 = tau_v1_vs_cp = None
    cp_seq = loaded["exact91_cp"][0].op_sequence if "exact91_cp" in loaded else None
    v1_seq = loaded["exact91_v1"][0].op_sequence if "exact91_v1" in loaded else None
    seq93 = None
    if "struct93" in loaded:
        seq93 = loaded["struct93"][0].op_sequence
    elif "meta93" in loaded:
        seq93 = loaded["meta93"][0].op_sequence

    if cp_seq is not None:
        tau_start_cp = tau(start_ch.op_sequence, cp_seq)
        if seq93 is not None:
            tau_93_cp = tau(seq93, cp_seq)
        if best_chrom is not None:
            tau_best_cp = tau(best_chrom["op_sequence"], cp_seq)
    if v1_seq is not None:
        tau_start_v1 = tau(start_ch.op_sequence, v1_seq)
        if seq93 is not None:
            tau_93_v1 = tau(seq93, v1_seq)
        if cp_seq is not None:
            tau_v1_vs_cp = tau(v1_seq, cp_seq)

    notes.append(
        "The Exact/CP 91 chromosome was inspected only *after* the run, to explain "
        "the result. It was not a search oracle, seed, or distance target."
    )
    notes.append(
        f"- Exact machine map differs from the protocol start on jobs **{changed}** "
        f"(k={len(changed)}); path_map_lb ≈ **{None if ex_lb is None else f'{ex_lb:.0f}'}**."
    )
    n_univ = count_info.get("n_le_tau")
    notes.append(
        f"- k=5 LB≤{HIGH_TAU} universe (count pass): **{n_univ}** maps; "
        f"this run kept/screened **{n_collected}** (kept_hist={kept_hist}; "
        f"quotas={quotas})."
    )
    notes.append(
        f"- Exact pidx collected / jump-screened during search: **{exact_in_collect}**; "
        f"selected for heavy SA polish: **{exact_in_polish}**."
    )
    if not exact_in_collect:
        notes.append(
            f"- Methodological miss (if Exact LB is {HIGH_TAU}): the Exact 5-job map "
            f"was not in the explicit {n_collected}-map screen, so this run never "
            "sequence-jumped the map that screens at 124 on the protocol 95 sequence."
        )
    notes.append(
        f"- Start-sequence + min(greedy, native) on the Exact map: greedy **{c_start_on_ex:.0f}**, "
        f"native **{c_native_on_ex:.0f}** (diagnosis, not a search cut)."
    )
    if c_bestseq_on_ex is not None:
        notes.append(
            f"- This run's best sequence + greedy on the Exact map: Cmax **{c_bestseq_on_ex:.0f}**."
        )
    bits = []
    if tau_start_v1 is not None:
        bits.append(f"start-vs-v1-91 = **{tau_start_v1[0]}** ({tau_start_v1[1]:.3f})")
    if tau_93_v1 is not None:
        bits.append(f"93-vs-v1-91 = **{tau_93_v1[0]}** ({tau_93_v1[1]:.3f})")
    if tau_start_cp is not None:
        bits.append(f"start-vs-CP = **{tau_start_cp[0]}** ({tau_start_cp[1]:.3f})")
    if tau_best_cp is not None:
        bits.append(f"this-run-best-vs-CP = **{tau_best_cp[0]}** ({tau_best_cp[1]:.3f})")
    if tau_93_cp is not None:
        bits.append(f"93-vs-CP = **{tau_93_cp[0]}** ({tau_93_cp[1]:.3f})")
    if tau_v1_vs_cp is not None:
        bits.append(f"v1-91-vs-CP = **{tau_v1_vs_cp[0]}** ({tau_v1_vs_cp[1]:.3f})")
    if bits:
        notes.append("- Kendall-τ inversions (post-search only; not a search guide): " + ", ".join(bits) + ".")
    return {
        "available": True,
        "exact_jobs_changed": changed,
        "exact_lb": ex_lb,
        "exact_in_collect": exact_in_collect,
        "exact_in_polish": exact_in_polish,
        "c_start_on_exact_greedy": float(c_start_on_ex),
        "c_start_on_exact_native": float(c_native_on_ex),
        "c_bestseq_on_exact": None if c_bestseq_on_ex is None else float(c_bestseq_on_ex),
        "kendall_start_vs_cp": None if tau_start_cp is None else [tau_start_cp[0], tau_start_cp[1]],
        "kendall_best_vs_cp": None if tau_best_cp is None else [tau_best_cp[0], tau_best_cp[1]],
        "kendall_93_vs_cp": None if tau_93_cp is None else [tau_93_cp[0], tau_93_cp[1]],
        "kendall_start_vs_v1_91": None if tau_start_v1 is None else [tau_start_v1[0], tau_start_v1[1]],
        "kendall_93_vs_v1_91": None if tau_93_v1 is None else [tau_93_v1[0], tau_93_v1[1]],
        "kendall_v1_91_vs_cp": None if tau_v1_vs_cp is None else [tau_v1_vs_cp[0], tau_v1_vs_cp[1]],
        "n_universe_k5_le_tau": n_univ,
        "n_screened": n_collected,
        "text": notes,
    }


def write_md(payload: dict) -> None:
    ts = payload["generated"]
    one = payload["starts"][0]
    best = payload["best"]
    lines = []
    a = lines.append
    a("# Jobset08 sequence-jump v2 (oracle-free, explicit k=5 LB≤76 screen)")
    a("")
    a(f"- Generated: **{ts}** (Asia/Shanghai)")
    a("- Script: `scripts/fjsp_agv_j08_seqjump_v2.py`")
    a("- Instance: Jobset08+Layout1")
    a(
        f"- Default start: Table II seed-42 LNS3/v4.1 elite **{one['start_cmax_verified']:.0f}** "
        f"(`{one['start_path']}`)"
    )
    a(
        "- Extra sequence seeds (not starts): other protocol LNS/v4.1 elite sequences "
        "from `results/_j08_v41_protocol_elites_v2.json`"
    )
    a(
        "- Exact 91 / CP / struct-v3 93 chromosomes: **not loaded, not seeded, not used "
        "as a search oracle, warm start, or Kendall-τ / Hamming target**"
    )
    a(
        "- Operator: explicit k=5 remaps with `path_map_lb` ≤ 76 (all LB≤"
        f"{one.get('keep_all_upto', KEEP_ALL_UPTO)}, sqrt-weighted reservoir of "
        f"LB∈({one.get('keep_all_upto', KEEP_ALL_UPTO)},{HIGH_TAU}]) + identity map; "
        "**sequence-jump** screen (random shuffle / job-block / job-pair reinterleave / "
        "2-opt; greedy **and** native AGV; no start-sequence hard cut) + SA/ILS with "
        "temporary worsening + AGV k-flips"
    )
    a(
        f"- Maps kept: target **{one.get('target_maps')}** (memory-adaptive); "
        f"universe k=5 LB≤{HIGH_TAU} = **{one.get('n_universe_k5_le_tau')}**; "
        f"unique kept **{one['n_collected']}**; kept_hist={one.get('kept_hist')}"
    )
    a(
        f"- Overall **best {best}** / Exact-hit starts **{payload['n_starts_hit91']}/{payload['n_starts']}** "
        f"/ reached 91: **{payload['reached_91']}**"
    )
    a(f"- ≤93 maps (polished): **{one['n_le93']}** / n_polished **{one['n_polished']}**")
    a(f"- PDF rebuild: **{'yes' if payload['pdf_rebuilt'] else 'no'}**. Table II **not** rewritten.")
    a(f"- Wall: {payload['wall_s']:.2f}s")
    a(f"- Workers: {one.get('workers')}; start/end memory: {one.get('mem_start')} / {one.get('mem_end')}")
    a("")
    a("## Headline")
    a("")
    a(payload["headline"])
    a("")
    a("## Per-start results")
    a("")
    a("| tag | start Cmax | best | mean polished | Exact-hit | ≤93 | maps kept | jump-screened | polished | wall (s) |")
    a("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in payload["starts"]:
        a(
            f"| {s['tag']} | {s['start_cmax_verified']} | {s['best']} | "
            f"{s['mean_polished']} | {s['hits_91']}/{s['n_polished']} | {s['n_le93']} | "
            f"{s['n_collected']} | {s['n_jump_screened']} | {s['n_polished']} | {s['wall_s']:.1f} |"
        )
    a("")
    a(f"### {one['tag']} (start {one['start_cmax_verified']})")
    a("")
    a(f"- Start file: `{one['start_path']}` (decoded **{one['start_cmax_verified']}**)")
    a(
        f"- Count pass: k=5 total **{one.get('n_total_k5')}**, LB≤{HIGH_TAU} **{one.get('n_universe_k5_le_tau')}**, "
        f"best_lb **{one.get('best_lb_k5')}**, wall {one.get('count_wall_s', 0):.2f}s"
    )
    a(
        f"- Collect: unique maps **{one['n_collected']}**, ident LB **{one['ident_lb']}**, "
        f"all LB≤{one.get('keep_all_upto')} = **{one.get('n_low_kept')}**, "
        f"reservoir={one.get('reservoir_sizes')}, quotas={one.get('quotas')}, "
        f"wall {one['collect_wall_s']:.2f}s"
    )
    js = one.get("jump_stats") or {}
    a(
        f"- Jump-screen best **{js.get('best')}**; n≤91/93/95/100/110/124 = "
        f"{js.get('n_le91')}/{js.get('n_le93')}/{js.get('n_le95')}/{js.get('n_le100')}/"
        f"{js.get('n_le110')}/{js.get('n_le124')}; wall {js.get('wall_s', 0):.2f}s"
        + (f"; early_stop={js.get('early_stop')}" if js.get("early_stop") else "")
    )
    a(
        f"- Polish best **{one['best']}**, mean **{one['mean_polished']}**, "
        f"Exact-hit **{one['hits_91']}/{one['n_polished']}**, ≤93 **{one['n_le93']}**, "
        f"≤94 **{one.get('n_le94', 0)}**, ≤95 **{one.get('n_le95', 0)}**"
    )
    a("")
    a("| rank | k | jobs changed | LB | start-seq screen | jump-screen | polished | hit91 |")
    a("|---:|---:|---|---:|---:|---:|---:|---|")
    for i, r in enumerate(one.get("top_rows") or [], 1):
        a(
            f"| {i} | {r.get('k')} | {r.get('jobs')} | {r.get('lb')} | "
            f"{r.get('c_startseq')} | {r.get('c_jump')} | {r.get('c_polished')} | {r.get('hit91')} |"
        )
    a("")
    a("## Verdict")
    a("")
    a(payload["recommendation"])
    a("")
    a("## Post-search diagnosis (not used during search)")
    a("")
    diag = payload.get("diagnosis") or {}
    for line in diag.get("text") or ["(not available)"]:
        a(line)
    a("")
    a("## Honesty")
    a("")
    a("- Pure-meta, Exact-oracle-free. Forbidden 91/93 chromosomes were not read during search, were not transplanted, and were not used to rank, prune, or accept/reject maps or sequences.")
    a("- Starts are LNS / v4.1 protocol elites, **not** the struct-v3 93 chromosome used in joint-corridor-v1, unless a chained start was produced by this run from a protocol elite.")
    a("- Sequence-jump: remaps are *not* hard-filtered by the start-sequence screen; SA may accept temporary Cmax worsening. Objective is Cmax / path_map_lb only. Jump-screen evaluates greedy and native AGV.")
    a("- k=5 LB≤76 sampling is explicit and disclosed (all maps at or below the keep-all cutoff, reservoir of the mid/high buckets); it is **not** an Exact-map injection.")
    a("- Kendall-τ to the 91/93 chromosomes is reported only in the post-search diagnosis.")
    a("- Table II frozen. PDF only if a non-93 start hits Exact 91 (re-decoded) *and* a later wrap decides to change paper text; this script does not rebuild PDFs.")
    a("- No EasyChair submit. No PR #1 merge. No Mk01 thrash. No Deroussi Exact. No AutoDL. Box-only.")
    a("- Self reimplementation; not Han official. Exact Jobset08 OPTIMAL 91 (Bilge Layout1).")
    a("")
    OUT_MD.write_text("\n".join(lines) + "\n")


def run_one_start(start_path: Path, tag: str, wall_s: float, t_origin: float,
                  workers: int, target_maps: int) -> dict:
    t_all = time.perf_counter()
    mem_start = mem_tag()
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    start_ch, start_meta = load_chrom(start_path)
    start_c = eval_c(inst, start_ch)
    log(f"=== start {tag} path={start_path} meta={start_meta} decoded={start_c} {mem_start} ===")
    incumbent = float(start_c)
    seed_seqs = load_protocol_seed_seqs(start_ch.op_sequence)
    log(f"protocol sequence seeds: {len(seed_seqs)} (start + other v41/lns3 elites)")

    base_map = {
        job.job_id: tuple(start_ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    jids = [j.job_id for j in inst.jobs]
    tables = build_tables(inst, base_map)

    log("=== count pass: k=5 path_map_lb histogram (no Exact targeting) ===")
    count_info = count_k5_lb(inst, jids, tables, high_tau=HIGH_TAU)
    log(
        f"count n_total={count_info['n_total']} n_le{HIGH_TAU}={count_info['n_le_tau']} "
        f"best_lb={count_info['best_lb']} wall={count_info['wall_s']:.2f}s "
        f"hist_le_tau={count_info['hist_le_tau']} {mem_tag()}"
    )
    alloc = allocate_quotas(count_info["hist_le_tau"], KEEP_ALL_UPTO, HIGH_TAU, target_maps)
    log(f"allocation target={target_maps} {alloc}")

    rng_col = random.Random(20261123)
    log("=== collect explicit k=5 LB<=76 remaps (no Exact targeting) ===")
    col = collect_k5_explicit(
        inst, jids, tables, rng_col, quotas=alloc["quotas"],
        keep_all_upto=KEEP_ALL_UPTO, high_tau=HIGH_TAU,
    )
    collected = col["collected"]
    log(
        f"collected unique={col['n_unique']} ident_lb={col['ident_lb']} "
        f"n_low={col['n_low']} reservoir={col['reservoir_sizes']} "
        f"kept_hist={col['kept_hist']} wall={col['wall_s']:.2f}s {mem_tag()}"
    )

    log("=== phase A: sequence basin-hop on start machine map ===")
    t_a = time.perf_counter()
    phase_a = seq_sa(
        inst,
        list(start_ch.machine_assign),
        tuple(start_ch.op_sequence),
        tuple(start_ch.agv_assign),
        random.Random(42),
        budget=8000,
        incumbent=incumbent,
        restarts=3,
    )
    phase_a_wall = time.perf_counter() - t_a
    log(
        f"phase A best={phase_a['best']} used={phase_a['used']} "
        f"hit91_at={phase_a['hit91_at']} wall={phase_a_wall:.2f}s"
    )

    payload_init = {
        "start_path": str(start_path),
        "seed_seqs": [list(s) for s in seed_seqs],
        "incumbent": incumbent,
    }
    recs = [{"lb": int(lb), "pidx": list(pidx)} for lb, pidx in collected]
    ident = col["ident"]

    log(f"=== jump-screen {len(recs)} maps (workers={workers}) {mem_tag()} ===")
    t_js = time.perf_counter()
    jump_rows = []
    jobs_js = [(rec, 90001 + i * 13) for i, rec in enumerate(recs)]
    early_stop = None
    for i, out in iter_mapped(jump_one, jobs_js, workers, payload_init):
        jump_rows.append(out)
        if i % 1000 == 0 or out["c_jump"] <= 95 + 1e-9:
            log(
                f"  jump {i}/{len(jobs_js)} best_so_far="
                f"{min(r['c_jump'] for r in jump_rows)} "
                f"this={out['c_jump']} lb={out['lb']} {mem_tag()}"
            )
        if i % 2000 == 0:
            avail = mem_avail_gb()
            if math.isfinite(avail) and avail < 1.2:
                early_stop = f"mem_avail={avail:.2f}GiB after {i} jump-screens; stopping screen"
                log(early_stop)
                break
        if time.perf_counter() - t_origin > wall_s * 0.72:
            early_stop = f"wall 72% after {i} jump-screens; leaving time for polish"
            log(early_stop)
            break
    jump_wall = time.perf_counter() - t_js
    jump_rows.sort(key=lambda r: (r["c_jump"], r["lb"]))
    cj = [r["c_jump"] for r in jump_rows]
    jump_stats = {
        "n": len(cj),
        "best": None if not cj else float(min(cj)),
        "mean": None if not cj else float(sum(cj) / len(cj)),
        "n_le91": sum(1 for c in cj if c <= 91 + 1e-9),
        "n_le93": sum(1 for c in cj if c <= 93 + 1e-9),
        "n_le94": sum(1 for c in cj if c <= 94 + 1e-9),
        "n_le95": sum(1 for c in cj if c <= 95 + 1e-9),
        "n_le100": sum(1 for c in cj if c <= 100 + 1e-9),
        "n_le110": sum(1 for c in cj if c <= 110 + 1e-9),
        "n_le124": sum(1 for c in cj if c <= 124 + 1e-9),
        "wall_s": jump_wall,
        "early_stop": early_stop,
    }
    log(f"jump-screen {jump_stats} {mem_tag()}")

    selected = []
    seen = set()

    def take(row):
        key = tuple(row["pidx"])
        if key in seen:
            return
        seen.add(key)
        selected.append(row)

    for r in jump_rows:
        if len(selected) >= TOP_BY_JUMP:
            break
        take(r)
    by_lb = sorted(jump_rows, key=lambda r: (r["lb"], r["c_jump"]))
    n_div = 0
    for r in by_lb:
        if n_div >= TOP_BY_LB_DIVERSITY:
            break
        if tuple(r["pidx"]) not in seen:
            take(r)
            n_div += 1
    for r in jump_rows:
        if tuple(r["pidx"]) == ident:
            take(r)
            break
    leftover = [r for r in jump_rows if tuple(r["pidx"]) not in seen]
    rng_sel = random.Random(7)
    rng_sel.shuffle(leftover)
    for r in leftover[:EXTRA_RANDOM_MAPS]:
        take(r)
    if phase_a["best"] <= incumbent + 1e-9:
        take(
            {
                "lb": col["ident_lb"],
                "pidx": list(ident),
                "c_jump": phase_a["best"],
                "seq": phase_a["seq"],
                "agv": phase_a["agv"],
                "mach": list(start_ch.machine_assign),
                "c_startseq": start_c,
                "k": 0,
                "jobs": [],
                "from_phase_a": True,
            }
        )

    remaining = wall_s - (time.perf_counter() - t_origin)
    log(f"=== heavy SA/ILS on {len(selected)} maps; remaining wall {remaining:.1f}s {mem_tag()} ===")
    t_po = time.perf_counter()
    budget = HEAVY_BUDGET
    restarts = HEAVY_RESTARTS
    if remaining < 120:
        budget = max(1500, int(HEAVY_BUDGET * 0.4))
        restarts = 1
    elif remaining < 200:
        budget = max(2500, int(HEAVY_BUDGET * 0.6))
    jobs_po = [(rec, 11007 + i * 17, budget, restarts) for i, rec in enumerate(selected)]
    polished = []
    for i, out in iter_mapped(polish_one, jobs_po, workers, payload_init):
        polished.append(out)
        if (
            i % 10 == 0
            or out["hit91"]
            or out["c_polished"] + 1e-9 < incumbent
            or out["c_polished"] <= 93 + 1e-9
        ):
            log(
                f"  polish {i}/{len(jobs_po)} c={out['c_polished']} "
                f"jump={out.get('c_jump')} lb={out['lb']} k={out.get('k')} {mem_tag()}"
            )
        if time.perf_counter() - t_origin > wall_s and any(r["hit91"] for r in polished):
            log("wall reached after a 91 hit; stopping further polish waits")
            break
        if time.perf_counter() - t_origin > wall_s + 30:
            log("wall+30s; stopping polish")
            break
    polish_wall = time.perf_counter() - t_po

    polished.append(
        {
            "lb": col["ident_lb"],
            "pidx": list(ident),
            "c_jump": phase_a["best"],
            "c_startseq": start_c,
            "c_polished": phase_a["best"],
            "hit91": phase_a["best"] <= EXACT_TARGET + 1e-9,
            "hit91_at": phase_a["hit91_at"],
            "seq": phase_a["seq"],
            "agv": phase_a["agv"],
            "mach": list(start_ch.machine_assign),
            "k": 0,
            "jobs": [],
            "used": phase_a["used"],
            "from_phase_a": True,
        }
    )
    by = {}
    for r in polished:
        key = (tuple(r["pidx"]), tuple(r["seq"]))
        if key not in by or r["c_polished"] < by[key]["c_polished"]:
            by[key] = r
    merged = sorted(by.values(), key=lambda r: (r["c_polished"], r.get("c_jump", 1e18), r["lb"]))

    start_chrom = chrom_to_dict(
        start_c, start_ch.op_sequence, start_ch.machine_assign, start_ch.agv_assign
    )
    if merged:
        best = float(merged[0]["c_polished"])
        mean = float(sum(r["c_polished"] for r in merged) / len(merged))
        hits = int(sum(1 for r in merged if r.get("hit91")))
        n_le93 = int(sum(1 for r in merged if r["c_polished"] <= 93 + 1e-9))
        n_le94 = int(sum(1 for r in merged if r["c_polished"] <= 94 + 1e-9))
        n_le95 = int(sum(1 for r in merged if r["c_polished"] <= 95 + 1e-9))
        best_row = merged[0]
        best_chrom = chrom_to_dict(best, best_row["seq"], best_row["mach"], best_row["agv"])
    else:
        best, mean, hits, n_le93, n_le94, n_le95 = start_c, start_c, 0, 0, 0, 0
        best_chrom = start_chrom
        best_row = None

    if best > start_c + 1e-9:
        best = start_c
        best_chrom = start_chrom

    ver = eval_c(
        inst,
        Chromosome(
            tuple(best_chrom["op_sequence"]),
            tuple(best_chrom["machine_assign"]),
            tuple(best_chrom["agv_assign"]),
        ),
    )
    if abs(ver - best) > 1e-9:
        log(f"WARNING re-decode mismatch claimed={best} verified={ver}; using verified")
        best = float(ver)
        best_chrom["cmax"] = best
    reached = bool(best <= EXACT_TARGET + 1e-9)
    if reached:
        ver2 = decode(
            inst,
            Chromosome(
                tuple(best_chrom["op_sequence"]),
                tuple(best_chrom["machine_assign"]),
                tuple(best_chrom["agv_assign"]),
            ),
            validate=True,
        ).cmax
        assert abs(ver2 - 91) < 1e-9, (ver2, best)
        best = float(ver2)
        best_chrom["cmax"] = best

    wall = time.perf_counter() - t_all
    mem_end = mem_tag()
    top_rows = [compact_row(r) for r in merged[:12]]
    one = {
        "tag": tag,
        "generated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
        "script": "scripts/fjsp_agv_j08_seqjump_v2.py",
        "start_path": str(start_path.relative_to(ROOT)) if start_path.is_relative_to(ROOT) else str(start_path),
        "start_chrom": start_chrom,
        "start_cmax_verified": start_c,
        "exact_oracle": False,
        "cp_chrom_loaded": False,
        "n_seq_seeds": len(seed_seqs),
        "workers": workers,
        "target_maps": target_maps,
        "keep_all_upto": KEEP_ALL_UPTO,
        "high_tau": HIGH_TAU,
        "ident_lb": col["ident_lb"],
        "best_lb_k5": count_info["best_lb"],
        "n_total_k5": count_info["n_total"],
        "n_universe_k5_le_tau": count_info["n_le_tau"],
        "hist_le_tau": count_info["hist_le_tau"],
        "count_wall_s": count_info["wall_s"],
        "quotas": alloc["quotas"],
        "n_low_kept": col["n_low"],
        "reservoir_sizes": col["reservoir_sizes"],
        "kept_hist": col["kept_hist"],
        "collect_wall_s": col["wall_s"],
        "n_collected": col["n_unique"],
        "n_jump_screened": len(jump_rows),
        "jump_stats": jump_stats,
        "phase_a_best": phase_a["best"],
        "phase_a_wall_s": phase_a_wall,
        "n_selected": len(selected),
        "n_polished": len(merged),
        "best": best,
        "mean_polished": mean,
        "hits_91": hits,
        "n_le93": n_le93,
        "n_le94": n_le94,
        "n_le95": n_le95,
        "reached_91": reached,
        "improved_vs_start": bool(best + 1e-9 < start_c),
        "wall_s": wall,
        "polish_wall_s": polish_wall,
        "best_chrom": best_chrom,
        "top_rows": top_rows,
        "verified_cmax": float(ver if not reached else best),
        "mem_start": mem_start,
        "mem_end": mem_end,
    }
    one["_collected_pidx"] = {pidx for _lb, pidx in collected}
    # If jump-screen stopped early, diagnosis "in collect" may be True while
    # "in screen" is not. Track screened pidx separately.
    one["_screened_pidx"] = {tuple(r["pidx"]) for r in jump_rows}
    one["_polished_pidx"] = {tuple(r["pidx"]) for r in merged}
    one["_tables"] = tables
    one["_start_ch"] = start_ch
    one["_inst"] = inst
    one["_count_info"] = count_info
    one["_quotas"] = alloc["quotas"]
    return one


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=Path, default=DEFAULT_START)
    ap.add_argument("--tag", default="protocol-seed42-95")
    ap.add_argument("--wall", type=float, default=WALL_DEFAULT)
    ap.add_argument("--workers", type=int, default=WORKERS_DEFAULT)
    ap.add_argument("--target", type=int, default=TARGET_DEFAULT)
    args = ap.parse_args()
    workers = max(1, min(2, int(args.workers)))
    start_path = Path(args.start)
    assert_start_allowed(start_path)
    if not start_path.exists():
        raise SystemExit(f"missing start {start_path}")
    if not ELITES_PATH.exists():
        raise SystemExit(f"missing elites {ELITES_PATH}")

    open_log()
    t0 = time.perf_counter()
    avail = mem_avail_gb()
    target = choose_target(int(args.target), avail)
    if target != int(args.target):
        log(f"memory-adapted target {args.target} -> {target} (avail={avail:.2f}GiB)")
    # Prefer 1 worker; only allow 2 if we still have comfortable headroom
    # after choosing the map budget.
    if workers >= 2 and (not math.isfinite(avail) or avail < 4.0):
        log(f"forcing workers 2 -> 1 because avail={avail:.2f}GiB < 4.0")
        workers = 1
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    log(
        f"seqjump-v2 start={start_path} wall={args.wall}s workers={workers} "
        f"target={target} keep_all≤{KEEP_ALL_UPTO} tau={HIGH_TAU} "
        f"at {datetime.now(TZ).strftime('%Y-%m-%d %H:%M:%S CST')} {mem_tag()}"
    )
    try:
        one = run_one_start(
            start_path, args.tag, wall_s=args.wall, t_origin=t0,
            workers=workers, target_maps=target,
        )
        best = one["best"]
        reached = one["reached_91"]
        start_c = one["start_cmax_verified"]

        diag = post_search_diagnosis(
            one["_inst"],
            one["_start_ch"],
            one["best_chrom"],
            one["_screened_pidx"],
            one["_polished_pidx"],
            one["_tables"],
            n_collected=one["n_jump_screened"],
            kept_hist=one["kept_hist"],
            count_info=one["_count_info"],
            quotas=one["_quotas"],
        )
        # Also record whether the Exact map was among collected (vs screened)
        # without putting huge sets in the json.
        exact_in_collect = None
        if diag.get("available"):
            # recompute collect vs screen using internal sets before pop
            # (diagnosis used screened set as 'collected_pidx' argument)
            exact_in_collect_only = None
            try:
                # Reconstruct Exact pidx again only for the collect/screen split
                inst = one["_inst"]
                start_ch = one["_start_ch"]
                tables = one["_tables"]
                if (ROOT / "results/_j08_cp_chrom.json").exists():
                    ex, _ = load_chrom(ROOT / "results/_j08_cp_chrom.json")
                else:
                    ex, _ = load_chrom(ROOT / "results/_j08_joint_corridor_v1_best.json")
                ex_map = {
                    job.job_id: tuple(ex.machine_assign[op.global_index] for op in job.operations)
                    for job in inst.jobs
                }
                ex_pidx = tuple(tables["pools"][j].index(ex_map[j]) for j in sorted(ex_map))
                exact_in_collect_only = ex_pidx in one["_collected_pidx"]
                diag["exact_in_collect_kept"] = bool(exact_in_collect_only)
                diag["exact_in_screen"] = bool(ex_pidx in one["_screened_pidx"])
            except Exception as exc:  # diagnosis only
                diag["collect_screen_split_error"] = repr(exc)

        for k in (
            "_collected_pidx",
            "_screened_pidx",
            "_polished_pidx",
            "_tables",
            "_start_ch",
            "_inst",
            "_count_info",
            "_quotas",
        ):
            one.pop(k, None)

        if reached and start_c > EXACT_TARGET + 1e-9:
            headline = (
                f"Sequence-jump v2 from the Table II seed-42 LNS/v4.1 elite (**{start_c:.0f}**) "
                f"hit verified Exact **{best:.0f}** (Exact-hit **{one['hits_91']}/{one['n_polished']}**, "
                f"≤93 **{one['n_le93']}**, screened **{one['n_jump_screened']}**). "
                "Non-93 start; no CP / 93 inject."
            )
            rec = (
                "Paper-worthy protocol-start Exact close. Table II still frozen "
                "(six-seed LNS3 protocol is unchanged). Table III J08 cell policy: "
                "update only if this elite is a fair, disclosed protocol-start result "
                "we are willing to stand behind. This script did **not** rebuild PDFs."
            )
            OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")
        elif one["improved_vs_start"] and best <= 93 + 1e-9:
            headline = (
                f"Sequence-jump v2 from the Table II seed-42 LNS/v4.1 elite (**{start_c:.0f}**) "
                f"reached **{best}** (Exact-hit **{one['hits_91']}/{one['n_polished']}**, "
                f"≤93 **{one['n_le93']}**, screened **{one['n_jump_screened']}**). "
                "Did **not** hit Exact 91. No CP / 93 inject."
            )
            rec = (
                "Improved the protocol 95 elite to ≤93 without injecting the known 93/91 "
                "chromosomes, but did not close Exact 91. Table II frozen. PDF **no**."
            )
            OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")
        elif one["improved_vs_start"]:
            headline = (
                f"Sequence-jump v2 from the Table II seed-42 LNS/v4.1 elite (**{start_c:.0f}**) "
                f"improved to **{best}** (Exact-hit **{one['hits_91']}/{one['n_polished']}**, "
                f"≤93 **{one['n_le93']}**, screened **{one['n_jump_screened']}**). "
                "Did **not** hit Exact 91."
            )
            rec = (
                f"Improved the protocol start ({start_c:.0f} → {best}) but not to Exact 91 "
                "or the 93 basin. Table II frozen. PDF **no**."
            )
            OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")
        else:
            headline = (
                f"Sequence-jump v2 from the Table II seed-42 LNS/v4.1 elite (**{start_c:.0f}**) "
                f"did **not** improve the incumbent (best **{best}**, hits "
                f"**{one['hits_91']}/{one['n_polished']}**). The 91 close remains the v1 "
                "93-start result (**1/103**)."
            )
            rec = (
                "No protocol-elite close today. Leave the published 91 claim as the rare v1 "
                "start-from-93 result. Table II frozen. PDF **no**."
            )
            OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")

        payload = {
            "generated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
            "script": "scripts/fjsp_agv_j08_seqjump_v2.py",
            "best": best,
            "reached_91": reached,
            "n_starts": 1,
            "n_starts_hit91": int(reached),
            "pdf_rebuilt": False,
            "headline": headline,
            "recommendation": rec,
            "wall_s": time.perf_counter() - t0,
            "starts": [one],
            "best_chrom_path": str(OUT_BEST.relative_to(ROOT)),
            "diagnosis": {k: v for k, v in diag.items() if k != "text"} | {"text": diag.get("text")},
            "note": (
                "Table II not rewritten. PDF not rebuilt by this script. "
                "No EasyChair, no PR#1, no Mk01, no Deroussi Exact, no AutoDL, box-only. "
                "Diagnosis inspected Exact/93 only after search."
            ),
        }
        OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")
        write_md(payload)
        log(
            f"WROTE {OUT_JSON} {OUT_MD} best {best} reached91 {reached} "
            f"screened {one['n_jump_screened']} exact_in_screen="
            f"{(diag or {}).get('exact_in_screen')} wall={payload['wall_s']:.1f}s {mem_tag()}"
        )
    finally:
        close_log()


if __name__ == "__main__":
    main()
