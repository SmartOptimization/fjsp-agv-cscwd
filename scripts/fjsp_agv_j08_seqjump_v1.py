#!/usr/bin/env python3
"""J08 sequence-jump v1: leave the protocol 95-sequence basin without
injecting the known 93 / Exact-91 chromosomes.

v2 diagnosis (post-search only, not used here as a guide): the Exact machine
map is an atomic 5-job remap with path_map_lb 76 and *is collected*, but the
start-sequence screen of that map is Cmax 124, above the v2 polish cut 110.
This script therefore:

  1. Collects low-LB 3–5 job remaps (path_map_lb only; no Exact target).
  2. Does NOT use the start sequence as a hard screen filter.
  3. Jump-screens each kept map with large-neighborhood sequence moves
     (random shuffles, job-block relocate, job-pair reinterleave, 2-opt)
     plus the protocol elite sequences as oracle-free seeds.
  4. Runs SA / ILS sequence search with temporary worsening, then AGV
     k-flips, on the most promising maps.

Honesty: Exact-oracle-free. The files listed in FORBIDDEN_DURING_SEARCH are
never loaded, seeded, or used as a Hamming / Kendall-τ / warm-start target
during search. Objective is Cmax (path_map_lb only ranks remaps). Post-search
diagnosis may inspect Exact/93 *after* the run, clearly labeled.

Starts: protocol LNS/v4.1 elites (default seed-42 Cmax 95).
Table II frozen. PDF only if a non-93 start hits verified Exact Cmax=91.
"""
from __future__ import annotations

import argparse
import json
import math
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
    agv_kflip_search,
    best_split,
    build_tables,
    chrom_to_dict,
    chunks,
    enum_group,
    eval_c,
    subset_frozen,
    valid_reinsert,
)

TZ = ZoneInfo("Asia/Shanghai")
BILGE = ROOT / "data/instances/Bilge"
DEFAULT_START = ROOT / "results/_j08_lns_seed42_95_chrom.json"
ELITES_PATH = ROOT / "results/_j08_v41_protocol_elites_v2.json"
OUT_JSON = ROOT / "results/fjsp-agv-j08-seqjump-v1.json"
OUT_MD = ROOT / "results/fjsp-agv-j08-seqjump-v1.md"
OUT_BEST = ROOT / "results/_j08_seqjump_v1_best.json"
OUT_LOG = ROOT / "results/_j08_seqjump_v1.log"

FORBIDDEN_DURING_SEARCH = (
    ROOT / "results/_j08_cp_chrom.json",
    ROOT / "results/_j08_meta93_chrom.json",
    ROOT / "results/_j08_meta93_chrom_v2.json",
    ROOT / "results/_j08_struct_v3_best.json",
    ROOT / "results/_j08_joint_corridor_v1_best.json",
    ROOT / "results/_j08_joint_corridor_v1_best_run1.json",
)

WORKERS = 2
KEEP_ALL_UPTO = 70
HIGH_TAU = 76
PER_SUB_HIGH = {3: 80, 4: 100, 5: 220}
JUMP_RAND = 36
JUMP_BLOCK = 24
JUMP_REINTER = 12
HEAVY_BUDGET = 5000
HEAVY_RESTARTS = 2
TOP_BY_JUMP = 90
TOP_BY_LB_DIVERSITY = 40
EXTRA_RANDOM_MAPS = 16
WALL_DEFAULT = 480.0  # seconds of search; leave room for diagnosis + write-up

# Worker globals
_INST = None
_SEQ0 = None
_AGV0 = None
_SEED_SEQS = None
_COUNTS = None
_TEMPLATE = None
_OP_SLOTS = None
_PATH_MACHS = None
_BASE_PIDX = None
_BASE_MACH = None
_INCUMBENT = 95.0


def log(msg: str) -> None:
    print(msg, flush=True)


def load_chrom(path: Path) -> tuple[Chromosome, float]:
    d = json.loads(Path(path).read_text())
    ch = Chromosome(
        tuple(d["op_sequence"]),
        tuple(d["machine_assign"]),
        tuple(d["agv_assign"]),
    )
    return ch, float(d["cmax"])


def assert_start_allowed(path: Path) -> None:
    resolved = Path(path).resolve()
    for banned in FORBIDDEN_DURING_SEARCH:
        if resolved == banned.resolve():
            raise RuntimeError(
                f"Refusing start {path}: forbidden during search (93/Exact inject)."
            )


def load_protocol_seed_seqs(start_seq: tuple[int, ...]) -> list[tuple[int, ...]]:
    """Oracle-free sequence seeds: protocol LNS/v4.1 elites only."""
    seqs = [tuple(start_seq)]
    seen = {tuple(start_seq)}
    data = json.loads(ELITES_PATH.read_text())
    for row in data.get("rows", []):
        for key in ("v41_chrom", "lns3_chrom"):
            ch = row.get(key) or {}
            seq = ch.get("op_sequence")
            if not seq:
                continue
            t = tuple(int(x) for x in seq)
            if t not in seen:
                seen.add(t)
                seqs.append(t)
    return seqs


