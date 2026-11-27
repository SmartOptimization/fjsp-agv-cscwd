# EX-instance literature ledger (Meng 2025, Yao 2025, Jia 2025, Homayouni 2021)

Written: 2026-11-27 22:12 CST (Asia/Shanghai).
Purpose: correct originality claims and reference values for the CSCWD 2027 FJSP–AGV paper, following the v2 review. Numbers below are only those read from a source named in the same row. Unverified claims are marked as such.

## Sources actually read

| Source | What was obtained | What was not obtained |
| --- | --- | --- |
| Meng, L., Cheng, W., Zhang, C., Gao, K., Zhang, B., and Ren, Y., “Novel CP Models and CP-Assisted Meta-Heuristic Algorithm for Flexible Job Shop Scheduling Benchmark Problem With Multi-AGV,” *IEEE Trans. Syst., Man, Cybern., Syst.*, vol. 55, no. 11, pp. 8455–8468, Nov. 2025, doi: 10.1109/TSMC.2025.3604355. | Crossref metadata (title, authors, volume/issue/pages, DOI). Semantic Scholar / IEEE abstract (quoted below). Public GitHub https://github.com/mengleilei/FJSP-AGV (clone 2026-11-27; only commit `ee10764`, one file). Advances in Engineering commentary page (secondary; not used for table numbers). | **Full PDF not obtained.** IEEE Xplore HTML/PDF and ResearchGate returned no usable full text from this box (IEEE document fetch size 0; ResearchGate 403). No arXiv copy found. **Table VIII was not read.** |
| Meng GitHub file `improved best known solutions for FJSP-AGV.docx` | Word document, 26 published solutions with machine and AGV sequences. Core properties: created 2024-09-01T11:49:00Z, last modified 2024-09-01T12:30:00Z (UTC), creator “111”. Extracted text: `docs/literature/meng-github-improved-bks.txt` and per-instance files under `docs/literature/meng-github-solutions/`. | No instance (`.txt` / travel-matrix) files in the repository. The docx is titled as improved best-known solutions; it does **not** by itself state which values were proved optimal in Table VIII. |
| Yao, Y., Liu, Q., Fu, L., Li, X., Yu, Y., Gao, L., and Zhou, W., “A Novel Mathematical Model for the Flexible Job-Shop Scheduling Problem With Limited Automated Guided Vehicles,” *IEEE Trans. Autom. Sci. Eng.*, vol. 22, pp. 7449–7462, 2025, doi: 10.1109/TASE.2024.3356255. | Crossref metadata. Abstract (quoted below). Already cited in the v2 paper as [b13]. Jia 2025 cites this work as reference [12] in related work, but Jia’s experimental tables use Homayouni–Fontes 2021 as the MILP column, not Yao’s MILP. | **Full PDF not obtained** (IEEE / Unpaywall closed / no arXiv). **The 15 proved EX instances are not identified here**, nor are their makespans, nor the exact assumptions, from the paper’s own tables. |
| Jia, H., Chen, Y., Tian, Q., Pan, D., and Yang, Y., “Critical-Path-Based Variable Neighborhood Descent for the Joint Scheduling of FJSP and AGVs,” *Mathematics*, vol. 13, no. 23, p. 3883, 2025, doi: 10.3390/math13233883. | Full OA PDF (22 pages) from `https://mdpi-res.com/d_attachment/mathematics/mathematics-13-03883/article_deploy/mathematics-13-03883.pdf?version=1764841245`, also cached earlier at `/tmp/lit/mathematics-13-03883.pdf`. Table 6 (Instance 2-1, 28 EX) and the MILP column attributed to Homayouni & Fontes 2021 [15] were read. | Jia calls all 28 IVNDGA values “optimal” and marks EX81, EX72, EX84 with “*” as new best-known in that paper. The paper does **not** present an exact-solver proof of those three values. |
| Meng, L., et al., “An Improved Genetic Algorithm for Solving the Multi-AGV Flexible Job Shop Scheduling Problem,” *Sensors*, vol. 23, no. 8, p. 3815, 2023, doi: 10.3390/s23083815. | Full OA PDF. Tables 3–4 (data set 2, including the 28 EX with *t/p* > 0.25 and the *t/p* ≤ 0.25 series). The text states that the MILP solutions in those tables “are optimal.” | This is the 2023 IGA paper, not the 2025 TSMC CP paper. |
| Homayouni, S. M., and Fontes, D. B. M. M., “Production and transport scheduling in flexible job shop manufacturing systems,” *J. Glob. Optim.*, vol. 79, no. 2, pp. 463–502, 2021, doi: 10.1007/s10898-021-00992-6. | Crossref metadata. MILP column as reprinted in Jia 2025 Table 6 and (identically for the 28 EX) in Meng 2023 Table 3. | **Full 2021 PDF not obtained** (Springer login HTML; University of Porto handle search did not surface a 2021 author-accepted PDF at the URLs tried). Values below for this paper are therefore **as tabulated by Jia 2025 and Meng 2023**, not from the 2021 PDF itself. |

