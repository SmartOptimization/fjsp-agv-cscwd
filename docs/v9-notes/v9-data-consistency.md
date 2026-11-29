# v9 data-consistency report

Generated from raw official CSVs. Sample standard deviation (n−1). Wilcoxon `zero_method=pratt` unless noted. Official CSVs were not overwritten.

- official 110k (V2/LNS/TR-LNS): 840 rows (expect 840)
- GA reuse fair_v4_baselines: 280 rows (expect 280)
- ablation V1/V3: 560 rows (expect 560)
- mid-size: 120 rows (expect 120)
- wall-time: 840 rows (expect 840)

## Official 110,000-evaluation comparison vs Jia Table 6

| Method | Best RPD | Mean RPD | Mean sample Std | Hits | L1 hits | better/tie/worse | mean wall (s) | mean evals |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GA | 2.11% (2.1071) | 7.12% (7.1191) | 2.59 (2.5871) | 25/280 | 10/70 | 0/15/13 | 11.50 (11.501152) | 110000.0 |
| LNS | 1.86% (1.8590) | 4.58% (4.5777) | 1.45 (1.4474) | 54/280 | 21/70 | 0/14/14 | 10.43 (10.434800) | 109999.1 |
| V2 | 1.94% (1.9439) | 4.54% (4.5353) | 1.39 (1.3891) | 51/280 | 23/70 | 0/14/14 | 7.66 (7.660155) | 109997.6 |
| TR-LNS | 1.83% (1.8311) | 4.48% (4.4849) | 1.43 (1.4285) | 49/280 | 22/70 | 0/13/15 | 7.53 (7.532256) | 109997.7 |

### With EX72 reference updated to later published feasible 60
- GA: Best/Mean RPD 2.17%/7.18% (2.1686/7.1839)
- LNS: Best/Mean RPD 1.92%/4.64% (1.9225/4.6430)
- V2: Best/Mean RPD 2.01%/4.60% (2.0083/4.6007)
- TR-LNS: Best/Mean RPD 1.89%/4.55% (1.8925/4.5498)

### Jobset08 bests (L1–L4) and Jobset07 Layout1
- J08 LNS: [95, 84, 87, 107]
- J08 V2: [98, 86, 85, 107]
- J08 TR-LNS: [97, 84, 88, 107]
- J07 L1 TR-LNS best 82 (Jia/CP-SAT 81)

### Wilcoxon on 28 instance-mean makespans (alternative: first method smaller)
- official TR-LNS vs LNS: 14/1/13 p_pratt=0.308 (wilcox 0.303)
- official TR-LNS vs V2: 15/2/11 p_pratt=0.105 (wilcox 0.097)
- official TR-LNS vs GA: 24/0/4 p_pratt=0.000 (wilcox 0.000)
- jobset-grouped TR-LNS vs LNS (n=7): 4/0/3 p_pratt=0.258
- jobset-grouped TR-LNS vs V2 (n=7): 4/0/3 p_pratt=0.422

## 2×2 ablation (V1 POS+NR, V2 ED+NR, V3 POS+JR, V4=TR-LNS ED+JR)
- V1: Best/Mean RPD 2.81%/6.84%, hits 18/280 L1 9/70, wall 10.18 s
- V2: Best/Mean RPD 1.94%/4.54%, hits 51/280 L1 23/70, wall 7.66 s
- V3: Best/Mean RPD 2.69%/6.54%, hits 28/280 L1 16/70, wall 7.41 s
- TR-LNS: Best/Mean RPD 1.83%/4.48%, hits 49/280 L1 22/70, wall 7.53 s
- TR-LNS vs V1: 28/0/0 p_pratt=1.874e-06

## Same-wall-time comparison
Target T = 7.532256 s (official TR-LNS mean wall). CSV budget field is the 300,000-eval cap, not 110k. Official 110k cap is not the stop rule.

