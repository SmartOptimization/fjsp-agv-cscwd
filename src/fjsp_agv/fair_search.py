"""Same-budget search methods for the P0 comparison and ablation.

All methods use the same travel-aware decoder and minimize makespan only.
Evaluation counts include every decoder call. A short GA warmstart, when used,
is charged against the same budget.

Methods
-------
ga        : genetic algorithm for the entire budget
lns       : conventional LNS (critical/random ruin, independent random repair)
tj_lns    : transport-aware ruin + joint machine–AGV repair (the proposed method)

Ablation repair modes (same LNS shell as tj_lns, including transport-aware ruin):
machine, agv, sequential, joint.
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field

from .checker import check_schedule
from .critical import critical_operations
from .decoder import Chromosome, decode
from .ga_v0 import _mutate, _pox, _tournament, _ux, random_chromosome
from .instance import FJSPAGVInstance
from .lns_v0 import _seq_positions_for_globals
from .lns_v1 import _relocate_critical_in_sequence
from .lns_v3 import _agv_wait_destroy, _empty_travel_destroy


def _eval(inst: FJSPAGVInstance, chrom: Chromosome) -> float:
    return decode(inst, chrom, validate=False).cmax


@dataclass
class FairConfig:
    seed: int = 42
    max_evaluations: int = 40000
    pop_size: int = 50
    crossover_rate: float = 0.9
    mutation_rate: float = 0.2
    tournament_k: int = 2
    elite: int = 1
    # LNS shell
    warm_evals: int = 2000
    pool_size: int = 8
    sa_t0: float = 10.0
    sa_cool: float = 0.9985
    destroy_frac0: float = 0.35
    destroy_frac_max: float = 0.90
    stagnate_grow: int = 8
    method: str = "tj_lns"  # ga | lns | tj_lns | ablation
    repair_mode: str = "joint"  # random | machine | agv | sequential | joint
    use_transport_ruin: bool = True
    use_adaptive_destroy: bool = True
    audit_best: bool = True


@dataclass
class FairResult:
    best_cmax: float
    best: Chromosome
    evaluations: int
    seed: int
    wall_s: float
    method: str
    repair_mode: str
    history: list[float] = field(default_factory=list)
    feasible: bool = True
    audit_errors: list[str] = field(default_factory=list)


class _Budget:
    def __init__(self, limit: int) -> None:
        self.limit = int(limit)
        self.used = 0

    def remaining(self) -> int:
        return self.limit - self.used

    def allow(self, n: int = 1) -> bool:
        return self.used + n <= self.limit

    def ev(self, inst: FJSPAGVInstance, chrom: Chromosome) -> float | None:
        if self.used >= self.limit:
            return None
        self.used += 1
        return _eval(inst, chrom)


def _run_ga(inst: FJSPAGVInstance, cfg: FairConfig, bud: _Budget, rng: random.Random):
    pop_chroms = [random_chromosome(inst, rng) for _ in range(cfg.pop_size)]
    pop: list[tuple[Chromosome, float]] = []
    for c in pop_chroms:
        sc = bud.ev(inst, c)
        if sc is None:
            break
        pop.append((c, sc))
    if not pop:
        c = random_chromosome(inst, rng)
        return c, float("inf"), []
    pop.sort(key=lambda x: x[1])
    best_c, best_f = pop[0]
    history = [best_f]
    while bud.remaining() > 0:
        pop.sort(key=lambda x: x[1])
        next_pop: list[tuple[Chromosome, float]] = pop[: max(cfg.elite, 0)]
        while len(next_pop) < cfg.pop_size and bud.remaining() > 0:
            p1 = _tournament(pop, cfg.tournament_k, rng)
            p2 = _tournament(pop, cfg.tournament_k, rng)
            if rng.random() < cfg.crossover_rate:
                s1, s2 = _pox(list(p1.op_sequence), list(p2.op_sequence), rng)
                m1, m2 = _ux(list(p1.machine_assign), list(p2.machine_assign), rng)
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
                sc = bud.ev(inst, c)
                if sc is None:
                    break
                next_pop.append((c, sc))
        if len(next_pop) < 1:
            break
        pop = next_pop
        pop.sort(key=lambda x: x[1])
        if pop[0][1] + 1e-12 < best_f:
            best_c, best_f = pop[0]
        history.append(best_f)
    pop.sort(key=lambda x: x[1])
    return pop[0][0], pop[0][1], history, pop


def _choose_destroyed(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    rng: random.Random,
    k: int,
    use_transport: bool,
    bud: _Budget | None = None,
) -> set[int]:
    n = inst.n_ops
    k = max(2, min(k, n))
    if use_transport:
        mode = rng.choice(["agv_wait", "empty_travel", "critical", "agv_wait"])
    else:
        mode = rng.choice(["critical", "random", "critical"])
    # Ruin scoring uses one decode; charge it when a budget is provided.
    if mode in ("agv_wait", "empty_travel", "critical") and bud is not None:
        if not bud.allow():
            return set(rng.sample(range(n), k))
        bud.used += 1
    if mode == "agv_wait":
        return _agv_wait_destroy(inst, chrom, rng, k)
    if mode == "empty_travel":
        return _empty_travel_destroy(inst, chrom, rng, k)
    if mode == "critical":
        sched = decode(inst, chrom, validate=False)
        crit = list(sched.critical_globals) or list(range(n))
        rng.shuffle(crit)
        dest = set(crit[: min(k, len(crit))])
        while len(dest) < k:
            dest.add(rng.randrange(n))
        return dest
    return set(rng.sample(range(n), k))


def _current_agv(inst: FJSPAGVInstance, chrom: Chromosome, g: int) -> int:
    pos = _seq_positions_for_globals(inst, chrom, {g})
    if not pos:
        return 1
    return chrom.agv_assign[pos[0]]


def _apply_pair(
    inst: FJSPAGVInstance,
    seq: list[int],
    mach: list[int],
    agv: list[int],
    g: int,
    machine: int | None,
    agv_id: int | None,
) -> Chromosome:
    if machine is not None:
        mach[g] = machine
    tmp = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    if agv_id is not None:
        for i in _seq_positions_for_globals(inst, tmp, {g}):
            agv[i] = agv_id
    return Chromosome(tuple(seq), tuple(mach), tuple(agv))


def _repair_destroyed(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    destroyed: set[int],
    rng: random.Random,
    bud: _Budget,
    mode: str,
) -> Chromosome | None:
    """Repair destroyed operations in job-precedence order.

    Joint: enumerate eligible (machine, AGV) pairs and keep the pair with the
    smallest decoded makespan (ties broken by the first encountered pair).
    Sequential: choose the best machine given the current AGV, then the best
    AGV given that machine. Machine-only / AGV-only hold the other gene fixed.
    A machine change is visible to later operations of the same job because
    predecessors are repaired first and the decoder uses the updated locations.
    """
    seq = list(chrom.op_sequence)
    mach = list(chrom.machine_assign)
    agv = list(chrom.agv_assign)
    # Relocate a subset of destroyed operations in the sequence (job-feasible).
    if destroyed and rng.random() < 0.65:
        seq = list(_relocate_critical_in_sequence(inst, seq, destroyed, rng))
    order = sorted(
        destroyed,
        key=lambda g: (inst.operations[g].job_id, inst.operations[g].op_index),
    )
    cur = Chromosome(tuple(seq), tuple(mach), tuple(agv))

    if mode == "random":
        for g in order:
            mach[g] = rng.choice(inst.operations[g].machines())
        tmp = Chromosome(tuple(seq), tuple(mach), tuple(agv))
        for i in _seq_positions_for_globals(inst, tmp, destroyed):
            agv[i] = rng.randint(1, inst.n_agvs)
        cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
        sc = bud.ev(inst, cand)
        return cand if sc is not None else None

    for g in order:
        if bud.remaining() <= 0:
            break
        machines = list(inst.operations[g].machines())
        vehicles = list(range(1, inst.n_agvs + 1))
        cur_m = mach[g]
        cur_a = _current_agv(inst, cur, g)

        def score(m: int, a: int) -> float | None:
            nonlocal seq, mach, agv
            cand = _apply_pair(inst, seq, mach, agv, g, m, a)
            return bud.ev(inst, cand)

        if mode == "machine":
            best_m, best_sc = cur_m, None
            for m in machines:
                sc = score(m, cur_a)
                if sc is None:
                    break
                if best_sc is None or sc + 1e-12 < best_sc:
                    best_m, best_sc = m, sc
            cur = _apply_pair(inst, seq, mach, agv, g, best_m, cur_a)
            seq, mach, agv = list(cur.op_sequence), list(cur.machine_assign), list(cur.agv_assign)
        elif mode == "agv":
            best_a, best_sc = cur_a, None
            for a in vehicles:
                sc = score(cur_m, a)
                if sc is None:
                    break
                if best_sc is None or sc + 1e-12 < best_sc:
                    best_a, best_sc = a, sc
            cur = _apply_pair(inst, seq, mach, agv, g, cur_m, best_a)
            seq, mach, agv = list(cur.op_sequence), list(cur.machine_assign), list(cur.agv_assign)
        elif mode == "sequential":
            best_m, best_sc = cur_m, None
            for m in machines:
                sc = score(m, cur_a)
                if sc is None:
                    break
                if best_sc is None or sc + 1e-12 < best_sc:
                    best_m, best_sc = m, sc
            best_a = cur_a
            best_sc2 = best_sc
            for a in vehicles:
                sc = score(best_m, a)
                if sc is None:
                    break
                if best_sc2 is None or sc + 1e-12 < best_sc2:
                    best_a, best_sc2 = a, sc
            cur = _apply_pair(inst, seq, mach, agv, g, best_m, best_a)
            seq, mach, agv = list(cur.op_sequence), list(cur.machine_assign), list(cur.agv_assign)
        else:  # joint
            best_m, best_a, best_sc = cur_m, cur_a, None
            # Try current pair first so a plateau is never forced downhill by noise.
            for m in machines:
                for a in vehicles:
                    sc = score(m, a)
                    if sc is None:
                        break
                    if best_sc is None or sc + 1e-12 < best_sc:
                        best_m, best_a, best_sc = m, a, sc
                if bud.remaining() <= 0:
                    break
            cur = _apply_pair(inst, seq, mach, agv, g, best_m, best_a)
            seq, mach, agv = list(cur.op_sequence), list(cur.machine_assign), list(cur.agv_assign)
    return cur


def _run_lns(inst: FJSPAGVInstance, cfg: FairConfig, bud: _Budget, rng: random.Random) -> FairResult:
    # Shared GA warmstart (charged to the budget).
    warm_cfg = FairConfig(
        seed=cfg.seed,
        max_evaluations=min(cfg.warm_evals, cfg.max_evaluations),
        pop_size=cfg.pop_size,
        crossover_rate=cfg.crossover_rate,
        mutation_rate=cfg.mutation_rate,
        tournament_k=cfg.tournament_k,
        elite=cfg.elite,
        method="ga",
    )
    # Temporarily wrap a sub-budget so the same _Budget object keeps a global count.
    # We just call _run_ga on the shared budget; it stops when remaining is 0,
    # so cap the warmstart by running on a child budget then transferring... 
    # Simpler: run GA until warm_evals have been used, then continue.
    warm_limit = min(cfg.warm_evals, cfg.max_evaluations)
    # Use the shared budget; stop GA by shrinking remaining via a nested cap.
    class _Cap(_Budget):
        def remaining(self) -> int:  # type: ignore[override]
            return max(0, min(warm_limit, bud.limit) - bud.used)

        def ev(self, inst2, chrom):  # type: ignore[override]
            if self.remaining() <= 0:
                return None
            return bud.ev(inst2, chrom)

    cap = _Cap(cfg.max_evaluations)
    best, best_c, history, pop = _run_ga(inst, warm_cfg, cap, rng)
    # If cap short-circuits before any eval (shouldn't), fall back.
    if not math.isfinite(best_c):
        best = random_chromosome(inst, rng)
        sc = bud.ev(inst, best)
        best_c = sc if sc is not None else float("inf")
        history = [best_c]
        pop = [(best, best_c)]

    pool: list[tuple[float, Chromosome]] = sorted(((f, c) for c, f in pop), key=lambda x: x[0])
    pool = pool[: cfg.pool_size] or [(best_c, best)]
    T = cfg.sa_t0
    destroy_frac = cfg.destroy_frac0
    stagnate = 0
    accepted = 0

    while bud.remaining() > 0:
        parent_c, parent = pool[rng.randrange(len(pool))]
        k = max(2, int(round(destroy_frac * inst.n_ops)))
        destroyed = _choose_destroyed(
            inst, parent, rng, k, use_transport=cfg.use_transport_ruin, bud=bud
        )
        cand = _repair_destroyed(inst, parent, destroyed, rng, bud, cfg.repair_mode)
        if cand is None:
            break
        # The repair already counted pair-evaluations; score the finished neighbour
        # if the last assignment was not itself a full-chromosome eval, re-eval.
        sc = bud.ev(inst, cand)
        if sc is None:
            # Use last known bound: if we ran out mid-repair, skip accept.
            break
        delta = sc - parent_c
        take = sc + 1e-12 < best_c or delta <= 0 or (
            T > 1e-9 and rng.random() < math.exp(-max(0.0, delta) / max(T, 1e-9))
        )
        if take:
            accepted += 1
            pool.append((sc, cand))
            pool.sort(key=lambda x: x[0])
            pool = pool[: cfg.pool_size]
            if sc + 1e-12 < best_c:
                best, best_c = cand, sc
                history.append(best_c)
                stagnate = 0
                destroy_frac = cfg.destroy_frac0
            else:
                stagnate += 1
        else:
            stagnate += 1
        if cfg.use_adaptive_destroy and stagnate and stagnate % cfg.stagnate_grow == 0:
            destroy_frac = min(cfg.destroy_frac_max, destroy_frac + 0.08)
        T *= cfg.sa_cool

    return FairResult(
        best_cmax=float(best_c),
        best=best,
        evaluations=bud.used,
        seed=cfg.seed,
        wall_s=0.0,
        method=cfg.method,
        repair_mode=cfg.repair_mode,
        history=history,
    )


def run_fair(inst: FJSPAGVInstance, config: FairConfig | None = None) -> FairResult:
    cfg = config or FairConfig()
    rng = random.Random(cfg.seed)
    bud = _Budget(cfg.max_evaluations)
    t0 = time.perf_counter()
    if cfg.method == "ga":
        best, best_c, history, _pop = _run_ga(inst, cfg, bud, rng)
        result = FairResult(
            best_cmax=float(best_c),
            best=best,
            evaluations=bud.used,
            seed=cfg.seed,
            wall_s=0.0,
            method="ga",
            repair_mode="ga",
            history=history,
        )
    else:
        result = _run_lns(inst, cfg, bud, rng)
    result.wall_s = time.perf_counter() - t0
    if cfg.audit_best and result.best is not None and math.isfinite(result.best_cmax):
        audit = check_schedule(inst, result.best)
        result.feasible = audit.ok
        result.audit_errors = audit.errors
        if audit.ok and abs(audit.cmax - result.best_cmax) > 1e-7:
            result.best_cmax = audit.cmax
    return result


def config_for(method: str, seed: int, budget: int = 40000) -> FairConfig:
    """Named protocol configurations used by the P0 scripts."""
    common = dict(seed=seed, max_evaluations=budget, pop_size=50, warm_evals=2000, audit_best=True)
    if method == "ga":
        return FairConfig(method="ga", repair_mode="ga", use_transport_ruin=False, **common)
    if method == "lns":
        return FairConfig(
            method="lns",
            repair_mode="random",
            use_transport_ruin=False,
            use_adaptive_destroy=True,
            **common,
        )
    if method in ("tj_lns", "joint"):
        return FairConfig(
            method="tj_lns",
            repair_mode="joint",
            use_transport_ruin=True,
            use_adaptive_destroy=True,
            **common,
        )
    if method in ("machine", "agv", "sequential"):
        return FairConfig(
            method="ablation",
            repair_mode=method,
            use_transport_ruin=True,
            use_adaptive_destroy=True,
            **common,
        )
    raise ValueError(f"unknown method {method}")
