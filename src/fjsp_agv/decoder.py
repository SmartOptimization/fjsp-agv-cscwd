"""Three-layer chromosome decoder for FJSP-AGV → schedule + Cmax.

Chromosome layers (aligned with NSGA-II-FJSP-AGVs):
  - op_sequence: permutation of job ids with repetition (length = n_ops),
    encoding the global operation order (precedence within each job via counts).
  - machine_assign: length n_ops, indexed by Operation.global_index (flat job order),
    1-based machine id chosen from eligible options.
  - agv_assign: length n_ops, indexed by sequence position, 1-based AGV id.

Semantics (pickup / delivery):
  - Jobs and AGVs start at location 0 (L/U depot).
  - If job is already at the assigned machine, no transport is needed.
  - Else AGV empty-travels from its current position to the job, picks up after
    both AGV arrival and job ready, then loaded-travels to the machine.
  - Processing starts after job arrival, machine free, and (if transported)
    delivery completion.

Deterministic; no RNG inside decode.
"""

from __future__ import annotations

import contextvars

from dataclasses import dataclass, field
from typing import Sequence

from .instance import FJSPAGVInstance, Operation

_default_agv_mode: contextvars.ContextVar[str] = contextvars.ContextVar(
    "fjsp_agv_mode", default="position"
)


class _AgvModeCM:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.token: contextvars.Token | None = None

    def __enter__(self) -> str:
        self.token = _default_agv_mode.set(self.mode)
        return self.mode

    def __exit__(self, *args) -> None:
        if self.token is not None:
            _default_agv_mode.reset(self.token)


def use_agv_mode(mode: str) -> _AgvModeCM:
    """Temporarily set the process-local default AGV encoding for decode()."""
    return _AgvModeCM(mode)


def current_agv_mode() -> str:
    return _default_agv_mode.get()


@dataclass(frozen=True)
class Chromosome:
    op_sequence: tuple[int, ...]  # 1-based job ids, len = n_ops
    machine_assign: tuple[int, ...]  # by global_index
    agv_assign: tuple[int, ...]  # by sequence position


@dataclass
class OpEvent:
    seq_pos: int
    job_id: int
    op_index: int
    global_index: int
    machine_id: int
    agv_id: int | None
    from_loc: int
    to_loc: int
    empty_travel: float
    loaded_travel: float
    transport_finish: float
    start: float
    finish: float
    processing: float
    # Binding times at start decision (for critical-path proxy)
    job_ready: float = 0.0
    machine_ready: float = 0.0
    bound_by_job: bool = False
    bound_by_machine: bool = False
    bound_by_transport: bool = False


@dataclass
class Schedule:
    cmax: float
    events: list[OpEvent] = field(default_factory=list)
    machine_finish: list[float] = field(default_factory=list)
    job_finish: list[float] = field(default_factory=list)
    agv_finish: list[float] = field(default_factory=list)
    critical_globals: tuple[int, ...] = ()


def _next_op_global(inst: FJSPAGVInstance, job_id: int, op_count: int) -> Operation:
    return inst.jobs[job_id - 1].operations[op_count]


def validate_chromosome(inst: FJSPAGVInstance, chrom: Chromosome) -> None:
    n = inst.n_ops
    if len(chrom.op_sequence) != n:
        raise ValueError(f"op_sequence length {len(chrom.op_sequence)} != {n}")
    if len(chrom.machine_assign) != n:
        raise ValueError(f"machine_assign length {len(chrom.machine_assign)} != {n}")
    if len(chrom.agv_assign) != n:
        raise ValueError(f"agv_assign length {len(chrom.agv_assign)} != {n}")
    # multiset of jobs must match work
    from collections import Counter

    if Counter(chrom.op_sequence) != Counter(inst.work):
        raise ValueError("op_sequence job multiset mismatch vs instance.work")
    for g, mid in enumerate(chrom.machine_assign):
        op = inst.operations[g]
        if mid not in op.machines():
            raise ValueError(f"machine {mid} ineligible for global op {g} (job {op.job_id})")
    for a in chrom.agv_assign:
        if a < 1 or a > inst.n_agvs:
            raise ValueError(f"AGV id {a} out of 1..{inst.n_agvs}")


