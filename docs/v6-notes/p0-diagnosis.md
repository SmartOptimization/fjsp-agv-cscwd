# v6 P0 diagnosis notes

**Stamp:** 2026-11-28 21:29:59 CST Asia/Shanghai
Official method remains verified v4/v5 `tr_lns` until a joint neighbourhood is promoted. These notes are diagnostic; they do not change official tables.

## 1. Transport-aware critical path

The official backtrack in `src/fjsp_agv/critical.py` adds the previous loaded task on the same AGV whenever `transport_finish == start`, **without** checking whether pickup is tight on the AGV arrival. Pickup is `max(empty_finish, job_ready)`. When job ready strictly dominates, the AGV waited, the previous AGV task has slack, and it should not be marked critical.

- `all_random`: {"n": 120, "mean_official": 10.641666666666667, "mean_tight": 9.008333333333333, "mean_jaccard": 0.8672283231474408, "sum_false_agv": 127, "n_cases_with_false_agv": 76, "sum_job_dom_bind": 441, "sum_transport_bind": 1263, "mean_extra_official": 1.6333333333333333}
- `all_short_lns`: {"n": 4, "mean_official": 8.25, "mean_tight": 7.25, "mean_jaccard": 0.9, "sum_false_agv": 2, "n_cases_with_false_agv": 1, "sum_job_dom_bind": 6, "sum_transport_bind": 31, "mean_extra_official": 1.0}
- `cp`: {"n": 2, "mean_official": 8.0, "mean_tight": 8.0, "mean_jaccard": 1.0, "sum_false_agv": 0, "n_cases_with_false_agv": 0, "sum_job_dom_bind": 2, "sum_transport_bind": 18, "mean_extra_official": 0.0}
- `Jobset08_random`: {"n": 40, "mean_official": 13.1, "mean_tight": 10.725, "mean_jaccard": 0.8368378374076902, "sum_false_agv": 55, "n_cases_with_false_agv": 32, "sum_job_dom_bind": 199, "sum_transport_bind": 477, "mean_extra_official": 2.375}
- `Jobset05_random`: {"n": 30, "mean_official": 8.433333333333334, "mean_tight": 7.3, "mean_jaccard": 0.8841750841750842, "sum_false_agv": 22, "n_cases_with_false_agv": 16, "sum_job_dom_bind": 90, "sum_transport_bind": 266, "mean_extra_official": 1.1333333333333333}
- `Jobset01_random`: {"n": 30, "mean_official": 8.866666666666667, "mean_tight": 7.5, "mean_jaccard": 0.8632479557479557, "sum_false_agv": 35, "n_cases_with_false_agv": 19, "sum_job_dom_bind": 98, "sum_transport_bind": 271, "mean_extra_official": 1.3666666666666667}
- `Jobset07_random`: {"n": 20, "mean_official": 11.7, "mean_tight": 10.4, "mean_jaccard": 0.9085597041847041, "sum_false_agv": 15, "n_cases_with_false_agv": 9, "sum_job_dom_bind": 54, "sum_transport_bind": 249, "mean_extra_official": 1.3}

**Conclusion:** the AGV-predecessor tightness bug **is real**. Across random and short-LNS schedules, official critical sets are larger than a tight backtrack (mean extra official ops: random 1.6333333333333333, short-LNS 1.0). Cases with a falsely critical AGV predecessor: random 76/120, short-LNS 1/4. This can misdirect destroy operators and job-route selection toward an AGV’s previous task that is not actually on the makespan chain. The default official operator is left **unchanged** for bit-compatibility; a tight backtrack is implemented in this diagnosis script for measurement.

## 2. Simulated annealing vs elite pool

The official loop does not walk a single current solution. A parent is drawn from the elite pool (probability 0.55 from `pool[0]`, otherwise from the better half). A worse neighbour may be SA-accepted and inserted, but `_pool_insert` then sorts and caps the pool, so a worse accepted move is often evicted immediately. Even when it stays, the next parent is frequently the historical elite again. Intensify/rebind also always starts from the global best.