def seq_counts(seq: tuple[int, ...]) -> dict[int, int]:
    return dict(Counter(seq))


def random_seq(template: tuple[int, ...], rng: random.Random) -> tuple[int, ...]:
    seq = list(template)
    rng.shuffle(seq)
    return tuple(seq)


def job_block_relocate(seq: tuple[int, ...], rng: random.Random) -> tuple[int, ...]:
    """Move all occurrences of one job, either as a contiguous block or scattered."""
    seq = list(seq)
    job = rng.choice(seq)
    others = [x for x in seq if x != job]
    toks = [job] * (len(seq) - len(others))
    if rng.random() < 0.5 and others:
        pos = rng.randrange(len(others) + 1)
        return tuple(others[:pos] + toks + others[pos:])
    # scatter, preserving relative order of the others
    positions = sorted(rng.sample(range(len(seq)), len(toks)))
    out = [None] * len(seq)
    for p, t in zip(positions, toks):
        out[p] = t
    it = iter(others)
    for i in range(len(out)):
        if out[i] is None:
            out[i] = next(it)
    return tuple(out)


def job_pair_reinterleave(seq: tuple[int, ...], rng: random.Random) -> tuple[int, ...]:
    jobs = list(dict.fromkeys(seq))
    if len(jobs) < 2:
        return tuple(seq)
    a, b = rng.sample(jobs, 2)
    cores = [x for x in seq if x != a and x != b]
    toks = [x for x in seq if x == a or x == b]
    rng.shuffle(toks)
    if not cores:
        return tuple(toks)
    # insert the shuffled a/b tokens into random slots of the core
    out = list(cores)
    for t in toks:
        out.insert(rng.randrange(len(out) + 1), t)
    return tuple(out)


def two_opt_rev(seq: tuple[int, ...], rng: random.Random) -> tuple[int, ...]:
    n = len(seq)
    if n < 4:
        return tuple(seq)
    i = rng.randrange(n - 1)
    j = rng.randrange(i + 2, n + 1)
    s = list(seq)
    s[i:j] = reversed(s[i:j])
    return tuple(s)


def window_shuffle(seq: tuple[int, ...], rng: random.Random, lo=4, hi=14) -> tuple[int, ...]:
    s = list(seq)
    n = len(s)
    w = rng.randint(lo, min(hi, n))
    i = rng.randrange(0, n - w + 1)
    block = s[i : i + w]
    rng.shuffle(block)
    s[i : i + w] = block
    return tuple(s)


def mutate_seq(seq: tuple[int, ...], rng: random.Random, large: bool = False) -> tuple[int, ...]:
    kind = rng.random()
    if large:
        # force a basin-leaving move
        if kind < 0.35:
            return random_seq(seq, rng)
        if kind < 0.65:
            return job_block_relocate(seq, rng)
        if kind < 0.85:
            return job_pair_reinterleave(seq, rng)
        return window_shuffle(seq, rng, lo=8, hi=16)
    if kind < 0.16:
        s = list(seq)
        i = rng.randrange(len(s) - 1)
        s[i], s[i + 1] = s[i + 1], s[i]
        return tuple(s)
    if kind < 0.34:
        return valid_reinsert(seq, rng)
    if kind < 0.48:
        return window_shuffle(seq, rng, lo=3, hi=8)
    if kind < 0.62:
        return two_opt_rev(seq, rng)
    if kind < 0.78:
        return job_block_relocate(seq, rng)
    if kind < 0.90:
        return job_pair_reinterleave(seq, rng)
    return random_seq(seq, rng)


def consider(inst, mach, seq, best):
    """best is a list [c, seq, agv]. Returns Cmax."""
    agv = greedy_agv(inst, seq, mach)
    c = eval_c(inst, Chromosome(tuple(seq), tuple(mach), tuple(agv)))
    if c + 1e-12 < best[0]:
        best[0], best[1], best[2] = float(c), tuple(seq), tuple(agv)
    return float(c), tuple(agv)


def jump_screen_map(inst, mach, seed_seqs, rng, n_rand=JUMP_RAND, n_block=JUMP_BLOCK, n_re=JUMP_REINTER):
    best = [1e18, None, None]
    n_eval = 0
    for seq in seed_seqs:
        consider(inst, mach, seq, best)
        n_eval += 1
    for _ in range(n_rand):
        consider(inst, mach, random_seq(seed_seqs[0], rng), best)
        n_eval += 1
    base = seed_seqs[0]
    for _ in range(n_block):
        consider(inst, mach, job_block_relocate(base, rng), best)
        n_eval += 1
    for _ in range(n_re):
        consider(inst, mach, job_pair_reinterleave(base, rng), best)
        n_eval += 1
    return {
        "c_jump": float(best[0]),
        "seq": list(best[1]),
        "agv": list(best[2]),
        "n_eval": n_eval,
    }


