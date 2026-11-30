# v13 data-consistency report

Recomputed from official raw CSVs and AutoDL timestamped trajectories.
Sources were not overwritten. Paper 10/30/60 s numbers are trajectory cuts at T.
Wilcoxon signed-rank uses scipy `zero_method='pratt'`, one-sided alternative that the first method is smaller.
Best/Mean RPD are unweighted means of the 28 instance best RPDs and of the 28 RPDs of instance-mean makespans.
Hits count runs with Cmax ≤ the Jia Table 6 reference (equality within 1e-12).

## Official 110,000-evaluation comparison (Jia Table 6, EX72=61)
- GA: Best/Mean RPD 2.11%/7.12% (2.1071/7.1191); mean std 2.59 (2.5871); hits 25/280; L1 hits 10/70; better/tie/worse 0/15/13; wall 11.50 s (11.501152); evals 110000.0
- LNS: Best/Mean RPD 1.86%/4.58% (1.8590/4.5777); mean std 1.45 (1.4474); hits 54/280; L1 hits 21/70; better/tie/worse 0/14/14; wall 10.43 s (10.434800); evals 109999.1
- V2: Best/Mean RPD 1.94%/4.54% (1.9439/4.5353); mean std 1.39 (1.3891); hits 51/280; L1 hits 23/70; better/tie/worse 0/14/14; wall 7.66 s (7.660155); evals 109997.6
- TR-LNS: Best/Mean RPD 1.83%/4.48% (1.8311/4.4849); mean std 1.43 (1.4285); hits 49/280; L1 hits 22/70; better/tie/worse 0/13/15; wall 7.53 s (7.532256); evals 109997.7

### Sensitivity with EX72 reference 60
- GA: Best/Mean RPD 2.17%/7.18% (2.1686/7.1839)
- LNS: Best/Mean RPD 1.92%/4.64% (1.9225/4.6430)
- V2: Best/Mean RPD 2.01%/4.60% (2.0083/4.6007)
- TR-LNS: Best/Mean RPD 1.89%/4.55% (1.8925/4.5498)

### Jobset08 bests (L1–L4) and Jobset07 Layout1
- J08 LNS: [95, 84, 87, 107]
- J08 V2: [98, 86, 85, 107]
- J08 TR-LNS: [97, 84, 88, 107]
- J07 L1 TR-LNS best 82 (Jia/CP-SAT 81)

### Wilcoxon on 28 instance-mean makespans (110k)
- TR-LNS vs LNS: 14/1/13 p=0.307995 (wilcox 0.303)
- TR-LNS vs V2: 15/2/11 p=0.104748 (wilcox 0.097)
- TR-LNS vs GA: 24/0/4 p=5.51981e-06 (wilcox 0.000)
- jobset-grouped TR-LNS vs LNS: 4/0/3 p=0.257812
- jobset-grouped TR-LNS vs V2: 4/0/3 p=0.421875

## 2×2 ablation (110k)
- V1: Best/Mean RPD 2.81%/6.84%, hits 18/280, L1 9/70, wall 10.18 s
- V2: Best/Mean RPD 1.94%/4.54%, hits 51/280, L1 23/70, wall 7.66 s
- V3: Best/Mean RPD 2.69%/6.54%, hits 28/280, L1 16/70, wall 7.41 s
- TR-LNS: Best/Mean RPD 1.83%/4.48%, hits 49/280, L1 22/70, wall 7.53 s
- TR-LNS vs V1: 28/0/0 p=1.87437e-06
- TR-LNS vs V2: 15/2/11 p=0.104748

## Same-runtime comparison (target T = official TR-LNS 110k mean wall)
- T = 7.532256 s
- LNS: Best/Mean RPD 1.86%/4.48% (4.4800); hits 56/280; wall 7.851 s; overshoot 0.319 s; evals 116066.5 (min 78106, max 148735)
- V2: Best/Mean RPD 1.85%/4.48% (4.4758); hits 54/280; wall 7.743 s; overshoot 0.211 s; evals 113821.7 (min 83329, max 148221)
- TR-LNS: Best/Mean RPD 1.67%/4.36% (4.3637); hits 59/280; wall 7.740 s; overshoot 0.208 s; evals 113710.8 (min 82166, max 145078)
- wall TR-LNS vs LNS: 15/1/12 p=0.276707
- wall TR-LNS vs V2: 17/4/7 p=0.0423642
- runs that reached the 300,000-eval cap: 0

