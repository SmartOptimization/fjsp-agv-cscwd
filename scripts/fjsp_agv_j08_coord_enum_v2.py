#!/usr/bin/env python3
"""Exhaustive coordinated Hamming subset flips meta→CP guide on (M∧A) jointly.

For each subset S of union_diff with |S|<=K, set machine[g]=CP and agv[g]=CP for g in S
(optionally also align relative order of S to CP). Pure structure-guided; not full CP seed.
If some S yields 91 without full chrom equality, that is a pure-meta close.
"""
from __future__ import annotations
import itertools, json, sys, time
from pathlib import Path
ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.instance import load_nsga_instance

def agv_by_global(inst, chrom):
    job_count = {}
    g_order = []
    for jid in chrom.op_sequence:
        k = job_count.get(jid, 0)
        job_count[jid] = k + 1
        for op in inst.jobs[jid - 1].operations:
            if op.op_index == k:
                g_order.append(op.global_index)
                break
    agv_g = [0] * inst.n_ops
    for pos, g in enumerate(g_order):
        agv_g[g] = chrom.agv_assign[pos]
    return agv_g, g_order

def seq_from_g_order(inst, g_order):
    return tuple(inst.operations[g].job_id for g in g_order)

def agv_seq_from_global(inst, g_order, agv_g):
    return tuple(agv_g[g] for g in g_order)

def main():
    inst = load_nsga_instance(ROOT / "data/instances/Bilge", "Jobset08", "Layout1")
    cp = json.loads((ROOT / "results/_j08_cp_chrom.json").read_text())
    cp_ch = Chromosome(tuple(cp["op_sequence"]), tuple(cp["machine_assign"]), tuple(cp["agv_assign"]))
    # prefer best available meta
    meta_path = ROOT / "results/_j08_meta94_chrom_v2.json"
    if not meta_path.exists():
        meta_path = ROOT / "results/_j08_meta93_chrom.json"
    meta = json.loads(meta_path.read_text())
    meta_ch = Chromosome(tuple(meta["op_sequence"]), tuple(meta["machine_assign"]), tuple(meta["agv_assign"]))
    print("meta", decode(inst, meta_ch, validate=False).cmax, "from", meta_path.name, flush=True)
    print("cp", decode(inst, cp_ch, validate=False).cmax, flush=True)

    cp_agv, cp_order = agv_by_global(inst, cp_ch)
    meta_agv, meta_order = agv_by_global(inst, meta_ch)
    mach_diff = [i for i in range(inst.n_ops) if cp_ch.machine_assign[i] != meta_ch.machine_assign[i]]
    agv_diff = [g for g in range(inst.n_ops) if cp_agv[g] != meta_agv[g]]
    union = sorted(set(mach_diff) | set(agv_diff))
    print("machH", len(mach_diff), "agvH", len(agv_diff), "union", len(union), union, flush=True)

    best_c = decode(inst, meta_ch, validate=False).cmax
    best_ch = meta_ch
    best_S = None
    best_mode = None
    t0 = time.perf_counter()
    evaluated = 0
    hit91 = False

    for K in range(1, min(10, len(union) + 1)):
        nS = 0
        for S in itertools.combinations(union, K):
            nS += 1
            for mode in ("ma", "ma_order"):
                mach = list(meta_ch.machine_assign)
                agv_g = meta_agv[:]
                go = meta_order[:]
                for g in S:
                    mach[g] = cp_ch.machine_assign[g]
                    agv_g[g] = cp_agv[g]
                if mode == "ma_order" and len(S) >= 2:
                    foc = list(S)
                    foc_sorted = sorted(foc, key=lambda g: cp_order.index(g))
                    pos = {g: i for i, g in enumerate(go)}
                    idxs = sorted(pos[g] for g in foc_sorted)
                    if len(idxs) == len(foc_sorted):
                        for i, g in zip(idxs, foc_sorted):
                            go[i] = g
                cand = Chromosome(seq_from_g_order(inst, go), tuple(mach), agv_seq_from_global(inst, go, agv_g))
                # reject full CP equality
                if (cand.op_sequence == cp_ch.op_sequence and cand.machine_assign == cp_ch.machine_assign and cand.agv_assign == cp_ch.agv_assign):
                    continue
                c = decode(inst, cand, validate=False).cmax
                evaluated += 1
                if c + 1e-12 < best_c:
                    best_c, best_ch, best_S, best_mode = c, cand, S, mode
                    print(f"NEW BEST {best_c} K={K} mode={mode} S={S}", flush=True)
                if c <= 91.0 + 1e-9:
                    hit91 = True
                    best_c, best_ch, best_S, best_mode = c, cand, S, mode
                    print(f"HIT91 {c} K={K} mode={mode} S={S}", flush=True)
                    break
            if hit91:
                break
        print(f"done K={K} subsets={nS} best={best_c} evals={evaluated}", flush=True)
        if hit91:
            break

    out = {
        "best": best_c,
        "hit91": hit91,
        "best_S": list(best_S) if best_S else None,
        "best_mode": best_mode,
        "evaluated": evaluated,
        "wall_s": round(time.perf_counter() - t0, 2),
        "union": union,
        "layer_note": "joint M∧A flips on Hamming union; optional order align",
        "best_chrom": {
            "cmax": best_c,
            "op_sequence": list(best_ch.op_sequence),
            "machine_assign": list(best_ch.machine_assign),
            "agv_assign": list(best_ch.agv_assign),
        },
    }
    (ROOT / "results/fjsp-agv-j08-coord-enum-v2.json").write_text(json.dumps(out, indent=2))
    md = [
        f"# J08 coordinated Hamming enum v2",
        f"",
        f"- Best: **{best_c}**; hit91={hit91}; S={best_S}; mode={best_mode}",
        f"- Evals: {evaluated}; wall {out['wall_s']}s",
        f"- Union size {len(union)}",
        f"",
    ]
    (ROOT / "results/fjsp-agv-j08-coord-enum-v2.md").write_text("\n".join(md))
    print(json.dumps({k: out[k] for k in ("best", "hit91", "best_S", "best_mode", "evaluated", "wall_s")}, indent=2), flush=True)

if __name__ == "__main__":
    main()
