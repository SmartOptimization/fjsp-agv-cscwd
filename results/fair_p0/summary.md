# Fair same-budget P0 experiments

- Generated: **2026-11-27 21:02:45 CST** (Asia/Shanghai)
- Script: `scripts/fjsp_agv_fair_p0.py`
- Raw CSV: `/workspace/fjsp-agv-cscwd/results/fair_p0/runs.csv`
- Budget: 110000 decoder evaluations (shared by every method)
- Seeds: [1, 2, 3, 4, 5, 6, 7, 8, 9, 42] (n=10)
- LNS / TJ-LNS: official LNS v2 / LNS v3 implementations; GA warmstart and the v2 prefix of v3 are charged to the same evaluation budget. Ablations change only the repair neighbourhood of LNS v3.
- Completed rows: 1056 / 1056
- Infeasible or audit-fail rows: 0

Reference values: Layout1 gaps use our CP-SAT model-OPTIMAL makespans. 
Gaps on Layouts 2–4 use the IVNDGA column of Jia et al. (2025, Table 6) 
as a published reference, not as a certificate obtained in this work.

## Layout1 comparison (GA, conventional LNS, TJ-LNS)

| jobset | method | n | best | mean | std | mean_wall | ref | hit_rate | gap_best_pct | gap_mean_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jobset01 | ga | 10 | 70.0 | 73.7 | 1.3375 | 5.881 | 70 | 1/10 | 0.0 | 5.29 |
| Jobset01 | lns | 10 | 70.0 | 71.6 | 1.7127 | 5.284 | 70 | 3/10 | 0.0 | 2.29 |
| Jobset01 | tj_lns | 10 | 70.0 | 71.8 | 1.9322 | 5.299 | 70 | 4/10 | 0.0 | 2.57 |
| Jobset02 | ga | 10 | 74.0 | 80.2 | 3.1198 | 6.472 | 74 | 1/10 | 0.0 | 8.38 |
| Jobset02 | lns | 10 | 74.0 | 76.0 | 2.0 | 5.969 | 74 | 2/10 | 0.0 | 2.7 |
| Jobset02 | tj_lns | 10 | 74.0 | 76.1 | 2.3781 | 6.197 | 74 | 3/10 | 0.0 | 2.84 |
| Jobset04 | ga | 10 | 72.0 | 76.9 | 3.0714 | 8.836 | 72 | 1/10 | 0.0 | 6.81 |
| Jobset04 | lns | 10 | 72.0 | 72.3 | 0.483 | 8.006 | 72 | 7/10 | 0.0 | 0.42 |
| Jobset04 | tj_lns | 10 | 72.0 | 72.7 | 1.567 | 8.144 | 72 | 7/10 | 0.0 | 0.97 |
| Jobset05 | ga | 10 | 59.0 | 63.5 | 2.5927 | 6.324 | 59 | 1/10 | 0.0 | 7.63 |
| Jobset05 | lns | 10 | 60.0 | 61.6 | 1.8974 | 5.681 | 59 | 0/10 | 1.69 | 4.41 |
| Jobset05 | tj_lns | 10 | 59.0 | 60.9 | 0.9944 | 5.832 | 59 | 1/10 | 0.0 | 3.22 |
| Jobset07 | ga | 10 | 82.0 | 89.8 | 5.0288 | 8.439 | 81 | 0/10 | 1.23 | 10.86 |
| Jobset07 | lns | 10 | 82.0 | 85.5 | 3.6286 | 7.352 | 81 | 0/10 | 1.23 | 5.56 |
| Jobset07 | tj_lns | 10 | 81.0 | 84.7 | 2.4967 | 7.28 | 81 | 1/10 | 0.0 | 4.57 |
| Jobset08 | ga | 10 | 95.0 | 103.6 | 5.2957 | 8.721 | 91 | 0/10 | 4.4 | 13.85 |
| Jobset08 | lns | 10 | 95.0 | 101.0 | 3.266 | 7.828 | 91 | 0/10 | 4.4 | 10.99 |
| Jobset08 | tj_lns | 10 | 95.0 | 101.5 | 3.5355 | 7.909 | 91 | 0/10 | 4.4 | 11.54 |
| Jobset09 | ga | 10 | 82.0 | 85.7 | 2.406 | 7.827 | 82 | 2/10 | 0.0 | 4.51 |
| Jobset09 | lns | 10 | 82.0 | 84.9 | 1.7288 | 6.959 | 82 | 1/10 | 0.0 | 3.54 |
| Jobset09 | tj_lns | 10 | 82.0 | 84.1 | 1.4491 | 6.993 | 82 | 1/10 | 0.0 | 2.56 |