## Mid-size FAST Brandimarte (2 AGVs, 5 seeds, 110k evals)
- Mk01 (55 ops, m=6): GA 189/196.4; LNS 187/195.0; V2 187/195.0; TR-LNS 187/195.0
- Mk02 (58 ops, m=6): GA 146/153.6; LNS 131/141.4; V2 132/144.2; TR-LNS 137/142.6
- Mk04 (90 ops, m=8): GA 267/276.0; LNS 278/282.8; V2 278/284.8; TR-LNS 278/284.0
- Mk05 (106 ops, m=4): GA 336/344.6; LNS 324/343.4; V2 328/342.6; TR-LNS 328/346.2
- Mk07 (100 ops, m=5): GA 325/342.8; LNS 316/325.0; V2 316/332.2; TR-LNS 316/327.4
- Mk03 (150 ops, m=8): GA 410/434.4; LNS 413/435.8; V2 428/450.6; TR-LNS 421/448.0
- ND (%): GA 2.57 (2.5678), LNS 0.50 (0.5033), V2 1.85 (1.8522), TR-LNS 1.44 (1.4445)
- mean wall (s): GA 44.51, LNS 61.93, V2 47.55, TR-LNS 48.50
- Mk03 LNS walls: ['72.70', '76.11', '76.75', '290.75', '293.78']

## Route-reconstruction diagnosis
- all 461: n=461, local optima 455/461, escapes 6/455 (1.32%), residual-above-ref (EX72=60) escapes 6/393 (1.53%)
  V2: snaps 222, loc 220, escapes 4 (1.82%)
  TR-LNS: snaps 239, loc 235, escapes 2 (0.85%)
- unique (jobset,layout,S,M): n=420, local optima 414/420, escapes 5/414 (1.21%), residual-above-ref (EX72=60) escapes 5/358 (1.40%)
  V2: snaps 222, loc 220, escapes 4 (1.82%)
  TR-LNS: snaps 198, loc 194, escapes 1 (0.52%)

## Official 60 s AutoDL campaign (trajectory cuts)
- runs.csv md5 fee3936e79d35355bd6d0205abe581d5
- loaded 1120 runs, unique keys 1120, errors 0, hit_cap 0, trajectories 1120
- first incumbent times: min 0.000561 s, max 0.021532 s, all 1120 > 0, all < 0.25 s

### Cuts (Best RPD / Mean RPD / hits / instance-best better/tie/worse)
- 10 s:
  GA: 2.11% / 7.09% / 25/280 (best 0/15/13); n=280 missing=0
  LNS: 1.86% / 4.39% / 58/280 (best 0/14/14); n=280 missing=0
  V2: 1.72% / 4.38% / 56/280 (best 0/15/13); n=280 missing=0
  TR-LNS: 1.82% / 4.35% / 55/280 (best 0/14/14); n=280 missing=0
- 30 s:
  GA: 1.35% / 6.53% / 33/280 (best 0/17/11); n=280 missing=0
  LNS: 0.89% / 2.90% / 106/280 (best 0/19/9); n=280 missing=0
  V2: 1.23% / 3.14% / 86/280 (best 0/15/13); n=280 missing=0
  TR-LNS: 1.19% / 3.09% / 93/280 (best 0/16/12); n=280 missing=0
- 60 s:
  GA: 1.35% / 6.27% / 35/280 (best 0/17/11); n=280 missing=0
  LNS: 0.56% / 2.23% / 129/280 (best 0/20/8); n=280 missing=0
  V2: 1.16% / 2.69% / 108/280 (best 0/16/12); n=280 missing=0
  TR-LNS: 0.93% / 2.55% / 115/280 (best 0/18/10); n=280 missing=0

### Wilcoxon (Pratt) on 28 instance-mean RPDs
- T=10s
  TR-LNS  vs LNS     mean 14/2/12 p=0.414333  jobset p=0.46875  best 3/21/4
  TR-LNS  vs GA      mean 24/1/3 p=5.25136e-06  jobset p=0.0078125  best 8/15/5
  TR-LNS  vs V2      mean 15/4/9 p=0.174778  jobset p=0.53125  best 4/21/3
  LNS     vs TR-LNS  mean 12/2/14 p=0.585667  jobset p=0.59375  best 4/21/3
  LNS     vs GA      mean 24/2/2 p=5.83179e-06  jobset p=0.0078125  best 8/15/5
  LNS     vs V2      mean 13/7/8 p=0.178986  jobset p=0.40625  best 3/21/4
  V2      vs LNS     mean 8/7/13 p=0.821014  jobset p=0.65625  best 4/21/3
  V2      vs TR-LNS  mean 9/4/15 p=0.825222  jobset p=0.53125  best 3/21/4
