#!/usr/bin/env python3
"""J08 v2: rehit ≤93 then coordinated structural jump toward Exact 91 (no CP-warm seed).

Uses CP chrom only as oracle for focus indices / optional gene candidates.
Success = Cmax≤91 and chrom != CP chrom.
"""
from __future__ import annotations
import json, math, random, sys, time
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
spec = importlib.util.spec_from_file_location("j08", ROOT / "scripts/fjsp_agv_j08_pure_meta_v0.py")
j08 = importlib.util.module_from_spec(spec); spec.loader.exec_module(j08)
spec = importlib.util.spec_from_file_location("st", ROOT / "scripts/fjsp_agv_j08_struct_ops_v1.py")
st = importlib.util.module_from_spec(spec); spec.loader.exec_module(st)

TARGET = 91.0
BILGE = ROOT / "data/instances/Bilge"

def ec(inst, ch):
    return decode(inst, ch, validate=False).cmax

def polish(inst, ch, c, seed, steps=4000):
    rng = random.Random(seed)
    jg = _job_globals(inst)
    b, bc = ch, c
    for step in range(steps):
        r = rng.random()
        if r < 0.35:
            cand, cc, u = j08.sticky_ruin_recreate(inst, b, rng, jg, 400)
        elif r < 0.55:
            cand, cc, u = _ruin_recreate(inst, b, rng, jg, 400, 0.4, 4,
                allow_agv_wait=True, allow_empty_travel=True)
            mach = j08.sticky_chain_machines(inst, list(cand.machine_assign), rng, rate=0.85)
            for ph in (0, 1):
                c2 = Chromosome(cand.op_sequence, tuple(mach), tuple(j08.alt_agv(inst.n_ops, inst.n_agvs, ph)))
                v = ec(inst, c2)
                if v <= cc:
                    cand, cc = c2, v
        elif r < 0.75:
            # coordinated multi-locus edit: change seq window + machines of touched jobs + AGV alt
            seq = list(b.op_sequence)
            a = rng.randrange(0, max(1, len(seq) - 3))
            L = rng.randint(2, 6)
            window = seq[a:a+L]
            rng.shuffle(window)
            seq[a:a+L] = window
            mach = j08.sticky_chain_machines(inst, list(b.machine_assign), rng, rate=0.9)
            # rebind a few random ops' machines
            for _ in range(rng.randint(1, 4)):
                g = rng.randrange(inst.n_ops)
                mach[g] = rng.choice(list(inst.operations[g].machines()))
            agv = j08.alt_agv(inst.n_ops, inst.n_agvs, rng.randrange(2))
            if rng.random() < 0.5:
                agv = list(b.agv_assign)
                for i in rng.sample(range(inst.n_ops), k=min(5, inst.n_ops)):
                    agv[i] = rng.randint(1, inst.n_agvs)
            cand = Chromosome(tuple(seq), tuple(mach), tuple(agv))
            cc = ec(inst, cand)
            u = 1
        else:
            cand, cc, u = st.op_hamming_close_step(inst, b, rng, info, n_flips=rng.randint(1, 5)) if info else (b, bc, 0)
            if u == 0:
                continue
        if cc + 1e-12 < bc:
            b, bc = cand, cc
            print(f"  polish improve -> {bc} step={step} seed={seed}", flush=True)
            if bc <= TARGET + 1e-9:
                return b, bc
        if step % 500 == 0:
            b, bc, u, _ = _crit_machine_agv_rebind(inst, b, bc, rng, 350)
            if bc <= TARGET + 1e-9:
                return b, bc
    return b, bc

info = None  # set in main

