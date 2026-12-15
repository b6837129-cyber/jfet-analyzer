"""Unit tests for the JFET transfer model (Lab 05 acceptance cases J1-J3, J6)."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from src.jfet_model import (  # noqa: E402
    ValidationError,
    generate_transfer_curve,
    shockley_id_a,
    validate_jfet_params,
)


class TestTransferEndpoints(unittest.TestCase):
    def test_j1_vgs_zero_gives_idss(self) -> None:
        """J1: VGS = 0 V -> ID = IDSS = 8 mA."""
        id_a = shockley_id_a(0.0, 8.0, -4.0)
        self.assertAlmostEqual(id_a * 1000.0, 8.0, places=9)

    def test_j2_vgs_at_vp_is_cutoff(self) -> None:
        """J2: VGS = VP -> ID = 0 mA (cutoff boundary)."""
        id_a = shockley_id_a(-4.0, 8.0, -4.0)
        self.assertEqual(id_a, 0.0)

    def test_j2_below_vp_stays_cutoff(self) -> None:
        """J2 extended: VGS < VP also cutoff."""
        self.assertEqual(shockley_id_a(-6.0, 8.0, -4.0), 0.0)

    def test_j3_midpoint_matches_manual(self) -> None:
        """J3: VGS = -2 V -> ID = 8*(1-0.5)^2 = 2 mA."""
        id_a = shockley_id_a(-2.0, 8.0, -4.0)
        self.assertAlmostEqual(id_a * 1000.0, 2.0, places=9)


class TestTransferCurve(unittest.TestCase):
    def test_curve_spans_vp_to_zero(self) -> None:
        curve = generate_transfer_curve(8.0, -4.0, points=11)
        self.assertEqual(len(curve), 11)
        self.assertAlmostEqual(curve[0].vgs_v, -4.0, places=12)
        self.assertAlmostEqual(curve[-1].vgs_v, 0.0, places=12)
        self.assertEqual(curve[0].id_a, 0.0)
        self.assertAlmostEqual(curve[-1].id_ma, 8.0, places=9)

    def test_curve_is_monotonic_increasing(self) -> None:
        curve = generate_transfer_curve(8.0, -4.0, points=50)
        currents = [p.id_a for p in curve]
        self.assertEqual(currents, sorted(currents))

    def test_curve_rejects_too_few_points(self) -> None:
        with self.assertRaises(ValidationError):
            generate_transfer_curve(8.0, -4.0, points=1)


class TestInputValidation(unittest.TestCase):
    def test_j6_positive_vp_is_rejected(self) -> None:
        """J6: VP >= 0 must be rejected for N-channel convention."""
        with self.assertRaises(ValidationError):
            validate_jfet_params(8.0, 4.0)
        with self.assertRaises(ValidationError):
            shockley_id_a(0.0, 8.0, 4.0)

    def test_positive_vgs_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            shockley_id_a(0.5, 8.0, -4.0)

    def test_non_positive_idss_is_rejected(self) -> None:
        for bad in (0.0, -1.0):
            with self.assertRaises(ValidationError):
                validate_jfet_params(bad, -4.0)


if __name__ == "__main__":
    unittest.main()