- T=30s
  TR-LNS  vs LNS     mean 11/3/14 p=0.842034  jobset p=0.851562  best 2/21/5
  TR-LNS  vs GA      mean 27/0/1 p=7.45058e-09  jobset p=0.0078125  best 6/18/4
  TR-LNS  vs V2      mean 13/1/14 p=0.236573  jobset p=0.289062  best 3/24/1
  LNS     vs TR-LNS  mean 14/3/11 p=0.157966  jobset p=0.1875  best 5/21/2
  LNS     vs GA      mean 27/0/1 p=7.45058e-09  jobset p=0.0078125  best 6/20/2
  LNS     vs V2      mean 17/4/7 p=0.0348452  jobset p=0.1875  best 5/21/2
  V2      vs LNS     mean 7/4/17 p=0.965155  jobset p=0.851562  best 2/21/5
  V2      vs TR-LNS  mean 14/1/13 p=0.763427  jobset p=0.765625  best 1/24/3
- T=60s
  TR-LNS  vs LNS     mean 6/6/16 p=0.991127  jobset p=0.960938  best 1/22/5
  TR-LNS  vs GA      mean 28/0/0 p=3.72529e-09  jobset p=0.0078125  best 7/18/3
  TR-LNS  vs V2      mean 12/6/10 p=0.182779  jobset p=0.109375  best 6/21/1
  LNS     vs TR-LNS  mean 16/6/6 p=0.00887318  jobset p=0.0546875  best 5/22/1
  LNS     vs GA      mean 28/0/0 p=3.72529e-09  jobset p=0.0078125  best 6/22/0
  LNS     vs V2      mean 16/4/8 p=0.0106001  jobset p=0.0546875  best 7/20/1
  V2      vs LNS     mean 8/4/16 p=0.9894  jobset p=0.960938  best 1/20/7
  V2      vs TR-LNS  mean 10/6/12 p=0.817221  jobset p=0.921875  best 1/21/6
  [check] TR-LNS vs LNS on instance-mean Cmax (not RPD): 6/6/16 p=0.990863

### Time-to-target (Jia Table 6; hits with t ≤ 60 s; misses censored)
- GA: 35/280 hits at the 60 s cut; 0 additional late hits after t=60; 245 never hit; median TTT among 60 s hits 2.204 s (not a valid overall mean)
- LNS: 129/280 hits at the 60 s cut; 0 additional late hits after t=60; 151 never hit; median TTT among 60 s hits 11.856 s (not a valid overall mean)
- V2: 108/280 hits at the 60 s cut; 3 additional late hits after t=60; 169 never hit; median TTT among 60 s hits 9.835 s (not a valid overall mean)
- TR-LNS: 115/280 hits at the 60 s cut; 1 additional late hits after t=60; 164 never hit; median TTT among 60 s hits 11.303 s (not a valid overall mean)

## Figures
- Fig. 1 written; curve starts at t=0.25 s; all-have-incumbent by 0.021532 s; y-label is 'Mean RPD (%)' (no LaTeX escape).
  Fig.1 vs Table III at 10s GA: fig 7.089514 table 7.089514 delta 0.000e+00
  Fig.1 vs Table III at 10s LNS: fig 4.388102 table 4.388102 delta 0.000e+00
  Fig.1 vs Table III at 10s V2: fig 4.379419 table 4.379419 delta 0.000e+00
  Fig.1 vs Table III at 10s TR-LNS: fig 4.351723 table 4.351723 delta 0.000e+00
  Fig.1 vs Table III at 30s GA: fig 6.525316 table 6.525316 delta 0.000e+00
  Fig.1 vs Table III at 30s LNS: fig 2.902872 table 2.902872 delta 0.000e+00
  Fig.1 vs Table III at 30s V2: fig 3.140980 table 3.140980 delta 0.000e+00
  Fig.1 vs Table III at 30s TR-LNS: fig 3.094378 table 3.094378 delta 0.000e+00
  Fig.1 vs Table III at 60s GA: fig 6.270464 table 6.270464 delta 0.000e+00
  Fig.1 vs Table III at 60s LNS: fig 2.230485 table 2.230485 delta 0.000e+00
  Fig.1 vs Table III at 60s V2: fig 2.689987 table 2.689987 delta 0.000e+00
  Fig.1 vs Table III at 60s TR-LNS: fig 2.548445 table 2.548445 delta 0.000e+00
