# Instance files

The jobset and layout text files under `instances/Bilge/` and `instances/Brandimarte/`
were copied from the third-party public repository

  https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs

They follow the FAST / Kumar *flexibilized* Bilge–Ulusoy family (three alternative
machines per operation), **not** the original rigid Bilge–Ulusoy jobsets.

Provenance chain (see the paper):

- Bilge and Ulusoy, *Operations Research*, 1995 (rigid jobsets and layouts)
- Kumar, Janardhana, and Rao, *Int. J. Adv. Manuf. Technol.*, 2011
  (flexibilization; typographical errors reported for jobsets 3, 6, and 10)
- FAST project tables:
  https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/
- Files actually run: the NSGA-II-FJSP-AGVs copies in this folder

We checked jobsets 1, 2, 4, 5, 7, 8, 9 and Layouts 1–4, cell by cell, against
the FAST Kumar tables (optional-machine sets, processing times, travel matrices,
two AGVs). Jobsets 03, 06, and 10 are omitted because FAST/Kumar report typographical
errors, not because a file was arbitrarily missing.

`instances/Brandimarte/` includes Mk01 and the accompanying layout from the same
third-party repository. Do **not** identify that layout with the MKT01 travel data
of Homayouni and Fontes (2021) or Jia et al. (2025).

`instances/DeroussiNorre/` is a supplementary Layout8 family used only for a
2/10 Exact note in the paper. The 2010 instance-origin workshop paper is not
cited (no verified official DOI or PDF at the time of writing).
