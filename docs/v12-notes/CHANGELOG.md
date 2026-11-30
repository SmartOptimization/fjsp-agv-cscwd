# v12-final changelog (English)

Staged 2026-11-30, Asia/Shanghai. Formal submission candidate built from verified v11-final. Writing, author, acknowledgment, figure, and wording revision only. No algorithm change, no new campaign, no AutoDL contact, no change to official 110k or 60 s numbers.

## Authors and acknowledgment

- Named PDF author block (compact IEEE footnotes, not one block per author), in this order: Junwen Ding (A1), Bowei Wang (A1), Zhipeng Lü* (A1, corresponding), Chunjiang Zhang (A2 and A3), Xinyu Li (A2 and A3), Liang Gao (A2 and A3). Yanni Wang is not listed.
- Corresponding author marked with * and email `zhipeng.lv@hust.edu.cn`. All six emails are listed. Lü uses `L{\"u}`.
- PDF metadata `pdftitle` / `pdfauthor` match the title and this six-author order.
- Named ACKNOWLEDGMENT uses the requested NSFC Grant 62572210 and HUST Grant 2025JCYJ021 wording, followed by the plural Grok Bot AI disclosure (Sections IV and V, plus drafting/revising; authors take responsibility). Fund names and numbers were not altered.
- Blind PDF: Anonymous Authors / Anonymous Institution; no names, emails, affiliations, or identifying metadata. The NSFC/HUST funding sentence is omitted because it identifies the institution. The AI disclosure is kept with “The authors”.

## Figures

- Fig. 1 regenerated from the official AutoDL timestamped trajectories. Y-axis is “Mean RPD (%)”. The curve and the horizontal axis start at t = 0.25 s, the first 0.25 s grid point at or after the last first-incumbent time (max 0.021532 s). Every plotted mean uses all 280 runs; initialization is included in the wall stamps. Values at 10/30/60 s match Table III exactly.
- Fig. 2(a) is the 60 s per-run RPD boxplot (same inclusive-quartile stats as v11).
- Fig. 2(b) recomputed from official 110k instance-mean RPD(TR-LNS)−RPD(V2): 15 improved / 2 ties / 11 worse. Y-axis: “Difference in mean RPD (pp)”. Legend: red negative = TR-LNS better, blue positive = V2 better, gray zero = Tie. Job-set ticks with L1–L4 labels below the axis and the title “Job set, grouped by layout”. Panel (b) is wider than (a). Caption shortened as suggested; Δ and color meaning are in the body. Vector PDF, Times, pdf.fonttype 42, no Type 3. Matrix/Gantt were not restored.

## Technical text (no number changes)

- Route set was already `\mathcal{R}_j` in v11; ready time remains `R_j`. Confirmed.
- Machine set is `\mathcal{M}`; machine-assignment vector is `\boldsymbol{M}`.
- AGV fleet size is `A`; vehicle index remains `a`. Complexity is `O(NA)`.
- Experimental Settings: one sentence on the CP-SAT model (exclusive processing and vehicle use, operation precedence, empty-travel continuity) and the seven Layout 1 optima 70, 74, 72, 59, 81, 91, 82. No CP-SAT table was restored.
- Table VI Best/Mean, Time, and ND are defined in Section V-E, not in the short caption.
- Table V body note: some runs exhausted the evaluation budget without a saved snapshot, so the diagnosis sample may have selection bias.
- Light English replacements (sequence wording, route reconstruction move, criteria for selecting operations, filter based on travel and processing times, rule for selecting bottleneck jobs, separate experiment, reference values used in the neighborhood analysis, grouped by job set). American spelling. No CSCWD-pandering. No superiority claim over LNS or Jia/IVNDGA. Honest 60 s finding retained.

## Bibliography

- Consistency pass only. Kumar remains “M. V. Satish Kumar”. No “repository first posted Apr. 2026”. Brandimarte Vol. 41, issue 3, pp. 157–183, 1993. Jia Art. no. 3883, Han Art. no. 101538. Accents render. DOIs remain in the .bib. Access date 30 Nov. 2026 for the repo. All 17 references are cited.

## Public repository

- README updated with the six authors, honest 10/30/60 s headlines (LNS better at 60 s), reproduction instructions, and pointers to official result directories, the v12 figure/consistency script, and CP-SAT / checker paths.
- MIT `LICENSE` added for original code only, with a README note that third-party instances/code keep their original licenses.
- Stale “Meng full text not verified” wording removed from README and REPRODUCIBILITY.md.
- Live v9 PDFs/zips and unpromoted v10/v11 staging were not overwritten. No v10/v11/v12 tags were created. Tag v9 was not moved.

## Six-page squeeze leftovers

To keep the named PDF (authors + funding + AI disclosure) on 6 pages, some non-required prose was shortened or dropped:

- The section roadmap after the contributions list.
- The Jobset08 best-list (97, 84, 88, 107 versus 91, 80, 84, 101) in the Table I discussion.
- The parenthetical “LNS ties 20 of 28 instance bests at 60 s; TR-LNS ties 18” (the sentence “No method improves on an IVNDGA reference value at any cut” was kept).
- “Failure of a search capped at 64 routes does not prove that no improving route exists.”
- “four repair passes” in the parameter list (still stated in Algorithm 1).
- The sentence that GA and conventional LNS share the budget and decoder but omit transport-aware destruction, critical rebinding, and route reconstruction.
- “With more time, conventional LNS continues to improve and pulls ahead.”
- The explicit pointer “A comparison under a fixed time budget of 7.53 s and a separate 60 s experiment are reported in Section V-C” (those studies remain in V-C).
- Several method/settings sentences were tightened (assumptions, repair visibility, decoder event-trace list, overall-search wording, CP-SAT sentence, mid-size preamble).
- Fig. 1 height was reduced slightly versus v11; Fig. 2 is slightly taller than v11 because of the legend and two-level x labels, then tightened to fit.

Required items (six authors, corresponding mark, funding numbers, AI disclosure, Fig. 2(b) legend, 60 s honesty, short table captions, official numbers) were kept.
