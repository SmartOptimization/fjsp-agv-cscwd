"""LNS v3: elitist bootstrap from LNS v2 + adaptive population-LNS hybrid.

Adds: adaptive destroy radius, AGV-wait / empty-travel ruin-and-recreate,
critical machine--AGV rebind, job consolidation, block/slack, full reshuffle,
SA acceptance over a small elite pool, optional internal multi-restarts.
Guarantees best_cmax <= LNS v2 under shared v2 bootstrap. Same decoder.
Not Han official.
"""

from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass

from .critical import critical_operations
from .decoder import Chromosome, current_agv_mode, decode, use_agv_mode
from .ga_v0 import random_chromosome
from .instance import FJSPAGVInstance
from .lns_v0 import LNSResult
from .lns_v1 import (
    _exhaustive_one_critical_op,
    _pairwise_critical_exchange,
    _reinsert_two_critical,
    _relocate_critical_in_sequence,
    _seq_positions_for_globals,
)
from .lns_v2 import (
    LNS2Config,
    _adjacent_swap_polish,
    _apply_job_consolidation,
    _block_slack_destroy,
    _job_consolidate_destroy,
    _job_globals,
    _multi_order_polish,
    run_lns_v2,
)


@dataclass
class LNS3Config:
    seed: int = 42
    max_evaluations: int = 110000
    # LNS v2 bootstrap (includes its own v1+GA warmstart)
    v2_budget: int = 40000
    v1_budget: int = 10000
    ga_warmstart: bool = True
    warm_pop: int = 50
    warm_gen: int = 80
    # population-LNS
    pool_size: int = 10
    n_extra_random: int = 6
    sa_t0: float = 10.0
    sa_cool: float = 0.9985
    destroy_frac0: float = 0.35
    destroy_frac_max: float = 0.95
    stagnate_grow: int = 8
    repair_passes: int = 4
    # Ablation switches (True = full LNS v3)
    use_adaptive_destroy: bool = True
    use_agv_wait: bool = True
    use_population: bool = True  # pool_size>1 + extra randoms
    use_empty_travel: bool = True  # empty-travel bottleneck ruin
    use_crit_rebind: bool = True  # critical machine×AGV rebind intensifier
    # Repair neighbourhood used by polish and critical rebind. Default "joint"
    # preserves the original machine×AGV enumeration.
    repair_mode: str = "joint"  # joint | machine | agv | sequential
    # Internal multi-restarts (share remaining budget; elitist keep best)
    n_restarts: int = 0
    restart_stagnate: int = 55
    restart_budget_frac: float = 0.22  # fraction of remaining budget per restart inject
    # P1 variants (defaults preserve the official v2/P0 behaviour)
    agv_mode: str = "position"  # position | operation | dynamic
    use_job_route: bool = False
    job_route_prob: float = 0.30
    job_route_gen: str = "enum"  # enum | score_mix
    job_route_lambda: float = 1.0
    job_route_beam: int = 32
    job_route_n_random: int = 16
    job_route_select: str = "uniform_critical"  # uniform_critical | transport_bottleneck
    job_route_trigger: str = "fixed"  # fixed | stagnation
    job_route_partial: int = 0  # 0 = whole job; 2–4 = max consecutive ops
    # Joint route+sequence neighbourhood (default off: official v4/v5 bit-compatible).
    use_job_route_seq: bool = False
    job_route_seq_repair: int = 16
    job_route_seq_routes: int = 4
    # Optional diagnosis recorder; must not change search decisions or RNG.
    diag: dict | None = None
    # Optional incumbent snapshot path (JSONL). Write-only; must not affect RNG.
    snap_path: str | None = None
    snap_meta: dict | None = None
    # Optional wall-clock limit in seconds (None = evaluation budget only).
    max_wall_s: float | None = None



def _pool_insert(pool, cmax, chrom, cap):
    """Insert an incumbent; under the dynamic decoder, (S, M) identifies a schedule."""
    if current_agv_mode() == "dynamic":
        key = (chrom.op_sequence, chrom.machine_assign)
        pool = [item for item in pool if (item[1].op_sequence, item[1].machine_assign) != key]
    pool.append((cmax, chrom))
    pool.sort(key=lambda x: x[0])
    return pool[: cap]

def _eval_sched(inst, chrom, agv_mode: str | None = None):
    if agv_mode is None:
        agv_mode = current_agv_mode()
    return decode(inst, chrom, validate=False, agv_mode=agv_mode)


