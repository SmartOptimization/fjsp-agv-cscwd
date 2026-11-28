# Same-wall-time comparison (v7)

T = official TR-LNS mean wall on the 28 EX evaluation-budget set = 7.532256 s.
Rows: 840, feasible 840, n_errors=0. Resumed 10 missing Jobset09 Layout4 TR-LNS seeds at 02:55–02:56 CST (the first 830 rows were left unchanged).
This study is labelled separately from the official 110,000-evaluation tables.

| Method | Best RPD | Mean RPD | Hits | L1 hits | Wall mean (s) | Wall min--max | Evals mean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LNS | 1.86% | 4.48% | 56/280 | 21/70 (6/7) | 7.851 | 7.722--8.206 | 116066 |
| V2 | 1.85% | 4.48% | 54/280 | 24/70 (5/7) | 7.743 | 7.654--7.990 | 113822 |
| TR-LNS | 1.67% | 4.36% | 59/280 | 24/70 (5/7) | 7.740 | 7.654--8.073 | 113711 |

## Wilcoxon (one-sided, 28 instance means, alternative smaller)
- TR-LNS vs LNS: 15/1/12, p=0.2767
- TR-LNS vs V2: 17/4/7, p=0.04236

## Jobset-grouped Wilcoxon
- TR-LNS vs LNS: 3/0/4, p=0.3516
- TR-LNS vs V2: 4/0/3, p=0.2266