### Abstracts actually read

Meng 2025 (Semantic Scholar / IEEE abstract):

> Experimental results show that the proposed CP models first prove 29 new optimal solutions and improve 27 best-known solutions. Meanwhile, DCGA-CP first proves 29 new optimal solutions and improves 32 best-known solutions for benchmark instances.

The abstract does not list the instance names. The 29 / 27 / 32 counts cover “benchmark instances” (several data sets, not only the 28 EX). They are **not** used below as per-instance facts.

Yao 2025 abstract:

> It successfully proves optimality for the most challenging instance FJSPT7 as well as 15 instances in EX benchmark.

The abstract does not list which 15 EX instances or the proved makespans.

## Instance-identity check

Mapping used in this project and in Jia 2025 Table 6 note: **EXjl = Jobset 0j + Layout l** (Kumar-flexibilized Bilge–Ulusoy, 7 job sets × 4 layouts = 28). Our files are in `data/instances/Bilge/`.

Byte-level comparison of all 11 of our Jobset/Layout files against the public NSGA-II-FJSP-AGVs dataset (`/workspace/fjsp-combo-b/baselines/NSGA-II-FJSP-AGVs/datasets/FJSP_AGVs/Bilge and Ulusoy/`, origin `https://github.com/aslongaslihappy/NSGA-II-FJSP-AGVs.git`, read-only): **identical** (MD5 match for Jobset01/02/04/05/07/08/09 and Layout1–4).

Meng 2025 GitHub contains **no instance files**, so a byte-level comparison with Meng’s own input data is impossible.

Value-level check of the two EX solutions in Meng’s GitHub docx, replayed with earliest-start evaluation under our decoder assumptions (jobs and AGVs start at depot 0; empty then loaded travel; no transport when the job is already at the assigned machine; our Layout travel matrices). Script: `scripts/fjsp_agv_replay_meng_solutions.py`.

| Published solution | Our instance | Claimed Cmax | Replayed Cmax | Transport tasks | Result |
| --- | --- | --- | --- | --- | --- |
| EX72 | Jobset07 + Layout2 (19 operations, 2 AGVs) | 60 | 60.0 | 12 (the 7 unpublished AGV-list operations are exactly the same-machine follow-ons) | **Exact match; no inconsistency flags** |
| EX84 | Jobset08 + Layout4 (20 operations, 2 AGVs) | 101 | 101.0 | 12 | **Exact match; no inconsistency flags** |

Conclusion: for EX72 and EX84, Meng’s published machine/AGV sequences are feasible on **our** instance files and attain the claimed makespans under **our** transport assumptions. This is strong evidence that those two instances, and the empty-travel / depot / same-machine-skip assumptions, match. It is **not** a byte-level proof that Meng used the same files, and it does not automatically extend to the other 26 EX instances. It does justify treating EX72 = 60 as a verified published feasible value on our model, replacing the Jia IVNDGA reference of 61, provided the citation is to the GitHub solution (and, if later confirmed from Table VIII, to the paper). EX84 = 101 already agrees with Jia’s IVNDGA value.

Assumptions we could **not** cross-check against the unread Meng/Yao full texts: number of AGVs on every EX instance, L/U depot index, whether travel is asymmetric (our layouts are asymmetric), flexibility (Kumar machine options), and whether a “virtual AGV” for same-machine consecutive operations is only a modelling device (our decoder already skips transport in that case; Meng’s EX72/EX84 sequences omit exactly those operations from the AGV lists).

## Per-instance ledger (28 EX)

Notation:

