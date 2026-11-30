# v13 independent bibliography check

Checked 2026-11-30 (Asia/Shanghai) against Crossref (`https://api.crossref.org/works/{doi}`), the GitHub API, and the FAST project page. All 17 keys in `docs/ieee-build/wip-v13/references.bib` exist and are cited in the body. No bibliographic field already verified in v11/v12 was changed. There is no “first posted Apr. 2026” wording in the paper.

## DOI articles (15) — Crossref

| Key | Existence | Volume / issue / pages or article no. | Year / month | Notes |
|---|---|---|---|---|
| han2024dual | DOI 10.1016/j.swevo.2024.101538 | Swarm Evol. Comput. vol. 86, Art. no. 101538 | Apr. 2024 | Crossref `article-number` 101538. Keep Art. no. 101538. |
| berterottiere2024flexible | 10.1016/j.ejor.2023.07.036 | Eur. J. Oper. Res. 312(3) 890–909 | Feb. 2024 | Authors: Lucas Berterottière, Stéphane Dauzère-Pérès, Claude Yugma. Accents kept. |
| bilge1995time | 10.1287/opre.43.6.1058 | Oper. Res. 43(6) 1058–1070 | Dec. 1995 | Authors: Ümit Bilge, Gündüz Ulusoy. |
| brandimarte1993routing | 10.1007/bf02023073 | Ann. Oper. Res. 41(3) 157–183 | Sept. 1993 | Crossref issue 3, pages 157–183. Keep issue 3 (some databases list 1/4). |
| ulusoy1997genetic | 10.1016/s0305-0548(96)00061-5 | Comput. Oper. Res. 24(4) 335–351 | Apr. 1997 | Funda Sivrikaya-Şerifoğlu; Ümit Bilge. Accents kept. |
| deroussi2008simple | 10.1080/00207540600818286 | Int. J. Prod. Res. 46(8) 2143–2164 | Apr. 2008 | |
| zhang2012genetic | 10.1016/j.cor.2011.10.007 | Comput. Oper. Res. 39(7) 1713–1723 | Jul. 2012 | |
| kumar2011simultaneous | 10.1007/s00170-010-2820-2 | Int. J. Adv. Manuf. Technol. 53(1-4) 339–351 | 2011 | Crossref lists first author as “M. V. Satish Kumar” (keep this form; do not use “M. Vinoth Kumar”). Crossref `issued` is 2010-08-11 (online first); the formal volume year 2011 is kept, as in v11/v12. |
| homayouni2021production | 10.1007/s10898-021-00992-6 | J. Glob. Optim. 79(2) 463–502 | Feb. 2021 | |
| jia2025critical | 10.3390/math13233883 | Mathematics 13(23), Art. no. 3883 | Dec. 2025 | Crossref page/title 3883; keep Art. no. 3883. Issued 2025-12-04. |
| yao2025novel | 10.1109/tase.2024.3356255 | IEEE Trans. Autom. Sci. Eng. vol. 22, 7449–7462 | 2025 | No issue in Crossref; none in the bib. |
| xin2024simultaneous | 10.1109/tase.2023.3301656 | IEEE Trans. Autom. Sci. Eng. 21(3) 4753–4767 | Jul. 2024 | |
| li2025realtime | 10.1109/tsmc.2024.3520381 | IEEE Trans. Syst., Man, Cybern., Syst. 55(3) 2120–2132 | Mar. 2025 | |
| peng2025hybrid | 10.1109/cscwd64889.2025.11033626 | Proc. IEEE 28th CSCWD, pp. 1319–1325 | May 2025 | Compiegne, France. |
| meng2025cp | 10.1109/TSMC.2025.3604355 | IEEE Trans. Syst., Man, Cybern., Syst. 55(11) 8455–8468 | Nov. 2025 | |

## Non-DOI entries (2)

- **nsga2fjspagvs.** Public GitHub repository https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs exists (API 200). `created_at` 2026-04-03, `pushed_at` 2026-06-13. Bib year 2026 with note “accessed 30 Nov. 2026”. The paper does **not** add a “first posted Apr. 2026” phrase.
- **fast2019fjspt.** URL https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/ returns HTTP 200 and discusses FJSPT / FAST / Brandimarte / Kumar instances. Year 2019, accessed 30 Nov. 2026. No DOI (project website).

## Accents and IEEE typography in the compiled named PDF

Berterottière, Dauzère-Pérès, Şerifoğlu, and Ümit Bilge appear with the intended accents. Kumar remains “M. V. Satish Kumar”. Jia “Art. no. 3883”. Han “Art. no. 101538”. Brandimarte Vol. 41, no. 3, pp. 157–183, Sep. 1993.

**Result:** all 17 references are real and the v13 `.bib` metadata is left unchanged.
