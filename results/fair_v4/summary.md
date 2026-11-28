# Fair v4 official summary (TR-LNS)

Proposed CSV: `results/fair_v4/runs.csv` — 560/560, finished 2026-11-28 09:11:43 CST Asia/Shanghai, all feasible, n_errors=0 (methods `tr_lns_dyn` / `tr_lns`).
V1 reused: `results/fair_p0/runs.csv` method `tj_lns` (do not overwrite).
V3 new: `results/fair_p1_ablation/runs.csv` method `tr_lns_route_pos`, 280/280, finished 2026-11-28 09:40:10 CST.
GA/LNS new: `results/fair_v4_baselines/runs.csv`, 560/560, finished 2026-11-28 10:50:28 CST.
v3 archives (`fair_p1/`, `fair_p1_baselines/`) were not overwritten and are not the v4 official numbers.

# Fair v4 summary (TR-LNS)

Proposed method: `tr_lns` (dynamic earliest-delivery AGV + job-level route, two-layer (S,M) search).

- V1: Best/Mean RPD 2.6272%/6.3599% (0/10/18); EX72=60: 2.6907%/6.4264%; L1 6/7, 17/70; wall 6.95s (L1 6.81s); Jia hits 27/280
- V2: Best/Mean RPD 1.6750%/4.2329% (0/16/12); EX72=60: 1.7384%/4.2979%; L1 6/7, 20/70; wall 9.67s (L1 7.51s); Jia hits 60/280
- V3: Best/Mean RPD 2.3072%/6.1433% (0/11/17); EX72=60: 2.3706%/6.2094%; L1 5/7, 20/70; wall 10.29s (L1 7.44s); Jia hits 36/280
- V4: Best/Mean RPD 1.5059%/4.1997% (0/17/11); EX72=60: 1.5684%/4.2646%; L1 6/7, 23/70; wall 12.37s (L1 9.83s); Jia hits 60/280
- ga: Best/Mean RPD 2.1071%/7.1191% (0/15/13); EX72=60: 2.1686%/7.1839%; L1 6/7, 10/70; wall 11.50s (L1 11.42s); Jia hits 25/280
- lns: Best/Mean RPD 1.8670%/4.5871% (0/16/12); EX72=60: 1.9304%/4.6524%; L1 6/7, 18/70; wall 11.39s (L1 7.48s); Jia hits 49/280

V4 vs V1 mean better/tie/worse (28, 0, 0), p=1.883884785859788e-06
V4 vs V1 best better/tie/worse (14, 12, 2), p=0.003231801322599742
V4 vs V2 mean better/tie/worse (13, 2, 13), p=0.49492393559159964
V4 vs V2 best better/tie/worse (4, 22, 2), p=0.3749025363650168
V4 vs LNS mean better/tie/worse (17, 5, 6), p=0.0016602213199107528
V4 vs LNS best better/tie/worse (5, 23, 0), p=0.019216965118390855
J08 V4 bests {'Layout1': 97.0, 'Layout2': 85.0, 'Layout3': 86.0, 'Layout4': 106.0}; V1 L1 95.0
Layout1 best RPD V1 0.6279 V4 0.9419