def _agv_wait_destroy(inst, chrom, rng, k: int, agv_mode: str | None = None) -> set[int]:
    sched = _eval_sched(inst, chrom, agv_mode)
    scores = []
    crit = set(sched.critical_globals)
    for e in sched.events:
        wait = 0.1 * float(e.empty_travel)
        if e.bound_by_transport:
            wait = (
                2.0
                + float(e.empty_travel)
                + max(0.0, e.transport_finish - max(e.job_ready, e.machine_ready))
            )
        if e.global_index in crit:
            wait += 1.5
        scores.append((wait, e.global_index))
    scores.sort(reverse=True)
    destroyed: set[int] = set()
    for _, g in scores:
        destroyed.add(g)
        if len(destroyed) >= k:
            break
    # sprinkle a random critical if empty
    if not destroyed and crit:
        destroyed.add(rng.choice(list(crit)))
    return destroyed


def _empty_travel_destroy(inst, chrom, rng, k: int, agv_mode: str | None = None) -> set[int]:
    """Ruin ops with largest empty-travel / transport wait on (near-)critical path."""
    sched = _eval_sched(inst, chrom, agv_mode)
    crit = set(sched.critical_globals)
    scores = []
    for e in sched.events:
        empty = float(e.empty_travel)
        wait = empty
        if e.bound_by_transport:
            wait += 1.0 + max(0.0, e.transport_finish - max(e.job_ready, e.machine_ready))
        if e.global_index in crit:
            wait += 2.0 * empty + 1.0
        scores.append((wait, empty, e.global_index))
    scores.sort(reverse=True)
    destroyed: set[int] = set()
    for _, _, g in scores:
        destroyed.add(g)
        if len(destroyed) >= k:
            break
    if len(destroyed) < k:
        for g in crit:
            destroyed.add(g)
            if len(destroyed) >= k:
                break
    while len(destroyed) < k and len(destroyed) < inst.n_ops:
        destroyed.add(rng.randrange(inst.n_ops))
    return destroyed


def _travel_aware_machine_pick(inst, mach_assign, g: int, rng) -> int:
    """Pick eligible machine minimizing proc + travel from job's prior location (approx)."""
    op = inst.operations[g]
    opts = op.machines()
    if len(opts) == 1:
        return opts[0]
    # prior location: previous op of same job, else depot 0
    prior_loc = 0
    for o in inst.operations:
        if o.job_id == op.job_id and o.op_index == op.op_index - 1:
            prior_loc = mach_assign[o.global_index]
            break
    scored = []
    for m in opts:
        travel = inst.layout.time(prior_loc, m)
        scored.append((travel + op.processing_time(m) + rng.random() * 1e-6, m))
    scored.sort()
    # soft: sometimes pick 2nd best for diversity
    if len(scored) > 1 and rng.random() < 0.25:
        return scored[1][1]
    return scored[0][1]


