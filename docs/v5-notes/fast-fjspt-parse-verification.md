# FAST FJSPT parse verification (2026-11-28)

Source: https://fastmanufacturingproject.wordpress.com/2019/04/11/fjspt-instances/

Original PDFs (curl with the project page as Referer; 403 without it) are stored in
`data/fast_fjspt_original/`. Job and travel files were re-extracted with
`pdftotext -raw` (`*-raw.txt`): default pdftotext concatenates tightly spaced
digits in Mk01, Mk02, Mk04, and Mk05.

## Header convention

The FAST page states that a job file begins with `n_jobs  n_machines  [average flexibility]`.
The third number is **not** the AGV count. The existing repo copies under
`data/instances/Brandimarte/Mk*.txt` are token-identical to the raw PDF, including
that flexibility field. `load_jobset` would therefore treat Mk02 as 3 AGVs
(`int(3.5)`), Mk05 as 1 AGV, etc. Canonical parsed files in
`data/fast_fjspt_parsed/Mk*.txt` rewrite the third header field to `2`.

Vehicle count is **not stated** in the FAST PDFs. The mid-size protocol uses 2
homogeneous AGVs because (i) every published Meng et al. solution file in
`results/literature/meng-improved-bks.txt` lists only AGV1 and AGV2, including
MkT03, MKT05, MKT06, MKT08, MKT09, and MKT10, and (ii) the 28 EX instances also
use 2 AGVs. This is a documented assumption, not a value read from the FAST
page. Jobs and AGVs start at the LU depot (location 0). Cmax is the last
operation finish; a return-to-depot constraint was not stated in the files we
could read, and we do not claim numerical comparability with unread Homayouni
tables.

## Travel matrices

Each FAST layout is `(n_machines+1) x (n_machines+1)` with a leading LU row/column
and a zero diagonal. 10-machine and 15-machine matrices contain half-integer
times (e.g. 5.5). The 6-machine and 8-machine blocks in the 2-to-8 and 4-to-18
PDFs are numerically identical.

The third-party NSGA `data/instances/Brandimarte/Layout.txt` is **exactly** the
FAST 15-machine (16-location) matrix, applied indiscriminately to every Mk file
(including Mk01, which has only 6 machines). That is the documented defect.

Layouts parsed successfully: 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 15, 16, 18.
- 17-machine: rejected. The raw PDF row for machine 6 has a non-zero diagonal
  entry 4 (likely a typesetting or extraction error). Not required for Brandimarte.
- 14-machine: no usable isolated block was recovered from the 4-to-18 raw text
  (the 12/13-machine headers sit on a form-feed boundary). Not required for
  Brandimarte.

## Brandimarte pairing

| Instance | Jobs | Machines | Ops | Flexibility (PDF) | Layout used | n_agvs (assumed) |
|----------|------|----------|-----|-------------------|-------------|------------------|
| Mk01 | 10 | 6 | 55 | 2 | 6-M | 2 |
| Mk02 | 10 | 6 | 58 | 3.5 | 6-M | 2 |
| Mk03 | 15 | 8 | 150 | 3 | 8-M | 2 |
| Mk04 | 15 | 8 | 90 | 2 | 8-M | 2 |
| Mk05 | 15 | 4 | 106 | 1.5 | 4-M | 2 |
| Mk06 | 10 | 15 | 150 | 3 | 15-M | 2 |
| Mk07 | 20 | 5 | 100 | 3 | 5-M | 2 |
| Mk08 | 20 | 10 | 225 | 1.5 | 10-M | 2 |
| Mk09 | 20 | 10 | 240 | 3 | 10-M | 2 |
| Mk10 | 20 | 15 | 240 | 3 | 15-M | 2 |

Processing bodies of the parsed files match `data/instances/Brandimarte/Mk*.txt`
token-for-token (header third field excepted). Random chromosomes decode as
feasible under the official dynamic decoder (empty travel, pickup wait, loaded
travel, homogeneous AGVs, depot start, Cmax = last finish).

## Unread papers

The full Meng 2025 paper (ResearchGate 403; no OA PDF) and Homayouni–Fontes
JGO/ITOR papers were not obtained. We therefore do not write that Meng *proved*
EX71/81/72/82/73/83/74/84 optimal. Meng’s public solution file records EX72=60
and EX84=101 (already replayed as feasible on the EX files) and mid-size values
including MkT03=313. Yao 2025 was not obtained.
