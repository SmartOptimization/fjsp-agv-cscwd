# fair_p1_ablation (V3: position decoder + job-route)

Suite: `ablation_v3` via `scripts/fjsp_agv_fair_v4.py`
Started: 2026-11-28 09:14:04 CST Asia/Shanghai
Finished: 2026-11-28 09:40:10 CST Asia/Shanghai
Elapsed: 1443.6 s
Workers: 2, budget: 110000, seeds: {1–9, 42}

CSV: `results/fair_p1_ablation/runs.csv`
Method: `tr_lns_route_pos` — 280/280 cells, every instance 10 seeds, all `feasible=1`, `n_errors=0`.

This is the 2×2 cell “job-route only” (no dynamic AGV). It does not overwrite `results/fair_p0/`.

## vs Jia (IVNDGA Table 6)

- Best RPD 2.3072% (2.31%), Mean RPD 6.1433% (6.14%)
- With EX72=60: Best 2.3706%, Mean 6.2094%
- better/tie/worse vs Jia: 0/11/17
- Hits vs Jia: 36/280
- Layout1 hits (CP-SAT): 20/70
- J08-L1 best: 95
- Mean wall: 10.29 s
- Layout Best/Mean RPD: L1 1.11/4.44, L2 4.55/8.36, L3 1.81/5.95, L4 1.76/5.83

## 2×2 context (Jia refs; proposed and V2 from `results/fair_v4/`, V1 from `fair_p0`)

| Variant | Dynamic | Job-route | Best RPD | Mean RPD | Time | L1 hits | vs Jia |
| V1 `tj_lns` | no | no | 2.63% | 6.36% | 6.95 s | 17/70 | 0/10/18 |
| V2 `tr_lns_dyn` | yes | no | 1.68% | 4.23% | 9.67 s | 20/70 | 0/16/12 |
| V3 `tr_lns_route_pos` | no | yes | 2.31% | 6.14% | 10.29 s | 20/70 | 0/11/17 |
| V4 `tr_lns` | yes | yes | 1.51% | 4.20% | 12.37 s | 23/70 | 0/17/11 |

V3 vs V1: best 5/22/1 (regression: Jobset05+Layout1 61 vs 59); mean 17/1/10. Layout1 Mean RPD is worse than V1 (4.44% vs 4.04%).

Most of the mean-RPD gain from V1 to V4 is already present in V2 (dynamic only). Job-route alone is a modest Best-RPD improvement and a mixed mean effect.

Do not treat these as complete official v4 tables until GA/LNS baselines in `results/fair_v4_baselines/` finish.