def _crit_machine_agv_rebind(inst, best, best_c, rng, budget: int, repair_mode: str = "joint"):
    """Exhaustive-ish rebind of critical ops: travel-aware machine + all AGVs."""
    used = 0
    improves = 0
    if budget < 20:
        return best, best_c, used, improves
    sched = _eval_sched(inst, best)
    used += 1
    crit = list(sched.critical_globals)
    rng.shuffle(crit)
    for g in crit[: min(10, len(crit))]:
        left = budget - used
        if left < 8:
            break
        mach = list(best.machine_assign)
        seq = list(best.op_sequence)
        agv = list(best.agv_assign)
        opts = inst.operations[g].machines()
        # order machines by travel-aware score
        ranked = sorted(
            opts,
            key=lambda m: (
                inst.layout.time(
                    next(
                        (
                            best.machine_assign[o.global_index]
                            for o in inst.operations
                            if o.job_id == inst.operations[g].job_id
                            and o.op_index == inst.operations[g].op_index - 1
                        ),
                        0,
                    ),
                    m,
                )
                + inst.operations[g].processing_time(m)
            ),
        )
        pos_list = _seq_positions_for_globals(inst, best, {g})
        cur_a = best.agv_assign[pos_list[0]] if pos_list else 1
        cur_m = best.machine_assign[g]
        if current_agv_mode() == "dynamic":
            # AGV genes do not affect the schedule; search machines only.
            pairs = [(cur_m, cur_a)] if repair_mode == "agv" else [(m, cur_a) for m in ranked]
        elif repair_mode == "machine":
            pairs = [(m, cur_a) for m in ranked]
        elif repair_mode == "agv":
            pairs = [(cur_m, alpha) for alpha in range(1, inst.n_agvs + 1)]
        elif repair_mode == "sequential":
            pairs = [(m, cur_a) for m in ranked]
        else:
            pairs = [(m, alpha) for m in ranked for alpha in range(1, inst.n_agvs + 1)]
        improved_here = False
        for m, alpha in pairs:
            if used >= budget:
                break
            mach[g] = m
            for i in pos_list:
                agv[i] = alpha
            cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
            sc = _eval_sched(inst, cand).cmax
            used += 1
            if sc + 1e-12 < best_c:
                best, best_c = cand, sc
                improves += 1
                improved_here = True
                sched = _eval_sched(inst, best)
                used += 1
                crit = list(sched.critical_globals)
                rng.shuffle(crit)
                break
        if improved_here:
            if repair_mode == "sequential" and used < budget and current_agv_mode() != "dynamic":
                # second stage: fix the new machine, search AGVs
                mach = list(best.machine_assign)
                seq = list(best.op_sequence)
                agv = list(best.agv_assign)
                pos_list = _seq_positions_for_globals(inst, best, {g})
                for alpha in range(1, inst.n_agvs + 1):
                    if used >= budget:
                        break
                    for i in pos_list:
                        agv[i] = alpha
                    cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
                    sc = _eval_sched(inst, cand).cmax
                    used += 1
                    if sc + 1e-12 < best_c:
                        best, best_c = cand, sc
                        improves += 1
                        sched = _eval_sched(inst, best)
                        used += 1
                        crit = list(sched.critical_globals)
                        rng.shuffle(crit)
                        break
            break
    return best, best_c, used, improves


def _ruin_recreate(inst, chrom, rng, jg, budget: int, frac: float, passes: int, *, allow_agv_wait: bool = True, allow_empty_travel: bool = True, repair_mode: str = "joint"):

    n = inst.n_ops
    k = max(2, int(round(frac * n)))
    modes_hi = ["full", "agv_wait", "empty_travel", "full", "random", "consol"]
    modes_mid = ["agv_wait", "empty_travel", "full", "consol", "block", "agv_wait", "random"]
    modes_lo = ["agv_wait", "empty_travel", "consol", "block", "random", "full", "agv_wait"]
    if not allow_agv_wait:
        modes_hi = [m for m in modes_hi if m != "agv_wait"] or ["full", "consol", "random"]
        modes_mid = [m for m in modes_mid if m != "agv_wait"] or ["consol", "full", "block"]
        modes_lo = [m for m in modes_lo if m != "agv_wait"] or ["consol", "block", "random"]
    if not allow_empty_travel:
        modes_hi = [m for m in modes_hi if m != "empty_travel"]
        modes_mid = [m for m in modes_mid if m != "empty_travel"]
        modes_lo = [m for m in modes_lo if m != "empty_travel"]
    if frac >= 0.7:
        mode = rng.choice(modes_hi)
    elif frac >= 0.5:
        mode = rng.choice(modes_mid)
    else:
        mode = rng.choice(modes_lo)
    mach = list(chrom.machine_assign)
    seq = list(chrom.op_sequence)
    agv = list(chrom.agv_assign)

    if mode == "agv_wait":
        destroyed = _agv_wait_destroy(inst, chrom, rng, k)
        for g in destroyed:
            mach[g] = _travel_aware_machine_pick(inst, mach, g, rng)
    elif mode == "empty_travel":
        destroyed = _empty_travel_destroy(inst, chrom, rng, k)
        for g in destroyed:
            mach[g] = _travel_aware_machine_pick(inst, mach, g, rng)
    elif mode == "consol":
        destroyed = _job_consolidate_destroy(inst, chrom, rng, jg)
        jobs = [
            j
            for j, gs in jg.items()
            if gs and all(g in destroyed for g in gs)
        ] or rng.sample(list(jg.keys()), min(2, len(jg)))
        _apply_job_consolidation(inst, mach, jobs, jg, rng)
    elif mode == "block":
        destroyed = _block_slack_destroy(inst, chrom, rng, k, 0.9)
        for g in destroyed:
            mach[g] = rng.choice(inst.operations[g].machines())
    elif mode == "full":
        destroyed = set(range(n))
        for g in destroyed:
            mach[g] = rng.choice(inst.operations[g].machines())
        rng.shuffle(seq)
    else:
        destroyed = set(rng.sample(range(n), min(k, n)))
        for g in destroyed:
            mach[g] = rng.choice(inst.operations[g].machines())

    for _ in range(rng.randint(1, 3)):
        seq = _relocate_critical_in_sequence(inst, seq, destroyed, rng)
    if mode in ("full", "random") and rng.random() < 0.35 and len(seq) >= 4:
        a = rng.randrange(0, len(seq) - 2)
        b = min(len(seq), a + rng.randint(2, min(7, len(seq) - a)))
        window = seq[a:b]
        rng.shuffle(window)
        seq[a:b] = window

    tmp = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    if current_agv_mode() != "dynamic":
        for i in _seq_positions_for_globals(inst, tmp, destroyed):
            agv[i] = rng.randint(1, inst.n_agvs)

    cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
    # Destroy helpers that inspect the parent schedule consume one decode.
    pre = 1 if mode in ("agv_wait", "empty_travel", "consol", "block") else 0
    polish_budget = min(max(0, budget - pre), max(30, 12 * len(destroyed)))
    if polish_budget <= 0:
        return cand, float("inf"), pre
    out_c, out_sc, used = _multi_order_polish(
        inst, cand, destroyed, rng, polish_budget, passes, repair_mode=repair_mode
    )
    return out_c, out_sc, used + pre


