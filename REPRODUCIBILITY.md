# Reproducibility (CSCWD 2027 FJSP–AGV, TR-LNS v12-final staging)

**Stamp:** 2026-11-30 CST Asia/Shanghai — official tables recomputed from `results/fair_v7*`, `results/fair_v4_baselines/`, and `results/fair_v10_timebudget_autodl/` (algorithm unchanged). Staged paper: `docs/ieee-build/wip-v12/`.
**Package:** prefer the **named** PDF (CSCWD 2027 anonymity still UNKNOWN).
**Scope:** how to smoke-run the decoder / Exact and where the official numbers live. **No EasyChair submit. No merge of Maxwellabc PR #1. No force-push.**

## Honesty

- All reported \(C_{\max}\) come from a **self reimplementation** under `src/fjsp_agv/` + `scripts/`.
- **Not** official Han et al. dual-population solver code; **not** a reproduction of Jia et al. IVNDGA (the literature column is taken from their Table 6).
- Third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) (maintainer: GitHub user `aslongaslihappy`; accessed 29 Nov. 2026) is an instance-format source and a magnitude check only.
- Official method is **TR-LNS** = Travel-Aware Route-Reconstruction Large Neighborhood Search, configuration `tr_lns` (earliest-delivery decoder + job-level route reconstruction).
- Wilcoxon tests in the paper and in `scripts/fjsp_agv_fair_v7_tables.py` / `scripts/fjsp_agv_v9_consistency.py` use `zero_method="pratt"`.
- Standard deviations in the tables are **sample** standard deviations (\(n-1\)).
- Meng et al. 2025 report, in the analysis following Table VIII, optimality proofs for EX71, EX81, EX72, EX82, EX73, EX83, EX74, and EX84, with EX72=60 and EX84=101. Those claims are quoted from that analysis; they are not first proofs by this work. Jia Table 6 remains the unified historical IVNDGA RPD reference (EX72=61 in the primary column).
- Diagnostic route-escape improvements are **not** folded into official tables.

## Environment

The official 110k, wall-time, ablation, and mid-size campaigns were run on a Linux KVM virtual machine (Intel Xeon, 8 cores at 2.40 GHz), Python 3.13.5, OR-Tools 9.15.6755, at most two concurrent workers.

```bash
PY=python3
ROOT=.
cd "$ROOT"
PYTHONPATH=src "$PY" tests/test_loader_decoder.py
# Exact / CP-SAT needs OR-Tools:
"$PY" -c "import ortools; print(ortools.__version__)"
```

Instances: `data/instances/`. Formal FAST FJSPT source: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/

## Official studies (already complete — do not relaunch or overwrite)

| Study | Path | Completeness |
|---|---|---|
| 28 EX, 110k evals, LNS / V2 / TR-LNS | `results/fair_v7/runs.csv` | 840/840 |
| Same-decoder GA (reused) | `results/fair_v4_baselines/runs.csv` | 280/280 (GA) |
| Ablation V1, V3 | `results/fair_v7_ablation/runs.csv` | 560/560 |
| Same-wall-time, T=7.532256 s, cap 300,000 evals | `results/fair_v7_walltime/runs.csv` | 840/840 |
| Mid-size FAST Brandimarte, 2 AGVs, 5 seeds | `results/fair_v7_midsize/runs.csv` | 120/120 |
| Neighbourhood diagnosis (not official tables) | `results/v7_diag/operator-behavior-full.json` | 461 snaps |
| Official 60 s campaign | `results/fair_v10_timebudget_autodl/` | 1120/1120, 0 errors |
| Fig. 1 witnesses | `results/literature/fig1-dynamic-verified.json` | EX52 job 5 |

Regenerate the consistency report without touching CSVs:

```bash
python3 scripts/fjsp_agv_v12_consistency_and_figures.py
```

Do not overwrite `results/fair_v4*`, `fair_p0`, `fair_p1*`, `fair_v5_*`, `fair_v6_screen`, or `fair_v7*`. Leave PDF archives `docs/ieee-build/archive-2026-11-28-2137-v6/`, `archive-2026-11-29-0219-v7/`, and `archive-2026-11-29-1005-v8/` intact.

## Paper build (v12 staging)

The staged v12-final manuscript is an official IEEEtran conference project compiled with `pdflatex` + `bibtex` (Times/Nimbus Roman body), not tectonic/Latin Modern. Sources live under `docs/ieee-build/wip-v12/`. Live v9 PDFs in `docs/ieee-build/` are not overwritten until the parent promotes v12.
