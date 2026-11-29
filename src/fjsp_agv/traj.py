"""Optional incumbent-trajectory recorder.

Opt-in via ``record_traj``; when unset, ``observe_cmax`` is a no-op.
Must not touch the RNG or change decoder/search return values.
"""
from __future__ import annotations

import json
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator


@dataclass
class IncumbentTraj:
    path: Path
    t0: float = field(default_factory=time.perf_counter)
    n_obs: int = 0
    best: float | None = None
    events: list[dict] = field(default_factory=list)

    def observe(self, cmax: float) -> None:
        self.n_obs += 1
        c = float(cmax)
        if self.best is None or c + 1e-12 < self.best:
            self.best = c
            self.events.append({
                "t": time.perf_counter() - self.t0,
                "evals": self.n_obs,
                "cmax": c,
            })

    def finalize(self, cmax: float | None = None, evals_official: int | None = None) -> dict:
        final_c = float(
            cmax if cmax is not None else (self.best if self.best is not None else float("inf"))
        )
        rec = {
            "t": time.perf_counter() - self.t0,
            "evals": int(evals_official if evals_official is not None else self.n_obs),
            "cmax": final_c,
            "final": True,
            "n_obs": self.n_obs,
        }
        self.events.append(rec)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as f:
            for e in self.events:
                f.write(json.dumps(e) + "\n")
        return rec


_TRAJ: ContextVar[IncumbentTraj | None] = ContextVar("fjsp_agv_traj", default=None)


def observe_cmax(cmax: float) -> None:
    tr = _TRAJ.get()
    if tr is not None:
        tr.observe(cmax)


@contextmanager
def record_traj(path: str | Path) -> Iterator[IncumbentTraj]:
    tr = IncumbentTraj(path=Path(path))
    token = _TRAJ.set(tr)
    try:
        yield tr
    finally:
        _TRAJ.reset(token)
