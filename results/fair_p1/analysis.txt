# Fair P1 official 10-seed confirmation (complete)

**Stamp:** 2026-11-27 23:32 CST Asia/Shanghai (`finished in 2378.9s`).
**Files:** `results/fair_p1/runs.csv`, `results/fair_p1/run.log`.
**Do not overwrite this directory.** `results/fair_p0/` and `results/fair_p1_screen/` were not modified.

## Protocol

- Budget: 110,000 decoder evaluations (GA warm-start and the LNS v2 prefix are charged).
- Seeds: `{1,2,3,4,5,6,7,8,9,42}`.
- Instances: 28 EX (seven jobsets × four layouts).
- Methods (official LNS v3 shell only): `tj_lns_dyn` (dynamic decoder-side AGV assignment; AGV genes ignored) and `tj_lns_dyn_route` (the same, plus a job-level machine-route neighborhood with probability 0.30).
- Completeness: 560/560 data rows (header + 560), 10 seeds on every (jobset, layout, method) cell, every row `feasible=1` and `n_errors=0`.
- Position-based official TJ-LNS, GA, and conventional LNS remain in `results/fair_p0/` (filter `budget==110000`).

Relative percentage deviation is the unweighted mean over 28 instances of \((C-C_{\mathrm{ref}})/C_{\mathrm{ref}}\times 100\%\). The Jia 2025 Table 6 IVNDGA values are the primary published reference. A second reference set replaces only EX72 (Jobset07+Layout2) with the later published feasible record 60 (Meng GitHub, replayed on our files); 60 is not treated here as a proven optimum.

## Verified headline numbers vs Jia

| Method | Best RPD | Mean RPD | better / tie / worse | Layout1 optima / hits |
|---|---:|---:|---|---|
| Official v2 TJ-LNS (position-based, no job-route), 10 seeds, `fair_p0` | 2.6272% | 6.3599% | 0 / 10 / 18 | 6/7, 17/70 |
| `tj_lns_dyn`, 10 seeds, `fair_p1` | 1.9048% | 5.4613% | 0 / 14 / 14 | 6/7, 18/70 |
| `tj_lns_dyn_route`, 10 seeds, `fair_p1` | 1.6039% | 5.0594% | 0 / 15 / 13 | 6/7, 23/70 |

With EX72 = 60: official 2.6907% / 6.4264%; dyn 1.9663% / 5.5260%; dyn_route 1.6664% / 5.1244%. Still 0 values better than the reference set.

These figures were recomputed from the completed CSVs after the 23:32 finish line. Earlier draft numbers that compared an unfinished `fair_p1` file to official 10-seed TJ-LNS (dyn 3.60%/5.77% with 13/70 hits; dyn_route 3.15%/5.41% with 12/70 hits) are invalid and must not be used.

## Decision

**Official TJ-LNS is updated to the `tj_lns_dyn_route` configuration:** decoder-side dynamic AGV assignment together with the job-level route neighborhood, still under the same 110,000-evaluation LNS v3 shell and the same seeds.

The same-budget 10-seed evidence supports that change. Relative to position-based official TJ-LNS, dyn_route has a lower Best and Mean RPD, five additional ties with Jia (15 vs 10), and 23 rather than 17 Layout1 hits out of 70. At the instance level its mean is better on 25/28 instances and its best is better on 14, tied on 13, and worse on only Jobset08+Layout1 (96 vs 95). Layout2 remains the weakest layout but improves (Best/Mean RPD 2.85%/7.36% vs 4.55%/8.22%).

Honesty constraints that still hold:

- Best RPD is about 1.60%, not 1%.
- Ties are 15/28, not 20.
- There are still 0 values better than Jia (or than Jia with EX72 = 60).
- Jobset08 Layout1 official best moves from 95 to 96; the certified 91 is still not hit (0/10).
- Jobset05 = 59 and Jobset07 = 81 are still reached (3/10 and 1/10).
- Mean wall-clock time is about 8.46 s vs 6.95 s for position-based official TJ-LNS.
- Meng 2025 Table VIII and Yao 2025's 15 proved EX instances remain unread.

Because official TJ-LNS now uses the dynamic decoder, Table I must compare GA and conventional LNS under that same decoder (without the job-route operator). Those re-runs, if present, live in `results/fair_p1_baselines/` and must not overwrite this directory or `fair_p0`. The Layout1 joint-vs-sequential ablation in `fair_p0` remains an analysis of the repair operator on the position-based stack unless it is later repeated on the new stack.

## Layout-wise Best / Mean RPD vs Jia

| Layout | Official Best / Mean | dyn Best / Mean | dyn_route Best / Mean |
|---|---|---|---|
| Layout1 | 0.63% / 4.04% | 1.26% / 4.10% | 0.78% / 3.46% |
| Layout2 | 4.55% / 8.22% | 2.62% / 7.13% | 2.85% / 7.36% |
| Layout3 | 3.06% / 6.80% | 2.23% / 5.52% | 1.59% / 4.85% |
| Layout4 | 2.27% / 6.38% | 1.52% / 5.09% | 1.19% / 4.56% |

