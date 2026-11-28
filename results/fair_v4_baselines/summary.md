# fair_v4_baselines (GA and conventional LNS, dynamic decoder, no job-route)

Suite: `baselines` via `scripts/fjsp_agv_fair_v4.py`
Started: 2026-11-28 09:42:09 CST Asia/Shanghai
Finished: 2026-11-28 10:50:28 CST Asia/Shanghai
Elapsed: 3207.5 s
Workers: 2, budget: 110000, seeds: {1–9, 42}

CSV: `results/fair_v4_baselines/runs.csv`
Methods: `ga` 280/280 and `lns` 280/280 (560/560 unique instance–seed–method cells). Every instance has 10 seeds. All `feasible=1`, `n_errors=0`.

This uses the v4 budget accounting and the earliest-delivery decoder, without the job-level route operator. It does not overwrite `results/fair_p1_baselines/` (the v3 archive). Do not copy v3 baseline numbers into the v4 tables.

V4 figures below are recomputed from `results/fair_v4/runs.csv` method `tr_lns` (560/560 finished 09:11:43 CST). RPD is unweighted over the 28 IVNDGA values in Jia et al. (2025) Table 6. Hits vs Jia count instance–seed pairs that match the IVNDGA value (out of 280). Layout1 hits are versus the CP-SAT optimum (out of 70). Times are mean wall-clock seconds.

## All 28 instances

| Algorithm | Best RPD | Mean RPD | Mean std | Time (s) | Hits vs Jia | vs Jia (best) | L1 inst/hits | L1 time (s) |
|---|---|---|---|---|---|---|---|---|
| GA | 2.1071% (2.11%) | 7.1191% (7.12%) | 2.5871 | 11.50 | 25/280 | 0/15/13 | 6/7, 10/70 | 11.42 |
| LNS | 1.8670% (1.87%) | 4.5871% (4.59%) | 1.3633 | 11.39 | 49/280 | 0/16/12 | 6/7, 18/70 | 7.48 |
| TR-LNS (V4) | 1.5059% (1.51%) | 4.1997% (4.20%) | 1.4118 | 12.37 | 60/280 | 0/17/11 | 6/7, 23/70 | 9.83 |

With EX72 reference 60: GA 2.1686%/7.1839%, LNS 1.9304%/4.6524%, V4 1.5684%/4.2646%.

Jobset08 bests (L1/L2/L3/L4): GA 98/82/88/102, LNS 97/85/88/106, V4 97/85/86/106. No method reaches the certified 91 on Jobset08 Layout1.

Layout Best/Mean RPD (Jia refs):

- GA: L1 1.10/5.77, L2 3.84/8.99, L3 2.89/7.35, L4 0.60/6.37
- LNS: L1 0.94/3.08, L2 3.32/7.18, L3 1.53/4.18, L4 1.68/3.91
- V4: L1 0.94/2.64, L2 2.37/6.23, L3 1.19/4.18, L4 1.53/3.75

## Paired comparisons (28 per-instance means/bests; Wilcoxon signed-rank, alternative that the first method is smaller)

- V4 vs LNS: best 5/23/0, mean 17/5/6, p_mean=0.00166, p_best=0.01922
- V4 vs GA: best 9/14/5, mean 25/0/3, p_mean=3.604e-06, p_best=0.2149
- V4 vs V1 (`fair_p0` `tj_lns`): best 14/12/2, mean 28/0/0, p_mean=1.884e-06, p_best=0.003232
- V4 vs V2 (`tr_lns_dyn`): best 4/22/2, mean 13/2/13, p_mean=0.4949, p_best=0.3749 (not significant)

Layout1 instance bests (ref 70, 74, 72, 59, 81, 91, 82): GA 70/74/72/59/81/98/82; LNS and V4 70/74/72/59/81/97/82.

Honesty: still 0 values better than Jia. Most of the mean-RPD gain from V1 (6.36%) to V4 (4.20%) is already in V2 (4.23%). The job-route operator is a modest Best-RPD / Layout1 hit-rate edge, not the main source of that drop.
