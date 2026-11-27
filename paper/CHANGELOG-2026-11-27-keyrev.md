# Camera-ready delta — 2026-11-27 21:07 CST Asia/Shanghai (key revision)

This replaces the 12:23 CST 6-page style freeze (`cscwd-fjsp-agv-freeze-named.pdf`, md5 `b6eae32a9ca04a13f2e3ff202128802e`, archived in `docs/ieee-build/archive-2026-11-27-1223/`). It also finishes the incomplete 20:03 CST 5-page draft `cscwd-fjsp-agv-keyrev-named.tex` (that 5-page PDF was never a submission candidate).

**No EasyChair submit. No merge of Maxwellabc PR#1.**

## Experiment (P0) — completed, not restarted

- Job left running by the previous executor: `python3 scripts/fjsp_agv_fair_p0.py --phase all28 --workers 2 --budget 110000` (parent PID 1965397, workers 1965398/1965399, started ~20:00 CST). It was **still alive** at 20:41 CST (~739/1050 of the 110k rows) and was **not** killed or relaunched.
- Finished cleanly at 21:02 CST Asia/Shanghai. Log: `phase wall 3735.1s` then `wrote results/fair_p0/summary.md`.
- Completeness: **1050 / 1050** runs at budget 110000, plus 6 leftover 40k smoke rows in the same CSV (1056 rows total). Every 110k row has `feasible=1`, `n_errors=0`, and an empty error field. Seed set is exactly `{1,2,3,4,5,6,7,8,9,42}` for every (jobset, layout, method) group (105 groups).
- The 19:56 CST `summary.md` / `summary.json` were a 40k smoke (6 rows) and **must be ignored**. They were overwritten at 21:02 by `summarize()` from the 110k rows. Regenerated paper tables with `scripts/fjsp_agv_fair_p0_tables.py` (filters `budget==110000` only).
- Raw files: `results/fair_p0/runs.csv`, `run.log`, `summary.md`, `summary.json`, `analysis.txt`, `jia2025-table6.txt`.

### Protocol

- Common decoder, makespan only, **110,000** decoder evaluations (GA warm-start and the LNS v2 prefix of TJ-LNS are charged to the budget).
- Methods: GA (`run_fair` / `config_for("ga")`), conventional LNS (LNS v2), TJ-LNS (LNS v3, `repair_mode=joint`). Layout1 ablation changes only the LNS v3 repair mode: machine-only, AGV-only, sequential, joint.
- Instances: 7 jobsets × 4 layouts = 28 Kumar-flexibilized Bilge–Ulusoy EX files under `data/instances/Bilge/`. Ablation: Layout1 only (210 runs). Comparison on all 28: 840 runs. Total 1050.
- Hardware: one Linux box, two worker processes. Mean wall time over the 280 comparison runs per method: GA 7.71 s, LNS 6.94 s, TJ-LNS 6.95 s (Layout1: 7.50 / 6.73 / 6.81 s).

### Layout1 vs CP-SAT (Table I)

| Inst | Opt | GA best/mean/hits | LNS best/mean/hits | TJ-LNS best/mean/hits | TJ-LNS wall (s) |
|---|---:|---|---|---|---:|
| J1 | 70 | 70 / 73.70 / 1/10 | 70 / 71.60 / 3/10 | 70 / 71.80 / 4/10 | 5.30 |
| J2 | 74 | 74 / 80.20 / 1/10 | 74 / 76.00 / 2/10 | 74 / 76.10 / 3/10 | 6.20 |
| J4 | 72 | 72 / 76.90 / 1/10 | 72 / 72.30 / 7/10 | 72 / 72.70 / 7/10 | 8.14 |
| J5 | 59 | 59 / 63.50 / 1/10 | 60 / 61.60 / 0/10 | 59 / 60.90 / 1/10 | 5.83 |
| J7 | 81 | 82 / 89.80 / 0/10 | 82 / 85.50 / 0/10 | 81 / 84.70 / 1/10 | 7.28 |
| J8 | 91 | 95 / 103.60 / 0/10 | 95 / 101.00 / 0/10 | 95 / 101.50 / 0/10 | 7.91 |
| J9 | 82 | 82 / 85.70 / 2/10 | 82 / 84.90 / 1/10 | 82 / 84.10 / 1/10 | 6.99 |

Totals: TJ-LNS 6/7 instances and **17/70** runs; LNS 4/7 and **13/70**; GA 5/7 and **6/70**. Mean winner is LNS on J01/02/04/08 and TJ-LNS on J05/07/09. The mean is **not** uniformly better for TJ-LNS.

