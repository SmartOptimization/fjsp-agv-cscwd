"""LNS v4: LNS v3 plus Exact-oracle-free structure-guided polish.

Operators (no CP/Exact chromosomes, no Hamming-to-oracle guide):
- sticky-chain machine remap
- per-job travel+proc DP path candidates
- greedy earliest-drop AGV rendezvous
- critical-path same-machine conflict-pair path remap
- critical-chain sequence window shuffle
- mixed LNS v3 ruin-recreate / critical machine-AGV rebind
- v4.1: plateau elite pool, brief +1 escapes, critical-machine escape / reinsert,
  and Exact-oracle-free sticky 0/1-break partition search (LB-filtered path maps
  + shuffle/greedy sequences)

Elitist vs the internal LNS v3 run (best_cmax <= v3). Same decoder.
Not Han official.
"""

from __future__ import annotations

import itertools
import random
from dataclasses import dataclass

from .decoder import Chromosome, decode
from .instance import FJSPAGVInstance
from .lns_v0 import LNSResult
from .lns_v2 import _job_globals
from .lns_v3 import (
    LNS3Config,
    _crit_machine_agv_rebind,
    _ruin_recreate,
    run_lns_v3,
)


@dataclass
class LNS4Config:
    seed: int = 42
    v3_budget: int = 110000
    struct_budget: int = 30000
    v2_budget: int = 40000
    v1_budget: int = 10000
    ga_warmstart: bool = True
    warm_pop: int = 50
    warm_gen: int = 80
    n_restarts: int = 0
    pool_size: int = 10
    n_extra_random: int = 6
    variant: str = "v4"  # "v4" (elitist-from-best) or "v41" (plateau pool)
    elite_pool_cap: int = 16
    near_pool_cap: int = 8


def _eval_c(inst, chrom):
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


def job_path_dp_machines(inst, rng):
    """Per-job DP: machine sequence minimizing proc + loaded travel (depot start)."""
    mach = [0] * inst.n_ops
    for job in inst.jobs:
        ops = job.operations
        dp0 = {}
        for m in ops[0].machines():
            dp0[m] = inst.layout.time(0, m) + ops[0].processing_time(m)
        prev = [dp0]
        for i in range(1, len(ops)):
            cur = {}
            for m2 in ops[i].machines():
                best = 1e18
                for m1, c1 in prev[-1].items():
                    tr = 0.0 if m1 == m2 else inst.layout.time(m1, m2)
                    best = min(best, c1 + tr + ops[i].processing_time(m2))
                cur[m2] = best
            prev.append(cur)
        i = len(ops) - 1
        costs = prev[i]
        best_cost = min(costs.values())
        cands = [m for m, c in costs.items() if c <= best_cost + 1e-9]
        if rng.random() < 0.3:
            ordered = sorted(costs.items(), key=lambda x: x[1])
            cands = [m for m, _ in ordered[: max(1, min(3, len(ordered)))]]
        m_star = rng.choice(cands)
        chosen = [0] * len(ops)
        chosen[i] = m_star
        for i in range(len(ops) - 1, 0, -1):
            m2 = chosen[i]
            best, bm = 1e18, None
            for m1, c1 in prev[i - 1].items():
                tr = 0.0 if m1 == m2 else inst.layout.time(m1, m2)
                val = c1 + tr + ops[i].processing_time(m2)
                if val < best - 1e-12 or (abs(val - best) < 1e-12 and rng.random() < 0.5):
                    best, bm = val, m1
            chosen[i - 1] = bm
        for oi, op in enumerate(ops):
            mach[op.global_index] = chosen[oi]
    return mach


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


def alt_agv(n_ops, n_agvs, phase=0):
    return tuple(1 + ((i + phase) % n_agvs) for i in range(n_ops))


def build_path_pools(inst, meta_mach, rng, extras=16):
    """Candidate job-level machine paths; meta + DP + sticky/random only (no Exact)."""
    pools: dict[int, list[tuple[int, ...]]] = {}
    for job in inst.jobs:
        jid = job.job_id
        ps = {tuple(meta_mach[op.global_index] for op in job.operations)}
        for t in range(extras):
            mach = job_path_dp_machines(
                inst, random.Random(jid * 1009 + t + rng.randrange(10**6))
            )
            ps.add(tuple(mach[op.global_index] for op in job.operations))
            cur: list[int] = []
            rr = random.Random(jid * 9001 + t + rng.randrange(10**6))
            for op in job.operations:
                elig = list(op.machines())
                if cur and cur[-1] in elig and rr.random() < 0.75:
                    cur.append(cur[-1])
                else:
                    cur.append(rr.choice(elig))
            ps.add(tuple(cur))
        pools[jid] = list(ps)
    return pools


