# v11 bibliography verification

Rechecked 2026-11-30. DOIs remain in `references.bib`. IEEEtran.bst decides whether they print.

- [1] Peng et al., 2025, DOI 10.1109/CSCWD64889.2025.11033626 — unchanged; cited for the hybrid flowshop / vehicle-routing contribution, not because of the venue.
- [5] / printed [3] Kumar et al.: Springer form kept as `{M. V. Satish Kumar}` so IEEEtran does not abbreviate Satish to S. PDF prints "M. V. Satish Kumar, R. Janardhana, and C. S. P. Rao".
- [16] NSGA-II-FJSP-AGVs: deleted "Repository first posted Apr. 2026." Kept repository name, URL, year 2026, and access date 30 Nov. 2026. Independent check of the GitHub API on 2026-11-30: `created_at` is 2026-04-03T08:41:42Z. That date is recorded here only; it is not stated in the paper.
- [17] Brandimarte: Volume 41, pages 157–183, 1993. Crossref (publisher-deposited metadata) also lists issue 3 (published-print 1993-09). Springer's citation BibTeX endpoint returned HTTP 500 in this round, so issue 3 is kept from Crossref rather than guessed. DOI 10.1007/BF02023073 remains in the .bib.
- Accents: Berterottière, Dauzère-Pérès, Şerifoğlu (Turkish ğ via `{\u{g}}`), Ümit Bilge — checked in the compiled PDF.
- Jia Art. no. 3883 and Han Art. no. 101538 unchanged. Numbering is citation order via IEEEtran.bst and matches in-text citations.
- Meng et al. (DOI 10.1109/TSMC.2025.3604355; vol. 55, no. 11, pp. 8455–8468, Nov. 2025): IEEE Xplore and ResearchGate fetches timed out from this box, so Table VIII cells were not independently re-read as a PDF. The Related Work uses only the stated Table VIII analysis facts (OPT reported for EX71, EX81, EX72, EX82, EX73, EX83, EX74, EX84, with EX72=60 and EX84=101). No other Meng table cells were invented. EX72=60 was previously replayed as feasible on the instance files used here. Primary RPD still uses the Jia IVNDGA reference (EX72=61), clearly labeled; 60 appears only in a sensitivity.
