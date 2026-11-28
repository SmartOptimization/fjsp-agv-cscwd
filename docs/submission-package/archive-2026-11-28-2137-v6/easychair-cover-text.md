# EasyChair cover / paste text (NOT submitted)

**Prepared:** 2026-11-28 21:37:03 CST Asia/Shanghai — v6 6-page revision (official method remains verified v4/v5 `tr_lns`; named md5 `5f8a67423a395b7c9814d199ef17183f`); draft only, **not submitted**
**Action:** paste into EasyChair only when the author chooses — **do not submit from the bot**.

---

## Anonymity (research note — paste decision)

CSCWD 2027 official pages remain silent on anonymity. CSCWD 2026 was single-blind / named. **Practical default:** upload **named** PDF (`cscwd-fjsp-agv-named.pdf`) unless the EasyChair form requires anonymity.

---

## Title (paste)

A Travel-Aware Large Neighborhood Search with Job-Level Route Reconstruction for Flexible Job Shop Scheduling with AGVs

---

## Abstract (paste)

The flexible job shop scheduling problem with automated guided vehicles (FJSP–AGV) couples operation sequencing, machine selection, and vehicle assignment: a locally shorter processing time can be cancelled by empty travel or contention for a scarce vehicle. This paper proposes a travel-aware large neighborhood search with job-level route reconstruction (TR-LNS). A two-layer encoding (S,M) represents the operation sequence and the machine route. Each required transport is assigned, in the decoder, to the vehicle that can finish delivery earliest. The distinctive neighborhood reconstructs the machine route of one job, preferably a job on the transport-aware critical path, and scores candidate routes by the makespan of the complete schedule. On 28 Kumar-flexibilized Bilge–Ulusoy instances (110,000 evaluations, ten seeds), TR-LNS attains a best (mean) relative percentage deviation of 1.51% (4.20%) from the published IVNDGA values, tying 17 of 28 instance bests and improving on none. A 2×2 ablation shows that most of the mean-RPD reduction already appears with earliest-delivery assignment alone; the route operator adds a modest gain in best RPD and in Layout1 hit rate (23 of 70). The same operator does not show a clearer advantage on six mid-size FAST Brandimarte extensions. Under the same decoder, a conventional LNS and a genetic algorithm reach 1.87% (4.59%) and 2.11% (7.12%). Source code and instance files are available at https://github.com/SmartOptimization/fjsp-agv-cscwd.

---

## Contribution bullets for chairs (3)

1. **Neighborhood.** Travel-aware job-level machine-route reconstruction, scored by the makespan of the complete schedule (at most 64 routes, charged to the budget). Under the official decoder, a Jobset05 / Layout2 incumbent of 57 has all 26 whole-schedule single-operation neighbours strictly worse, while the full 3×3 job-5 matrix has a unique improving cell at 56.
2. **Decoder and evaluation.** A two-layer encoding (S,M) with earliest-delivery assignment, distinguished from Jia et al.’s $|F_a+t_{l_a,u}-R_j|$ rule. Same-budget comparisons with a genetic algorithm, a conventional LNS, and a 2×2 ablation on all 28 EX instances show that most of the mean-RPD gain comes from earliest-delivery assignment. The route operator is a modest best-RPD / Layout1 hit-rate edge and does not show a clearer advantage on six mid-size FAST Brandimarte extensions (per-instance normalized deviation: LNS 0.72%, TR-LNS 1.64%).
3. **Verification.** Independent CP-SAT verification of the seven Layout1 makespans 70, 74, 72, 59, 81, 91, and 82; these coincide with previously reported bests and are not presented as first proofs. TR-LNS never improves on the 28 published IVNDGA values (17 ties; best/mean RPD 1.51%/4.20%). The full Meng 2025 paper was not obtained; proved-optimal status is not claimed from that source.

---