| Method | Best RPD | Mean RPD | Hits | mean wall (s) | overshoot (s) | mean evals | min/max evals |
|---|---:|---:|---:|---:|---:|---:|---:|
| LNS | 1.86% | 4.48% (4.4800) | 56/280 | 7.851 | 0.319 | 116066.5 | 78106/148735 |
| V2 | 1.85% | 4.48% (4.4758) | 54/280 | 7.743 | 0.211 | 113821.7 | 83329/148221 |
| TR-LNS | 1.67% | 4.36% (4.3637) | 59/280 | 7.740 | 0.208 | 113710.8 | 82166/145078 |
- wall TR-LNS vs LNS: 15/1/12 p_pratt=0.277 (wilcox 0.278)
- wall TR-LNS vs V2: 17/4/7 p_pratt=0.042 (wilcox 0.056)
- jobset-grouped wall vs LNS p_pratt=0.352; vs V2 p_pratt=0.227
- no run reached the 300,000-eval cap (max evals 148735).
- corr(official mean wall, wall-time evals) = -0.90
- instances with official wall < T: 16; of these, 14 got more than 110k evals under the time cap
- instances with official wall > T: 12; of these, 11 got fewer than 110k evals
- instance-mean Cmax vs official 110k: improved 13, tied 12, worsened 3

## Mid-size FAST Brandimarte (2 AGVs, 5 seeds, ND vs best mean among the four methods)
- Mk03 LNS walls: ['72.70', '76.11', '76.75', '290.75', '293.78']
- GA ND 2.57% (2.5678); mean wall 44.51 s
- LNS ND 0.50% (0.5033); mean wall 61.93 s
- V2 ND 1.85% (1.8522); mean wall 47.55 s
- TR-LNS ND 1.44% (1.4445); mean wall 48.50 s

## Table IV cell check (TR-LNS vs Jia)
- EX11: Jia 70, best 70, mean 70.8, std 1.23, hits 5, Best RPD 0.00%
- EX21: Jia 74, best 74, mean 75.8, std 1.87, hits 3, Best RPD 0.00%
- EX41: Jia 72, best 72, mean 72.3, std 0.48, hits 7, Best RPD 0.00%
- EX51: Jia 59, best 59, mean 60.2, std 1.32, hits 4, Best RPD 0.00%
- EX71: Jia 81, best 82, mean 82.7, std 1.25, hits 0, Best RPD 1.23%
- EX81: Jia 91, best 97, mean 99.6, std 1.51, hits 0, Best RPD 6.59%
- EX91: Jia 82, best 82, mean 83.4, std 1.17, hits 3, Best RPD 0.00%
- EX12: Jia 56, best 57, mean 59.5, std 1.08, hits 0, Best RPD 1.79%
- EX22: Jia 61, best 63, mean 63.8, std 0.79, hits 0, Best RPD 3.28%
- EX42: Jia 56, best 56, mean 59.4, std 1.84, hits 1, Best RPD 0.00%
- EX52: Jia 47, best 48, mean 49.9, std 0.99, hits 0, Best RPD 2.13%
- EX72: Jia 61, best 63, mean 66.5, std 1.51, hits 0, Best RPD 3.28%
- EX82: Jia 80, best 84, mean 86.2, std 1.75, hits 0, Best RPD 5.00%
- EX92: Jia 69, best 71, mean 72.3, std 1.34, hits 0, Best RPD 2.90%
- EX13: Jia 62, best 62, mean 62.6, std 0.70, hits 5, Best RPD 0.00%
- EX23: Jia 67, best 67, mean 68.6, std 1.43, hits 2, Best RPD 0.00%
- EX43: Jia 61, best 62, mean 64.0, std 2.00, hits 0, Best RPD 1.64%
- EX53: Jia 52, best 52, mean 53.6, std 1.26, hits 3, Best RPD 0.00%
- EX73: Jia 66, best 69, mean 71.8, std 1.62, hits 0, Best RPD 4.55%
- EX83: Jia 84, best 88, mean 90.7, std 1.83, hits 0, Best RPD 4.76%
- EX93: Jia 73, best 74, mean 76.0, std 1.83, hits 0, Best RPD 1.37%
- EX14: Jia 78, best 78, mean 78.2, std 0.63, hits 9, Best RPD 0.00%
- EX24: Jia 84, best 84, mean 86.2, std 1.23, hits 2, Best RPD 0.00%
- EX44: Jia 80, best 80, mean 82.2, std 1.81, hits 2, Best RPD 0.00%
- EX54: Jia 64, best 67, mean 68.7, std 1.34, hits 0, Best RPD 4.69%
- EX74: Jia 94, best 96, mean 98.7, std 2.31, hits 0, Best RPD 2.13%
- EX84: Jia 101, best 107, mean 109.8, std 2.10, hits 0, Best RPD 5.94%
- EX94: Jia 87, best 87, mean 89.4, std 1.78, hits 3, Best RPD 0.00%

