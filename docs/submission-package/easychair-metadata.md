# EasyChair form fields (draft — not submitted)

**Prepared:** 2026-11-29 CST Asia/Shanghai — abstract and PDF metadata synced to the verified v9 paper. **Do not submit from the bot.**

## Title
A Travel-Aware Route-Reconstruction Large Neighborhood Search for Flexible Job Shop Scheduling with AGVs

## Authors

### Named submission (recommended default)
1. Junwen Ding — Huazhong University of Science and Technology (HUST), China — corresponding

### Blind submission (only if EasyChair requires anonymity)
- Upload `cscwd-fjsp-agv-blind.pdf` (authors stripped in PDF).

## Keywords
flexible job shop, automated guided vehicle, large neighborhood search, job-level route reconstruction, makespan

## Abstract (paste)
The flexible job shop scheduling problem with automated guided vehicles (FJSP–AGV) involves interdependent decisions on operation sequencing, machine selection, and material transportation. Changing the machine of a single operation may be ineffective because consecutive operations of a job are coupled through their transportation requirements. This paper proposes a travel-aware route-reconstruction large neighborhood search (TR-LNS) for the flexible job shop scheduling problem with automated guided vehicles. The method reconstructs the machine route of a selected job. Candidate routes are evaluated using a deterministic decoder with earliest-delivery vehicle assignment. A numerical example demonstrates that the proposed neighborhood can escape a local optimum with respect to single-operation machine reassignment. Experiments on 28 benchmark instances yield a mean relative percentage deviation of 4.48% from published reference values, compared with 4.58% for conventional large neighborhood search and 7.12% for a genetic algorithm under the same evaluation budget. Under a common target runtime, TR-LNS achieves a mean deviation of 4.36%, compared with 4.48% for both the conventional LNS and its variant without route reconstruction. Ablation experiments and tests on six larger instances show that earliest-delivery assignment accounts for most of the improvement, whereas the additional benefits of job-level route reconstruction are modest and instance-dependent. Source code and benchmark data are provided to facilitate reproducibility.

## PDF to upload
- Named: `cscwd-fjsp-agv-named.pdf` (6 pages letter, CreationDate 2026-11-29 14:57:27 CST Asia/Shanghai, md5 `3330b2f6cf3135033ab42ec6162ae917`)
- Blind fallback: `cscwd-fjsp-agv-blind.pdf` (6 pages letter, CreationDate 2026-11-29 14:57:28 CST Asia/Shanghai, md5 `6865c6cea7be42713d66aa2da7c48469`)

## Code / instances
https://github.com/SmartOptimization/fjsp-agv-cscwd (public; tag `v9`, commit `61cfd753c176362a1a61e1cb794166f6d704f7fd`)
FAST tables: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/
