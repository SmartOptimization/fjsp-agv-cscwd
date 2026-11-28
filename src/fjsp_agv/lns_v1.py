"""LNS v1: critical-path / critical-operation destroy + linked machine–AGV repair.

Preferentially destroys ops on the decoded makespan-critical chain (see
`critical.py`), jointly reassigns machine and AGV genes, optionally relocates
those ops in the sequence, then greedily polishes. Can GA-warmstart.
Not Han 2024 official.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from .critical import critical_operations
from .decoder import Chromosome, current_agv_mode, decode
from .ga_v0 import random_chromosome
from .instance import FJSPAGVInstance
from .lns_v0 import LNSResult, _seq_positions_for_globals


@dataclass
class LNS1Config:
    seed: int = 42
    max_evaluations: int = 6000
    n_init_random: int = 40
    destroy_frac: float = 0.35
    destroy_min: int = 2
    critical_bias: float = 0.85  # fraction of destroy slots filled from critical set first
    sequence_perturb: bool = True
    greedy_repair: bool = True
    ga_warmstart: bool = False
    warm_pop: int = 40
    warm_gen: int = 60
    # Mix in occasional random destroy to escape local traps
    random_destroy_prob: float = 0.15


def _eval_sched(inst: FJSPAGVInstance, chrom: Chromosome):
    return decode(inst, chrom, validate=False)


def _pick_destroyed(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    rng: random.Random,
    cfg: LNS1Config,
) -> set[int]:
    sched = _eval_sched(inst, chrom)
    crit = list(sched.critical_globals)
    n = inst.n_ops
    k = max(cfg.destroy_min, int(round(cfg.destroy_frac * n)))
    k = min(k, n)

    if rng.random() < cfg.random_destroy_prob or not crit:
        return set(rng.sample(range(n), k))

    destroyed: list[int] = []
    n_crit = min(len(crit), max(1, int(round(cfg.critical_bias * k))))
    if crit:
        destroyed.extend(rng.sample(crit, min(n_crit, len(crit))))
    remain = [g for g in range(n) if g not in destroyed]
    need = k - len(destroyed)
    if need > 0 and remain:
        # Prefer near-critical: ops with small slack proxy (bound tightly)
        tight = [
            e.global_index
            for e in sched.events
            if e.global_index in remain
            and (e.bound_by_job or e.bound_by_machine or e.bound_by_transport)
        ]
        pool = tight if len(tight) >= need else remain
        destroyed.extend(rng.sample(pool, min(need, len(pool))))
        need = k - len(destroyed)
        if need > 0:
            left = [g for g in remain if g not in destroyed]
            destroyed.extend(rng.sample(left, min(need, len(left))))
    return set(destroyed)


def _relocate_critical_in_sequence(
    inst: FJSPAGVInstance,
    seq: list[int],
    destroyed: set[int],
    rng: random.Random,
) -> list[int]:
    """Move one destroyed op's sequence occurrence to a new position."""
    if len(seq) < 2 or not destroyed:
        return seq
    # map current chrom-like for positions — rebuild counts
    # Find seq positions belonging to destroyed globals under *current* seq
    # We need a chromosome with matching machines; use dummy machines of first eligible.
    mach = tuple(op.machines()[0] for op in inst.operations)
    agv = tuple(1 for _ in seq)
    chrom = Chromosome(tuple(seq), mach, agv)
    positions = _seq_positions_for_globals(inst, chrom, destroyed)
    if not positions:
        return seq
    src = rng.choice(positions)
    dst = rng.randrange(len(seq))
    if src == dst:
        return seq
    s = seq[:]
    val = s.pop(src)
    if dst > src:
        dst -= 1
    s.insert(dst, val)
    return s