- Jobset08 Layout1 seed 11: best 97.0 (Jia 91), SA worse-accept 28, immediately dropped 15 (rate 0.5357142857142857), kept 13, parent-improving accepts 1, rejects 178, dup (S,M) rate 0.7768969422423556, unique (S,M) 788, job-route evals 3425, v2 prefix 40738, evals 109998, wall 8.84s, decode/s 12442.03205034105
- Jobset08 Layout2 seed 11: best 88.0 (Jia 80), SA worse-accept 49, immediately dropped 27 (rate 0.5510204081632653), kept 22, parent-improving accepts 3, rejects 149, dup (S,M) rate 0.5993016150152771, unique (S,M) 918, job-route evals 2177, v2 prefix 40737, evals 109995, wall 9.70s, decode/s 11340.77821810432
- Jobset05 Layout2 seed 11: best 48.0 (Jia 47), SA worse-accept 78, immediately dropped 58 (rate 0.7435897435897436), kept 20, parent-improving accepts 1, rejects 192, dup (S,M) rate 0.7625434674615003, unique (S,M) 478, job-route evals 1887, v2 prefix 40486, evals 109997, wall 6.61s, decode/s 16645.521669691385
- Jobset01 Layout1 seed 11: best 70.0 (Jia 70), SA worse-accept 96, immediately dropped 62 (rate 0.6458333333333334), kept 34, parent-improving accepts 2, rejects 186, dup (S,M) rate 0.6103758602435151, unique (S,M) 736, job-route evals 1744, v2 prefix 40486, evals 110000, wall 6.49s, decode/s 16944.138116586935
- Jobset07 Layout1 seed 11: best 83.0 (Jia 81), SA worse-accept 59, immediately dropped 30 (rate 0.5084745762711864), kept 29, parent-improving accepts 3, rejects 164, dup (S,M) rate 0.5904897090134847, unique (S,M) 577, job-route evals 1304, v2 prefix 40699, evals 110000, wall 9.00s, decode/s 12217.962924944186
- Jobset09 Layout1 seed 11: best 83.0 (Jia 82), SA worse-accept 47, immediately dropped 17 (rate 0.3617021276595745), kept 30, parent-improving accepts 4, rejects 187, dup (S,M) rate 0.6834355828220859, unique (S,M) 774, job-route evals 2327, v2 prefix 40629, evals 109999, wall 8.22s, decode/s 13382.171009582557
**Conclusion:** mean immediate-drop rate of worse SA accepts is 0.558. The conflict is real: SA is not an effective walk away from the elite. This is a search-framework issue, not just a Jobset08 issue.

## 3. Jobset08 on all four layouts

Jobset08 has 6 jobs, 20 operations, 4 machines, 2 AGVs. Per-job route counts: J1=27, J2=27, J3=27, J4=27, J5=81, J6=81. The product of all job routes is 3,486,784,401.

Official 110k / 10-seed results vs Jia Table 6:

| Layout | Jia | V4 best/mean | V2 best/mean | V4 best RPD | V4 mean RPD |
|---|---:|---:|---:|---:|---:|
| Layout1 | 91 | 97.0/98.70 | 98.0/99.00 | 6.59% | 8.46% |
| Layout2 | 80 | 85.0/86.50 | 83.0/86.80 | 6.25% | 8.12% |
| Layout3 | 84 | 86.0/90.60 | 86.0/89.80 | 2.38% | 7.86% |
| Layout4 | 101 | 106.0/108.20 | 104.0/107.70 | 4.95% | 7.13% |

Layout1 Exact certificate (`results/_j08_cp_chrom.json`) decodes to 91 under both the position genes and the official dynamic (greedy) decoder. Start-time differences between those two decodes: 0; AGV-assignment differences: 2. So the **optimal objective is attainable** under the official two-layer encoding and earliest-delivery assignment. The particular CP schedule is not identical to the greedy decode (some starts or vehicles differ), but the objective 91 is still attained by greedy on the same (S,M).

An official-style TR-LNS elite (seed 11, 110k, diagnostic, not an official table row) has Cmax 97.0, machine Hamming 17 vs Exact, jobs differing [1, 2, 3, 4, 5, 6], Kendall-τ 50. Exact paths: {'1': '1-4-4', '2': '2-2-1', '3': '1-3-3', '4': '2-2-2', '5': '3-3-3-4', '6': '4-4-1-1'}. Elite paths: {'1': '1-2-1', '2': '1-3-3', '3': '4-4-4', '4': '3-3-2', '5': '4-4-1-2', '6': '2-2-2-1'}.

Neighbourhood probes (40 isolated job-route or joint calls from a fixed start, not a full search):
- elite_route_only: start 97.0 → best 97.0 (0 improving calls, 1863 evals)
- elite_joint: start 97.0 → best 97.0 (0 improving calls, 4571 evals)
- exact_route_only: start 91.0 → best 91.0 (0 improving calls, 1863 evals)
- exact_joint: start 91.0 → best 91.0 (0 improving calls, 4571 evals)

