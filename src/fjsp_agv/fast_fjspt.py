"""Load Homayouni–Fontes FJSPT files from the original FAST Manufacturing PDFs.

The third-party NSGA Brandimarte ``Layout.txt`` is a single 16x16 (15-machine)
matrix applied to every Mk instance; Mk01 has only 6 machines. This module
parses the original FAST PDFs' extracted text and pairs each job set with the
travel matrix of matching machine count.

FAST page (2019-04-11): the job-file header is ``n_jobs  n_machines  [avg flexibility]``.
The third number is *not* the AGV count. Vehicle count is not stated in the PDFs.
"""
from __future__ import annotations

import re
from pathlib import Path

from .instance import FJSPAGVInstance, Job, Layout, MachineOption, Operation, load_jobset_layout

ROOT = Path("/workspace/fjsp-agv-cscwd")
FAST_TXT = ROOT / "data/fast_fjspt_original"
PARSED = ROOT / "data/fast_fjspt_parsed"
# Prefer pdftotext -raw extracts: default pdftotext concatenates tightly spaced digits.
BRANDIMARTE_TXT = FAST_TXT / "brandimarte1993-2-raw.txt"
LAYOUT_2TO8_TXT = FAST_TXT / "2to8machines_layouts-raw.txt"
LAYOUT_4TO18_TXT = FAST_TXT / "4to18machines_layouts-1-raw.txt"

# Mapping: Brandimarte Mk machine count -> layout name
MK_MACHINES = {
    "Mk01": 6, "Mk02": 6,
    "Mk03": 8, "Mk04": 8,
    "Mk05": 4,
    "Mk06": 15,
    "Mk07": 5,
    "Mk08": 10, "Mk09": 10,
    "Mk10": 15,
}


def _nums(s: str) -> list[float]:
    return [float(x) for x in re.findall(r"[-+]?(?:\d+\.\d+|\d+)", s)]


def parse_layouts(text: str) -> dict[int, list[list[float]]]:
    """Parse 'N Machine layout' blocks into (N+1)x(N+1) matrices (LU + machines 1..N).

    Each data row is ``LU t00 t01 ...`` or ``k t_k0 t_k1 ...``: the row label is
    not part of the matrix. Default (non-raw) pdftotext can drop spaces, so
    callers should pass a ``-raw`` extract.
    """
    layouts: dict[int, list[list[float]]] = {}
    text = text.replace("\f", "\n")
    parts = re.split(r"(?i)(\d+)\s*Machine layout", text)
    for i in range(1, len(parts), 2):
        n = int(parts[i])
        body = parts[i + 1] if i + 1 < len(parts) else ""
        dim = n + 1
        rows: list[list[float]] = []
        for ln in body.splitlines():
            s = ln.strip()
            if not s:
                continue
            if re.search(r"(?i)machine layout", s):
                break
            # A different size's "N-M" header starts the next block (formfeeds
            # sometimes drop the words "Machine layout").
            if re.match(r"(?i)\d+-M\b", s) and not re.match(rf"(?i){n}-M\b", s):
                break
            if re.match(rf"(?i){n}-M\b", s):
                continue
            toks = _nums(s)
            if not toks or len(toks) == 1:
                continue
            # Drop a leading row label: LU (already non-numeric) or 1..n
            label = s.split()[0].upper()
            if label == "LU":
                vals = toks
            elif re.fullmatch(r"\d+", label) and int(label) in range(1, n + 1) and len(toks) == dim + 1:
                vals = toks[1:]
            else:
                vals = toks
            if len(vals) != dim:
                raise ValueError(f"{n}-M layout: row has {len(vals)} values, expected {dim}: {s!r}")
            rows.append(vals)
            if len(rows) == dim:
                break
        if len(rows) != dim:
            raise ValueError(f"could not parse {n}-machine layout (got {len(rows)} rows)")
        if rows[0][0] != 0 or any(rows[i][i] != 0 for i in range(dim)):
            raise ValueError(
                f"{n}-M layout: expected zero diagonal; got {[rows[i][i] for i in range(dim)]}"
            )
        if any(x < 0 for row in rows for x in row):
            raise ValueError(f"{n}-M layout: negative travel")
        layouts[n] = rows
    return layouts


def parse_brandimarte(text: str) -> dict[str, dict]:
    """Token-stream parse of Mk01..Mk10. Third header number is flexibility, not AGVs."""
    out: dict[str, dict] = {}
    text = text.replace("\f", "\n")
    chunks = re.split(r"(?m)^(Mk\d+)\s*:\s*$", text)
    for i in range(1, len(chunks), 2):
        name = chunks[i]
        nums = _nums(chunks[i + 1])
        if len(nums) < 3:
            raise ValueError(f"{name}: too few numbers")
        n_jobs, n_machines = int(nums[0]), int(nums[1])
        flex = nums[2]
        cur = 3
        jobs = []
        n_ops_total = 0
        machines_seen: set[int] = set()
        for j in range(n_jobs):
            if cur >= len(nums):
                raise ValueError(f"{name}: truncated at job {j+1}")
            n_ops = int(nums[cur]); cur += 1
            ops = []
            for k in range(n_ops):
                n_cands = int(nums[cur]); cur += 1
                opts = []
                for _ in range(n_cands):
                    mid = int(nums[cur]); pt = nums[cur + 1]; cur += 2
                    machines_seen.add(mid)
                    opts.append((mid, pt))
                ops.append(opts)
            jobs.append(ops)
            n_ops_total += n_ops
        if cur != len(nums):
            # leftover tokens are a parse error (wrapped headers etc.)
            raise ValueError(f"{name}: {len(nums)-cur} leftover tokens after {n_jobs} jobs")
        if machines_seen and (min(machines_seen) < 1 or max(machines_seen) > n_machines):
            raise ValueError(f"{name}: machine ids {min(machines_seen)}..{max(machines_seen)} vs 1..{n_machines}")
        out[name] = {
            "n_jobs": n_jobs,
            "n_machines": n_machines,
            "flexibility": flex,
            "n_ops": n_ops_total,
            "jobs": jobs,
            "machines_seen": sorted(machines_seen),
        }
    return out