- Fig. 2(a) boxplot stats (280 run-level RPDs at the 60 s cut; inclusive quartiles):
  GA: median 6.3830, Q1 2.6681, Q3 8.9891, IQR 6.3211, mean 6.2705, sd 4.2224, min 0.0000, max 21.4286, Tukey outliers 2/280
  LNS: median 1.2346, Q1 0.0000, Q3 4.2784, IQR 4.2784, mean 2.2305, sd 2.6660, min 0.0000, max 8.9109, Tukey outliers 0/280
  V2: median 1.6393, Q1 0.0000, Q3 4.9180, IQR 4.9180, mean 2.6900, sd 2.8558, min 0.0000, max 10.9890, Tukey outliers 0/280
  TR-LNS: median 1.6393, Q1 0.0000, Q3 4.6875, IQR 4.6875, mean 2.5484, sd 2.7577, min 0.0000, max 10.6061, Tukey outliers 0/280
- Fig. 2(b) official 110k mean RPD(TR-LNS)−mean RPD(V2): 15 improved / 2 ties / 11 worse (negative favors TR-LNS).
  Per-instance differences (pp):
    Jobset01 Layout1: +0.1429
    Jobset02 Layout1: -0.6757
    Jobset04 Layout1: -1.1111
    Jobset05 Layout1: +0.1695
    Jobset07 Layout1: +0.0000
    Jobset08 Layout1: -0.4396
    Jobset09 Layout1: +0.1220
    Jobset01 Layout2: +0.7143
    Jobset02 Layout2: -0.8197
    Jobset04 Layout2: -0.7143
    Jobset05 Layout2: -0.2128
    Jobset07 Layout2: -0.8197
    Jobset08 Layout2: -1.3750
    Jobset09 Layout2: -0.7246
    Jobset01 Layout3: +0.4839
    Jobset02 Layout3: +0.2985
    Jobset04 Layout3: -0.3279
    Jobset05 Layout3: +0.1923
    Jobset07 Layout3: -0.3030
    Jobset08 Layout3: +2.6190
    Jobset09 Layout3: +1.9178
    Jobset01 Layout4: -0.2564
    Jobset02 Layout4: -0.1190
    Jobset04 Layout4: +0.1250
    Jobset05 Layout4: -0.3125
    Jobset07 Layout4: +0.2128
    Jobset08 Layout4: -0.1980
    Jobset09 Layout4: +0.0000

