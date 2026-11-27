"""Load Deroussi–Norre FJSP-AGV jobsets (machine-group format) + travel layout.

DeroussiNorre line format (after header ``n_jobs n_machines n_agvs``):
  n_ops  (n_cands m1 m2 ... mn time)*n_ops
where each op has ``n_cands`` eligible machines sharing one processing time.

Homayouni_fattahi / Deroussi folders under FJSPT are solver *result* dumps, not
instances — see expand results md.
"""
from __future__ import annotations

from pathlib import Path

from .instance import (
    AGVFleet,
    FJSPAGVInstance,
    Job,
    Layout,
    MachineOption,
    Operation,
    _nums,
    load_layout,
)


def load_deroussi_jobset(path: Path | str):
    path = Path(path)
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    header = [int(x) for x in _nums(lines[0])]
    if len(header) < 3:
        raise ValueError(f"{path}: need n_jobs n_machines n_agvs")
    n_jobs, n_machines, n_agvs = header[0], header[1], header[2]
    jobs: list[Job] = []
    flat: list[Operation] = []
    work: list[int] = []
    g = 0
    if len(lines) - 1 != n_jobs:
        raise ValueError(f"{path}: expected {n_jobs} job lines, got {len(lines)-1}")
    for jid, ln in enumerate(lines[1:], start=1):
        raw = _nums(ln)
        n_ops = int(raw[0])
        pos = 1
        ops: list[Operation] = []
        for oi in range(n_ops):
            n_cands = int(raw[pos])
            pos += 1
            mids = [int(raw[pos + k]) for k in range(n_cands)]
            pos += n_cands
            pt = float(raw[pos])
            pos += 1
            for mid in mids:
                if mid < 1 or mid > n_machines:
                    raise ValueError(f"{path}: machine {mid} out of 1..{n_machines}")
            options = tuple(MachineOption(machine_id=m, processing_time=pt) for m in mids)
            op = Operation(job_id=jid, op_index=oi, global_index=g, options=options)
            ops.append(op)
            flat.append(op)
            work.append(jid)
            g += 1
        if pos != len(raw):
            raise ValueError(f"{path}: job {jid} trailing tokens at pos={pos} len={len(raw)}")
        jobs.append(Job(job_id=jid, operations=tuple(ops)))
    return n_jobs, n_machines, n_agvs, tuple(jobs), tuple(flat), tuple(work)


def load_deroussi_instance(
    jobset_path: Path | str,
    layout_path: Path | str,
    name: str | None = None,
) -> FJSPAGVInstance:
    jobset_path = Path(jobset_path)
    layout_path = Path(layout_path)
    n_jobs, n_machines, n_agvs, jobs, ops, work = load_deroussi_jobset(jobset_path)
    layout = load_layout(layout_path)
    if layout.n_locations <= n_machines:
        raise ValueError(
            f"layout has {layout.n_locations} locs but n_machines={n_machines}"
        )
    return FJSPAGVInstance(
        name=name or jobset_path.stem,
        n_jobs=n_jobs,
        n_machines=n_machines,
        n_agvs=n_agvs,
        jobs=jobs,
        operations=ops,
        layout=layout,
        source_jobset=str(jobset_path),
        source_layout=str(layout_path),
        work=work,
    )