## Layout1 ablation (same budget and seeds)

| jobset | method | n | best | mean | std | mean_wall | ref | hit_rate | gap_best_pct | gap_mean_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jobset01 | tj_lns | 10 | 70.0 | 71.8 | 1.9322 | 5.299 | 70 | 4/10 | 0.0 | 2.57 |
| Jobset01 | machine | 10 | 70.0 | 73.6 | 1.2649 | 5.305 | 70 | 1/10 | 0.0 | 5.14 |
| Jobset01 | agv | 10 | 70.0 | 73.3 | 1.767 | 5.328 | 70 | 2/10 | 0.0 | 4.71 |
| Jobset01 | sequential | 10 | 70.0 | 72.2 | 1.9322 | 5.333 | 70 | 3/10 | 0.0 | 3.14 |
| Jobset02 | tj_lns | 10 | 74.0 | 76.1 | 2.3781 | 6.197 | 74 | 3/10 | 0.0 | 2.84 |
| Jobset02 | machine | 10 | 74.0 | 76.5 | 2.4152 | 6.012 | 74 | 2/10 | 0.0 | 3.38 |
| Jobset02 | agv | 10 | 74.0 | 76.6 | 2.5033 | 6.29 | 74 | 2/10 | 0.0 | 3.51 |
| Jobset02 | sequential | 10 | 74.0 | 75.7 | 2.1108 | 6.207 | 74 | 3/10 | 0.0 | 2.3 |
| Jobset04 | tj_lns | 10 | 72.0 | 72.7 | 1.567 | 8.144 | 72 | 7/10 | 0.0 | 0.97 |
| Jobset04 | machine | 10 | 72.0 | 73.1 | 2.079 | 8.062 | 72 | 7/10 | 0.0 | 1.53 |
| Jobset04 | agv | 10 | 72.0 | 73.5 | 2.0683 | 7.869 | 72 | 5/10 | 0.0 | 2.08 |
| Jobset04 | sequential | 10 | 72.0 | 72.7 | 1.2517 | 7.771 | 72 | 6/10 | 0.0 | 0.97 |
| Jobset05 | tj_lns | 10 | 59.0 | 60.9 | 0.9944 | 5.832 | 59 | 1/10 | 0.0 | 3.22 |
| Jobset05 | machine | 10 | 61.0 | 61.6 | 1.2649 | 5.519 | 59 | 0/10 | 3.39 | 4.41 |
| Jobset05 | agv | 10 | 61.0 | 61.4 | 1.2649 | 5.591 | 59 | 0/10 | 3.39 | 4.07 |
| Jobset05 | sequential | 10 | 59.0 | 61.3 | 1.3375 | 5.545 | 59 | 1/10 | 0.0 | 3.9 |
| Jobset07 | tj_lns | 10 | 81.0 | 84.7 | 2.4967 | 7.28 | 81 | 1/10 | 0.0 | 4.57 |
| Jobset07 | machine | 10 | 82.0 | 85.2 | 3.0478 | 7.343 | 81 | 0/10 | 1.23 | 5.19 |
| Jobset07 | agv | 10 | 82.0 | 85.3 | 3.7133 | 7.598 | 81 | 0/10 | 1.23 | 5.31 |
| Jobset07 | sequential | 10 | 82.0 | 85.5 | 3.3082 | 7.363 | 81 | 0/10 | 1.23 | 5.56 |
| Jobset08 | tj_lns | 10 | 95.0 | 101.5 | 3.5355 | 7.909 | 91 | 0/10 | 4.4 | 11.54 |
| Jobset08 | machine | 10 | 95.0 | 101.0 | 4.0277 | 7.906 | 91 | 0/10 | 4.4 | 10.99 |
| Jobset08 | agv | 10 | 95.0 | 103.0 | 5.0553 | 7.882 | 91 | 0/10 | 4.4 | 13.19 |
| Jobset08 | sequential | 10 | 95.0 | 101.4 | 3.4059 | 8.016 | 91 | 0/10 | 4.4 | 11.43 |
| Jobset09 | tj_lns | 10 | 82.0 | 84.1 | 1.4491 | 6.993 | 82 | 1/10 | 0.0 | 2.56 |
| Jobset09 | machine | 10 | 82.0 | 84.2 | 1.6865 | 6.815 | 82 | 2/10 | 0.0 | 2.68 |
| Jobset09 | agv | 10 | 82.0 | 86.0 | 1.8856 | 7.079 | 82 | 1/10 | 0.0 | 4.88 |
| Jobset09 | sequential | 10 | 82.0 | 83.5 | 1.5092 | 6.931 | 82 | 3/10 | 0.0 | 1.83 |

