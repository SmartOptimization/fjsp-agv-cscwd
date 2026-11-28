"""LNS v2: bootstrap LNS v1, then SA + job-consolidation / block-slack destroy.

Guarantees best_cmax <= LNS v1 under the shared warmstart+v1 segment when
v1_budget is spent first. Same decoder semantics. Not Han official.
"""

from __future__ import annotations

import math
import time
import random
from collections import Counter, defaultdict
from dataclasses import dataclass

from .critical import critical_operations
from .decoder import Chromosome, current_agv_mode, decode
from .ga_v0 import random_chromosome
from .instance import FJSPAGVInstance
from .lns_v0 import LNSResult
from .lns_v1 import (
    LNS1Config,
    _critical_destroy_repair,
    _exhaustive_one_critical_op,
    _greedy_linked_repair,
    _intensify_critical_sequence,
    _pairwise_critical_exchange,
    _reinsert_two_critical,
    _relocate_critical_in_sequence,
    _seq_positions_for_globals,
    run_lns_v1,
)


@dataclass
class LNS2Config:
    seed: int = 42
    max_evaluations: int = 40000
    max_wall_s: float | None = None
    # v1 bootstrap budget (includes GA warmstart evals)
    v1_budget: int = 10000
    ga_warmstart: bool = True
    warm_pop: int = 50
    warm_gen: int = 80
    destroy_frac: float = 0.38
    critical_bias: float = 0.88
    repair_passes: int = 4
    # SA
    sa_t0: float = 6.0
    sa_cool: float = 0.998
    # Diversified restart every this many stagnant outer steps
    restart_stagnate: int = 18


def _eval_sched(inst, chrom):
    return decode(inst, chrom, validate=False)


def _job_globals(inst: FJSPAGVInstance) -> dict[int, list[int]]:
    d: dict[int, list[int]] = defaultdict(list)
    for op in inst.operations:
        d[op.job_id].append(op.global_index)
    return dict(d)


def _wait_scores(sched):
    scores = {}
    for e in sched.events:
        ready = max(e.job_ready, e.machine_ready, e.transport_finish)
        scores[e.global_index] = max(0.0, e.start - ready) + 0.25 * float(e.empty_travel)
    return scores


