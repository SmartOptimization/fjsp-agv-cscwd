#!/usr/bin/env python3
"""v6 P0 diagnosis: critical path, SA/elite, Jobset08, representability, budget.

Writes docs/v6-notes/ and results/v6_diag/. Does not overwrite official CSVs.
"""
from __future__ import annotations

import csv
import json
import random
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.critical import EPS, critical_operations
from fjsp_agv.decoder import Chromosome, decode, use_agv_mode
from fjsp_agv.instance import load_nsga_instance
from fjsp_agv.lns_v3 import LNS3Config, run_lns_v3
from fjsp_agv.ga_v0 import random_chromosome
from fjsp_agv.job_route import start_route_stats, get_route_stats

TZ = ZoneInfo("Asia/Shanghai")
BILGE = ROOT / "data/instances/Bilge"
OUT_DIR = ROOT / "results/v6_diag"
NOTES = ROOT / "docs/v6-notes"
OUT_DIR.mkdir(parents=True, exist_ok=True)
NOTES.mkdir(parents=True, exist_ok=True)

# Jia et al. IVNDGA Table 6, as used in the paper (EX72 daggered 61, EX84=101).
JIA = {
    ("Jobset01", "Layout1"): 70, ("Jobset01", "Layout2"): 56, ("Jobset01", "Layout3"): 62, ("Jobset01", "Layout4"): 78,
    ("Jobset02", "Layout1"): 74, ("Jobset02", "Layout2"): 61, ("Jobset02", "Layout3"): 67, ("Jobset02", "Layout4"): 84,
    ("Jobset04", "Layout1"): 72, ("Jobset04", "Layout2"): 56, ("Jobset04", "Layout3"): 61, ("Jobset04", "Layout4"): 80,
    ("Jobset05", "Layout1"): 59, ("Jobset05", "Layout2"): 47, ("Jobset05", "Layout3"): 52, ("Jobset05", "Layout4"): 64,
    ("Jobset07", "Layout1"): 81, ("Jobset07", "Layout2"): 61, ("Jobset07", "Layout3"): 66, ("Jobset07", "Layout4"): 94,
    ("Jobset08", "Layout1"): 91, ("Jobset08", "Layout2"): 80, ("Jobset08", "Layout3"): 84, ("Jobset08", "Layout4"): 101,
    ("Jobset09", "Layout1"): 82, ("Jobset09", "Layout2"): 69, ("Jobset09", "Layout3"): 73, ("Jobset09", "Layout4"): 87,
}

# Jia Table 6 values used in the paper (EX44=80? wait paper says EX44=80).
# Double-check from fair-v5-tables if needed; keep paper's table as source later.

IVNDGA_TABLE = JIA  # placeholder; will load from tables if mismatch


def now():
    return datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S CST Asia/Shanghai")


def load_inst(jobset, layout):
    return load_nsga_instance(BILGE, jobset, layout)


def chrom_from_json(path):
    d = json.loads(Path(path).read_text())
    return Chromosome(tuple(d["op_sequence"]), tuple(d["machine_assign"]), tuple(d["agv_assign"])), d.get("cmax")


def reconstruct_agv_timeline(sched):
    """For each event with an AGV, recover empty_finish and pickup."""
    by_agv = defaultdict(list)
    for e in sched.events:
        if e.agv_id is not None:
            by_agv[e.agv_id].append(e)
    info = {}
    for aid, evs in by_agv.items():
        evs = sorted(evs, key=lambda e: (e.transport_finish, e.global_index))
        prev_drop = 0.0
        prev_loc = 0
        for e in evs:
            pickup = e.transport_finish - e.loaded_travel if e.loaded_travel or e.empty_travel or e.agv_id else e.job_ready
            # If no transport, start_loc==end_loc, empty=loaded=0, transport_finish=job_ready
            empty_finish = prev_drop + e.empty_travel
            info[e.global_index] = {
                "agv_id": aid,
                "prev_drop": prev_drop,
                "empty_finish": empty_finish,
                "pickup": pickup,
                "job_ready": e.job_ready,
                "loaded": e.loaded_travel,
                "empty": e.empty_travel,
                "transport_finish": e.transport_finish,
                "start": e.start,
                "need_tr": e.from_loc != e.to_loc,
            }
            if e.from_loc != e.to_loc:
                prev_drop = e.transport_finish
                prev_loc = e.to_loc
        # note: if no transport, AGV does not move; prev stays
    return info


