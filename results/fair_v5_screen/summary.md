# Layout1 route-operator screen (fair_v5_screen)

Protocol: 7 Layout1 EX instances, seeds {1,2,42}, 110,000 evaluations,
same earliest-delivery decoder, workers 2. Finished 2026-11-28 14:25 CST
Asia/Shanghai, 84/84 feasible, 0 errors, elapsed 295.3 s.
This is a cheap screen, not a replacement for the official 28×10 v4 tables.

| Jobset | v4 TR-LNS | bottleneck | adaptive | combo |
|--------|-----------|------------|----------|-------|
| Jobset01 | 70/70.7 | 70/70.7 | 70/71.3 | 70/70.7 |
| Jobset02 | 74/76.3 | 74/76.3 | 78/78.3 | 74/76.7 |
| Jobset04 | 72/72.3 | 72/72.7 | 72/72.7 | 72/73.0 |
| Jobset05 | 59/60.3 | 59/60.3 | 59/60.3 | 59/60.3 |
| Jobset07 | 82/82.0 | 82/82.0 | 82/82.0 | 82/82.0 |
| Jobset08 | 97/97.3 | 98/99.0 | 96/97.0 | 97/98.3 |
| Jobset09 | 82/84.0 | 83/83.7 | 82/83.0 | 83/84.0 |

Unweighted average of 7 instance means: v4 enum p=0.30 77.57, bottleneck select 77.81, stagnation trigger 77.81, score-mix+bottleneck+adapt 77.86.
Wilcoxon on 7 means, alternative first smaller:
- v4 vs bottleneck: 2/4/1, p=0.25
- v4 vs adaptive: 3/2/2, p=0.3125
- v4 vs combo: 3/4/0, p=0.125

Decision: no variant is stably better than v4 on this screen (v4 has the
lowest mean of means; v4 vs combo is 3/4/0). Official method remains
verified v4 TR-LNS (enum, uniform critical job, fixed p=0.30). The 28 EX
tables are not rerun.
