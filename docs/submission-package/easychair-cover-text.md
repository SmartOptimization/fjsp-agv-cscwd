# EasyChair cover / paste text (NOT submitted)

**Prepared:** 2026-11-28 00:44:11 CST Asia/Shanghai — v3 6-page revision (official TJ-LNS = dynamic AGV assignment + job-level route; named md5 `ebd12c7b80f88b3d447136e3c348b6b8`); draft only, **not submitted**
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

A Travel-Aware Joint-Repair Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs

---

## Abstract (paste)

The flexible job shop scheduling problem with automated guided vehicles (FJSP–AGV) requires interdependent decisions on operation sequencing, machine selection, and vehicle assignment. Because a machine choice changes both processing time and the empty and loaded travel that must precede it, a neighborhood that adjusts only one of these decisions can become trapped. This paper presents a travel-aware joint-repair large neighborhood search (TJ-LNS). From the critical path of a decoded schedule, the algorithm jointly repairs machine assignments of bottleneck operations, assigns each transport to the vehicle that can finish delivery earliest, and, in the official configuration, reconstructs the machine route of a selected job. On 28 Kumar-flexibilized Bilge–Ulusoy instances, with a common dynamic assignment and a budget of 110,000 evaluations over ten seeds, TJ-LNS attains six of the seven Layout1 optima independently verified here by CP-SAT (23 of 70 runs), compared with 19 for a conventional LNS and 10 for a genetic algorithm. The best TJ-LNS value matches 15 of the 28 published IVNDGA figures of Jia et al. and remains strictly above the other 13, with a best (mean) relative deviation of 1.60% (5.06%), or 1.67% (5.12%) when the Jobset07/Layout2 reference is the later published feasible record of 60. Source code and instance files are available at https://github.com/SmartOptimization/fjsp-agv-cscwd.

---

## Contribution bullets for chairs (3) — Introduction list

1. **Neighborhood.** A travel-aware joint machine–AGV repair, driven by a critical path that includes transport delays, with a compact argument (numerical example + same-budget ablation) for why joint reconstruction can improve a schedule when machine-only or AGV-only moves cannot. Official TJ-LNS also assigns vehicles dynamically in the decoder and reconstructs the machine route of a selected job.
2. **Evaluation.** Official TJ-LNS is tested under a single evaluation budget against a genetic algorithm and a conventional LNS that use the same dynamic assignment, on the 28 EX instances (seven jobsets × four layouts). The repair-mode ablation is reported on the earlier position-based decoder and is labelled as such.
3. **Verification.** An independent CP-SAT verification of the seven Layout1 makespans 70, 74, 72, 59, 81, 91, and 82 under the model of this paper; these coincide with previously reported bests and are not presented as first proofs. At 110,000 evaluations and ten seeds, TJ-LNS attains six of these seven optima (23/70 runs). It never improves on the 28 published IVNDGA values (15 ties; best/mean RPD 1.60%/5.06%).

---

## Keywords (paste)

flexible job shop, automated guided vehicle, large-neighborhood search, joint machine-AGV repair, makespan, CSCWD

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
