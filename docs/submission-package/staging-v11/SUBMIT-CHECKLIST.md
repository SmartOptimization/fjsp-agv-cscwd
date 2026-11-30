# Pre-upload checklist (human) — staged v11-final

Updated: 2026-11-30 CST Asia/Shanghai — staged v11 from official existing data (no new campaign). Prefer named. **Do not submit from the bot.** Parent must verify PDFs before any send.

- [ ] Confirm anonymity on EasyChair `cscwd2027` (prefer named; blind zip ready)
- [ ] Upload one of `cscwd2027-fjsp-agv-named.zip` (default) or the blind zip if the form requires anonymity
- [ ] Page count **6**, US Letter, IEEEtran conference, Times/Nimbus Roman body (`pdflatex` + `bibtex`), no `\enlargethispage`, no overfull boxes
- [ ] Named PDF md5 `39478605238cfc940f6d71e875133fa6` (CreationDate 2026-11-30 16:05:06 CST, Asia/Shanghai); blind md5 `75d8461f3ac375869e38dc776129eae1` (16:05:08 CST)
- [ ] Official 110k EX tables unchanged: best/mean RPD vs Jia **1.83%/4.48%**, 0/13/15, hits **49/280**, Layout1 **22/70**. Same-wall-time TR-LNS: **1.67%/4.36%**. At 60 s, LNS mean RPD is lower than TR-LNS; do not claim overall superiority over LNS or IVNDGA.
- [ ] Wilcoxon uses Pratt zeros.
- [ ] Related Work reports Meng et al.'s Table VIII analysis claims (eight OPT instances; EX72=60, EX84=101) and still uses Jia as the unified IVNDGA RPD reference. Do not present Layout1 CP-SAT certificates as first proofs.
- [ ] Tag `v11` is created only after parent verification. Tags `v9` and `v8-final` must stay put. Do not create or move `v10`.
- [ ] Do not merge PR #1 until the author says so
- [ ] Author clicks EasyChair submit (agent must not)
