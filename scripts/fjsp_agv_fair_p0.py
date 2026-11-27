#!/usr/bin/env python3
"""Fair same-budget P0 comparison and ablation for TJ-LNS.

Usage:
  PYTHONPATH=src python3 scripts/fjsp_agv_fair_p0.py --phase smoke
  PYTHONPATH=src python3 scripts/fjsp_agv_fair_p0.py --phase layout1
  PYTHONPATH=src python3 scripts/fjsp_agv_fair_p0.py --phase all28
  PYTHONPATH=src python3 scripts/fjsp_agv_fair_p0.py --summarize
"""

from __future__ import annotations

import argparse
import csv
import fcntl
import json
import statistics
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.checker import check_schedule
from fjsp_agv.fair_search import config_for, run_fair
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v2 import LNS2Config, run_lns_v2
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

BILGE = ROOT / "data/instances/Bilge"
OUT = ROOT / "results" / "fair_p0"
CSV_PATH = OUT / "runs.csv"
SEEDS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 42]
JOBSETS = ["Jobset01", "Jobset02", "Jobset04", "Jobset05", "Jobset07", "Jobset08", "Jobset09"]
LAYOUTS = ["Layout1", "Layout2", "Layout3", "Layout4"]
COMPARE_METHODS = ["ga", "lns", "tj_lns"]
ABLATION_METHODS = ["machine", "agv", "sequential"]  # joint == tj_lns
BUDGET = 110000

# Jia et al. 2025, Mathematics, Table 6, IVNDGA column (Instance 2-1).
# EXjl = Jobset0j + Layout l. Values are published makespans, not our certificates.
JIA_IVNDGA = {
    ("Jobset01", "Layout1"): 70,
    ("Jobset02", "Layout1"): 74,
    ("Jobset04", "Layout1"): 72,
    ("Jobset05", "Layout1"): 59,
    ("Jobset07", "Layout1"): 81,
    ("Jobset08", "Layout1"): 91,
    ("Jobset09", "Layout1"): 82,
    ("Jobset01", "Layout2"): 56,
    ("Jobset02", "Layout2"): 61,
    ("Jobset04", "Layout2"): 56,
    ("Jobset05", "Layout2"): 47,
    ("Jobset07", "Layout2"): 61,
    ("Jobset08", "Layout2"): 80,
    ("Jobset09", "Layout2"): 69,
    ("Jobset01", "Layout3"): 62,
    ("Jobset02", "Layout3"): 67,
    ("Jobset04", "Layout3"): 61,
    ("Jobset05", "Layout3"): 52,
    ("Jobset07", "Layout3"): 66,
    ("Jobset08", "Layout3"): 84,
    ("Jobset09", "Layout3"): 73,
    ("Jobset01", "Layout4"): 78,
    ("Jobset02", "Layout4"): 84,
    ("Jobset04", "Layout4"): 80,
    ("Jobset05", "Layout4"): 64,
    ("Jobset07", "Layout4"): 94,
    ("Jobset08", "Layout4"): 101,
    ("Jobset09", "Layout4"): 87,
}

# Our CP-SAT model-OPTIMAL values (Layout1 only).
CP_OPT = {
    ("Jobset01", "Layout1"): 70,
    ("Jobset02", "Layout1"): 74,
    ("Jobset04", "Layout1"): 72,
    ("Jobset05", "Layout1"): 59,
    ("Jobset07", "Layout1"): 81,
    ("Jobset08", "Layout1"): 91,
    ("Jobset09", "Layout1"): 82,
}

# Homayouni–Fontes 2021 MILP values as tabulated in Jia 2025 Table 6.
# A numeric entry means the MILP reported that makespan; None = no valid solution.
HOMAYOUNI_MILP = {
    ("Jobset01", "Layout1"): 70,
    ("Jobset02", "Layout1"): None,
    ("Jobset04", "Layout1"): None,
    ("Jobset05", "Layout1"): 59,
    ("Jobset07", "Layout1"): None,
    ("Jobset08", "Layout1"): None,
    ("Jobset09", "Layout1"): None,
    ("Jobset01", "Layout2"): 56,
    ("Jobset02", "Layout2"): 61,
    ("Jobset04", "Layout2"): None,
    ("Jobset05", "Layout2"): 47,
    ("Jobset07", "Layout2"): None,
    ("Jobset08", "Layout2"): None,
    ("Jobset09", "Layout2"): 69,
    ("Jobset01", "Layout3"): 62,
    ("Jobset02", "Layout3"): None,
    ("Jobset04", "Layout3"): None,
    ("Jobset05", "Layout3"): 52,
    ("Jobset07", "Layout3"): None,
    ("Jobset08", "Layout3"): None,
    ("Jobset09", "Layout3"): None,
    ("Jobset01", "Layout4"): 78,
    ("Jobset02", "Layout4"): None,
    ("Jobset04", "Layout4"): None,
    ("Jobset05", "Layout4"): 64,
    ("Jobset07", "Layout4"): None,
    ("Jobset08", "Layout4"): None,
    ("Jobset09", "Layout4"): None,
}