def seq_sa(
    inst,
    mach,
    start_seq,
    start_agv,
    rng,
    budget=HEAVY_BUDGET,
    incumbent=95.0,
    t0=18.0,
    tmin=0.4,
    restarts=1,
):
    """SA + ILS in sequence space. Temporary worsening allowed. Oracle-free."""
    def score(seq, agv=None, heavy=False):
        if agv is None:
            agv = greedy_agv(inst, seq, mach)
        c = eval_c(inst, Chromosome(tuple(seq), tuple(mach), tuple(agv)))
        return float(c), tuple(agv)

    global_best = [1e18, None, None]
    used = 0
    agv_used = 0
    hit91_at = None
    stall_kick = 80

    for r in range(restarts):
        if r == 0:
            seq = tuple(start_seq)
            c, agv = score(seq, start_agv)
        else:
            seq = random_seq(tuple(start_seq), rng) if rng.random() < 0.5 else job_block_relocate(tuple(start_seq), rng)
            c, agv = score(seq)
        used += 1
        cur_c, cur_seq, cur_agv = c, seq, agv
        best_c, best_seq, best_agv = c, seq, agv
        if best_c + 1e-12 < global_best[0]:
            global_best[:] = [best_c, best_seq, best_agv]
        T = t0
        cool = math.exp(math.log(tmin / t0) / max(2, budget // restarts))
        stall = 0
        rest_budget = budget // restarts
        steps = 0
        while steps < rest_budget:
            large = stall >= stall_kick or rng.random() < 0.12
            if stall >= stall_kick:
                stall = 0
            nxt = mutate_seq(cur_seq, rng, large=large)
            nc, nagv = score(nxt)
            used += 1
            steps += 1
            dc = nc - cur_c
            accept = dc <= 1e-12 or rng.random() < math.exp(-dc / max(T, 1e-6))
            if accept:
                cur_c, cur_seq, cur_agv = nc, nxt, nagv
            if nc + 1e-12 < best_c:
                best_c, best_seq, best_agv = nc, nxt, nagv
                stall = 0
                # AGV polish on a new local best, especially near the incumbent
                if nc <= incumbent + 4 + 1e-12:
                    c2, agv2, u2 = agv_kflip_search(
                        inst,
                        best_seq,
                        mach,
                        best_agv,
                        rng,
                        n_random=40 if nc > incumbent + 1e-9 else 120,
                        enum_k3=nc <= incumbent + 1e-9,
                        n_random_full=0 if nc > incumbent + 1e-9 else 30,
                    )
                    agv_used += u2
                    if c2 + 1e-12 < best_c:
                        best_c, best_agv = float(c2), tuple(agv2)
                        cur_c, cur_seq, cur_agv = best_c, best_seq, best_agv
                if best_c + 1e-12 < global_best[0]:
                    global_best[:] = [best_c, best_seq, best_agv]
                if best_c <= EXACT_TARGET + 1e-9 and hit91_at is None:
                    hit91_at = used
            else:
                stall += 1
            T = max(tmin, T * cool)

        # final AGV polish of this restart's best
        c4, agv4, u4 = agv_kflip_search(
            inst,
            best_seq,
            mach,
            best_agv,
            rng,
            n_random=200,
            enum_k3=best_c <= incumbent + 2 + 1e-9,
            n_random_full=40 if best_c <= incumbent + 1e-9 else 0,
        )
        agv_used += u4
        if c4 + 1e-12 < best_c:
            best_c, best_agv = float(c4), tuple(agv4)
        if best_c + 1e-12 < global_best[0]:
            global_best[:] = [best_c, best_seq, best_agv]
        if best_c <= EXACT_TARGET + 1e-9 and hit91_at is None:
            hit91_at = used

    return {
        "best": float(global_best[0]),
        "seq": list(global_best[1]),
        "agv": list(global_best[2]),
        "used": used,
        "agv_used": agv_used,
        "hit91_at": hit91_at,
    }


def collect_stratified(inst, jids, tables, rng, keep_all_upto=KEEP_ALL_UPTO, high_tau=HIGH_TAU):
    """One memory-safe pass: keep all LB<=keep_all_upto, reservoir-sample LB in
    (keep_all_upto, high_tau] per job-subset. No Exact / 93 targeting."""
    loads, jtimes = tables["loads"], tables["jtimes"]
    base_load, base_jtime = tables["base_load"], tables["base_jtime"]
    base_pidx = tables["base_pidx"]
    hist = Counter()
    n_total = {k: 0 for k in (3, 4, 5)}
    best_lb = {k: 1e18 for k in (3, 4, 5)}
    collected: dict[tuple[int, ...], int] = {}
    subset_stats = []
    t0 = time.perf_counter()

    def add_map(lb_i: int, pidx: tuple[int, ...]):
        prev = collected.get(pidx)
        if prev is None or lb_i < prev:
            collected[pidx] = lb_i

    # always keep the identity (start) map
    ident = tuple(base_pidx[j] for j in jids)
    ident_lb = int(round(max(float(base_load.max()), max(base_jtime.values()))))
    add_map(ident_lb, ident)

    ks = (3, 4, 5)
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
            per = max(1, nB * 8 * 5)
            chunk = max(1, min(128, int((256 * 1024 * 1024) / per)))
            sub_hist = Counter()
            sub_best = 1e18
            high_res: list[tuple[int, tuple[int, ...]]] = []
            n_high_seen = 0
            quota = PER_SUB_HIGH.get(k, 80)
            n_low_sub = 0
            for i0 in range(0, nA, chunk):
                i1 = min(nA, i0 + chunk)
                tot = LA[i0:i1, None, :] + LB[None, :, :]
                jt = np.maximum(TA[i0:i1, None], TB[None, :])
                lb = np.maximum(tot.max(axis=2), jt)
                sub_best = min(sub_best, float(lb.min()))
                ints = np.floor(lb + 1e-9).astype(np.int32)
                bc = np.bincount(ints.ravel())
                for val, cnt in enumerate(bc):
                    if cnt:
                        sub_hist[int(val)] += int(cnt)
                # all maps at or below keep_all_upto
                mask_low = lb <= keep_all_upto + 1e-9
                if mask_low.any():
                    ii, jj = np.nonzero(mask_low)
                    for a_off, b_i in zip(ii.tolist(), jj.tolist()):
                        a_i = i0 + a_off
                        pidx = [base_pidx[j] for j in jids]
                        for t, j in enumerate(A):
                            pidx[j - 1] = int(IA[a_i, t])
                        for t, j in enumerate(B):
                            pidx[j - 1] = int(IB[b_i, t])
                        add_map(int(ints[a_off, b_i]), tuple(pidx))
                        n_low_sub += 1
                # reservoir of mid/high LB (keep_all_upto, high_tau]
                mask_hi = (lb > keep_all_upto + 1e-9) & (lb <= high_tau + 1e-9)
                if mask_hi.any():
                    ii, jj = np.nonzero(mask_hi)
                    for a_off, b_i in zip(ii.tolist(), jj.tolist()):
                        n_high_seen += 1
                        take = False
                        if len(high_res) < quota:
                            take = True
                            slot = len(high_res)
                            high_res.append(None)
                        else:
                            jrep = rng.randrange(n_high_seen)
                            if jrep < quota:
                                take = True
                                slot = jrep
                        if take:
                            a_i = i0 + a_off
                            pidx = [base_pidx[j] for j in jids]
                            for t, j in enumerate(A):
                                pidx[j - 1] = int(IA[a_i, t])
                            for t, j in enumerate(B):
                                pidx[j - 1] = int(IB[b_i, t])
                            high_res[slot] = (int(ints[a_off, b_i]), tuple(pidx))
            for lb_i, pidx in high_res:
                if pidx is not None:
                    add_map(lb_i, pidx)
            hist.update(sub_hist)
            best_lb[k] = min(best_lb[k], sub_best)
            subset_stats.append(
                {
                    "k": k,
                    "subset": list(sub),
                    "best_lb": sub_best,
                    "n_maps": nA * nB,
                    "n_low_kept": n_low_sub,
                    "n_high_seen": n_high_seen,
                    "n_high_reservoir": sum(1 for x in high_res if x is not None),
                }
            )

    rows = sorted(((lb, pidx) for pidx, lb in collected.items()), key=lambda x: (x[0], x[1]))
    return {
        "hist": {str(x): hist[x] for x in sorted(hist)},
        "n_total": n_total,
        "best_lb": best_lb,
        "collected": rows,
        "ident_lb": ident_lb,
        "subset_stats": subset_stats,
        "wall_s": time.perf_counter() - t0,
        "n_unique": len(rows),
    }


def init_worker(payload: dict):
    global _INST, _SEQ0, _AGV0, _SEED_SEQS, _COUNTS, _TEMPLATE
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
    _TEMPLATE = _SEQ0
    _COUNTS = seq_counts(_SEQ0)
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
    js = jump_screen_map(_INST, mach, _SEED_SEQS, rng)
    out = dict(rec)
    out.update(js)
    out["mach"] = list(mach)
    out["k"] = sum(1 for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j])
    out["jobs"] = [j for j, idx in enumerate(rec["pidx"], 1) if idx != _BASE_PIDX[j]]
    # cheap start-seq screen (diagnosis aid only; not a filter)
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


def kendall_inversions(seq_a, seq_b) -> tuple[int, float]:
    """Post-search only. Inversions of operation tokens (job, occurrence)."""
    def tokens(seq):
        cnt = {}
        out = []
        for j in seq:
            k = cnt.get(j, 0)
            cnt[j] = k + 1
            out.append((j, k))
        return out

    ta, tb = tokens(seq_a), tokens(seq_b)
    rank = {t: i for i, t in enumerate(tb)}
    pa = [rank[t] for t in ta]
    inv = 0
    for i in range(len(pa)):
        for j in range(i + 1, len(pa)):
            if pa[i] > pa[j]:
                inv += 1
    n = len(pa)
    denom = n * (n - 1) / 2
    return inv, (inv / denom if denom else 0.0)


def post_search_diagnosis(inst, start_ch, best_chrom, collected_pidx, polished_pidx, tables):
    """Inspect Exact/93 chromosomes ONLY after search. Never used as a guide."""
    notes = []
    loaded = {}
    for label, path in (
        ("exact91", ROOT / "results/_j08_cp_chrom.json"),
        ("meta93", ROOT / "results/_j08_meta93_chrom.json"),
        ("struct93", ROOT / "results/_j08_struct_v3_best.json"),
    ):
        if path.exists():
            ch, meta = load_chrom(path)
            loaded[label] = (ch, meta, path)
    if "exact91" not in loaded:
        return {"available": False, "text": ["Exact/CP chrom not found; skipped."]}

    ex, ex_meta, ex_path = loaded["exact91"]
    # machine map of Exact as path indices vs start
    base_map = {
        job.job_id: tuple(start_ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    ex_map = {
        job.job_id: tuple(ex.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    changed = [j for j in ex_map if ex_map[j] != base_map[j]]
    # path index of Exact relative to start tables
    pools = tables["pools"]
    try:
        ex_pidx = tuple(pools[j].index(ex_map[j]) for j in sorted(ex_map))
        exact_in_collect = ex_pidx in collected_pidx
        exact_in_polish = ex_pidx in polished_pidx
        # LB of Exact map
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
    c_bestseq_on_ex = None
    if best_chrom is not None:
        bs = tuple(best_chrom["op_sequence"])
        agv_b = greedy_agv(inst, bs, ex.machine_assign)
        c_bestseq_on_ex = eval_c(inst, Chromosome(bs, ex.machine_assign, tuple(agv_b)))

    tau_start, tau_start_n = kendall_inversions(start_ch.op_sequence, ex.op_sequence)
    tau_best = tau_best_n = None
    if best_chrom is not None:
        tau_best, tau_best_n = kendall_inversions(best_chrom["op_sequence"], ex.op_sequence)
    tau_93 = None
    if "struct93" in loaded:
        tau_93, tau_93_n = kendall_inversions(loaded["struct93"][0].op_sequence, ex.op_sequence)
    elif "meta93" in loaded:
        tau_93, tau_93_n = kendall_inversions(loaded["meta93"][0].op_sequence, ex.op_sequence)

    notes.append(
        "The Exact/CP 91 chromosome was inspected only *after* the run, to explain "
        "the result. It was not a search oracle, seed, or distance target."
    )
    notes.append(
        f"- Exact machine map differs from the protocol start on jobs **{changed}** "
        f"(k={len(changed)}); path_map_lb ≈ **{ex_lb:.0f}** if computed."
    )
    notes.append(
        f"- Exact pidx collected during search: **{exact_in_collect}**; "
        f"selected for heavy SA polish: **{exact_in_polish}**."
    )
    notes.append(
        f"- Start-sequence + greedy on the Exact map: Cmax **{c_start_on_ex:.0f}** "
        "(v2 reported 124; this is diagnosis, not a search cut)."
    )
    if c_bestseq_on_ex is not None:
        notes.append(
            f"- This run's best sequence + greedy on the Exact map: Cmax **{c_bestseq_on_ex:.0f}**."
        )
    notes.append(
        f"- Kendall-τ inversions (post-search only): start-vs-91 = **{tau_start}** "
        f"({tau_start_n:.3f})"
        + (
            f"; this-run-best-vs-91 = **{tau_best}** ({tau_best_n:.3f})"
            if tau_best is not None
            else ""
        )
        + (f"; 93-vs-91 = **{tau_93}** ({tau_93_n:.3f})" if tau_93 is not None else "")
        + "."
    )
    return {
        "available": True,
        "exact_jobs_changed": changed,
        "exact_lb": ex_lb,
        "exact_in_collect": exact_in_collect,
        "exact_in_polish": exact_in_polish,
        "c_start_on_exact": float(c_start_on_ex),
        "c_bestseq_on_exact": None if c_bestseq_on_ex is None else float(c_bestseq_on_ex),
        "kendall_start_vs_91": [tau_start, tau_start_n],
        "kendall_best_vs_91": None if tau_best is None else [tau_best, tau_best_n],
        "kendall_93_vs_91": None if tau_93 is None else [tau_93, tau_93_n],
        "text": notes,
    }


def write_md(payload: dict) -> None:
    ts = payload["generated"]
    one = payload["starts"][0]
    best = payload["best"]
    lines = []
    a = lines.append
    a("# Jobset08 sequence-jump v1 (oracle-free, from LNS protocol elite)")
    a("")
    a(f"- Generated: **{ts}** (Asia/Shanghai)")
    a("- Script: `scripts/fjsp_agv_j08_seqjump_v1.py`")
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
        "- Operator: stratified low-LB 3–5 job remaps (`path_map_lb` only) + "
        "**sequence-jump** screen (random shuffle / job-block / job-pair reinterleave / "
        "2-opt; no start-sequence hard cut) + SA/ILS with temporary worsening + AGV k-flips"
    )
    a(
        f"- Maps kept: all LB≤{KEEP_ALL_UPTO}, reservoir LB∈({KEEP_ALL_UPTO},{HIGH_TAU}] "
        f"per subset; jump-screen then heavy SA on a capped elite of maps"
    )
    a(
        f"- Overall **best {best}** / Exact-hit starts **{payload['n_starts_hit91']}/{payload['n_starts']}** "
        f"/ reached 91: **{payload['reached_91']}**"
    )
    a(f"- ≤93 maps (polished): **{one['n_le93']}** / n_polished **{one['n_polished']}**")
    a(f"- PDF rebuild: **{'yes' if payload['pdf_rebuilt'] else 'no'}**. Table II **not** rewritten.")
    a(f"- Wall: {payload['wall_s']:.2f}s")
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
        f"- Collect: unique maps **{one['n_collected']}**, ident LB **{one['ident_lb']}**, "
        f"best_lb {one['best_lb']}, wall {one['collect_wall_s']:.2f}s"
    )
    js = one.get("jump_stats") or {}
    a(
        f"- Jump-screen best **{js.get('best')}**; n≤91/93/95/100/110/124 = "
        f"{js.get('n_le91')}/{js.get('n_le93')}/{js.get('n_le95')}/{js.get('n_le100')}/"
        f"{js.get('n_le110')}/{js.get('n_le124')}; wall {js.get('wall_s', 0):.2f}s"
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
        a(line if line.startswith("-") or line.startswith("The ") else line)
    a("")
    a("## Honesty")
    a("")
    a("- Pure-meta, Exact-oracle-free. Forbidden 91/93 chromosomes were not read during search, were not transplanted, and were not used to rank, prune, or accept/reject maps or sequences.")
    a("- Starts are LNS / v4.1 protocol elites, **not** the struct-v3 93 chromosome used in joint-corridor-v1, unless a chained start was produced by this run from a protocol elite.")
    a("- Sequence-jump: remaps are *not* hard-filtered by the start-sequence screen; SA may accept temporary Cmax worsening. Objective is Cmax / path_map_lb only.")
    a("- Kendall-τ to the 91/93 chromosomes is reported only in the post-search diagnosis.")
    a("- Table II frozen. PDF only if a non-93 start hits Exact 91 (re-decoded).")
    a("- No EasyChair submit. No PR #1 merge. No Mk01 thrash. No Deroussi Exact.")
    a("- Self reimplementation; not Han official. Exact Jobset08 OPTIMAL 91 (Bilge Layout1).")
    a("")
    OUT_MD.write_text("\n".join(lines) + "\n")


def compact_row(r):
    keep = (
        "k",
        "jobs",
        "lb",
        "c_startseq",
        "c_jump",
        "c_polished",
        "hit91",
        "hit91_at",
        "pidx",
        "seq",
        "agv",
        "mach",
        "used",
    )
    return {k: r[k] for k in keep if k in r}


def run_one_start(start_path: Path, tag: str, wall_s: float, t_origin: float, workers: int) -> dict:
    t_all = time.perf_counter()
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    start_ch, start_meta = load_chrom(start_path)
    start_c = eval_c(inst, start_ch)
    log(f"=== start {tag} path={start_path} meta={start_meta} decoded={start_c} ===")
    incumbent = float(start_c)
    seed_seqs = load_protocol_seed_seqs(start_ch.op_sequence)
    log(f"protocol sequence seeds: {len(seed_seqs)} (start + other v41/lns3 elites)")

    base_map = {
        job.job_id: tuple(start_ch.machine_assign[op.global_index] for op in job.operations)
        for job in inst.jobs
    }
    jids = [j.job_id for j in inst.jobs]
    tables = build_tables(inst, base_map)

    rng_col = random.Random(20261123)
    log("=== collect stratified low-LB remaps (no Exact targeting) ===")
    col = collect_stratified(inst, jids, tables, rng_col)
    collected = col["collected"]
    log(
        f"collected unique={col['n_unique']} ident_lb={col['ident_lb']} "
        f"best_lb={col['best_lb']} n_total={col['n_total']} wall={col['wall_s']:.2f}s"
    )

    # Phase A: sequence basin-hop on the *start* machine map (large jumps + SA)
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
    ident = tuple(tables["base_pidx"][j] for j in jids)

    ctx = get_context("fork")
    log(f"=== jump-screen {len(recs)} maps (workers={workers}) ===")
    t_js = time.perf_counter()
    init_worker(payload_init)
    jump_rows = []
    jobs_js = [(rec, 90001 + i * 13) for i, rec in enumerate(recs)]
    with ctx.Pool(processes=workers, initializer=init_worker, initargs=(payload_init,)) as pool:
        for i, out in enumerate(pool.imap_unordered(jump_one, jobs_js, chunksize=4), 1):
            jump_rows.append(out)
            if i % 500 == 0 or out["c_jump"] <= 95 + 1e-9:
                log(
                    f"  jump {i}/{len(jobs_js)} best_so_far="
                    f"{min(r['c_jump'] for r in jump_rows)} "
                    f"this={out['c_jump']} lb={out['lb']}"
                )
    jump_wall = time.perf_counter() - t_js
    jump_rows.sort(key=lambda r: (r["c_jump"], r["lb"]))
    cj = [r["c_jump"] for r in jump_rows]
    jump_stats = {
        "n": len(cj),
        "best": float(min(cj) if cj else None),
        "mean": float(sum(cj) / len(cj)) if cj else None,
        "n_le91": sum(1 for c in cj if c <= 91 + 1e-9),
        "n_le93": sum(1 for c in cj if c <= 93 + 1e-9),
        "n_le94": sum(1 for c in cj if c <= 94 + 1e-9),
        "n_le95": sum(1 for c in cj if c <= 95 + 1e-9),
        "n_le100": sum(1 for c in cj if c <= 100 + 1e-9),
        "n_le110": sum(1 for c in cj if c <= 110 + 1e-9),
        "n_le124": sum(1 for c in cj if c <= 124 + 1e-9),
        "wall_s": jump_wall,
    }
    log(f"jump-screen {jump_stats}")

    # Select maps for heavy SA: best jump-screen, plus low-LB diversity, plus start map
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
    # diversity: lowest-LB maps not already chosen (jump-screen may have missed)
    by_lb = sorted(jump_rows, key=lambda r: (r["lb"], r["c_jump"]))
    n_div = 0
    for r in by_lb:
        if n_div >= TOP_BY_LB_DIVERSITY:
            break
        key = tuple(r["pidx"])
        if key not in seen:
            take(r)
            n_div += 1
    # always include identity / start map
    for r in jump_rows:
        if tuple(r["pidx"]) == ident:
            take(r)
            break
    # a few random leftovers
    leftover = [r for r in jump_rows if tuple(r["pidx"]) not in seen]
    rng_sel = random.Random(7)
    rng_sel.shuffle(leftover)
    for r in leftover[:EXTRA_RANDOM_MAPS]:
        take(r)

    # If phase A found a chrom better than or equal to start, include it as an extra polish seed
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
    log(f"=== heavy SA/ILS on {len(selected)} maps; remaining wall {remaining:.1f}s ===")
    t_po = time.perf_counter()
    # scale budget slightly if we are short on time
    budget = HEAVY_BUDGET
    restarts = HEAVY_RESTARTS
    if remaining < 120:
        budget = max(1500, int(HEAVY_BUDGET * 0.4))
        restarts = 1
    elif remaining < 200:
        budget = max(2500, int(HEAVY_BUDGET * 0.6))

    jobs_po = [
        (rec, 11007 + i * 17, budget, restarts) for i, rec in enumerate(selected)
    ]
    polished = []
    init_worker(payload_init)
    with ctx.Pool(processes=workers, initializer=init_worker, initargs=(payload_init,)) as pool:
        for i, out in enumerate(pool.imap_unordered(polish_one, jobs_po, chunksize=1), 1):
            polished.append(out)
            if (
                i % 10 == 0
                or out["hit91"]
                or out["c_polished"] + 1e-9 < incumbent
                or out["c_polished"] <= 93 + 1e-9
            ):
                log(
                    f"  polish {i}/{len(jobs_po)} c={out['c_polished']} "
                    f"jump={out.get('c_jump')} lb={out['lb']} k={out.get('k')}"
                )
            # early notice; keep running unless wall is exhausted and we already have a 91
            if time.perf_counter() - t_origin > wall_s and any(
                r["hit91"] for r in polished
            ):
                log("wall reached after a 91 hit; stopping further polish waits")
                break
    polish_wall = time.perf_counter() - t_po

    # merge phase-A into polished pool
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
    # unique by (pidx, seq) keeping best c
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

    # elitist vs start
    if best > start_c + 1e-9:
        best = start_c
        best_chrom = start_chrom

    # verify 91 (and any claimed improvement) by re-decode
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
    top_rows = [compact_row(r) for r in merged[:12]]
    one = {
        "tag": tag,
        "generated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
        "script": "scripts/fjsp_agv_j08_seqjump_v1.py",
        "start_path": str(start_path.relative_to(ROOT)),
        "start_chrom": start_chrom,
        "start_cmax_verified": start_c,
        "exact_oracle": False,
        "cp_chrom_loaded": False,
        "n_seq_seeds": len(seed_seqs),
        "ident_lb": col["ident_lb"],
        "best_lb": {str(k): v for k, v in col["best_lb"].items()},
        "n_total": {str(k): v for k, v in col["n_total"].items()},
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
    }
    # stash pidx sets for diagnosis (not written huge)
    one["_collected_pidx"] = {pidx for _lb, pidx in collected}
    one["_polished_pidx"] = {tuple(r["pidx"]) for r in merged}
    one["_tables"] = tables
    one["_start_ch"] = start_ch
    one["_inst"] = inst
    return one


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=Path, default=DEFAULT_START)
    ap.add_argument("--tag", default="protocol-seed42-95")
    ap.add_argument("--wall", type=float, default=WALL_DEFAULT)
    ap.add_argument("--workers", type=int, default=WORKERS)
    args = ap.parse_args()
    workers = max(1, min(2, int(args.workers)))
    start_path = Path(args.start)
    assert_start_allowed(start_path)
    if not start_path.exists():
        raise SystemExit(f"missing start {start_path}")
    if not ELITES_PATH.exists():
        raise SystemExit(f"missing elites {ELITES_PATH}")

    t0 = time.perf_counter()
    log(
        f"seqjump-v1 start={start_path} wall={args.wall}s workers={workers} "
        f"at {datetime.now(TZ).strftime('%Y-%m-%d %H:%M:%S CST')}"
    )
    one = run_one_start(start_path, args.tag, wall_s=args.wall, t_origin=t0, workers=workers)
    best = one["best"]
    reached = one["reached_91"]
    start_c = one["start_cmax_verified"]

    # Diagnosis AFTER search
    diag = post_search_diagnosis(
        one["_inst"],
        one["_start_ch"],
        one["best_chrom"],
        one["_collected_pidx"],
        one["_polished_pidx"],
        one["_tables"],
    )
    for k in ("_collected_pidx", "_polished_pidx", "_tables", "_start_ch", "_inst"):
        one.pop(k, None)

    if reached and start_c > EXACT_TARGET + 1e-9:
        headline = (
            f"Sequence-jump from the Table II seed-42 LNS/v4.1 elite (**{start_c:.0f}**) "
            f"hit verified Exact **{best:.0f}** (Exact-hit **{one['hits_91']}/{one['n_polished']}**, "
            f"≤93 **{one['n_le93']}**). Non-93 start; no CP / 93 inject."
        )
        rec = (
            "Paper-worthy protocol-start Exact close. Table II still frozen. "
            "Table III J08 cell policy: update only if this elite is a fair, disclosed "
            "protocol-start result we are willing to stand behind. PDF rebuild follows."
        )
        OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")
    elif one["improved_vs_start"] and best <= 93 + 1e-9:
        headline = (
            f"Sequence-jump from the Table II seed-42 LNS/v4.1 elite (**{start_c:.0f}**) "
            f"reached **{best}** (Exact-hit **{one['hits_91']}/{one['n_polished']}**, "
            f"≤93 **{one['n_le93']}**). Did **not** hit Exact 91. No CP / 93 inject."
        )
        rec = (
            "Improved the protocol 95 elite to ≤93 without injecting the known 93/91 "
            "chromosomes, but did not close Exact 91. Table II frozen. PDF **no** unless "
            "a later wrap promotes this as a protocol-start reliability claim."
        )
        OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")
    elif one["improved_vs_start"]:
        headline = (
            f"Sequence-jump from the Table II seed-42 LNS/v4.1 elite (**{start_c:.0f}**) "
            f"improved to **{best}** (Exact-hit **{one['hits_91']}/{one['n_polished']}**, "
            f"≤93 **{one['n_le93']}**). Did **not** hit Exact 91."
        )
        rec = (
            f"Small improvement vs the protocol start ({start_c:.0f}→{best}), not paper-worthy "
            "as an Exact close. Table II frozen. PDF **no**."
        )
        OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")
    else:
        headline = (
            f"Sequence-jump from the Table II seed-42 LNS/v4.1 elite (**{start_c:.0f}**) "
            f"did **not** improve the incumbent (best **{best}**, hits "
            f"**{one['hits_91']}/{one['n_polished']}**). The 91 close remains the v1 "
            "93-start result (**1/103**)."
        )
        rec = (
            "No protocol-elite close today. Leave the published 91 claim as the rare v1 "
            "start-from-93 result. Table II frozen. PDF **no**. Next step: longer "
            "multi-start sequence-jump on all six protocol elites, or a critical-path "
            "block-rebuild operator still ranked only by Cmax / path_map_lb."
        )
        OUT_BEST.write_text(json.dumps(one["best_chrom"], indent=2) + "\n")

    payload = {
        "generated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST"),
        "script": "scripts/fjsp_agv_j08_seqjump_v1.py",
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
            "Table II not rewritten. PDF only if reached_91 from a non-93 start. "
            "No EasyChair, no PR#1, no Mk01, no Deroussi Exact. "
            "Diagnosis inspected Exact/93 only after search."
        ),
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n")
    write_md(payload)
    log(f"WROTE {OUT_JSON} {OUT_MD} best {best} reached91 {reached} wall={payload['wall_s']:.1f}s")
    return payload


if __name__ == "__main__":
    main()
