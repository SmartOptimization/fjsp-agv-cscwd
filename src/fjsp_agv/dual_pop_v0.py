"""Light dual-population GA+LNS hybrid (machine pop + AGV pop).

Inspired by the *idea* of dual-population collaboration [Han et al.], but this is
our own reimplementation on the shared travel-aware decoder. No Han numerical
claims; not an official dual-pop solver.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .decoder import Chromosome, decode
from .ga_v0 import GAConfig, random_chromosome, run_ga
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


@dataclass
class DualPopConfig:
    seed: int = 42
    max_evaluations: int = 200000
    pop_m: int = 24  # machine-oriented population
    pop_a: int = 24  # AGV-oriented population
    n_gen: int = 60
    exchange_every: int = 5
    n_exchange: int = 3
    # after dual-pop GA, intensify with LNS-v3 budget
    lns_budget: int = 120000
    v2_budget: int = 40000
    operator_roulette: bool = True


def _pox(p1, p2, rng, n_jobs):
    jobs = list(range(1, n_jobs + 1))
    keep = set(rng.sample(jobs, max(1, len(jobs) // 2)))
    child = [0] * len(p1)
    for i, j in enumerate(p1):
        if j in keep:
            child[i] = j
    fill = [j for j in p2 if j not in keep]
    k = 0
    for i in range(len(child)):
        if child[i] == 0:
            child[i] = fill[k]
            k += 1
    return child


def _mutate_machine(inst, mach, rng, rate=0.15):
    out = list(mach)
    for g in range(len(out)):
        if rng.random() < rate:
            out[g] = _travel_aware_machine_pick(inst, out, g, rng)
    return out


def _mutate_agv(agv, n_agvs, rng, rate=0.2):
    out = list(agv)
    for i in range(len(out)):
        if rng.random() < rate:
            out[i] = rng.randint(1, n_agvs)
    return out


def _eval(inst, chrom):
    return decode(inst, chrom, validate=False).cmax


def run_dual_pop_v0(inst: FJSPAGVInstance, config: DualPopConfig | None = None) -> LNSResult:
    cfg = config or DualPopConfig()
    rng = random.Random(cfg.seed)
    jg = _job_globals(inst)
    evaluations = 0
    history = []

    def new_ind(bias_machine=True):
        c = random_chromosome(inst, rng)
        mach = list(c.machine_assign)
        if bias_machine:
            jobs = list(jg.keys())
            rng.shuffle(jobs)
            _apply_job_consolidation(inst, mach, jobs[: max(1, len(jobs) // 2)], jg, rng)
            for g in range(inst.n_ops):
                if rng.random() < 0.5:
                    mach[g] = _travel_aware_machine_pick(inst, mach, g, rng)
        agv = list(c.agv_assign)
        if not bias_machine:
            agv = _mutate_agv(agv, inst.n_agvs, rng, rate=0.5)
        chrom = Chromosome(c.op_sequence, tuple(mach), tuple(agv))
        return chrom

    pop_m = [new_ind(True) for _ in range(cfg.pop_m)]
    pop_a = [new_ind(False) for _ in range(cfg.pop_a)]
    fit_m = [_eval(inst, c) for c in pop_m]
    fit_a = [_eval(inst, c) for c in pop_a]
    evaluations += len(pop_m) + len(pop_a)

    best_i = min(range(len(pop_m)), key=lambda i: fit_m[i])
    best = pop_m[best_i]
    best_c = fit_m[best_i]
    for i, f in enumerate(fit_a):
        if f + 1e-12 < best_c:
            best, best_c = pop_a[i], f
    history.append(best_c)

    def tournament(pop, fit):
        i, j = rng.randrange(len(pop)), rng.randrange(len(pop))
        return pop[i] if fit[i] <= fit[j] else pop[j]

    for gen in range(cfg.n_gen):
        if evaluations >= cfg.max_evaluations:
            break
        # Machine-oriented offspring: mutate machines more
        new_m, new_fm = [], []
        for _ in range(cfg.pop_m):
            p1 = tournament(pop_m, fit_m)
            p2 = tournament(pop_m, fit_m)
            seq = _pox(p1.op_sequence, p2.op_sequence, rng, inst.n_jobs)
            mach = [
                p1.machine_assign[g] if rng.random() < 0.5 else p2.machine_assign[g]
                for g in range(inst.n_ops)
            ]
            mach = _mutate_machine(inst, mach, rng, rate=0.25)
            agv = list(p1.agv_assign if rng.random() < 0.5 else p2.agv_assign)
            agv = _mutate_agv(agv, inst.n_agvs, rng, rate=0.08)
            child = Chromosome(tuple(seq), tuple(mach), tuple(agv))
            f = _eval(inst, child)
            evaluations += 1
            new_m.append(child)
            new_fm.append(f)
        # AGV-oriented offspring
        new_a, new_fa = [], []
        for _ in range(cfg.pop_a):
            p1 = tournament(pop_a, fit_a)
            p2 = tournament(pop_a, fit_a)
            seq = _pox(p1.op_sequence, p2.op_sequence, rng, inst.n_jobs)
            mach = list(p1.machine_assign if rng.random() < 0.7 else p2.machine_assign)
            if rng.random() < 0.15:
                mach = _mutate_machine(inst, mach, rng, rate=0.1)
            agv = [
                (p1.agv_assign[i] if rng.random() < 0.5 else p2.agv_assign[i])
                for i in range(len(p1.agv_assign))
            ]
            agv = _mutate_agv(agv, inst.n_agvs, rng, rate=0.35)
            child = Chromosome(tuple(seq), tuple(mach), tuple(agv))
            f = _eval(inst, child)
            evaluations += 1
            new_a.append(child)
            new_fa.append(f)

        # Elitism merge
        comb_m = list(zip(fit_m + new_fm, pop_m + new_m))
        comb_m.sort(key=lambda x: x[0])
        fit_m = [x[0] for x in comb_m[: cfg.pop_m]]
        pop_m = [x[1] for x in comb_m[: cfg.pop_m]]
        comb_a = list(zip(fit_a + new_fa, pop_a + new_a))
        comb_a.sort(key=lambda x: x[0])
        fit_a = [x[0] for x in comb_a[: cfg.pop_a]]
        pop_a = [x[1] for x in comb_a[: cfg.pop_a]]

        # Exchange elites between pops (Han-inspired collaboration)
        if (gen + 1) % cfg.exchange_every == 0:
            for k in range(min(cfg.n_exchange, cfg.pop_m, cfg.pop_a)):
                # inject machine elite's machines into AGV individual
                m_elite = pop_m[k]
                a_ind = pop_a[-(k + 1)]
                hybrid = Chromosome(a_ind.op_sequence, m_elite.machine_assign, a_ind.agv_assign)
                fh = _eval(inst, hybrid)
                evaluations += 1
                if fh + 1e-12 < fit_a[-(k + 1)]:
                    pop_a[-(k + 1)], fit_a[-(k + 1)] = hybrid, fh
                # inject AGV elite's AGVs into machine individual
                a_elite = pop_a[k]
                m_ind = pop_m[-(k + 1)]
                hybrid2 = Chromosome(m_ind.op_sequence, m_ind.machine_assign, a_elite.agv_assign)
                fh2 = _eval(inst, hybrid2)
                evaluations += 1
                if fh2 + 1e-12 < fit_m[-(k + 1)]:
                    pop_m[-(k + 1)], fit_m[-(k + 1)] = hybrid2, fh2
            # re-sort
            comb_m = sorted(zip(fit_m, pop_m), key=lambda x: x[0])
            fit_m = [x[0] for x in comb_m]
            pop_m = [x[1] for x in comb_m]
            comb_a = sorted(zip(fit_a, pop_a), key=lambda x: x[0])
            fit_a = [x[0] for x in comb_a]
            pop_a = [x[1] for x in comb_a]

        cur = min(fit_m[0], fit_a[0])
        champ = pop_m[0] if fit_m[0] <= fit_a[0] else pop_a[0]
        if cur + 1e-12 < best_c:
            best, best_c = champ, cur
            history.append(best_c)

    # Operator-roulette LNS intensification from dual-pop elite
    left = cfg.max_evaluations - evaluations
    lns_budget = min(cfg.lns_budget, max(0, left))
    if lns_budget > 5000:
        # Seed LNS with dual-pop elite via a warm custom path: run_lns_v3 from
        # matched seed but replace bootstrap by injecting elite into pool through
        # a short v3 with high restarts; then continue roulette ruin.
        # Practical: call run_lns_v3 with same seed for reproducibility, then
        # extra roulette from dual elite.
        v3 = run_lns_v3(
            inst,
            LNS3Config(
                seed=cfg.seed,
                max_evaluations=lns_budget,
                v2_budget=min(cfg.v2_budget, lns_budget),
                v1_budget=min(10000, lns_budget),
                warm_pop=50,
                warm_gen=80,
                pool_size=14,
                n_extra_random=8,
                n_restarts=5,
                restart_stagnate=30,
                use_empty_travel=True,
                use_crit_rebind=True,
                sa_t0=14.0,
                destroy_frac_max=0.99,
            ),
        )
        evaluations += v3.evaluations
        if v3.best_cmax + 1e-12 < best_c:
            best, best_c = v3.best, v3.best_cmax
            history.extend(v3.history)
        # Roulette from best of (dual elite, v3)
        if cfg.operator_roulette:
            rng2 = random.Random(cfg.seed + 99991)
            T = 12.0
            stagnate = 0
            elite, elite_c = best, best_c
            work = best
            while evaluations < cfg.max_evaluations:
                left = cfg.max_evaluations - evaluations
                if left < 20:
                    break
                pick = rng2.random()
                if pick < 0.28:
                    frac, aw, et = 0.4, True, False
                elif pick < 0.5:
                    frac, aw, et = 0.55, False, True
                elif pick < 0.7:
                    frac, aw, et = 0.75, True, True
                elif pick < 0.85:
                    frac, aw, et = 0.9, True, True
                else:
                    frac, aw, et = 0.35, True, True
                parent = work if rng2.random() < 0.65 else elite
                cand, c, used = _ruin_recreate(
                    inst, parent, rng2, jg, left, frac, 4,
                    allow_agv_wait=aw,
                    allow_empty_travel=et,
                )
                evaluations += used
                if c + 1e-12 < elite_c:
                    elite, elite_c = cand, c
                    work = cand
                    history.append(elite_c)
                    stagnate = 0
                elif T > 1e-12 and c - elite_c < 50 and rng2.random() < math.exp(-(c - elite_c) / max(T, 1e-12)):
                    work = cand
                    stagnate += 1
                else:
                    stagnate += 1
                T *= 0.998
                if stagnate > 0 and stagnate % 9 == 0 and evaluations < cfg.max_evaluations:
                    left = cfg.max_evaluations - evaluations
                    elite, elite_c, u, imp = _intensify_elite(
                        inst, elite, elite_c, rng2, min(left, 900), use_crit_rebind=True
                    )
                    evaluations += u
                    if imp:
                        work = elite
                        history.append(elite_c)
                        stagnate = 0
                if stagnate >= 45:
                    work = elite
                    stagnate = 0
                    T = max(T, 8.0)
            best, best_c = elite, elite_c

    return LNSResult(
        best_cmax=float(best_c),
        best=best,
        history=history,
        evaluations=evaluations,
        seed=cfg.seed,
        accepted_moves=len(history),
    )
