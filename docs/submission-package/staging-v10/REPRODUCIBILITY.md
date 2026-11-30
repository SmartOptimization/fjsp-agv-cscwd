# Reproducibility (CSCWD 2027 FJSP–AGV, TR-LNS v9)

**Stamp:** 2026-11-29 CST Asia/Shanghai — official tables regenerated from `results/fair_v7*` and `results/fair_v4_baselines/` (algorithm unchanged from v8-final / tag `v8-final`).
**Package:** prefer the **named** PDF (CSCWD 2027 anonymity still UNKNOWN).
**Scope:** how to smoke-run the decoder / Exact and where the official numbers live. **No EasyChair submit. No merge of Maxwellabc PR #1. No force-push.**

## Honesty

- All reported \(C_{\max}\) come from a **self reimplementation** under `src/fjsp_agv/` + `scripts/`.
- **Not** official Han et al. dual-population solver code; **not** a reproduction of Jia et al. IVNDGA (the literature column is taken from their Table 6).
- Third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) (maintainer: GitHub user `aslongaslihappy`; accessed 29 Nov. 2026) is an instance-format source and a magnitude check only.
- Official method is **TR-LNS** = Travel-Aware Route-Reconstruction Large Neighborhood Search, configuration `tr_lns` (earliest-delivery decoder + job-level route reconstruction).
- Wilcoxon tests in the paper and in `scripts/fjsp_agv_fair_v7_tables.py` / `scripts/fjsp_agv_v9_consistency.py` use `zero_method="pratt"`.
- Standard deviations in the tables are **sample** standard deviations (\(n-1\)).
- Meng et al. 2025 is cited from the published abstract and a public supplement (EX72=60, EX84=101). Instance-level Table VIII optimality claims were **not** verified from the full text here; do not treat them as first proofs.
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
| Fig. 1 witnesses | `results/literature/fig1-dynamic-verified.json` | EX52 job 5 |

Regenerate the consistency report without touching CSVs:

```bash
/tmp/scipy-venv/bin/python3 scripts/fjsp_agv_v9_consistency.py
/tmp/scipy-venv/bin/python3 scripts/fjsp_agv_v9_figures.py
```

Do not overwrite `results/fair_v4*`, `fair_p0`, `fair_p1*`, `fair_v5_*`, `fair_v6_screen`, or `fair_v7*`. Leave PDF archives `docs/ieee-build/archive-2026-11-28-2137-v6/`, `archive-2026-11-29-0219-v7/`, and `archive-2026-11-29-1005-v8/` intact.

## Paper build (v9)

The v9 manuscript is an official IEEEtran conference project compiled with `pdflatex` + `bibtex` (Times/Nimbus Roman body), not tectonic/Latin Modern. Sources live under `docs/ieee-build/wip-v9/` during preparation and are promoted to `docs/ieee-build/cscwd-fjsp-agv-keyrev-named.pdf` only after a 6-page, letter, no-overfull check.