def _greedy_linked_repair(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    destroyed: set[int],
    rng: random.Random,
    eval_budget_left: int,
    repair_mode: str = "joint",
) -> tuple[Chromosome, float, int]:
    """Repair destroyed operations; default joint = all machine×AGV pairs by Cmax."""
    best = chrom
    best_c = _eval_sched(inst, best).cmax
    used = 1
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
        local_best = best
        local_c = best_c
        machines = list(inst.operations[g].machines())
        cur_a = base_a[sp]
        cur_m = base_m[g]
        # Under the dynamic decoder, AGV genes are ignored; enumerating
        # vehicles would charge duplicate makespans to the budget.
        vehicles = [cur_a] if current_agv_mode() == "dynamic" else list(range(1, inst.n_agvs + 1))

        def consider(mid, aid):
            nonlocal used, local_best, local_c
            if used >= eval_budget_left:
                return
            trial_m = base_m[:]
            trial_a = base_a[:]
            trial_m[g] = mid
            trial_a[sp] = aid
            trial = Chromosome(best.op_sequence, tuple(trial_m), tuple(trial_a))
            c = _eval_sched(inst, trial).cmax
            used += 1
            if c + 1e-12 < local_c:
                local_best, local_c = trial, c

        if repair_mode == "machine":
            for mid in machines:
                consider(mid, cur_a)
        elif repair_mode == "agv":
            for aid in vehicles:
                consider(cur_m, aid)
        elif repair_mode == "sequential":
            for mid in machines:
                consider(mid, cur_a)
            best_m = list(local_best.machine_assign)[g]
            for aid in vehicles:
                consider(best_m, aid)
        else:  # joint: identical loop order to the original implementation
            for mid in machines:
                for aid in vehicles:
                    consider(mid, aid)
                    if used >= eval_budget_left:
                        break
                if used >= eval_budget_left:
                    break
        best, best_c = local_best, local_c
    return best, best_c, used




def _pairwise_critical_exchange(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    rng: random.Random,
    eval_budget_left: int,
    *,
    max_pairs: int = 40,
) -> tuple[Chromosome, float, int]:
    """Swap pairs of critical sequence positions; polish both ops linked."""
    sched = _eval_sched(inst, chrom)
    best = chrom
    best_c = sched.cmax
    used = 1
    tried = 0
    while tried < max_pairs and used < eval_budget_left:
        crit_pos = list(critical_operations(sched).critical_seq_pos)
        if len(crit_pos) < 2:
            break
        i, j = sorted(rng.sample(crit_pos, 2))
        tried += 1
        s = list(best.op_sequence)
        s[i], s[j] = s[j], s[i]
        trial = Chromosome(tuple(s), best.machine_assign, best.agv_assign)
        counts = [0] * inst.n_jobs
        destroyed: set[int] = set()
        for pos, job_id in enumerate(trial.op_sequence):
            op = inst.jobs[job_id - 1].operations[counts[job_id - 1]]
            counts[job_id - 1] += 1
            if pos in (i, j):
                destroyed.add(op.global_index)
        left = eval_budget_left - used
        polished, c, u = _greedy_linked_repair(inst, trial, destroyed, rng, max(1, left))
        used += u
        if c + 1e-12 < best_c:
            best, best_c = polished, c
            sched = _eval_sched(inst, best)
            used += 1
    return best, best_c, used


def _reinsert_two_critical(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    rng: random.Random,
    eval_budget_left: int,
    *,
    samples: int = 80,
) -> tuple[Chromosome, float, int]:
    """Remove two critical sequence genes and try random reinsertion pairs + polish."""
    sched = _eval_sched(inst, chrom)
    best = chrom
    best_c = sched.cmax
    used = 1
    crit_pos = list(critical_operations(sched).critical_seq_pos)
    if len(crit_pos) < 2:
        return best, best_c, used
    for _ in range(samples):
        if used >= eval_budget_left:
            break
        i, j = sorted(rng.sample(crit_pos, 2))
        s = list(best.op_sequence)
        # remove j first then i
        gj = s.pop(j)
        gi = s.pop(i)
        # reinsert two genes at random positions
        p1 = rng.randrange(len(s) + 1)
        s.insert(p1, gi)
        p2 = rng.randrange(len(s) + 1)
        s.insert(p2, gj)
        trial = Chromosome(tuple(s), best.machine_assign, best.agv_assign)
        # destroyed = globals of the two moved occurrences approx via critical of parent
        destroyed = set(sched.critical_globals)
        left = eval_budget_left - used
        polished, c, u = _greedy_linked_repair(
            inst, trial, set(list(destroyed)[:4]), rng, max(1, left)
        )
        used += u
        if c + 1e-12 < best_c:
            best, best_c = polished, c
            sched = _eval_sched(inst, best)
            used += 1
            crit_pos = list(critical_operations(sched).critical_seq_pos)
            if len(crit_pos) < 2:
                break
    return best, best_c, used

