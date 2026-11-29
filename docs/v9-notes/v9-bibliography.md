# v9 bibliography verification report

Date: 2026-11-29 (Asia/Shanghai). Style: `\bibliographystyle{IEEEtran}` + `\bibliography{references}` so numbers follow first-citation order. The v8 manual `thebibliography` started the introduction at [15]; in v9 the first citation is Peng et al. (CSCWD 2025), which is therefore [1].

All 17 entries are cited in the body. Journal names use standard IEEE abbreviations. Lab-log `note` fields (“Crossref verified…”) were removed from the printed bibliography.

## Entries

| Key | First-cite no. (approx.) | Verification |
|---|---|---|
| peng2025hybrid | [1] | Metadata in `references.bib` matches the v8 Crossref check (2026-11-27): Peng, Zhang, Shen, Deng; CSCWD 2025, Compiegne, pp. 1319–1325, DOI 10.1109/CSCWD64889.2025.11033626. |
| homayouni2021production | [2] | Crossref 2026-11-29: *J. Glob. Optim.*, vol. 79, no. 2, pp. 463–502, 2021, DOI 10.1007/s10898-021-00992-6. |
| jia2025critical | [3] | Crossref 2026-11-29: *Mathematics*, vol. 13, no. 23, Art. 3883, 2025, DOI 10.3390/math13233883. |
| bilge1995time | [4] | Crossref 2026-11-29: *Oper. Res.*, vol. 43, no. 6, pp. 1058–1070, 1995, DOI 10.1287/opre.43.6.1058. |
| kumar2011simultaneous | [5] | v8 Crossref 2026-11-27: *Int. J. Adv. Manuf. Technol.*, vol. 53, nos. 1–4, pp. 339–351, 2011 (online 2010-08-11), DOI 10.1007/s00170-010-2820-2. (A wrong DOI queried on 2026-11-29 returned a different paper; the bib keeps the previously verified Kumar DOI.) |
| fast2019fjspt | [6] | Formal FAST FJSPT database, https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/ ; accessed 29 Nov. 2026. |
| ulusoy1997genetic | [7] | v8 Crossref 2026-11-27: *Comput. Oper. Res.*, vol. 24, no. 4, pp. 335–351, 1997, DOI 10.1016/s0305-0548(96)00061-5. Crossref 2026-11-29 returned 404 for a mistyped DOI suffix (`…61-6`). |
| deroussi2008simple | [8] | v8 Crossref 2026-11-27: *Int. J. Prod. Res.*, vol. 46, no. 8, pp. 2143–2164, 2008, DOI 10.1080/00207540600818286. A 2026-11-29 query was rate-limited (HTTP 429). |
| zhang2012genetic | [9] | Crossref 2026-11-29: *Comput. Oper. Res.*, vol. 39, no. 7, pp. 1713–1723, 2012, DOI 10.1016/j.cor.2011.10.007 (initials only in Crossref). |
| berterottiere2024flexible | [10] | v8 Crossref 2026-11-27: *Eur. J. Oper. Res.*, vol. 312, no. 3, pp. 890–909, Feb. 2024, DOI 10.1016/j.ejor.2023.07.036. A 2026-11-29 query with a wrong DOI (`.003`) hit a different paper; the bib keeps `.036`. |
| yao2025novel | [11] | v8 Crossref 2026-11-27: *IEEE Trans. Autom. Sci. Eng.*, vol. 22, pp. 7449–7462, 2025, DOI 10.1109/TASE.2024.3356255. |
| meng2025cp | [12] | Crossref 2026-11-29: Meng, Cheng, Zhang, Gao, Zhang, Ren; *IEEE Trans. Syst., Man, Cybern., Syst.*, vol. 55, no. 11, pp. 8455–8468, Nov. 2025, DOI 10.1109/TSMC.2025.3604355. **Full text / Table VIII was not read** (ResearchGate and IEEE Xplore fetches timed out or failed). The paper cites the published abstract and the public GitHub supplement only. |
| xin2024simultaneous | [13] | v8 Crossref 2026-11-27: *IEEE Trans. Autom. Sci. Eng.*, vol. 21, no. 3, pp. 4753–4767, July 2024, DOI 10.1109/TASE.2023.3301656. |
| li2025realtime | [14] | v8 Crossref 2026-11-27: *IEEE Trans. Syst., Man, Cybern., Syst.*, vol. 55, no. 3, pp. 2120–2132, Mar. 2025, DOI 10.1109/TSMC.2024.3520381. |
| han2024dual | [15] | Crossref 2026-11-29: *Swarm Evol. Comput.*, vol. 86, Art. 101538, 2024, DOI 10.1016/j.swevo.2024.101538. |
| nsga2fjspagvs | [16] | Live GitHub repo https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs ; maintainer GitHub user `aslongaslihappy`; accessed 29 Nov. 2026. |
| brandimarte1993routing | [17] | Crossref 2026-11-29: *Ann. Oper. Res.*, **vol. 41, no. 3**, pp. 157–183, 1993, DOI 10.1007/bf02023073. |

Lv et al. (CSCWD 2024 dynamic rescheduling) remains deleted; it is not discussed.

## Meng 2025 full-text status (do not invent Table VIII)

- ResearchGate page fetch: timeout / blocked in this environment.
- IEEE Xplore document 11152015 / stamp: timeout or HTTP error; no PDF in `docs/literature/`.
- GitHub https://github.com/mengleilei/FJSP-AGV : public, contains a docx of improved BKS already extracted locally (`docs/literature/meng-github-improved-bks.txt` and solution files). Independently replayed feasible records used in the paper: EX72=60, EX84=101 (EX84 already equals Jia Table 6).
- Crossref metadata for the article (authors, volume 55(11), pages 8455–8468, DOI) was verified.
- The reviewer’s account of Table VIII optimality proofs for EX71/81/72/82/73/83/74/84 was **not** independently read from the full text. The paper does not copy those OPT claims and does not treat any of them as first proofs.
