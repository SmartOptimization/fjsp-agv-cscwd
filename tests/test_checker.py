"""Unit tests for the independent FJSP–AGV schedule auditor."""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

ROOT = Path("/workspace/fjsp-agv-cscwd")
sys.path.insert(0, str(ROOT / "src"))

from fjsp_agv.checker import check_schedule
from fjsp_agv.decoder import decode
from fjsp_agv.ga_v0 import random_chromosome
from fjsp_agv.instance import load_nsga_instance

BILGE = ROOT / "data/instances/Bilge"


class TestChecker(unittest.TestCase):
    def test_random_jobset01(self):
        inst = load_nsga_instance(BILGE, "Jobset01", "Layout1")
        rng = random.Random(0)
        for _ in range(20):
            chrom = random_chromosome(inst, rng)
            result = check_schedule(inst, chrom)
            self.assertTrue(result.ok, result.errors)
            self.assertAlmostEqual(result.cmax, decode(inst, chrom).cmax)

    def test_all_layouts_jobset08(self):
        rng = random.Random(1)
        for layout in ("Layout1", "Layout2", "Layout3", "Layout4"):
            inst = load_nsga_instance(BILGE, "Jobset08", layout)
            chrom = random_chromosome(inst, rng)
            result = check_schedule(inst, chrom)
            self.assertTrue(result.ok, (layout, result.errors))


if __name__ == "__main__":
    unittest.main()