def _exhaustive_one_critical_op(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    g_target: int,
    eval_budget_left: int,
) -> tuple[Chromosome, float, int]:
    """Enumerate sequence slots × machines × AGVs for one critical global op."""
    best = chrom
    best_c = _eval_sched(inst, best).cmax
    used = 1
    if eval_budget_left <= used:
        return best, best_c, used

    # Find current seq position of this global under chrom
    positions = _seq_positions_for_globals(inst, chrom, {g_target})
    if not positions:
        return best, best_c, used
    src = positions[0]
    seq0 = list(chrom.op_sequence)
    gene = seq0[src]
    machines = inst.operations[g_target].machines()
    agvs = list(range(1, inst.n_agvs + 1))

    # Remove gene once; try all insertion indices
    base = seq0[:src] + seq0[src + 1 :]
    for dst in range(len(seq0)):
        s = base[:]
        s.insert(dst, gene)
        # Map where g_target landed
        tmp = Chromosome(tuple(s), chrom.machine_assign, chrom.agv_assign)
        pos_list = _seq_positions_for_globals(inst, tmp, {g_target})
        if not pos_list:
            continue
        sp = pos_list[0]
        for mid in machines:
            for aid in agvs:
                if used >= eval_budget_left:
                    return best, best_c, used
                m = list(chrom.machine_assign)
                a = list(chrom.agv_assign)
                # AGV vector must follow new sequence length same; rewrite position sp
                # After sequence change, keep other AGV genes by position index as-is
                m[g_target] = mid
                if sp < len(a):
                    a[sp] = aid
                trial = Chromosome(tuple(s), tuple(m), tuple(a))
                c = _eval_sched(inst, trial).cmax
                used += 1
                if c + 1e-12 < best_c:
                    best, best_c = trial, c
    return best, best_c, used

def _intensify_critical_sequence(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    rng: random.Random,
    eval_budget_left: int,
    *,
    max_moves: int = 8,
) -> tuple[Chromosome, float, int]:
    """Try relocating critical-sequence genes to every index; keep improving moves."""
    sched = _eval_sched(inst, chrom)
    best = chrom
    best_c = sched.cmax
    used = 1
    crit_pos = list(critical_operations(sched).critical_seq_pos)
    if not crit_pos or eval_budget_left <= 1:
        return best, best_c, used
    rng.shuffle(crit_pos)
    moves = 0
    for src in crit_pos:
        if used >= eval_budget_left or moves >= max_moves:
            break
        seq0 = list(best.op_sequence)
        if src >= len(seq0):
            continue
        gene = seq0[src]
        improved_here = False
        for dst in range(len(seq0)):
            if used >= eval_budget_left:
                break
            if dst == src:
                continue
            s = seq0[:]
            s.pop(src)
            d = dst if dst < src else dst - 1
            s.insert(d, gene)
            # After sequence change, AGV genes stay position-aligned; re-greedy critical machines lightly
            trial = Chromosome(tuple(s), best.machine_assign, best.agv_assign)
            # quick linked polish on critical globals of *parent* (approx)
            crit_g = set(sched.critical_globals)
            # one-pass: for each crit g, try all mach x agv once if budget
            positions = _seq_positions_for_globals(inst, trial, crit_g)
            # evaluate raw first
            c = _eval_sched(inst, trial).cmax
            used += 1
            if c + 1e-12 < best_c:
                best, best_c = trial, c
                improved_here = True
                # also polish this trial
                left = eval_budget_left - used
                if left > 5 and crit_g:
                    polished, pc, u2 = _greedy_linked_repair(inst, trial, crit_g, rng, left)
                    used += u2
                    if pc + 1e-12 < best_c:
                        best, best_c = polished, pc
                break
        if improved_here:
            moves += 1
            sched = _eval_sched(inst, best)
            used += 1
            crit_pos = list(critical_operations(sched).critical_seq_pos)
            rng.shuffle(crit_pos)
    return best, best_c, used


