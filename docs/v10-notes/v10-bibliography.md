# v10 bibliography notes

IEEEtran.bst first-citation numbering is unchanged. DOIs remain in `references.bib` even when the bst does not print them.

- Jia et al. (`jia2025critical`): `3883` is the article number (Mathematics vol. 13, no. 23). The `pages` field was replaced with `note = {{Art.}~no.~3883}` so the entry renders as “Art. no. 3883” rather than a page span.
- Han et al. (`han2024dual`): `101538` is the article number (Swarm Evol. Comput. vol. 86). Same treatment: `note = {{Art.}~no.~101538}`.
- NSGA-II-FJSP-AGVs (`nsga2fjspagvs`): the GitHub API reports `created_at` 2026-04-03, so the publication year 2026 is the repository’s first-post year, not merely the access year. The note now reads “Repository first posted Apr. 2026. Accessed 29 Nov. 2026.”
- FAST (`fast2019fjspt`) keeps year 2019 with a separate access date.
- Meng et al. (2025): wording is still the published abstract plus the public supplement EX72=60 and EX84=101. Table VIII optimality claims were not independently verified from the full text in this round and must not be invented.
