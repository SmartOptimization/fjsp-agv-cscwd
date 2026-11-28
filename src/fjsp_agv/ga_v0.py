"""Minimal single-objective GA for FJSP-AGV makespan (no dual-population).

Operators inspired by the third-party NSGA-II-FJSP-AGVs reference (POX / UX /
swap-insert mutation) but only optimize Cmax. Not Han 2024 official.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable

from .decoder import Chromosome, current_agv_mode, decode
from .instance import FJSPAGVInstance


@dataclass
class GAConfig:
    pop_size: int = 40
    n_gen: int = 50
    crossover_rate: float = 0.9
    mutation_rate: float = 0.2
    tournament_k: int = 2
    seed: int = 0
    elite: int = 1


@dataclass
class GAResult:
    best_cmax: float
    best: Chromosome
    history: list[float]
    evaluations: int
    seed: int


def random_chromosome(inst: FJSPAGVInstance, rng: random.Random) -> Chromosome:
    seq = list(inst.work)
    rng.shuffle(seq)
    machines: list[int] = []
    for op in inst.operations:
        machines.append(rng.choice(op.machines()))
    agvs = [rng.randint(1, inst.n_agvs) for _ in range(inst.n_ops)]
    return Chromosome(tuple(seq), tuple(machines), tuple(agvs))


def _pox(p1: list[int], p2: list[int], rng: random.Random) -> tuple[list[int], list[int]]:
    jobs = list(set(p1))
    if not jobs:
        return p1[:], p2[:]
    k = rng.randint(0, len(jobs) - 1)
    set1 = set(jobs[: k + 1])
    c1 = [-1] * len(p1)
    c2 = [-1] * len(p2)
    fill1: list[int] = []
    fill2: list[int] = []
    for i in range(len(p1)):
        if p1[i] in set1:
            c1[i] = p1[i]
        else:
            fill2.append(p1[i])
        if p2[i] in set1:
            c2[i] = p2[i]
        else:
            fill1.append(p2[i])
    fi = 0
    fj = 0
    for i in range(len(p1)):
        if c1[i] == -1:
            c1[i] = fill1[fi]
            fi += 1
        if c2[i] == -1:
            c2[i] = fill2[fj]
            fj += 1
    return c1, c2


def _ux(p1: list[int], p2: list[int], rng: random.Random) -> tuple[list[int], list[int]]:
    c1, c2 = p1[:], p2[:]
    for i in range(len(p1)):
        if rng.random() < 0.5:
            c1[i], c2[i] = c2[i], c1[i]
    return c1, c2


def _mutate(inst: FJSPAGVInstance, chrom: Chromosome, rng: random.Random) -> Chromosome:
    seq = list(chrom.op_sequence)
    mach = list(chrom.machine_assign)
    agv = list(chrom.agv_assign)
    if len(seq) >= 2:
        i, j = sorted(rng.sample(range(len(seq)), 2))
        val = seq.pop(j)
        seq.insert(i, val)
    g = rng.randrange(len(mach))
    mach[g] = rng.choice(inst.operations[g].machines())
    if current_agv_mode() != "dynamic":
        a = rng.randrange(len(agv))
        agv[a] = rng.randint(1, inst.n_agvs)
    return Chromosome(tuple(seq), tuple(mach), tuple(agv))


def _tournament(
    pop: list[tuple[Chromosome, float]], k: int, rng: random.Random
) -> Chromosome:
    picks = rng.sample(pop, min(k, len(pop)))
    picks.sort(key=lambda x: x[1])
    return picks[0][0]


def run_ga(
    inst: FJSPAGVInstance,
    config: GAConfig | None = None,
    *,
    eval_fn: Callable[[FJSPAGVInstance, Chromosome], float] | None = None,
) -> GAResult:
    cfg = config or GAConfig()
    rng = random.Random(cfg.seed)
    evaluate = eval_fn or (lambda i, c: decode(i, c).cmax)

    pop_chroms = [random_chromosome(inst, rng) for _ in range(cfg.pop_size)]
    pop = [(c, evaluate(inst, c)) for c in pop_chroms]
    evaluations = len(pop)
    history: list[float] = []

    for _gen in range(cfg.n_gen):
        pop.sort(key=lambda x: x[1])
        history.append(pop[0][1])
        next_pop: list[tuple[Chromosome, float]] = pop[: max(cfg.elite, 0)]

        while len(next_pop) < cfg.pop_size:
            p1 = _tournament(pop, cfg.tournament_k, rng)
            p2 = _tournament(pop, cfg.tournament_k, rng)
            if rng.random() < cfg.crossover_rate:
                s1, s2 = _pox(list(p1.op_sequence), list(p2.op_sequence), rng)
                m1, m2 = _ux(list(p1.machine_assign), list(p2.machine_assign), rng)
                if current_agv_mode() == "dynamic":
                    a1, a2 = list(p1.agv_assign), list(p2.agv_assign)
                else:
                    a1, a2 = _ux(list(p1.agv_assign), list(p2.agv_assign), rng)
                c1 = Chromosome(tuple(s1), tuple(m1), tuple(a1))
                c2 = Chromosome(tuple(s2), tuple(m2), tuple(a2))
            else:
                c1, c2 = p1, p2
            if rng.random() < cfg.mutation_rate:
                c1 = _mutate(inst, c1, rng)
            if rng.random() < cfg.mutation_rate:
                c2 = _mutate(inst, c2, rng)
            for c in (c1, c2):
                if len(next_pop) >= cfg.pop_size:
                    break
                fit = evaluate(inst, c)
                evaluations += 1
                next_pop.append((c, fit))
        pop = next_pop

    pop.sort(key=lambda x: x[1])
    history.append(pop[0][1])
    best_c, best_f = pop[0]
    return GAResult(
        best_cmax=float(best_f),
        best=best_c,
        history=history,
        evaluations=evaluations,
        seed=cfg.seed,
    )