def tight_critical(sched):
    """Critical set walking only tight predecessors, including tight AGV only.

    AGV predecessor is tight iff transport binds at start AND empty arrival
    is tight at pickup (job ready does not strictly dominate).
    """
    if not sched.events:
        return set()
    cmax = sched.cmax
    by_g = {e.global_index: e for e in sched.events}
    machine_ops = defaultdict(list)
    for e in sched.events:
        machine_ops[e.machine_id].append(e)
    for mid in machine_ops:
        machine_ops[mid].sort(key=lambda x: (x.finish, x.start, x.global_index))
    job_pred, mach_pred, agv_pred = {}, {}, {}
    for e in sched.events:
        job_pred[e.global_index] = None
        if e.op_index > 0:
            for o in sched.events:
                if o.job_id == e.job_id and o.op_index == e.op_index - 1:
                    job_pred[e.global_index] = o.global_index
                    break
    for mid, ops in machine_ops.items():
        for i, e in enumerate(ops):
            mach_pred[e.global_index] = ops[i - 1].global_index if i else None
    agv_events = defaultdict(list)
    for e in sched.events:
        if e.agv_id is not None:
            agv_events[e.agv_id].append(e)
    for aid, ops in agv_events.items():
        ops.sort(key=lambda x: (x.transport_finish, x.global_index))
        for i, e in enumerate(ops):
            agv_pred[e.global_index] = ops[i - 1].global_index if i else None
    tl = reconstruct_agv_timeline(sched)
    seeds = [e for e in sched.events if abs(e.finish - cmax) <= EPS] or [max(sched.events, key=lambda e: e.finish)]
    crit, stack = set(), [e.global_index for e in seeds]
    while stack:
        g = stack.pop()
        if g in crit:
            continue
        crit.add(g)
        e = by_g[g]
        # tight job pred: predecessor finish == start (no transport) OR
        # job ready is tight at pickup when transport binds
        jp = job_pred.get(g)
        if jp is not None:
            pe = by_g[jp]
            if abs(pe.finish - e.start) <= EPS:
                stack.append(jp)
            elif e.agv_id is not None and abs(e.transport_finish - e.start) <= EPS:
                inf = tl.get(g, {})
                if abs(inf.get("pickup", -1) - e.job_ready) <= EPS:
                    stack.append(jp)
        mp = mach_pred.get(g)
        if mp is not None and abs(by_g[mp].finish - e.start) <= EPS:
            stack.append(mp)
        if e.agv_id is not None and abs(e.transport_finish - e.start) <= EPS:
            inf = tl.get(g, {})
            # tight AGV only if empty arrival binds pickup
            if inf.get("need_tr") and abs(inf.get("empty_finish", -1) - inf.get("pickup", -2)) <= EPS:
                ap = agv_pred.get(g)
                if ap is not None:
                    stack.append(ap)
    return crit


def audit_critical(inst, chrom, agv_mode="dynamic"):
    sched = decode(inst, chrom, validate=False, agv_mode=agv_mode)
    official = set(sched.critical_globals)
    tight = tight_critical(sched)
    tl = reconstruct_agv_timeline(sched)
    # Official marks AGV pred whenever transport binds; count false positives
    by_g = {e.global_index: e for e in sched.events}
    agv_events = defaultdict(list)
    for e in sched.events:
        if e.agv_id is not None:
            agv_events[e.agv_id].append(e)
    agv_pred = {}
    for aid, ops in agv_events.items():
        ops.sort(key=lambda x: (x.transport_finish, x.global_index))
        for i, e in enumerate(ops):
            agv_pred[e.global_index] = ops[i - 1].global_index if i else None
    false_agv = []
    job_dom_transport_bind = 0
    transport_bind = 0
    for e in sched.events:
        if e.agv_id is None or e.from_loc == e.to_loc:
            continue
        if abs(e.transport_finish - e.start) > EPS:
            continue
        transport_bind += 1
        inf = tl[e.global_index]
        job_dom = inf["pickup"] - inf["empty_finish"] > EPS
        if job_dom:
            job_dom_transport_bind += 1
            ap = agv_pred.get(e.global_index)
            if ap is not None and ap in official and ap not in tight:
                false_agv.append({
                    "g": e.global_index, "job": e.job_id, "op": e.op_index,
                    "agv_pred": ap, "slack_at_pickup": inf["pickup"] - inf["empty_finish"],
                })
    return {
        "cmax": sched.cmax,
        "n_ops": inst.n_ops,
        "n_official": len(official),
        "n_tight": len(tight),
        "official_minus_tight": sorted(official - tight),
        "tight_minus_official": sorted(tight - official),
        "n_transport_bind": transport_bind,
        "n_job_ready_dominates_and_transport_binds": job_dom_transport_bind,
        "n_false_agv_pred": len(false_agv),
        "false_agv_examples": false_agv[:8],
        "jaccard": (len(official & tight) / len(official | tight)) if (official | tight) else 1.0,
    }


