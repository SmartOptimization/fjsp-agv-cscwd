# Official v7 2x2 ablation (110,000 evals, seeds {1-9,42})

Computed 2026-11-29 00:24 CST Asia/Shanghai.
Ablation 560/560, all feasible, n_errors=0, elapsed 2463.6 s (`results/fair_v7_ablation/`).
V2/V4 from `results/fair_v7/`.

v7 V1 is the same LNS v3 shell with position assignment and no job-route operator (`tr_lns_pos`), not a reuse of the historical fair_p0 `tj_lns` CSV.

Method | Assignment | Route | Best RPD | Mean RPD | Hits | Layout1 | vs Jia | mean wall
---|---|---|---|---|---|---|---|---
V1 | position | no | 2.81% | 6.84% | 18/280 | 9/70 | 0/9/19 | 10.18 s
V2 | earliest-delivery | no | 1.94% | 4.54% | 51/280 | 23/70 | 0/14/14 | 7.66 s
V3 | position | yes | 2.69% | 6.54% | 28/280 | 16/70 | 0/10/18 | 7.41 s
V4 TR-LNS | earliest-delivery | yes | 1.83% | 4.48% | 49/280 | 22/70 | 0/13/15 | 7.53 s

Wilcoxon one-sided on 28 instance means (TR-LNS vs other):
- vs V1: 28/0/0, p=1.87e-06
- vs V2: 15/2/11, p=0.105 (n.s.)
- vs V3: 28/0/0, p=1.88e-06
- vs conventional LNS: 14/1/13, p=0.308 (n.s.)

v6/v4 comparison (different code; V1 was historical `tj_lns`): V1 2.63/6.36, V3 2.31/6.14.
