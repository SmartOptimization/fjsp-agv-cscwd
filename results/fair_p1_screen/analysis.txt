# P1 algorithm-variant screen (3 seeds, 110,000 evaluations)

Written: 2026-11-27 22:53 CST (Asia/Shanghai).
Raw files: `results/fair_p1_screen/runs.csv`, `run.log` (336/336 rows, `finished in 1378.5s`).
Do not overwrite this directory.

## Protocol

- Budget: 110,000 decoder evaluations.
- Seeds: {1, 2, 42} (three seeds; **not** comparable as Best RPD against the official 10-seed v2 table).
- Instances: all 28 EX (Jobset 01/02/04/05/07/08/09 × Layout 1–4).
- Every row: `feasible=1`, `n_errors=0`, evaluations in {109997,…,110000} (a few runs end one to three evaluations short of the cap, as in earlier LNS v3 accounting).
- Methods:
  - `tj_lns_dyn`: official LNS v3 shell with Jia-style dynamic AGV assignment in the decoder (`agv_mode=dynamic`).
  - `tj_lns_route`: official LNS v3 shell plus job-level machine-route neighbourhood (`use_job_route=True`, probability 0.30).
  - `tj_lns_dyn_route`: both of the above.
  - `tj_lns_op`: **different shell** (`fair_search` joint LNS) with operation-bound AGV genes. Not an official-stack increment.

Official v2 TJ-LNS, GA, conventional LNS, and Layout1 ablations remain in `results/fair_p0/` (10 seeds, budget 110,000; filter `budget==110000`; the CSV also has 6 leftover 40k smoke rows).

References:

- **Jia**: Jia et al. 2025, *Mathematics* 13:3883, Table 6, IVNDGA column (published heuristic figures, not certificates).
- **Jia+EX72=60**: same set with EX72 (Jobset07+Layout2) changed from 61 to 60, the Meng 2025 GitHub solution replayed as feasible on our files. 60 is a published feasible record, not a proven optimum in this ledger.

RPD = (Cmax − Cref) / Cref × 100%, averaged over the 28 instances (Best uses the best of the seeds in the row; Mean uses the seed-wise mean).

## Headline RPD (3-seed variants vs Jia)

| Method | Best RPD | Mean RPD | better / tie / worse vs Jia (Best) | Layout1 optima (instances / runs) |
| --- | ---: | ---: | --- | --- |
| tj_lns_dyn | 3.5429% | 5.3660% | 0 / 7 / 21 | 4/7, 5/21 |
| tj_lns_route | 3.4386% | 5.9699% | 0 / 8 / 20 | 4/7, 5/21 |
| tj_lns_dyn_route | 3.2106% | 4.9692% | 0 / 6 / 22 | 4/7, 7/21 |
| tj_lns_op | 5.9432% | 8.1730% | 0 / 0 / 28 | 0/7, 0/21 |

With EX72=60, each Best/Mean RPD rises by about 0.06 points (e.g. dyn_route 3.2730% / 5.0329%). Still 0/6/22 against the updated refs, because none of the 3-seed runs beat or tied the new EX72 record of 60 (best dyn_route EX72 was 64).

## Fair comparison: same three seeds against official v2 TJ-LNS

Official TJ-LNS restricted to seeds {1, 2, 42} (from `results/fair_p0/runs.csv`):

| Method | Best RPD vs Jia | Mean RPD vs Jia | better/tie/worse (Best vs Jia) | Layout1 |
| --- | ---: | ---: | --- | --- |
| official tj_lns (3 seeds) | 4.1827% | 6.4319% | 0 / 6 / 22 | 4/7, 4/21 |
| official tj_lns (10 seeds, context only) | 2.6272% | 6.3599% | 0 / 10 / 18 | 6/7, 17/70 |

Paired against official v2 TJ-LNS on the same 84 (instance, seed) cells:

| Method | run-level better / tie / worse | instance-best better / equal / worse | instance-mean better / equal / worse | mean(official_best − new_best) | mean(official_mean − new_mean) |
| --- | --- | --- | --- | ---: | ---: |
| tj_lns_dyn | 40 / 18 / 26 | 12 / 11 / 5 | 16 / 5 / 7 | 0.429 | 0.798 |
| tj_lns_route | 23 / 49 / 12 | 11 / 14 / 3 | 15 / 8 / 5 | 0.571 | 0.381 |
| tj_lns_dyn_route | 44 / 19 / 21 | 12 / 10 / 6 | 20 / 3 / 5 | 0.714 | 1.095 |
| tj_lns_op | 16 / 17 / 51 | 5 / 4 / 19 | 6 / 3 / 19 | −1.250 | −1.095 |

Positive differences mean the new method is better (lower makespan).

### Layout Mean RPD vs Jia (3-seed)

| Layout | official tj_lns | dyn | route | dyn_route |
| --- | ---: | ---: | ---: | ---: |
| Layout1 | 4.3028% | 4.0135% | 4.4322% | **3.5237%** |
| Layout2 | 8.4647% | **6.5509%** | 8.6643% | 6.7528% |
| Layout3 | 7.0536% | 5.5432% | 5.8325% | **4.6812%** |
| Layout4 | 5.9064% | 5.3562% | 4.9506% | **4.9190%** |

Layout2 remains the weakest layout, but dynamic AGV assignment cuts the 3-seed Layout2 mean RPD from 8.46% to about 6.55–6.75%.

Largest 3-seed mean improvements for `tj_lns_dyn_route` versus official: Jobset08+Layout3 (97.67 → 90.33), Jobset08+Layout4 (114.33 → 108.33), Jobset04+Layout3 (66.67 → 63.67). Notable worsenings: Jobset05+Layout1 (60.33 → 62.00, and the 3-seed official hit of 59 is missed by all three v3 variants on these seeds), Jobset01+Layout4 (78.67 → 80.00).

Layout1 3-seed detail (reference = our CP-SAT / published 70, 74, 72, 59, 81, 91, 82):

- Jobset05=59: official 1/3; dyn, route, and dyn_route all miss (best 61).
- Jobset07=81: official 3-seed also misses (best 83); variants 82–85, no hit. The official 10-seed file has one hit of 81 (not in {1,2,42}).
- Jobset08=91: no method hits; official 3-seed best 95, dyn 100, route 95, dyn_route 96.
- Jobset01=70: dyn_route hits 3/3 (mean 70.00) vs official 1/3 (mean 72.67).
- Jobset09=82: dyn, route, and dyn_route each hit 1/3; official 3-seed misses (best 83), official 10-seed hits 1/10.

## Interpretation

1. **Operation-bound AGV encoding (`tj_lns_op`) is not a candidate for the official method.** It is worse on every instance Best versus Jia (0/28 ties), worse on 19/28 instance means versus official TJ-LNS, and records no Layout1 optimum on these seeds. Caveat: it used the `fair_search` shell, not LNS v3, so the comparison also confounds the search framework. Even so, there is no evidence here that binding AGV genes to operation IDs helps.

2. **Dynamic AGV assignment and job-level route reconstruction both look promising on 3-seed means**, especially `tj_lns_dyn_route`. They do **not** yet justify quoting a Best RPD against the 10-seed official 2.63%, because three seeds understate extreme bests (official 3-seed Best RPD is already 4.18%).

3. The same 3-seed window shows a real cost: Jobset05=59 is missed, and Jobset08 Layout1 is not improved (and is slightly worse for dyn). A 10-seed confirmation is required before changing the official method.

4. A 10-seed official confirmation of `tj_lns_dyn` and `tj_lns_dyn_route` is written to a new directory `results/fair_p1/` (not overwriting this screen or `fair_p0`).