## All 28 instances (published Jia IVNDGA as reference on Layouts 2–4)

| jobset | layout | method | n | best | mean | std | mean_wall | ref | ref_src | hit_rate | gap_best_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jobset01 | Layout1 | ga | 10 | 70.0 | 73.7 | 1.3375 | 5.881 | 70 | CP-SAT | 1/10 | 0.0 |
| Jobset01 | Layout1 | lns | 10 | 70.0 | 71.6 | 1.7127 | 5.284 | 70 | CP-SAT | 3/10 | 0.0 |
| Jobset01 | Layout1 | tj_lns | 10 | 70.0 | 71.8 | 1.9322 | 5.299 | 70 | CP-SAT | 4/10 | 0.0 |
| Jobset01 | Layout2 | ga | 10 | 57.0 | 61.3 | 2.5408 | 6.319 | 56 | Jia-IVNDGA | 0/10 | 1.79 |
| Jobset01 | Layout2 | lns | 10 | 57.0 | 59.8 | 1.0328 | 5.638 | 56 | Jia-IVNDGA | 0/10 | 1.79 |
| Jobset01 | Layout2 | tj_lns | 10 | 57.0 | 59.7 | 1.4944 | 5.532 | 56 | Jia-IVNDGA | 0/10 | 1.79 |
| Jobset01 | Layout3 | ga | 10 | 62.0 | 66.2 | 2.2509 | 5.973 | 62 | Jia-IVNDGA | 1/10 | 0.0 |
| Jobset01 | Layout3 | lns | 10 | 62.0 | 62.9 | 0.9944 | 5.315 | 62 | Jia-IVNDGA | 4/10 | 0.0 |
| Jobset01 | Layout3 | tj_lns | 10 | 62.0 | 63.0 | 1.0541 | 5.334 | 62 | Jia-IVNDGA | 4/10 | 0.0 |
| Jobset01 | Layout4 | ga | 10 | 78.0 | 80.7 | 1.7029 | 6.137 | 78 | Jia-IVNDGA | 1/10 | 0.0 |
| Jobset01 | Layout4 | lns | 10 | 78.0 | 79.2 | 1.0328 | 5.687 | 78 | Jia-IVNDGA | 4/10 | 0.0 |
| Jobset01 | Layout4 | tj_lns | 10 | 78.0 | 79.2 | 1.0328 | 5.712 | 78 | Jia-IVNDGA | 4/10 | 0.0 |
| Jobset02 | Layout1 | ga | 10 | 74.0 | 80.2 | 3.1198 | 6.472 | 74 | CP-SAT | 1/10 | 0.0 |
| Jobset02 | Layout1 | lns | 10 | 74.0 | 76.0 | 2.0 | 5.969 | 74 | CP-SAT | 2/10 | 0.0 |
| Jobset02 | Layout1 | tj_lns | 10 | 74.0 | 76.1 | 2.3781 | 6.197 | 74 | CP-SAT | 3/10 | 0.0 |
| Jobset02 | Layout2 | ga | 10 | 63.0 | 65.3 | 2.6268 | 6.778 | 61 | Jia-IVNDGA | 0/10 | 3.28 |
| Jobset02 | Layout2 | lns | 10 | 63.0 | 64.7 | 1.0593 | 6.056 | 61 | Jia-IVNDGA | 0/10 | 3.28 |
| Jobset02 | Layout2 | tj_lns | 10 | 63.0 | 64.7 | 1.567 | 6.282 | 61 | Jia-IVNDGA | 0/10 | 3.28 |
| Jobset02 | Layout3 | ga | 10 | 70.0 | 72.0 | 2.8284 | 6.642 | 67 | Jia-IVNDGA | 0/10 | 4.48 |
| Jobset02 | Layout3 | lns | 10 | 67.0 | 68.5 | 0.8498 | 5.83 | 67 | Jia-IVNDGA | 2/10 | 0.0 |
| Jobset02 | Layout3 | tj_lns | 10 | 67.0 | 68.8 | 0.7888 | 5.985 | 67 | Jia-IVNDGA | 1/10 | 0.0 |
| Jobset02 | Layout4 | ga | 10 | 84.0 | 90.3 | 4.3218 | 6.6 | 84 | Jia-IVNDGA | 1/10 | 0.0 |
| Jobset02 | Layout4 | lns | 10 | 84.0 | 87.0 | 1.8856 | 5.958 | 84 | Jia-IVNDGA | 1/10 | 0.0 |
| Jobset02 | Layout4 | tj_lns | 10 | 84.0 | 87.3 | 1.9465 | 6.039 | 84 | Jia-IVNDGA | 1/10 | 0.0 |
| Jobset04 | Layout1 | ga | 10 | 72.0 | 76.9 | 3.0714 | 8.836 | 72 | CP-SAT | 1/10 | 0.0 |
| Jobset04 | Layout1 | lns | 10 | 72.0 | 72.3 | 0.483 | 8.006 | 72 | CP-SAT | 7/10 | 0.0 |
| Jobset04 | Layout1 | tj_lns | 10 | 72.0 | 72.7 | 1.567 | 8.144 | 72 | CP-SAT | 7/10 | 0.0 |
| Jobset04 | Layout2 | ga | 10 | 59.0 | 64.4 | 4.6952 | 8.211 | 56 | Jia-IVNDGA | 0/10 | 5.36 |
| Jobset04 | Layout2 | lns | 10 | 59.0 | 60.7 | 1.567 | 7.292 | 56 | Jia-IVNDGA | 0/10 | 5.36 |
| Jobset04 | Layout2 | tj_lns | 10 | 59.0 | 60.1 | 0.8756 | 7.447 | 56 | Jia-IVNDGA | 0/10 | 5.36 |
| Jobset04 | Layout3 | ga | 10 | 62.0 | 67.5 | 3.4075 | 8.003 | 61 | Jia-IVNDGA | 0/10 | 1.64 |
| Jobset04 | Layout3 | lns | 10 | 62.0 | 64.9 | 2.4698 | 7.249 | 61 | Jia-IVNDGA | 0/10 | 1.64 |
| Jobset04 | Layout3 | tj_lns | 10 | 62.0 | 65.8 | 1.8135 | 7.283 | 61 | Jia-IVNDGA | 0/10 | 1.64 |
| Jobset04 | Layout4 | ga | 10 | 82.0 | 85.8 | 2.7809 | 7.887 | 80 | Jia-IVNDGA | 0/10 | 2.5 |
| Jobset04 | Layout4 | lns | 10 | 82.0 | 83.7 | 1.767 | 7.069 | 80 | Jia-IVNDGA | 0/10 | 2.5 |
| Jobset04 | Layout4 | tj_lns | 10 | 82.0 | 84.8 | 1.8738 | 7.635 | 80 | Jia-IVNDGA | 0/10 | 2.5 |
| Jobset05 | Layout1 | ga | 10 | 59.0 | 63.5 | 2.5927 | 6.324 | 59 | CP-SAT | 1/10 | 0.0 |
| Jobset05 | Layout1 | lns | 10 | 60.0 | 61.6 | 1.8974 | 5.681 | 59 | CP-SAT | 0/10 | 1.69 |
| Jobset05 | Layout1 | tj_lns | 10 | 59.0 | 60.9 | 0.9944 | 5.832 | 59 | CP-SAT | 1/10 | 0.0 |
| Jobset05 | Layout2 | ga | 10 | 49.0 | 52.3 | 2.0028 | 8.054 | 47 | Jia-IVNDGA | 0/10 | 4.26 |
| Jobset05 | Layout2 | lns | 10 | 49.0 | 50.9 | 1.4491 | 7.449 | 47 | Jia-IVNDGA | 0/10 | 4.26 |
| Jobset05 | Layout2 | tj_lns | 10 | 49.0 | 51.0 | 1.5635 | 5.791 | 47 | Jia-IVNDGA | 0/10 | 4.26 |
| Jobset05 | Layout3 | ga | 10 | 54.0 | 56.4 | 1.7764 | 6.658 | 52 | Jia-IVNDGA | 0/10 | 3.85 |
| Jobset05 | Layout3 | lns | 10 | 54.0 | 55.6 | 1.2649 | 5.687 | 52 | Jia-IVNDGA | 0/10 | 3.85 |
| Jobset05 | Layout3 | tj_lns | 10 | 54.0 | 55.3 | 1.2517 | 5.841 | 52 | Jia-IVNDGA | 0/10 | 3.85 |
| Jobset05 | Layout4 | ga | 10 | 66.0 | 70.9 | 3.4464 | 6.702 | 64 | Jia-IVNDGA | 0/10 | 3.12 |
| Jobset05 | Layout4 | lns | 10 | 66.0 | 69.1 | 1.5951 | 5.771 | 64 | Jia-IVNDGA | 0/10 | 3.12 |
| Jobset05 | Layout4 | tj_lns | 10 | 66.0 | 69.1 | 1.8529 | 5.755 | 64 | Jia-IVNDGA | 0/10 | 3.12 |
| Jobset07 | Layout1 | ga | 10 | 82.0 | 89.8 | 5.0288 | 8.439 | 81 | CP-SAT | 0/10 | 1.23 |
| Jobset07 | Layout1 | lns | 10 | 82.0 | 85.5 | 3.6286 | 7.352 | 81 | CP-SAT | 0/10 | 1.23 |
| Jobset07 | Layout1 | tj_lns | 10 | 81.0 | 84.7 | 2.4967 | 7.28 | 81 | CP-SAT | 1/10 | 0.0 |
| Jobset07 | Layout2 | ga | 10 | 65.0 | 69.3 | 2.6687 | 8.798 | 61 | Jia-IVNDGA | 0/10 | 6.56 |
| Jobset07 | Layout2 | lns | 10 | 65.0 | 68.2 | 2.3944 | 7.968 | 61 | Jia-IVNDGA | 0/10 | 6.56 |
| Jobset07 | Layout2 | tj_lns | 10 | 65.0 | 68.1 | 2.6854 | 7.995 | 61 | Jia-IVNDGA | 0/10 | 6.56 |
| Jobset07 | Layout3 | ga | 10 | 69.0 | 74.0 | 3.0912 | 8.724 | 66 | Jia-IVNDGA | 0/10 | 4.55 |
| Jobset07 | Layout3 | lns | 10 | 70.0 | 73.7 | 2.1108 | 8.302 | 66 | Jia-IVNDGA | 0/10 | 6.06 |
| Jobset07 | Layout3 | tj_lns | 10 | 70.0 | 73.7 | 1.9465 | 8.003 | 66 | Jia-IVNDGA | 0/10 | 6.06 |
| Jobset07 | Layout4 | ga | 10 | 97.0 | 104.0 | 4.0552 | 8.733 | 94 | Jia-IVNDGA | 0/10 | 3.19 |
| Jobset07 | Layout4 | lns | 10 | 97.0 | 99.7 | 0.9487 | 7.546 | 94 | Jia-IVNDGA | 0/10 | 3.19 |
| Jobset07 | Layout4 | tj_lns | 10 | 97.0 | 101.1 | 2.9231 | 7.979 | 94 | Jia-IVNDGA | 0/10 | 3.19 |
| Jobset08 | Layout1 | ga | 10 | 95.0 | 103.6 | 5.2957 | 8.721 | 91 | CP-SAT | 0/10 | 4.4 |
| Jobset08 | Layout1 | lns | 10 | 95.0 | 101.0 | 3.266 | 7.828 | 91 | CP-SAT | 0/10 | 4.4 |
| Jobset08 | Layout1 | tj_lns | 10 | 95.0 | 101.5 | 3.5355 | 7.909 | 91 | CP-SAT | 0/10 | 4.4 |
| Jobset08 | Layout2 | ga | 10 | 85.0 | 88.6 | 2.5906 | 9.427 | 80 | Jia-IVNDGA | 0/10 | 6.25 |
| Jobset08 | Layout2 | lns | 10 | 85.0 | 89.2 | 2.5734 | 8.667 | 80 | Jia-IVNDGA | 0/10 | 6.25 |
| Jobset08 | Layout2 | tj_lns | 10 | 85.0 | 88.7 | 2.406 | 8.873 | 80 | Jia-IVNDGA | 0/10 | 6.25 |
| Jobset08 | Layout3 | ga | 10 | 88.0 | 93.8 | 3.4897 | 9.465 | 84 | Jia-IVNDGA | 0/10 | 4.76 |
| Jobset08 | Layout3 | lns | 10 | 88.0 | 93.0 | 2.7889 | 8.701 | 84 | Jia-IVNDGA | 0/10 | 4.76 |
| Jobset08 | Layout3 | tj_lns | 10 | 90.0 | 94.4 | 2.8752 | 8.852 | 84 | Jia-IVNDGA | 0/10 | 7.14 |
| Jobset08 | Layout4 | ga | 10 | 107.0 | 113.1 | 3.604 | 9.697 | 101 | Jia-IVNDGA | 0/10 | 5.94 |
| Jobset08 | Layout4 | lns | 10 | 107.0 | 113.5 | 4.1966 | 8.756 | 101 | Jia-IVNDGA | 0/10 | 5.94 |
| Jobset08 | Layout4 | tj_lns | 10 | 107.0 | 113.6 | 4.6952 | 8.843 | 101 | Jia-IVNDGA | 0/10 | 5.94 |
| Jobset09 | Layout1 | ga | 10 | 82.0 | 85.7 | 2.406 | 7.827 | 82 | CP-SAT | 2/10 | 0.0 |
| Jobset09 | Layout1 | lns | 10 | 82.0 | 84.9 | 1.7288 | 6.959 | 82 | CP-SAT | 1/10 | 0.0 |
| Jobset09 | Layout1 | tj_lns | 10 | 82.0 | 84.1 | 1.4491 | 6.993 | 82 | CP-SAT | 1/10 | 0.0 |
| Jobset09 | Layout2 | ga | 10 | 73.0 | 75.4 | 2.1187 | 8.516 | 69 | Jia-IVNDGA | 0/10 | 5.8 |
| Jobset09 | Layout2 | lns | 10 | 71.0 | 73.6 | 1.5055 | 7.621 | 69 | Jia-IVNDGA | 0/10 | 2.9 |
| Jobset09 | Layout2 | tj_lns | 10 | 72.0 | 73.5 | 1.1785 | 7.486 | 69 | Jia-IVNDGA | 0/10 | 4.35 |
| Jobset09 | Layout3 | ga | 10 | 74.0 | 76.6 | 1.8379 | 8.07 | 73 | Jia-IVNDGA | 0/10 | 1.37 |
| Jobset09 | Layout3 | lns | 10 | 74.0 | 75.9 | 1.5239 | 7.391 | 73 | Jia-IVNDGA | 0/10 | 1.37 |
| Jobset09 | Layout3 | tj_lns | 10 | 75.0 | 76.7 | 1.767 | 7.045 | 73 | Jia-IVNDGA | 0/10 | 2.74 |
| Jobset09 | Layout4 | ga | 10 | 91.0 | 95.5 | 4.4284 | 7.87 | 87 | Jia-IVNDGA | 0/10 | 4.6 |
| Jobset09 | Layout4 | lns | 10 | 88.0 | 91.3 | 1.7029 | 7.28 | 87 | Jia-IVNDGA | 0/10 | 1.15 |
| Jobset09 | Layout4 | tj_lns | 10 | 88.0 | 91.5 | 1.7159 | 7.312 | 87 | Jia-IVNDGA | 0/10 | 1.15 |