def _block_slack_destroy(inst, chrom, rng, k: int, critical_bias: float) -> set[int]:
    sched = _eval_sched(inst, chrom)
    n = inst.n_ops
    k = min(max(2, k), n)
    crit = list(sched.critical_globals)
    pos = sorted(critical_operations(sched).critical_seq_pos)
    destroyed: set[int] = set()
    if pos:
        start = rng.choice(pos)
        width = max(2, min(k, max(2, len(pos))))
        lo = max(0, start - rng.randint(0, width // 2))
        hi = min(len(chrom.op_sequence), lo + width)
        counts = [0] * inst.n_jobs
        for p, job_id in enumerate(chrom.op_sequence):
            op = inst.jobs[job_id - 1].operations[counts[job_id - 1]]
            counts[job_id - 1] += 1
            if lo <= p < hi:
                destroyed.add(op.global_index)
    if crit:
        for g in rng.sample(crit, min(len(crit), max(1, int(round(critical_bias * k))))):
            destroyed.add(g)
    waits = _wait_scores(sched)
    for g in sorted(range(n), key=lambda x: waits.get(x, 0.0), reverse=True):
        if len(destroyed) >= k:
            break
        destroyed.add(g)
    return set(list(destroyed)[:k]) if len(destroyed) > k else destroyed


def _job_consolidate_destroy(inst, chrom, rng, jg: dict[int, list[int]]) -> set[int]:
    """Destroy all ops of 1–3 jobs (prefer critical jobs) for consolidation."""
    sched = _eval_sched(inst, chrom)
    crit = set(sched.critical_globals)
    job_score = {
        jid: sum(1 for g in gs if g in crit) + 0.1 * len(gs) for jid, gs in jg.items()
    }
    jobs = list(jg.keys())
    jobs.sort(key=lambda j: job_score[j], reverse=True)
    n_pick = min(len(jobs), rng.randint(1, min(3, len(jobs))))
    # Soft preference for high-score jobs
    picked: list[int] = []
    pool = jobs[:]
    for _ in range(n_pick):
        if not pool:
            break
        weights = [max(0.05, job_score[j]) for j in pool]
        total = sum(weights)
        r = rng.random() * total
        acc = 0.0
        choice = pool[0]
        for j, w in zip(pool, weights):
            acc += w
            if acc >= r:
                choice = j
                break
        picked.append(choice)
        pool.remove(choice)
    destroyed: set[int] = set()
    for j in picked:
        destroyed.update(jg[j])
    # sprinkle a few extras
    extra_n = min(3, inst.n_ops - len(destroyed))
    if extra_n > 0:
        remain = [g for g in range(inst.n_ops) if g not in destroyed]
        destroyed.update(rng.sample(remain, min(extra_n, len(remain))))
    return destroyed


def _apply_job_consolidation(inst, mach: list[int], jobs: list[int], jg, rng) -> None:
    for jid in jobs:
        gs = jg[jid]
        votes: Counter = Counter()
        for g in gs:
            for m in inst.operations[g].machines():
                votes[m] += 1
        if not votes:
            continue
        # Sometimes pick 2nd/3rd most common for diversification
        ranked = [m for m, _ in votes.most_common()]
        if rng.random() < 0.55:
            mid = ranked[0]
        else:
            mid = rng.choice(ranked[: min(3, len(ranked))])
        for g in gs:
            if mid in inst.operations[g].machines():
                mach[g] = mid
            else:
                # keep eligible; prefer machines that appear in votes
                opts = inst.operations[g].machines()
                preferred = [m for m in ranked if m in opts]
                mach[g] = preferred[0] if preferred else rng.choice(opts)


def _multi_order_polish(inst, chrom, focus, rng, budget, passes, repair_mode: str = "joint"):
    best, best_c = chrom, _eval_sched(inst, chrom).cmax
    used = 1
    if budget <= used or not focus:
        return best, best_c, used
    per = max(1, (budget - used) // max(1, passes))
    for _ in range(passes):
        left = min(per, budget - used)
        if left <= 1:
            break
        cand, c, u = _greedy_linked_repair(inst, best, focus, rng, left, repair_mode=repair_mode)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
    return best, best_c, used


def _adjacent_swap_polish(inst, chrom, rng, budget, trials=80):
    best, best_c = chrom, _eval_sched(inst, chrom).cmax
    used = 1
    pairs = [(i, i + 1) for i in range(len(chrom.op_sequence) - 1)]
    rng.shuffle(pairs)
    for i, j in pairs[:trials]:
        if used >= budget:
            break
        s = list(best.op_sequence)
        s[i], s[j] = s[j], s[i]
        trial = Chromosome(tuple(s), best.machine_assign, best.agv_assign)
        counts = [0] * inst.n_jobs
        destroyed = set()
        for p, job_id in enumerate(trial.op_sequence):
            op = inst.jobs[job_id - 1].operations[counts[job_id - 1]]
            counts[job_id - 1] += 1
            if p in (i, j):
                destroyed.add(op.global_index)
        left = budget - used
        polished, c, u = _greedy_linked_repair(inst, trial, destroyed, rng, max(1, left))
        used += u
        if c + 1e-12 < best_c:
            best, best_c = polished, c
    return best, best_c, used


def _v2_destroy_repair(inst, chrom, rng, cfg: LNS2Config, budget: int, jg, mode: str):
    n = inst.n_ops
    frac = cfg.destroy_frac * (0.7 + 0.6 * rng.random())
    k = max(2, int(round(frac * n)))
    mach = list(chrom.machine_assign)
    seq = list(chrom.op_sequence)
    agv = list(chrom.agv_assign)

    if mode == "job_consol":
        destroyed = _job_consolidate_destroy(inst, chrom, rng, jg)
        # infer which jobs were fully targeted
        touched_jobs = []
        for jid, gs in jg.items():
            if gs and all(g in destroyed for g in gs):
                touched_jobs.append(jid)
        if not touched_jobs:
            touched_jobs = rng.sample(list(jg.keys()), min(2, len(jg)))
        _apply_job_consolidation(inst, mach, touched_jobs, jg, rng)
        # randomize a few destroyed machines further
        for g in list(destroyed):
            if rng.random() < 0.25:
                opts = inst.operations[g].machines()
                mach[g] = rng.choice(opts)
    elif mode == "block":
        destroyed = _block_slack_destroy(inst, chrom, rng, k, cfg.critical_bias)
        for g in destroyed:
            opts = inst.operations[g].machines()
            choices = [m for m in opts if m != mach[g]] or opts
            mach[g] = rng.choice(choices)
    else:  # random / large
        destroyed = set(rng.sample(range(n), min(k, n)))
        for g in destroyed:
            mach[g] = rng.choice(inst.operations[g].machines())

    # sequence moves
    n_reloc = 1 + (1 if rng.random() < 0.55 else 0) + (1 if rng.random() < 0.25 else 0)
    for _ in range(n_reloc):
        seq = _relocate_critical_in_sequence(inst, seq, destroyed, rng)
    if mode == "job_consol" and rng.random() < 0.35:
        # mild shuffle of a contiguous window
        if len(seq) >= 4:
            a = rng.randrange(0, len(seq) - 2)
            b = min(len(seq), a + rng.randint(2, min(6, len(seq) - a)))
            window = seq[a:b]
            rng.shuffle(window)
            seq[a:b] = window

    tmp = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    if current_agv_mode() != "dynamic":
        for i in _seq_positions_for_globals(inst, tmp, destroyed):
            if rng.random() < 0.7:
                cur = agv[i]
                choices = [a for a in range(1, inst.n_agvs + 1) if a != cur] or list(
                    range(1, inst.n_agvs + 1)
                )
                agv[i] = rng.choice(choices)

    cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    pre = 1 if mode in ("job_consol", "block") else 0
    polish_budget = max(0, min(budget - pre, 40 + 12 * len(destroyed)))
    if polish_budget <= 0:
        return cand, float("inf"), pre
    out_c, out_sc, used = _multi_order_polish(inst, cand, destroyed, rng, polish_budget, cfg.repair_passes)
    return out_c, out_sc, used + pre


def _intensify(inst, best, best_c, rng, budget):
    used = 0
    improves = 0
    if budget < 20:
        return best, best_c, used, improves
    sched = _eval_sched(inst, best)
    used += 1
    crit = list(sched.critical_globals)
    rng.shuffle(crit)
    for g in crit[: min(12, len(crit))]:
        left = budget - used
        if left < 12:
            break
        cand, c, u = _exhaustive_one_critical_op(inst, best, g, left)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            improves += 1
            sched = _eval_sched(inst, best)
            used += 1
            crit = list(sched.critical_globals)
            rng.shuffle(crit)
    left = budget - used
    if left > 30:
        cand, c, u = _adjacent_swap_polish(inst, best, rng, left, trials=120)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            improves += 1
    left = budget - used
    if left > 40:
        cand, c, u = _pairwise_critical_exchange(inst, best, rng, left, max_pairs=100)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            improves += 1
    left = budget - used
    if left > 40:
        cand, c, u = _reinsert_two_critical(inst, best, rng, left, samples=180)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            improves += 1
    left = budget - used
    if left > 25:
        cand, c, u = _intensify_critical_sequence(inst, best, rng, left, max_moves=14)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            improves += 1
    left = budget - used
    if left > 20:
        focus = set(_eval_sched(inst, best).critical_globals)
        cand, c, u = _multi_order_polish(inst, best, focus, rng, left, passes=5)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            improves += 1
    return best, best_c, used, improves


def _diversified_restart(inst, rng, budget, jg):
    """Random chromosome + job consolidation polish."""
    chrom = random_chromosome(inst, rng)
    used = 0
    # try consolidating every job once
    mach = list(chrom.machine_assign)
    jobs = list(jg.keys())
    rng.shuffle(jobs)
    _apply_job_consolidation(inst, mach, jobs, jg, rng)
    chrom = Chromosome(chrom.op_sequence, tuple(mach), chrom.agv_assign)
    focus = set(range(inst.n_ops))
    cand, c, u = _multi_order_polish(
        inst, chrom, focus, rng, max(20, min(budget, 200)), passes=3
    )
    used += u
    return cand, c, used


def run_lns_v2(inst: FJSPAGVInstance, config: LNS2Config | None = None) -> LNSResult:
    cfg = config or LNS2Config()
    rng = random.Random(cfg.seed)
    jg = _job_globals(inst)
    t_wall0 = time.perf_counter()

    v1_budget = min(cfg.v1_budget, cfg.max_evaluations)
    # Match LNS-v1 multiseed defaults exactly so elite is never worse than v1
    # under the same seed/budget (v2-only destroy_frac/bias apply after bootstrap).
    v1 = run_lns_v1(
        inst,
        LNS1Config(
            seed=cfg.seed,
            max_evaluations=v1_budget,
            ga_warmstart=cfg.ga_warmstart,
            warm_pop=cfg.warm_pop,
            warm_gen=cfg.warm_gen,
            critical_bias=0.9,
            destroy_frac=0.35,
            greedy_repair=True,
            sequence_perturb=True,
            random_destroy_prob=0.15,
        ),
    )
    best = v1.best
    best_c = v1.best_cmax
    evaluations = v1.evaluations
    accepted = v1.accepted_moves
    history = list(v1.history)

    cur = best
    cur_c = best_c
    T = cfg.sa_t0

    v1cfg = LNS1Config(
        seed=cfg.seed,
        destroy_frac=cfg.destroy_frac,
        critical_bias=cfg.critical_bias,
        greedy_repair=True,
        sequence_perturb=True,
        random_destroy_prob=0.18,
        ga_warmstart=False,
    )

    stagnate = 0
    toggle = 0
    # If the warm start already exhausted the wall-time budget, return the
    # best evaluated solution without starting the main loop.
    if cfg.max_wall_s is not None and (time.perf_counter() - t_wall0) >= cfg.max_wall_s:
        return LNSResult(
            best_cmax=float(best_c),
            best=best,
            history=history,
            evaluations=evaluations,
            accepted_moves=accepted,
            seed=cfg.seed,
        )
    while evaluations < cfg.max_evaluations:
        left = cfg.max_evaluations - evaluations
        if left < 8:
            break
        if cfg.max_wall_s is not None and (time.perf_counter() - t_wall0) >= cfg.max_wall_s:
            break
        toggle += 1
        mode_roll = toggle % 5
        if mode_roll in (0, 2):
            mode = "job_consol"
            cand, c, used = _v2_destroy_repair(inst, cur, rng, cfg, left, jg, mode)
        elif mode_roll == 1:
            cand, c, used = _v2_destroy_repair(inst, cur, rng, cfg, left, jg, "block")
        elif mode_roll == 3:
            cand, c, used, _ = _critical_destroy_repair(inst, cur, rng, v1cfg, left)
        else:
            cand, c, used = _v2_destroy_repair(inst, cur, rng, cfg, left, jg, "random")
        evaluations += used

        accept = False
        if c + 1e-12 < cur_c:
            accept = True
        else:
            d = c - cur_c
            if T > 1e-12 and d < 50 and rng.random() < math.exp(-d / max(T, 1e-12)):
                accept = True
        if accept:
            cur, cur_c = cand, c
            accepted += 1
            if c + 1e-12 < best_c:
                best, best_c = cand, c
                history.append(best_c)
                stagnate = 0
            else:
                stagnate += 1
        else:
            stagnate += 1

        T *= cfg.sa_cool

        # periodic full job-consolidation sweep on elite
        left = cfg.max_evaluations - evaluations
        if left > 80 and stagnate > 0 and stagnate % 5 == 0:
            mach = list(best.machine_assign)
            jobs = list(jg.keys())
            rng.shuffle(jobs)
            _apply_job_consolidation(inst, mach, jobs, jg, rng)
            trial = Chromosome(best.op_sequence, tuple(mach), best.agv_assign)
            focus = set()
            for j in jobs:
                focus.update(jg[j])
            cand, c, u = _multi_order_polish(
                inst, trial, focus, rng, min(left, 300), passes=4
            )
            evaluations += u
            if c + 1e-12 < best_c:
                best, best_c = cand, c
                cur, cur_c = best, best_c
                history.append(best_c)
                accepted += 1
                stagnate = 0

        # intensify on elite periodically
        left = cfg.max_evaluations - evaluations
        if left > 40 and stagnate > 0 and stagnate % 3 == 0:
            best, best_c, u, imp = _intensify(inst, best, best_c, rng, min(left, 800))
            evaluations += u
            if imp:
                accepted += imp
                history.append(best_c)
                cur, cur_c = best, best_c
                stagnate = 0

        # diversified restart from random when stuck
        left = cfg.max_evaluations - evaluations
        if left > 100 and stagnate >= cfg.restart_stagnate:
            rcand, rc, ru = _diversified_restart(inst, rng, min(left, 250), jg)
            evaluations += ru
            stagnate = 0
            # SA-accept restart into current
            if rc + 1e-12 < best_c:
                best, best_c = rcand, rc
                history.append(best_c)
                cur, cur_c = best, best_c
                accepted += 1
            elif rc + 1e-12 < cur_c or (
                T > 1e-9 and rng.random() < math.exp(-(rc - cur_c) / max(T, 1e-9))
            ):
                cur, cur_c = rcand, rc
                accepted += 1
            # mild reheat
            T = max(T, cfg.sa_t0 * 0.35)

    left = cfg.max_evaluations - evaluations
    if left > 40:
        best, best_c, u, imp = _intensify(inst, best, best_c, rng, left)
        evaluations += u
        accepted += imp
        if imp:
            history.append(best_c)

    _ = critical_operations(_eval_sched(inst, best))
    return LNSResult(
        best_cmax=float(best_c),
        best=best,
        history=history,
        evaluations=evaluations,
        seed=cfg.seed,
        accepted_moves=accepted,
    )