def set_job_paths(inst, mach, mapping):
    out = list(mach)
    for jid, path in mapping.items():
        ops = inst.jobs[jid - 1].operations
        if len(path) != len(ops):
            return None
        for op, m in zip(ops, path):
            if m not in op.machines():
                return None
            out[op.global_index] = m
    return out


def conflict_jobs(inst, chrom):
    sched = decode(inst, chrom, validate=False)
    crit = set(sched.critical_globals or [])
    mach_of: dict[int, set[int]] = {}
    for e in sched.events:
        if e.global_index in crit:
            mach_of.setdefault(e.machine_id, set()).add(e.job_id)
    pairs = []
    for jobs in mach_of.values():
        if len(jobs) >= 2:
            jl = sorted(jobs)
            for i in range(len(jl)):
                for j in range(i + 1, len(jl)):
                    pairs.append((jl[i], jl[j]))
    return pairs, crit, sched.cmax


def _try_mach_agv(inst, seq, mach, agv_choices, best, best_c):
    used = 0
    for agv in agv_choices:
        cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
        c = _eval_c(inst, cand)
        used += 1
        if c + 1e-12 < best_c:
            best, best_c = cand, c
    return best, best_c, used


def op_corridor_atomic(inst, chrom, rng, pools, k=None):
    k = k or rng.randint(2, min(4, inst.n_jobs))
    k = max(1, min(k, inst.n_jobs))
    subset = rng.sample(range(1, inst.n_jobs + 1), k)
    mapping = {j: rng.choice(pools[j]) for j in subset}
    mach = set_job_paths(inst, chrom.machine_assign, mapping)
    if mach is None:
        return chrom, _eval_c(inst, chrom), 0
    seq = list(chrom.op_sequence)
    if rng.random() < 0.45 and len(seq) > 3:
        a = rng.randrange(0, max(1, len(seq) - 2))
        L = rng.randint(2, min(6, len(seq) - a))
        window = seq[a : a + L]
        rng.shuffle(window)
        seq[a : a + L] = window
    seq_t = tuple(seq)
    best, best_c, used = chrom, _eval_c(inst, chrom), 1
    agvs = (
        greedy_agv(inst, seq_t, mach),
        alt_agv(inst.n_ops, inst.n_agvs, rng.randrange(2)),
        chrom.agv_assign,
    )
    b, c, u = _try_mach_agv(inst, seq_t, mach, agvs, best, best_c)
    return b, c, used + u


def op_conflict_pair_resolve(inst, chrom, rng, pools):
    pairs, _, c0 = conflict_jobs(inst, chrom)
    if not pairs:
        return op_corridor_atomic(inst, chrom, rng, pools, k=min(2, inst.n_jobs))
    j1, j2 = rng.choice(pairs)
    mapping = {j1: rng.choice(pools[j1]), j2: rng.choice(pools[j2])}
    if inst.n_jobs > 2 and rng.random() < 0.5:
        j3 = rng.choice([j for j in range(1, inst.n_jobs + 1) if j not in (j1, j2)])
        mapping[j3] = rng.choice(pools[j3])
    mach = set_job_paths(inst, chrom.machine_assign, mapping)
    if mach is None:
        return chrom, c0, 0
    seq = chrom.op_sequence
    best, best_c, used = chrom, c0, 1
    agvs = (greedy_agv(inst, seq, mach), chrom.agv_assign)
    b, c, u = _try_mach_agv(inst, seq, mach, agvs, best, best_c)
    return b, c, used + u


