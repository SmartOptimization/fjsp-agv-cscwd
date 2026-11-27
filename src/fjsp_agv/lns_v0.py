"""Machine–AGV linked LNS/ILS v0 for FJSP-AGV makespan.

Destroy jointly perturbs machine genes and AGV genes (optional sequence
relocate). Repair = random re-sample + optional linked first-improvement
polish on the destroyed set. Reuses the deterministic decoder.
Not Han 2024 official; single-objective Cmax only.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from .decoder import Chromosome, decode
from .ga_v0 import random_chromosome
from .instance import FJSPAGVInstance


@dataclass
class LNSConfig:
    seed: int = 42
    max_evaluations: int = 4000
    n_init_random: int = 50
    destroy_frac: float = 0.3
    destroy_min: int = 2
    sequence_perturb: bool = True
    polish: bool = True
    # If True, spend part of the budget on a short GA, then linked LNS from that elite.
    ga_warmstart: bool = False
    warm_pop: int = 30
    warm_gen: int = 40


@dataclass
class LNSResult:
    best_cmax: float
    best: Chromosome
    history: list[float]
    evaluations: int
    seed: int
    accepted_moves: int


def _eval(inst: FJSPAGVInstance, chrom: Chromosome) -> float:
    return decode(inst, chrom, validate=False).cmax


def _seq_positions_for_globals(
    inst: FJSPAGVInstance, chrom: Chromosome, globals_: set[int]
) -> list[int]:
    counts = [0] * inst.n_jobs
    pos: list[int] = []
    for i, job_id in enumerate(chrom.op_sequence):
        j = job_id - 1
        op = inst.jobs[j].operations[counts[j]]
        counts[j] += 1
        if op.global_index in globals_:
            pos.append(i)
    return pos


def _linked_destroy(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    rng: random.Random,
    *,
    destroy_frac: float,
    destroy_min: int,
    sequence_perturb: bool,
) -> tuple[Chromosome, set[int]]:
    n = inst.n_ops
    k = max(destroy_min, int(round(destroy_frac * n)))
    k = min(k, n)
    destroyed = set(rng.sample(range(n), k))

    seq = list(chrom.op_sequence)
    mach = list(chrom.machine_assign)
    agv = list(chrom.agv_assign)

    for g in destroyed:
        mach[g] = rng.choice(inst.operations[g].machines())

    if sequence_perturb and n >= 2:
        i, j = sorted(rng.sample(range(n), 2))
        val = seq.pop(j)
        seq.insert(i, val)

    tmp = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    for i in _seq_positions_for_globals(inst, tmp, destroyed):
        agv[i] = rng.randint(1, inst.n_agvs)

    return Chromosome(tuple(seq), tuple(mach), tuple(agv)), destroyed


def _linked_polish(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    destroyed: set[int],
    rng: random.Random,
    eval_budget_left: int,
) -> tuple[Chromosome, float, int]:
    """First-improvement linked machine×AGV polish on destroyed ops. Returns chrom, cmax, evals_used."""
    best = chrom
    best_c = _eval(inst, best)
    used = 1
    if eval_budget_left <= used:
        return best, best_c, used

    order = list(destroyed)
    rng.shuffle(order)
    for g in order:
        if used >= eval_budget_left:
            break
        positions = _seq_positions_for_globals(inst, best, {g})
        if not positions:
            continue
        sp = positions[0]
        base_m = list(best.machine_assign)
        base_a = list(best.agv_assign)
        machines = list(inst.operations[g].machines())
        rng.shuffle(machines)
        agvs = list(range(1, inst.n_agvs + 1))
        rng.shuffle(agvs)
        moved = False
        for mid in machines:
            for aid in agvs:
                if used >= eval_budget_left:
                    break
                if mid == base_m[g] and aid == base_a[sp]:
                    continue
                trial_m = base_m[:]
                trial_a = base_a[:]
                trial_m[g] = mid
                trial_a[sp] = aid
                trial = Chromosome(best.op_sequence, tuple(trial_m), tuple(trial_a))
                c = _eval(inst, trial)
                used += 1
                if c + 1e-12 < best_c:
                    best, best_c = trial, c
                    moved = True
                    break
            if moved or used >= eval_budget_left:
                break
    return best, best_c, used


def run_lns(inst: FJSPAGVInstance, config: LNSConfig | None = None) -> LNSResult:
    cfg = config or LNSConfig()
    rng = random.Random(cfg.seed)

    evaluations = 0
    if cfg.ga_warmstart:
        from .ga_v0 import GAConfig, run_ga

        warm = run_ga(
            inst,
            GAConfig(
                pop_size=cfg.warm_pop,
                n_gen=cfg.warm_gen,
                seed=cfg.seed,
                crossover_rate=0.9,
                mutation_rate=0.2,
            ),
        )
        best = warm.best
        best_c = warm.best_cmax
        evaluations += warm.evaluations
    else:
        best = random_chromosome(inst, rng)
        best_c = _eval(inst, best)
        evaluations = 1
        for _ in range(max(0, cfg.n_init_random - 1)):
            if evaluations >= cfg.max_evaluations:
                break
            chrom = random_chromosome(inst, rng)
            c = _eval(inst, chrom)
            evaluations += 1
            if c < best_c:
                best, best_c = chrom, c

    history = [best_c]
    accepted = 0

    while evaluations < cfg.max_evaluations:
        cand, destroyed = _linked_destroy(
            inst,
            best,
            rng,
            destroy_frac=cfg.destroy_frac,
            destroy_min=cfg.destroy_min,
            sequence_perturb=cfg.sequence_perturb,
        )
        if cfg.polish:
            left = cfg.max_evaluations - evaluations
            cand, c, used = _linked_polish(inst, cand, destroyed, rng, left)
            evaluations += used
        else:
            c = _eval(inst, cand)
            evaluations += 1

        if c + 1e-12 < best_c:
            best, best_c = cand, c
            accepted += 1
            history.append(best_c)
        elif evaluations % 50 == 0:
            history.append(best_c)
        # Never accept worsening moves (esp. important after GA warmstart).

    return LNSResult(
        best_cmax=float(best_c),
        best=best,
        history=history,
        evaluations=evaluations,
        seed=cfg.seed,
        accepted_moves=accepted,
    )


def run_ils(
    inst: FJSPAGVInstance,
    *,
    seed: int = 42,
    max_evaluations: int = 4000,
) -> LNSResult:
    return run_lns(
        inst,
        LNSConfig(seed=seed, max_evaluations=max_evaluations, polish=True),
    )
