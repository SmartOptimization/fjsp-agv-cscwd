# EX52 job-level route example (removed from the 6-page v10 PDF)

The v9 paper showed this case as a double-column figure (3×3 route matrix plus two machine/AGV Gantt charts). In v10 the figure is omitted; Section IV-E keeps a short prose statement of the same verified numbers. The full matrix, Gantts, chromosomes, and scripts remain here for reproducibility.

## Statement (as in the paper)

Consider a feasible schedule of instance EX52 (Jobset05, Layout2) with a makespan of 57, where both operations of job 5 are assigned to machine M2. All 26 single-operation machine reassignments result in strictly worse solutions. In particular, reassigning either operation of job 5 to M4 increases the makespan to 65 or 66. However, simultaneously assigning both operations to M4 reduces the makespan to 56. This example illustrates how job-level route reconstruction can escape a local optimum with respect to single-operation machine reassignment. It is not claimed to be a local optimum with respect to insertion, swap, or other neighbourhoods.

## Sources (do not invent replacements)

- Verified dynamic-decoder witness: `results/literature/fig1-dynamic-verified.json`
- Related search/matrix logs: `results/literature/fig1-dynamic-matrix.json`, `fig1-dynamic-route.json`, `fig1-verified.json`
- Scripts: `scripts/fjsp_agv_fig1_dynamic_matrix.py`, `scripts/fjsp_agv_fig1_dynamic_route.py`, `scripts/fjsp_agv_fig1_joint_example.py`, `scripts/fjsp_agv_v9_figures.py`
- Vector figure (repo only, not in the v10 PDF): `docs/ieee-build/wip-v9/figures/fig-route-matrix-gantt.pdf`
- 28-EX per-instance official table (also omitted from the 6-page PDF): `docs/v9-notes/table-iv-per-instance.tex` and `docs/v9-notes/table-iv-cells.json`
