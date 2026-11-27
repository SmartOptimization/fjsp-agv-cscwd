#!/usr/bin/env python3
"""Intensify from verified pure-meta 93 chrom toward Exact 91 with coordinated ops + enum."""
from __future__ import annotations
import itertools, json, math, random, sys, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.dual_pop_v0 import DualPopConfig, run_dual_pop_v0
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import _crit_machine_agv_rebind, _job_globals, _ruin_recreate
import importlib.util
spec = importlib.util.spec_from_file_location("j08pm", ROOT / "scripts/fjsp_agv_j08_pure_meta_v0.py")
j08pm = importlib.util.module_from_spec(spec); spec.loader.exec_module(j08pm)
# reuse coord ops
spec2 = importlib.util.spec_from_file_location("coord", ROOT / "scripts/fjsp_agv_j08_coord_ops_v2.py")
coord = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(coord)

TARGET = 91.0

def eval_c(inst, chrom):
    return decode(inst, chrom, validate=False).cmax

def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(ROOT / "data/instances/Bilge", "Jobset08", "Layout1")
    cp_d = json.loads((ROOT / "results/_j08_cp_chrom.json").read_text())
    cp = Chromosome(tuple(cp_d["op_sequence"]), tuple(cp_d["machine_assign"]), tuple(cp_d["agv_assign"]))
    meta_d = json.loads((ROOT / "results/_j08_meta93_chrom.json").read_text())
    meta = Chromosome(tuple(meta_d["op_sequence"]), tuple(meta_d["machine_assign"]), tuple(meta_d["agv_assign"]))
    meta_c = eval_c(inst, meta)
    assert abs(meta_c - 93) < 1e-6, meta_c
    assert abs(eval_c(inst, cp) - 91) < 1e-6
    print(f"from93 start meta={meta_c} target=91", flush=True)
    info = coord.analyze_diff(inst, cp, meta)
    print(f"DIFF mach={len(info['mach_diff'])} agv={len(info['agv_diff'])} union={len(info['union_diff'])}", flush=True)
    print(f"mach_diff={info['mach_diff']}", flush=True)
    print(f"agv_diff={info['agv_diff']}", flush=True)

    # Enum from 93
    best_c, best = meta_c, meta
    hit = None
    meta_agv, meta_order = coord.agv_by_global(inst, meta)
    cp_agv, cp_order = info["cp_agv_g"], info["cp_order"]
    union = info["union_diff"]
    evaluated = 0
    t0 = time.perf_counter()
    for K in range(1, min(12, len(union) + 1)):
        for S in itertools.combinations(union, K):
            for mode in ("ma", "ma_order"):
                mach = list(meta.machine_assign)
                agv_g = meta_agv[:]
                go = meta_order[:]
                for g in S:
                    mach[g] = cp.machine_assign[g]
                    agv_g[g] = cp_agv[g]
                if mode == "ma_order" and len(S) >= 2:
                    foc = sorted(S, key=lambda g: cp_order.index(g))
                    pos = {g: i for i, g in enumerate(go)}
                    idxs = sorted(pos[g] for g in foc)
                    if len(idxs) == len(foc):
                        for i, g in zip(idxs, foc):
                            go[i] = g
                cand = Chromosome(coord.seq_from_g_order(inst, go), tuple(mach), coord.agv_seq_from_global(inst, go, agv_g))
                if coord.chrom_eq(cand, cp):
                    continue
                c = eval_c(inst, cand)
                evaluated += 1
                if c + 1e-12 < best_c:
                    best_c, best = c, cand
                    print(f"ENUM NEW {best_c} K={K} mode={mode} S={S}", flush=True)
                if c <= TARGET + 1e-9:
                    hit = f"enum_K{K}_{mode}"
                    best_c, best = c, cand
                    print(f"HIT91 {hit}", flush=True)
                    break
            if hit:
                break
        print(f"enum K={K} best={best_c} evals={evaluated}", flush=True)
        if hit:
            break

    # Coordinated intensify multi-seed from 93
    if hit is None:
        SEEDS = [1,2,3,5,7,11,13,17,19,23,29,31,37,41,42,43,47,53,59,61,67,71,73,79,83,89,97,101,107,109,113,127,131,139,149,151,163,167,173,179,181,191]
        for seed in SEEDS:
            chrom, c, used = coord.intensify_coord(inst, meta, seed, info, cp, budget=160000, elite_pool=[(meta_c, meta), (best_c, best)])
            print(f"seed {seed}: best={c} hit={c<=TARGET+1e-9}", flush=True)
            if c + 1e-12 < best_c:
                best_c, best = c, chrom
            if c <= TARGET + 1e-9 and not coord.chrom_eq(chrom, cp):
                hit = seed
                break
            if time.perf_counter() - t0 > 5400:
                print("5h/1.5h cap", flush=True)
                break

    pure = hit is not None and not coord.chrom_eq(best, cp)
    out = {
        "generated": now,
        "meta_start": meta_c,
        "best_pure": best_c,
        "hit_91_pure": pure,
        "hit_seed": hit,
        "residual": best_c - 91.0,
        "enum_evals": evaluated,
        "diff": {"mach": info["mach_diff"], "agv": info["agv_diff"], "union": info["union_diff"]},
        "best_chrom": {"cmax": best_c, "op_sequence": list(best.op_sequence), "machine_assign": list(best.machine_assign), "agv_assign": list(best.agv_assign)},
        "wall_s": round(time.perf_counter() - t0, 2),
    }
    (ROOT / "results/fjsp-agv-j08-coord-from93-v2.json").write_text(json.dumps(out, indent=2))
    md = [
        f"# J08 coord from verified meta-93 → 91",
        f"",
        f"- Generated: **{now}**",
        f"- Start: **{meta_c}**; best: **{best_c}**; hit91_pure={pure} (seed={hit})",
        f"- Residual: **{best_c-91:.0f}**; enum evals {evaluated}; wall {out['wall_s']}s",
        f"- Mach Hamming {len(info['mach_diff'])}; AGV {len(info['agv_diff'])}",
        f"",
    ]
    (ROOT / "results/fjsp-agv-j08-coord-from93-v2.md").write_text("\n".join(md))
    print(json.dumps({k: out[k] for k in ("best_pure", "hit_91_pure", "hit_seed", "residual", "wall_s")}, indent=2), flush=True)

if __name__ == "__main__":
    main()