def op_critical_chain_window(inst, chrom, rng):
    sched = decode(inst, chrom, validate=False)
    crit = list(sched.critical_globals or [])
    if len(crit) < 2:
        return chrom, sched.cmax, 1
    pos = {e.global_index: e.seq_pos for e in sched.events}
    idxs = sorted(pos[g] for g in crit if g in pos)
    if len(idxs) < 2:
        return chrom, sched.cmax, 1
    lo, hi = idxs[0], idxs[-1]
    if hi - lo < 1:
        return chrom, sched.cmax, 1
    seq = list(chrom.op_sequence)
    window = seq[lo : hi + 1]
    rng.shuffle(window)
    seq[lo : hi + 1] = window
    seq_t = tuple(seq)
    mach = list(chrom.machine_assign)
    best, best_c, used = chrom, sched.cmax, 1
    agvs = (
        greedy_agv(inst, seq_t, mach),
        alt_agv(inst.n_ops, inst.n_agvs, rng.randrange(2)),
        chrom.agv_assign,
    )
    b, c, u = _try_mach_agv(inst, seq_t, mach, agvs, best, best_c)
    return b, c, used + u


def op_sticky_greedy(inst, chrom, rng):
    mach = sticky_chain_machines(
        inst, chrom.machine_assign, rng, rate=rng.choice([1.0, 0.85, 0.7, 0.5, 0.3])
    )
    seq = list(chrom.op_sequence)
    if len(seq) > 4 and rng.random() < 0.55:
        a = rng.randrange(0, len(seq) - 2)
        L = rng.randint(2, min(6, len(seq) - a))
        w = seq[a : a + L]
        rng.shuffle(w)
        seq[a : a + L] = w
    seq_t = tuple(seq)
    best, best_c, used = chrom, _eval_c(inst, chrom), 1
    agvs = (
        greedy_agv(inst, seq_t, mach),
        alt_agv(inst.n_ops, inst.n_agvs, 0),
        alt_agv(inst.n_ops, inst.n_agvs, 1),
        chrom.agv_assign,
    )
    b, c, u = _try_mach_agv(inst, seq_t, mach, agvs, best, best_c)
    return b, c, used + u


def struct_polish(inst, chrom, seed, budget=30000):
    """Structure-guided polish from an elite (no CP / Exact chrom)."""
    rng = random.Random(seed + 91711)
    best = chrom
    best_c = _eval_c(inst, best)
    used = 1
    pools = build_path_pools(inst, best.machine_assign, rng, extras=16)
    jg = _job_globals(inst)
    for rate in (1.0, 0.85, 0.7, 0.5, 0.3):
        mach = sticky_chain_machines(inst, best.machine_assign, rng, rate=rate)
        for agv in (
            greedy_agv(inst, best.op_sequence, mach),
            alt_agv(inst.n_ops, inst.n_agvs, 0),
            alt_agv(inst.n_ops, inst.n_agvs, 1),
            best.agv_assign,
        ):
            cand = Chromosome(best.op_sequence, tuple(mach), tuple(agv))
            c = _eval_c(inst, cand)
            used += 1
            if c + 1e-12 < best_c:
                best, best_c = cand, c
                pools = build_path_pools(inst, best.machine_assign, rng, extras=12)
    step = 0
    while used < budget:
        left = budget - used
        if left < 20:
            break
        r = rng.random()
        if r < 0.22:
            cand, c, u = op_corridor_atomic(inst, best, rng, pools)
        elif r < 0.40:
            cand, c, u = op_conflict_pair_resolve(inst, best, rng, pools)
        elif r < 0.55:
            cand, c, u = op_critical_chain_window(inst, best, rng)
        elif r < 0.72:
            cand, c, u = op_sticky_greedy(inst, best, rng)
        elif r < 0.86:
            cand, c, u = _ruin_recreate(
                inst,
                best,
                rng,
                jg,
                min(left, 600),
                0.35 + 0.5 * (step % 5) / 4.0,
                4,
                allow_agv_wait=True,
                allow_empty_travel=True,
            )
        else:
            cand, c, u, _imp = _crit_machine_agv_rebind(
                inst, best, best_c, rng, min(left, 400)
            )
        used += max(1, u)
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            if step % 8 == 0:
                pools = build_path_pools(inst, best.machine_assign, rng, extras=12)
        step += 1
    return best, best_c, used


def _chrom_key(chrom: Chromosome):
    return (chrom.op_sequence, chrom.machine_assign, chrom.agv_assign)