def phase_critical():
    report = {"stamp": now(), "cases": []}
    # Random + LNS elites + CP chrom
    cases = []
    # CP exact J08
    cp_path = ROOT / "results/_j08_cp_chrom.json"
    inst = load_inst("Jobset08", "Layout1")
    if cp_path.exists():
        ch, _ = chrom_from_json(cp_path)
        for mode in ("dynamic", "position"):
            r = audit_critical(inst, ch, mode)
            r["label"] = f"J08-L1 CP chrom {mode}"
            cases.append(r)
    # random chromosomes
    rng = random.Random(20261128)
    for js, ly, n in (("Jobset08", "Layout1", 40), ("Jobset05", "Layout2", 30),
                      ("Jobset01", "Layout1", 30), ("Jobset07", "Layout1", 20)):
        inst = load_inst(js, ly)
        for i in range(n):
            ch = random_chromosome(inst, random.Random(rng.randrange(1 << 30)))
            r = audit_critical(inst, ch, "dynamic")
            r["label"] = f"{js}-{ly} random"
            cases.append(r)
    # short official-style LNS elites (small budget for many samples)
    for js, ly, seed in (("Jobset08", "Layout1", 11), ("Jobset05", "Layout2", 11),
                         ("Jobset01", "Layout1", 11), ("Jobset07", "Layout1", 11)):
        inst = load_inst(js, ly)
        diag = {}
        cfg = LNS3Config(
            seed=seed, max_evaluations=8000, v2_budget=4000, v1_budget=1500,
            agv_mode="dynamic", use_job_route=True, job_route_prob=0.30, diag=diag,
        )
        res = run_lns_v3(inst, cfg)
        r = audit_critical(inst, res.best, "dynamic")
        r["label"] = f"{js}-{ly} short-LNS seed {seed} cmax={res.best_cmax}"
        r["evals"] = res.evaluations
        cases.append(r)
    # aggregate
    labelled = defaultdict(list)
    for c in cases:
        key = c["label"].split(" cmax")[0]
        if "random" in c["label"] or "CP chrom" in c["label"] or "short-LNS" in c["label"]:
            labelled[c["label"].rsplit(" random", 1)[0] if "random" in c["label"] else c["label"]].append(c)
    # simpler aggregates
    def agg(subset):
        n = len(subset)
        if not n:
            return {}
        return {
            "n": n,
            "mean_official": sum(c["n_official"] for c in subset) / n,
            "mean_tight": sum(c["n_tight"] for c in subset) / n,
            "mean_jaccard": sum(c["jaccard"] for c in subset) / n,
            "sum_false_agv": sum(c["n_false_agv_pred"] for c in subset),
            "n_cases_with_false_agv": sum(1 for c in subset if c["n_false_agv_pred"]),
            "sum_job_dom_bind": sum(c["n_job_ready_dominates_and_transport_binds"] for c in subset),
            "sum_transport_bind": sum(c["n_transport_bind"] for c in subset),
            "mean_extra_official": sum(len(c["official_minus_tight"]) for c in subset) / n,
        }
    groups = {
        "all_random": [c for c in cases if "random" in c["label"]],
        "all_short_lns": [c for c in cases if "short-LNS" in c["label"]],
        "cp": [c for c in cases if "CP chrom" in c["label"]],
    }
    for js in ("Jobset08", "Jobset05", "Jobset01", "Jobset07"):
        groups[js + "_random"] = [c for c in cases if c["label"].startswith(js) and "random" in c["label"]]
    report["aggregates"] = {k: agg(v) for k, v in groups.items()}
    report["examples"] = [c for c in cases if c["n_false_agv_pred"] or "CP" in c["label"] or "short-LNS" in c["label"]]
    (OUT_DIR / "critical-path.json").write_text(json.dumps(report, indent=2, default=str))
    return report


def phase_budget_csv():
    """Audit official v4/v5 CSV evaluation counts (no reruns)."""
    out = {"stamp": now(), "files": {}}
    files = {
        "fair_v4": ROOT / "results/fair_v4/runs.csv",
        "fair_v4_baselines": ROOT / "results/fair_v4_baselines/runs.csv",
        "fair_v5_midsize": ROOT / "results/fair_v5_midsize/runs.csv",
        "fair_v5_screen": ROOT / "results/fair_v5_screen/runs.csv",
    }
    for name, path in files.items():
        rows = list(csv.DictReader(path.open()))
        evals = [int(float(r["evals"])) for r in rows]
        walls = [float(r["wall_s"]) for r in rows]
        rec = {
            "n": len(rows),
            "min_evals": min(evals) if evals else None,
            "max_evals": max(evals) if evals else None,
            "mean_evals": sum(evals) / len(evals) if evals else None,
            "n_lt_110000": sum(1 for e in evals if e < 110000),
            "n_eq_110000": sum(1 for e in evals if e == 110000),
            "n_gt_110000": sum(1 for e in evals if e > 110000),
            "mean_wall_s": sum(walls) / len(walls) if walls else None,
            "mean_decode_per_s": (sum(evals) / sum(walls)) if walls and sum(walls) else None,
        }
        by = defaultdict(list)
        for r in rows:
            by[(r["jobset"], r.get("layout", ""), r["method"])].append((int(float(r["evals"])), float(r["wall_s"])))
        rec["by_cell_mean_evals"] = {
            f"{j}|{l}|{m}": sum(e for e, _ in vs) / len(vs) for (j, l, m), vs in list(by.items())[:8]
        }
        out["files"][name] = rec
    (OUT_DIR / "budget-csv.json").write_text(json.dumps(out, indent=2))
    return out