def decode(
    inst: FJSPAGVInstance,
    chrom: Chromosome,
    *,
    validate: bool = True,
    agv_mode: str | None = None,
) -> Schedule:
    """Decode a chromosome.

    agv_mode:
      - ``position``: AGV gene ``agv_assign[seq_pos]`` (historical default).
      - ``operation``: AGV gene ``agv_assign[global_index]``, bound to the operation.
      - ``dynamic``: ignore AGV genes; assign the vehicle that can finish
        delivery earliest (ties: smaller AGV id). Jia-style decoder baseline.
      If omitted, uses the process-local default from ``use_agv_mode``.
    """
    if agv_mode is None:
        agv_mode = _default_agv_mode.get()
    if agv_mode not in ("position", "operation", "dynamic"):
        raise ValueError(f"unknown agv_mode {agv_mode}")
    if validate:
        validate_chromosome(inst, chrom)

    n_jobs = inst.n_jobs
    n_machines = inst.n_machines
    n_agvs = inst.n_agvs

    t_job = [0.0] * n_jobs
    t_machine = [0.0] * n_machines
    t_agv = [0.0] * n_agvs
    agv_pos = [0] * n_agvs  # depot
    job_pos = [0] * n_jobs  # depot
    op_count = [0] * n_jobs

    events: list[OpEvent] = []

    for seq_pos, job_id in enumerate(chrom.op_sequence):
        j = job_id - 1
        op = _next_op_global(inst, job_id, op_count[j])
        g = op.global_index
        machine_id = chrom.machine_assign[g]
        processing = op.processing_time(machine_id)

        start_loc = job_pos[j]
        end_loc = machine_id  # machine m at location m
        need_transport = start_loc != end_loc

        agv_id: int | None = None
        empty_t = 0.0
        loaded_t = 0.0
        transport_finish = t_job[j]

        if need_transport:
            loaded_t = inst.layout.time(start_loc, end_loc)
            if agv_mode == "dynamic":
                best: tuple[float, int, float] | None = None
                for cand_id in range(1, n_agvs + 1):
                    a = cand_id - 1
                    et = inst.layout.time(agv_pos[a], start_loc)
                    empty_finish = t_agv[a] + et
                    pickup = max(empty_finish, t_job[j])
                    drop = pickup + loaded_t
                    if best is None or drop + 1e-12 < best[0] or (
                        abs(drop - best[0]) <= 1e-12 and cand_id < best[1]
                    ):
                        best = (drop, cand_id, et)
                assert best is not None
                drop, agv_id, empty_t = best
            else:
                agv_id = chrom.agv_assign[g] if agv_mode == "operation" else chrom.agv_assign[seq_pos]
                a = agv_id - 1
                empty_t = inst.layout.time(agv_pos[a], start_loc)
                empty_finish = t_agv[a] + empty_t
                pickup = max(empty_finish, t_job[j])
                drop = pickup + loaded_t
            a = agv_id - 1
            t_agv[a] = drop
            agv_pos[a] = end_loc
            transport_finish = drop
            if empty_t < 0 or loaded_t < 0:
                raise ValueError("negative travel time")

        job_ready = t_job[j]
        machine_ready = t_machine[machine_id - 1]
        start = max(job_ready, machine_ready, transport_finish)
        finish = start + processing
        t_machine[machine_id - 1] = finish
        t_job[j] = finish
        job_pos[j] = end_loc
        op_count[j] += 1

        eps = 1e-9
        events.append(
            OpEvent(
                seq_pos=seq_pos,
                job_id=job_id,
                op_index=op.op_index,
                global_index=g,
                machine_id=machine_id,
                agv_id=agv_id,
                from_loc=start_loc,
                to_loc=end_loc,
                empty_travel=empty_t,
                loaded_travel=loaded_t,
                transport_finish=transport_finish,
                start=start,
                finish=finish,
                processing=processing,
                job_ready=job_ready,
                machine_ready=machine_ready,
                bound_by_job=abs(start - job_ready) <= eps,
                bound_by_machine=abs(start - machine_ready) <= eps,
                bound_by_transport=abs(start - transport_finish) <= eps,
            )
        )

    # precedence sanity: within each job, finishes nondecreasing and ops sequential
    for job in inst.jobs:
        prev_fin = -1.0
        for op in job.operations:
            ev = next(e for e in events if e.global_index == op.global_index)
            if ev.start + 1e-9 < prev_fin:
                raise RuntimeError(
                    f"precedence violated job {job.job_id} op {op.op_index}: "
                    f"start {ev.start} < prev finish {prev_fin}"
                )
            prev_fin = ev.finish

    cmax = max(t_job) if t_job else 0.0
    sched = Schedule(
        cmax=float(cmax),
        events=events,
        machine_finish=list(t_machine),
        job_finish=list(t_job),
        agv_finish=list(t_agv),
    )
    # Lazy import avoids cycles; critical.py imports Schedule/OpEvent only.
    from .critical import critical_operations

    info = critical_operations(sched)
    sched.critical_globals = info.critical_globals
    # Opt-in trajectory hook (no-op unless record_traj is active). Does not
    # change the returned schedule or touch the RNG.
    from .traj import observe_cmax
    observe_cmax(sched.cmax)
    return sched


def cmax(inst: FJSPAGVInstance, chrom: Chromosome, *, agv_mode: str = "position") -> float:
    return decode(inst, chrom, validate=True, agv_mode=agv_mode).cmax
