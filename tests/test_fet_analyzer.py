"""Validation tests for Lab 06 EE01–EE09 FET/bias coverage."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from src.fet_analyzer import ValidationError, analyze_fet, mos_id_ma, shockley_id_ma


class TestLab06ReferenceCases(unittest.TestCase):
    def test_ee02_jfet_self_bias(self):
        r = analyze_fet("JFET", "self", 15, 2, 1, idss_ma=8, vp_v=-4)
        self.assertAlmostEqual(r.vgs_v, -2.0, places=6)
        self.assertAlmostEqual(r.id_ma, 2.0, places=6)
        self.assertAlmostEqual(r.vds_v, 9.0, places=6)
        self.assertEqual(r.status, "MODEL_VALID")

    def test_ee03_jfet_divider(self):
        r = analyze_fet("JFET", "divider", 15, 1, 1, idss_ma=8, vp_v=-4,
                        r1_kohm=400, r2_kohm=100)
        self.assertAlmostEqual(r.vg_v, 3.0, places=6)
        self.assertAlmostEqual(r.vgs_v, -1.127017, places=5)
        self.assertGreater(r.id_ma, 0)

    def test_ee04_dmos_fixed_positive_vgs(self):
        r = analyze_fet("dMOSFET", "fixed", 15, .5, 0, idss_ma=8, vp_v=-4, vg_v=1)
        self.assertEqual(r.vgs_v, 1.0)
        self.assertAlmostEqual(r.id_ma, 12.5, places=6)

    def test_ee06_dmos_divider(self):
        r = analyze_fet("dMOSFET", "divider", 15, .5, .2, idss_ma=8, vp_v=-4,
                        r1_kohm=400, r2_kohm=100)
        self.assertAlmostEqual(r.vg_v, 3.0, places=6)
        self.assertGreater(r.id_ma, 0)

    def test_ee07_emos_fixed(self):
        r = analyze_fet("eMOSFET", "fixed", 15, 2, 0, vt_v=2, k_ma_v2=1, vg_v=4)
        self.assertAlmostEqual(r.id_ma, 4.0, places=6)
        self.assertAlmostEqual(r.vds_v, 7.0, places=6)

    def test_ee08_emos_divider(self):
        r = analyze_fet("eMOSFET", "divider", 15, 2, .5, vt_v=2, k_ma_v2=.5,
                        r1_kohm=200, r2_kohm=100)
        self.assertAlmostEqual(r.vg_v, 5.0, places=6)
        self.assertGreater(r.id_ma, 0)

    def test_ee09_emos_feedback(self):
        r = analyze_fet("eMOSFET", "feedback", 12, 2, 0, vt_v=2, k_ma_v2=1)
        self.assertAlmostEqual(r.vgs_v, r.vd_v, places=6)
        self.assertGreater(r.id_ma, 0)


class TestCoverageAndLimits(unittest.TestCase):
    def test_ee01_fixed_jfet(self):
        r = analyze_fet("JFET", "fixed", 15, 1, 0, idss_ma=8, vp_v=-4, vg_v=-2)
        self.assertAlmostEqual(r.id_ma, 2.0, places=6)

    def test_ee05_dmos_self_bias(self):
        r = analyze_fet("dMOSFET", "self", 15, 1, .5, idss_ma=8, vp_v=-4)
        self.assertGreater(r.id_ma, 0)
        self.assertIn(r.status, ("MODEL_VALID", "WARNING_NOT_SATURATION"))

    def test_emos_fixed_cutoff(self):
        r = analyze_fet("eMOSFET", "fixed", 15, 2, 0, vt_v=2, k_ma_v2=1, vg_v=1)
        self.assertEqual(r.status, "CUTOFF")
        self.assertEqual(r.id_ma, 0.0)

    def test_low_vdd_warns_not_saturation(self):
        r = analyze_fet("JFET", "self", 6, 2, 1, idss_ma=8, vp_v=-4)
        self.assertEqual(r.status, "WARNING_NOT_SATURATION")
        self.assertLess(r.vds_v, r.vgs_v - r.vp_v if hasattr(r, "vp_v") else 2)

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaises(ValidationError):
            analyze_fet("JFET", "fixed", 15, 1, 0, idss_ma=8, vp_v=4, vg_v=-2)
        with self.assertRaises(ValidationError):
            analyze_fet("eMOSFET", "fixed", 15, 2, 0, vt_v=2, k_ma_v2=0, vg_v=4)


class TestTransferFunctions(unittest.TestCase):
    def test_shockley_midpoint(self):
        self.assertAlmostEqual(shockley_id_ma(-2, 8, -4), 2.0)

    def test_dmos_positive_vgs(self):
        self.assertAlmostEqual(shockley_id_ma(1, 8, -4, True), 12.5)

    def test_mos_cutoff_and_threshold(self):
        self.assertEqual(mos_id_ma(2, 2, 1), 0.0)
        self.assertAlmostEqual(mos_id_ma(4, 2, 1), 4.0)


if __name__ == "__main__":
    unittest.main()
