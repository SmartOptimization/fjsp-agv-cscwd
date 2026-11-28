# Fair v4 proposed suite (complete)

**Stamp:** 2026-11-28 09:11:43 CST Asia/Shanghai (`finished in 3088.1s`).
**Files:** `results/fair_v4/{runs.csv,run.log,run.console.log}`.
**Do not overwrite** `results/fair_p0/`, `results/fair_p1/`, or `results/fair_p1_baselines/`.

## Protocol

- Budget: 110,000 decoder evaluations.
- Seeds: `{1,2,3,4,5,6,7,8,9,42}`.
- Instances: 28 EX (seven jobsets × four layouts).
- Methods (LNS v3 shell after the v4 consistency fixes): `tr_lns_dyn` (V2: earliest-delivery decoder, no job-route) and `tr_lns` (V4, proposed: earliest-delivery decoder + job-level route, probability 0.30).
- Completeness: 560/560 data rows, 280 per method, 10 seeds on every cell, every row `feasible=1` and `n_errors=0`.
- Reported `best` was re-decoded with the method's decoder. Wasted AGV enumerations and inert-A diversity bugs were fixed before this run, so these figures are **not** the v3 1.60%/5.06% numbers.

## Headline vs Jia IVNDGA (unweighted mean of 28 instance RPDs)

### V2 dynamic only (`tr_lns_dyn`)
- Best/Mean RPD: 1.6750% / 4.2329%  (paper-style 1.67% / 4.23%)
- better / tie / worse: 0 / 16 / 12
- With EX72=60: 1.7384% / 4.2979%
- Layout1: 6/7 optima, 20/70 hits; J08-L1 best 98
- J08 layouts L1–L4 bests: 98/83/86/104
- Mean wall: 9.67 s (Layout1 7.51 s)
- Layout1 Best/Mean RPD: 1.10% / 2.63%
- Layout2 Best/Mean RPD: 3.17% / 6.66%
- Layout3 Best/Mean RPD: 1.19% / 3.97%
- Layout4 Best/Mean RPD: 1.25% / 3.67%

### V4 proposed TR-LNS (`tr_lns`)
- Best/Mean RPD: 1.5059% / 4.1997%  (paper-style 1.51% / 4.20%)
- better / tie / worse: 0 / 17 / 11
- With EX72=60: 1.5684% / 4.2646%
- Layout1: 6/7 optima, 23/70 hits; J08-L1 best 97
- J08 layouts L1–L4 bests: 97/85/86/106
- Mean wall: 12.37 s (Layout1 9.83 s)
- Layout1 Best/Mean RPD: 0.94% / 2.64%
- Layout2 Best/Mean RPD: 2.37% / 6.23%
- Layout3 Best/Mean RPD: 1.19% / 4.18%
- Layout4 Best/Mean RPD: 1.53% / 3.75%

### V1 position-based predecessor (archive fair_p0, not rerun) (`tj_lns`)
- Best/Mean RPD: 2.6272% / 6.3599%  (paper-style 2.63% / 6.36%)
- better / tie / worse: 0 / 10 / 18
- With EX72=60: 2.6907% / 6.4264%
- Layout1: 6/7 optima, 17/70 hits; J08-L1 best 95
- J08 layouts L1–L4 bests: 95/85/90/107
- Mean wall: 6.95 s (Layout1 6.81 s)
- Layout1 Best/Mean RPD: 0.63% / 4.04%
- Layout2 Best/Mean RPD: 4.55% / 8.22%
- Layout3 Best/Mean RPD: 3.06% / 6.80%
- Layout4 Best/Mean RPD: 2.27% / 6.38%

## V4 vs V1 (28 instances)
- Mean makespan better/tie/worse: (28, 0, 0)
- Best makespan better/tie/worse: (14, 12, 2)
- Layout1 Best RPD V1 0.6279% vs V4 0.9419%
- J08-L1 best V1 95 vs V4 97

## V4 vs V2 (28 instances)
- Mean makespan better/tie/worse: (13, 2, 13)
- Best makespan better/tie/worse: (4, 22, 2)
