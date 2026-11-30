# Changelog — v13-final (2026-11-30, Asia/Shanghai)

Revision of the already-sent v12-final named paper. Staged only under `docs/ieee-build/wip-v13/` and `docs/submission-package/staging-v13/`. Live v9 PDFs/zips and the sent v12 files under `docs/ieee-build/wip-v12/` were not overwritten. No EasyChair submit, no PR#1 merge, no force-push, no new tag, tag `v9` unmoved.

## User requests (t41u)

1. Verify that the public GitHub reproduction package is complete and up to date; ff-push any missing or stale paper files.
2. Delete the last two Acknowledgment sentences (Grok Bot assistance and author responsibility). Keep only the funding paragraph on the named PDF; drop the ACK heading from the blind PDF because funding is identifying and nothing else remains.
3. Bold the best value in each comparable metric of Tables I–VI, including when conventional LNS or V2 is best.
4. Recompute every headline from the official raw CSVs/trajectories and fix any contradiction.
5. Confirm that every figure, table, and algorithm is cited and explained in the body.
6. Independently re-check all 17 references.

## What changed in the paper

- Named ACK now ends after Grant 2025JCYJ021. The two AI sentences are gone. “Grok Bot” does not appear anywhere in the paper.
- Blind version has no Acknowledgment section (and no funding).
- Tables I–VI use `\textbf` on the best value of each comparable metric (lowest Best/Mean RPD, highest Hits, etc.). Honest losers are bolded when they win: Table I Hits = LNS 54/280; Table III 30 s and 60 s all three metrics = LNS; Table III 10 s Best RPD = V2, Hits = LNS; Table IV L1 hits = V2 23/70, Time = V3 7.41; Table V escapes/rate = V2; Table VI ND = LNS 0.50, and several per-instance Best/Mean cells including GA and LNS wins. Table II does not bold Wall/Evals (all methods overshoot T).
- No official 110k or 60 s number was changed (consistency pass; see `v13-data-consistency.md`).
- Bibliography fields were left unchanged (`v13-bibliography-check.md`).
- No new figures. No new experiments.

## Build

pdflatex + bibtex, official IEEEtran 1.8b (`IEEEtran.cls` md5 `5b2e4fa15b0f7eabb840ebf67df4c0f7`), 6 pages US Letter 612×792, NimbusRomNo9L Type 1 body, Times New Roman in figures, no Type 3, no geometry/setspace/`enlargethispage`.

Removing the AI sentences freed a few lines on the named last page. That space was not needed for overflow; the last page is simply cleaner (ACK stays in the left column and ends after the grant). No leftover squeeze from v12 was restored.

## Untouched

Live named PDF md5 `3330b2f6cf3135033ab42ec6162ae917`; live named zip md5 `d375a13c4a4c78aa1918c0536c03a99d`; sent v12 named PDF md5 `7709a864fb34db91c22169ae71c7c003`. Official TR-LNS code, AutoDL, PID 183325, and `results/fair_v10_timebudget/` were not touched.
