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


def job_positions(seq: list[int] | tuple[int, ...], job_id: int) -> list[int]:
    return [i for i, j in enumerate(seq) if j == job_id]


def place_job_at(seq: list[int] | tuple[int, ...], job_id: int, positions: Iterable[int]) -> tuple[int, ...]:
    """Rebuild a job-permutation sequence with job_id tokens at the given positions."""
    n = len(seq)
    pos = sorted(int(p) for p in positions)
    if len(pos) != sum(1 for j in seq if j == job_id):
        raise ValueError("position count must match the job token count")
    if len(set(pos)) != len(pos) or any(p < 0 or p >= n for p in pos):
        raise ValueError("invalid reinsertion positions")
    others = [j for j in seq if j != job_id]
    out = [0] * n
    oi = 0
    job_at = set(pos)
    for i in range(n):
        if i in job_at:
            out[i] = job_id
        else:
            out[i] = others[oi]
            oi += 1
    return tuple(out)


def sample_job_reinsertions(
    seq: tuple[int, ...],
    job_id: int,
    rng: random.Random,
    *,
    max_trials: int,
) -> list[tuple[int, ...]]:
    """Limited sequence neighbours that only relocate the tokens of one job.

    Single-occurrence relocations are enumerated when the legal window is
    small, then a few full multi-occurrence re-placements are sampled.
    The original sequence is not included.
    """
    n = len(seq)
    pos0 = job_positions(seq, job_id)
    k = len(pos0)
    if k == 0 or max_trials <= 0:
        return []
    seen: set[tuple[int, ...]] = {tuple(seq)}
    out: list[tuple[int, ...]] = []

    def add(new_seq: tuple[int, ...]) -> None:
        if new_seq not in seen:
            seen.add(new_seq)
            out.append(new_seq)

    # Relocate one occurrence at a time, keeping the others fixed (and
    # therefore keeping precedence). Legal slots are between the previous
    # and next token of the same job, in the sequence with that token removed.
    for occ in range(k):
        removed = list(seq)
        old = pos0[occ]
        removed.pop(old)
        lo = pos0[occ - 1] + 1 if occ > 0 else 0
        # after pop, indices >= old shift left by 1
        if occ > 0 and old < lo:
            pass
        hi_unadj = (pos0[occ + 1] - 1) if occ + 1 < k else n - 1
        # legal insertion index in the reduced sequence is 0..n-1, mapping
        # back so the token is not placed outside [prev, next].
        # In the reduced sequence of length n-1, insert at r means the new
        # position in the full sequence is r.
        legal = []
        for r in range(n):
            # r is the insertion index in the reduced sequence
            if r < 0 or r > n - 1:
                continue
            # reconstruct positions of this job after insert
            tmp = removed[:r] + [job_id] + removed[r:]
            new_pos = job_positions(tmp, job_id)
            # precedence: the occ-th occurrence moved, others stay in order
            if new_pos == pos0:
                continue
            legal.append(tuple(tmp))
        # Dedup and cap this occupancy's moves
        uniq = []
        seen_l: set[tuple[int, ...]] = set()
        for s in legal:
            if s not in seen_l:
                seen_l.add(s)
                uniq.append(s)
        if len(uniq) > max_trials:
            rng.shuffle(uniq)
            uniq = uniq[:max_trials]
        for s in uniq:
            add(s)
            if len(out) >= max_trials:
                return out

    # A few random combinations of k distinct positions
    tries = 0
    while len(out) < max_trials and tries < max_trials * 6:
        tries += 1
        pick = tuple(sorted(rng.sample(range(n), k)))
        if pick == tuple(pos0):
            continue
        add(place_job_at(seq, job_id, pick))
    return out
