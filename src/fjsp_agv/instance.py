"""Unified FJSP-AGV instance model and loaders.

Format choice (documented): NSGA-II-FJSP-AGVs text files under
`datasets/FJSP_AGVs/{Bilge and Ulusoy,Brandimarte_Data}/`.

Jobset / Mk header line: ``n_jobs  n_machines  n_agvs``
Each job line: ``n_ops`` then, for each op,
``n_cands  (machine_id processing_time)*n_cands`` (1-based machine ids).

Layout file: first line = matrix dimension hint (ignored if rows speak);
remaining rows = travel-time matrix indexed by location id.
Location 0 is the load/unload (L/U) depot; machine *m* maps to location *m*.
Travel times may be float (Brandimarte Layout).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence


_NUM = re.compile(r"[0-9]+(?:\.[0-9]+)?")


def _nums(line: str) -> list[float]:
    return [float(x) for x in _NUM.findall(line)]


@dataclass(frozen=True)
class MachineOption:
    machine_id: int  # 1-based
    processing_time: float


@dataclass(frozen=True)
class Operation:
    job_id: int  # 1-based
    op_index: int  # 0-based within job
    global_index: int  # 0-based flat index across all ops (machine-gene order)
    options: tuple[MachineOption, ...]

    def machines(self) -> list[int]:
        return [o.machine_id for o in self.options]

    def processing_time(self, machine_id: int) -> float:
        for o in self.options:
            if o.machine_id == machine_id:
                return o.processing_time
        raise KeyError(f"machine {machine_id} not eligible for job {self.job_id} op {self.op_index}")


@dataclass(frozen=True)
class Job:
    job_id: int
    operations: tuple[Operation, ...]


@dataclass(frozen=True)
class Layout:
    """Travel-time matrix between locations (index 0 = L/U depot)."""

    travel: tuple[tuple[float, ...], ...]  # square
    n_locations: int

    def time(self, src: int, dst: int) -> float:
        if src < 0 or dst < 0 or src >= self.n_locations or dst >= self.n_locations:
            raise IndexError(f"bad locations {src}->{dst} (n={self.n_locations})")
        t = self.travel[src][dst]
        if t < 0:
            raise ValueError(f"negative travel {src}->{dst}: {t}")
        return t


@dataclass(frozen=True)
class AGVFleet:
    n_agvs: int
    # AGVs are homogeneous in v0; start at depot (location 0).


@dataclass
class FJSPAGVInstance:
    name: str
    n_jobs: int
    n_machines: int
    n_agvs: int
    jobs: tuple[Job, ...]
    operations: tuple[Operation, ...]  # flat, global_index order
    layout: Layout
    source_jobset: str = ""
    source_layout: str = ""
    # work vector: job_id repeated once per op (NSGA-II style), 1-based
    work: tuple[int, ...] = field(default_factory=tuple)

    @property
    def n_ops(self) -> int:
        return len(self.operations)

    def op_of_job(self, job_id: int, op_index: int) -> Operation:
        return self.jobs[job_id - 1].operations[op_index]

    def max_min_processing(self) -> float:
        """Lower bound: max over jobs of sum of min processing times (no travel)."""
        best = 0.0
        for job in self.jobs:
            s = sum(min(o.processing_time for o in op.options) for op in job.operations)
            if s > best:
                best = s
        return best


def load_layout(path: Path | str) -> Layout:
    path = Path(path)
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        raise ValueError(f"empty layout: {path}")
    # First line may be a lone dimension integer; skip if so.
    start = 0
    header = _nums(lines[0])
    if len(header) == 1:
        start = 1
    rows: list[tuple[float, ...]] = []
    for ln in lines[start:]:
        vals = _nums(ln)
        if not vals:
            continue
        rows.append(tuple(vals))
    if not rows:
        raise ValueError(f"no travel rows in {path}")
    n = len(rows)
    for i, r in enumerate(rows):
        if len(r) != n:
            # Brandimarte Layout.txt has 16 cols with first-line "15"; tolerate rectangular
            # by taking min square, or pad — prefer exact square when possible.
            raise ValueError(
                f"layout {path}: row {i} has {len(r)} cols, expected {n} (square)"
            )
        for t in r:
            if t < 0:
                raise ValueError(f"negative travel in {path}")
    return Layout(travel=tuple(rows), n_locations=n)


def load_jobset(path: Path | str) -> tuple[int, int, int, tuple[Job, ...], tuple[Operation, ...], tuple[int, ...]]:
    """Parse Jobset/Mk text. Returns n_jobs, n_machines, n_agvs, jobs, flat ops, work."""
    path = Path(path)
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    header = [int(x) for x in _nums(lines[0])]
    if len(header) < 3:
        raise ValueError(f"invalid header in {path}: {lines[0]}")
    n_jobs, n_machines, n_agvs = header[0], header[1], header[2]
    jobs: list[Job] = []
    flat: list[Operation] = []
    work: list[int] = []
    global_idx = 0
    for j in range(n_jobs):
        raw = _nums(lines[1 + j])
        n_ops = int(raw[0])
        cursor = 1
        ops: list[Operation] = []
        for op_i in range(n_ops):
            n_cands = int(raw[cursor])
            cursor += 1
            options: list[MachineOption] = []
            for _ in range(n_cands):
                mid = int(raw[cursor])
                pt = float(raw[cursor + 1])
                cursor += 2
                if mid < 1 or mid > n_machines:
                    raise ValueError(f"{path}: machine {mid} out of 1..{n_machines}")
                if pt < 0:
                    raise ValueError(f"{path}: negative processing time")
                options.append(MachineOption(machine_id=mid, processing_time=pt))
            op = Operation(
                job_id=j + 1,
                op_index=op_i,
                global_index=global_idx,
                options=tuple(options),
            )
            ops.append(op)
            flat.append(op)
            work.append(j + 1)
            global_idx += 1
        jobs.append(Job(job_id=j + 1, operations=tuple(ops)))
    return n_jobs, n_machines, n_agvs, tuple(jobs), tuple(flat), tuple(work)


def load_jobset_layout(
    jobset_path: Path | str,
    layout_path: Path | str,
    name: str | None = None,
) -> FJSPAGVInstance:
    jobset_path = Path(jobset_path)
    layout_path = Path(layout_path)
    n_jobs, n_machines, n_agvs, jobs, ops, work = load_jobset(jobset_path)
    layout = load_layout(layout_path)
    # Machines must fit in layout indices 1..n_machines
    if layout.n_locations <= n_machines:
        raise ValueError(
            f"layout has {layout.n_locations} locations but n_machines={n_machines} "
            f"(need depot 0 + machines 1..{n_machines})"
        )
    return FJSPAGVInstance(
        name=name or f"{jobset_path.stem}_{layout_path.stem}",
        n_jobs=n_jobs,
        n_machines=n_machines,
        n_agvs=n_agvs,
        jobs=jobs,
        operations=ops,
        layout=layout,
        source_jobset=str(jobset_path.resolve()),
        source_layout=str(layout_path.resolve()),
        work=work,
    )


def load_nsga_instance(
    dataset_dir: Path | str,
    instance_name: str,
    layout_name: str,
) -> FJSPAGVInstance:
    """Load from a directory that holds ``{instance}.txt`` and ``{layout}.txt``."""
    d = Path(dataset_dir)
    return load_jobset_layout(
        d / f"{instance_name}.txt",
        d / f"{layout_name}.txt",
        name=f"{instance_name}_{layout_name}",
    )


DEFAULT_DATA_ROOT = Path("/workspace/fjsp-agv-cscwd/data/instances")


def default_bilge(jobset: str = "Jobset01", layout: str = "Layout1") -> FJSPAGVInstance:
    return load_nsga_instance(DEFAULT_DATA_ROOT / "Bilge", jobset, layout)


def default_mk(instance: str = "Mk01", layout: str = "Layout") -> FJSPAGVInstance:
    return load_nsga_instance(DEFAULT_DATA_ROOT / "Brandimarte", instance, layout)
