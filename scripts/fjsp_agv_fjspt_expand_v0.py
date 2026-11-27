#!/usr/bin/env python3
"""Expand to DeroussiNorre (FJSPT) with LNS-v3 + dual-pop; document Homayouni blockers."""
from __future__ import annotations

import csv
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.deroussi_loader import load_deroussi_instance
from fjsp_agv.dual_pop_v0 import DualPopConfig, run_dual_pop_v0
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3

DN = ROOT / "data/instances/DeroussiNorre"
LAYOUT = DN / "Layout8.txt"
SEEDS = [1, 2, 42]
# modest budgets — Deroussi ~5-8 jobs, 8 machines
LNS_BUDGET = 80000
V2_BOOT = 30000
DUAL_LNS = 60000


def try_fattahi_blocker() -> str:
    fattahi = Path("/workspace/fjsp-combo-b/baselines/FJSPT/Homayouni_fattahi/mfjs01.txt")
    text = fattahi.read_text(encoding="utf-8", errors="replace")[:400]
    der = Path("/workspace/fjsp-combo-b/baselines/FJSPT/Deroussi/fjsp1.txt")
    dtext = der.read_text(encoding="utf-8", errors="replace")[:300]
    fattahi_dir = Path("/workspace/fjsp-combo-b/baselines/FJSPT/fattahi/mfjs01.txt")
    f2 = fattahi_dir.read_text(encoding="utf-8", errors="replace")[:500]
    return (
        "### Homayouni_fattahi / Deroussi (result dumps)\n\n"
        "Files under `FJSPT/Homayouni_fattahi/` and `FJSPT/Deroussi/` begin with "
        "`mfjs01 #vehicles: 2 Cmax: ...` / machine Gantt lines — **solver result logs**, "
        "not FJSP jobsets. Cannot load as instances.\n\n"
        f"Homayouni_fattahi head:\n```\n{text}\n```\n\n"
        f"Deroussi head:\n```\n{dtext}\n```\n\n"
        "### fattahi/ partial\n\n"
        "`FJSPT/fattahi/mfjs01.txt` has a non-NSGA header (`15 10 6` then `0 1` pair lines "
        "then 0-based machine rows). No matching AGV count / depot convention documented "
        "in-repo; **skipped** after honest parse attempt (would invent travel semantics).\n\n"
        f"fattahi/mfjs01 head:\n```\n{f2}\n```\n\n"
        "### Workable path\n\n"
        "`DeroussiNorre/fjsp1..10.txt` (machine-group format) + "
        "`BerterottiereTravelTimes/layout8.txt` (9×9, depot+8 machines). "
        "Copied under `data/instances/DeroussiNorre/`.\n"
    )


def main() -> int:
    now = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S %Z")
    blocker = try_fattahi_blocker()
    raw = []
    jobsets = sorted(DN.glob("fjsp*.txt"), key=lambda p: int(p.stem.replace("fjsp", "")))
    print(f"DeroussiNorre instances: {len(jobsets)} seeds={SEEDS}", flush=True)

    for jp in jobsets:
        for seed in SEEDS:
            inst = load_deroussi_instance(jp, LAYOUT, name=jp.stem)
            t0 = time.perf_counter()
            l3 = run_lns_v3(
                inst,
                LNS3Config(
                    seed=seed,
                    max_evaluations=LNS_BUDGET,
                    v2_budget=V2_BOOT,
                    v1_budget=8000,
                    warm_pop=40,
                    warm_gen=60,
                ),
            )
            w3 = time.perf_counter() - t0
            t1 = time.perf_counter()
            # dual-pop only on smaller ones / all with reduced budget
            dp = run_dual_pop_v0(
                inst,
                DualPopConfig(
                    seed=seed,
                    max_evaluations=LNS_BUDGET + 40000,
                    pop_m=16,
                    pop_a=16,
                    n_gen=40,
                    lns_budget=DUAL_LNS,
                    v2_budget=25000,
                ),
            )
            wd = time.perf_counter() - t1
            row = {
                "instance": jp.stem,
                "n_jobs": inst.n_jobs,
                "n_machines": inst.n_machines,
                "n_agvs": inst.n_agvs,
                "n_ops": inst.n_ops,
                "seed": seed,
                "lns3_cmax": l3.best_cmax,
                "dual_cmax": dp.best_cmax,
                "best": min(l3.best_cmax, dp.best_cmax),
                "lns3_wall_s": round(w3, 3),
                "dual_wall_s": round(wd, 3),
            }
            raw.append(row)
            print(
                f"{jp.stem} s={seed}: LNS3={l3.best_cmax:g} dual={dp.best_cmax:g} "
                f"best={row['best']:g} ({w3:.1f}+{wd:.1f}s)",
                flush=True,
            )

    # summary
    summary = []
    for jp in jobsets:
        rows = [r for r in raw if r["instance"] == jp.stem]
        bests = [r["best"] for r in rows]
        l3s = [r["lns3_cmax"] for r in rows]
        dps = [r["dual_cmax"] for r in rows]
        summary.append(
            {
                "instance": jp.stem,
                "n_jobs": rows[0]["n_jobs"],
                "n_ops": rows[0]["n_ops"],
                "best": min(bests),
                "mean_best": statistics.mean(bests),
                "lns3_best": min(l3s),
                "dual_best": min(dps),
                "n_seeds": len(rows),
            }
        )

    out_csv = ROOT / "results" / "fjsp-agv-fjspt-expand-v0.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(raw[0].keys()))
        w.writeheader()
        w.writerows(raw)

    md = ROOT / "results" / "fjsp-agv-fjspt-expand-v0.md"
    lines = [
        "# FJSPT expand v0 — DeroussiNorre + Layout8",
        "",
        f"- Generated: **{now}** (Asia/Shanghai)",
        f"- Source (read-only): `/workspace/fjsp-combo-b/baselines/FJSPT/`",
        f"- Local copies: `data/instances/DeroussiNorre/`",
        f"- Seeds: {SEEDS}; LNS-v3 budget={LNS_BUDGET}; dual-pop LNS={DUAL_LNS}",
        f"- Layout: Berterottiere `layout8.txt` (9×9) — DeroussiNorre has 8 machines",
        "",
        "## Blockers (honest)",
        "",
        blocker,
        "## Results (Cmax)",
        "",
        "| instance | jobs | ops | LNS3 best | dual best | overall best | mean best |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summary:
        lines.append(
            f"| {s['instance']} | {s['n_jobs']} | {s['n_ops']} | {s['lns3_best']:g} | "
            f"{s['dual_best']:g} | **{s['best']:g}** | {s['mean_best']:.2f} |"
        )
    lines += [
        "",
        f"Raw CSV: `{out_csv.name}`",
        "",
        "## Notes",
        "",
        "- No literature Cmax claimed here (layout pairing is Berterottiere layout8, "
        "standard for 8-machine Deroussi; not asserting equality to published tables).",
        "- Homayouni_Brandimarte Mk_* looks like Brandimarte FJSP without travel in-file; "
        "skipped to avoid double-counting our Mk01 track.",
        "",
    ]
    md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
