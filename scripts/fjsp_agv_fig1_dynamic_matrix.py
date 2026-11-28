#!/usr/bin/env python3
"""Recompute the official dynamic-decoder Fig. 1 witnesses.

Distinguishes:
  (a) all single-operation machine neighbours of the whole incumbent schedule
  (b) the complete job-5 eligible-machine route matrix (3 x 3).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.checker import check_schedule
from fjsp_agv.decoder import decode
from fjsp_agv.ga_v0 import Chromosome
from fjsp_agv.instance import load_nsga_instance

BILGE = ROOT / "data/instances/Bilge"
SRC = ROOT / "results/literature/fig1-dynamic-verified.json"
OUT = ROOT / "results/literature/fig1-dynamic-matrix.json"
JOB_ID = 5


def ev(inst, chrom):
    return float(decode(inst, chrom, validate=False, agv_mode="dynamic").cmax)


def main() -> int:
    prev = json.loads(SRC.read_text(encoding="utf-8"))
    inst = load_nsga_instance(BILGE, "Jobset05", "Layout2")
    S = tuple(int(x) for x in prev["chromosome"]["op_sequence"])
    M0 = list(int(x) for x in prev["chromosome"]["machine_assign"])
    A = tuple(1 for _ in M0)  # ignored under dynamic
    inc = Chromosome(S, tuple(M0), A)
    inc_c = ev(inst, inc)
    audit = check_schedule(inst, inc, agv_mode="dynamic")
    assert abs(inc_c - 57.0) < 1e-12, inc_c
    assert audit.ok, audit.errors

    ops = inst.jobs[JOB_ID - 1].operations
    assert len(ops) == 2
    elig = [tuple(op.machines()) for op in ops]
    # first: M3,M4,M2 ; second: M1,M2,M4
    matrix = []
    for m1 in elig[0]:
        row = []
        for m2 in elig[1]:
            M = M0[:]
            M[ops[0].global_index] = m1
            M[ops[1].global_index] = m2
            c = ev(inst, Chromosome(S, tuple(M), A))
            row.append({"route": [m1, m2], "cmax": c, "delta": c - inc_c})
        matrix.append({"first_machine": elig[0][0] if False else m1, "cells": row})
    # rebuild cleanly as list of rows in eligible order
    matrix_rows = []
    for m1 in elig[0]:
        cells = []
        for m2 in elig[1]:
            M = M0[:]
            M[ops[0].global_index] = m1
            M[ops[1].global_index] = m2
            c = ev(inst, Chromosome(S, tuple(M), A))
            cells.append({"second_machine": m2, "cmax": c, "delta": c - inc_c})
        matrix_rows.append({"first_machine": m1, "cells": cells})

    # (a) all single-operation neighbours of the whole schedule
    neigh = []
    for op in inst.operations:
        cur = M0[op.global_index]
        for mid in op.machines():
            if mid == cur:
                continue
            M = M0[:]
            M[op.global_index] = mid
            c = ev(inst, Chromosome(S, tuple(M), A))
            neigh.append(
                {
                    "job_id": op.job_id,
                    "op": op.op_index + 1,
                    "g": op.global_index,
                    "from_m": cur,
                    "to_m": mid,
                    "cmax": c,
                    "delta": c - inc_c,
                }
            )
    n_better = sum(1 for x in neigh if x["delta"] < -1e-12)
    n_equal = sum(1 for x in neigh if abs(x["delta"]) <= 1e-12)
    n_worse = sum(1 for x in neigh if x["delta"] > 1e-12)

    # improved route
    Mimp = M0[:]
    Mimp[ops[0].global_index] = 4
    Mimp[ops[1].global_index] = 4
    imp_c = ev(inst, Chromosome(S, tuple(Mimp), A))

    # lookup helpers
    def cell(m1, m2):
        for r in matrix_rows:
            if r["first_machine"] == m1:
                for c in r["cells"]:
                    if c["second_machine"] == m2:
                        return c["cmax"]
        raise KeyError((m1, m2))

    out = {
        "stamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S CST"),
        "decoder": "dynamic earliest-delivery; ties = smaller AGV id; A genes ignored",
        "instance": "Jobset05+Layout2 (EX52)",
        "job": 5,
        "eligible": {"O5_1": list(elig[0]), "O5_2": list(elig[1])},
        "incumbent_cmax": inc_c,
        "incumbent_route": [2, 2],
        "improved_cmax": imp_c,
        "improved_route": [4, 4],
        "note": (
            "(a) single_op_neighbours are every one-operation machine change of the "
            "whole incumbent schedule, not only job 5. (b) job5_route_matrix is the "
            "Cartesian product of job 5's eligible machines; only those two machines vary."
        ),
        "single_op_neighbours": {
            "n": len(neigh),
            "n_better": n_better,
            "n_equal": n_equal,
            "n_worse": n_worse,
            "all": neigh,
        },
        "job5_route_matrix": {
            "row_axis": "O5,1 eligible machines in instance order",
            "col_axis": "O5,2 eligible machines in instance order",
            "rows": matrix_rows,
            "known_cells": {
                "(M2,M2)": cell(2, 2),
                "(M4,M2)": cell(4, 2),
                "(M2,M4)": cell(2, 4),
                "(M4,M4)": cell(4, 4),
            },
        },
        "chromosome": {"op_sequence": list(S), "machine_assign": list(M0)},
        "audit_ok": audit.ok,
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
    print(f"incumbent {inc_c} improved {imp_c}")
    print(f"single-op neighbours n={len(neigh)} better={n_better} equal={n_equal} worse={n_worse}")
    print("job-5 route matrix (rows O5,1 = M3,M4,M2; cols O5,2 = M1,M2,M4):")
    hdr = "        " + "  ".join(f"M{m2:>2}" for m2 in elig[1])
    print(hdr)
    for r in matrix_rows:
        vals = "  ".join(f"{c['cmax']:5.0f}" for c in r["cells"])
        print(f"  M{r['first_machine']:<2}  {vals}")
    # sanity vs previous witness
    assert n_better == 0 and n_equal == 0 and n_worse == 26
    assert abs(cell(2, 2) - 57) < 1e-12
    assert abs(cell(4, 2) - 65) < 1e-12
    assert abs(cell(2, 4) - 66) < 1e-12
    assert abs(cell(4, 4) - 56) < 1e-12
    print("matches previous 57/65/66/56 witnesses")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
