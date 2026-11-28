# Reproducibility (CSCWD 2027 FJSP–AGV)

**Stamp:** 2026-11-28 10:57:45 CST Asia/Shanghai — official tables from fair v4 (`tr_lns`) + same-decoder baselines + $2\times 2$ ablation (V1 reused from fair P0; V3 newly run)
**Package:** READY · prefer **named** PDF (2027 anonymity still UNKNOWN)
**Scope:** how to smoke-run LNS / Exact and where key numbers live. **No EasyChair submit. No PR #1 merge.**

## Honesty (read first)

- All reported \(C_{\max}\) are a **self reimplementation** under `src/fjsp_agv/` + `scripts/`.
- **Not** Han et al. dual-pop official code; **not** Lv et al. DRL rescheduling code. Han is cited for the collaboration idea only; Lv for CSCWD disruption motivation only.
- Third-party NSGA-II-FJSP-AGVs is a **magnitude check**, labeled as such — not Han official.
- Deroussi Exact is supplementary **2/10 OPTIMAL** (self reimpl; **no** published-table equality).
- The proposed algorithm in the current paper is TR-LNS (`tr_lns`: earliest-delivery AGV assignment + job-level route). It does **not** improve on any published IVNDGA value. Jobset08 Layout1 proposed best is 97, not the certified 91 and not the position-based V1 best of 95. Meng 2025 Table VIII and Yao 2025’s 15 proved EX instances remain unread.
- Most of the mean-RPD reduction from the position-based predecessor (V1: 2.63%/6.36%) to TR-LNS (1.51%/4.20%) is already present when earliest-delivery assignment is used alone (V2: 1.67%/4.23%). The job-route operator is a modest Best-RPD / Layout1 hit-rate edge (V4 vs V2 means 13/2/13, Wilcoxon p=0.4949).

## Environment

```bash
# System Python used for the v4 runs
python3 -c "import sys,ortools; print(sys.version); print(ortools.__version__)"
# Box used for the v4 paper: Python 3.13.5, OR-Tools 9.15.6755, Linux KVM, Intel Xeon, 8 cores at 2.40 GHz, two concurrent workers.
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
