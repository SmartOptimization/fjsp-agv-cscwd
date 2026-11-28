# EasyChair form fields (draft — not submitted)

**Prepared:** 2026-11-28 21:37:03 CST Asia/Shanghai — abstract synced to the official 6-page v6 paper (official method remains verified v4/v5 `tr_lns`)

## Title
A Travel-Aware Large Neighborhood Search with Job-Level Route Reconstruction for Flexible Job Shop Scheduling with AGVs

## Authors

### Named submission (recommended default)
1. Junwen Ding — Huazhong University of Science and Technology (HUST), China — corresponding

### Blind submission (only if EasyChair requires anonymity)
- Upload `cscwd-fjsp-agv-blind.pdf` (authors stripped in PDF).

## Keywords
flexible job shop, automated guided vehicle, large neighborhood search, job-level route reconstruction, makespan

## Abstract (paste)
The flexible job shop scheduling problem with automated guided vehicles (FJSP–AGV) couples operation sequencing, machine selection, and vehicle assignment: a locally shorter processing time can be cancelled by empty travel or contention for a scarce vehicle. This paper proposes a travel-aware large neighborhood search with job-level route reconstruction (TR-LNS). A two-layer encoding (S,M) represents the operation sequence and the machine route. Each required transport is assigned, in the decoder, to the vehicle that can finish delivery earliest. The distinctive neighborhood reconstructs the machine route of one job, preferably a job on the transport-aware critical path, and scores candidate routes by the makespan of the complete schedule. On 28 Kumar-flexibilized Bilge–Ulusoy instances (110,000 evaluations, ten seeds), TR-LNS attains a best (mean) relative percentage deviation of 1.51% (4.20%) from the published IVNDGA values, tying 17 of 28 instance bests and improving on none. A 2×2 ablation shows that most of the mean-RPD reduction already appears with earliest-delivery assignment alone; the route operator adds a modest gain in best RPD and in Layout1 hit rate (23 of 70). The same operator does not show a clearer advantage on six mid-size FAST Brandimarte extensions. Under the same decoder, a conventional LNS and a genetic algorithm reach 1.87% (4.59%) and 2.11% (7.12%). Source code and instance files are available at https://github.com/SmartOptimization/fjsp-agv-cscwd.

## PDF to upload
- Named: `cscwd-fjsp-agv-named.pdf` (6 pages letter, CreationDate 2026-11-28 21:37:03 CST Asia/Shanghai, md5 `5f8a67423a395b7c9814d199ef17183f`)
- Blind fallback: `cscwd-fjsp-agv-blind.pdf` (6 pages letter, CreationDate 2026-11-28 21:37:04 CST Asia/Shanghai, md5 `26bd10c1fdd600d4cb8d67a375e3fb7f`)

## Code / instances
https://github.com/SmartOptimization/fjsp-agv-cscwd (public)
FAST tables: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/
