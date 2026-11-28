# EasyChair cover / paste text (NOT submitted)

**Prepared:** 2026-11-28 14:31:40 CST Asia/Shanghai — v5 6-page revision (official method remains verified v4 `tr_lns`; named md5 `bb4e55a4ce7482eff1ea85369b4412a3`); draft only, **not submitted**
**Action:** paste into EasyChair only when the author chooses — **do not submit from the bot**.

---

## Anonymity (research note — paste decision)

| Source | Finding |
|---|---|
| https://cscwd2027.dailyelitevents.com.au/submission.html | No anonymous / double-blind / single-blind wording |
| https://cscwd2027.dailyelitevents.com.au/CSCWD2027CFP.pdf | Same silence; 6 pages, IEEE proceedings format |
| https://cscwd2027.dailyelitevents.com.au/ | Same silence |
| https://fyust.edu.cn/gjhyqk/cscwd2026/index.html (CSCWD **2026**) | Explicit: *"The review process is single-blind, so manuscripts should include all authors and their affiliations."* |
| https://www.ieee.org/conferences/publishing/templates | Official IEEE conference (US Letter) LaTeX template, conference mode |

**Verdict for CSCWD 2027:** still **UNKNOWN** on official 2027 pages. **Practical default:** upload **named** PDF (`cscwd-fjsp-agv-named.pdf`) unless the EasyChair `cscwd2027` form requires anonymity — then use blind PDF. Blind package stays ready; do not delete it.

---

## Title (paste)

A Travel-Aware Large Neighborhood Search with Job-Level Route Reconstruction for Flexible Job Shop Scheduling with AGVs

---

## Abstract (paste)

The flexible job shop scheduling problem with automated guided vehicles (FJSP–AGV) couples operation sequencing, machine selection, and vehicle assignment: a locally shorter processing time can be cancelled by empty travel or contention for a scarce vehicle. This paper proposes a travel-aware large neighborhood search with job-level route reconstruction (TR-LNS). A two-layer encoding (S,M) represents the operation sequence and the machine route. Each required transport is assigned, in the decoder, to the vehicle that can finish delivery earliest. The distinctive neighborhood reconstructs the machine route of one job, preferably a job on the transport-aware critical path, and scores candidate routes by the makespan of the complete schedule. On 28 Kumar-flexibilized Bilge–Ulusoy instances (110,000 evaluations, ten seeds), TR-LNS attains a best (mean) relative percentage deviation of 1.51% (4.20%) from the published IVNDGA values, tying 17 of 28 instance bests and improving on none. A 2×2 ablation shows that most of the mean-RPD reduction already appears with earliest-delivery assignment alone; the route operator adds a modest gain in best RPD and in Layout1 hit rate (23 of 70). The same operator does not show a clearer advantage on six mid-size FAST Brandimarte extensions. Under the same decoder, a conventional LNS and a genetic algorithm reach 1.87% (4.59%) and 2.11% (7.12%). Source code and instance files are available at https://github.com/SmartOptimization/fjsp-agv-cscwd.

---

## Contribution bullets for chairs (3) — Introduction list

1. **Neighborhood.** Travel-aware job-level machine-route reconstruction: the machine route of one job, preferably a critical-path job, is replaced by a candidate scored with the makespan of the complete schedule (at most 64 routes, charged to the budget). Under the official earliest-delivery decoder, Jobset05 / Layout2 has an incumbent of 57 whose 26 whole-schedule single-operation neighbours are all strictly worse, while the full 3×3 route matrix for job 5 has a unique improving cell $(M_4,M_4)$ at 56. A Layout1 screen of alternative selection, triggering, and candidate-screening rules did not beat bounded enumeration, so the verified v4 operator is retained.
2. **Decoder and evaluation.** A two-layer encoding (S,M) with earliest-delivery AGV assignment, distinguished from Jia et al.’s non-first-operation shortest-idle rule $|F_a + t_{l_a,u} - R_j|$. TR-LNS is compared, under a single evaluation budget, with a genetic algorithm and a conventional LNS that use the same decoder, and with a $2\times 2$ ablation of dynamic assignment and job-level routes on all 28 EX instances. Most of the mean-RPD gain relative to the position-based predecessor comes from earliest-delivery assignment; the route operator adds a modest best-RPD and Layout1 hit-rate edge and does not show a clearer advantage on six mid-size FAST Brandimarte extensions (2 AGVs, 110,000 evaluations, 5 seeds).
3. **Verification.** An independent CP-SAT verification of the seven Layout1 makespans 70, 74, 72, 59, 81, 91, and 82 under the model of this paper; these coincide with previously reported bests and are not presented as first proofs. At 110,000 evaluations and ten seeds, TR-LNS attains six of these seven optima (23/70 runs). It never improves on the 28 published IVNDGA values (17 ties; best/mean RPD 1.51%/4.20%). The full Meng 2025 paper was not obtained; proved-optimal status is not claimed from that source.

---
