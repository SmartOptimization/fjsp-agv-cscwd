#!/usr/bin/env python3
"""Recover Jobset08 pure-meta ≤93 via rebind-heavy intensify from dual-191 / 94 elite."""
from __future__ import annotations
import json, random, sys, time
from pathlib import Path
ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.dual_pop_v0 import DualPopConfig, run_dual_pop_v0
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import _crit_machine_agv_rebind, _job_globals
import importlib.util
spec = importlib.util.spec_from_file_location("j08pm", ROOT / "scripts/fjsp_agv_j08_pure_meta_v0.py")
j08pm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(j08pm)

def main():
    inst = load_nsga_instance(ROOT / "data/instances/Bilge", "Jobset08", "Layout1")
    p94 = ROOT / "results/_j08_meta94_chrom_v2.json"
    if p94.exists():
        d = json.loads(p94.read_text())
        best = Chromosome(tuple(d["op_sequence"]), tuple(d["machine_assign"]), tuple(d["agv_assign"]))
        best_c = decode(inst, best, validate=False).cmax
        print("loaded94", best_c, flush=True)
    else:
        print("dual191...", flush=True)
        dp = run_dual_pop_v0(
            inst,
            DualPopConfig(seed=191, max_evaluations=160000, pop_m=28, pop_a=28, n_gen=70, lns_budget=100000, v2_budget=45000),
        )
        best, best_c = dp.best, dp.best_cmax
        print("dual191", best_c, flush=True)
        p94.write_text(json.dumps({"cmax": best_c, "op_sequence": list(best.op_sequence), "machine_assign": list(best.machine_assign), "agv_assign": list(best.agv_assign)}))
    rng = random.Random(191)
    jg = _job_globals(inst)
    t0 = time.perf_counter()
    for step in range(15000):
        best, best_c, u, _ = _crit_machine_agv_rebind(inst, best, best_c, rng, 700)
        if step % 250 == 0:
            cand, c, u = j08pm.sticky_ruin_recreate(inst, best, rng, jg, 1000)
            if c + 1e-12 < best_c:
                best, best_c = cand, c
                print(f"sticky improve {best_c} step {step}", flush=True)
            print(f"rebind {best_c} step {step}", flush=True)
        if best_c <= 91.0 + 1e-9:
            print("HIT91", best_c, "step", step, flush=True)
            break
    out = ROOT / "results/_j08_meta93_chrom_v2.json"
    out.write_text(json.dumps({"cmax": best_c, "op_sequence": list(best.op_sequence), "machine_assign": list(best.machine_assign), "agv_assign": list(best.agv_assign)}))
    print("FINAL_RECOVER", best_c, "wall", round(time.perf_counter() - t0, 2), flush=True)

if __name__ == "__main__":
    main()
