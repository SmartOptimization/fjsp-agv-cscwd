# EasyChair form fields (draft — not submitted)

**Prepared:** 2026-11-28 10:57:45 CST Asia/Shanghai — abstract synced to the official 6-page v4 paper (TR-LNS)

## Title
A Travel-Aware Large Neighborhood Search with Job-Level Route Reconstruction for Flexible Job Shop Scheduling with AGVs

## Authors

### Named submission (recommended default)
1. Junwen Ding — Huazhong University of Science and Technology (HUST), China — corresponding

### Blind submission (only if EasyChair requires anonymity)
- Upload `cscwd-fjsp-agv-blind.pdf` (authors stripped in PDF).
- Omit identifying author/affiliation fields per form instructions.

## Keywords
flexible job shop, automated guided vehicle, large neighborhood search, job-level route reconstruction, makespan

## Abstract (paste)
The flexible job shop scheduling problem with automated guided vehicles (FJSP–AGV) couples operation sequencing, machine selection, and vehicle assignment: a locally shorter processing time can be cancelled by empty travel or contention for a scarce vehicle. This paper proposes a travel-aware large neighborhood search with job-level route reconstruction (TR-LNS). A two-layer encoding (S,M) represents the operation sequence and the machine route. Each required transport is assigned, in the decoder, to the vehicle that can finish delivery earliest. The distinctive neighborhood reconstructs the machine route of one job, preferably a job on the transport-aware critical path, and scores candidate routes by the makespan of the complete schedule. On 28 Kumar-flexibilized Bilge–Ulusoy instances, with a budget of 110,000 evaluations over ten seeds, TR-LNS attains a best (mean) relative percentage deviation of 1.51% (4.20%) from the published IVNDGA values, tying 17 of 28 instance bests and improving on none, and matches 23 of 70 independently verified Layout1 optima. A 2×2 ablation shows that most of the mean-RPD reduction relative to a position-based predecessor already appears with earliest-delivery assignment alone; the job-level route operator adds a modest gain in best RPD and Layout1 hit rate. Under the same decoder, a conventional LNS and a genetic algorithm reach 1.87% (4.59%) and 2.11% (7.12%). Source code and instance files are available at https://github.com/SmartOptimization/fjsp-agv-cscwd.

## Topics / track
Regular paper (default). Likely topic tags if offered: Collaboration technology applications; Cyber-physical systems / Industry 4.0; Collaborative computing. Special-session fit **UNKNOWN** — confirm on EasyChair.

## Conflicts
Fill manually on EasyChair (not automated here).

## Anonymity decision aid
- CSCWD **2027** CFP/submission: **UNKNOWN** (no wording). Sources: submission.html, CSCWD2027CFP.pdf, site home.
- CSCWD **2026** prior: **single-blind / named** — https://fyust.edu.cn/gjhyqk/cscwd2026/index.html
- Default action: upload **named** PDF unless form says blind.

## PDF to upload
- Named: `cscwd-fjsp-agv-named.pdf` (6 pages letter, CreationDate 2026-11-28 10:57:45 CST Asia/Shanghai, md5 `d6d0d58f122c7789f27ffe1e1286caea`)
- Blind fallback: `cscwd-fjsp-agv-blind.pdf` (6 pages letter, CreationDate 2026-11-28 10:57:46 CST Asia/Shanghai, md5 `868b7c4abca806b248ab1fedb3296010`)

## Code / instances
https://github.com/SmartOptimization/fjsp-agv-cscwd (public)
FAST tables: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/

## Still human-only
- EasyChair submit click
- Conflicts
- Do not merge Maxwellabc/fjsp-agv-cscwd PR #1
