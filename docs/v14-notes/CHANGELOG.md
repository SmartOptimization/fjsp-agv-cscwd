# Changelog — v14-final (2026-11-30, Asia/Shanghai)

Small pre-submission checks and wording adjustments on v13-final. Staged only under `docs/ieee-build/wip-v14/` and `docs/submission-package/staging-v14/`. The already-sent v13 named PDF (`docs/ieee-build/wip-v13/cscwd-fjsp-agv-keyrev-named.pdf`, md5 `30c0914ca79595b6d2716b3fe66fedb4`) was left unchanged, as were live v9 PDFs/zips. No EasyChair submit, no PR#1 merge, no force-push, no new tag, tag `v9` unmoved.

The paper was not rewritten. Experiments, figures, tables, symbols, and official numbers were not reorganized.

## Wording (item 3)

- “used only in a sensitivity” → “used only in a sensitivity analysis”
- “currently sit on the critical path” → “are currently on the critical path”
- “cheaper instances receive more than 110,000 evaluations and slower ones fewer” → “instances that evaluate more quickly receive more than 110,000 evaluations and slower instances receive fewer”
- “leftover budget” in Algorithm 2 → “remaining budget”

## Data (item 4)

Recomputed from the official 110k CSVs and official AutoDL 60 s set. All headlines match; no number was changed. See `v14-data-consistency.md`.

## Clarifications (item 5)

- Best/Mean RPD are equally weighted over the 28 instances (best-run RPD; RPD of the instance-mean makespan).
- Table V: the 358 denominator is the number of unique residual-above-reference snapshots.
- Mid-size runs use two AGVs; the third FAST header field is average flexibility, not the AGV count; table column \(m\) is the number of machines.
- Wilcoxon tests are not corrected for multiple comparisons (one clause in Experimental Settings).

## Citations (item 6)

Fig. 1, Fig. 2(a), Fig. 2(b), Tables I–VI, and Algorithms 1–2 remain cited and explained. No figure/table structure, width, or caption change.

## Bibliography (item 7)

Peng et al. [1] booktitle restored to the official short form “Proc. IEEE 28th Int. Conf. Comput. Supported Cooperative Work in Design (CSCWD)” (Crossref/IEEE name is the 2025 28th International Conference on Computer Supported Cooperative Work in Design (CSCWD)). NSGA-II-FJSP-AGVs [16] year 2026 was checked against the GitHub `created_at` (2026-04-03) and left unchanged; access date remains 30 Nov. 2026. No other reference was replaced or casually edited. See `v14-bibliography-check.md`.

## Symbols (item 8)

No symbol changes.

## Public repo (item 9)

README now describes this v14 package. Tool-assistance statements were removed from tracked source and markdown files. Historical archived PDFs (including live v9 and sent v11–v13) were not regenerated and may still typographically show an older acknowledgment. Third-party licenses remain noted; MIT covers original code only.