## Headline assertions (must match paper)
- OK TR-LNS best RPD 1.83%
- OK TR-LNS mean RPD 4.48%
- OK 13/28 ties
- OK 49/280 hits
- OK L1 22/70
- OK J07 L1 best 82
- OK EX72=60 best/mean ~1.89/4.55
- OK wall TR-LNS mean RPD 4.36%
- OK mid ND LNS 0.50 TR-LNS 1.44 V2 1.85 GA 2.57

## Diagnosis reanalysis
- joined 461 diagnosis rows to snap chromosomes (order-preserving replay of iter_snaps)
- snap files: 375 (TR-LNS 193, V2 182) out of 560 official seeds; missing often when leftover=0 (final snap was inside `if left > 0` in v7/v8)
- all snap records (before per-file dedup of identical (S,M,cmax) when final equals an incumbent): counted separately below
- all 461 diagnosed snaps (per-file unique (S,M,cmax); mixed TR-LNS+V2): n=461, single-op local optima 455/461 (98.7%), escapes 6/455 (1.32%), mean improve 1.0
  at known best (Jia, EX72=60): 62; residual 399; residual local-opt escapes 6/393 (1.53%)
- official TR-LNS: n=239, single-op local optima 235/239 (98.3%), escapes 2/235 (0.85%), mean improve 1.0
  at known best (Jia, EX72=60): 32; residual 207; residual local-opt escapes 2/203 (0.99%)
- V2 (ED, NR): n=222, single-op local optima 220/222 (99.1%), escapes 4/220 (1.82%), mean improve 1.0
  at known best (Jia, EX72=60): 30; residual 192; residual local-opt escapes 4/190 (2.11%)
- unique (jobset, layout, S, M) among 461 — layouts not merged: n=420, single-op local optima 414/420 (98.6%), escapes 5/414 (1.21%), mean improve 1.0
  at known best (Jia, EX72=60): 56; residual 364; residual local-opt escapes 5/358 (1.40%)
- unique official TR-LNS: n=239, single-op local optima 235/239 (98.3%), escapes 2/235 (0.85%), mean improve 1.0
  at known best (Jia, EX72=60): 32; residual 207; residual local-opt escapes 2/203 (0.99%)
- unique V2: n=222, single-op local optima 220/222 (99.1%), escapes 4/220 (1.82%), mean improve 1.0
  at known best (Jia, EX72=60): 30; residual 192; residual local-opt escapes 4/190 (2.11%)
- unique (instance,S,M) in TR-LNS snaps: 239; in V2: 222; in both methods: 41