- **Jia IVNDGA**: Jia 2025, Table 6, IVNDGA column, read from the OA PDF.
- **Homayouni MILP (via Jia/Meng 2023)**: numeric entries are the MILP column in Jia Table 6, which matches Meng 2023 Table 3. Those two secondary sources state that reported MILP values are optimal. A dash means the MILP column is “–” (no valid solution in that table). **Not independently read from the 2021 PDF.**
- **Meng 2023 IGA**: Meng 2023 Table 3, IGA column.
- **Meng 2025 GitHub**: only EX72 and EX84 appear among the 26 solutions in the docx. Other EX are absent.
- **Meng 2025 Table VIII proofs**: **unread**. The review claims proofs for EX71, EX81, EX72, EX82, EX73, EX83, EX74, EX84 and an improvement of EX72 to 60. EX72 = 60 is confirmed as a feasible published solution (GitHub + replay). The optimality certificates and the other seven instance names are **not verified here**.
- **Yao 2025 MILP proofs**: abstract says 15 EX instances were proved. **Which 15, and the values, are unverified.**
- **Our CP-SAT**: Layout1 only, as used in the v2 paper (independent model, OPTIMAL on all seven Layout1 job sets).

| EX | Jobset | Layout | Jia IVNDGA | Homayouni MILP (via Jia / Meng 2023) | Meng 2023 IGA | Meng 2025 GitHub (replayed) | Our CP-SAT (Layout1) | Notes on proofs / refs |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| EX11 | Jobset01 | Layout1 | 70 | 70 (reported optimal in those tables) | 70 | — | 70 OPTIMAL | Homayouni MILP already had 70 (secondary sources). Not a first proof. |
| EX21 | Jobset02 | Layout1 | 74 | – | 74 | — | 74 OPTIMAL | No Homayouni MILP value in Jia/Meng 2023 tables. Yao/Meng 2025 proofs unverified. |
| EX41 | Jobset04 | Layout1 | 72 | – | 72 | — | 72 OPTIMAL | Same as EX21. |
| EX51 | Jobset05 | Layout1 | 59 | 59 (reported optimal) | 59 | — | 59 OPTIMAL | Homayouni MILP already had 59. |
| EX71 | Jobset07 | Layout1 | 81 | – | 81 | — | 81 OPTIMAL | Review claims Meng Table VIII proved this; **unread**. |
| EX81 | Jobset08 | Layout1 | 91* | – | 91* | — | 91 OPTIMAL | 91 already in Meng 2023 IGA (marked * there) and Jia 2025 (marked * there). Our CP-SAT independently certifies 91 under our model; **do not claim a first proof** (Yao 15 / Meng Table VIII unverified). |
| EX91 | Jobset09 | Layout1 | 82 | – | 82 | — | 82 OPTIMAL | Same caveat as EX21. |
| EX12 | Jobset01 | Layout2 | 56 | 56 (reported optimal) | 56 | — | — |  |
| EX22 | Jobset02 | Layout2 | 61 | 61 (reported optimal) | 62 | — | — | IGA did not match the MILP value in Meng 2023. |
| EX42 | Jobset04 | Layout2 | 56 | – | 56 | — | — |  |
| EX52 | Jobset05 | Layout2 | 47 | 47 (reported optimal) | 47 | — | — |  |
| EX72 | Jobset07 | Layout2 | 61* | – | 61* | **60, replayed feasible on our files** | — | Jia/Meng 2023 BKS was 61. Meng GitHub (and the review’s account of Table VIII) has 60. **Update the literature reference to 60**, cited as a published feasible solution verified on our instances; **do not call 60 a proven optimum until Table VIII is read**. |
| EX82 | Jobset08 | Layout2 | 80 | – | 80* | — | — | Review claims Meng Table VIII proved this; **unread**. |
| EX92 | Jobset09 | Layout2 | 69 | 69 (reported optimal) | 69 | — | — |  |
| EX13 | Jobset01 | Layout3 | 62 | 62 (reported optimal) | 62 | — | — |  |
| EX23 | Jobset02 | Layout3 | 67 | – | 67 | — | — |  |
| EX43 | Jobset04 | Layout3 | 61 | – | 61 | — | — |  |
| EX53 | Jobset05 | Layout3 | 52 | 52 (reported optimal) | 52 | — | — |  |
| EX73 | Jobset07 | Layout3 | 66 | – | 66 | — | — | Review claims Meng Table VIII proved this; **unread**. |
| EX83 | Jobset08 | Layout3 | 84 | – | 84* | — | — | Review claims Meng Table VIII proved this; **unread**. |
| EX93 | Jobset09 | Layout3 | 73 | – | 73 | — | — |  |
| EX14 | Jobset01 | Layout4 | 78 | 78 (reported optimal) | 78 | — | — |  |
| EX24 | Jobset02 | Layout4 | 84 | – | 84 | — | — |  |
| EX44 | Jobset04 | Layout4 | 80 | – | 80 | — | — |  |
| EX54 | Jobset05 | Layout4 | 64 | 64 (reported optimal) | 64 | — | — |  |
| EX74 | Jobset07 | Layout4 | 94 | – | 94 | — | — | Review claims Meng Table VIII proved this; **unread**. |
| EX84 | Jobset08 | Layout4 | 101* | – | 102 | **101, replayed feasible on our files** | — | Jia already has 101. GitHub 101 matches and is verified on our files. Review’s “proved in Table VIII” is **unread**. |
| EX94 | Jobset09 | Layout4 | 87 | – | 87 | — | — |  |

