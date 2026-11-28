"""Job-level route reconstruction helpers and operator statistics.

Default v4 behaviour (enum all routes up to 64, uniform critical-job selection,
fixed trigger probability) is unchanged when the new flags are left at their
defaults. The travel-and-processing screen, bottleneck selection, adaptive
trigger, and partial reconstruction are opt-in and must win a same-budget
comparison before they become official.
"""
from __future__ import annotations

import random
from dataclasses import asdict, dataclass, field
from itertools import product
from math import prod
from typing import Iterable

from .instance import FJSPAGVInstance, Operation
from .decoder import OpEvent, Schedule


@dataclass
class RouteStats:
    n_calls: int = 0
    n_evals: int = 0
    n_strict_improve: int = 0
    sum_improve: float = 0.0
    n_multiop_improve: int = 0
    n_escape_verified: int = 0
    n_escape_checked: int = 0

    def as_dict(self) -> dict:
        d = asdict(self)
        d["mean_improve_if_success"] = (
            self.sum_improve / self.n_strict_improve if self.n_strict_improve else 0.0
        )
        d["strict_improve_rate"] = (
            self.n_strict_improve / self.n_calls if self.n_calls else 0.0
        )
        return d


_STATS: RouteStats | None = None


def start_route_stats() -> RouteStats:
    global _STATS
    _STATS = RouteStats()
    return _STATS


def get_route_stats() -> RouteStats | None:
    return _STATS


def record_call(n_evals: int) -> None:
    if _STATS is None:
        return
    _STATS.n_calls += 1
    _STATS.n_evals += int(n_evals)


def record_outcome(
    parent_c: float,
    new_c: float,
    n_changed_ops: int,
    escaped: bool | None = None,
) -> None:
    if _STATS is None:
        return
    if new_c + 1e-12 < parent_c:
        _STATS.n_strict_improve += 1
        _STATS.sum_improve += parent_c - new_c
        if n_changed_ops >= 2:
            _STATS.n_multiop_improve += 1
    if escaped is not None:
        _STATS.n_escape_checked += 1
        if escaped:
            _STATS.n_escape_verified += 1


def job_transport_score(sched: Schedule, job_id: int) -> float:
    """Pickup wait (P_a - R_j)_+ plus empty travel on critical events of the job."""
    crit = set(sched.critical_globals)
    total = 0.0
    for e in sched.events:
        if e.job_id != job_id or e.global_index not in crit:
            continue
        p_a = e.transport_finish - e.loaded_travel
        wait = max(0.0, p_a - e.job_ready)
        total += wait + e.empty_travel
    return total


def select_job(
    inst: FJSPAGVInstance,
    sched: Schedule,
    rng: random.Random,
    *,
    mode: str = "uniform_critical",
) -> int:
    crit = {e.job_id for e in sched.events if e.global_index in set(sched.critical_globals)}
    jobs = list(crit) or list(range(1, inst.n_jobs + 1))
    if mode != "transport_bottleneck" or sched is None:
        return int(rng.choice(jobs))
    scores = [(job_transport_score(sched, j), j) for j in jobs]
    best = max(s for s, _ in scores)
    ties = [j for s, j in scores if abs(s - best) <= 1e-12]
    return int(rng.choice(ties))


def vary_operations(
    inst: FJSPAGVInstance,
    job_id: int,
    sched: Schedule,
    rng: random.Random,
    *,
    partial_span: int = 0,
) -> tuple[Operation, ...]:
    ops = inst.jobs[job_id - 1].operations
    if partial_span and partial_span < len(ops):
        crit = set(sched.critical_globals)
        # Prefer a consecutive span that covers as many critical ops as possible.
        span = min(max(int(partial_span), 2), 4, len(ops))
        best: list[tuple] = []
        for i in range(0, len(ops) - span + 1):
            window = ops[i : i + span]
            n_crit = sum(1 for op in window if op.global_index in crit)
            best.append((-n_crit, i, tuple(window)))
        best.sort()
        # Among max-crit windows, pick randomly
        top = [w for w in best if w[0] == best[0][0]]
        return tuple(rng.choice(top)[2])
    return ops


def _proc(op: Operation, mid: int) -> float:
    for opt in op.options:
        if opt.machine_id == mid:
            return float(opt.processing_time)
    raise KeyError(mid)


def score_mix_routes(
    inst: FJSPAGVInstance,
    ops: tuple[Operation, ...],
    rng: random.Random,
    *,
    max_routes: int,
    lambda_h: float,
    n_beam: int,
    n_random: int,
    prev_loc: int = 0,
) -> list[tuple[int, ...]]:
    """Beam-search H_j(r) = sum p + λ sum t, mixed with random routes.

    If the Cartesian product already fits in max_routes, enumerate it all
    (identical to the v4 cap). Travel for the first varied operation starts at
    prev_loc (depot 0 for a whole-job route; the previous job machine for a
    partial span).
    """
    elig = [tuple(op.machines()) for op in ops]
    cart = prod(len(e) for e in elig) if elig else 0
    if cart <= max_routes:
        return list(product(*elig))
    travel = inst.layout.travel
    beam: list[tuple[float, tuple[int, ...]]] = [(0.0, ())]
    for k, op in enumerate(ops):
        nxt: list[tuple[float, tuple[int, ...]]] = []
        for sc, route in beam:
            src = prev_loc if k == 0 else route[-1]
            for mid in op.machines():
                h = sc + _proc(op, mid) + lambda_h * float(travel[src][mid])
                nxt.append((h, route + (mid,)))
        nxt.sort(key=lambda x: x[0])
        kept: list[tuple[float, tuple[int, ...]]] = []
        seen: set[tuple[int, ...]] = set()
        for item in nxt:
            if item[1] in seen:
                continue
            seen.add(item[1])
            kept.append(item)
            if len(kept) >= n_beam:
                break
        beam = kept
    routes = [r for _, r in beam]
    have = set(routes)
    target = min(max_routes, max(len(routes), n_beam + n_random))
    tries = 0
    while len(routes) < target and tries < max_routes * 8:
        tries += 1
        r = tuple(rng.choice(e) for e in elig)
        if r not in have:
            have.add(r)
            routes.append(r)
    return routes


def n_changed_machines(parent_m: Iterable[int], cand_m: Iterable[int], gs: Iterable[int]) -> int:
    pm = list(parent_m)
    cm = list(cand_m)
    return sum(1 for g in gs if pm[g] != cm[g])