def write_canonical(jobs: dict[str, dict], layouts: dict[int, list[list[float]]], dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    # layouts
    for n, mat in layouts.items():
        path = dest / f"layout_{n}m.txt"
        lines = [" ".join(_fmt(x) for x in row) for row in mat]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # jobsets with explicit n_agvs placeholder written as comment; loader overrides
    for name, rec in jobs.items():
        # Write header as n_jobs n_machines n_agvs=2 (documented default), plus a remark line
        rows = [f"{rec['n_jobs']} {rec['n_machines']} 2"]
        for job in rec["jobs"]:
            toks = [str(len(job))]
            for opts in job:
                toks.append(str(len(opts)))
                for mid, pt in opts:
                    toks.append(str(int(mid)))
                    toks.append(_fmt(pt))
            rows.append(" ".join(toks))
        (dest / f"{name}.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")


def _fmt(x: float) -> str:
    if abs(x - round(x)) < 1e-12:
        return str(int(round(x)))
    return f"{x:g}"


def _parse_layouts_loose(path) -> tuple[dict[int, list[list[float]]], dict[int, str]]:
    """Parse what we can; record failures instead of aborting the merge."""
    text = path.read_text(encoding="utf-8")
    # Try size-by-size so one bad block does not hide the rest.
    import re as _re
    text_n = text.replace("\f", "\n")
    needed = set(_re.findall(r"(?i)(\d+)\s*Machine layout", text_n))
    needed |= set(_re.findall(r"(?i)(\d+)-M\b", text_n))
    ok, bad = {}, {}
    try:
        ok = parse_layouts(text)
    except ValueError as e:
        bad[-1] = str(e)
        # Fallback: parse each N block individually by slicing
        ok, bad = {}, {0: str(e)}
    # Always also slice per header to recover siblings after a failed block
    recovered, rec_bad = _parse_layouts_by_block(text_n)
    for n, mat in recovered.items():
        ok.setdefault(n, mat)
    for n, err in rec_bad.items():
        if n not in ok:
            bad[n] = err
    return ok, bad


def _parse_layouts_by_block(text: str) -> tuple[dict[int, list[list[float]]], dict[int, str]]:
    import re as _re
    ok, bad = {}, {}
    # Split on either "N Machine layout" or a standalone "N-M LU" header
    matches = list(_re.finditer(r"(?im)^(?:(\d+)\s*Machine layout|(\d+)-M\b)", text))
    for i, m in enumerate(matches):
        n = int(m.group(1) or m.group(2))
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[start:end]
        # Normalize "N-M" only blocks to the phrase parse_layouts expects
        if not _re.search(r"(?i)\d+\s*Machine layout", block):
            block = f"{n} Machine layout\n" + block
        try:
            parsed = parse_layouts(block)
        except ValueError as e:
            bad[n] = str(e)
            continue
        if n in parsed:
            ok[n] = parsed[n]
    return ok, bad


def collect_layouts() -> dict[int, list[list[float]]]:
    """Merge layouts from both FAST travel PDFs; identical sizes must match."""
    a, a_bad = _parse_layouts_loose(LAYOUT_2TO8_TXT)
    b, b_bad = _parse_layouts_loose(LAYOUT_4TO18_TXT)
    if a_bad:
        collect_layouts.last_errors_2to8 = a_bad
    if b_bad:
        collect_layouts.last_errors_4to18 = b_bad
    merged = dict(b)
    for n, mat in a.items():
        if n in merged:
            if any(abs(x - y) > 1e-9 for r1, r2 in zip(mat, merged[n]) for x, y in zip(r1, r2)):
                raise ValueError(f"{n}-machine layouts differ between the two FAST PDFs")
        else:
            merged[n] = mat
    return merged


def load_fast_mk(name: str, n_agvs: int = 2) -> FJSPAGVInstance:
    """Load a parsed FAST Brandimarte instance with a documented AGV count."""
    rec_jobs = PARSED / f"{name}.txt"
    n_m = MK_MACHINES[name]
    lay = PARSED / f"layout_{n_m}m.txt"
    if not rec_jobs.exists() or not lay.exists():
        raise FileNotFoundError(f"parsed files missing for {name}; run emit_parsed()")
    inst = load_jobset_layout(rec_jobs, lay, name=f"{name}_FAST_{n_agvs}agv")
    if inst.n_agvs != n_agvs:
        # rewrite via object copy of fields (frozen? check)
        inst = FJSPAGVInstance(
            name=inst.name,
            n_jobs=inst.n_jobs,
            n_machines=inst.n_machines,
            n_agvs=n_agvs,
            jobs=inst.jobs,
            operations=inst.operations,
            layout=inst.layout,
            source_jobset=inst.source_jobset,
            source_layout=inst.source_layout,
            work=inst.work,
        )
    if inst.layout.n_locations != inst.n_machines + 1:
        raise ValueError(
            f"{name}: layout locations {inst.layout.n_locations} != n_machines+1={inst.n_machines+1}"
        )
    return inst


def emit_parsed() -> dict:
    jobs = parse_brandimarte(BRANDIMARTE_TXT.read_text(encoding="utf-8"))
    layouts = collect_layouts()
    write_canonical(jobs, layouts, PARSED)
    return {"jobs": jobs, "layouts": {n: len(m) for n, m in layouts.items()}}
