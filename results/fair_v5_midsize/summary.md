# FAST Brandimarte mid-size comparison (fair_v5_midsize)

Protocol: original FAST processing files paired with the matching-m travel
matrices; 2 homogeneous AGVs (documented assumption; the FAST job-file header
stores average flexibility, not the vehicle count); jobs and AGVs start at the
LU depot; Cmax is the last operation finish, with no forced return to the depot;
110,000 decoder-evaluation budget (runs used 109,996–110,000); seeds {1,2,3,4,5};
same earliest-delivery decoder; two concurrent processes on the same Linux KVM
host as the 28 EX experiments. This is an intra-method comparison, not a
numerical comparison with unread Homayouni or Meng tables. Mk08–Mk10
(225–240 operations) were reserved and were not run.
Finished 2026-11-28 14:18 CST Asia/Shanghai, 120/120 feasible, 0 errors,
elapsed 3101.4 s.

| Instance | Ops | M | GA best/mean (s) | LNS best/mean (s) | V2 best/mean (s) | V4 TR-LNS best/mean (s) |
|----------|-----|---|------------------|-------------------|------------------|-------------------------|
| Mk01 | 55 | 6 | 189/196.4 (25.5) | 190/198.4 (24.1) | 190/198.4 (24.3) | 189/196.4 (24.1) |
| Mk02 | 58 | 6 | 146/153.6 (25.7) | 141/143.6 (24.6) | 139/144.8 (24.9) | 138/147.2 (27.7) |
| Mk04 | 90 | 8 | 267/276.0 (48.9) | 278/280.8 (47.0) | 278/280.8 (45.7) | 278/280.2 (45.0) |
| Mk05 | 106 | 4 | 336/344.6 (56.3) | 334/348.0 (55.1) | 334/346.0 (55.0) | 338/348.8 (55.1) |
| Mk07 | 100 | 5 | 325/342.8 (57.3) | 313/329.6 (48.9) | 319/335.0 (55.1) | 314/333.4 (56.6) |
| Mk03 | 150 | 8 | 410/434.4 (99.9) | 421/437.0 (102.5) | 432/441.6 (100.3) | 430/449.4 (110.1) |

Unweighted average of the six instance bests / means / walls:
- GA: best 278.83, mean 291.30, wall 52.26 s
- LNS: best 279.50, mean 289.57, wall 50.36 s
- V2: best 282.00, mean 291.10, wall 50.87 s
- V4: best 281.17, mean 292.57, wall 53.08 s

Wilcoxon signed-rank (one-sided, alternative that the first method is smaller)
on the 6 per-instance means:
- V4 vs V2: better/tie/worse 3/0/3, p=0.8438
- V4 vs LNS: better/tie/worse 2/0/4, p=0.9219
- V4 vs GA: better/tie/worse 2/1/3, p=0.5625
- LNS vs V2: better/tie/worse 3/2/1, p=0.1875
- GA vs LNS: better/tie/worse 4/0/2, p=0.5781

V4 vs V2 per-instance means (negative delta means V4 is better):
- Mk01: V4 196.4 vs V2 198.4 (delta -2.0)
- Mk02: V4 147.2 vs V2 144.8 (delta +2.4)
- Mk04: V4 280.2 vs V2 280.8 (delta -0.6)
- Mk05: V4 348.8 vs V2 346.0 (delta +2.8)
- Mk07: V4 333.4 vs V2 335.0 (delta -1.6)
- Mk03: V4 449.4 vs V2 441.6 (delta +7.8)

V4 route-operator statistics (mean over 30 runs):
- calls 30.4, evaluation share 1.29%,
- strict-improvement rate 6.0%,
- mean summed improvement over successful calls 11.03,
- multi-operation improvements per run 1.43.
Verified escapes from a single-operation local optimum were not counted
(off-budget verification was not enabled; n_escape_checked=0).

Conclusion: on these six FAST Brandimarte extensions, job-level route
reconstruction does not show a clearer advantage than on the 28 EX set.
V4 vs V2 means are mixed 3/0/3; V4 has the highest (worst) unweighted mean
of instance means (292.57 vs 291.10 for V2 and 289.57 for conventional LNS).
No method is uniformly best. The official algorithm therefore remains the
verified v4 TR-LNS operator unless a later same-budget screen of route-flag
variants is stably better and is confirmed on all 28 EX instances.