## Side-by-side with Jia et al. (2025) Table 6 (IVNDGA)

Assumptions are consistent in the published descriptions (2 AGVs, 
depot start, no forced return, Kumar-flexibilized EX family), but Jia's 
raw input files were not obtained, so byte-level identity is not claimed.

| instance | jia | milp | our_best | our_mean | hit_rate |
| --- | --- | --- | --- | --- | --- |
| EX11 | 70 | 70 | 70.0 | 71.8 | 4/10 |
| EX12 | 56 | 56 | 57.0 | 59.7 | 0/10 |
| EX13 | 62 | 62 | 62.0 | 63.0 | 4/10 |
| EX14 | 78 | 78 | 78.0 | 79.2 | 4/10 |
| EX21 | 74 | None | 74.0 | 76.1 | 3/10 |
| EX22 | 61 | 61 | 63.0 | 64.7 | 0/10 |
| EX23 | 67 | None | 67.0 | 68.8 | 1/10 |
| EX24 | 84 | None | 84.0 | 87.3 | 1/10 |
| EX41 | 72 | None | 72.0 | 72.7 | 7/10 |
| EX42 | 56 | None | 59.0 | 60.1 | 0/10 |
| EX43 | 61 | None | 62.0 | 65.8 | 0/10 |
| EX44 | 80 | None | 82.0 | 84.8 | 0/10 |
| EX51 | 59 | 59 | 59.0 | 60.9 | 1/10 |
| EX52 | 47 | 47 | 49.0 | 51.0 | 0/10 |
| EX53 | 52 | 52 | 54.0 | 55.3 | 0/10 |
| EX54 | 64 | 64 | 66.0 | 69.1 | 0/10 |
| EX71 | 81 | None | 81.0 | 84.7 | 1/10 |
| EX72 | 61 | None | 65.0 | 68.1 | 0/10 |
| EX73 | 66 | None | 70.0 | 73.7 | 0/10 |
| EX74 | 94 | None | 97.0 | 101.1 | 0/10 |
| EX81 | 91 | None | 95.0 | 101.5 | 0/10 |
| EX82 | 80 | None | 85.0 | 88.7 | 0/10 |
| EX83 | 84 | None | 90.0 | 94.4 | 0/10 |
| EX84 | 101 | None | 107.0 | 113.6 | 0/10 |
| EX91 | 82 | None | 82.0 | 84.1 | 1/10 |
| EX92 | 69 | 69 | 72.0 | 73.5 | 0/10 |
| EX93 | 73 | None | 75.0 | 76.7 | 0/10 |
| EX94 | 87 | None | 88.0 | 91.5 | 0/10 |