def _critical_destroy_repair(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    rng: random.Random,
    cfg: LNS1Config,
    eval_budget_left: int,
) -> tuple[Chromosome, float, int, set[int]]:
    destroyed = _pick_destroyed(inst, chrom, rng, cfg)
    seq = list(chrom.op_sequence)
    mach = list(chrom.machine_assign)
    agv = list(chrom.agv_assign)

    # Clear / randomize destroyed machine genes first
    for g in destroyed:
        opts = inst.operations[g].machines()
        # force a change when possible
        choices = [m for m in opts if m != mach[g]] or opts
        mach[g] = rng.choice(choices)

    if cfg.sequence_perturb:
        seq = _relocate_critical_in_sequence(inst, seq, destroyed, rng)

    tmp = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    for i in _seq_positions_for_globals(inst, tmp, destroyed):
        cur = agv[i]
        choices = [a for a in range(1, inst.n_agvs + 1) if a != cur] or list(range(1, inst.n_agvs + 1))
        agv[i] = rng.choice(choices)

    cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    used = 0
    if cfg.greedy_repair:
        cand, c, used = _greedy_linked_repair(inst, cand, destroyed, rng, eval_budget_left)
    else:
        c = _eval_sched(inst, cand).cmax
        used = 1
    return cand, c, used, destroyed


def run_lns_v1(inst: FJSPAGVInstance, config: LNS1Config | None = None) -> LNSResult:
    cfg = config or LNS1Config()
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
        best_c = _eval_sched(inst, best).cmax
        evaluations = 1
        for _ in range(max(0, cfg.n_init_random - 1)):
            if evaluations >= cfg.max_evaluations:
                break
            ch = random_chromosome(inst, rng)
            c = _eval_sched(inst, ch).cmax
            evaluations += 1
            if c < best_c:
                best, best_c = ch, c

    history = [best_c]
    accepted = 0

    while evaluations < cfg.max_evaluations:
        left = cfg.max_evaluations - evaluations
        cand, c, used, _destroyed = _critical_destroy_repair(inst, best, rng, cfg, left)
        evaluations += used
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            accepted += 1
            history.append(best_c)
        else:
            # Intensification: exhaustive one-critical-op then sequence intensifier
            left = cfg.max_evaluations - evaluations
            if left > 30:
                sched = _eval_sched(inst, best)
                evaluations += 1
                crit = list(sched.critical_globals)
                rng.shuffle(crit)
                for g in crit[: min(6, len(crit))]:
                    left = cfg.max_evaluations - evaluations
                    if left < 10:
                        break
                    cand2, c2, u2 = _exhaustive_one_critical_op(inst, best, g, left)
                    evaluations += u2
                    if c2 + 1e-12 < best_c:
                        best, best_c = cand2, c2
                        accepted += 1
                        history.append(best_c)
                        break
            left = cfg.max_evaluations - evaluations
            if left > 40:
                candp, cp, up = _pairwise_critical_exchange(inst, best, rng, left, max_pairs=30)
                evaluations += up
                if cp + 1e-12 < best_c:
                    best, best_c = candp, cp
                    accepted += 1
                    history.append(best_c)
            left = cfg.max_evaluations - evaluations
            if left > 40:
                candr, cr, ur = _reinsert_two_critical(inst, best, rng, left, samples=60)
                evaluations += ur
                if cr + 1e-12 < best_c:
                    best, best_c = candr, cr
                    accepted += 1
                    history.append(best_c)
            left = cfg.max_evaluations - evaluations
            if left > 20:
                cand3, c3, u3 = _intensify_critical_sequence(inst, best, rng, left, max_moves=4)
                evaluations += u3
                if c3 + 1e-12 < best_c:
                    best, best_c = cand3, c3
                    accepted += 1
                    history.append(best_c)
        if evaluations % 100 == 0:
            history.append(best_c)

    # Ensure critical metadata sanity on best
    _ = critical_operations(_eval_sched(inst, best))

    return LNSResult(
        best_cmax=float(best_c),
        best=best,
        history=history,
        evaluations=evaluations,
        seed=cfg.seed,
        accepted_moves=accepted,
    )
