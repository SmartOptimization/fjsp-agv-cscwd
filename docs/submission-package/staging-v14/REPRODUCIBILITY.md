# Reproducibility (CSCWD 2027 FJSP–AGV, TR-LNS v14-final staging)

**Stamp:** 2026-11-30 CST Asia/Shanghai — official tables recomputed from `results/fair_v7*`, `results/fair_v4_baselines/`, and `results/fair_v10_timebudget_autodl/` (algorithm unchanged). Staged paper: `docs/ieee-build/wip-v14/`.
**Package:** prefer the **named** PDF (CSCWD 2027 anonymity still UNKNOWN).
**Scope:** how to smoke-run the decoder / Exact and where the official numbers live. **No EasyChair submit. No merge of Maxwellabc PR #1. No force-push.**

## Honesty

- All reported \(C_{\max}\) come from a **self reimplementation** under `src/fjsp_agv/` + `scripts/`.
- **Not** official Han et al. dual-population solver code; **not** a reproduction of Jia et al. IVNDGA (the literature column is taken from their Table 6).
- Third-party [NSGA-II-FJSP-AGVs](https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs) (maintainer: GitHub user `aslongaslihappy`; accessed 30 Nov. 2026) is an instance-format source and a magnitude check only.
- Official method is **TR-LNS** = Travel-Aware Route-Reconstruction Large Neighborhood Search, configuration `tr_lns` (earliest-delivery decoder + job-level route reconstruction).
- Wilcoxon tests use `zero_method="pratt"` and are not corrected for multiple comparisons.
- Reported Best and Mean RPD values are equally weighted over the 28 instances.
- Standard deviations in the tables are **sample** standard deviations (\(n-1\)).
- Meng et al. 2025 report, in the analysis following Table VIII, optimality proofs for EX71, EX81, EX72, EX82, EX73, EX83, EX74, and EX84, with EX72=60 and EX84=101. Those claims are quoted from that analysis; they are not first proofs by this work. Jia Table 6 remains the unified historical IVNDGA RPD reference (EX72=61 in the primary column).
- Diagnostic route-escape improvements are **not** folded into official tables.
- At the 60 s cut, conventional LNS attains a lower mean RPD than TR-LNS. The paper does not claim overall superiority over LNS or IVNDGA.

Recompute paper statistics (does not overwrite official CSVs):

```bash
python scripts/fjsp_agv_v14_consistency_and_figures.py
```

Official raw results: `results/fair_v7/`, `results/fair_v4_baselines/`, `results/fair_v7_ablation/`, `results/fair_v7_walltime/`, `results/fair_v7_midsize/`, `results/v7_diag/`, `results/fair_v10_timebudget_autodl/` (`runs.csv` md5 `fee3936e79d35355bd6d0205abe581d5`).