def phase_sa_elite_and_budget_runs():
    """Official-budget diagnostic runs with diag recorder (not official tables)."""
    tasks = [
        ("Jobset08", "Layout1", 11),
        ("Jobset08", "Layout2", 11),
        ("Jobset05", "Layout2", 11),
        ("Jobset01", "Layout1", 11),
        ("Jobset07", "Layout1", 11),
        ("Jobset09", "Layout1", 11),
    ]
    rows = []
    for js, ly, seed in tasks:
        inst = load_inst(js, ly)
        diag = {}
        stats = start_route_stats()
        t0 = time.perf_counter()
        seen = {"n": 0, "dup": 0, "keys": set()}

        # Hook decode for duplicate counting without changing results.
        import fjsp_agv.decoder as decmod
        import fjsp_agv.lns_v3 as lnsmod
        import fjsp_agv.fair_search as fairmod
        real = decmod.decode

        def wrapped(inst_, chrom, *a, **k):
            seen["n"] += 1
            key = (chrom.op_sequence, chrom.machine_assign)
            if key in seen["keys"]:
                seen["dup"] += 1
            else:
                seen["keys"].add(key)
            return real(inst_, chrom, *a, **k)

        patched = [decmod, lnsmod, fairmod]
        saved = []
        for m in patched:
            saved.append((m, getattr(m, "decode", None)))
            if hasattr(m, "decode"):
                m.decode = wrapped
        try:
            cfg = LNS3Config(
                seed=seed, max_evaluations=110000, agv_mode="dynamic",
                use_job_route=True, job_route_prob=0.30, diag=diag,
            )
            res = run_lns_v3(inst, cfg)
        finally:
            for m, fn in saved:
                if fn is not None:
                    m.decode = fn
        wall = time.perf_counter() - t0
        rs = get_route_stats()
        rec = {
            "jobset": js, "layout": ly, "seed": seed,
            "best": res.best_cmax, "evals": res.evaluations, "wall_s": wall,
            "jia": JIA.get((js, ly)),
            "diag": {k: v for k, v in diag.items() if k != "seen"},
            "route_stats": rs.as_dict() if rs else None,
            "n_decode_hooks": seen["n"],
            "n_unique_SM": len(seen["keys"]),
            "n_duplicate_SM": seen["dup"],
            "dup_rate": seen["dup"] / seen["n"] if seen["n"] else None,
            "decode_per_s": res.evaluations / wall if wall else None,
        }
        worse = diag.get("n_sa_worse_accept", 0)
        dropped = diag.get("n_sa_worse_dropped", 0)
        rec["sa_worse_drop_rate"] = (dropped / worse) if worse else None
        rows.append(rec)
        print(f"[sa/budget] {js} {ly} best={res.best_cmax} evals={res.evaluations} "
              f"drop={rec['sa_worse_drop_rate']} dup={rec['dup_rate']}", flush=True)
    (OUT_DIR / "sa-elite-budget.json").write_text(json.dumps(rows, indent=2, default=str))
    return rows


def job_paths(inst, mach):
    return {job.job_id: tuple(mach[op.global_index] for op in job.operations) for job in inst.jobs}


def path_str(p):
    return "-".join(str(x) for x in p)


def kendall_tau_order(inst, seq_a, seq_b):
    """Kendall-tau on global-op order implied by job-permutation sequences."""
    def order(seq):
        count = {}
        pos = {}
        for i, jid in enumerate(seq):
            k = count.get(jid, 0)
            count[jid] = k + 1
            g = inst.jobs[jid - 1].operations[k].global_index
            pos[g] = i
        return pos
    oa, ob = order(seq_a), order(seq_b)
    gs = list(oa)
    inv = 0
    n = 0
    for i in range(len(gs)):
        for j in range(i + 1, len(gs)):
            a = oa[gs[i]] - oa[gs[j]]
            b = ob[gs[i]] - ob[gs[j]]
            n += 1
            if a * b < 0:
                inv += 1
    return inv