def op_critical_machine_escape(inst, chrom, rng):
    """Remap a bottleneck critical op to an alternate eligible machine + greedy AGV."""
    sched = decode(inst, chrom, validate=False)
    crit = set(sched.critical_globals or [])
    if not crit:
        return chrom, sched.cmax, 1
    by_m: dict[int, list] = {}
    for e in sched.events:
        if e.global_index in crit:
            by_m.setdefault(e.machine_id, []).append(e)
    if not by_m:
        return chrom, sched.cmax, 1
    machines = sorted(by_m, key=lambda m: max(ev.finish for ev in by_m[m]), reverse=True)
    # try up to two hottest machines, a few ops each
    best, best_c, used = chrom, sched.cmax, 1
    tried = 0
    for m in machines[:2]:
        evs = list(by_m[m])
        rng.shuffle(evs)
        for e in evs[:3]:
            op = inst.jobs[e.job_id - 1].operations[e.op_index]
            alts = [mm for mm in op.machines() if mm != e.machine_id]
            if not alts:
                continue
            rng.shuffle(alts)
            for alt in alts[:2]:
                mach = list(chrom.machine_assign)
                mach[e.global_index] = alt
                # sticky successor if eligible
                ops = inst.jobs[e.job_id - 1].operations
                if e.op_index + 1 < len(ops) and rng.random() < 0.5:
                    nxt = ops[e.op_index + 1]
                    if alt in nxt.machines():
                        mach[nxt.global_index] = alt
                for agv in (
                    greedy_agv(inst, chrom.op_sequence, mach),
                    chrom.agv_assign,
                ):
                    cand = Chromosome(chrom.op_sequence, tuple(mach), tuple(agv))
                    c = _eval_c(inst, cand)
                    used += 1
                    tried += 1
                    if c + 1e-12 < best_c:
                        best, best_c = cand, c
            if tried >= 8:
                break
        if tried >= 8:
            break
    return best, best_c, used


def op_critical_reinsert(inst, chrom, rng):
    """Move a late critical job-token earlier in the sequence + greedy AGV."""
    sched = decode(inst, chrom, validate=False)
    crit = set(sched.critical_globals or [])
    evs = [e for e in sched.events if e.global_index in crit]
    if len(evs) < 1 or inst.n_ops < 3:
        return chrom, sched.cmax, 1
    evs.sort(key=lambda e: e.start, reverse=True)
    e = evs[rng.randrange(min(3, len(evs)))]
    seq = list(chrom.op_sequence)
    pos = e.seq_pos
    if pos <= 0 or pos >= len(seq):
        return chrom, sched.cmax, 1
    job = seq.pop(pos)
    new_pos = rng.randrange(0, pos)
    seq.insert(new_pos, job)
    seq_t = tuple(seq)
    mach = list(chrom.machine_assign)
    best, best_c, used = chrom, sched.cmax, 1
    agvs = (
        greedy_agv(inst, seq_t, mach),
        alt_agv(inst.n_ops, inst.n_agvs, rng.randrange(max(1, inst.n_agvs))),
        chrom.agv_assign,
    )
    b, c, u = _try_mach_agv(inst, seq_t, mach, agvs, best, best_c)
    return b, c, used + u



def zero_one_break_paths(job, allow_one=True, cap=16):
    """Feasible same-machine (0-break) and single-switch (1-break) job paths."""
    ops = job.operations
    elig = [list(op.machines()) for op in ops]
    k = len(ops)
    paths: set[tuple[int, ...]] = set()
    common = set(elig[0])
    for e in elig[1:]:
        common &= set(e)
    for m in common:
        paths.add(tuple(m for _ in range(k)))
    if allow_one and k >= 2:
        for i in range(1, k):
            for a in elig[0]:
                if any(a not in elig[j] for j in range(i)):
                    continue
                for b in elig[i]:
                    if any(b not in elig[j] for j in range(i, k)):
                        continue
                    path = tuple([a] * i + [b] * (k - i))
                    if all(path[j] in elig[j] for j in range(k)):
                        paths.add(path)
    if not paths:
        # at least the first eligible machine per op
        paths.add(tuple(e[0] for e in elig))
    out = sorted(paths)
    return out if cap is None or len(out) <= cap else out[:cap]


def apply_job_paths(inst, mapping):
    mach = [0] * inst.n_ops
    for jid, path in mapping.items():
        ops = inst.jobs[jid - 1].operations
        if len(path) != len(ops):
            return None
        for op, m in zip(ops, path):
            if m not in op.machines():
                return None
            mach[op.global_index] = m
    return mach


