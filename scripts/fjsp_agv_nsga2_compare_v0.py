#!/usr/bin/env python3
"""Honest makespan head-to-head vs third-party NSGA-II-FJSP-AGVs.

Runs NSGA-II via PYTHONPATH (read-only baseline tree). Writes ONLY under
/workspace/fjsp-agv-cscwd/results/. No Gantt / no writes into combo-b.
"""

from __future__ import annotations

import csv
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
NSGA_ROOT = Path("/workspace/fjsp-combo-b/baselines/NSGA-II-FJSP-AGVs")
sys.path.insert(0, str(NSGA_ROOT))

from nsga_fjsp_agvs.NSGA_II import NSGA_II  # noqa: E402
from nsga_fjsp_agvs.problem import FJSPAGVSProblem  # noqa: E402
from utils.recorder import get_final_pareto_front  # noqa: E402

# Our published numbers (seed42 GA; multi-seed LNS best)
OUR_GA_SEED42 = {
    "Jobset01": 76,
    "Jobset02": 80,
    "Jobset04": 80,
    "Jobset05": 61,
    "Jobset07": 90,
    "Jobset08": 95,
    "Jobset09": 87,
    "Mk01": 187,
}
OUR_LNS_MS_BEST = {
    "Jobset01": 74,
    "Jobset02": 74,
    "Jobset04": 73,
    "Jobset05": 61,
    "Jobset07": 82,
    "Jobset08": 95,
    "Jobset09": 85,
    "Mk01": 174,
}
OUR_GA_MS_BEST = {
    "Jobset01": 74,
    "Jobset02": 76,
    "Jobset04": 77,
    "Jobset05": 61,
    "Jobset07": 90,
    "Jobset08": 95,
    "Jobset09": 85,
    "Mk01": 181.5,
}

BILGE = [
    "Jobset01",
    "Jobset02",
    "Jobset04",
    "Jobset05",
    "Jobset07",
    "Jobset08",
    "Jobset09",
]

# Match main.py defaults (README Quick Start)
MAX_FE = 10000
POP = 100
CR = 0.9
MU = 0.15
SEED = 42


def brandimarte_layout_sane() -> tuple[bool, str]:
    """Third-party parser uses int digit tokens; Brandimarte floats break."""
    from nsga_fjsp_agvs.parser import read_trans

    t = read_trans("Brandimarte_Data", "Layout")
    ncols = {len(r) for r in t}
    # Header says 15 → expect 16 locations (0..15)
    if ncols != {16}:
        return False, (
            f"NSGA-II parser yields Brandimarte Layout shape "
            f"{len(t)}x{sorted(ncols)}; expected 16 cols. "
            f"Float tokens like 5.5 are split by [0-9]+ into extra ints. "
            f"Mk01 travel matrix under their loader is corrupt → not comparable."
        )
    return True, "ok"


def run_one(dataset: str, name: str, layout: str) -> dict:
    random.seed(SEED)
    t0 = time.perf_counter()
    problem = FJSPAGVSProblem(dataset, name, layout, max_fe=MAX_FE)
    # main.py sets enable_local_search=True but attribute is unused in problem.py
    problem.enable_local_search = True
    alg = NSGA_II(problem)
    alg.pop_size = POP
    alg.cr = CR
    alg.mu = MU
    population = alg.run()
    front = get_final_pareto_front(population)
    wall = time.perf_counter() - t0
    best_cmax = min(s[0] for s in front) if front else float("nan")
    best_energy_at_cmax = min(
        (s[1] for s in front if abs(s[0] - best_cmax) < 1e-9), default=float("nan")
    )
    return {
        "instance": f"{name}+{layout}",
        "dataset": dataset,
        "nsga_best_makespan": best_cmax,
        "nsga_energy_at_best_cmax": best_energy_at_cmax,
        "nsga_pareto_size": len(front),
        "nsga_fe": problem.fe,
        "nsga_wall_s": round(wall, 3),
        "nsga_seed": SEED,
        "nsga_max_fe": MAX_FE,
        "nsga_pop": POP,
        "nsga_cr": CR,
        "nsga_mu": MU,
    }


