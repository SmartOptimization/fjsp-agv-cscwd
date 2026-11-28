# Mid-size FAST Brandimarte extensions (official v7)

120/120 feasible, n_errors=0. Methods ga, lns, tr_lns_dyn (V2), tr_lns. Five seeds, 110,000 evaluations, two AGVs.

| Inst | Ops | m | GA best/mean | LNS best/mean | V2 best/mean | TR-LNS best/mean |
| --- | --- | --- | --- | --- | --- | --- |
| Mk01 | 55 | 6 | 189/196.4 | 187/195.0 | 187/195.0 | 187/195.0 |
| Mk02 | 58 | 6 | 146/153.6 | 131/141.4 | 132/144.2 | 137/142.6 |
| Mk04 | 90 | 8 | 267/276.0 | 278/282.8 | 278/284.8 | 278/284.0 |
| Mk05 | 106 | 4 | 336/344.6 | 324/343.4 | 328/342.6 | 328/346.2 |
| Mk07 | 100 | 5 | 325/342.8 | 316/325.0 | 316/332.2 | 316/327.4 |
| Mk03 | 150 | 8 | 410/434.4 | 413/435.8 | 428/450.6 | 421/448.0 |
| Time (s) |  |   | 44.5 | 61.9 | 47.5 | 48.5 |
| ND (%) |  |   | 2.57 | 0.50 | 1.85 | 1.44 |

Unweighted mean ND: GA 2.57%, LNS 0.50%, V2 1.85%, TR-LNS 1.44%.

## Per-instance mean (std) and runtime
- Mk01: GA 196.4 (std 8.08, wall 25.4s); LNS 195.0 (std 6.78, wall 54.7s); V2 195.0 (std 6.78, wall 23.7s); TR-LNS 195.0 (std 6.78, wall 23.3s)
- Mk02: GA 153.6 (std 6.84, wall 24.9s); LNS 141.4 (std 9.45, wall 22.5s); V2 144.2 (std 7.79, wall 23.7s); TR-LNS 142.6 (std 5.08, wall 42.0s)
- Mk04: GA 276.0 (std 8.89, wall 41.8s); LNS 282.8 (std 3.35, wall 40.9s); V2 284.8 (std 6.87, wall 39.0s); TR-LNS 284.0 (std 4.85, wall 51.6s)
- Mk05: GA 344.6 (std 8.59, wall 49.4s); LNS 343.4 (std 13.78, wall 46.5s); V2 342.6 (std 10.43, wall 68.8s); TR-LNS 346.2 (std 16.95, wall 48.3s)
- Mk07: GA 342.8 (std 22.12, wall 48.0s); LNS 325.0 (std 8.22, wall 45.0s); V2 332.2 (std 9.68, wall 45.6s); TR-LNS 327.4 (std 11.70, wall 45.8s)
- Mk03: GA 434.4 (std 15.04, wall 77.6s); LNS 435.8 (std 19.72, wall 162.0s); V2 450.6 (std 19.81, wall 84.6s); TR-LNS 448.0 (std 19.66, wall 80.0s)

## Wilcoxon (one-sided, 6 instance means, alternative smaller)
- TR-LNS vs V2: 4/1/1, p=0.1875
- TR-LNS vs LNS: 0/1/5, p=1.0
- TR-LNS vs GA: 3/0/3, p=0.5
- LNS vs GA: 4/0/2, p=0.28125

On 30 TR-LNS runs: route_evals 40689/3299951 = 1.23%, 860 calls, 72 strict improves (8.37%), mean impr given success 3.89.
Longest LNS walls: Mk03 seed 5 293.8s, Mk03 seed 4 290.8s, Mk01 seed 3 100.9s, Mk01 seed 2 100.1s.