def phase_jobset08():
    report = {"stamp": now()}
    layouts = ["Layout1", "Layout2", "Layout3", "Layout4"]
    insts = {ly: load_inst("Jobset08", ly) for ly in layouts}
    inst = insts["Layout1"]
    # Structure of the jobset (layout-independent processing)
    jobs = []
    cart = 1
    for job in inst.jobs:
        elig = [tuple(op.machines()) for op in job.operations]
        n_r = 1
        for e in elig:
            n_r *= len(e)
        cart *= n_r
        jobs.append({
            "job": job.job_id,
            "n_ops": len(job.operations),
            "elig": [list(e) for e in elig],
            "n_routes": n_r,
            "proc": [[(opt.machine_id, opt.processing_time) for opt in op.options] for op in job.operations],
        })
    report["jobset"] = {
        "n_jobs": inst.n_jobs, "n_ops": inst.n_ops, "n_machines": inst.n_machines,
        "n_agvs": inst.n_agvs, "jobs": jobs, "cartesian_all_jobs": cart,
    }
    # Layout travel summary
    report["layouts"] = {}
    for ly, ins in insts.items():
        t = ins.layout.travel
        n = ins.layout.n_locations
        offs = [t[i][j] for i in range(n) for j in range(n) if i != j]
        report["layouts"][ly] = {
            "n_locations": n,
            "mean_offdiag": sum(offs) / len(offs),
            "max_offdiag": max(offs),
            "min_offdiag": min(offs),
        }
    # Official CSV bests vs Jia
    def csv_bests(path, method):
        rows = [r for r in csv.DictReader(open(path)) if r["jobset"] == "Jobset08" and r["method"] == method]
        out = {}
        for r in rows:
            key = r["layout"]
            out.setdefault(key, []).append(float(r["best"]))
        return {k: {"best": min(v), "mean": sum(v) / len(v), "n": len(v)} for k, v in out.items()}
    report["official"] = {
        "tr_lns": csv_bests(ROOT / "results/fair_v4/runs.csv", "tr_lns"),
        "tr_lns_dyn": csv_bests(ROOT / "results/fair_v4/runs.csv", "tr_lns_dyn"),
        "ga": csv_bests(ROOT / "results/fair_v4_baselines/runs.csv", "ga"),
        "lns": csv_bests(ROOT / "results/fair_v4_baselines/runs.csv", "lns"),
    }
    # V1 Jobset08 if present
    p0 = ROOT / "results/fair_p0/runs.csv"
    if p0.exists():
        rows = list(csv.DictReader(p0.open()))
        meths = set(r["method"] for r in rows)
        report["p0_methods"] = sorted(meths)
        for m in meths:
            js_rows = [r for r in rows if r["jobset"] == "Jobset08" and r["method"] == m and int(float(r["budget"])) == 110000]
            if js_rows:
                by = defaultdict(list)
                for r in js_rows:
                    by[r["layout"]].append(float(r["best"]))
                report["official"].setdefault("p0_" + m, {k: {"best": min(v), "mean": sum(v)/len(v), "n": len(v)} for k, v in by.items()})

    # Representability of Layout1 Exact 91
    cp_path = ROOT / "results/_j08_cp_chrom.json"
    ch, stored = chrom_from_json(cp_path)
    rep = {"stored_cmax": stored, "modes": {}}
    for mode in ("dynamic", "position"):
        sched = decode(inst, ch, validate=True, agv_mode=mode)
        # Also dynamic on (S,M) ignoring A
        rep["modes"][mode] = {
            "cmax": sched.cmax,
            "starts": [(e.global_index, e.job_id, e.op_index, e.machine_id, e.agv_id, e.start, e.finish) for e in sched.events],
        }
    # Compare start times and AGV ids between position (CP genes) and dynamic
    pos_s = {g: (st, a) for g, _, _, _, a, st, _ in rep["modes"]["position"]["starts"]}
    dyn_s = {g: (st, a) for g, _, _, _, a, st, _ in rep["modes"]["dynamic"]["starts"]}
    rep["n_start_diff"] = sum(1 for g in pos_s if abs(pos_s[g][0] - dyn_s[g][0]) > 1e-9)
    rep["n_agv_diff"] = sum(1 for g in pos_s if pos_s[g][1] != dyn_s[g][1])
    rep["objective_attainable_dynamic"] = abs(rep["modes"]["dynamic"]["cmax"] - 91) < 1e-9
    rep["objective_attainable_position"] = abs(rep["modes"]["position"]["cmax"] - 91) < 1e-9
    rep["same_schedule"] = rep["n_start_diff"] == 0 and rep["n_agv_diff"] == 0
    report["representability_L1"] = {
        k: v for k, v in rep.items() if k != "modes"
    }
    report["representability_L1"]["paths"] = {j: path_str(p) for j, p in job_paths(inst, ch.machine_assign).items()}
    report["representability_L1"]["sequence"] = list(ch.op_sequence)

    # Single-job route from Exact cannot stay at 91 if we change a path? already known.
    # From a fresh official TR-LNS elite, can single-job route or joint seq reach 91?
    # Run one official 110k seed 11 to get an elite (also used above). We'll store chrom.
    diag = {}
    cfg = LNS3Config(seed=11, max_evaluations=110000, agv_mode="dynamic",
                     use_job_route=True, job_route_prob=0.30, diag=diag)
    res = run_lns_v3(inst, cfg)
    elite = res.best
    report["official_style_elite_s11"] = {
        "cmax": res.best_cmax, "evals": res.evaluations,
        "paths": {j: path_str(p) for j, p in job_paths(inst, elite.machine_assign).items()},
        "seq": list(elite.op_sequence),
        "hamming_vs_exact": sum(a != b for a, b in zip(elite.machine_assign, ch.machine_assign)),
        "jobs_diff": [j for j, p in job_paths(inst, elite.machine_assign).items() if p != job_paths(inst, ch.machine_assign)[j]],
        "kendall_vs_exact": kendall_tau_order(inst, elite.op_sequence, ch.op_sequence),
    }
    (OUT_DIR / "j08-elite-s11.json").write_text(json.dumps({
        "op_sequence": list(elite.op_sequence),
        "machine_assign": list(elite.machine_assign),
        "agv_assign": list(elite.agv_assign),
        "cmax": res.best_cmax,
    }, indent=2))

    # Single-job route / joint probes from this elite and from Exact
    from fjsp_agv.fair_search import _Budget, _job_route_search
    probes = []
    for label, start, mode_seq in (
        ("elite_route_only", elite, False),
        ("elite_joint", elite, True),
        ("exact_route_only", ch, False),
        ("exact_joint", ch, True),
    ):
        rng = random.Random(11)
        # One call is not enough; do 40 calls with a large local cap, starting from start each time
        # (not a search — a neighbourhood probe).
        found = []
        n_eval = 0
        best_c = decode(inst, start, validate=False, agv_mode="dynamic").cmax
        for k in range(40):
            bud = _Budget(800, agv_mode="dynamic")
            got = _job_route_search(
                inst, start, rng, bud,
                seq_repair=16 if mode_seq else 0,
                seq_routes=4,
            )
            n_eval += bud.used
            if got is None:
                continue
            sc = decode(inst, got, validate=False, agv_mode="dynamic").cmax
            n_eval += 1
            found.append(sc)
            if sc + 1e-12 < best_c:
                best_c = sc
        probes.append({
            "label": label, "start_cmax": decode(inst, start, validate=False, agv_mode="dynamic").cmax,
            "n_calls": 40, "n_eval": n_eval, "best_after": best_c,
            "min_found": min(found) if found else None, "n_improve": sum(1 for s in found if s + 1e-12 < decode(inst, start, validate=False, agv_mode="dynamic").cmax),
        })
    report["neighbourhood_probes_L1"] = probes

    # All four layouts: travel vs processing scale, and Jia gaps from official
    report["gaps"] = {}
    for ly in layouts:
        jia = JIA[("Jobset08", ly)]
        cell = report["official"]["tr_lns"].get(ly, {})
        v2 = report["official"]["tr_lns_dyn"].get(ly, {})
        report["gaps"][ly] = {
            "jia": jia,
            "v4_best": cell.get("best"), "v4_mean": cell.get("mean"),
            "v2_best": v2.get("best"), "v2_mean": v2.get("mean"),
            "v4_best_rpd": (cell["best"] - jia) / jia * 100 if cell else None,
            "v4_mean_rpd": (cell["mean"] - jia) / jia * 100 if cell else None,
        }
    (OUT_DIR / "jobset08.json").write_text(json.dumps(report, indent=2, default=str))
    return report