## Expected-headline comparison (paper rounding)
- [OK] 110k TR-LNS Best RPD: got 1.83 expected 1.83
- [OK] 110k TR-LNS Mean RPD: got 4.48 expected 4.48
- [OK] 110k TR-LNS hits: got 49 expected 49
- [OK] 110k TR-LNS L1 hits: got 22 expected 22
- [OK] 110k TR-LNS wall: got 7.532255714285714 expected 7.532256
- [OK] 110k TR-LNS tie/worse: got (0, 13, 15) expected (0, 13, 15)
- [OK] 110k LNS Best/Mean: got (1.86, 4.58) expected (1.86, 4.58)
- [OK] 110k V2 Best/Mean: got (1.94, 4.54) expected (1.94, 4.54)
- [OK] 110k GA Best/Mean: got (2.11, 7.12) expected (2.11, 7.12)
- [OK] EX72=60 TR-LNS Best/Mean: got (1.89, 4.55) expected (1.89, 4.55)
- [OK] wall TR-LNS Best/Mean/hits: got (1.67, 4.36, 59) expected (1.67, 4.36, 59)
- [OK] wall LNS Mean RPD: got 4.48 expected 4.48
- [OK] wall V2 Mean RPD: got 4.48 expected 4.48
- [OK] mid ND GA: got 2.57 expected 2.57
- [OK] mid ND LNS: got 0.5 expected 0.5
- [OK] mid ND V2: got 1.85 expected 1.85
- [OK] mid ND TR-LNS: got 1.44 expected 1.44
- [OK] diag 461/455/6: got (461, 455, 6) expected (461, 455, 6)
- [OK] diag unique 5/414: got (5, 414) expected (5, 414)
- [OK] diag residual unique 5/358: got (5, 358) expected (5, 358)
- [OK] 10s GA: got (2.11, 7.09, 25) expected (2.11, 7.09, 25)
- [OK] 10s LNS: got (1.86, 4.39, 58) expected (1.86, 4.39, 58)
- [OK] 10s V2: got (1.72, 4.38, 56) expected (1.72, 4.38, 56)
- [OK] 10s TR-LNS: got (1.82, 4.35, 55) expected (1.82, 4.35, 55)
- [OK] 30s GA: got (1.35, 6.53, 33) expected (1.35, 6.53, 33)
- [OK] 30s LNS: got (0.89, 2.9, 106) expected (0.89, 2.9, 106)
- [OK] 30s V2: got (1.23, 3.14, 86) expected (1.23, 3.14, 86)
- [OK] 30s TR-LNS: got (1.19, 3.09, 93) expected (1.19, 3.09, 93)
- [OK] 60s GA: got (1.35, 6.27, 35) expected (1.35, 6.27, 35)
- [OK] 60s LNS: got (0.56, 2.23, 129) expected (0.56, 2.23, 129)
- [OK] 60s V2: got (1.16, 2.69, 108) expected (1.16, 2.69, 108)
- [OK] 60s TR-LNS: got (0.93, 2.55, 115) expected (0.93, 2.55, 115)
- [OK] 60s TR-LNS vs LNS counts: got (6, 6, 16) expected (6, 6, 16)
- 60s TR-LNS vs LNS p_pratt=0.991127 (expected ~0.991)

All expected rounded headlines match the recomputed values.

## In-text and cross-reference audit (v13)

Recomputed from the official AutoDL 60 s set (`results/fair_v10_timebudget_autodl/runs.csv`, md5 `fee3936e79d35355bd6d0205abe581d5`) and the official 110k CSVs (`results/fair_v7*`, `results/fair_v4_baselines/`, `results/fair_v7_walltime/`, `results/fair_v7_ablation/`, `results/fair_v7_midsize/`, `results/v7_diag/`). Algorithm behavior was not changed. No official number was rewritten.

Every rounded headline, table cell, and in-text statistic in the v13 sources already matches the recomputed values. **No numerical corrections were required.** Cross-checks that passed:

- Abstract and contributions: 110k mean RPD 4.48% (TR-LNS) vs 4.58% (LNS) vs 7.12% (GA); honest statement that conventional LNS is better at 60 s.
- Section V experimental settings: wall 7.532256 s; CP-SAT Layout 1 optima 70, 74, 72, 59, 81, 91, 82; EX72 primary reference 61, later published feasible / Meng-reported 60 used only in a sensitivity; seeds `{1,...,9,42}`; 110,000 evaluations; 28 instances × 10 runs.
- Table I (110k): TR-LNS 1.83%/4.48%, std 1.43, time 7.53, 49/280 hits, Layout 1 22/70; LNS 1.86%/4.58%, 54/280; 0/13/15 vs Jia (none better, 13 ties, 15 worse) as written in the body.
- Table II (T = 7.532256 s): TR-LNS 1.67%/4.36%, 59/280; LNS and V2 mean RPD both 4.48%.
- Table III 10/30/60 s cuts: all 12 (Best, Mean, Hits) triples match; 60 s Wilcoxon Pratt TR-LNS vs LNS 6/6/16, p = 0.991127.
- Fig. 1: curve and x-axis start at 0.25 s; all 1120 first incumbents have t in (0, 0.0215] s; every plotted mean uses all 280 runs.
- Fig. 2(b): official 110k mean RPD(TR-LNS)−RPD(V2) in percentage points, 15/2/11.
- Table IV ablation, Table V diagnosis (461 snapshots, 455 single-op local optima, 6 escapes; unique 5/414; residual-above-ref unique 5/358), Table VI mid-size ND (GA 2.57, LNS 0.50, V2 1.85, TR-LNS 1.44).
- In-text citations of Table I–VI, Fig. 1, Fig. 2(a), Fig. 2(b) match the table/figure they describe.

Conclusion: **PASS**. No number in the paper was changed for v13.