### Layout1 ablation (Table II)

- Jobset05: machine-only and AGV-only best **61** (0/10); sequential and joint reach **59** once each.
- Jobset07: only joint repair reaches **81** (1/10); the other three modes stay at 82.
- Jobset08: no mode reaches 91; best remains **95**.
- Sequential repair is competitive elsewhere and has more hits than joint on Jobset09 (3/10 vs 1/10).

### Jia 2025 Table 6 (Table III)

TJ-LNS best vs published IVNDGA on all 28 EX instances:

- **Equals IVNDGA: 10** — EX11=70, EX21=74, EX41=72, EX51=59, EX71=81, EX91=82, EX13=62, EX23=67, EX14=78, EX24=84.
- **Better: 0.**
- **Worse: 18**, largest on Jobset08 (EX81 95 vs 91; EX82 85 vs 80; EX83 90 vs 84; EX84 107 vs 101). Layout2 is missed entirely.
- Layout1 gaps use our CP-SAT certificates. Layouts 2–4 use IVNDGA as a published reference only. **No byte-level identity claim** with Jia's files (not obtained). Homayouni–Fontes MILP already had EX11=70 and EX51=59 (and several Layout 2–4 values tabulated in Jia Table 6).

Job-level path reconstruction was **not** added to official TJ-LNS: no same-budget experiment supported including it. Jobset08=91 was not chased.

## Paper rewrite (vs 12:23 freeze and vs 20:03 5-page draft)

Kept from the 20:03/20:04 keyrev draft: academic tone; no official/frozen/post-protocol diction; scientific question on joint vs separate machine–AGV decisions; joint-repair Algorithm 1; Fig. 1 motivating example (Jobset01/Layout1, 126→110 when only a joint move of \(O_{1,2}\) helps); IEEEtran conference / letter / 6-page CSCWD 2027 “IEEE proceedings format” (no conference-specific author kit posted); IEEE AI acknowledgment; contributions itemized in the Introduction; job-level reconstruction excluded from TJ-LNS.

Filled after P0 completed: Tables I–III from the 110k rows; discussion that reports mixed means honestly; abstract quantitative sentences (6/7 optima, 17/70 vs 13/70 vs 6/70; 10/28 IVNDGA matches, 18 above). Deleted the old protocol Table II / Table IV / duplicate Fig. 2 bar chart of the 12:23 freeze. CSCWD positioning is limited to production–logistics coordination; no multi-user interface claim.

Template: `\documentclass[conference]{IEEEtran}`, US Letter, 6 pages, no `\enlargethispage`, no Overfull boxes (one underfull bibliography warning). Rechecked CSCWD 2027 submission page on 2026-11-27: 6-page IEEE proceedings format, deadline extended to 30 Nov. 2026, no author-kit URL.

## PDFs and zips

| File | Pages | size | CreationDate (CST Asia/Shanghai) | md5 |
|---|---:|---:|---|---|
| `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf` (= freeze-named, freeze, submission named) | 6 | 114159 | 2026-11-27 21:07:02 | `a6a464c6a822c7325928c54811ca6a56` |
| `docs/ieee-build/cscwd-fjsp-agv-keyrev-blind.pdf` (= freeze-blind, submission blind) | 6 | — | 2026-11-27 21:07:12 | `24265eba9348abdeb88dcd67e90363fd` |

Four zips refreshed under `docs/submission-package/`. Compiling the `.tex` requires `fair-p0-tables.tex` in the same directory (included in the zips).

## Leftovers and risks

- The 126→110 motivating example is stated as coming from a feasible Jobset01/Layout1 chromosome with only the genes of \(O_{1,2}\) varied. A standalone verification script for that chromosome was not found in the tree; the qualitative claim is consistent with the Jobset05/07 ablation (machine-only and AGV-only miss optima that joint hits), but the specific 126/110 numbers were not re-derived in this turn.
- Position-based AGV encoding vs operation-based encoding was not compared experimentally.
- No independent-of-decoder CP model dump beyond existing ledgers; no new Mk01 campaign; no extra 20-seed study; no billed AutoDL.
- TJ-LNS does not dominate conventional LNS on mean makespan; the paper states this. It also does not improve on Jia's published IVNDGA values. A reviewer may still ask why a metaheuristic is needed on Layout1, where six CP-SAT proofs take under 30 s (Jobset07 takes 2662 s).
- GitHub push of the new scripts/results is attempted separately; PR#1 is not touched.
