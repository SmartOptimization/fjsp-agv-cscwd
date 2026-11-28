# Reproducibility (CSCWD 2027 FJSP–AGV)

**Stamp:** 2026-11-28 21:37:03 CST Asia/Shanghai — v6 package; official method and EX/mid-size CSVs unchanged from v5; joint screen in `results/fair_v6_screen/` (not adopted)
**Package:** READY · prefer **named** PDF (2027 anonymity still UNKNOWN)
**Scope:** how to smoke-run LNS / Exact and where key numbers live. **No EasyChair submit. No PR #1 merge.**

## Honesty (read first)

- All reported \(C_{\max}\) are a **self reimplementation** under `src/fjsp_agv/` + `scripts/`.
- **Not** Han et al. dual-pop official code; **not** Lv et al. DRL rescheduling code. Han is cited for the collaboration idea only; Lv for CSCWD disruption motivation only.
- Third-party NSGA-II-FJSP-AGVs is a **magnitude check**, labeled as such — not Han official.
- Deroussi Exact is supplementary **2/10 OPTIMAL** (self reimpl; **no** published-table equality).
- The proposed algorithm in the current paper is TR-LNS (`tr_lns`: earliest-delivery AGV assignment + job-level route). It does **not** improve on any published IVNDGA value. Jobset08 Layout1 proposed best is 97, not the certified 91 and not the position-based V1 best of 95. Meng 2025 Table VIII and Yao 2025’s 15 proved EX instances remain unread.
- Most of the mean-RPD reduction from the position-based predecessor (V1: 2.63%/6.36%) to TR-LNS (1.51%/4.20%) is already present when earliest-delivery assignment is used alone (V2: 1.67%/4.23%). The job-route operator is a modest Best-RPD / Layout1 hit-rate edge (V4 vs V2 means 13/2/13, Wilcoxon p=0.4949).

- v5 mid-size (FAST Brandimarte Mk01, Mk02, Mk04, Mk05, Mk07, Mk03; 2 AGVs; 110,000 evaluations; 5 seeds) does not show a clearer job-route edge: unweighted mean of instance means is LNS 289.57, V2 291.10, GA 291.30, V4 292.57 (V4 vs V2 3/0/3, p=0.8438). See `results/fair_v5_midsize/`.
- A Layout1 screen of bottleneck selection, a stagnation trigger, and a travel-and-processing candidate screen did not beat v4 `tr_lns` (`results/fair_v5_screen/`). Those variants were not adopted; the 28 EX tables were not rerun.
- The full Meng 2025 paper was not obtained. Do not treat Meng GitHub feasible records as proved optima. A published MkT03 record of 313 did not replay on this parse.


## Environment

```bash
# System Python used for the v4 EX runs and the v5 mid-size / screen runs
python3 -c "import sys,ortools; print(sys.version); print(ortools.__version__)"
# Box used for the v4 EX paper and the v5 mid-size/screen runs: Python 3.13.5, OR-Tools 9.15.6755, Linux KVM, Intel Xeon, 8 cores at 2.40 GHz, two concurrent workers.
ROOT=/workspace/fjsp-agv-cscwd
cd "$ROOT"
```

Instances: `data/instances/Bilge/`, `data/instances/DeroussiNorre/`, Brandimarte under the same tree (Brandimarte travel under the third-party NSGA parser is a documented defect and was **not** used for mid-size results).

## Official same-budget experiment (v4, 2026-11-28)

This is the study reported in the current paper. Do not overwrite `results/fair_p0/`, `results/fair_p1/`, or `results/fair_p1_baselines/` (v3 archives).

```bash
ROOT=/workspace/fjsp-agv-cscwd
cd "$ROOT"
# Already complete: do not relaunch unless a suite died short of its target (the runner skips completed cells).
# PYTHONPATH=src python3 scripts/fjsp_agv_fair_v4.py --suite proposed --workers 2 --budget 110000
#   -> results/fair_v4/           methods tr_lns_dyn (V2) and tr_lns (V4); 560/560, finished 2026-11-28 09:11:43 CST
# PYTHONPATH=src python3 scripts/fjsp_agv_fair_v4.py --suite ablation_v3 --workers 2 --budget 110000
#   -> results/fair_p1_ablation/  method tr_lns_route_pos (V3); 280/280, finished 2026-11-28 09:40:10 CST
# PYTHONPATH=src python3 scripts/fjsp_agv_fair_v4.py --suite baselines --workers 2 --budget 110000
#   -> results/fair_v4_baselines/ methods ga, lns (dynamic decoder, no job-route); 560/560, finished 2026-11-28 10:50:28 CST
# V1 is reused from results/fair_p0/ method tj_lns (position-based, no job-route), budget 110000.
# python3 scripts/fjsp_agv_fair_v4_tables.py
#   -> docs/ieee-build/fair-v4-tables.tex, fair-v4-discussion.tex, results/fair_v4/summary.md
```

Tables I–IV are generated from those CSVs. Do not copy v3 1.60%/5.06% or v3 baseline hits into the v4 paper.
