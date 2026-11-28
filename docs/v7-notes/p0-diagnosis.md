# CSCWD 2027 v7 P0 diagnosis (2026-11-28 CST Asia/Shanghai)

Correctness fixes override bit-compatibility with v4/v5/v6 official CSVs.

## 1. Transport-aware critical path

Official v6 `critical.py` marked the previous loaded AGV task whenever delivery
bound at the processing start (`transport_finish == start`), including when
the job-ready time strictly dominated pickup. A tight-rule witness on 120
random Jobset05/Layout2 dynamic schedules:

- new code vs independent reference implementation: 0 mismatches
- vs v6: mean Jaccard 0.8916; v6 sets were 0.99 operations larger on average
  (max size delta 4); min Jaccard 0.5556
- 223 false AGV predecessors under the v6 rule among 572 transport-binding events

Implemented rule in `src/fjsp_agv/critical.py`:

- machine predecessor iff its finish equals the start
- if delivery binds and `F_a + t_{l_a,u} > R_j`: follow AGV previous task
- if delivery binds and `F_a + t_{l_a,u} < R_j`: follow the job's previous processing operation
- if equal: follow both
- if no delivery binds: follow the job predecessor only if its finish equals the start

Section IV-C was updated to match this rule.

## 2. Simulated annealing vs elite pool

v6 selected the next parent from the capped elite pool (p=0.55 from the best).
Worse SA accepts were inserted and then often evicted (~56% in the v6
diagnosis; 7 of 16 in a v7 15k-eval Jobset05/Layout2 seed-1 walk still leave
the pool). They therefore could not be the next parent.

v7 keeps a walking `current` search state. On every accepted neighbour
(improving or worse SA), `current` is updated even if `_pool_insert` evicts
the chromosome. The elite pool remains a historical archive and the target of
intensification. Algorithm 2 was rewritten to describe this.

In the same 15k-eval probe: `n_sa_worse_accept=16`, `n_sa_worse_dropped=7`,
`n_sa_worse_walked=16`.

## 3. Budget control

- One global evaluation counter is unchanged in spirit.
- If the route operator exhausts the budget (or leaves fewer than 10
  evaluations), the main loop stops immediately and does not start a ruin.
- A neighbour with `used <= 0` or a non-finite score is not accepted.
- Job-route scores are taken from the already-charged decode (`Budget.last_score`);
  the previous extra re-decode was removed.
- Destroy helpers that decode the parent are now charged (one evaluation).
- The main loop reserves a leftover of 40 evaluations so the post-loop
  intensification of the incumbent is reachable (`if left > 0`). Under v6
  the post-loop `if left > 40` step was effectively unreachable because the
  loop only exited with `left < 10`.
- Best-so-far and the elite pool are updated after route reconstruction,
  ruin/repair, intensification, injection, and restart.

## 4. Official tables must be rerun

Short 20,000-evaluation TR-LNS comparisons vs the v6 modules already differ
in best and/or evaluation count on all four probe cases (Jobset01/L1 seeds
1 and 42, Jobset05/L2 seed 1, Jobset08/L1 seed 11). Official 28 EX and
mid-size tables are therefore being rerun into `results/fair_v7*` (v4/v5/v6
CSVs are not overwritten). GA does not use the critical path or the LNS v3
walk; a reuse witness will be written if GA CSVs are kept.

Witness JSON: `results/v7_diag/p0-audit.json`.