**Structural conclusion (not instance-specific tuning):** Jobset08 is weak on every layout under TR-LNS because the gap is a coordinated (S, M) jump, not a missing one-job machine route. Prior Layout1 analysis (reconfirmed here for attainability) showed that Exact 91 and nearby 93/96 basins differ on 5 of 6 job paths; partial corridor transplants worsen Cmax; only a compatible sequence plus the full path set reaches 91. The official job-route operator changes **one job** and keeps the parent sequence, which is the wrong move type for that basin structure. The same jobset is hard on Layouts 2–4 as well (official best RPDs remain positive on all four). V2 is not systematically worse than V4 on these four cells, consistent with a one-job route operator that cannot make the required jump.

## 4. Representability vs attainability

These two questions are distinct:

1. **Unattainable objective:** no official chromosome reaches the CP-SAT / literature value under the official decoder.
2. **Unrepresentable particular schedule:** a CP-SAT optimal *schedule* (start times, vehicle routes) is not the image of any official (S, M) decode, even if some other (S, M) attains the same Cmax.

On Jobset08 / Layout1, 91 is **attainable** under official (S, M) + earliest-delivery (dynamic decode of the CP-extracted chromosome is 91). A common operation sequence is sufficient. Greedy AGV is sufficient for this certificate (greedy Cmax 91). Therefore the official residual on EX81 (best 97 in the v4 tables) is a **search failure**, not an encoding ceiling. Layouts 2–4 were not given new CP-SAT proofs in this diagnosis; Jia values remain the literature column, not proven optima of this model.

## 5. Budget audit

- `fair_v4`: n=560, evals min/mean/max=109991/109998.7/110000, n<110000=300, mean wall=11.02s, mean decode/s=9981.3
- `fair_v4_baselines`: n=560, evals min/mean/max=109993/109999.6/110000, n<110000=97, mean wall=11.45s, mean decode/s=9609.6
- `fair_v5_midsize`: n=120, evals min/mean/max=109996/109999.1/110000, n<110000=52, mean wall=51.64s, mean decode/s=2130.0
- `fair_v5_screen`: n=84, evals min/mean/max=109991/109998.6/110000, n<110000=43, mean wall=7.02s, mean decode/s=15662.9

Instrumented official-budget TR-LNS runs (seeds 11, not official table seeds):
- Jobset08 Layout1: v2 prefix 40738, job-route charged 3425, hook-decodes 3532 of which unique (S,M) 788 (dup rate 0.777), route calls 76 / strict-improve 5 / evals 3349
- Jobset08 Layout2: v2 prefix 40737, job-route charged 2177, hook-decodes 2291 of which unique (S,M) 918 (dup rate 0.599), route calls 47 / strict-improve 0 / evals 2130
- Jobset05 Layout2: v2 prefix 40486, job-route charged 1887, hook-decodes 2013 of which unique (S,M) 478 (dup rate 0.763), route calls 93 / strict-improve 0 / evals 1794
- Jobset01 Layout1: v2 prefix 40486, job-route charged 1744, hook-decodes 1889 of which unique (S,M) 736 (dup rate 0.610), route calls 80 / strict-improve 0 / evals 1664
- Jobset07 Layout1: v2 prefix 40699, job-route charged 1304, hook-decodes 1409 of which unique (S,M) 577 (dup rate 0.590), route calls 76 / strict-improve 0 / evals 1228
- Jobset09 Layout1: v2 prefix 40629, job-route charged 2327, hook-decodes 2445 of which unique (S,M) 774 (dup rate 0.683), route calls 56 / strict-improve 1 / evals 2271

The v2/GA warm-start consumes a substantial prefix of the 110,000 budget (configured v2_budget=40,000). Job-route itself uses a modest slice of the remainder. The decode-hook duplicate rates above cover the job-route call path (and any other module whose `decode` name was wrapped), not the entire 110,000-evaluation budget; they still show that many route evaluations repeat a previously seen (S,M). The v2/GA prefix is measured from the official evaluation counter (~40,500 of 110,000, about 37%). In the main LNS loop, parent-improving accepts are rare (1–4 per run); most post-warm-start iterations are rejects or worse SA accepts, of which about 56% are immediately evicted from the elite pool. Some official CSV rows use 109,991–110,000 evaluations when fewer than 10 evaluations remain (already documented in v5).

## Implications for the joint neighbourhood

The diagnosis supports a **joint job-level machine-route and sequence** neighbourhood: Jobset08’s attainable 91 certificate is a coordinated path+sequence jump that one-job route reconstruction with a frozen parent sequence cannot make, and SA/elite interaction rarely walks away from an elite sequence. The operator is implemented behind `use_job_route_seq` (default off). It will be screened on a mixed diagnostic set, not a Layout1-only flag sweep of the old route variants, under the same 110,000 evaluation budget, and promoted only if it is stably better than V2 and current TR-LNS.