Homayouni MILP values present in the secondary tables: **10** of 28 (EX11, EX51, EX12, EX22, EX52, EX92, EX13, EX53, EX14, EX54). Yao’s abstract (15 EX proved) implies **five additional** EX proofs beyond those 10, but this ledger cannot name them.

## How the paper’s claims must change

1. **Do not present the Layout1 CP-SAT work, and especially EX81 = 91, as a main originality contribution or as a first optimality proof.** Reposition it as an **independent optimality verification under the model of this paper**, and as a reference for evaluating the heuristics on Layout1. Two Layout1 values (70, 59) were already reported as MILP-optimal in Jia 2025 / Meng 2023 tables of Homayouni & Fontes 2021. The other five Layout1 values coincide with published best-known figures (Jia IVNDGA / Meng 2023 IGA). Yao 2025’s abstract already claims MILP proofs for 15 EX instances; until that paper’s tables are read, it is unsafe to claim priority for any of the five.

2. **Cite Meng 2025** (DOI 10.1109/TSMC.2025.3604355; vol. 55, no. 11, pp. 8455–8468). Mention the public GitHub and the independently replayed EX72 = 60 and EX84 = 101 solutions. Do **not** attribute Table VIII proofs (EX71/81/72/82/73/83/74/84) to Meng until the table is actually read.

3. **Update the Table III / RPD reference for EX72 (Jobset07, Layout2) from 61 to 60**, after the identity/assumption check above. Leave other Jia IVNDGA references unchanged unless a later reading of Meng/Yao tables requires it. Recompute Best/Mean RPD against the updated reference set and, separately, against the unchanged Jia set, so the comparison to the v2 paper remains transparent.

4. **Use Yao 2025** for the known abstract fact (15 EX proved; FJSPT7 proved) and as related exact-method work. Do not invent which 15 or their values.

5. **Jia’s language that all 28 IVNDGA values are “optimal” should not be copied.** Those values are published heuristic bests (three of them marked as new BKS in that paper). EX72’s Jia value 61 is already superseded as a published feasible record by Meng’s GitHub 60, verified here.

## What is still needed (for the parent / a signed-in browser)

Full PDFs, if institutional access exists:

- IEEE: https://ieeexplore.ieee.org/document/11152015/ (Meng 2025). Needed: Table VIII (and any other EX result tables), the list of proved instances, the stated assumptions, and whether EX72 = 60 is marked optimal.
- IEEE: https://ieeexplore.ieee.org/document/10416690/ (Yao 2025). Needed: the table of 15 proved EX instances and their values, plus assumption statements.
- ResearchGate (author copy, if any): https://www.researchgate.net/publication/395242634_Novel_CP_Models_and_CP-Assisted_Meta-Heuristic_Algorithm_for_Flexible_Job_Shop_Scheduling_Benchmark_Problem_With_Multi-AGV
- Homayouni & Fontes 2021 official PDF, to confirm the 10 MILP values at the primary source rather than via Jia/Meng 2023.

## Other solutions in the Meng GitHub docx (not EX, recorded for mid-size follow-up)

These were extracted from the same Word file. They were **not** replayed (we do not have matching public instance files wired in this repo, and mid-size instance identity is not claimed):

MFJST09 1075; MkT03 313; MKT05 286; MKT06 288.5; MKT08 722; MKT09 632; MKT10 525; Mt10c1t 979; Mt10cct 948; Mt10xt 978; Mt10xxt 979; Mt10xxxt 963; Mt10xyt 950; Mt10xyzt 916; Setb4c9t 957; Setb4cct 943; Setb4xt 961; Setb4xxt 961; Setb4xxxt 961; Setb4xyt 948; Setb4xyzt 939; Seti5cct 1261; Seti5xxxt 1318; Seti5xyzt 1240.

If public MFJST / MKT / FJSPT instance files already used in published work can be shown to match these names, they are candidates for the review’s mid-size experiment (P1). Do not invent travel matrices.
