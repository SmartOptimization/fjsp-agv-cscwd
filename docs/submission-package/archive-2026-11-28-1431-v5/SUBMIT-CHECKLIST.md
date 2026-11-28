# Pre-upload checklist (human)

Prepared: 2026-11-05 23:59:57 CST  
Updated: 2026-11-28 14:31:40 CST Asia/Shanghai (6-page v5: official method remains verified v4 `tr_lns`; prefer named; no submit; code URL published)

- [ ] Confirm anonymity on EasyChair `cscwd2027` (**2027 CFP silent → UNKNOWN**; series prior CSCWD 2026 = **single-blind/named** → **prefer named**; blind zip ready)
- [ ] Upload **one** of:
  - `cscwd2027-fjsp-agv-named.zip` → use **named** PDF (**default recommendation**)
  - `cscwd2027-fjsp-agv-blind.zip` → use blind PDF (only if form requires anonymity)
- [ ] Page count **6** ≤ 6, US Letter, no `\enlargethispage`, no overfull boxes
- [x] EasyChair cover paste text ready: `easychair-cover-text.md` (**draft only — NOT submitted**)
- [x] Metadata draft complete for both modes: `easychair-metadata.md`
- [ ] Abstract/keywords from cover/metadata (method name **TR-LNS**; same-budget 110k / 10 seeds on 28 EX; mid-size uses 2 AGVs, 110k, 5 seeds)
- [ ] Main EX tables are the fair-v4 numbers in `fair-v5-tables.tex` (not rerun). J08 proposed best at this budget is **97**; certified 91 is not attributed to TR-LNS. Jia IVNDGA is the primary literature column. Best/mean RPD vs Jia is 1.51% (4.20%), 0 better, 17 ties, 11 worse.
- [ ] Table II is the $2\times 2$ ablation. Most of the mean-RPD gain is from earliest-delivery assignment (V2); the job-route operator is a modest Best-RPD / Layout1 hit-rate edge and is not a clearer mid-size advantage. A Layout1 flag screen did not promote a new official method. Do not claim SOTA. No Han numerical claim; third-party NSGA is format-only; Jia 2025 wording uses the published $|F_a+t-R_j|$ rule; Meng Table VIII and Yao’s 15 EX instances remain unread — do not write that Meng proved those instances optimal.
- [ ] **Do not merge** `Maxwellabc/fjsp-agv-cscwd` PR #1 until the author says so
- [ ] Author clicks EasyChair submit (agent must not)
- [x] Source code published at https://github.com/SmartOptimization/fjsp-agv-cscwd (public; real URL in the paper)

- [x] Bibliography hygiene (2026-11-27): every numbered entry previously rechecked on Crossref; CSCWD cites remain [2] Lv 2024 and [16] Peng 2025. Deroussi–Norre 2010 still not added (no Crossref DOI / official PDF).
