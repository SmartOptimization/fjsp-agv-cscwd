# Build (staged v10)

Official IEEEtran conference project compiled with **pdflatex + bibtex** (not tectonic). Body font: NimbusRomNo9L (Times). Letter, 6 pages, no `\enlargethispage`, no Overfull boxes.

- Sources: `docs/ieee-build/wip-v10/` (class IEEEtran 1.8b, md5 `5b2e4fa15b0f7eabb840ebf67df4c0f7`; `references.bib`; `fair-v10-tables.tex`; `figures/fig-convergence.pdf` and `fig-box-paired.pdf`)
- Engine: pdflatex + bibtex, three pdflatex passes after bibtex
- Named and blind differ only in the author block
