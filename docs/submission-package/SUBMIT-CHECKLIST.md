# Pre-upload checklist (human)

Updated: 2026-11-29 CST Asia/Shanghai — v9 package extras synced to the verified PDFs. Prefer named. **Do not submit from the bot.**

- [ ] Confirm anonymity on EasyChair `cscwd2027` (2027 CFP silent; prefer named; blind zip ready)
- [ ] Upload one of `cscwd2027-fjsp-agv-named.zip` (default) or the blind zip if the form requires anonymity
- [ ] Page count **6**, US Letter, IEEEtran conference, Times/Nimbus Roman body (`pdflatex` + `bibtex`), no `\enlargethispage`, no overfull boxes
- [ ] Named PDF md5 `3330b2f6cf3135033ab42ec6162ae917` (CreationDate 2026-11-29 14:57:27 CST); blind md5 `6865c6cea7be42713d66aa2da7c48469` (14:57:28 CST)
- [ ] Title: *A Travel-Aware Route-Reconstruction Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs*
- [ ] Cover and metadata paste text match the v9 abstract (formal TR-LNS definition; 4.48% same-budget mean RPD; 4.36% same-runtime mean RPD)
- [ ] Official EX tables are the fair_v7 / fair_v4_baselines numbers (not rerun for v9). Best/mean RPD vs Jia is **1.83%/4.48%**, 0 better, **13 ties**, 15 worse; hits **49/280**, Layout1 **22/70**. Same-wall-time TR-LNS: best/mean RPD **1.67%/4.36%**. Wilcoxon uses Pratt zeros; do not claim overall superiority over conventional LNS (official vs LNS p=0.308; wall-time vs V2 p=0.042 is limited evidence; jobset-grouped tests are not significant).
- [ ] Do not claim Meng Table VIII optima (full text not verified here). Do not present Layout1 CP-SAT certificates as first proofs.
- [ ] Public code at https://github.com/SmartOptimization/fjsp-agv-cscwd (tag `v9` = `61cfd75`; later packaging-only commits must not move that tag)
- [ ] Do not merge PR #1 until the author says so
- [ ] Author clicks EasyChair submit (agent must not)