Dynamic assignment alone already cuts Layout2 Best RPD from 4.55% to 2.62%. Adding the job-route neighborhood is slightly weaker than dyn on Layout2 Best/Mean, but stronger overall and on Layouts 1, 3, and 4, and it produces the Layout1 hit-rate gain (23/70 vs 18/70).

## Layout1 certified optima (hits / 10)

| Jobset | Opt | Official best / mean / hits | dyn | dyn_route |
|---|---:|---|---|---|
| Jobset01 | 70 | 70 / 71.80 / 4 | 70 / 71.50 / 4 | 70 / 71.50 / 4 |
| Jobset02 | 74 | 74 / 76.10 / 3 | 74 / 76.70 / 3 | 74 / 75.70 / 5 |
| Jobset04 | 72 | 72 / 72.70 / 7 | 72 / 74.60 / 3 | 72 / 72.90 / 6 |
| Jobset05 | 59 | 59 / 60.90 / 1 | 59 / 60.30 / 4 | 59 / 60.70 / 3 |
| Jobset07 | 81 | 81 / 84.70 / 1 | 81 / 83.90 / 1 | 81 / 83.70 / 1 |
| Jobset08 | 91 | 95 / 101.50 / 0 | 99 / 101.50 / 0 | 96 / 100.90 / 0 |
| Jobset09 | 82 | 82 / 84.10 / 1 | 82 / 83.60 / 3 | 82 / 83.20 / 4 |

## New ties vs Jia (dyn_route)

The five new ties, not reached by position-based official TJ-LNS, are EX12 = 56, EX42 = 56, EX53 = 52, EX54 = 64, and EX94 = 87. No previous official tie is lost. The 10 official ties remain: EX11, EX21, EX41, EX51, EX71, EX91, EX13, EX23, EX14, EX24.

## Mean wall-clock (s), 280 runs each

- Official v2 TJ-LNS: 6.95 s (Layout1 6.81 s)
- `tj_lns_dyn`: 8.51 s (Layout1 8.56 s)
- `tj_lns_dyn_route`: 8.46 s (Layout1 8.35 s)

## 28-instance dyn_route table vs Jia (110k, 10 seeds)

| Inst. | IVNDGA | Best | Mean | Std | Hits | vs Jia |
|---|---:|---:|---:|---:|---|---|
| EX11 | 70 | 70 | 71.50 | 1.78 | 4/10 | tie |
| EX21 | 74 | 74 | 75.70 | 2.00 | 5/10 | tie |
| EX41 | 72 | 72 | 72.90 | 1.45 | 6/10 | tie |
| EX51 | 59 | 59 | 60.70 | 1.49 | 3/10 | tie |
| EX71 | 81 | 81 | 83.70 | 1.77 | 1/10 | tie |
| EX81 | 91 | 96 | 100.90 | 2.28 | 0/10 | worse |
| EX91 | 82 | 82 | 83.20 | 1.03 | 4/10 | tie |
| EX12 | 56 | 56 | 58.80 | 1.93 | 3/10 | tie |
| EX22 | 61 | 62 | 64.40 | 1.43 | 0/10 | worse |
| EX42 | 56 | 56 | 61.40 | 2.72 | 1/10 | tie |
| EX52 | 47 | 49 | 50.00 | 1.05 | 0/10 | worse |
| EX72 | 61 | 64 | 66.60 | 1.51 | 0/10 | worse |
| EX82 | 80 | 85 | 87.50 | 1.51 | 0/10 | worse |
| EX92 | 69 | 71 | 73.40 | 2.01 | 0/10 | worse |
| EX13 | 62 | 62 | 62.60 | 1.07 | 7/10 | tie |
| EX23 | 67 | 67 | 68.10 | 0.99 | 3/10 | tie |
| EX43 | 61 | 62 | 64.60 | 1.71 | 0/10 | worse |
| EX53 | 52 | 52 | 53.90 | 1.79 | 4/10 | tie |
| EX73 | 66 | 69 | 73.00 | 2.40 | 0/10 | worse |
| EX83 | 84 | 87 | 90.40 | 2.59 | 0/10 | worse |
| EX93 | 73 | 74 | 75.60 | 1.26 | 0/10 | worse |
| EX14 | 78 | 78 | 79.60 | 0.84 | 2/10 | tie |
| EX24 | 84 | 84 | 86.90 | 2.02 | 2/10 | tie |
| EX44 | 80 | 81 | 81.80 | 0.63 | 0/10 | worse |
| EX54 | 64 | 64 | 68.10 | 2.08 | 1/10 | tie |
| EX74 | 94 | 96 | 99.60 | 2.59 | 0/10 | worse |
| EX84 | 101 | 106 | 109.80 | 3.52 | 0/10 | worse |
| EX94 | 87 | 87 | 89.70 | 1.95 | 2/10 | tie |

EX72 against the published feasible record 60: best 64, mean 66.60, still a miss (RPD 6.67% on that instance). EX84 was also replayed from the Meng supplement at 101, matching Jia.
