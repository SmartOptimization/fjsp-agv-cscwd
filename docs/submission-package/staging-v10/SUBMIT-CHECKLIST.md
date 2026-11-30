# Pre-upload checklist (human) — staged v10

Updated: 2026-11-30 CST Asia/Shanghai — staged v10 from the official AutoDL 60 s campaign. Prefer named. **Do not submit from the bot.** Parent must verify PDFs before any send.

- [ ] Confirm anonymity on EasyChair `cscwd2027` (prefer named; blind zip ready)
- [ ] Upload one of `cscwd2027-fjsp-agv-named.zip` (default) or the blind zip if the form requires anonymity
- [ ] Page count **6**, US Letter, IEEEtran conference, Times/Nimbus Roman body (`pdflatex` + `bibtex`), no `\enlargethispage`, no overfull boxes
- [ ] Named PDF md5 `23ffe3ec83ebf08718fb98b5a07f0357` (CreationDate 2026-11-30 13:32:35 CST); blind md5 `a67416acc6790f6989313efe612e400e` (13:32:37 CST)
- [ ] Official 110k EX tables unchanged: best/mean RPD vs Jia **1.83%/4.48%**, 0/13/15, hits **49/280**, Layout1 **22/70**. Same-wall-time TR-LNS: **1.67%/4.36%**. The 10/30/60 s table is a separate experiment; at 60 s LNS mean RPD is lower than TR-LNS; do not claim overall superiority over LNS.
- [ ] Wilcoxon uses Pratt zeros.
- [ ] Do not claim Meng Table VIII optima. Do not present Layout1 CP-SAT certificates as first proofs.
- [ ] Tag `v10` is created only after parent verification. Tags `v9` and `v8-final` must stay put.
- [ ] Do not merge PR #1 until the author says so
- [ ] Author clicks EasyChair submit (agent must not)
