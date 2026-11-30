# Official v10 60 s time-budget headlines

Source of truth: `results/fair_v10_timebudget_autodl/`
(`runs.csv` md5 `fee3936e79d35355bd6d0205abe581d5`, 1120 unique keys, 0 errors, 0 hit_cap, 1120 trajectories).
Analysis directory: `results/fair_v10_timebudget_merged/` (AutoDL copy; live local `results/fair_v10_timebudget/` was not written).
Paper numbers are 10/30/60 s cuts from timestamped incumbents, not raw CSV wall times.

## Cuts (Best RPD / Mean RPD / hits out of 280)

| Cut | GA | LNS | V2 | TR-LNS |
| --- | --- | --- | --- | --- |
| 10 s | 2.11% / 7.09% / 25 | 1.86% / 4.39% / 58 | 1.72% / 4.38% / 56 | 1.82% / 4.35% / 55 |
| 30 s | 1.35% / 6.53% / 33 | 0.89% / 2.90% / 106 | 1.23% / 3.14% / 86 | 1.19% / 3.09% / 93 |
| 60 s | 1.35% / 6.27% / 35 | 0.56% / 2.23% / 129 | 1.16% / 2.69% / 108 | 0.93% / 2.55% / 115 |

No method improves on a published Jia Table 6 value at any cut (instance-best better/tie/worse at 60 s: LNS 0/20/8, TR-LNS 0/18/10, V2 0/16/12, GA 0/17/11).

The auto-generated `fair-v10-cuts.tex` repeats end-of-run mean evals at every cut. Those end-of-run means are inflated by a few long overshoots and are **not** evals at 10 s or 30 s. The paper table omits that column. Rate-based mean evals at the cut (`evals * min(T, wall_s) / wall_s`) are approximately: 10 s GA 116k, LNS 133k, V2 129k, TR-LNS 127k; 60 s GA 698k, LNS 797k, V2 772k, TR-LNS 765k. Median end-of-run wall is about 60.00 s (GA) / 60.36 s (LNS) / 60.24 s (V2, TR-LNS); a minority of runs overshot substantially (max 605 s), but cuts use events with time at most T.

## Wilcoxon (Pratt, one-sided, 28 instance-mean RPDs)

See `wilcoxon-cuts.md`. Headline at 60 s: TR-LNS vs LNS 6/6/16, p=0.991 (does not support TR-LNS smaller). LNS vs TR-LNS p=0.0089, jobset-grouped p=0.055; comparisons are not multiplicity-corrected. At 10 s, TR-LNS vs LNS p=0.414 (14/2/12). Do not claim overall superiority of TR-LNS over LNS.

## Time-to-target (Jia Table 6; misses censored)

At the 60 s cut: GA 35/280, LNS 129/280, V2 108/280, TR-LNS 115/280.
TTT including a hit after t=60 (run overshoot): V2 111/280 (3 late), TR-LNS 116/280 (1 late), LNS 129, GA 35.
Median TTT among hits only (not a valid overall mean): GA 2.204 s, LNS 11.856 s, V2 9.994 s, TR-LNS 11.534 s.

## Figures

- `docs/ieee-build/wip-v10/figures/fig-convergence.pdf` (and copy in this directory)
- `docs/ieee-build/wip-v10/figures/fig-box-paired.pdf` (panel (b) uses official 110k instance-mean RPD(TR-LNS)−RPD(V2), not the 60 s cuts)

Official 110k headlines are unchanged: TR-LNS Best/Mean RPD 1.83%/4.48%, 0/13/15 vs Jia, 49/280 hits, Layout1 22/70, wall 7.532256 s.