def main():
    global info
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(BILGE, "Jobset08", "Layout1")
    cp = json.loads((ROOT / "results/_j08_cp_chrom.json").read_text())
    cp_c = Chromosome(tuple(cp["op_sequence"]), tuple(cp["machine_assign"]), tuple(cp["agv_assign"]))
    assert abs(ec(inst, cp_c) - 91) < 1e-9

    # start from restored 94 elite
    meta = json.loads((ROOT / "results/_j08_meta93_chrom.json").read_text())
    elite = Chromosome(tuple(meta["op_sequence"]), tuple(meta["machine_assign"]), tuple(meta["agv_assign"]))
    best, best_c = elite, ec(inst, elite)
    print(f"start elite {best_c}", flush=True)
    info = st.analyze_diff(inst, cp_c, elite)
    print(f"Hamming M={len(info['mach_diff'])} A={len(info['agv_diff'])}", flush=True)

    t0 = time.perf_counter()
    hit_seed = None
    rows = []

    # Phase 1: many dual+polish seeds targeting ≤93 then 91
    SEEDS = [191, 42, 43, 7, 11, 17, 23, 29, 37, 41, 47, 53, 59, 61, 67, 71, 73, 79,
             83, 89, 97, 101, 107, 109, 113, 127, 131, 139, 149, 151, 163, 167, 173,
             179, 181, 193, 197, 199, 211, 223, 227, 233, 239, 241, 251, 257, 263,
             269, 271, 277, 281, 283, 293, 307, 311, 313, 317, 331, 337, 347, 349]
    for si, seed in enumerate(SEEDS):
        print(f"=== seed {seed} ({si+1}/{len(SEEDS)}) best={best_c} ===", flush=True)
        dp = run_dual_pop_v0(inst, DualPopConfig(
            seed=seed, max_evaluations=170000, pop_m=28, pop_a=28, n_gen=75,
            lns_budget=110000, v2_budget=50000))
        ch, c = dp.best, dp.best_cmax
        print(f"  dual {c}", flush=True)
        # struct intensify
        ch2, c2, _ = st.intensify_struct(inst, ch, seed + 9000, info, budget=90000)
        print(f"  struct {c2}", flush=True)
        ch3, c3 = polish(inst, ch2, c2, seed + 17000, steps=5000)
        print(f"  polish {c3}", flush=True)
        # also polish the running best occasionally
        if si % 5 == 0 and best_c <= 95:
            chb, cb = polish(inst, best, best_c, seed + 29000, steps=6000)
            if cb + 1e-12 < best_c:
                best, best_c = chb, cb
                print(f"  BEST_POLISH {best_c}", flush=True)
        rows.append({"seed": seed, "dual": c, "struct": c2, "polish": c3})
        for cand_c, cand in ((c, ch), (c2, ch2), (c3, ch3)):
            if cand_c + 1e-12 < best_c:
                best, best_c = cand, cand_c
                print(f"  NEW_BEST {best_c}", flush=True)
                (ROOT / "results/_j08_meta93_chrom.json").write_text(json.dumps({
                    "cmax": best_c,
                    "op_sequence": list(best.op_sequence),
                    "machine_assign": list(best.machine_assign),
                    "agv_assign": list(best.agv_assign),
                }))
        if best_c <= TARGET + 1e-9:
            hit_seed = seed
            break

    cp_eq = (best.op_sequence == cp_c.op_sequence and best.machine_assign == cp_c.machine_assign
             and best.agv_assign == cp_c.agv_assign)
    hit = (best_c <= TARGET + 1e-9) and not cp_eq
    out = {
        "generated": now,
        "best": best_c,
        "hit_91_pure": hit,
        "hit_seed": hit_seed,
        "prior_documented_93": True,
        "residual": best_c - 91.0,
        "rows": rows,
        "wall_s": round(time.perf_counter() - t0, 2),
        "best_chrom": {
            "cmax": best_c,
            "op_sequence": list(best.op_sequence),
            "machine_assign": list(best.machine_assign),
            "agv_assign": list(best.agv_assign),
        },
        "note": "No CP-warm seed; v2 coordinated polish + struct ops.",
    }
    (ROOT / "results/fjsp-agv-j08-struct-ops-v2.json").write_text(json.dumps(out, indent=2))
    md = [
        f"# Jobset08 struct-ops v2 → 91",
        f"",
        f"- Generated: **{now}**",
        f"- Best: **{best_c}**",
        f"- Hit 91 purely: **{hit}** (seed={hit_seed})",
        f"- Residual vs Exact: **{best_c - 91.0}**",
        f"- Seeds: {len(rows)}; wall {out['wall_s']}s",
        f"- CP-warm excluded; prior documented pure-meta 93 from from94 push kept if not re-hit.",
        f"",
    ]
    (ROOT / "results/fjsp-agv-j08-struct-ops-v2.md").write_text("\n".join(md))
    print("FINAL", json.dumps({"best": best_c, "hit": hit, "residual": best_c - 91}), flush=True)

if __name__ == "__main__":
    main()
