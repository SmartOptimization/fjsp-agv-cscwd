#!/usr/bin/env python3
"""Try to replay Meng et al. published mid-size solutions on the FAST parse.

The docx lists machine sequences (job, op) and AGV tracks. We build M from the
machine lists and a linear extension of job+machine precedences as S, then
decode under position-based AGV genes and under the official dynamic rule.
A match of the published makespan is evidence that travel, AGV count, start
location, and Cmax definition agree; a mismatch is reported and is not forced.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import decode
from fjsp_agv.fast_fjspt import load_fast_mk
from fjsp_agv.ga_v0 import Chromosome

SRC = ROOT / "results/literature/meng-improved-bks.txt"

# Meng names -> FAST Brandimarte names (same processing data; T = with travel)
MAP = {
    "MkT03": "Mk03",
    "MKT05": "Mk05",
    "MKT06": "Mk06",
    "MKT08": "Mk08",
    "MKT09": "Mk09",
    "MKT10": "Mk10",
}


def parse_solutions(text: str) -> dict[str, dict]:
    text = text.replace("\r\n", "\n")
    chunks = re.split(r"(?m)^([A-Za-z0-9]+):\s*$", text)
    out = {}
    for i in range(1, len(chunks), 2):
        name = chunks[i]
        body = chunks[i + 1]
        m = re.search(r"Makespan\s*:\s*([0-9.]+)", body)
        if not m:
            continue
        cmax = float(m.group(1))
        machines = defaultdict(list)
        for mm in re.finditer(r"machine:\s*(\d+)\n([^\n]*(?:\n(?!machine:|AGV)[^\n]*)*)", body):
            mid = int(mm.group(1))
            ops = [(int(a), int(b)) for a, b in re.findall(r"\(\s*(\d+)\s+(\d+)\s*\)", mm.group(2))]
            machines[mid] = ops
        agvs = {}
        for am in re.finditer(r"AGV(\d+):\n([^\n]*(?:\n(?!machine:|AGV|[A-Za-z])[^\n]*)*)", body):
            aid = int(am.group(1))
            ops = [(int(a), int(b)) for a, b in re.findall(r"\(\s*(\d+)\s+(\d+)\s*\)", am.group(2))]
            agvs[aid] = ops
        out[name] = {"cmax": cmax, "machines": dict(machines), "agvs": agvs}
    return out


def build_chromosome(inst, rec) -> Chromosome:
    n = inst.n_ops
    M = [0] * n
    assigned = 0
    for mid, ops in rec["machines"].items():
        for job_id, op_no in ops:  # op_no is 1-based
            g = inst.jobs[job_id - 1].operations[op_no - 1].global_index
            M[g] = mid
            assigned += 1
    if assigned != n or any(x == 0 for x in M):
        missing = [i for i, x in enumerate(M) if x == 0]
        raise ValueError(f"machine lists cover {assigned}/{n} ops; missing globals {missing[:8]}")

    # Precedences: job chains and per-machine orders
    succs = defaultdict(set)
    indeg = {g: 0 for g in range(n)}

    def add(u, v):
        if v not in succs[u]:
            succs[u].add(v)
            indeg[v] += 1

    for job in inst.jobs:
        ops = job.operations
        for a, b in zip(ops, ops[1:]):
            add(a.global_index, b.global_index)
    for mid, ops in rec["machines"].items():
        gs = [inst.jobs[j - 1].operations[o - 1].global_index for j, o in ops]
        for a, b in zip(gs, gs[1:]):
            add(a, b)
    # Optional AGV precedences (may over-constrain if tracks skip same-machine ops)
    q = deque([g for g, d in indeg.items() if d == 0])
    order = []
    indeg2 = dict(indeg)
    suc2 = {k: set(v) for k, v in succs.items()}
    while q:
        u = q.popleft()
        order.append(u)
        for v in suc2.get(u, ()):
            indeg2[v] -= 1
            if indeg2[v] == 0:
                q.append(v)
    if len(order) != n:
        raise ValueError(f"job+machine precedences cyclic or incomplete ({len(order)}/{n})")

    # Sequence genes are job ids in the chosen linear extension
    S = tuple(inst.operations[g].job_id for g in order)
    # Position-based AGV genes: default 1; overwrite positions of tracked transports
    A = [1] * n
    # Map global -> sequence position
    # Our chromosome agv_assign is by sequence position
    pos_of = {}
    # Build positions by walking the extension and counting per job
    job_seen = defaultdict(int)
    # Actually op_sequence is job ids; position i corresponds to the job_seen-th op of that job
    # We need global of each sequence position
    job_count = defaultdict(int)
    g_at_pos = []
    for i, jid in enumerate(S):
        k = job_count[jid]
        job_count[jid] += 1
        g = inst.jobs[jid - 1].operations[k].global_index
        g_at_pos.append(g)
        pos_of[g] = i
    for aid, ops in rec["agvs"].items():
        for job_id, op_no in ops:
            g = inst.jobs[job_id - 1].operations[op_no - 1].global_index
            A[pos_of[g]] = aid
    return Chromosome(S, tuple(M), tuple(A))


def main() -> int:
    sols = parse_solutions(SRC.read_text(encoding="utf-8"))
    print("parsed", {k: v["cmax"] for k, v in sols.items() if k in MAP or k.startswith("EX")})
    for meng_name, mk in MAP.items():
        if meng_name not in sols:
            print(f"{meng_name}: not in solution file")
            continue
        rec = sols[meng_name]
        try:
            inst = load_fast_mk(mk, n_agvs=2)
            chrom = build_chromosome(inst, rec)
        except Exception as e:
            print(f"{meng_name} ({mk}): BUILD FAIL published={rec['cmax']} err={e}")
            continue
        pos = decode(inst, chrom, validate=True, agv_mode="position").cmax
        dyn = decode(inst, chrom, validate=True, agv_mode="dynamic").cmax
        match = abs(pos - rec["cmax"]) < 1e-6 or abs(dyn - rec["cmax"]) < 1e-6
        print(
            f"{meng_name} ({mk}): published={rec['cmax']} position={pos} dynamic={dyn} "
            f"match={match} n_ops={inst.n_ops}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
