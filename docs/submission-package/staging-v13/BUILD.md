# Build (staged v13)

Official IEEEtran conference project compiled with **pdflatex + bibtex** (not tectonic). Body font: NimbusRomNo9L (Times). Letter, 6 pages, no `\enlargethispage`, no geometry, no setspace.

- Sources: `docs/ieee-build/wip-v13/` (class IEEEtran 1.8b, md5 `5b2e4fa15b0f7eabb840ebf67df4c0f7`; `references.bib`; `fair-v13-tables.tex`; `figures/fig-convergence.pdf` and `fig-box-paired.pdf`)
- Engine: pdflatex + bibtex, three pdflatex passes after bibtex
- Named and blind differ in the author block, PDF metadata, and acknowledgment (named has funding only, ending after Grant 2025JCYJ021; blind has no ACK section)
