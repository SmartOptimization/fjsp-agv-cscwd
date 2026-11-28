"""Makespan-critical operations from a decoded Schedule.

Walk backward from every operation that finishes at Cmax. A predecessor
is followed only when the corresponding timing constraint is tight.

For a transport that binds at the processing start (delivery time D_a equals
the start), pickup is P_a = max(F_a + t_{l_a,u}, R_j):

- if F_a + t_{l_a,u} > R_j, follow the previous loaded task of the same AGV
  (the origin of the empty trip);
- if F_a + t_{l_a,u} < R_j, follow the job's previous processing operation;
- if the two times are equal, follow both.

Machine and (when no transport binds) job predecessors are followed when
their finish equals the current start. If several predecessors are tight,
all of them are followed.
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


def _job_pred_map(schedule: Schedule) -> dict[int, int | None]:
    job_pred: dict[int, int | None] = {}
    by_job_op: dict[tuple[int, int], int] = {
        (e.job_id, e.op_index): e.global_index for e in schedule.events
    }
    for e in schedule.events:
        if e.op_index == 0:
            job_pred[e.global_index] = None
        else:
            job_pred[e.global_index] = by_job_op.get((e.job_id, e.op_index - 1))
    return job_pred


def _machine_pred_map(schedule: Schedule) -> dict[int, int | None]:
    machine_ops: dict[int, list[OpEvent]] = {}
    for e in schedule.events:
        machine_ops.setdefault(e.machine_id, []).append(e)
    for mid in machine_ops:
        machine_ops[mid].sort(key=lambda x: (x.finish, x.start, x.global_index))
    mach_pred: dict[int, int | None] = {}
    for ops in machine_ops.values():
        for i, e in enumerate(ops):
            mach_pred[e.global_index] = ops[i - 1].global_index if i > 0 else None
    return mach_pred


def _agv_pred_map(schedule: Schedule) -> dict[int, int | None]:
    agv_events: dict[int, list[OpEvent]] = {}
    for e in schedule.events:
        if e.agv_id is not None:
            agv_events.setdefault(e.agv_id, []).append(e)
    for aid in agv_events:
        # Decoder assigns vehicles in sequence order; finish times are consistent
        # with that order. Sort by delivery time, then sequence position.
        agv_events[aid].sort(key=lambda x: (x.transport_finish, x.seq_pos, x.global_index))
    agv_pred: dict[int, int | None] = {}
    for ops in agv_events.values():
        for i, e in enumerate(ops):
            agv_pred[e.global_index] = ops[i - 1].global_index if i > 0 else None
    return agv_pred


def _empty_arrival(e: OpEvent, agv_pred: dict[int, int | None], by_g: dict[int, OpEvent]) -> float:
    """AGV arrival time at the pickup location: F_a + t_{l_a,u}."""
    ap = agv_pred.get(e.global_index)
    if ap is None:
        # First loaded task of this AGV: vehicle starts free at time 0.
        return float(e.empty_travel)
    return float(by_g[ap].transport_finish + e.empty_travel)


def critical_operations(schedule: Schedule) -> CriticalInfo:
    """Return operations on tight Cmax-critical predecessor chains (ties included)."""
    if not schedule.events:
        return CriticalInfo((), (), 0)

    cmax = schedule.cmax
    by_g = {e.global_index: e for e in schedule.events}
    job_pred = _job_pred_map(schedule)
    mach_pred = _machine_pred_map(schedule)
    agv_pred = _agv_pred_map(schedule)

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

        candidates: list[int] = []
        jp = job_pred.get(g)
        mp = mach_pred.get(g)
        ap = agv_pred.get(g)

        # Machine disjunctive predecessor: tight iff the previous finish equals start.
        if mp is not None and abs(by_g[mp].finish - e.start) <= EPS:
            candidates.append(mp)

        transport_binds = (
            e.agv_id is not None
            and e.loaded_travel > EPS
            and abs(e.transport_finish - e.start) <= EPS
        )
        if transport_binds:
            # Pickup P_a = max(F_a + t_{l_a,u}, R_j). R_j is the stored job-ready time.
            empty_arrival = _empty_arrival(e, agv_pred, by_g)
            r_j = float(e.job_ready)
            if empty_arrival > r_j + EPS:
                if ap is not None:
                    candidates.append(ap)
            elif empty_arrival + EPS < r_j:
                if jp is not None:
                    candidates.append(jp)
            else:
                if ap is not None:
                    candidates.append(ap)
                if jp is not None:
                    candidates.append(jp)
        else:
            # No binding delivery: follow the job predecessor only if its finish equals start.
            if jp is not None and abs(by_g[jp].finish - e.start) <= EPS:
                candidates.append(jp)

        for pred in candidates:
            if pred not in critical:
                stack.append(pred)

    return CriticalInfo(
        critical_globals=tuple(sorted(critical)),
        critical_seq_pos=tuple(sorted(critical_seq)),
        chain_length=len(critical),
    )
