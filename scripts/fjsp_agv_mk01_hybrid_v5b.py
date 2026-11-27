#!/usr/bin/env python3
"""Mk01 hybrid v5b — lighter than v5 (CPU-friendly): DP-sticky seed + coord ruin + one LNS3 per seed."""
from __future__ import annotations
import json, random, sys, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))
from fjsp_agv.decoder import Chromosome, decode
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, _crit_machine_agv_rebind, run_lns_v3
import importlib.util
spec = importlib.util.spec_from_file_location("j08pm", ROOT / "scripts/fjsp_agv_j08_pure_meta_v0.py")
j08pm = importlib.util.module_from_spec(spec); spec.loader.exec_module(j08pm)
spec2 = importlib.util.spec_from_file_location("v5", ROOT / "scripts/fjsp_agv_mk01_hybrid_v5.py")
v5 = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(v5)

def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    inst = load_nsga_instance(ROOT / "data/instances/Brandimarte", "Mk01", "Layout")
    PRIOR = 165.5
    best_c, best, rows = 1e18, None, []
    print(f"Mk01 hybrid v5b {now}", flush=True)
    t_all = time.perf_counter()
    for seed in (2, 7, 23, 42, 71):
        t0 = time.perf_counter()
        rng = random.Random(seed)
        seeds = [v5.dp_sticky_seed(inst, random.Random(seed * 10 + i)) for i in range(6)]
        cur = min(seeds, key=lambda c: decode(inst, c, validate=False).cmax)
        cur_c = decode(inst, cur, validate=False).cmax
        print(f"seed {seed}: DP-sticky {cur_c}", flush=True)
        cur, cur_c, _ = v5.coord_transport_ruin(inst, cur, rng, budget=50000)
        print(f"seed {seed}: coord_ruin {cur_c}", flush=True)
        lns = run_lns_v3(inst, LNS3Config(seed=seed, max_evaluations=200000, v2_budget=60000, v1_budget=15000, pool_size=8, n_extra_random=4, n_restarts=1))
        if lns.best_cmax + 1e-12 < cur_c:
            cur, cur_c = lns.best, lns.best_cmax
        cur, cur_c, _ = v5.coord_transport_ruin(inst, cur, random.Random(seed + 1), budget=40000)
        wall = time.perf_counter() - t0
        rows.append({"seed": seed, "best": cur_c, "wall_s": round(wall, 1), "beat_prior": cur_c < PRIOR - 1e-9})
        print(f"seed {seed}: FINAL {cur_c} wall={wall:.1f}", flush=True)
        if cur_c + 1e-12 < best_c:
            best_c, best = cur_c, cur
        if time.perf_counter() - t_all > 2400:
            break
    out = {"generated": now, "prior_ceiling": PRIOR, "best": best_c, "beat_prior": best_c < PRIOR - 1e-9,
           "gap_to_lb93": best_c - 93.0, "rows": rows, "wall_s": round(time.perf_counter() - t_all, 1),
           "note": "v5b lighter: DP-sticky + coord ruin + LNS3; no dual-pop (CPU)."}
    if best is not None:
        out["best_chrom"] = {"cmax": best_c, "op_sequence": list(best.op_sequence),
                             "machine_assign": list(best.machine_assign), "agv_assign": list(best.agv_assign)}
    (ROOT / "results/fjsp-agv-mk01-hybrid-v5.json").write_text(json.dumps(out, indent=2))
    md = [f"# Mk01 hybrid v5b", f"", f"- Best: **{best_c}** (prior {PRIOR}; beat={out['beat_prior']})",
          f"- Gap to LB≈93: {best_c-93:.1f}", f"- Seeds: {rows}", ""]
    if not out["beat_prior"]:
        md += ["No improve below 165.5. Refuse unfair NSGA Mk01. Plateau stands.", ""]
    (ROOT / "results/fjsp-agv-mk01-hybrid-v5.md").write_text("\n".join(md))
    print(json.dumps({"best": best_c, "beat": out["beat_prior"]}, indent=2), flush=True)

if __name__ == "__main__":
    main()