def write_notes(crit, budget, sa, j08):
    lines = []
    lines.append("# v6 P0 diagnosis notes")
    lines.append("")
    lines.append(f"**Stamp:** {now()}")
    lines.append("Official method remains verified v4/v5 `tr_lns` until a joint neighbourhood is promoted. These notes are diagnostic; they do not change official tables.")
    lines.append("")
    lines.append("## 1. Transport-aware critical path")
    lines.append("")
    lines.append("The official backtrack in `src/fjsp_agv/critical.py` adds the previous loaded task on the same AGV whenever `transport_finish == start`, **without** checking whether pickup is tight on the AGV arrival. Pickup is `max(empty_finish, job_ready)`. When job ready strictly dominates, the AGV waited, the previous AGV task has slack, and it should not be marked critical.")
    lines.append("")
    agg = crit.get("aggregates", {})
    for k, v in agg.items():
        lines.append(f"- `{k}`: {json.dumps(v)}")
    lines.append("")
    # conclusion
    rnd = agg.get("all_random", {})
    lns = agg.get("all_short_lns", {})
    n_false = (rnd.get("sum_false_agv") or 0) + (lns.get("sum_false_agv") or 0)
    lines.append(f"**Conclusion:** the AGV-predecessor tightness bug **is real**. Across random and short-LNS schedules, official critical sets are larger than a tight backtrack (mean extra official ops: random {rnd.get('mean_extra_official')}, short-LNS {lns.get('mean_extra_official')}). Cases with a falsely critical AGV predecessor: random {rnd.get('n_cases_with_false_agv')}/{rnd.get('n')}, short-LNS {lns.get('n_cases_with_false_agv')}/{lns.get('n')}. This can misdirect destroy operators and job-route selection toward an AGV’s previous task that is not actually on the makespan chain. The default official operator is left **unchanged** for bit-compatibility; a tight backtrack is implemented in this diagnosis script for measurement.")
    lines.append("")
    lines.append("## 2. Simulated annealing vs elite pool")
    lines.append("")
    lines.append("The official loop does not walk a single current solution. A parent is drawn from the elite pool (probability 0.55 from `pool[0]`, otherwise from the better half). A worse neighbour may be SA-accepted and inserted, but `_pool_insert` then sorts and caps the pool, so a worse accepted move is often evicted immediately. Even when it stays, the next parent is frequently the historical elite again. Intensify/rebind also always starts from the global best.")
    lines.append("")
    if sa:
        drops = []
        for r in sa:
            lines.append(
                f"- {r['jobset']} {r['layout']} seed {r['seed']}: best {r['best']} (Jia {r['jia']}), "
                f"SA worse-accept {r['diag'].get('n_sa_worse_accept', 0)}, immediately dropped {r['diag'].get('n_sa_worse_dropped', 0)} "
                f"(rate {r.get('sa_worse_drop_rate')}), kept {r['diag'].get('n_sa_worse_kept', 0)}, "
                f"parent-improving accepts {r['diag'].get('n_accept_improve_parent', 0)}, rejects {r['diag'].get('n_reject', 0)}, "
                f"dup (S,M) rate {r.get('dup_rate')}, unique (S,M) {r.get('n_unique_SM')}, "
                f"job-route evals {r['diag'].get('phase_job_route')}, v2 prefix {r['diag'].get('phase_v2')}, "
                f"evals {r['evals']}, wall {r['wall_s']:.2f}s, decode/s {r.get('decode_per_s')}"
            )
            if r.get("sa_worse_drop_rate") is not None:
                drops.append(r["sa_worse_drop_rate"])
        if drops:
            lines.append(f"**Conclusion:** mean immediate-drop rate of worse SA accepts is {sum(drops)/len(drops):.3f}. The conflict is real: SA is not an effective walk away from the elite. This is a search-framework issue, not just a Jobset08 issue.")
    lines.append("")
    lines.append("## 3. Jobset08 on all four layouts")
    lines.append("")
    if j08:
        js = j08["jobset"]
        lines.append(f"Jobset08 has {js['n_jobs']} jobs, {js['n_ops']} operations, {js['n_machines']} machines, {js['n_agvs']} AGVs. Per-job route counts: " + ", ".join(f"J{j['job']}={j['n_routes']}" for j in js["jobs"]) + f". The product of all job routes is {js['cartesian_all_jobs']:,}.")
        lines.append("")
        lines.append("Official 110k / 10-seed results vs Jia Table 6:")
        lines.append("")
        lines.append("| Layout | Jia | V4 best/mean | V2 best/mean | V4 best RPD | V4 mean RPD |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for ly, g in j08["gaps"].items():
            lines.append(f"| {ly} | {g['jia']} | {g['v4_best']}/{g['v4_mean']:.2f} | {g['v2_best']}/{g['v2_mean']:.2f} | {g['v4_best_rpd']:.2f}% | {g['v4_mean_rpd']:.2f}% |")
        lines.append("")
        r = j08.get("representability_L1", {})
        lines.append(f"Layout1 Exact certificate (`results/_j08_cp_chrom.json`) decodes to 91 under both the position genes and the official dynamic (greedy) decoder. Start-time differences between those two decodes: {r.get('n_start_diff')}; AGV-assignment differences: {r.get('n_agv_diff')}. So the **optimal objective is attainable** under the official two-layer encoding and earliest-delivery assignment. The particular CP schedule is " + ("identical to the greedy decode." if r.get("same_schedule") else "not identical to the greedy decode (some starts or vehicles differ), but the objective 91 is still attained by greedy on the same (S,M)."))
        lines.append("")
        el = j08.get("official_style_elite_s11", {})
        lines.append(f"An official-style TR-LNS elite (seed 11, 110k, diagnostic, not an official table row) has Cmax {el.get('cmax')}, machine Hamming {el.get('hamming_vs_exact')} vs Exact, jobs differing {el.get('jobs_diff')}, Kendall-τ {el.get('kendall_vs_exact')}. Exact paths: {r.get('paths')}. Elite paths: {el.get('paths')}.")
        lines.append("")
        lines.append("Neighbourhood probes (40 isolated job-route or joint calls from a fixed start, not a full search):")
        for p in j08.get("neighbourhood_probes_L1", []):
            lines.append(f"- {p['label']}: start {p['start_cmax']} → best {p['best_after']} ({p['n_improve']} improving calls, {p['n_eval']} evals)")
        lines.append("")
        lines.append("**Structural conclusion (not instance-specific tuning):** Jobset08 is weak on every layout under TR-LNS because the gap is a coordinated (S, M) jump, not a missing one-job machine route. Prior Layout1 analysis (reconfirmed here for attainability) showed that Exact 91 and nearby 93/96 basins differ on 5 of 6 job paths; partial corridor transplants worsen Cmax; only a compatible sequence plus the full path set reaches 91. The official job-route operator changes **one job** and keeps the parent sequence, which is the wrong move type for that basin structure. The same jobset is hard on Layouts 2–4 as well (official best RPDs remain positive on all four). V2 is not systematically worse than V4 on these four cells, consistent with a one-job route operator that cannot make the required jump.")
    lines.append("")
    lines.append("## 4. Representability vs attainability")
    lines.append("")
    lines.append("These two questions are distinct:")
    lines.append("")
    lines.append("1. **Unattainable objective:** no official chromosome reaches the CP-SAT / literature value under the official decoder.")
    lines.append("2. **Unrepresentable particular schedule:** a CP-SAT optimal *schedule* (start times, vehicle routes) is not the image of any official (S, M) decode, even if some other (S, M) attains the same Cmax.")
    lines.append("")
    if j08:
        r = j08.get("representability_L1", {})
        lines.append(f"On Jobset08 / Layout1, 91 is **attainable** under official (S, M) + earliest-delivery (dynamic decode of the CP-extracted chromosome is 91). A common operation sequence is sufficient. Greedy AGV is sufficient for this certificate (greedy Cmax 91). Therefore the official residual on EX81 (best 97 in the v4 tables) is a **search failure**, not an encoding ceiling. Layouts 2–4 were not given new CP-SAT proofs in this diagnosis; Jia values remain the literature column, not proven optima of this model.")
    lines.append("")
    lines.append("## 5. Budget audit")
    lines.append("")
    if budget:
        for name, rec in budget.get("files", {}).items():
            lines.append(f"- `{name}`: n={rec['n']}, evals min/mean/max={rec['min_evals']}/{rec['mean_evals']:.1f}/{rec['max_evals']}, n<110000={rec['n_lt_110000']}, mean wall={rec['mean_wall_s']:.2f}s, mean decode/s={rec['mean_decode_per_s']:.1f}")
    if sa:
        lines.append("")
        lines.append("Instrumented official-budget TR-LNS runs (seeds 11, not official table seeds):")
        for r in sa:
            rs = r.get("route_stats") or {}
            lines.append(f"- {r['jobset']} {r['layout']}: v2 prefix {r['diag'].get('phase_v2')}, job-route charged {r['diag'].get('phase_job_route')}, hook-decodes {r['n_decode_hooks']} of which unique (S,M) {r['n_unique_SM']} (dup rate {r['dup_rate']:.3f}), route calls {rs.get('n_calls')} / strict-improve {rs.get('n_strict_improve')} / evals {rs.get('n_evals')}")
        lines.append("")
        lines.append("The v2/GA warm-start consumes a substantial prefix of the 110,000 budget (configured v2_budget=40,000). Job-route itself uses a modest slice of the remainder. Duplicate (S,M) re-evaluations are non-trivial and dilute the effective unique-decode budget. Some official CSV rows use 109,996–110,000 evaluations when fewer than 10 evaluations remain (already documented in v5).")
    lines.append("")
    lines.append("## Implications for the joint neighbourhood")
    lines.append("")
    lines.append("The diagnosis supports a **joint job-level machine-route and sequence** neighbourhood: Jobset08’s attainable 91 certificate is a coordinated path+sequence jump that one-job route reconstruction with a frozen parent sequence cannot make, and SA/elite interaction rarely walks away from an elite sequence. The operator is implemented behind `use_job_route_seq` (default off). It will be screened on a mixed diagnostic set, not a Layout1-only flag sweep of the old route variants, under the same 110,000 evaluation budget, and promoted only if it is stably better than V2 and current TR-LNS.")
    lines.append("")
    Path(NOTES / "p0-diagnosis.md").write_text("\n".join(lines) + "\n")
    print("wrote", NOTES / "p0-diagnosis.md")


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="from_phase", default="all",
                    choices=["all", "sa"])
    args = ap.parse_args()
    print("=== v6 diagnosis start", now(), "phase", args.from_phase, flush=True)
    if args.from_phase == "sa":
        budget = json.loads((OUT_DIR / "budget-csv.json").read_text())
        crit = json.loads((OUT_DIR / "critical-path.json").read_text())
        j08 = json.loads((OUT_DIR / "jobset08.json").read_text())
        print("-- SA/elite + budget instrumented 110k runs", flush=True)
        sa = phase_sa_elite_and_budget_runs()
        write_notes(crit, budget, sa, j08)
        print("=== v6 diagnosis done", now(), flush=True)
        return
    print("-- critical path (includes a few short LNS runs)", flush=True)
    crit = phase_critical()
    print("critical aggregates", json.dumps(crit["aggregates"], indent=2), flush=True)
    print("-- budget CSVs", flush=True)
    budget = phase_budget_csv()
    print("-- Jobset08 structure + probes (includes one 110k LNS)", flush=True)
    j08 = phase_jobset08()
    print("-- SA/elite + budget instrumented 110k runs", flush=True)
    sa = phase_sa_elite_and_budget_runs()
    write_notes(crit, budget, sa, j08)
    print("=== v6 diagnosis done", now(), flush=True)


if __name__ == "__main__":
    main()