### Per-instance sample counts (461 rows, then unique)
- Jobset01 Layout1: 16 snaps (TR-LNS 8 from 8 seeds, V2 8 from 6 seeds); unique chroms 12
- Jobset01 Layout2: 14 snaps (TR-LNS 6 from 6 seeds, V2 8 from 7 seeds); unique chroms 14
- Jobset01 Layout3: 10 snaps (TR-LNS 4 from 2 seeds, V2 6 from 4 seeds); unique chroms 10
- Jobset01 Layout4: 12 snaps (TR-LNS 8 from 6 seeds, V2 4 from 4 seeds); unique chroms 11
- Jobset02 Layout1: 18 snaps (TR-LNS 10 from 8 seeds, V2 8 from 7 seeds); unique chroms 16
- Jobset02 Layout2: 13 snaps (TR-LNS 9 from 7 seeds, V2 4 from 4 seeds); unique chroms 12
- Jobset02 Layout3: 17 snaps (TR-LNS 9 from 8 seeds, V2 8 from 6 seeds); unique chroms 15
- Jobset02 Layout4: 13 snaps (TR-LNS 7 from 6 seeds, V2 6 from 6 seeds); unique chroms 10
- Jobset04 Layout1: 17 snaps (TR-LNS 9 from 7 seeds, V2 8 from 7 seeds); unique chroms 16
- Jobset04 Layout2: 21 snaps (TR-LNS 12 from 10 seeds, V2 9 from 7 seeds); unique chroms 20
- Jobset04 Layout3: 18 snaps (TR-LNS 10 from 8 seeds, V2 8 from 8 seeds); unique chroms 16
- Jobset04 Layout4: 23 snaps (TR-LNS 12 from 8 seeds, V2 11 from 7 seeds); unique chroms 22
- Jobset05 Layout1: 20 snaps (TR-LNS 10 from 6 seeds, V2 10 from 7 seeds); unique chroms 17
- Jobset05 Layout2: 12 snaps (TR-LNS 6 from 5 seeds, V2 6 from 5 seeds); unique chroms 12
- Jobset05 Layout3: 14 snaps (TR-LNS 7 from 6 seeds, V2 7 from 7 seeds); unique chroms 13
- Jobset05 Layout4: 14 snaps (TR-LNS 8 from 7 seeds, V2 6 from 5 seeds); unique chroms 13
- Jobset07 Layout1: 8 snaps (TR-LNS 6 from 6 seeds, V2 2 from 2 seeds); unique chroms 8
- Jobset07 Layout2: 17 snaps (TR-LNS 8 from 7 seeds, V2 9 from 8 seeds); unique chroms 15
- Jobset07 Layout3: 14 snaps (TR-LNS 5 from 5 seeds, V2 9 from 9 seeds); unique chroms 11
- Jobset07 Layout4: 14 snaps (TR-LNS 6 from 5 seeds, V2 8 from 8 seeds); unique chroms 11
- Jobset08 Layout1: 18 snaps (TR-LNS 9 from 8 seeds, V2 9 from 7 seeds); unique chroms 16
- Jobset08 Layout2: 22 snaps (TR-LNS 15 from 10 seeds, V2 7 from 4 seeds); unique chroms 21
- Jobset08 Layout3: 16 snaps (TR-LNS 6 from 6 seeds, V2 10 from 8 seeds); unique chroms 15
- Jobset08 Layout4: 15 snaps (TR-LNS 8 from 8 seeds, V2 7 from 7 seeds); unique chroms 12
- Jobset09 Layout1: 21 snaps (TR-LNS 11 from 8 seeds, V2 10 from 8 seeds); unique chroms 21
- Jobset09 Layout2: 21 snaps (TR-LNS 10 from 8 seeds, V2 11 from 9 seeds); unique chroms 19
- Jobset09 Layout3: 21 snaps (TR-LNS 7 from 5 seeds, V2 14 from 9 seeds); unique chroms 21
- Jobset09 Layout4: 22 snaps (TR-LNS 13 from 9 seeds, V2 9 from 6 seeds); unique chroms 21

### The 6 escape rows (mean improve 1 makespan unit)
- tr_lns_dyn Jobset04 Layout2 seed 7 kind=incumbent cmax=59 impr=1.0 (residual)
- tr_lns Jobset05 Layout1 seed 5 kind=final cmax=63 impr=1.0 (residual)
- tr_lns_dyn Jobset05 Layout2 seed 4 kind=final cmax=50 impr=1.0 (residual)
- tr_lns_dyn Jobset07 Layout4 seed 9 kind=final cmax=101 impr=1.0 (residual)
- tr_lns Jobset07 Layout4 seed 9 kind=final cmax=101 impr=1.0 (residual)
- tr_lns_dyn Jobset09 Layout3 seed 9 kind=incumbent cmax=77 impr=1.0 (residual)

Caveats: (1) 98.7% is among diagnosed incumbents/finals, not the whole FJSP–AGV space (selection bias: snaps are search incumbents; missing files correlate with leftover=0). (2) Route search is capped at 64 candidates; failure to improve is not a proof that no improving job-route neighbour exists. (3) The single-operation local-opt test enumerates all single-operation machine neighbours of the whole chromosome. (4) Do not fold diagnostic bests into official tables.