def _intensify_elite(inst, best, best_c, rng, budget, *, use_crit_rebind: bool = True, repair_mode: str = "joint"):
    used = 0
    improves = 0
    if budget < 25:
        return best, best_c, used, improves
    sched = _eval_sched(inst, best)
    used += 1
    crit = list(sched.critical_globals)
    rng.shuffle(crit)
    for g in crit[: min(8, len(crit))]:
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
    if left > 40:
        cand, c, u = _adjacent_swap_polish(inst, best, rng, left, trials=80)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            improves += 1
    left = budget - used
    if left > 40:
        cand, c, u = _pairwise_critical_exchange(inst, best, rng, left, max_pairs=60)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            improves += 1
    left = budget - used
    if left > 40:
        cand, c, u = _reinsert_two_critical(inst, best, rng, left, samples=120)
        used += u
        if c + 1e-12 < best_c:
            best, best_c = cand, c
            improves += 1
    left = budget - used
    if use_crit_rebind and left > 30:
        best, best_c, u, imp = _crit_machine_agv_rebind(inst, best, best_c, rng, left, repair_mode=repair_mode)
        used += u
        improves += imp
    return best, best_c, used, improves



def _snap(cfg: LNS3Config, *, kind: str, cmax: float, chrom, evaluations: int, **extra) -> None:
    """Append one incumbent record. Must not touch the RNG or the search state."""
    path = cfg.snap_path
    if not path:
        return
    rec = {
        "kind": kind,
        "cmax": float(cmax),
        "S": list(chrom.op_sequence),
        "M": list(chrom.machine_assign),
        "evaluations": int(evaluations),
    }
    if cfg.snap_meta:
        rec.update(cfg.snap_meta)
    rec.update(extra)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(rec, default=str) + "\n"
    with p.open("a", encoding="utf-8") as f:
        f.write(line)


def run_lns_v3(inst: FJSPAGVInstance, config: LNS3Config | None = None) -> LNSResult:
    cfg = config or LNS3Config()
    with use_agv_mode(cfg.agv_mode):
        return _run_lns_v3_body(inst, cfg)


