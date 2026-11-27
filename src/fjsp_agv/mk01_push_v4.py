"""Mk01 hard push v4: decomposition, path-relinking, empty-travel repair.

Same travel-aware decoder; instance AGV count unchanged. Not Han official.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .decoder import Chromosome, decode
from .dual_pop_v0 import DualPopConfig, run_dual_pop_v0
from .ga_v0 import random_chromosome
from .instance import FJSPAGVInstance
from .lns_v0 import LNSResult
from .lns_v2 import _apply_job_consolidation, _job_globals, _multi_order_polish
from .lns_v3 import (
    LNS3Config,
    _crit_machine_agv_rebind,
    _intensify_elite,
    _ruin_recreate,
    _travel_aware_machine_pick,
    run_lns_v3,
)


def _eval(inst, chrom):
    return decode(inst, chrom, validate=False).cmax


def _empty_travel_repair(inst, chrom, rng, passes: int = 3) -> tuple[Chromosome, float, int]:
    """Reassign AGVs (and lightly machines) to cut empty travel on transport-bound ops."""
    used = 0
    best = chrom
    best_c = _eval(inst, best)
    used += 1
    for _ in range(passes):
        sched = decode(inst, best, validate=False)
        used += 1
        # ops ranked by empty travel on critical / transport-bound
        ranked = sorted(
            sched.events,
            key=lambda e: (
                (2.0 if e.global_index in sched.critical_globals else 1.0)
                * (e.empty_travel + (1.5 if e.bound_by_transport else 0.0))
            ),
            reverse=True,
        )
        mach = list(best.machine_assign)
        seq = list(best.op_sequence)
        agv = list(best.agv_assign)
        improved = False
        for e in ranked[: min(12, len(ranked))]:
            if e.empty_travel < 1e-12 and not e.bound_by_transport:
                continue
            # try all AGVs at this sequence position
            pos = e.seq_pos
            for a in range(1, inst.n_agvs + 1):
                if a == agv[pos]:
                    continue
                trial_agv = list(agv)
                trial_agv[pos] = a
                cand = Chromosome(tuple(seq), tuple(mach), tuple(trial_agv))
                c = _eval(inst, cand)
                used += 1
                if c + 1e-12 < best_c:
                    best, best_c = cand, c
                    agv = trial_agv
                    improved = True
                    break
            # travel-aware machine re-pick for this global
            g = e.global_index
            old_m = mach[g]
            new_m = _travel_aware_machine_pick(inst, mach, g, rng)
            if new_m != old_m:
                mach2 = list(mach)
                mach2[g] = new_m
                cand = Chromosome(tuple(seq), tuple(mach2), tuple(agv))
                c = _eval(inst, cand)
                used += 1
                if c + 1e-12 < best_c:
                    best, best_c = cand, c
                    mach = mach2
                    improved = True
        if not improved:
            break
    return best, best_c, used


def _optimize_machines_fixed_seq(inst, chrom, rng, budget: int) -> tuple[Chromosome, float, int]:
    """Fix sequence; greedy + polish machines (travel-aware) and AGVs."""
    used = 0
    seq = list(chrom.op_sequence)
    mach = list(chrom.machine_assign)
    agv = list(chrom.agv_assign)
    # pass: travel-aware reassignment in random order
    order = list(range(inst.n_ops))
    rng.shuffle(order)
    for g in order:
        if used >= budget:
            break
        mach[g] = _travel_aware_machine_pick(inst, mach, g, rng)
    cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    focus = set(range(inst.n_ops))
    left = budget - used
    cand, c, u = _multi_order_polish(inst, cand, focus, rng, max(10, left), passes=3)
    used += u
    # empty-travel AGV repair
    left = budget - used
    if left > 20:
        cand, c, u = _empty_travel_repair(inst, cand, rng, passes=4)
        used += u
    return cand, c, used


def _optimize_agvs_fixed_rest(inst, chrom, rng, budget: int) -> tuple[Chromosome, float, int]:
    """Fix sequence+machines; exhaustively try AGV assignments on critical transports."""
    used = 0
    best = chrom
    best_c = _eval(inst, best)
    used += 1
    sched = decode(inst, best, validate=False)
    used += 1
    crit_pos = [
        e.seq_pos
        for e in sched.events
        if e.agv_id is not None
        and (e.global_index in sched.critical_globals or e.bound_by_transport or e.empty_travel > 0)
    ]
    rng.shuffle(crit_pos)
    agv = list(best.agv_assign)
    for pos in crit_pos[: min(20, len(crit_pos))]:
        if used >= budget:
            break
        for a in range(1, inst.n_agvs + 1):
            if a == agv[pos]:
                continue
            trial = list(agv)
            trial[pos] = a
            cand = Chromosome(best.op_sequence, best.machine_assign, tuple(trial))
            c = _eval(inst, cand)
            used += 1
            if c + 1e-12 < best_c:
                best, best_c = cand, c
                agv = trial
                break
    left = budget - used
    if left > 30:
        best, best_c, u = _empty_travel_repair(inst, best, rng, passes=5)
        used += u
    return best, best_c, used


def _decompose_cycle(inst, chrom, rng, budget: int) -> tuple[Chromosome, float, int]:
    """Alternate: machines | AGVs | ruin sequence window | rebind."""
    used = 0
    best = chrom
    best_c = _eval(inst, best)
    used += 1
    slices = max(3, budget // 4)
    # machines
    b = min(slices, budget - used)
    cand, c, u = _optimize_machines_fixed_seq(inst, best, rng, b)
    used += u
    if c + 1e-12 < best_c:
        best, best_c = cand, c
    # AGVs
    b = min(slices, budget - used)
    if b > 20:
        cand, c, u = _optimize_agvs_fixed_rest(inst, best, rng, b)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
    # sequence window shuffle + repair
    b = min(slices, budget - used)
    if b > 40:
        jg = _job_globals(inst)
        cand, c, u = _ruin_recreate(
            inst, best, rng, jg, b, 0.45, 4,
            allow_agv_wait=True, allow_empty_travel=True,
        )
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
    # crit rebind
    b = budget - used
    if b > 30:
        best, best_c, u, _ = _crit_machine_agv_rebind(inst, best, best_c, rng, b)
        used += u
    return best, best_c, used


def _path_relink(inst, a: Chromosome, b: Chromosome, rng, budget: int) -> tuple[Chromosome, float, int]:
    """Walk machine/AGV/seq genes from a toward b; keep best along path."""
    used = 0
    best = a
    best_c = _eval(inst, a)
    used += 1
    cur_m = list(a.machine_assign)
    cur_a = list(a.agv_assign)
    cur_s = list(a.op_sequence)
    tgt_m = list(b.machine_assign)
    tgt_a = list(b.agv_assign)
    # machine moves
    diffs = [g for g in range(inst.n_ops) if cur_m[g] != tgt_m[g]]
    rng.shuffle(diffs)
    for g in diffs:
        if used >= budget:
            break
        cur_m[g] = tgt_m[g]
        cand = Chromosome(tuple(cur_s), tuple(cur_m), tuple(cur_a))
        c = _eval(inst, cand)
        used += 1
        if c + 1e-12 < best_c:
            best, best_c = cand, c
        elif rng.random() < 0.08:
            # keep step for diversity without updating elite
            pass
        else:
            # revert sometimes to branch
            if rng.random() < 0.3:
                cur_m[g] = best.machine_assign[g]
    # AGV moves
    diffs_a = [i for i in range(len(cur_a)) if cur_a[i] != tgt_a[i]]
    rng.shuffle(diffs_a)
    for i in diffs_a:
        if used >= budget:
            break
        cur_a[i] = tgt_a[i]
        cand = Chromosome(tuple(cur_s), tuple(cur_m), tuple(cur_a))
        c = _eval(inst, cand)
        used += 1
        if c + 1e-12 < best_c:
            best, best_c = cand, c
    # light polish at end
    left = budget - used
    if left > 40:
        focus = set(rng.sample(range(inst.n_ops), min(20, inst.n_ops)))
        cand, c, u = _multi_order_polish(inst, best, focus, rng, left, passes=2)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
    return best, best_c, used



def _reinsert_critical_ops(inst, chrom, rng, budget: int, n_ops_move: int = 2):
    """Remove up to n critical ops from sequence and try all reinsertion slots."""
    from .lns_v1 import _seq_positions_for_globals
    used = 0
    best = chrom
    best_c = _eval(inst, best)
    used += 1
    sched = decode(inst, best, validate=False)
    used += 1
    crit = list(sched.critical_globals)
    if not crit:
        return best, best_c, used
    rng.shuffle(crit)
    move = crit[: min(n_ops_move, len(crit))]
    # map global -> job id for sequence tokens
    job_of = {op.global_index: op.job_id for op in inst.operations}
    seq = list(best.op_sequence)
    # remove one occurrence of each job corresponding to move ops (by walking counts)
    # Simpler: remove sequence positions of those globals
    positions = []
    op_count = {j: 0 for j in range(1, inst.n_jobs + 1)}
    pos_of_g = {}
    for i, jid in enumerate(seq):
        # which global is this?
        # use events
        pass
    pos_of_g = {e.global_index: e.seq_pos for e in sched.events}
    remove_pos = sorted([pos_of_g[g] for g in move if g in pos_of_g], reverse=True)
    tokens = []
    seq2 = list(seq)
    for pos in remove_pos:
        tokens.append(seq2.pop(pos))
    tokens.reverse()  # restore order of move list roughly
    # try all insertion points for tokens (nested)
    def rec(seq_cur, toks, depth):
        nonlocal best, best_c, used
        if used >= budget:
            return
        if not toks:
            cand = Chromosome(tuple(seq_cur), best.machine_assign, best.agv_assign)
            # fix agv length
            agv = list(best.agv_assign)
            if len(agv) != len(seq_cur):
                agv = (agv + [1] * len(seq_cur))[: len(seq_cur)]
            # re-pad agv by cycling
            agv = list(best.agv_assign)
            while len(agv) < len(seq_cur):
                agv.append(rng.randint(1, inst.n_agvs))
            cand = Chromosome(tuple(seq_cur), best.machine_assign, tuple(agv[: len(seq_cur)]))
            c = _eval(inst, cand)
            used += 1
            if c + 1e-12 < best_c:
                best, best_c = cand, c
            return
        tok = toks[0]
        for i in range(len(seq_cur) + 1):
            if used >= budget:
                return
            seq_cur.insert(i, tok)
            rec(seq_cur, toks[1:], depth + 1)
            seq_cur.pop(i)
    # limit: only first token full insert, second nearby
    if len(tokens) == 1:
        for i in range(len(seq2) + 1):
            if used >= budget:
                break
            s = seq2[:i] + tokens + seq2[i:]
            agv = list(best.agv_assign)
            while len(agv) < len(s):
                agv.append(rng.randint(1, inst.n_agvs))
            cand = Chromosome(tuple(s), best.machine_assign, tuple(agv[: len(s)]))
            c = _eval(inst, cand)
            used += 1
            if c + 1e-12 < best_c:
                best, best_c = cand, c
    else:
        # two tokens: try pairs of positions
        for i in range(len(seq2) + 1):
            for j in range(i, len(seq2) + 1):
                if used >= budget:
                    break
                s = seq2[:]
                s.insert(i, tokens[0])
                s.insert(j + 1, tokens[1])
                agv = list(best.agv_assign)
                while len(agv) < len(s):
                    agv.append(rng.randint(1, inst.n_agvs))
                cand = Chromosome(tuple(s), best.machine_assign, tuple(agv[: len(s)]))
                c = _eval(inst, cand)
                used += 1
                if c + 1e-12 < best_c:
                    best, best_c = cand, c
            if used >= budget:
                break
    # polish AGV/machine after best seq change
    left = budget - used
    if left > 30 and best is not chrom:
        best, best_c, u = _optimize_agvs_fixed_rest(inst, best, rng, min(left, 2000))
        used += u
        left = budget - used
        if left > 30:
            best, best_c, u = _empty_travel_repair(inst, best, rng, passes=4)
            used += u
    return best, best_c, used


def _kick_reopt(inst, chrom, rng, budget: int):
    """Heavy destroy of machines on critical + random jobs, then decomp repair."""
    used = 0
    sched = decode(inst, chrom, validate=False)
    used += 1
    mach = list(chrom.machine_assign)
    crit = set(sched.critical_globals)
    for g in range(inst.n_ops):
        if g in crit or rng.random() < 0.35:
            opts = inst.operations[g].machines()
            # prefer different machine
            choices = [m for m in opts if m != mach[g]] or opts
            mach[g] = rng.choice(choices)
    cand = Chromosome(chrom.op_sequence, tuple(mach), chrom.agv_assign)
    left = budget - used
    cand, c, u = _decompose_cycle(inst, cand, rng, max(50, left))
    used += u
    return cand, c, used


@dataclass
class Mk01PushV4Config:
    seed: int = 2
    max_evaluations: int = 500000
    dual_budget: int = 180000
    lns_budget: int = 200000
    decomp_rounds: int = 8
    path_relink_pairs: int = 12
    pool_size: int = 16


def run_mk01_push_v4(inst: FJSPAGVInstance, config: Mk01PushV4Config | None = None) -> LNSResult:
    cfg = config or Mk01PushV4Config()
    rng = random.Random(cfg.seed)
    evaluations = 0
    history = []
    pool: list[tuple[float, Chromosome]] = []

    # 1) Elitist LNS-v3 on the *same* seed first (preserves known 165.5 basin for seed 2)
    lns_b = min(cfg.lns_budget, cfg.max_evaluations)
    # Match prior Mk01 push warmstart that reached 165.5 (seed 2); then improve only.
    v3 = run_lns_v3(
        inst,
        LNS3Config(
            seed=cfg.seed,
            max_evaluations=lns_b,
            v2_budget=min(60000, max(45000, lns_b // 3)),
            v1_budget=15000,
            warm_pop=60,
            warm_gen=100,
            pool_size=12,
            n_extra_random=8,
            n_restarts=4,
            restart_stagnate=35,
            sa_t0=12.0,
            destroy_frac_max=0.98,
            stagnate_grow=6,
            use_empty_travel=True,
            use_crit_rebind=True,
        ),
    )
    evaluations += v3.evaluations
    best, best_c = v3.best, v3.best_cmax
    history.append(best_c)
    pool.append((best_c, best))

    # 2) Dual-pop as diversification (smaller remaining slice)
    left = cfg.max_evaluations - evaluations
    dual_budget = min(cfg.dual_budget, left)
    if dual_budget > 30000:
        dual = run_dual_pop_v0(
            inst,
            DualPopConfig(
                seed=cfg.seed + 91,
                max_evaluations=dual_budget,
                pop_m=28,
                pop_a=28,
                n_gen=80,
                exchange_every=4,
                n_exchange=5,
                lns_budget=max(30000, dual_budget // 2),
                v2_budget=45000,
                operator_roulette=True,
            ),
        )
        evaluations += dual.evaluations
        pool.append((dual.best_cmax, dual.best))
        if dual.best_cmax + 1e-12 < best_c:
            best, best_c = dual.best, dual.best_cmax
            history.append(best_c)

    # 3) Extra random elites into pool
    jg = _job_globals(inst)
    while len(pool) < cfg.pool_size and evaluations < cfg.max_evaluations:
        c0 = random_chromosome(inst, rng)
        mach = list(c0.machine_assign)
        _apply_job_consolidation(inst, mach, list(jg.keys()), jg, rng)
        for g in range(inst.n_ops):
            if rng.random() < 0.4:
                mach[g] = _travel_aware_machine_pick(inst, mach, g, rng)
        c0 = Chromosome(c0.op_sequence, tuple(mach), c0.agv_assign)
        left = cfg.max_evaluations - evaluations
        if left < 50:
            break
        cand, sc, u = _multi_order_polish(
            inst, c0, set(rng.sample(range(inst.n_ops), min(25, inst.n_ops))),
            rng, min(left, 300), passes=2,
        )
        evaluations += u
        pool.append((sc, cand))
        if sc + 1e-12 < best_c:
            best, best_c = cand, sc
            history.append(best_c)
    pool.sort(key=lambda x: x[0])
    pool = pool[: cfg.pool_size]

    # 4) Decomposition rounds on elite + pool members
    for r in range(cfg.decomp_rounds):
        left = cfg.max_evaluations - evaluations
        if left < 100:
            break
        parent = best if r % 2 == 0 else pool[rng.randrange(min(5, len(pool)))][1]
        cand, c, u = _decompose_cycle(inst, parent, rng, min(left, 25000))
        evaluations += u
        pool.append((c, cand))
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            history.append(best_c)
        pool.sort(key=lambda x: x[0])
        pool = pool[: cfg.pool_size]

    # 5) Path-relinking among top elites
    for _ in range(cfg.path_relink_pairs):
        left = cfg.max_evaluations - evaluations
        if left < 80 or len(pool) < 2:
            break
        i, j = rng.sample(range(min(8, len(pool))), 2)
        cand, c, u = _path_relink(inst, pool[i][1], pool[j][1], rng, min(left, 8000))
        evaluations += u
        pool.append((c, cand))
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            history.append(best_c)
        pool.sort(key=lambda x: x[0])
        pool = pool[: cfg.pool_size]

    # 6) Final empty-travel repair + intensify + deep critical exhaustive
    left = cfg.max_evaluations - evaluations
    if left > 50:
        cand, c, u = _empty_travel_repair(inst, best, rng, passes=8)
        evaluations += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            history.append(best_c)
    left = cfg.max_evaluations - evaluations
    if left > 40:
        best, best_c, u, imp = _intensify_elite(
            inst, best, best_c, rng, left, use_crit_rebind=True
        )
        evaluations += u
        if imp:
            history.append(best_c)
    # Deep: for each critical op, try all machines × all AGVs at its seq pos
    left = cfg.max_evaluations - evaluations
    if left > 100:
        sched = decode(inst, best, validate=False)
        evaluations += 1
        crit = list(sched.critical_globals)
        rng.shuffle(crit)
        for g in crit:
            if evaluations >= cfg.max_evaluations:
                break
            pos_list = [e.seq_pos for e in sched.events if e.global_index == g]
            if not pos_list:
                continue
            pos = pos_list[0]
            mach = list(best.machine_assign)
            agv = list(best.agv_assign)
            for m in inst.operations[g].machines():
                for a in range(1, inst.n_agvs + 1):
                    if evaluations >= cfg.max_evaluations:
                        break
                    mach[g] = m
                    agv[pos] = a
                    cand = Chromosome(best.op_sequence, tuple(mach), tuple(agv))
                    c = _eval(inst, cand)
                    evaluations += 1
                    if c + 1e-12 < best_c:
                        best, best_c = cand, c
                        history.append(best_c)
                        sched = decode(inst, best, validate=False)
                        evaluations += 1
                        break
                else:
                    continue
                break

    
    # 7) Critical sequence reinsertion + kick-reopt rounds
    for n_move in (1, 2):
        left = cfg.max_evaluations - evaluations
        if left < 200:
            break
        cand, c, u = _reinsert_critical_ops(inst, best, rng, min(left, 12000), n_ops_move=n_move)
        evaluations += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            history.append(best_c)
    for _ in range(6):
        left = cfg.max_evaluations - evaluations
        if left < 300:
            break
        cand, c, u = _kick_reopt(inst, best, rng, min(left, 20000))
        evaluations += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            history.append(best_c)
        else:
            # also keep near-elite in pool for path-relink already done; continue kicks
            pass
    left = cfg.max_evaluations - evaluations
    if left > 40:
        cand, c, u = _empty_travel_repair(inst, best, rng, passes=6)
        evaluations += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            history.append(best_c)

    return LNSResult(
        best_cmax=float(best_c),
        best=best,
        history=history,
        evaluations=evaluations,
        seed=cfg.seed,
        accepted_moves=len(history),
    )
