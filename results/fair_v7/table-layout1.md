# Layout1 per-instance results (official v7, 110,000 evaluations, 10 seeds)

This table was removed from the 6-page letter to free space; the paper reports the Layout1 hit totals in the text.
Reference is the CP-SAT optimum under the model of the paper. Hits count seeds matching the reference.
GA is reused from `results/fair_v4_baselines/` (see `results/v7_diag/ga-reuse-witness.json`).

| Inst | Ref | GA Best | GA Mean | GA Hits | LNS Best | LNS Mean | LNS Hits | TR-LNS Best | TR-LNS Mean | TR-LNS Hits | TR-LNS Wall (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| J1 | 70 | 70 | 73.50 | 1/10 | 70 | 70.40 | 6/10 | 70 | 70.80 | 5/10 | 6.15 |
| J2 | 74 | 74 | 77.20 | 3/10 | 74 | 76.70 | 3/10 | 74 | 75.80 | 3/10 | 6.64 |
| J4 | 72 | 72 | 75.40 | 2/10 | 72 | 72.80 | 6/10 | 72 | 72.30 | 7/10 | 7.38 |
| J5 | 59 | 59 | 61.50 | 2/10 | 59 | 61.20 | 1/10 | 59 | 60.20 | 4/10 | 6.13 |
| J7 | 81 | 81 | 86.00 | 1/10 | 81 | 82.20 | 1/10 | 82 | 82.70 | 0/10 | 8.67 |
| J8 | 91 | 98 | 102.30 | 0/10 | 95 | 99.90 | 0/10 | 97 | 99.60 | 0/10 | 8.78 |
| J9 | 82 | 82 | 84.90 | 1/10 | 82 | 83.30 | 4/10 | 82 | 83.40 | 3/10 | 7.20 |

Optima reached: GA 6/7, LNS 6/7, TR-LNS 5/7.
Hits out of 70: GA 10/70, LNS 21/70, TR-LNS 22/70.
TR-LNS mean wall on Layout1: 7.28 s.
GA mean wall on Layout1: 11.42 s.
LNS mean wall on Layout1: 7.40 s.