def path_map_lb(inst, mapping):
    """Cheap job-path + machine-load lower bound (no sequence / AGV conflicts)."""
    load = [0.0] * inst.n_machines
    job_lb = 0.0
    for job in inst.jobs:
        path = mapping[job.job_id]
        t = inst.layout.time(0, path[0]) + job.operations[0].processing_time(path[0])
        load[path[0] - 1] += job.operations[0].processing_time(path[0])
        for i in range(1, len(job.operations)):
            a, b = path[i - 1], path[i]
            tr = 0.0 if a == b else inst.layout.time(a, b)
            t += tr + job.operations[i].processing_time(b)
            load[b - 1] += job.operations[i].processing_time(b)
        if t > job_lb:
            job_lb = t
    return max(job_lb, max(load) if load else 0.0)


def _sticky_maps(inst, map_cap=4000):
    """0-break product plus one-job 1-break expansions (Exact-oracle-free)."""
    jids = [j.job_id for j in inst.jobs]
    zero = {}
    one = {}
    for job in inst.jobs:
        z = zero_one_break_paths(job, allow_one=False, cap=16)
        o = zero_one_break_paths(job, allow_one=True, cap=16)
        zero[job.job_id] = z or o[:1]
        one[job.job_id] = o or z
    seen: set[tuple] = set()
    maps: list[dict] = []

    def _add(pools):
        prod = 1
        for p in pools:
            prod *= max(1, len(p))
            if prod > 20000:
                return
        for combo in itertools.product(*pools):
            if combo in seen:
                continue
            seen.add(combo)
            maps.append(dict(zip(jids, combo)))
            if len(maps) >= map_cap:
                return

    _add([zero[j] for j in jids])
    if len(maps) < map_cap:
        for focus in jids:
            _add([(one[j] if j == focus else zero[j]) for j in jids])
            if len(maps) >= map_cap:
                break
    return maps, jids


def sticky_partition_search(inst, chrom, rng, budget):
    """Search sticky 0/1-break path maps whose LB can beat the incumbent.

    For each LB-feasible map, try the incumbent sequence plus random/window
    shuffles and greedy AGV. No Exact/CP chromosome is used.
    """
    start_c = _eval_c(inst, chrom)
    if budget < 30:
        return chrom, start_c, 1
    maps, jids = _sticky_maps(inst)
    if not maps:
        return chrom, start_c, 1
    scored = []
    for mapping in maps:
        lb = path_map_lb(inst, mapping)
        if lb <= start_c + 1e-12:
            scored.append((lb, mapping))
    scored.sort(key=lambda x: x[0])
    if not scored:
        # keep a few lowest-LB maps even if bound is weak
        tmp = sorted(((path_map_lb(inst, m), m) for m in maps), key=lambda x: x[0])
        scored = tmp[: min(32, len(tmp))]
    # cap intensification set so each map gets enough sequence tries
    max_keep = 64 if inst.n_jobs <= 6 else 48
    keep = [m for _, m in scored[:max_keep]]
    # always include the incumbent's own path map
    inc = {job.job_id: tuple(chrom.machine_assign[op.global_index] for op in job.operations)
           for job in inst.jobs}
    if inc not in keep:
        keep.append(inc)

    best, best_c = chrom, start_c
    used = 1
    seq0 = list(chrom.op_sequence)
    local = []  # (c, seq, mach)
    # first pass: incumbent sequence on every kept map
    for mapping in keep:
        if used >= budget:
            break
        mach = apply_job_paths(inst, mapping)
        if mach is None:
            continue
        seq = seq0
        agv = greedy_agv(inst, tuple(seq), mach)
        c = _eval_c(inst, Chromosome(tuple(seq), tuple(mach), tuple(agv)))
        used += 1
        local.append([c, list(seq), mach])
        if c + 1e-12 < best_c:
            best, best_c = Chromosome(tuple(seq), tuple(mach), tuple(agv)), c
    if not local:
        return best, best_c, used

    # remaining tries, biased toward lower-LB / better local Cmax maps
    while used < budget:
        # tournament: pick a reasonably good local elite
        i = rng.randrange(len(local))
        if len(local) > 1 and rng.random() < 0.7:
            j = rng.randrange(len(local))
            if local[j][0] < local[i][0]:
                i = j
        lc, lseq, mach = local[i]
        s = list(lseq)
        mode = rng.random()
        if mode < 0.45:
            rng.shuffle(s)
        elif len(s) > 3:
            a = rng.randrange(0, len(s) - 2)
            L = rng.randint(2, min(8, len(s) - a))
            w = s[a : a + L]
            rng.shuffle(w)
            s[a : a + L] = w
        else:
            rng.shuffle(s)
        agv = greedy_agv(inst, tuple(s), mach)
        c = _eval_c(inst, Chromosome(tuple(s), tuple(mach), tuple(agv)))
        used += 1
        if c + 1e-12 < lc:
            local[i][0] = c
            local[i][1] = list(s)
        if c + 1e-12 < best_c:
            best, best_c = Chromosome(tuple(s), tuple(mach), tuple(agv)), c
    return best, best_c, used