def _run_lns_v3_body(inst: FJSPAGVInstance, cfg: LNS3Config) -> LNSResult:
    rng = random.Random(cfg.seed)
    jg = _job_globals(inst)
    restarts_left = int(cfg.n_restarts)
    t_wall0 = time.perf_counter()

    v2_budget = min(cfg.v2_budget, cfg.max_evaluations)
    v2 = run_lns_v2(
        inst,
        LNS2Config(
            seed=cfg.seed,
            max_evaluations=v2_budget,
            v1_budget=min(cfg.v1_budget, v2_budget),
            ga_warmstart=cfg.ga_warmstart,
            warm_pop=cfg.warm_pop,
            warm_gen=cfg.warm_gen,
            max_wall_s=cfg.max_wall_s,
        ),
    )
    best = v2.best
    best_c = v2.best_cmax
    evaluations = v2.evaluations
    accepted = v2.accepted_moves
    history = list(v2.history)

    # Elite pool: v2 elite + diversified random consolidations
    pool: list[tuple[float, Chromosome]] = [(best_c, best)]
    n_extra = cfg.n_extra_random if cfg.use_population else 0
    pool_cap = cfg.pool_size if cfg.use_population else 1
    for i in range(n_extra):
        if evaluations >= cfg.max_evaluations:
            break
        if cfg.max_wall_s is not None and (time.perf_counter() - t_wall0) >= cfg.max_wall_s:
            break
        c = random_chromosome(inst, random.Random(cfg.seed * 1000 + i + 17))
        mach = list(c.machine_assign)
        jobs = list(jg.keys())
        rng.shuffle(jobs)
        _apply_job_consolidation(inst, mach, jobs, jg, rng)
        c = Chromosome(c.op_sequence, tuple(mach), c.agv_assign)
        # light polish on all ops (cheap)
        focus = set(range(min(inst.n_ops, 12)))  # partial for large Mk
        if inst.n_ops <= 25:
            focus = set(range(inst.n_ops))
        left = cfg.max_evaluations - evaluations
        if left < 5:
            break
        cand, sc, u = _multi_order_polish(
            inst, c, focus, rng, min(left, 80 if inst.n_ops > 30 else 150), passes=2, repair_mode=cfg.repair_mode
        )
        evaluations += u
        pool = _pool_insert(pool, sc, cand, pool_cap)
        if sc + 1e-12 < best_c:
            best, best_c = cand, sc
            history.append(best_c); _snap(cfg, kind="incumbent", cmax=best_c, chrom=best, evaluations=evaluations)
            accepted += 1

    if cfg.diag is not None:
        cfg.diag["phase_v2"] = evaluations
    T = cfg.sa_t0
    stagnate = 0
    destroy_frac = cfg.destroy_frac0
    step = 0
    # Walking search state, independent of the historical elite pool.
    # A worse SA-accepted neighbor remains the next parent even if it is
    # immediately evicted from the capped pool.
    current, current_c = best, best_c

    while evaluations < cfg.max_evaluations:
        left = cfg.max_evaluations - evaluations
        # Reserve a small leftover for the post-loop intensification of the incumbent.
        if left <= 40:
            break
        if cfg.max_wall_s is not None and (time.perf_counter() - t_wall0) >= cfg.max_wall_s:
            break
        step += 1
        if cfg.use_adaptive_destroy:
            if stagnate >= cfg.stagnate_grow:
                destroy_frac = min(cfg.destroy_frac_max, destroy_frac + 0.05)
            elif stagnate == 0:
                destroy_frac = max(0.22, destroy_frac * 0.96)
        else:
            destroy_frac = cfg.destroy_frac0

        parent, parent_c = current, current_c

        route_p = cfg.job_route_prob
        if cfg.job_route_trigger == "stagnation":
            route_p = 0.10 + 0.70 * min(max(stagnate, 0), 8) / 8.0
        if cfg.use_job_route and left > 40 and rng.random() < route_p:
            from .fair_search import _Budget, _job_route_search
            from .job_route import n_changed_machines, record_outcome

            cap = min(left - 10, 400)
            bud = _Budget(cap, agv_mode=cfg.agv_mode)
            routed = _job_route_search(
                inst, parent, rng, bud,
                job_select=cfg.job_route_select,
                route_gen=cfg.job_route_gen,
                lambda_h=cfg.job_route_lambda,
                n_beam=cfg.job_route_beam,
                n_random=cfg.job_route_n_random,
                partial_span=cfg.job_route_partial,
                seq_repair=(cfg.job_route_seq_repair if cfg.use_job_route_seq else 0),
                seq_routes=cfg.job_route_seq_routes,
            )
            evaluations += bud.used
            if cfg.diag is not None:
                cfg.diag.setdefault("phase_job_route", 0)
                cfg.diag["phase_job_route"] += bud.used
            left = cfg.max_evaluations - evaluations
            sc_r = getattr(bud, "last_score", None)
            if routed is not None and sc_r is not None:
                n_ch = n_changed_machines(
                    parent.machine_assign, routed.machine_assign,
                    range(len(parent.machine_assign)),
                )
                record_outcome(parent_c, sc_r, n_ch)
                if sc_r + 1e-12 < parent_c:
                    parent, parent_c = routed, sc_r
                    current, current_c = parent, parent_c
                if sc_r + 1e-12 < best_c:
                    # Update the global best immediately so a later destroy cannot drop it.
                    best, best_c = routed, sc_r
                    history.append(best_c); _snap(cfg, kind="incumbent", cmax=best_c, chrom=best, evaluations=evaluations)
                    stagnate = 0
                    destroy_frac = cfg.destroy_frac0
                    pool = _pool_insert(pool, sc_r, routed, pool_cap)
            # If the route operator exhausted the budget, stop immediately
            # and return the best evaluated solution. Do not start a ruin.
            if evaluations >= cfg.max_evaluations or left < 10:
                break

        if left < 10:
            break
        cand, c, used = _ruin_recreate(
            inst, parent, rng, jg, left, destroy_frac, cfg.repair_passes,
            allow_agv_wait=cfg.use_agv_wait,
            allow_empty_travel=cfg.use_empty_travel,
            repair_mode=cfg.repair_mode,
        )
        evaluations += used

        # Never accept a perturbation that was not evaluated.
        if used <= 0 or not math.isfinite(c):
            stagnate += 1
            T *= cfg.sa_cool
            continue

        accept = False
        if c + 1e-12 < parent_c:
            accept = True
        else:
            d = c - parent_c
            if T > 1e-12 and d < 80 and rng.random() < math.exp(-d / max(T, 1e-12)):
                accept = True
        if accept:
            worse = c + 1e-12 >= parent_c
            # The walk follows the accepted neighbor even if the elite pool evicts it.
            current, current_c = cand, c
            pool = _pool_insert(pool, c, cand, pool_cap)
            accepted += 1
            if cfg.diag is not None:
                d = cfg.diag
                d["n_accept"] = d.get("n_accept", 0) + 1
                if worse:
                    d["n_sa_worse_accept"] = d.get("n_sa_worse_accept", 0) + 1
                    still = any(
                        abs(pc - c) <= 1e-12
                        and pchrom.op_sequence == cand.op_sequence
                        and pchrom.machine_assign == cand.machine_assign
                        for pc, pchrom in pool
                    )
                    if not still:
                        d["n_sa_worse_dropped"] = d.get("n_sa_worse_dropped", 0) + 1
                    else:
                        d["n_sa_worse_kept"] = d.get("n_sa_worse_kept", 0) + 1
                    d["n_sa_worse_walked"] = d.get("n_sa_worse_walked", 0) + 1
                else:
                    d["n_accept_improve_parent"] = d.get("n_accept_improve_parent", 0) + 1
            if c + 1e-12 < best_c:
                best, best_c = cand, c
                history.append(best_c); _snap(cfg, kind="incumbent", cmax=best_c, chrom=best, evaluations=evaluations)
                stagnate = 0
                destroy_frac = cfg.destroy_frac0
            else:
                stagnate += 1
        else:
            stagnate += 1
            if cfg.diag is not None:
                cfg.diag["n_reject"] = cfg.diag.get("n_reject", 0) + 1

        T *= cfg.sa_cool

        left = cfg.max_evaluations - evaluations
        if left > 50 and stagnate > 0 and stagnate % 7 == 0:
            best, best_c, u, imp = _intensify_elite(
                inst, best, best_c, rng, min(left, 800),
                use_crit_rebind=cfg.use_crit_rebind,
                repair_mode=cfg.repair_mode,
            )
            evaluations += u
            if imp:
                accepted += imp
                history.append(best_c); _snap(cfg, kind="incumbent", cmax=best_c, chrom=best, evaluations=evaluations)
                pool = _pool_insert(pool, best_c, best, pool_cap)
                # Intensification is of the incumbent; also adopt it as the walk
                # when it improves on the current search state.
                if best_c + 1e-12 < current_c:
                    current, current_c = best, best_c
                stagnate = 0
                # mild reheat
                T = max(T, cfg.sa_t0 * 0.4)

        # occasional inject fresh random into pool when very stuck
        left = cfg.max_evaluations - evaluations
        if left > 100 and stagnate >= 40 and step % 15 == 0:
            c0 = random_chromosome(inst, rng)
            mach = list(c0.machine_assign)
            _apply_job_consolidation(inst, mach, list(jg.keys()), jg, rng)
            c0 = Chromosome(c0.op_sequence, tuple(mach), c0.agv_assign)
            focus = set(range(inst.n_ops)) if inst.n_ops <= 30 else set(
                rng.sample(range(inst.n_ops), min(20, inst.n_ops))
            )
            cand, sc, u = _multi_order_polish(
                inst, c0, focus, rng, min(left, 200), passes=3, repair_mode=cfg.repair_mode
            )
            evaluations += u
            pool = _pool_insert(pool, sc, cand, pool_cap)
            if sc + 1e-12 < best_c:
                best, best_c = cand, sc
                history.append(best_c); _snap(cfg, kind="incumbent", cmax=best_c, chrom=best, evaluations=evaluations)
                accepted += 1
                stagnate = 0
            if sc + 1e-12 < current_c:
                current, current_c = cand, sc
            T = max(T, cfg.sa_t0 * 0.5)

        # Internal multi-restart: diversify from random+consolidation when stuck
        left = cfg.max_evaluations - evaluations
        if (
            restarts_left > 0
            and left > 150
            and stagnate >= cfg.restart_stagnate
            and step % 11 == 0
        ):
            # consume one logical restart opportunity (counter via stagnate reset)
            rb = max(80, int(left * cfg.restart_budget_frac))
            c0 = random_chromosome(inst, random.Random(cfg.seed * 7919 + step * 97))
            mach = list(c0.machine_assign)
            jobs = list(jg.keys())
            rng.shuffle(jobs)
            _apply_job_consolidation(inst, mach, jobs[: max(1, len(jobs) // 2)], jg, rng)
            for g in range(inst.n_ops):
                if rng.random() < 0.35:
                    mach[g] = _travel_aware_machine_pick(inst, mach, g, rng)
            c0 = Chromosome(c0.op_sequence, tuple(mach), c0.agv_assign)
            focus = set(range(inst.n_ops)) if inst.n_ops <= 30 else set(
                rng.sample(range(inst.n_ops), min(25, inst.n_ops))
            )
            cand, sc, u = _multi_order_polish(
                inst, c0, focus, rng, min(rb, left), passes=3, repair_mode=cfg.repair_mode
            )
            evaluations += u
            pool = _pool_insert(pool, sc, cand, pool_cap)
            # also force a large-frac ruin from current best into pool
            left = cfg.max_evaluations - evaluations
            if left > 40:
                cand2, sc2, u2 = _ruin_recreate(
                    inst, best, rng, jg, min(left, rb), 0.85, cfg.repair_passes,
                    allow_agv_wait=cfg.use_agv_wait,
                    allow_empty_travel=cfg.use_empty_travel,
                    repair_mode=cfg.repair_mode,
                )
                evaluations += u2
                pool = _pool_insert(pool, sc2, cand2, pool_cap)
                if sc2 + 1e-12 < sc:
                    sc, cand = sc2, cand2
            if sc + 1e-12 < best_c:
                best, best_c = cand, sc
                history.append(best_c); _snap(cfg, kind="incumbent", cmax=best_c, chrom=best, evaluations=evaluations)
                accepted += 1
            if sc + 1e-12 < current_c:
                current, current_c = cand, sc
            stagnate = 0
            T = max(T, cfg.sa_t0 * 0.75)
            restarts_left -= 1


    left = cfg.max_evaluations - evaluations
    if left > 0:
        best, best_c, u, imp = _intensify_elite(
            inst, best, best_c, rng, left, use_crit_rebind=cfg.use_crit_rebind,
            repair_mode=cfg.repair_mode,
        )
        evaluations += u
        accepted += imp
        if imp:
            history.append(best_c); _snap(cfg, kind="incumbent", cmax=best_c, chrom=best, evaluations=evaluations)
            pool = _pool_insert(pool, best_c, best, pool_cap)

    # Always persist the final incumbent for diagnosis, even when leftover == 0.
    _snap(cfg, kind="final", cmax=best_c, chrom=best, evaluations=evaluations)
    _ = critical_operations(_eval_sched(inst, best))
    return LNSResult(
        best_cmax=float(best_c),
        best=best,
        history=history,
        evaluations=evaluations,
        seed=cfg.seed,
        accepted_moves=accepted,
    )
