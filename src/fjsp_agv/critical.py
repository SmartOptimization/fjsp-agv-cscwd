"""Makespan-critical operation proxy from a decoded Schedule.

Walks backward from operations that finish at Cmax, following the binding
predecessor among: job precedence, machine disjunctive predecessor, and
transport/AGV delivery (when transport_finish == start).
"""

from __future__ import annotations

from dataclasses import dataclass

from .decoder import OpEvent, Schedule


EPS = 1e-9


@dataclass(frozen=True)
class CriticalInfo:
    critical_globals: tuple[int, ...]
    critical_seq_pos: tuple[int, ...]
    chain_length: int


def critical_operations(schedule: Schedule) -> CriticalInfo:
    """Return ops on a practical Cmax-critical chain (may include ties)."""
    if not schedule.events:
        return CriticalInfo((), (), 0)

    cmax = schedule.cmax
    by_g = {e.global_index: e for e in schedule.events}
    # last op on each machine (by finish)
    machine_ops: dict[int, list[OpEvent]] = {}
    for e in schedule.events:
        machine_ops.setdefault(e.machine_id, []).append(e)
    for mid in machine_ops:
        machine_ops[mid].sort(key=lambda x: (x.finish, x.start, x.global_index))

    # job predecessor: previous op of same job
    job_pred: dict[int, int | None] = {}
    for e in schedule.events:
        if e.op_index == 0:
            job_pred[e.global_index] = None
        else:
            # find global of same job, op_index-1
            pred = next(
                (
                    o.global_index
                    for o in schedule.events
                    if o.job_id == e.job_id and o.op_index == e.op_index - 1
                ),
                None,
            )
            job_pred[e.global_index] = pred

    # machine predecessor
    mach_pred: dict[int, int | None] = {}
    for mid, ops in machine_ops.items():
        for i, e in enumerate(ops):
            mach_pred[e.global_index] = ops[i - 1].global_index if i > 0 else None

    # AGV predecessor: previous loaded delivery on same AGV that ends at transport_finish
    agv_events: dict[int, list[OpEvent]] = {}
    for e in schedule.events:
        if e.agv_id is not None:
            agv_events.setdefault(e.agv_id, []).append(e)
    for aid in agv_events:
        agv_events[aid].sort(key=lambda x: (x.transport_finish, x.global_index))
    agv_pred: dict[int, int | None] = {}
    for aid, ops in agv_events.items():
        for i, e in enumerate(ops):
            agv_pred[e.global_index] = ops[i - 1].global_index if i > 0 else None

    # seeds: events finishing at Cmax
    seeds = [e for e in schedule.events if abs(e.finish - cmax) <= EPS]
    if not seeds:
        seeds = [max(schedule.events, key=lambda e: e.finish)]

    critical: set[int] = set()
    critical_seq: set[int] = set()
    stack = [e.global_index for e in seeds]
    while stack:
        g = stack.pop()
        if g in critical:
            continue
        critical.add(g)
        e = by_g[g]
        critical_seq.add(e.seq_pos)

        # binding predecessors: those whose finish/delivery equals e.start (within EPS)
        candidates: list[int] = []
        jp = job_pred.get(g)
        if jp is not None:
            pe = by_g[jp]
            if abs(pe.finish - e.start) <= EPS or pe.finish >= e.start - EPS and abs(pe.finish - e.start) <= 1e-6 + EPS:
                if abs(pe.finish - e.start) <= EPS:
                    candidates.append(jp)
        mp = mach_pred.get(g)
        if mp is not None:
            pe = by_g[mp]
            if abs(pe.finish - e.start) <= EPS:
                candidates.append(mp)
        # transport binding
        if e.agv_id is not None and abs(e.transport_finish - e.start) <= EPS:
            # previous AGV user may bind empty+loaded chain; include AGV pred if its transport_finish
            # equals empty start of this move approximately — use transport_finish of pred
            ap = agv_pred.get(g)
            if ap is not None:
                candidates.append(ap)
            # also job ready may equal start via transport from job finish already covered
            if jp is not None and jp not in candidates:
                pe = by_g[jp]
                # pickup waited on job
                if abs(e.transport_finish - e.start) <= EPS and pe.finish <= e.transport_finish + EPS:
                    # if loaded start was max(agv, job), job may be on chain
                    if abs(pe.finish + e.loaded_travel - e.transport_finish) <= EPS or abs(
                        pe.finish - (e.transport_finish - e.loaded_travel)
                    ) <= EPS:
                        candidates.append(jp)

        # Fallback: if nothing bound tightly, still walk job + machine preds when slack is tiny
        if not candidates:
            for pred in (jp, mp):
                if pred is not None:
                    pe = by_g[pred]
                    slack = e.start - pe.finish
                    if slack <= EPS * 10:
                        candidates.append(pred)

        for pred in candidates:
            if pred not in critical:
                stack.append(pred)

    return CriticalInfo(
        critical_globals=tuple(sorted(critical)),
        critical_seq_pos=tuple(sorted(critical_seq)),
        chain_length=len(critical),
    )
