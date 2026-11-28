# v6 summary of `results/fair_v6_screen/runs.csv`

rows=72 instances=8 methods=['tr_lns', 'tr_lns_dyn', 'tr_lns_joint']

| Instance | tr_lns | tr_lns_dyn | tr_lns_joint |
|---|---:|---:|---:|
| Jobset01/Layout1 (Jia 70) | 70/70.33 (6.1s) | 70/70.00 (6.0s) | 70/71.67 (6.0s) |
| Jobset05/Layout2 (Jia 47) | 47/48.33 (6.1s) | 48/49.00 (6.1s) | 48/49.33 (6.2s) |
| Jobset07/Layout3 (Jia 66) | 70/71.67 (8.5s) | 70/71.67 (8.2s) | 70/71.00 (8.5s) |
| Jobset08/Layout1 (Jia 91) | 97/99.00 (9.4s) | 97/98.67 (9.6s) | 96/97.67 (8.8s) |
| Jobset08/Layout2 (Jia 80) | 87/87.67 (9.0s) | 87/87.33 (8.9s) | 85/86.00 (8.9s) |
| Jobset08/Layout3 (Jia 84) | 92/93.00 (9.0s) | 92/92.67 (9.0s) | 89/91.00 (9.1s) |
| Jobset08/Layout4 (Jia 101) | 107/108.33 (8.9s) | 109/109.33 (8.9s) | 108/109.00 (8.8s) |
| Jobset09/Layout4 (Jia 87) | 91/92.33 (7.5s) | 87/90.33 (7.8s) | 91/92.33 (7.8s) |

Unweighted average of instance means (and bests):
- tr_lns: mean of means 83.833, mean of bests 82.625, Mean RPD 6.797%, Best RPD 5.183%
- tr_lns_dyn: mean of means 83.625, mean of bests 82.500, Mean RPD 6.604%, Best RPD 5.122%
- tr_lns_joint: mean of means 83.500, mean of bests 82.125, Mean RPD 6.516%, Best RPD 4.677%

Wilcoxon on per-instance means (first smaller):
- tr_lns_joint vs tr_lns: 4/1/3 (improve/tie/worse), p=0.2421875
- tr_lns_joint vs tr_lns_dyn: 5/0/3 (improve/tie/worse), p=0.4375
- tr_lns vs tr_lns_dyn: 2/1/5 (improve/tie/worse), p=0.71875