def main() -> int:
    rows: list[dict] = []
    mk_ok, mk_note = brandimarte_layout_sane()
    print("Brandimarte layout check:", mk_ok, mk_note)

    for js in BILGE:
        print(f"Running NSGA-II {js}+Layout1 ...")
        r = run_one("Bilge and Ulusoy", js, "Layout1")
        key = js
        r.update(
            {
                "our_ga_seed42": OUR_GA_SEED42[key],
                "our_ga_multiseed_best": OUR_GA_MS_BEST[key],
                "our_lns_multiseed_best": OUR_LNS_MS_BEST[key],
                "comparable": True,
                "notes": (
                    "Third-party NSGA-II (not Han official). "
                    "Makespan = min Cmax on final Pareto (energy also optimized). "
                    "Bilge Layout1 travel is integer → loader OK."
                ),
            }
        )
        rows.append(r)
        print(f"  → NSGA Cmax={r['nsga_best_makespan']} wall={r['nsga_wall_s']}s")

    # Mk01: attempt but flag incomparable if layout broken
    print("Running NSGA-II Mk01+Layout (may be incomparable) ...")
    r = run_one("Brandimarte_Data", "Mk01", "Layout")
    r.update(
        {
            "our_ga_seed42": OUR_GA_SEED42["Mk01"],
            "our_ga_multiseed_best": OUR_GA_MS_BEST["Mk01"],
            "our_lns_multiseed_best": OUR_LNS_MS_BEST["Mk01"],
            "comparable": mk_ok,
            "notes": mk_note
            if not mk_ok
            else "Third-party NSGA-II; Brandimarte layout parse OK.",
        }
    )
    rows.append(r)
    print(f"  → NSGA Cmax={r['nsga_best_makespan']} comparable={mk_ok}")

    out = ROOT / "results"
    csv_path = out / "fjsp-agv-nsga2-compare-v0.csv"
    md_path = out / "fjsp-agv-nsga2-compare-v0.md"
    fields = [
        "instance",
        "our_ga_seed42",
        "our_ga_multiseed_best",
        "our_lns_multiseed_best",
        "nsga_best_makespan",
        "nsga_energy_at_best_cmax",
        "nsga_pareto_size",
        "nsga_seed",
        "nsga_max_fe",
        "nsga_pop",
        "nsga_cr",
        "nsga_mu",
        "nsga_fe",
        "nsga_wall_s",
        "comparable",
        "notes",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})

    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    lines = [
        "# Third-party NSGA-II makespan head-to-head (v0)",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `{ROOT / 'scripts' / 'fjsp_agv_nsga2_compare_v0.py'}`",
        f"- Baseline (READ-ONLY): `{NSGA_ROOT}`",
        f"- CSV: `{csv_path}`",
        "- **Label:** third-party NSGA-II-FJSP-AGVs [4] — **not Han official** [1].",
        f"- NSGA params (match `main.py` Quick Start): seed={SEED}, max_fe={MAX_FE}, "
        f"pop={POP}, cr={CR}, mu={MU}; report min makespan on final Pareto.",
        "- Our columns: GA seed42 from `fjsp-agv-baselines-v0`; GA/LNS multi-seed best "
        "from `fjsp-agv-multiseed-v0` / `fjsp-agv-lns-multiseed-v1` (seeds {1,2,3,4,5,42}).",
        "- No writes into the baseline tree; Gantt disabled.",
        "",
        "## Brandimarte / Mk01 caveat",
        "",
        mk_note,
        "",
        "## Table",
        "",
        "| instance | GA seed42 | GA MS best | LNS MS best | NSGA-II Cmax | comparable | wall (s) |",
        "|---|---:|---:|---:|---:|:---:|---:|",
    ]
    for r in rows:
        flag = "yes" if r["comparable"] else "**NO**"
        lines.append(
            f"| {r['instance']} | {r['our_ga_seed42']} | {r['our_ga_multiseed_best']} | "
            f"**{r['our_lns_multiseed_best']}** | {r['nsga_best_makespan']:g} | {flag} | "
            f"{r['nsga_wall_s']} |"
        )
    lines += [
        "",
        "## Honesty",
        "",
        "- NSGA-II co-optimizes energy; we only compare the best-makespan Pareto member.",
        "- Budgets are evaluation-count based (max_fe=10000), not identical operator "
        "semantics to our single-objective GA+LNS; treat as magnitude head-to-head.",
        "- README example (unseeded) Jobset01 band ~73–75; our seeded run may differ.",
        "- Do **not** claim reproduction of Han dual-population tables.",
        "",
    ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
