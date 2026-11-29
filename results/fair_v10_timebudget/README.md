# v10 unified time-budget trajectories

Protocol (identical for GA, Conventional LNS, V2 = TR-LNS (ED, NR), and official TR-LNS):

- 28 EX instances, seeds `{1,…,9,42}` (280 runs per method, 1120 runs total)
- One longer trajectory per (method, instance, seed), wall-clock horizon **60 s**
- Safety evaluation cap **10,000,000** (must not bind; the 300,000 cap of the short same-wall-time study *would* bind and is not used here)
- Same dynamic earliest-delivery decoder, makespan only
- Incumbent history recorded with timestamps on every improving decode
- Cuts at 10 / 30 / 60 s and Time-to-Target are derived after the run
- Missed targets are censored (never averaged only over hits)
- workers ≤ 2

This study does **not** overwrite `results/fair_v7/`, `fair_v7_walltime/`, or any earlier official CSV. The official 110,000-evaluation comparison and the short same-wall-time study (T = 7.532256 s, cap 300,000) remain the short-budget results.

Official method / code path is unchanged TR-LNS (LNS v3, `agv_mode=dynamic`, `use_job_route=True`, `job_route_prob=0.30`).