FIELDS = [
    "jobset",
    "layout",
    "method",
    "seed",
    "budget",
    "best",
    "evals",
    "wall_s",
    "feasible",
    "n_errors",
    "error",
]


def tasks_for(phase: str) -> list[tuple[str, str, str, int]]:
    tasks: list[tuple[str, str, str, int]] = []
    if phase == "smoke":
        for method in COMPARE_METHODS + ABLATION_METHODS:
            tasks.append(("Jobset01", "Layout1", method, 42))
        return tasks
    if phase in ("layout1", "all28", "ablation"):
        methods = COMPARE_METHODS + ABLATION_METHODS
        for js in JOBSETS:
            for method in methods:
                for seed in SEEDS:
                    tasks.append((js, "Layout1", method, seed))
    if phase == "all28":
        for js in JOBSETS:
            for lay in LAYOUTS:
                if lay == "Layout1":
                    continue
                for method in COMPARE_METHODS:
                    for seed in SEEDS:
                        tasks.append((js, lay, method, seed))
    if phase == "compare28":
        for js in JOBSETS:
            for lay in LAYOUTS:
                for method in COMPARE_METHODS:
                    for seed in SEEDS:
                        tasks.append((js, lay, method, seed))
    return tasks


def load_done(path: Path) -> set[tuple[str, str, str, int, int]]:
    done: set[tuple[str, str, str, int, int]] = set()
    if not path.exists():
        return done
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                done.add(
                    (
                        row["jobset"],
                        row["layout"],
                        row["method"],
                        int(row["seed"]),
                        int(row["budget"]),
                    )
                )
            except (KeyError, ValueError):
                continue
    return done


def append_row(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in FIELDS})
        f.flush()


def _run_official(inst, method: str, seed: int, budget: int):
    """GA / LNS v2 / TJ-LNS (LNS v3) and v3 repair ablations, same budget."""
    if method == "ga":
        return run_fair(inst, config_for("ga", seed, budget))
    if method == "lns":
        t0 = time.perf_counter()
        res = run_lns_v2(
            inst,
            LNS2Config(
                seed=seed,
                max_evaluations=budget,
                v1_budget=min(10000, budget),
                ga_warmstart=True,
                warm_pop=50,
                warm_gen=80,
            ),
        )
        audit = check_schedule(inst, res.best)
        from fjsp_agv.fair_search import FairResult
        return FairResult(
            best_cmax=float(res.best_cmax),
            best=res.best,
            evaluations=res.evaluations,
            seed=seed,
            wall_s=time.perf_counter() - t0,
            method="lns",
            repair_mode="lns_v2",
            history=list(res.history),
            feasible=audit.ok,
            audit_errors=audit.errors,
        )
    mode = "joint" if method == "tj_lns" else method
    t0 = time.perf_counter()
    res = run_lns_v3(
        inst,
        LNS3Config(
            seed=seed,
            max_evaluations=budget,
            v2_budget=min(40000, budget),
            v1_budget=min(10000, budget),
            ga_warmstart=True,
            warm_pop=50,
            warm_gen=80,
            repair_mode=mode,
        ),
    )
    audit = check_schedule(inst, res.best)
    from fjsp_agv.fair_search import FairResult
    return FairResult(
        best_cmax=float(res.best_cmax),
        best=res.best,
        evaluations=res.evaluations,
        seed=seed,
        wall_s=time.perf_counter() - t0,
        method=method,
        repair_mode=mode,
        history=list(res.history),
        feasible=audit.ok,
        audit_errors=audit.errors,
    )


