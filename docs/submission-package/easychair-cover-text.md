# EasyChair cover / paste text (NOT submitted)

**Prepared:** 2026-11-28 10:57:45 CST Asia/Shanghai — v4 6-page revision (TR-LNS; named md5 `d6d0d58f122c7789f27ffe1e1286caea`); draft only, **not submitted**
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

The flexible job shop scheduling problem with automated guided vehicles (FJSP–AGV) couples operation sequencing, machine selection, and vehicle assignment: a locally shorter processing time can be cancelled by empty travel or contention for a scarce vehicle. This paper proposes a travel-aware large neighborhood search with job-level route reconstruction (TR-LNS). A two-layer encoding (S,M) represents the operation sequence and the machine route. Each required transport is assigned, in the decoder, to the vehicle that can finish delivery earliest. The distinctive neighborhood reconstructs the machine route of one job, preferably a job on the transport-aware critical path, and scores candidate routes by the makespan of the complete schedule. On 28 Kumar-flexibilized Bilge–Ulusoy instances, with a budget of 110,000 evaluations over ten seeds, TR-LNS attains a best (mean) relative percentage deviation of 1.51% (4.20%) from the published IVNDGA values, tying 17 of 28 instance bests and improving on none, and matches 23 of 70 independently verified Layout1 optima. A 2×2 ablation shows that most of the mean-RPD reduction relative to a position-based predecessor already appears with earliest-delivery assignment alone; the job-level route operator adds a modest gain in best RPD and Layout1 hit rate. Under the same decoder, a conventional LNS and a genetic algorithm reach 1.87% (4.59%) and 2.11% (7.12%). Source code and instance files are available at https://github.com/SmartOptimization/fjsp-agv-cscwd.

---

## Contribution bullets for chairs (3) — Introduction list

1. **Neighborhood.** Travel-aware job-level machine-route reconstruction: the machine route of one job, preferably a critical-path job, is replaced by a candidate scored with the makespan of the complete schedule (at most 64 routes, charged to the budget). A numerical example under the same earliest-delivery decoder (Jobset05 / Layout2) shows that all 26 single-operation machine neighbours of an incumbent of 57 are strictly worse, while a two-operation route reduces $C_{\max}$ to 56.
2. **Decoder and evaluation.** A two-layer encoding (S,M) with earliest-delivery AGV assignment in the decoder. TR-LNS is compared, under a single evaluation budget, with a genetic algorithm and a conventional LNS that use the same decoder, and with a $2\times 2$ ablation of dynamic assignment and job-level routes on all 28 EX instances. Most of the mean-RPD gain relative to the position-based predecessor comes from earliest-delivery assignment; the route operator adds a modest best-RPD and Layout1 hit-rate edge.
3. **Verification.** An independent CP-SAT verification of the seven Layout1 makespans 70, 74, 72, 59, 81, 91, and 82 under the model of this paper; these coincide with previously reported bests and are not presented as first proofs. At 110,000 evaluations and ten seeds, TR-LNS attains six of these seven optima (23/70 runs). It never improves on the 28 published IVNDGA values (17 ties; best/mean RPD 1.51%/4.20%).

---

## Keywords (paste)

flexible job shop, automated guided vehicle, large neighborhood search, job-level route reconstruction, makespan

---

## EasyChair fields checklist (both modes)

| Field | Named upload | Blind upload |
|---|---|---|
| Title | paste above | same |
| Abstract | paste above | same |
| Keywords | paste above | same |
| Authors / affiliations | Junwen Ding — HUST, China (corresponding) | omit / anonymize per form |
| PDF | `cscwd-fjsp-agv-named.pdf` (6p) | `cscwd-fjsp-agv-blind.pdf` (6p) |
| Track | Regular (default); special-session UNKNOWN | same |
| Conflicts | fill manually | fill manually |
| Topics | Collaboration technology applications / Industry 4.0–CPS as available | same |
| Code / data | https://github.com/SmartOptimization/fjsp-agv-cscwd (public); FAST tables also linked in the paper | same URL is already in the blind PDF; do not add personal repos |

---

## DO NOT

- Do **not** submit to EasyChair from an agent.
- Do **not** merge `Maxwellabc/fjsp-agv-cscwd` PR #1.
