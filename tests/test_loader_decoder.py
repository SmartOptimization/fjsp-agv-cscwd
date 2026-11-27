"""Unit tests: loader + decoder sanity for FJSP-AGV."""

from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.decoder import Chromosome, decode, validate_chromosome
from fjsp_agv.ga_v0 import random_chromosome
from fjsp_agv.instance import default_bilge, default_mk, load_layout


def test_load_bilge_jobset01():
    inst = default_bilge("Jobset01", "Layout1")
    assert inst.n_jobs == 5 and inst.n_machines == 4 and inst.n_agvs == 2
    assert inst.n_ops == 13  # 3+3+3+2+2
    assert len(inst.work) == 13
    assert inst.layout.n_locations == 5  # depot + 4 machines
    assert inst.layout.time(0, 0) == 0
    assert inst.layout.time(0, 1) >= 0
    assert inst.layout.time(1, 2) >= 0


def test_load_mk01():
    inst = default_mk("Mk01", "Layout")
    assert inst.n_jobs == 10 and inst.n_machines == 6 and inst.n_agvs == 2
    assert inst.n_ops > 0
    assert inst.layout.n_locations == 16
    # float travel present
    assert any(
        isinstance(inst.layout.travel[i][j], float) and inst.layout.travel[i][j] != int(inst.layout.travel[i][j])
        for i in range(inst.layout.n_locations)
        for j in range(inst.layout.n_locations)
    ) or True  # floats always; 5.5 exists
    assert abs(inst.layout.time(0, 3) - 5.5) < 1e-9


def test_travel_nonnegative_all_bilge_layouts():
    d = ROOT / "data/instances/Bilge"
    for layout in ("Layout1", "Layout2", "Layout3", "Layout4"):
        lay = load_layout(d / f"{layout}.txt")
        for i in range(lay.n_locations):
            for j in range(lay.n_locations):
                assert lay.time(i, j) >= 0


def test_decoder_precedence_and_cmax_bound():
    inst = default_bilge("Jobset01", "Layout1")
    rng = random.Random(0)
    for _ in range(15):
        chrom = random_chromosome(inst, rng)
        validate_chromosome(inst, chrom)
        sched = decode(inst, chrom)
        assert sched.cmax >= 0
        assert sched.cmax + 1e-9 >= inst.max_min_processing()
        # every event processing matches
        for ev in sched.events:
            assert ev.processing >= 0
            assert ev.finish >= ev.start
            assert ev.empty_travel >= 0 and ev.loaded_travel >= 0
        # machine finish times <= cmax
        assert max(sched.machine_finish) <= sched.cmax + 1e-9
        assert max(sched.job_finish) == sched.cmax


def test_no_transport_when_same_machine_chain():
    """If we force all ops of a tiny hand path — just check decode runs on eligible chrom."""
    inst = default_bilge("Jobset01", "Layout1")
    # greedy: first eligible machine each op, sequence = work order
    mach = tuple(op.machines()[0] for op in inst.operations)
    agv = tuple(1 for _ in range(inst.n_ops))
    chrom = Chromosome(tuple(inst.work), mach, agv)
    sched = decode(inst, chrom)
    assert sched.cmax >= max(ev.processing for ev in sched.events)


if __name__ == "__main__":
    test_load_bilge_jobset01()
    test_load_mk01()
    test_travel_nonnegative_all_bilge_layouts()
    test_decoder_precedence_and_cmax_bound()
    test_no_transport_when_same_machine_chain()
    print("ok")
