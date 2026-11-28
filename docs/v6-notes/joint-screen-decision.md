# v6 joint-neighbourhood screen and official-method decision

**Stamp:** 2026-11-28 21:36 CST Asia/Shanghai  
**CSV:** `results/fair_v6_screen/runs.csv` (72/72 feasible, `n_errors=0`, elapsed 289.8 s)  
**Protocol:** 110,000 evaluations, workers ≤ 2, seeds {11, 17, 23} (independent of official {1–9, 42}).  
**Set:** eight mixed cells — Jobset08 all four layouts, plus EX11, EX52, EX73, EX94. Methods: V2 `tr_lns_dyn`, official TR-LNS `tr_lns`, joint `tr_lns_joint` (`use_job_route_seq=True`, otherwise v4 defaults).

## Headlines (best/mean over 3 seeds)

| Instance | Jia | V2 | TR-LNS | Joint |
|---|---:|---:|---:|---:|
| EX11 | 70 | 70/70.00 | 70/70.33 | 70/71.67 |
| EX52 | 47 | 48/49.00 | 47/48.33 | 48/49.33 |
| EX73 | 66 | 70/71.67 | 70/71.67 | 70/71.00 |
| EX81 | 91 | 97/98.67 | 97/99.00 | 96/97.67 |
| EX82 | 80 | 87/87.33 | 87/87.67 | 85/86.00 |
| EX83 | 84 | 92/92.67 | 92/93.00 | 89/91.00 |
| EX84 | 101 | 109/109.33 | 107/108.33 | 108/109.00 |
| EX94 | 87 | 87/90.33 | 91/92.33 | 91/92.33 |

Unweighted mean of 8 instance means: joint 83.50, V2 83.63, TR-LNS 83.83. Mean RPD vs Jia: joint 6.52%, V2 6.60%, TR-LNS 6.80%. Wilcoxon on instance means: joint vs TR-LNS 4/1/3, p=0.242; joint vs V2 5/0/3, p=0.438. Neither test is significant.

Joint improves three Jobset08 cells (L1–L3) and slightly improves EX73, but regresses on EX11 (a 74 on seed 11; V2 hit 70 on all three seeds), EX52, and EX84, and ties TR-LNS while trailing V2 on EX94 (V2 hit the Jia value 87). Mean route-operator cost is higher for joint (6,352 vs 2,204 evaluations per run) with a higher strict-improve rate (3.61% vs 0.97%), but that does not yield a stable quality advantage across the mixed set.

## Decision

**Do not promote `tr_lns_joint`.** The promotion rule required a stable improvement over both V2 and current TR-LNS under the same evaluation budget. That bar is not met. Official method remains verified v4/v5 `tr_lns`. The 28 EX and six mid-size official tables are **not** rerun. The joint flag stays default-off so official `tr_lns` remains bit-compatible. The screen is reported honestly in the notes (and, space permitting, briefly in the paper) and is not cherry-picked to only the Jobset08 cells where joint helped.
