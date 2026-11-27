# Fair P1 same-decoder GA / LNS baselines

**Stamp:** 2026-11-28 00:20 CST Asia/Shanghai (`finished in 2279.8s`).
**Files:** `results/fair_p1_baselines/{runs.csv,run.log}`.
**Protocol:** 110,000 evaluations, seeds `{1–9, 42}`, dynamic AGV assignment, **no** job-route operator. Written to a new directory; `fair_p0`, `fair_p1`, and `fair_p1_screen` were not overwritten.

Completeness: 560/560 data rows (GA 280, LNS 280), every row `feasible=1`, `n_errors=0`, 10 seeds on every cell.

## Layout1 vs CP-SAT (same decoder as official TJ-LNS)

| Method | Optima (best) | Hits / 70 | Mean wall Layout1 / all 28 |
|---|---:|---:|---|
| GA (dynamic) | 6/7 | 10/70 | 8.53 s / 8.58 s |
| Conventional LNS (dynamic) | 6/7 | 19/70 | 7.51 s / 7.69 s |
| Official TJ-LNS (`tj_lns_dyn_route`, from `fair_p1`) | 6/7 | 23/70 | 8.35 s / 8.46 s |

All three methods miss Jobset08=91. Layout1 bests: GA 98, LNS 99, official TJ-LNS 96.

Layout1 mean winners: LNS on Jobsets 01 and 02; LNS and TJ-LNS tie on Jobset 04 (72.90); TJ-LNS on Jobsets 05, 07, 08, and 09.