def struct_polish_v41(
    inst,
    chrom,
    seed,
    budget=30000,
    pool_cap=16,
    near_cap=8,
):
    """Plateau-aware polish: walk equal-Cmax elites, brief +1 escapes, new critical ops.

    Still Exact-oracle-free and elitist on the *returned* best (never reports a
    worse Cmax than the start). The working chromosome may leave the best
    plateau so 61→59 style gaps can be crossed.
    """
    rng = random.Random(seed + 91711)
    best = chrom
    best_c = _eval_c(inst, best)
    cur, cur_c = best, best_c
    used = 1
    pools = build_path_pools(inst, best.machine_assign, rng, extras=16)
    jg = _job_globals(inst)

    def _add(pool, cand, cap):
        key = _chrom_key(cand)
        if any(_chrom_key(x) == key for x in pool):
            return
        if len(pool) >= cap:
            pool[rng.randrange(len(pool))] = cand
        else:
            pool.append(cand)

    elite = [best]
    near: list = []

    for rate in (1.0, 0.85, 0.7, 0.5, 0.3):
        mach = sticky_chain_machines(inst, best.machine_assign, rng, rate=rate)
        for agv in (
            greedy_agv(inst, best.op_sequence, mach),
            alt_agv(inst.n_ops, inst.n_agvs, 0),
            alt_agv(inst.n_ops, inst.n_agvs, 1),
            best.agv_assign,
        ):
            cand = Chromosome(best.op_sequence, tuple(mach), tuple(agv))
            c = _eval_c(inst, cand)
            used += 1
            if c + 1e-12 < best_c:
                best, best_c = cand, c
                cur, cur_c = cand, c
                elite = [best]
                pools = build_path_pools(inst, best.machine_assign, rng, extras=12)
            elif abs(c - best_c) < 1e-12:
                _add(elite, cand, pool_cap)

    # Burst: sticky 0/1-break partition search (closes J05-style basin jumps).
    burst = min(budget - used, max(8000, int(budget * 0.65)))
    if burst >= 80 and used < budget:
        bchrom, bc, bu = sticky_partition_search(inst, best, rng, burst)
        used += max(1, bu)
        if bc + 1e-12 < best_c:
            best, best_c = bchrom, bc
            cur, cur_c = bchrom, bc
            elite = [best]
            pools = build_path_pools(inst, best.machine_assign, rng, extras=12)
        elif abs(bc - best_c) < 1e-12:
            _add(elite, bchrom, pool_cap)
            cur, cur_c = bchrom, bc

    step = 0
    stall = 0
    escape_until = -1
    while used < budget:
        left = budget - used
        if left < 20:
            break
        r = rng.random()
        if r < 0.16:
            cand, c, u = op_corridor_atomic(inst, cur, rng, pools)
        elif r < 0.30:
            cand, c, u = op_conflict_pair_resolve(inst, cur, rng, pools)
        elif r < 0.42:
            cand, c, u = op_critical_chain_window(inst, cur, rng)
        elif r < 0.54:
            cand, c, u = op_sticky_greedy(inst, cur, rng)
        elif r < 0.66:
            cand, c, u = op_critical_machine_escape(inst, cur, rng)
        elif r < 0.76:
            cand, c, u = op_critical_reinsert(inst, cur, rng)
        elif r < 0.88:
            cand, c, u = _ruin_recreate(
                inst,
                cur,
                rng,
                jg,
                min(left, 600),
                0.35 + 0.5 * (step % 5) / 4.0,
                4,
                allow_agv_wait=True,
                allow_empty_travel=True,
            )
        else:
            cand, c, u, _imp = _crit_machine_agv_rebind(
                inst, cur, cur_c, rng, min(left, 400)
            )
        used += max(1, u)
        improved = False
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            cur, cur_c = cand, c
            elite = [best]
            near = []
            pools = build_path_pools(inst, best.machine_assign, rng, extras=12)
            stall = 0
            escape_until = -1
            improved = True
        elif abs(c - best_c) < 1e-12:
            _add(elite, cand, pool_cap)
            # adopt sideways often enough to walk the plateau
            if rng.random() < 0.55:
                cur, cur_c = cand, c
            stall += 1
        elif c <= best_c + 1 + 1e-12:
            _add(near, cand, near_cap)
            # brief +1 escape when the best plateau has stalled
            if stall >= 8 and (step < escape_until or rng.random() < 0.18):
                cur, cur_c = cand, c
                if escape_until < step:
                    escape_until = step + 30
            stall += 1
        else:
            stall += 1

        if not improved:
            # abandon a failed +1 escape
            if escape_until > 0 and step >= escape_until and cur_c > best_c + 1e-12:
                cur, cur_c = rng.choice(elite), best_c
                escape_until = -1
            # periodic jump among equal-Cmax elites
            elif stall > 0 and stall % 12 == 0 and elite:
                cur, cur_c = rng.choice(elite), best_c
            # last-resort: start a +1 escape from the near archive
            elif stall >= 20 and near and escape_until < step:
                cur = rng.choice(near)
                cur_c = _eval_c(inst, cur)
                used += 1
                escape_until = step + 30
                stall = 0
        if improved and step % 8 == 0:
            pools = build_path_pools(inst, best.machine_assign, rng, extras=12)
        step += 1
    return best, best_c, used


