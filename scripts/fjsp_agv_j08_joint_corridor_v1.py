#!/usr/bin/env python3
"""J08 joint-corridor v1: sequence-preserving atomic 3–5 job joint-path_map_lb
corridor from the verified struct-v3 93 chromosome, then 93-sequence LS and
AGV k≥3 flips.

Exact-oracle-free: the Exact 91 / CP chromosome is never loaded, seeded, or
used as a guide, warm start, Hamming target, or search oracle. Joint remaps
are ranked only by the simultaneous path_map_lb (not solo-job RCLs).

Short experiment. No Table II rewrite. PDF rebuild only if pure-meta best==91.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time
from collections import Counter
from datetime import datetime
from itertools import combinations, combinations_with_replacement
from multiprocessing import get_context
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v4 import apply_job_paths, greedy_agv
from fjsp_agv_j08_pathmap_v1 import all_job_paths

TZ = ZoneInfo("Asia/Shanghai")
BILGE = ROOT / "data/instances/Bilge"
START_CHROM = ROOT / "results/_j08_struct_v3_best.json"
OUT_JSON = ROOT / "results/fjsp-agv-j08-joint-corridor-v1.json"
OUT_MD = ROOT / "results/fjsp-agv-j08-joint-corridor-v1.md"
OUT_BEST = ROOT / "results/_j08_joint_corridor_v1_best.json"

# Short-experiment caps (oracle-free). tau is the largest integer with
# cumulative count(LB<=tau) <= DECODE_CAP, computed from this run's histogram.
DECODE_CAP = 2_000_000
POLISH_CMAX_CUT = 102.0  # 93-seq + greedy on Exact map was 98 in prior probes
POLISH_CAP = 2500
SEQ_BUDGET = 800
TOP_EXTRA_N = 40
TOP_EXTRA_SEEDS = 8
TOP_SEQ_BUDGET = 2000
WORKERS = 4
EXACT_TARGET = 91.0
INCUMBENT = 93.0

# Filled after fork-friendly init
_INST = None
_SEQ93 = None
_AGV93 = None
_POOLS = None
_OP_SLOTS = None
_PATH_MACHS = None
_BASE_PIDX = None
_BASE_MACH = None
_JIDS = None


def eval_c(inst, chrom):
    return decode(inst, chrom, validate=False).cmax


def load_start():
    d = json.loads(START_CHROM.read_text())
    ch = Chromosome(
        tuple(d["op_sequence"]),
        tuple(d["machine_assign"]),
        tuple(d["agv_assign"]),
    )
    return ch, float(d["cmax"])


def contrib(inst, job, path):
    load = np.zeros(inst.n_machines, dtype=np.float64)
    t = inst.layout.time(0, path[0]) + job.operations[0].processing_time(path[0])
    load[path[0] - 1] += job.operations[0].processing_time(path[0])
    for i in range(1, len(job.operations)):
        a, b = path[i - 1], path[i]
        tr = 0.0 if a == b else inst.layout.time(a, b)
        t += tr + job.operations[i].processing_time(b)
        load[b - 1] += job.operations[i].processing_time(b)
    return load, t


def build_tables(inst, base_map):
    pools, loads, jtimes, path_machs, op_slots, base_pidx = {}, {}, {}, {}, {}, {}
    base_load = np.zeros(inst.n_machines, dtype=np.float64)
    base_jtime = {}
    for job in inst.jobs:
        jid = job.job_id
        ps = all_job_paths(job)
        pools[jid] = ps
        L = np.zeros((len(ps), inst.n_machines), dtype=np.float64)
        T = np.zeros(len(ps), dtype=np.float64)
        pm = []
        slots = [op.global_index for op in job.operations]
        for i, p in enumerate(ps):
            L[i], T[i] = contrib(inst, job, p)
            pm.append(tuple(p))
        loads[jid] = L
        jtimes[jid] = T
        path_machs[jid] = pm
        op_slots[jid] = slots
        p = base_map[jid]
        idx = ps.index(p)
        base_pidx[jid] = idx
        base_load += L[idx]
        base_jtime[jid] = T[idx]
    return {
        "pools": pools,
        "loads": loads,
        "jtimes": jtimes,
        "path_machs": path_machs,
        "op_slots": op_slots,
        "base_pidx": base_pidx,
        "base_load": base_load,
        "base_jtime": base_jtime,
    }


def enum_group(jobs, frozen_load, frozen_jt, loads, jtimes, skip_pidx):
    """Cartesian product over *alternative* paths (skip incumbent index)."""
    if not jobs:
        return (
            frozen_load[None, :].copy(),
            np.array([frozen_jt], dtype=np.float64),
            np.zeros((1, 0), dtype=np.int32),
        )
    cur_L = frozen_load[None, :].copy()
    cur_T = np.array([frozen_jt], dtype=np.float64)
    cur_idx = np.zeros((1, 0), dtype=np.int32)
    n_mach = cur_L.shape[1]
    for j in jobs:
        skip = skip_pidx[j]
        npath = len(jtimes[j])
        keep = [i for i in range(npath) if i != skip]
        Li = loads[j][keep]
        Ti = jtimes[j][keep]
        real = np.array(keep, dtype=np.int32)
        n, m = cur_L.shape[0], Li.shape[0]
        new_L = (cur_L[:, None, :] + Li[None, :, :]).reshape(n * m, n_mach)
        new_T = np.maximum(cur_T[:, None], Ti[None, :]).reshape(n * m)
        new_idx = np.repeat(cur_idx, m, axis=0)
        add = np.tile(real, n)
        cur_idx = np.concatenate([new_idx, add[:, None]], axis=1)
        cur_L, cur_T = new_L, new_T
    return cur_L, cur_T, cur_idx


def best_split(jobs, jtimes, skip_pidx):
    best_split, best_cost = None, 1e30
    for r in range(1, (len(jobs) // 2) + 1):
        for A in combinations(jobs, r):
            B = [j for j in jobs if j not in A]
            pa = pb = 1
            for j in A:
                pa *= len(jtimes[j]) - 1
            for j in B:
                pb *= len(jtimes[j]) - 1
            cost = pa * pb
            if cost < best_cost:
                best_cost = cost
                best_split = (list(A), B, pa, pb)
    return best_split


def subset_frozen(jids, sub, base_load, base_jtime, loads, base_pidx):
    frozen_load = base_load.copy()
    frozen_jt = 0.0
    for j in jids:
        if j in sub:
            frozen_load = frozen_load - loads[j][base_pidx[j]]
        else:
            frozen_jt = max(frozen_jt, base_jtime[j])
    return frozen_load, frozen_jt


def hist_and_optionally_collect(
    inst,
    jids,
    tables,
    ks=(3, 4, 5),
    collect_tau=None,
    collect_cap=None,
):
    """Pass 1: integer LB histogram (atomic remaps only).
    Pass 2 (if collect_tau is not None): collect path-index rows with LB<=tau.
    """
    loads, jtimes = tables["loads"], tables["jtimes"]
    base_load, base_jtime = tables["base_load"], tables["base_jtime"]
    base_pidx = tables["base_pidx"]
    hist = {k: Counter() for k in ks}
    hist["all"] = Counter()
    n_total = {k: 0 for k in ks}
    best_lb = {k: 1e18 for k in ks}
    collected = []
    collect_by_k = Counter()
    t0 = time.perf_counter()
    subset_stats = []

    for k in ks:
        for sub in combinations(jids, k):
            A, B, pa, pb = best_split(list(sub), jtimes, base_pidx)
            frozen_load, frozen_jt = subset_frozen(
                jids, sub, base_load, base_jtime, loads, base_pidx
            )
            LA, TA, IA = enum_group(A, frozen_load, frozen_jt, loads, jtimes, base_pidx)
            LB, TB, IB = enum_group(
                B, np.zeros(inst.n_machines), 0.0, loads, jtimes, base_pidx
            )
            nA, nB = len(TA), len(TB)
            n_total[k] += nA * nB
            # memory-safe: process A in chunks so chunk*nB*8*5 < ~256MB
            per = max(1, nB * 8 * 5)
            chunk = max(1, min(128, int((256 * 1024 * 1024) / per)))
            sub_hist = Counter()
            sub_best = 1e18
            n_col_sub = 0
            for i0 in range(0, nA, chunk):
                i1 = min(nA, i0 + chunk)
                tot = LA[i0:i1, None, :] + LB[None, :, :]
                jt = np.maximum(TA[i0:i1, None], TB[None, :])
                lb = np.maximum(tot.max(axis=2), jt)
                sub_best = min(sub_best, float(lb.min()))
                ints = np.floor(lb + 1e-9).astype(np.int32)
                sub_hist.update(int(v) for v in np.unique(ints, return_counts=True)[0] for _ in [])
                # faster bincount
                bc = np.bincount(ints.ravel())
                for val, cnt in enumerate(bc):
                    if cnt:
                        sub_hist[int(val)] += int(cnt)
                if collect_tau is not None:
                    mask = lb <= collect_tau + 1e-9
                    if mask.any() and (collect_cap is None or len(collected) < collect_cap):
                        ii, jj = np.nonzero(mask)
                        room = (
                            collect_cap - len(collected)
                            if collect_cap is not None
                            else len(ii)
                        )
                        if room < len(ii):
                            ii, jj = ii[:room], jj[:room]
                        # materialize path-index rows (6 jobs)
                        for a_off, b_i in zip(ii.tolist(), jj.tolist()):
                            a_i = i0 + a_off
                            pidx = [base_pidx[j] for j in jids]
                            for t, j in enumerate(A):
                                pidx[j - 1] = int(IA[a_i, t])
                            for t, j in enumerate(B):
                                pidx[j - 1] = int(IB[b_i, t])
                            collected.append((int(round(lb[a_off, b_i])), tuple(pidx)))
                            n_col_sub += 1
                        if collect_cap is not None and len(collected) >= collect_cap:
                            break
            hist[k].update(sub_hist)
            hist["all"].update(sub_hist)
            best_lb[k] = min(best_lb[k], sub_best)
            subset_stats.append(
                {
                    "k": k,
                    "subset": list(sub),
                    "best_lb": sub_best,
                    "n_maps": nA * nB,
                    "split": [A, B],
                    "n_collected": n_col_sub,
                    "hist": {str(x): sub_hist[x] for x in sorted(sub_hist) if x <= 100},
                }
            )
            if collect_cap is not None and len(collected) >= collect_cap:
                break
        if collect_cap is not None and len(collected) >= collect_cap:
            break

    return {
        "hist": {str(k): {str(x): hist[k][x] for x in sorted(hist[k])} for k in list(ks) + ["all"]},
        "n_total": n_total,
        "best_lb": best_lb,
        "collected": collected,
        "subset_stats": subset_stats,
        "wall_s": time.perf_counter() - t0,
    }


def choose_tau(hist_all, cap):
    cum = 0
    tau = None
    cum_at = {}
    keys = sorted(int(x) for x in hist_all)
    for t in keys:
        cum += hist_all[str(t)] if str(t) in hist_all else hist_all[t]
        cum_at[t] = cum
        if cum <= cap:
            tau = t
        else:
            break
    return tau, cum_at


def init_worker(start_path):
    global _INST, _SEQ93, _AGV93, _POOLS, _OP_SLOTS, _PATH_MACHS, _BASE_PIDX, _BASE_MACH, _JIDS
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    ch, _ = load_start()
    # rebuild light tables
    base_map = {
        job.job_id: tuple(ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    tab = build_tables(inst, base_map)
    _INST = inst
    _SEQ93 = tuple(ch.op_sequence)
    _AGV93 = tuple(ch.agv_assign)
    _POOLS = tab["pools"]
    _OP_SLOTS = tab["op_slots"]
    _PATH_MACHS = tab["path_machs"]
    _BASE_PIDX = tab["base_pidx"]
    _BASE_MACH = list(ch.machine_assign)
    _JIDS = [j.job_id for j in inst.jobs]


def mach_from_pidx(pidx):
    mach = _BASE_MACH[:]
    for jid, idx in enumerate(pidx, 1):
        if idx == _BASE_PIDX[jid]:
            continue
        for g, m in zip(_OP_SLOTS[jid], _PATH_MACHS[jid][idx]):
            mach[g] = m
    return mach


def screen_batch(rows):
    """rows: list of (lb, pidx_tuple). Return list of dicts, no full mach."""
    inst = _INST
    seq = _SEQ93
    agv93 = _AGV93
    out = []
    for lb, pidx in rows:
        mach = mach_from_pidx(pidx)
        agv_g = greedy_agv(inst, seq, mach)
        ch_g = Chromosome(seq, tuple(mach), tuple(agv_g))
        c_g = eval_c(inst, ch_g)
        ch_n = Chromosome(seq, tuple(mach), agv93)
        c_n = eval_c(inst, ch_n)
        c_best = c_g if c_g <= c_n else c_n
        which = "greedy" if c_g <= c_n else "native93"
        rec = {
            "lb": int(lb),
            "pidx": list(pidx),
            "c_greedy": float(c_g),
            "c_native93": float(c_n),
            "c_screen": float(c_best),
            "screen_agv": which,
        }
        out.append(rec)
    return out


def valid_reinsert(seq, rng):
    seq = list(seq)
    i = rng.randrange(len(seq))
    job = seq.pop(i)
    j = rng.randrange(len(seq) + 1)
    seq.insert(j, job)
    return tuple(seq)


def flip_agv(agv, positions):
    agv = list(agv)
    for p in positions:
        agv[p] = 2 if agv[p] == 1 else 1
    return tuple(agv)


def agv_kflip_search(inst, seq, mach, start_agv, rng, n_random=250, enum_k3=False, n_random_full=0):
    """k>=3 AGV flips on a fixed (seq, machines) pair, plus optional random AGV."""
    best_agv = tuple(start_agv)
    ch = Chromosome(tuple(seq), tuple(mach), best_agv)
    best_c = eval_c(inst, ch)
    used = 1
    n = len(best_agv)
    # always try greedy and the incoming assignment (already scored)
    g = greedy_agv(inst, seq, mach)
    if g != best_agv:
        c = eval_c(inst, Chromosome(tuple(seq), tuple(mach), tuple(g)))
        used += 1
        if c < best_c:
            best_c, best_agv = c, tuple(g)
    ks = (3, 4, 5)
    for _ in range(n_random):
        k = rng.choice(ks)
        pos = rng.sample(range(n), k)
        agv = flip_agv(best_agv, pos)
        c = eval_c(inst, Chromosome(tuple(seq), tuple(mach), agv))
        used += 1
        if c < best_c:
            best_c, best_agv = c, agv
    if enum_k3:
        base = best_agv
        for pos in combinations(range(n), 3):
            agv = flip_agv(base, pos)
            c = eval_c(inst, Chromosome(tuple(seq), tuple(mach), agv))
            used += 1
            if c < best_c:
                best_c, best_agv = c, agv
    for _ in range(n_random_full):
        agv = tuple(rng.choice((1, 2)) for _ in range(n))
        c = eval_c(inst, Chromosome(tuple(seq), tuple(mach), agv))
        used += 1
        if c < best_c:
            best_c, best_agv = c, agv
    return best_c, best_agv, used


def seq_ls_93(inst, mach, start_seq, start_agv, rng, budget=800, heavy_agv=False):
    """Local search that stays in the 93-sequence basin (no list-schedule restarts).

    ``budget`` counts *sequence* evaluations (greedy AGV). AGV k>=3 polish is
    applied at the start, on sequence improvements, and at the end, and is not
    charged against the sequence budget (otherwise k-flip would starve the LS
    that previously reached 91 in ~218 sequence evals on a certificate map).
    """
    seq0 = tuple(start_seq)
    best_c, best_agv, u_agv = agv_kflip_search(
        inst,
        seq0,
        mach,
        start_agv,
        rng,
        n_random=200 if not heavy_agv else 400,
        enum_k3=heavy_agv,
        n_random_full=80 if heavy_agv else 0,
    )
    used = 0
    best_seq = seq0
    pool = [(best_c, best_seq, best_agv)]
    hit91_at = None
    if best_c <= EXACT_TARGET + 1e-9:
        hit91_at = 0
    while used < budget:
        base_c, base_seq, base_agv = pool[rng.randrange(min(6, len(pool)))]
        kind = rng.random()
        seq = list(base_seq)
        if kind < 0.45:
            i = rng.randrange(len(seq) - 1)
            seq[i], seq[i + 1] = seq[i + 1], seq[i]
            seq = tuple(seq)
        elif kind < 0.8:
            seq = valid_reinsert(base_seq, rng)
        else:
            n = len(seq)
            lo = rng.randrange(n)
            hi = min(n, lo + rng.randint(3, 8))
            w = seq[lo:hi]
            rng.shuffle(w)
            seq[lo:hi] = w
            seq = tuple(seq)
        agv = greedy_agv(inst, seq, mach)
        c = eval_c(inst, Chromosome(seq, tuple(mach), tuple(agv)))
        used += 1
        # cheap k>=3 only when the sequence is already close; keep it small
        if c <= min(best_c, INCUMBENT) + 2 + 1e-12:
            c2, agv2, _u2 = agv_kflip_search(
                inst,
                seq,
                mach,
                agv,
                rng,
                n_random=25 if not heavy_agv else 60,
                enum_k3=False,
                n_random_full=0,
            )
            u_agv += _u2
            if c2 < c:
                c, agv = c2, agv2
        if c + 1e-12 < best_c:
            best_c, best_seq, best_agv = c, seq, tuple(agv)
            if best_c <= EXACT_TARGET + 1e-9 and hit91_at is None:
                hit91_at = used
            # on a new best, a slightly heavier AGV pass (still not vs budget)
            c3, agv3, u3 = agv_kflip_search(
                inst,
                best_seq,
                mach,
                best_agv,
                rng,
                n_random=80 if not heavy_agv else 250,
                enum_k3=heavy_agv or best_c <= INCUMBENT + 1e-9,
                n_random_full=40 if heavy_agv else 0,
            )
            u_agv += u3
            if c3 < best_c:
                best_c, best_agv = c3, agv3
                if best_c <= EXACT_TARGET + 1e-9 and hit91_at is None:
                    hit91_at = used
        if c <= best_c + 1 + 1e-12:
            pool.append((c, seq, tuple(agv)))
            pool.sort(key=lambda x: x[0])
            pool = pool[:16]
    # final AGV polish on the best (seq, machines)
    c4, agv4, u4 = agv_kflip_search(
        inst,
        best_seq,
        mach,
        best_agv,
        rng,
        n_random=200 if not heavy_agv else 400,
        enum_k3=True,
        n_random_full=100 if heavy_agv else 40,
    )
    u_agv += u4
    if c4 < best_c:
        best_c, best_agv = c4, agv4
        if best_c <= EXACT_TARGET + 1e-9 and hit91_at is None:
            hit91_at = used
    return {
        "best": float(best_c),
        "seq": list(best_seq),
        "agv": list(best_agv),
        "used": used,
        "agv_used": u_agv,
        "hit91_at": hit91_at,
    }


def chrom_to_dict(cmax, seq, mach, agv):
    return {
        "cmax": float(cmax),
        "op_sequence": list(seq),
        "machine_assign": list(mach),
        "agv_assign": list(agv),
    }


def write_md(payload):
    ts = payload["generated"]
    best = payload["best"]
    mean = payload["mean_polished"]
    hits = payload["hits_91"]
    n_pol = payload["n_polished"]
    reached = payload["reached_91"]
    pdf = payload["pdf_rebuilt"]
    rec = payload["recommendation"]
    lines = []
    a = lines.append
    a("# Jobset08 joint-corridor v1 (oracle-free, from struct-v3 93)")
    a("")
    a(f"- Generated: **{ts}** (Asia/Shanghai)")
    a("- Script: `scripts/fjsp_agv_j08_joint_corridor_v1.py`")
    a("- Instance: Jobset08+Layout1")
    a("- Start: verified struct-v3 93 chrom `results/_j08_struct_v3_best.json` (identical to `_j08_meta93_chrom.json`)")
    a("- Exact 91 / CP chromosome: **not loaded, not seeded, not used as a search oracle or warm start**")
    a(f"- Operator: atomic **3–5 job** joint-`path_map_lb` corridor (all k jobs actually change path), **sequence-preserving** (keep the 93 sequence), then **93-sequence LS** + **AGV k≥3 flips**")
    a(f"- Decode cap: {DECODE_CAP} lowest-LB maps (tau chosen from this-run histogram, not from Exact’s LB)")
    a(f"- **best {best}** / mean of polished map-bests **{mean}** / Exact-hit **{hits}/{n_pol}**")
    a(f"- Reached Exact 91: **{reached}**")
    a(f"- PDF rebuild: **{'yes' if pdf else 'no'}**. Table II **not** rewritten.")
    a(f"- Wall: {payload['wall_s']:.2f}s")
    a("")
    a("## Headline")
    a("")
    a(payload["headline"])
    a("")
    a("## Protocol")
    a("")
    a("1. Start from the verified struct-v3 **93** chromosome only.")
    a("2. For every 3-, 4-, and 5-job subset, enumerate *atomic* remaps (every job in the subset leaves its 93 path) and rank them by the **simultaneous** `path_map_lb` (machine-load + job-path bound). Solo-job RCLs are not used; partial (1–2 job) remaps are not used.")
    a(f"3. Histogram integer LBs, then set τ to the largest integer with cumulative count(LB≤τ) ≤ {DECODE_CAP:,}. Collect every atomic 3–5 job map with LB≤τ (complete levels only).")
    a("4. Screen each collected map with the **93 sequence** plus (a) greedy AGV and (b) the original 93 AGV assignment. No list-schedule decoder.")
    a(f"5. Polish maps with screen Cmax ≤ {POLISH_CMAX_CUT:.0f} (cap {POLISH_CAP}): 93-sequence local search (adjacent swap / reinsertion / short window shuffle) and AGV **k≥3** flips (random k=3,4,5; k=3 enum and random full AGV on close or heavy runs). List-schedule starts are not injected.")
    a(f"6. Extra multi-seed polish (seeds={TOP_EXTRA_SEEDS}, budget={TOP_SEQ_BUDGET}) on the top {TOP_EXTRA_N} maps after the first pass (and any already ≤94).")
    a("7. Accept a candidate only after sequence+AGV polish, so a greedy-96 image cannot hide a 93/91 point.")
    a("")
    a("## Joint-LB corridor")
    a("")
    tau = payload["tau"]
    cum = payload["cum_at_tau"]
    a(f"- Chosen τ = **{tau}** (cumulative maps with LB≤τ: **{cum}**; decode cap {DECODE_CAP:,})")
    a(f"- Atomic remap totals (excluding incumbent path per remapped job): {payload['n_total']}")
    a(f"- Best joint LB by k: {payload['best_lb']}")
    a(f"- Histogram pass wall: {payload['hist_wall_s']:.2f}s; collect wall: {payload['collect_wall_s']:.2f}s")
    a("")
    a("Cumulative collected-level histogram (all k, atomic):")
    a("")
    a("| LB ≤ | count |")
    a("|---:|---:|")
    for t, c in payload["cum_table"]:
        mark = " ← τ" if t == tau else ""
        a(f"| {t} | {c}{mark} |")
    a("")
    a("## Screen (93-seq + greedy / native-93 AGV)")
    a("")
    sc = payload["screen"]
    a(f"- Maps screened: **{sc['n']}**")
    a(f"- Screen best: **{sc['best']}** (greedy best {sc['best_greedy']}, native-93-AGV best {sc['best_native']})")
    a(f"- Screen mean (all): {sc['mean']:.4f}; mean of top 1000: {sc['mean_top1000']}")
    a(f"- n≤91 / n≤93 / n≤96 / n≤98 / n≤100 / n≤102: {sc['n_le91']} / {sc['n_le93']} / {sc['n_le96']} / {sc['n_le98']} / {sc['n_le100']} / {sc['n_le102']}")
    a(f"- Screen Cmax histogram (values ≤110): {sc['hist_le110']}")
    a(f"- Screen wall: {sc['wall_s']:.2f}s")
    a("")
    a("## Polish (93-sequence LS + AGV k≥3)")
    a("")
    a(f"- Maps polished (first pass): **{n_pol}** (cut Cmax≤{POLISH_CMAX_CUT:.0f}, cap {POLISH_CAP})")
    a(f"- First-pass best / mean: **{payload['first_pass_best']}** / **{payload['first_pass_mean']}**")
    a(f"- First-pass hits of 91: **{payload['first_pass_hits']}**")
    a(f"- Extra multi-seed maps: {payload['n_extra_maps']}; extra trajectories: {payload['n_extra_traj']}")
    a(f"- Overall **best {best}**, mean of polished map-bests **{mean}**, Exact-hit **{hits}/{n_pol}**")
    a(f"- Polish wall: {payload['polish_wall_s']:.2f}s")
    a("")
    if payload.get("top_rows"):
        a("Top polished maps:")
        a("")
        a("| rank | k | jobs changed | LB | screen | polished | hit91 |")
        a("|---:|---:|---|---:|---:|---:|---|")
        for i, row in enumerate(payload["top_rows"][:15], 1):
            a(
                f"| {i} | {row['k']} | {row['jobs']} | {row['lb']} | {row['c_screen']} | {row['c_polished']} | {row['hit91']} |"
            )
        a("")
    a("## Verdict")
    a("")
    a(rec)
    a("")
    a("## Honesty")
    a("")
    a("- Pure-meta, Exact-oracle-free. The Exact/CP 91 chromosome was not read during search, was not transplanted, and was not used to rank or prune maps.")
    a("- Start chromosome is the already-verified struct-v3 **93** (`_j08_struct_v3_best.json`).")
    a("- Sequence-preserving: remaps keep the 93 sequence for screening; LS mutates that sequence only (no list-schedule / dispatching restarts).")
    a("- AGV k≥3 flips (and, on close maps, k=3 enumeration plus random AGV) are applied *after* the remap, so a greedy-96 floor cannot hide a 93/91 point.")
    a("- Table II frozen. " + ("PDF rebuilt 5p because pure-meta hit Exact 91." if pdf else "PDF **no** (did not hit Exact 91)."))
    a("- No EasyChair submit. No PR #1 merge. No Mk01 thrash. No path-map budget add. No plain J08 LNS budget thrash. No Deroussi Exact.")
    a("- Self reimplementation; not Han official. Exact Jobset08 OPTIMAL 91 (Bilge Layout1).")
    if reached:
        a("- Post-search only: best chrom decodes to 91; it was discovered from the 93 start via the joint-LB corridor + 93-seq LS + AGV k≥3, not by injecting the CP chrom.")
    else:
        a(f"- Published residual remains **93 vs Exact 91 (+2)**. This short test did not close it.")
    a("")
    OUT_MD.write_text("\n".join(lines) + "\n")


def polish_one(args):
    rec, seed, budget, heavy = args
    rng = random.Random(seed)
    inst_ = _INST
    mach = mach_from_pidx(rec["pidx"])
    if rec["c_greedy"] <= rec["c_native93"]:
        agv0 = greedy_agv(inst_, _SEQ93, mach)
    else:
        agv0 = _AGV93
    res = seq_ls_93(inst_, mach, _SEQ93, agv0, rng, budget=budget, heavy_agv=heavy)
    out = dict(rec)
    out["c_polished"] = res["best"]
    out["hit91"] = bool(res["best"] <= EXACT_TARGET + 1e-9)
    out["hit91_at"] = res["hit91_at"]
    out["used"] = res["used"]
    out["seed"] = seed
    out["seq"] = res["seq"]
    out["agv"] = res["agv"]
    out["mach"] = list(mach)
    out["k"] = sum(1 for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j])
    out["jobs"] = [j for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j]]
    return out


def chunks(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i : i + n]


def main():
    t_all = time.perf_counter()
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    start_ch, start_c = load_start()
    start_decoded = eval_c(inst, start_ch)
    assert abs(start_decoded - INCUMBENT) < 1e-9, (start_decoded, start_c)
    base_map = {
        job.job_id: tuple(start_ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    jids = [j.job_id for j in inst.jobs]
    tables = build_tables(inst, base_map)

    # Pass 1: histogram only
    print("=== hist pass (atomic 3-5 job joint LB) ===", flush=True)
    hist_res = hist_and_optionally_collect(inst, jids, tables, collect_tau=None)
    hist_all = {int(x): c for x, c in hist_res["hist"]["all"].items()}
    tau, cum_at = choose_tau(hist_res["hist"]["all"], DECODE_CAP)
    if tau is None:
        # fall back to minimum LB only
        tau = min(hist_all)
    cum = cum_at.get(tau, 0)
    print(f"tau={tau} cum={cum} best_lb={hist_res['best_lb']} n_total={hist_res['n_total']} wall={hist_res['wall_s']:.2f}s", flush=True)

    # Pass 2: collect LB<=tau
    print("=== collect pass ===", flush=True)
    col_res = hist_and_optionally_collect(
        inst, jids, tables, collect_tau=tau, collect_cap=DECODE_CAP
    )
    collected = col_res["collected"]
    print(f"collected {len(collected)} wall={col_res['wall_s']:.2f}s", flush=True)

    # Screen in workers
    print("=== 93-seq screen ===", flush=True)
    t_sc = time.perf_counter()
    init_worker(str(START_CHROM))
    batch_size = 4000
    batches = list(chunks(collected, batch_size))
    screened = []
    ctx = get_context("fork")
    with ctx.Pool(processes=WORKERS, initializer=init_worker, initargs=(str(START_CHROM),)) as pool:
        for part in pool.imap_unordered(screen_batch, batches, chunksize=1):
            screened.extend(part)
            if len(screened) % 200000 < batch_size:
                print(f"  screened {len(screened)}/{len(collected)}", flush=True)
    screen_wall = time.perf_counter() - t_sc
    screened.sort(key=lambda r: (r["c_screen"], r["lb"]))
    cs = [r["c_screen"] for r in screened]
    cg = [r["c_greedy"] for r in screened]
    cn = [r["c_native93"] for r in screened]
    hist_le110 = dict(sorted(Counter(int(c) for c in cs if c <= 110 + 1e-9).items()))
    screen_stats = {
        "n": len(cs),
        "best": float(min(cs) if cs else None),
        "best_greedy": float(min(cg) if cg else None),
        "best_native": float(min(cn) if cn else None),
        "mean": float(sum(cs) / len(cs)) if cs else None,
        "mean_top1000": float(sum(cs[:1000]) / min(1000, len(cs))) if cs else None,
        "n_le91": sum(1 for c in cs if c <= 91 + 1e-9),
        "n_le93": sum(1 for c in cs if c <= 93 + 1e-9),
        "n_le96": sum(1 for c in cs if c <= 96 + 1e-9),
        "n_le98": sum(1 for c in cs if c <= 98 + 1e-9),
        "n_le100": sum(1 for c in cs if c <= 100 + 1e-9),
        "n_le102": sum(1 for c in cs if c <= 102 + 1e-9),
        "hist_le110": hist_le110,
        "wall_s": screen_wall,
    }
    print("screen", screen_stats, flush=True)

    # Polish set
    survivors = [r for r in screened if r["c_screen"] <= POLISH_CMAX_CUT + 1e-9]
    survivors.sort(key=lambda r: (r["c_screen"], r["lb"]))
    if len(survivors) > POLISH_CAP:
        survivors = survivors[:POLISH_CAP]
    print(f"=== polish {len(survivors)} maps ===", flush=True)
    t_po = time.perf_counter()

    init_worker(str(START_CHROM))
    jobs1 = [
        (rec, 10007 + i * 17, SEQ_BUDGET, False) for i, rec in enumerate(survivors)
    ]
    polished = []
    if jobs1:
        with ctx.Pool(processes=WORKERS, initializer=init_worker, initargs=(str(START_CHROM),)) as pool:
            for i, out in enumerate(pool.imap_unordered(polish_one, jobs1, chunksize=1), 1):
                polished.append(out)
                if i % 50 == 0 or out["hit91"] or out["c_polished"] < INCUMBENT - 1e-9:
                    print(
                        f"  polish {i}/{len(jobs1)} c={out['c_polished']} screen={out['c_screen']} lb={out['lb']}",
                        flush=True,
                    )
    polished.sort(key=lambda r: (r["c_polished"], r["c_screen"], r["lb"]))
    first_best = polished[0]["c_polished"] if polished else (screen_stats["best"] if cs else INCUMBENT)
    first_mean = (sum(r["c_polished"] for r in polished) / len(polished)) if polished else None
    first_hits = sum(1 for r in polished if r["hit91"])

    # Extra seeds on top maps
    extra_pool = [r for r in polished if r["c_polished"] <= 94 + 1e-9]
    seen = {tuple(r["pidx"]) for r in extra_pool}
    for r in polished:
        if len(extra_pool) >= TOP_EXTRA_N:
            break
        key = tuple(r["pidx"])
        if key not in seen:
            extra_pool.append(r)
            seen.add(key)
    extra_traj = []
    jobs2 = []
    for i, rec in enumerate(extra_pool):
        for s in range(TOP_EXTRA_SEEDS):
            jobs2.append((rec, 80011 + i * 100 + s * 3, TOP_SEQ_BUDGET, True))
    print(f"=== extra multi-seed {len(extra_pool)} maps × {TOP_EXTRA_SEEDS} ===", flush=True)
    if jobs2:
        with ctx.Pool(processes=WORKERS, initializer=init_worker, initargs=(str(START_CHROM),)) as pool:
            for i, out in enumerate(pool.imap_unordered(polish_one, jobs2, chunksize=1), 1):
                extra_traj.append(out)
                if out["hit91"] or out["c_polished"] < INCUMBENT - 1e-9 or i % 25 == 0:
                    print(
                        f"  extra {i}/{len(jobs2)} c={out['c_polished']}",
                        flush=True,
                    )
    # merge best per pidx
    by = {}
    for r in polished + extra_traj:
        key = tuple(r["pidx"])
        if key not in by or r["c_polished"] < by[key]["c_polished"]:
            by[key] = r
    merged = sorted(by.values(), key=lambda r: (r["c_polished"], r["c_screen"], r["lb"]))
    polish_wall = time.perf_counter() - t_po

    if merged:
        best = float(merged[0]["c_polished"])
        mean = float(sum(r["c_polished"] for r in merged) / len(merged))
        hits = int(sum(1 for r in merged if r["hit91"]))
        best_row = merged[0]
        best_chrom = chrom_to_dict(best, best_row["seq"], best_row["mach"], best_row["agv"])
    elif cs:
        best = float(screen_stats["best"])
        mean = float(screen_stats["mean"])
        hits = int(screen_stats["n_le91"])
        best_row = screened[0]
        mach = mach_from_pidx(best_row["pidx"])
        agv = greedy_agv(inst, start_ch.op_sequence, mach) if best_row["screen_agv"] == "greedy" else start_ch.agv_assign
        best_chrom = chrom_to_dict(best, start_ch.op_sequence, mach, agv)
        merged = []
    else:
        best, mean, hits, best_row, best_chrom = INCUMBENT, INCUMBENT, 0, None, chrom_to_dict(
            start_decoded, start_ch.op_sequence, start_ch.machine_assign, start_ch.agv_assign
        )

    # Always also consider the start 93 as a floor (corridor should not worsen the incumbent we keep)
    if best > INCUMBENT + 1e-9:
        # incumbent still stands as documented residual; report search best separately
        search_best = best
    else:
        search_best = best

    reached = bool(best <= EXACT_TARGET + 1e-9)
    # verify decode
    if reached and best_chrom:
        ver = eval_c(
            inst,
            Chromosome(
                tuple(best_chrom["op_sequence"]),
                tuple(best_chrom["machine_assign"]),
                tuple(best_chrom["agv_assign"]),
            ),
        )
        assert abs(ver - best) < 1e-9, (ver, best)

    OUT_BEST.write_text(json.dumps(best_chrom, indent=2))
    n_pol = len(merged) if merged else 0
    wall = time.perf_counter() - t_all

    cum_table = []
    running = 0
    for t in sorted(hist_all):
        if t > 93 and t != tau:
            continue
        if t > tau + 8:
            continue
        running = cum_at.get(t, running)
        if t <= max(tau + 2, 83):
            cum_table.append((t, cum_at[t] if t in cum_at else running))

    if reached:
        headline = (
            f"Sequence-preserving atomic 3–5 job joint-`path_map_lb` corridor from the "
            f"verified struct-v3 93 chromosome hit Exact **91** (pure-meta, no CP seed). "
            f"best **{best}**, mean of polished map-bests **{mean:.4f}**, hits **{hits}/{n_pol}**."
        )
        rec = (
            "Pure-meta closed the Jobset08 residual (91). Update the freeze package and "
            "rebuild named/blind 5-page PDFs+zips. Table II stays frozen (LNS3 protocol). "
            "Do not treat this as a Table II rewrite."
        )
    else:
        headline = (
            f"Sequence-preserving atomic 3–5 job joint-`path_map_lb` corridor from the "
            f"verified struct-v3 93 chromosome did **not** reach Exact 91 "
            f"(best **{search_best}**, mean of polished map-bests "
            f"**{mean if mean is not None else 'n/a'}**, hits **{hits}/{n_pol}**). "
            f"Screen best was **{screen_stats['best']}**. Leave the published residual at **+2**."
        )
        rec = (
            "Leave the published residual at **+2** (pure-meta 93 vs Exact 91) and do not "
            "hold or rewrite the submission package. This short, Exact-oracle-free test "
            "of the neighbourhood recommended in `fjsp-agv-j08-pathmap-gap-v1.md` did not "
            "hit 91. Table II stays frozen. PDF **no**. Further path-map or plain-budget "
            "J08 campaigns are not justified by this miss."
        )

    payload = {
        "generated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
        "script": "scripts/fjsp_agv_j08_joint_corridor_v1.py",
        "start_chrom": str(START_CHROM.relative_to(ROOT)),
        "start_cmax_verified": start_decoded,
        "exact_oracle": False,
        "cp_chrom_loaded": False,
        "decode_cap": DECODE_CAP,
        "tau": tau,
        "cum_at_tau": cum,
        "cum_at": {str(k): v for k, v in cum_at.items() if k <= 93},
        "cum_table": cum_table,
        "n_total": {str(k): v for k, v in hist_res["n_total"].items()},
        "best_lb": {str(k): v for k, v in hist_res["best_lb"].items()},
        "hist": hist_res["hist"],
        "hist_wall_s": hist_res["wall_s"],
        "collect_wall_s": col_res["wall_s"],
        "n_collected": len(collected),
        "screen": screen_stats,
        "n_polished": n_pol,
        "first_pass_best": first_best,
        "first_pass_mean": first_mean,
        "first_pass_hits": first_hits,
        "n_extra_maps": len(extra_pool),
        "n_extra_traj": len(extra_traj),
        "best": search_best,
        "mean_polished": mean,
        "hits_91": hits,
        "reached_91": reached,
        "pdf_rebuilt": False,  # flipped later by the caller if 91 and PDFs are actually rebuilt
        "recommendation": rec,
        "headline": headline,
        "wall_s": wall,
        "polish_wall_s": polish_wall,
        "best_chrom_path": str(OUT_BEST.relative_to(ROOT)),
        "best_chrom": best_chrom,
        "top_rows": [
            {
                "k": r.get("k"),
                "jobs": r.get("jobs"),
                "lb": r.get("lb"),
                "c_screen": r.get("c_screen"),
                "c_polished": r.get("c_polished"),
                "c_greedy": r.get("c_greedy"),
                "c_native93": r.get("c_native93"),
                "hit91": r.get("hit91"),
            }
            for r in (merged or [])[:20]
        ],
        "note": (
            "Table II not rewritten. PDF only if reached_91 after a 5-page fold. "
            "No EasyChair, no PR#1, no Mk01, no path-map/plain LNS budget, no Deroussi Exact."
        ),
    }
    # subset stats are large (full hists); keep compact
    payload["subset_best_lb"] = [
        {"k": s["k"], "subset": s["subset"], "best_lb": s["best_lb"], "n_maps": s["n_maps"]}
        for s in hist_res["subset_stats"]
    ]
    OUT_JSON.write_text(json.dumps(payload, indent=2))
    write_md(payload)
    print("WROTE", OUT_JSON, OUT_MD, "best", search_best, "reached91", reached, f"wall={wall:.1f}s", flush=True)
    return payload


if __name__ == "__main__":
    main()
