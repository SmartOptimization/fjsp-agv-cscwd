# CSCWD 2027 v10 delta (2026-11-30, Asia/Shanghai)

WIP package only. Not user-delivered. Parent verifies PDFs before any send or EasyChair submit. Tag `v10` is not created in this step. Live v9 PDFs and recommended zips are unchanged.

## What changed versus the v10 WIP (and versus verified v9)

- Official 110k-evaluation tables are unchanged: TR-LNS best/mean RPD 1.83%/4.48%, 0/13/15 versus Jia Table 6, 49/280 hits, Layout1 22/70, mean wall 7.532256 s. The short T=7.532256 s / cap 300000 study is still reported separately (TR-LNS 1.67%/4.36%, 59/280).
- New unified 60 s trajectory campaign (AutoDL, 1120 runs, safety cap 10,000,000, cap never bound). Paper Table III and Figs. 1–2 use 10/30/60 s cuts from timestamped incumbents. At 60 s: LNS 0.56%/2.23% (129/280 hits), TR-LNS 0.93%/2.55% (115/280), V2 1.16%/2.69% (108/280), GA 1.35%/6.27% (35/280). No cut improves on a published IVNDGA value. Wilcoxon (Pratt) does not support overall superiority of TR-LNS over LNS.
- Section V-C and the conclusion state that result honestly. Official method remains verified TR-LNS; VND/CTR are not promoted.
- Fig. 1 (old EX52 matrix+Gantt) stays deleted. New figures are mean-RPD versus wall time and a 60 s boxplot plus the official 110k TR-LNS versus V2 paired difference.

## Build

pdflatex + bibtex, IEEEtran 1.8b conference (`IEEEtran.cls` md5 `5b2e4fa15b0f7eabb840ebf67df4c0f7`), Times/NimbusRomNo9L body, US Letter, 6 pages, no geometry, no setspace, no `\enlargethispage`.
