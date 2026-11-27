"""Independent feasibility checks for a decoded FJSP–AGV schedule.

The checks use the event trace together with the instance data (processing
times, travel matrix, eligible machines). They do not trust the decoder's
internal clocks beyond the events themselves.
"""

from __future__ import annotations

from dataclasses import dataclass

from .decoder import Chromosome, Schedule, decode
from .instance import FJSPAGVInstance

EPS = 1e-7


@dataclass
class CheckResult:
    ok: bool
    errors: list[str]
    cmax: float


def check_schedule(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    schedule: Schedule | None = None,
    *,
    agv_mode: str = "position",
) -> CheckResult:
    errors: list[str] = []
    try:
        sched = schedule if schedule is not None else decode(inst, chrom, validate=True, agv_mode=agv_mode)
    except Exception as exc:  # noqa: BLE001 — report as a failed audit
        return CheckResult(False, [f"decode/validate failed: {exc}"], float("nan"))

    events = list(sched.events)
    if len(events) != inst.n_ops:
        errors.append(f"expected {inst.n_ops} events, got {len(events)}")
        return CheckResult(False, errors, sched.cmax)

    by_g = {e.global_index: e for e in events}
    if len(by_g) != inst.n_ops:
        errors.append("duplicate or missing global_index in events")

    # Job precedence and processing times.
    for job in inst.jobs:
        prev_finish = 0.0
        prev_loc = 0
        for op in job.operations:
            e = by_g.get(op.global_index)
            if e is None:
                errors.append(f"missing event for job {job.job_id} op {op.op_index}")
                continue
            if e.machine_id not in op.machines():
                errors.append(
                    f"ineligible machine {e.machine_id} for global {op.global_index}"
                )
            proc = op.processing_time(e.machine_id)
            if abs(e.processing - proc) > EPS:
                errors.append(
                    f"processing mismatch g={op.global_index}: event {e.processing} vs {proc}"
                )
            if e.start + EPS < prev_finish:
                errors.append(
                    f"precedence: job {job.job_id} op {op.op_index} starts {e.start} before "
                    f"predecessor finish {prev_finish}"
                )
            if abs((e.finish - e.start) - proc) > EPS:
                errors.append(
                    f"finish-start != processing for g={op.global_index}"
                )
            # Transport consistency for this job.
            if prev_loc == e.machine_id:
                if e.agv_id is not None and (e.loaded_travel > EPS or e.empty_travel > EPS):
                    # Same-location skip should have no loaded move.
                    if e.loaded_travel > EPS:
                        errors.append(
                            f"unexpected loaded travel for same-location g={op.global_index}"
                        )
            else:
                loaded = inst.layout.time(prev_loc, e.machine_id)
                if abs(e.loaded_travel - loaded) > EPS:
                    errors.append(
                        f"loaded travel g={op.global_index}: event {e.loaded_travel} vs {loaded}"
                    )
                if e.agv_id is None:
                    errors.append(f"missing AGV for transported g={op.global_index}")
                if e.transport_finish - EPS > e.start:
                    errors.append(
                        f"processing starts before delivery for g={op.global_index}: "
                        f"delivery {e.transport_finish} start {e.start}"
                    )
                if e.transport_finish + EPS < prev_finish + loaded:
                    # Delivery cannot beat predecessor finish + loaded travel
                    # (pickup is at earliest the predecessor finish).
                    errors.append(
                        f"delivery earlier than job-ready+loaded travel for g={op.global_index}"
                    )
            if e.start + EPS < e.job_ready:
                errors.append(f"start before job ready g={op.global_index}")
            if e.start + EPS < e.machine_ready:
                errors.append(f"start before machine ready g={op.global_index}")
            prev_finish = e.finish
            prev_loc = e.machine_id

    # Machine no-overlap and machine-ready consistency.
    by_machine: dict[int, list] = {}
    for e in events:
        by_machine.setdefault(e.machine_id, []).append(e)
    for mid, ops in by_machine.items():
        ops.sort(key=lambda x: (x.start, x.finish, x.global_index))
        for i, e in enumerate(ops):
            prev = ops[i - 1].finish if i else 0.0
            if e.start + EPS < prev:
                errors.append(
                    f"machine {mid} overlap: g={e.global_index} starts {e.start} before {prev}"
                )
            if abs(e.machine_ready - prev) > EPS:
                errors.append(
                    f"machine_ready mismatch g={e.global_index}: {e.machine_ready} vs {prev}"
                )

    # AGV no-overlap, empty and loaded travel, depot start.
    by_agv: dict[int, list] = {}
    for e in events:
        if e.agv_id is not None and e.loaded_travel + e.empty_travel > EPS:
            by_agv.setdefault(e.agv_id, []).append(e)
        elif e.agv_id is not None and e.from_loc != e.to_loc:
            by_agv.setdefault(e.agv_id, []).append(e)
    for aid, ops in by_agv.items():
        ops.sort(key=lambda x: (x.transport_finish, x.seq_pos, x.global_index))
        loc = 0
        free = 0.0
        for e in ops:
            empty = inst.layout.time(loc, e.from_loc)
            if abs(e.empty_travel - empty) > EPS:
                errors.append(
                    f"empty travel g={e.global_index} AGV {aid}: event {e.empty_travel} vs {empty}"
                )
            arrive = free + empty
            pickup = max(arrive, e.job_ready)
            drop = pickup + e.loaded_travel
            if e.transport_finish + EPS < drop:
                errors.append(
                    f"AGV {aid} delivery too early g={e.global_index}: "
                    f"{e.transport_finish} < {drop}"
                )
            # Vehicle occupancy: cannot start the next empty trip before previous drop.
            if arrive + EPS < free + empty - 1e-6 and free - EPS > 0:
                pass  # arrive is defined as free+empty
            if pickup + EPS < free + empty and pickup + EPS < arrive:
                errors.append(f"AGV {aid} pickup before arrival g={e.global_index}")
            if drop - EPS > e.start and e.loaded_travel > EPS:
                # already checked start vs transport_finish; keep one message class
                pass
            if drop + EPS < free:
                errors.append(
                    f"AGV {aid} timeline goes backwards at g={e.global_index}"
                )
            free = max(free, e.transport_finish)
            loc = e.to_loc

    # Makespan.
    max_finish = max(e.finish for e in events)
    if abs(sched.cmax - max_finish) > EPS:
        errors.append(f"cmax {sched.cmax} != max finish {max_finish}")

    return CheckResult(ok=len(errors) == 0, errors=errors, cmax=float(sched.cmax))