def _one(jobset: str, layout: str, method: str, seed: int, budget: int) -> dict:
    inst = load_nsga_instance(BILGE, jobset, layout)
    try:
        r = _run_official(inst, method, seed, budget)
        return {
            "jobset": jobset,
            "layout": layout,
            "method": method,
            "seed": seed,
            "budget": budget,
            "best": r.best_cmax,
            "evals": r.evaluations,
            "wall_s": round(r.wall_s, 4),
            "feasible": int(r.feasible),
            "n_errors": len(r.audit_errors),
            "error": "",
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "jobset": jobset,
            "layout": layout,
            "method": method,
            "seed": seed,
            "budget": budget,
            "best": "",
            "evals": 0,
            "wall_s": 0.0,
            "feasible": 0,
            "n_errors": 1,
            "error": f"{type(exc).__name__}: {exc}",
        }


def run_phase(phase: str, workers: int, budget: int) -> None:
    tasks = tasks_for(phase)
    done = load_done(CSV_PATH)
    pending = [t for t in tasks if (t[0], t[1], t[2], t[3], budget) not in done]
    print(
        f"phase={phase} budget={budget} total={len(tasks)} "
        f"done={len(tasks)-len(pending)} pending={len(pending)} workers={workers}",
        flush=True,
    )
    if not pending:
        return
    t0 = time.perf_counter()
    if workers <= 1:
        for i, (js, lay, method, seed) in enumerate(pending, 1):
            row = _one(js, lay, method, seed, budget)
            append_row(CSV_PATH, row)
            print(
                f"[{i}/{len(pending)}] {js}+{lay} {method} seed={seed}: "
                f"{row['best']} evals={row['evals']} wall={row['wall_s']}s "
                f"ok={row['feasible']} {row['error']}",
                flush=True,
            )
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {
                ex.submit(_one, js, lay, method, seed, budget): (js, lay, method, seed)
                for js, lay, method, seed in pending
            }
            for i, fut in enumerate(as_completed(futs), 1):
                row = fut.result()
                append_row(CSV_PATH, row)
                print(
                    f"[{i}/{len(pending)}] {row['jobset']}+{row['layout']} "
                    f"{row['method']} seed={row['seed']}: {row['best']} "
                    f"evals={row['evals']} wall={row['wall_s']}s ok={row['feasible']} "
                    f"{row['error']}",
                    flush=True,
                )
    print(f"phase wall {time.perf_counter()-t0:.1f}s", flush=True)


def _stats(xs: list[float]) -> dict:
    xs = [float(x) for x in xs]
    return {
        "n": len(xs),
        "best": min(xs) if xs else None,
        "mean": statistics.mean(xs) if xs else None,
        "std": statistics.stdev(xs) if len(xs) > 1 else 0.0,
        "median": statistics.median(xs) if xs else None,
        "worst": max(xs) if xs else None,
    }


