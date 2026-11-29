# v9 diagnosis reanalysis

## Diagnosis reanalysis
- joined 461 diagnosis rows to snap chromosomes (order-preserving replay of iter_snaps)
- snap files: 375 (TR-LNS 193, V2 182) out of 560 official seeds; missing often when leftover=0 (final snap was inside `if left > 0` in v7/v8)
- all snap records (before per-file dedup of identical (S,M,cmax) when final equals an incumbent): counted separately below
- all 461 diagnosed snaps (per-file unique (S,M,cmax); mixed TR-LNS+V2): n=461, single-op local optima 455/461 (98.7%), escapes 6/455 (1.32%), mean improve 1.0
  at known best (Jia, EX72=60): 62; residual 399; residual local-opt escapes 6/393 (1.53%)
- official TR-LNS: n=239, single-op local optima 235/239 (98.3%), escapes 2/235 (0.85%), mean improve 1.0
  at known best (Jia, EX72=60): 32; residual 207; residual local-opt escapes 2/203 (0.99%)
- V2 (ED, NR): n=222, single-op local optima 220/222 (99.1%), escapes 4/220 (1.82%), mean improve 1.0
  at known best (Jia, EX72=60): 30; residual 192; residual local-opt escapes 4/190 (2.11%)
- unique (jobset, layout, S, M) among 461 — layouts not merged: n=420, single-op local optima 414/420 (98.6%), escapes 5/414 (1.21%), mean improve 1.0
  at known best (Jia, EX72=60): 56; residual 364; residual local-opt escapes 5/358 (1.40%)
- unique official TR-LNS: n=239, single-op local optima 235/239 (98.3%), escapes 2/235 (0.85%), mean improve 1.0
  at known best (Jia, EX72=60): 32; residual 207; residual local-opt escapes 2/203 (0.99%)
- unique V2: n=222, single-op local optima 220/222 (99.1%), escapes 4/220 (1.82%), mean improve 1.0
  at known best (Jia, EX72=60): 30; residual 192; residual local-opt escapes 4/190 (2.11%)
- unique (instance,S,M) in TR-LNS snaps: 239; in V2: 222; in both methods: 41

### Per-instance sample counts (461 rows, then unique)
- Jobset01 Layout1: 16 snaps (TR-LNS 8 from 8 seeds, V2 8 from 6 seeds); unique chroms 12
- Jobset01 Layout2: 14 snaps (TR-LNS 6 from 6 seeds, V2 8 from 7 seeds); unique chroms 14
- Jobset01 Layout3: 10 snaps (TR-LNS 4 from 2 seeds, V2 6 from 4 seeds); unique chroms 10
- Jobset01 Layout4: 12 snaps (TR-LNS 8 from 6 seeds, V2 4 from 4 seeds); unique chroms 11
- Jobset02 Layout1: 18 snaps (TR-LNS 10 from 8 seeds, V2 8 from 7 seeds); unique chroms 16
- Jobset02 Layout2: 13 snaps (TR-LNS 9 from 7 seeds, V2 4 from 4 seeds); unique chroms 12
- Jobset02 Layout3: 17 snaps (TR-LNS 9 from 8 seeds, V2 8 from 6 seeds); unique chroms 15
- Jobset02 Layout4: 13 snaps (TR-LNS 7 from 6 seeds, V2 6 from 6 seeds); unique chroms 10
- Jobset04 Layout1: 17 snaps (TR-LNS 9 from 7 seeds, V2 8 from 7 seeds); unique chroms 16
- Jobset04 Layout2: 21 snaps (TR-LNS 12 from 10 seeds, V2 9 from 7 seeds); unique chroms 20
- Jobset04 Layout3: 18 snaps (TR-LNS 10 from 8 seeds, V2 8 from 8 seeds); unique chroms 16
- Jobset04 Layout4: 23 snaps (TR-LNS 12 from 8 seeds, V2 11 from 7 seeds); unique chroms 22
- Jobset05 Layout1: 20 snaps (TR-LNS 10 from 6 seeds, V2 10 from 7 seeds); unique chroms 17
- Jobset05 Layout2: 12 snaps (TR-LNS 6 from 5 seeds, V2 6 from 5 seeds); unique chroms 12
- Jobset05 Layout3: 14 snaps (TR-LNS 7 from 6 seeds, V2 7 from 7 seeds); unique chroms 13
- Jobset05 Layout4: 14 snaps (TR-LNS 8 from 7 seeds, V2 6 from 5 seeds); unique chroms 13
- Jobset07 Layout1: 8 snaps (TR-LNS 6 from 6 seeds, V2 2 from 2 seeds); unique chroms 8
- Jobset07 Layout2: 17 snaps (TR-LNS 8 from 7 seeds, V2 9 from 8 seeds); unique chroms 15
- Jobset07 Layout3: 14 snaps (TR-LNS 5 from 5 seeds, V2 9 from 9 seeds); unique chroms 11
- Jobset07 Layout4: 14 snaps (TR-LNS 6 from 5 seeds, V2 8 from 8 seeds); unique chroms 11
- Jobset08 Layout1: 18 snaps (TR-LNS 9 from 8 seeds, V2 9 from 7 seeds); unique chroms 16
- Jobset08 Layout2: 22 snaps (TR-LNS 15 from 10 seeds, V2 7 from 4 seeds); unique chroms 21
- Jobset08 Layout3: 16 snaps (TR-LNS 6 from 6 seeds, V2 10 from 8 seeds); unique chroms 15
- Jobset08 Layout4: 15 snaps (TR-LNS 8 from 8 seeds, V2 7 from 7 seeds); unique chroms 12
- Jobset09 Layout1: 21 snaps (TR-LNS 11 from 8 seeds, V2 10 from 8 seeds); unique chroms 21
- Jobset09 Layout2: 21 snaps (TR-LNS 10 from 8 seeds, V2 11 from 9 seeds); unique chroms 19
- Jobset09 Layout3: 21 snaps (TR-LNS 7 from 5 seeds, V2 14 from 9 seeds); unique chroms 21
- Jobset09 Layout4: 22 snaps (TR-LNS 13 from 9 seeds, V2 9 from 6 seeds); unique chroms 21

### The 6 escape rows (mean improve 1 makespan unit)
- tr_lns_dyn Jobset04 Layout2 seed 7 kind=incumbent cmax=59 impr=1.0 (residual)
- tr_lns Jobset05 Layout1 seed 5 kind=final cmax=63 impr=1.0 (residual)
- tr_lns_dyn Jobset05 Layout2 seed 4 kind=final cmax=50 impr=1.0 (residual)
- tr_lns_dyn Jobset07 Layout4 seed 9 kind=final cmax=101 impr=1.0 (residual)
- tr_lns Jobset07 Layout4 seed 9 kind=final cmax=101 impr=1.0 (residual)
- tr_lns_dyn Jobset09 Layout3 seed 9 kind=incumbent cmax=77 impr=1.0 (residual)

Caveats: (1) 98.7% is among diagnosed incumbents/finals, not the whole FJSP–AGV space (selection bias: snaps are search incumbents; missing files correlate with leftover=0). (2) Route search is capped at 64 candidates; failure to improve is not a proof that no improving job-route neighbour exists. (3) The single-operation local-opt test enumerates all single-operation machine neighbours of the whole chromosome. (4) Do not fold diagnostic bests into official tables.
