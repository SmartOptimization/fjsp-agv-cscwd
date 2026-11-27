# EasyChair form fields (draft — not submitted)

**Prepared:** 2026-11-28 00:44:11 CST Asia/Shanghai — abstract synced to the official 6-page v3 paper (`tj_lns_dyn_route`)

## Title
A Travel-Aware Joint-Repair Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs

## Authors

### Named submission (recommended default)
1. Junwen Ding — Huazhong University of Science and Technology (HUST), China — corresponding

### Blind submission (only if EasyChair requires anonymity)
- Upload `cscwd-fjsp-agv-blind.pdf` (authors stripped in PDF).
- Omit identifying author/affiliation fields per form instructions.

## Keywords
flexible job shop, automated guided vehicle, large-neighborhood search, joint machine-AGV repair, makespan, CSCWD

## Abstract (paste)
The flexible job shop scheduling problem with automated guided vehicles (FJSP–AGV) requires interdependent decisions on operation sequencing, machine selection, and vehicle assignment. Because a machine choice changes both processing time and the empty and loaded travel that must precede it, a neighborhood that adjusts only one of these decisions can become trapped. This paper presents a travel-aware joint-repair large neighborhood search (TJ-LNS). From the critical path of a decoded schedule, the algorithm jointly repairs machine assignments of bottleneck operations, assigns each transport to the vehicle that can finish delivery earliest, and, in the official configuration, reconstructs the machine route of a selected job. On 28 Kumar-flexibilized Bilge–Ulusoy instances, with a common dynamic assignment and a budget of 110,000 evaluations over ten seeds, TJ-LNS attains six of the seven Layout1 optima independently verified here by CP-SAT (23 of 70 runs), compared with 19 for a conventional LNS and 10 for a genetic algorithm. The best TJ-LNS value matches 15 of the 28 published IVNDGA figures of Jia et al. and remains strictly above the other 13, with a best (mean) relative deviation of 1.60% (5.06%), or 1.67% (5.12%) when the Jobset07/Layout2 reference is the later published feasible record of 60. Source code and instance files are available at https://github.com/SmartOptimization/fjsp-agv-cscwd.

## Topics / track
Regular paper (default). Likely topic tags if offered: Collaboration technology applications; Cyber-physical systems / Industry 4.0; Collaborative computing. Special-session fit **UNKNOWN** — confirm on EasyChair.

## Conflicts
Fill manually on EasyChair (not automated here).

## Anonymity decision aid
- CSCWD **2027** CFP/submission: **UNKNOWN** (no wording). Sources: submission.html, CSCWD2027CFP.pdf, site home.
- CSCWD **2026** prior: **single-blind / named** — https://fyust.edu.cn/gjhyqk/cscwd2026/index.html
- Default action: upload **named** PDF unless form says blind.

## PDF to upload
- Named: `cscwd-fjsp-agv-named.pdf` (6 pages letter)
- Blind fallback: `cscwd-fjsp-agv-blind.pdf` (6 pages letter)

## Code / instances
https://github.com/SmartOptimization/fjsp-agv-cscwd (public)
FAST tables: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/

## Still human-only
- EasyChair submit click
- Conflicts
- Do not merge Maxwellabc/fjsp-agv-cscwd PR #1