def _run_v3(inst: FJSPAGVInstance, cfg: LNS4Config):
    return run_lns_v3(
        inst,
        LNS3Config(
            seed=cfg.seed,
            max_evaluations=cfg.v3_budget,
            v2_budget=min(cfg.v2_budget, cfg.v3_budget),
            v1_budget=min(cfg.v1_budget, cfg.v3_budget),
            ga_warmstart=cfg.ga_warmstart,
            warm_pop=cfg.warm_pop,
            warm_gen=cfg.warm_gen,
            n_restarts=cfg.n_restarts,
            pool_size=cfg.pool_size,
            n_extra_random=cfg.n_extra_random,
        ),
    )


def _pack_result(v3, best, best_c, used, seed):
    if best_c > v3.best_cmax + 1e-12:
        best, best_c = v3.best, v3.best_cmax
    return LNSResult(
        best_cmax=best_c,
        best=best,
        history=list(v3.history) + [best_c],
        evaluations=v3.evaluations + used,
        seed=seed,
        accepted_moves=v3.accepted_moves,
    )


def run_lns_v4(inst: FJSPAGVInstance, config: LNS4Config | None = None):
    """Return (v4_result, v3_result). Result is elitist vs the internal v3 run."""
    cfg = config or LNS4Config()
    v3 = _run_v3(inst, cfg)
    variant = (cfg.variant or "v4").lower()
    if variant in ("v41", "v4.1"):
        best, best_c, used = struct_polish_v41(
            inst,
            v3.best,
            cfg.seed,
            budget=cfg.struct_budget,
            pool_cap=cfg.elite_pool_cap,
            near_cap=cfg.near_pool_cap,
        )
    else:
        best, best_c, used = struct_polish(inst, v3.best, cfg.seed, budget=cfg.struct_budget)
    return _pack_result(v3, best, best_c, used, cfg.seed), v3


def polish_both(inst, v3_chrom, seed, budget=30000, pool_cap=16, near_cap=8):
    """Apply v4 and v41 polish to the same LNS3 elite. Returns dict variant→(chrom,c,used)."""
    b4, c4, u4 = struct_polish(inst, v3_chrom, seed, budget=budget)
    b41, c41, u41 = struct_polish_v41(
        inst, v3_chrom, seed, budget=budget, pool_cap=pool_cap, near_cap=near_cap
    )
    return {
        "v4": (b4, c4, u4),
        "v41": (b41, c41, u41),
    }