def summarize() -> Path:
    if not CSV_PATH.exists():
        raise SystemExit(f"no runs yet: {CSV_PATH}")
    rows = list(csv.DictReader(CSV_PATH.open(newline="", encoding="utf-8")))
    ok_rows = [r for r in rows if r.get("best") not in ("", None) and r.get("error", "") == ""]
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    lines = [
        "# Fair same-budget P0 experiments",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Script: `scripts/fjsp_agv_fair_p0.py`",
        f"- Raw CSV: `{CSV_PATH}`",
        f"- Budget: {BUDGET} decoder evaluations (shared by every method)",
        f"- Seeds: {SEEDS} (n=10)",
        f"- LNS / TJ-LNS: official LNS v2 / LNS v3 implementations; GA warmstart and the v2 prefix of v3 are charged to the same evaluation budget. Ablations change only the repair neighbourhood of LNS v3.",
        f"- Completed rows: {len(ok_rows)} / {len(rows)}",
        f"- Infeasible or audit-fail rows: {sum(1 for r in ok_rows if int(r['feasible']) != 1)}",
        "",
        "Reference values: Layout1 gaps use our CP-SAT model-OPTIMAL makespans. ",
        "Gaps on Layouts 2–4 use the IVNDGA column of Jia et al. (2025, Table 6) ",
        "as a published reference, not as a certificate obtained in this work.",
        "",
    ]

    def group(layout_filter=None, methods=None):
        out = []
        for js in JOBSETS:
            for lay in LAYOUTS:
                if layout_filter and lay not in layout_filter:
                    continue
                for method in (methods or COMPARE_METHODS + ["machine", "agv", "sequential"]):
                    xs = [
                        float(r["best"])
                        for r in ok_rows
                        if r["jobset"] == js
                        and r["layout"] == lay
                        and r["method"] == method
                        and int(r["budget"]) == BUDGET
                    ]
                    walls = [
                        float(r["wall_s"])
                        for r in ok_rows
                        if r["jobset"] == js
                        and r["layout"] == lay
                        and r["method"] == method
                        and int(r["budget"]) == BUDGET
                    ]
                    if not xs:
                        continue
                    st = _stats(xs)
                    ref = CP_OPT.get((js, lay))
                    ref_src = "CP-SAT" if ref is not None else "Jia-IVNDGA"
                    if ref is None:
                        ref = JIA_IVNDGA.get((js, lay))
                    hits = sum(1 for x in xs if ref is not None and abs(x - ref) < 1e-9)
                    gap_best = (st["best"] - ref) / ref * 100 if ref else None
                    gap_mean = (st["mean"] - ref) / ref * 100 if ref else None
                    out.append(
                        {
                            "jobset": js,
                            "layout": lay,
                            "method": method,
                            "n": st["n"],
                            "best": st["best"],
                            "mean": round(st["mean"], 4),
                            "std": round(st["std"], 4),
                            "mean_wall": round(statistics.mean(walls), 3) if walls else None,
                            "ref": ref,
                            "ref_src": ref_src,
                            "hits": hits,
                            "hit_rate": f"{hits}/{st['n']}",
                            "gap_best_pct": None if gap_best is None else round(gap_best, 2),
                            "gap_mean_pct": None if gap_mean is None else round(gap_mean, 2),
                        }
                    )
        return out

    def md_table(records, cols):
        header = "| " + " | ".join(cols) + " |"
        sep = "| " + " | ".join("---" for _ in cols) + " |"
        body = []
        for rec in records:
            body.append("| " + " | ".join(str(rec.get(c, "")) for c in cols) + " |")
        return "\n".join([header, sep, *body])

    l1 = group(["Layout1"], COMPARE_METHODS)
    lines += ["## Layout1 comparison (GA, conventional LNS, TJ-LNS)", "", md_table(
        l1,
        ["jobset", "method", "n", "best", "mean", "std", "mean_wall", "ref", "hit_rate", "gap_best_pct", "gap_mean_pct"],
    ), ""]
    ab = group(["Layout1"], ["tj_lns", "machine", "agv", "sequential"])
    lines += ["## Layout1 ablation (same budget and seeds)", "", md_table(
        ab,
        ["jobset", "method", "n", "best", "mean", "std", "mean_wall", "ref", "hit_rate", "gap_best_pct", "gap_mean_pct"],
    ), ""]
    all28 = group(None, COMPARE_METHODS)
    if any(r["layout"] != "Layout1" for r in all28):
        lines += ["## All 28 instances (published Jia IVNDGA as reference on Layouts 2–4)", "", md_table(
            all28,
            ["jobset", "layout", "method", "n", "best", "mean", "std", "mean_wall", "ref", "ref_src", "hit_rate", "gap_best_pct"],
        ), ""]

    # compact Jia side-by-side if we have tj_lns on 28
    tj = [r for r in all28 if r["method"] == "tj_lns"]
    if tj:
        lines += [
            "## Side-by-side with Jia et al. (2025) Table 6 (IVNDGA)",
            "",
            "Assumptions are consistent in the published descriptions (2 AGVs, ",
            "depot start, no forced return, Kumar-flexibilized EX family), but Jia's ",
            "raw input files were not obtained, so byte-level identity is not claimed.",
            "",
        ]
        rows28 = []
        for js in JOBSETS:
            for lay in LAYOUTS:
                rec = next((r for r in tj if r["jobset"] == js and r["layout"] == lay), None)
                if not rec:
                    continue
                rows28.append(
                    {
                        "instance": f"{js.replace('Jobset0','EX')}{lay[-1]}".replace("EX0", "EX"),
                        "jia": JIA_IVNDGA[(js, lay)],
                        "milp": HOMAYOUNI_MILP.get((js, lay), ""),
                        "our_best": rec["best"],
                        "our_mean": rec["mean"],
                        "hit_rate": rec["hit_rate"],
                    }
                )
        if rows28:
            lines += [md_table(rows28, ["instance", "jia", "milp", "our_best", "our_mean", "hit_rate"]), ""]

    md = OUT / "summary.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # also JSON for the paper build
    payload = {"layout1_compare": l1, "layout1_ablation": ab, "all28": all28, "generated": now}
    (OUT / "summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"wrote {md}")
    return md


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="layout1", choices=["smoke", "layout1", "all28", "compare28", "ablation"])
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--budget", type=int, default=BUDGET)
    ap.add_argument("--summarize", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.summarize:
        summarize()
        return 0
    run_phase(args.phase, max(1, args.workers), args.budget)
    summarize()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
