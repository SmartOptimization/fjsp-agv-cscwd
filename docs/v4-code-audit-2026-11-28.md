# v4 code audit (2026-11-28 CST Asia/Shanghai)

Scheme A audit of the official v3 stack (`run_lns_v3` with `agv_mode="dynamic"`, job-route optional). Source paths are under `src/fjsp_agv/`. v3 CSVs in `results/fair_p0/`, `results/fair_p1/`, and `results/fair_p1_baselines/` were not overwritten.

## 1. Does the official decoder ignore A completely?

**Yes**, when `agv_mode == "dynamic"`. In `decoder.decode` (lines 179–199), vehicles are chosen by earliest delivery `drop = pickup + loaded_travel`, with `pickup = max(t_agv + empty_travel, job_ready)`, ties broken by the smaller AGV index. The chromosome field `agv_assign` is not read.

Checked on random chromosomes: `D(S, M, A1) = D(S, M, A2)` under the dynamic decoder (e.g. Jobset01+Layout1 seed 42, both assignments decode to 116). The same chromosomes remain valid under the position-based decoder, which does read A.

The `Chromosome` object still stores an `agv_assign` vector so that the position-based variants (V1, V3) keep a single representation. The proposed method uses only `(S, M)` for search and evaluation.

## 2. Does joint repair still enumerate AGV genes and waste evaluations?

**Yes, in the v3 code, before the v4 fix.** The proposed method’s main repair is `_greedy_linked_repair` in `lns_v1.py` (called from `_multi_order_polish` / `_ruin_recreate` in the LNS v2/v3 shell). In `repair_mode == "joint"` it enumerated every eligible machine × every AGV and charged each pair to the budget. Under the dynamic decoder those AGV loops are identical schedules, so each machine was evaluated `n_agvs` times (two vehicles on the EX instances).

A second bug compounded this. `lns_v3._eval_sched` defaulted to `agv_mode="position"` and therefore *overrode* the `use_agv_mode("dynamic")` context. Destroy heuristics `_agv_wait_destroy` / `_empty_travel_destroy` and intensification `_crit_machine_agv_rebind` could score neighbours with the position-based decoder even in a “dynamic” run. `_crit_machine_agv_rebind` also enumerated machine×AGV pairs.

**v4 fix (position-based behaviour left unchanged):**

- `_eval_sched` in `lns_v3.py` now uses `current_agv_mode()`.
- `_greedy_linked_repair` and `_crit_machine_agv_rebind` enumerate machines only when the decoder is dynamic.
- Ruin/destroy no longer randomizes inert A genes in dynamic mode.
- Because these fixes change how the 110k budget is spent under the dynamic decoder, official dynamic results and same-decoder baselines are re-run into new directories (`results/fair_v4/`, `results/fair_v4_baselines/`). v3 CSVs are retained as an archive.

## 3. Do GA crossover/mutation and elite-pool diversity still use inert A?

**Yes, in the v3 code.** `ga_v0._mutate` always resampled an AGV gene; `run_ga` always applied uniform crossover to A. Under the dynamic decoder those operators produce a new chromosome with the same schedule, and the child is still decoded and inserted. The elite pool in `lns_v3` stored `(cmax, chrom)` with no `(S, M)` identity test, so two chromosomes that differ only in A could occupy two slots.

**v4 fix:** under the dynamic decoder, GA does not crossover or mutate A, and `_pool_insert` keeps at most one incumbent per `(S, M)`.

## 4. Does later LNS actually modify the operation sequence S?

**Yes.** After the GA warm start, the LNS shell already perturbs S; a new sequence neighbourhood was *not* added in v4.

Quoted mechanisms:

- `_relocate_critical_in_sequence` (`lns_v1.py`), called from `_ruin_recreate` (`lns_v3.py`) one to three times per destroy, and from `_v2_destroy_repair` (`lns_v2.py`).
- Optional contiguous window shuffle of `S` in `_ruin_recreate` (modes `full` / `random`) and in `_v2_destroy_repair` (mode `job_consol`).
- `_adjacent_swap_polish` (`lns_v2.py`) and `_reinsert_two_critical` (`lns_v1.py`), called from `_intensify_elite` (`lns_v3.py`).
- `_ruin_recreate` mode `full` shuffles the entire sequence.

These moves stay in the proposed algorithm and are described in the v4 paper. No extra insert/swap operator was promoted, because a same-budget 10-seed check of a *new* operator was not required once the existing sequence neighbourhoods were confirmed.

## 5. Job-level route reconstruction (v3 implementation, unchanged rule)

`_job_route_search` in `fair_search.py`, invoked from the LNS v3 main loop when `use_job_route` is set, `left > 40`, and `rng.random() < job_route_prob` (0.30). It prefers a job that currently sits on the critical path (otherwise a uniform job), enumerates the Cartesian product of eligible machines, and if the product exceeds 64, shuffles and keeps 64 routes. Each candidate is scored with the complete decoder and charged to the budget. Under the dynamic decoder it does not re-enumerate AGV genes. The first improving or best-scored route is returned to the SA test in the main loop.

A travel-aware candidate screen (processing + λ travel, then a full decode) was not promoted: it would need its own same-budget 28-instance 10-seed comparison, and the enumerator above is the method described in the paper.
