"""Unit tests for the self-bias solver and operating-region check (J4, J5)."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from src.self_bias import solve_self_bias  # noqa: E402


class TestSelfBiasValidSaturation(unittest.TestCase):
    def test_j4_q_point_matches_manual_solution(self) -> None:
        """J4: VGSQ=-2V, IDQ=2mA, VDSQ=9V, saturated."""
        result = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(result.vgs_v, -2.0, places=6)
        self.assertAlmostEqual(result.id_ma, 2.0, places=6)
        self.assertAlmostEqual(result.vds_v, 9.0, places=6)
        self.assertEqual(result.status, "VALID_SATURATION")

    def test_j4_satisfies_bias_line_relation(self) -> None:
        """VGS = -ID*RS must hold within numerical tolerance."""
        result = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(result.vgs_v, -result.id_a * result.rs_ohm, delta=1e-6)


class TestSelfBiasWarning(unittest.TestCase):
    def test_j5_low_vdd_reports_warning_not_false_success(self) -> None:
        """J5: VDD=6V -> VDS=0V < VGS-VP=2V, must warn."""
        result = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
        self.assertEqual(result.status, "WARNING_NOT_SATURATION")
        self.assertLess(result.vds_v, result.vgs_v - result.vp_v)
        self.assertIn("invalid", result.message.lower())


class TestSelfBiasValidation(unittest.TestCase):
    def test_rs_zero_is_rejected(self) -> None:
        with self.assertRaises(Exception):
            solve_self_bias(15.0, 2.0, 0.0, 8.0, -4.0)

    def test_negative_rd_is_rejected(self) -> None:
        with self.assertRaises(Exception):
            solve_self_bias(15.0, -1.0, 1.0, 8.0, -4.0)

    def test_non_positive_vdd_is_rejected(self) -> None:
        with self.assertRaises(Exception):
            solve_self_bias(0.0, 2.0, 1.0, 8.0, -4.0)


if __name__ == "__main__":
    unittest.main()

