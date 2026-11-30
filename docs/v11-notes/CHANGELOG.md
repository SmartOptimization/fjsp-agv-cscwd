# v11-final changelog (English)

Date: 2026-11-30, Asia/Shanghai. Writing, caption, figure, bibliography, and honesty revision of v10. No new algorithm and no new experimental campaign. Official 110k CSVs and the live local `results/fair_v10_timebudget/` directory were not overwritten. AutoDL was not contacted (instance already shut down; the official copy is on the box). Live v9 PDFs/zips and v10 staging were left untouched. Tags `v10` and `v11` were not created.

## Data consistency

All reported statistics were recomputed from official raw CSVs and from the AutoDL timestamped trajectories (`results/fair_v10_timebudget_autodl/runs.csv` md5 `fee3936e79d35355bd6d0205abe581d5`, 1120 unique keys, 0 errors, 0 hit_cap, 1120 trajectories). Paper 10/30/60 s numbers are trajectory cuts at T, not raw CSV walls. Every expected rounded headline matched. Full report: `docs/v11-notes/v11-data-consistency.md` and `docs/ieee-build/wip-v11/analysis/`.

Wilcoxon signed-rank tests use Pratt zeros, one-sided, on 28 instance means (60 s cuts use instance-mean RPDs). At 60 s, TR-LNS vs LNS is 6/6/16, p=0.991127. Do not claim superiority over LNS or IVNDGA.

## Fig. 1 early-time mean rule

All 1120 runs record a first feasible incumbent by 0.0215 s (all > 0). Initialization is included in the wall-time stamp. Mean RPD at time t is the unweighted mean of all 280 run-level RPDs, using the last incumbent with timestamp ≤ t. No run is dropped at any plotted time or at the 10/30/60 s cuts. The curve starts at t=0.25 s, the first 0.25 s grid point at which every run already has an incumbent; t=0 is omitted because no incumbent has been recorded yet. Fig. 1 means at 10/30/60 s match Table III exactly (delta 0). The y-axis prints "Mean RPD (%)" (the v10 figure used a literal LaTeX escape `\%`). Vector PDF, Times New Roman, pdf.fonttype 42, no Type 3.

## Fig. 2

(a) 60 s per-run RPD boxplots, 280 runs per method, inclusive quartiles used in the prose:

- GA: median 6.38%, IQR 6.32%, two Tukey outliers
- LNS: median 1.23%, IQR 4.28%
- V2: median 1.64%, IQR 4.92%
- TR-LNS: median 1.64%, IQR 4.69%

(b) Official 110k instance-mean RPD(TR-LNS) − RPD(V2), in percentage points; negative favors TR-LNS. X-axis title: "Job set, grouped by layout." Tick labels are job-set numbers 1, 2, 4, 5, 7, 8, 9, with L1–L4 group labels under each block. Counts: 15 improved / 2 ties / 11 worse, discussed in Section V-D.

The "Missed time-to-target runs are censored." sentence was deleted; hit counts at 60 s already appear in Table III (GA 35, LNS 129, V2 108, TR-LNS 115).

## Writing

- Removed CSCWD-pandering ("CSCWD research", etc.). Formal venue names remain only in the bibliography. Intro motivation is production/transport coordination; [1] is cited for Peng et al.'s hybrid flowshop and vehicle-routing contribution.
- Substantial rewrite: unstacked hyphenated adjectives, American spelling, direct wording, no official/prefix/screen/residual-snapshot log language. Contributions follow the requested natural OR style; contribution 3 does not list the seven Layout1 values. Abstract follows the requested paragraph (with FJSP, AGV, GA, LNS, RPD defined). Abbreviations defined on first use in the abstract and again in the body as needed. V1–V4 are defined in Section V-D. EX and Mk sources are stated without invented expansions. The existing Grok Bot disclosure was kept and slightly shortened to fit six pages; it remains truthful.
- Table captions shortened to the requested 5–10 word forms. Experimental protocol, RPD/Hits, ablation variants, and the mid-size ND formula were moved into the body (V-A, V-D, V-E). The Table II vs Table III distinction is stated once in V-C.
- Honesty: TR-LNS is competitive under short time budgets; conventional LNS is better at 60 s. Vehicle assignment accounts for most of the gain; route reconstruction is modest and instance-dependent.

## Bibliography

See `docs/v11-notes/v11-bibliography.md`. Kumar is printed as "M. V. Satish Kumar". The unverified "repository first posted Apr. 2026" phrase was removed (GitHub API `created_at` is 2026-04-03, recorded in the bib notes only). Brandimarte keeps Volume 41, issue 3, pages 157–183, 1993 (Crossref/publisher-deposited metadata includes issue 3). Accents render. DOIs remain in the .bib. Meng et al. Related Work now reports the Table VIII analysis claims (eight OPT instances, EX72=60, EX84=101) without a "full text not checked" apology; the IEEE HTML/PDF was not independently retrieved in this round (timeout). Primary RPD remains the Jia IVNDGA reference, with EX72=61 in the primary column and 60 as a labeled sensitivity.

## Layout

Standard IEEEtran 1.8b conference (`IEEEtran.cls` md5 `5b2e4fa15b0f7eabb840ebf67df4c0f7`), pdflatex + bibtex, NimbusRomNo9L body, US Letter, exactly 6 pages, no geometry/setspace/`enlargethispage`, no overfull boxes. Named and blind differ only in the author block.

## Leftover that did not fit in 6 pages

A fuller Grok Bot acknowledgment (explicitly naming algorithm implementation, experiment runs, and figure revision) was shortened by a clause to keep [17] on page 6. Time-to-target distributions were not added (the method-without-result sentence was deleted instead). The bulky matrix/Gantt figure was not restored. No new external competitor was added.
