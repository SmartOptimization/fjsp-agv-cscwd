# Merge policy: AutoDL official, local only fills missing keys

Written: 2026-11-30 (Asia/Shanghai), during local PID 183325 still running.

## Sources
- Official: `results/fair_v10_timebudget_autodl/` (runs.csv md5 `fee3936e79d35355bd6d0205abe581d5`, 1120 unique keys, 0 errors, 0 hit_cap, 1120 trajectories).
- Live local (read-only, not overwritten): `results/fair_v10_timebudget/` (different inode/md5; incomplete campaign).
- Analysis directory: `results/fair_v10_timebudget_merged/` (copy of AutoDL; not the live local directory).

## Policy
Unique key is (jobset, layout, method, seed). AutoDL is the official source for all 1120 keys.
Local rows are used only to fill a key AutoDL is missing. In this snapshot, only-local keys = 0, so the merged set equals AutoDL.
When the same key exists in both, AutoDL values are kept for paper tables.

## Snapshot counts
- AutoDL unique keys: 1120
- Local unique keys (this snapshot): 548
- Overlap: 548
- Only AutoDL: 572
- Only local: 0
- Overlap rows with any disagreement in ['best', 'evals', 'wall_s', 'hit_cap', 'n_errors', 'feasible', 'n_incumbent']: 248
- Disagreements by field: {'evals': 248, 'wall_s': 242, 'best': 13, 'n_incumbent': 13}
- Disagreements in `best` (makespan): 13
- Local runs with wall_s > 61 s: 62; wall_s > 90 s: 40

Most disagreements are evals and wall_s (different machines / throughput).
A minority of local runs substantially overshot the 60 s budget (some >140 s) and naturally differ.

## Best-value disagreements (local vs AutoDL; AutoDL kept)

| jobset | layout | method | seed | local best | AutoDL best | local wall_s | AutoDL wall_s | local evals | AutoDL evals |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Jobset04 | Layout3 | ga | 42 | 68.0 | 67.0 | 278.763 | 60.0002 | 256687 | 627335 |
| Jobset04 | Layout3 | tr_lns | 1 | 66.0 | 63.0 | 141.2721 | 60.2456 | 190268 | 690508 |
| Jobset04 | Layout3 | tr_lns | 2 | 66.0 | 61.0 | 141.1416 | 60.2655 | 184613 | 695778 |
| Jobset04 | Layout3 | tr_lns_dyn | 3 | 68.0 | 62.0 | 162.7141 | 60.2336 | 29078 | 714904 |
| Jobset04 | Layout3 | tr_lns_dyn | 4 | 67.0 | 62.0 | 162.8461 | 60.2638 | 29472 | 725860 |
| Jobset04 | Layout4 | ga | 9 | 86.0 | 87.0 | 60.0005 | 60.0002 | 705602 | 670737 |
| Jobset05 | Layout1 | lns | 2 | 60.0 | 59.0 | 60.396 | 60.2624 | 758819 | 942359 |
| Jobset05 | Layout1 | lns | 5 | 60.0 | 61.0 | 60.2048 | 60.2708 | 990142 | 955787 |
| Jobset05 | Layout1 | lns | 7 | 61.0 | 59.0 | 218.5124 | 60.2305 | 57094 | 954372 |
| Jobset05 | Layout1 | lns | 8 | 61.0 | 59.0 | 218.5538 | 60.2317 | 54118 | 955176 |
| Jobset05 | Layout1 | tr_lns | 7 | 60.0 | 59.0 | 60.1622 | 60.1448 | 840714 | 903352 |
| Jobset05 | Layout2 | lns | 2 | 48.0 | 47.0 | 85.9796 | 60.2888 | 696371 | 952830 |
| Jobset05 | Layout2 | lns | 7 | 50.0 | 49.0 | 148.3147 | 60.3288 | 691980 | 946490 |

13 best disagreements. AutoDL is kept in every case. No only-local key was merged in.
