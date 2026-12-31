import re
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from harmonic_derating_calc import (  # noqa: E402
    compute_hvf,
    compute_thd_percent,
    generate_plot,
    nema_mg1_derating_factor,
)


class TestHarmonicDerating(unittest.TestCase):
    CLEAN_BUS = {5: 0.035, 7: 0.025, 11: 0.015, 13: 0.012, 17: 0.008, 19: 0.006}
    DISTORTED_BUS = {5: 0.095, 7: 0.065, 11: 0.040, 13: 0.032, 17: 0.020, 19: 0.015}
    VFD_POLLUTED_BUS = {5: 0.140, 7: 0.105, 11: 0.070, 13: 0.050, 17: 0.035, 19: 0.025}

    def test_thd_percent_reference_cases(self):
        self.assertAlmostEqual(compute_thd_percent({}), 0.0, places=6)
        self.assertAlmostEqual(compute_thd_percent({1: 1.0}), 0.0, places=6)
        self.assertAlmostEqual(compute_thd_percent(self.CLEAN_BUS), 4.8156, places=3)
        self.assertAlmostEqual(compute_thd_percent(self.DISTORTED_BUS), 12.8448, places=3)
        self.assertAlmostEqual(compute_thd_percent(self.VFD_POLLUTED_BUS), 19.9687, places=3)

    def test_hvf_reference_cases_and_order_filtering(self):
        self.assertAlmostEqual(compute_hvf(self.CLEAN_BUS), 0.0193, places=4)
        self.assertAlmostEqual(compute_hvf(self.DISTORTED_BUS), 0.0517, places=4)
        self.assertAlmostEqual(compute_hvf(self.VFD_POLLUTED_BUS), 0.0790, places=4)
        # Even and triplen orders (2, 3, 4, 6, 9, 15) must be excluded per NEMA MG 1 Part 30
        with_excluded = dict(self.CLEAN_BUS)
        with_excluded.update({2: 0.05, 3: 0.08, 4: 0.03, 6: 0.04, 9: 0.07, 15: 0.05})
        self.assertAlmostEqual(compute_hvf(with_excluded), compute_hvf(self.CLEAN_BUS), places=9)

    def test_reject_negative_harmonic_inputs(self):
        with self.assertRaises(ValueError):
            compute_thd_percent({5: -0.01})
        with self.assertRaises(ValueError):
            compute_hvf({7: -0.02})

    def test_nema_mg1_derating_curve_boundaries_and_monotonicity(self):
        df_clean = float(nema_mg1_derating_factor(np.array([compute_hvf(self.CLEAN_BUS)]))[0])
        df_heavy = float(nema_mg1_derating_factor(np.array([compute_hvf(self.DISTORTED_BUS)]))[0])
        df_severe = float(nema_mg1_derating_factor(np.array([compute_hvf(self.VFD_POLLUTED_BUS)]))[0])
        self.assertAlmostEqual(df_clean, 1.000, places=3)
        self.assertAlmostEqual(df_heavy, 0.945, places=3)
        self.assertAlmostEqual(df_severe, 0.854, places=3)
        # Exact boundary points (zero, knee 0.02, ceiling 0.12, and NaN above 0.12)
        self.assertAlmostEqual(float(nema_mg1_derating_factor(np.array([0.00]))[0]), 1.00, places=6)
        self.assertAlmostEqual(float(nema_mg1_derating_factor(np.array([0.02]))[0]), 1.00, places=6)
        self.assertAlmostEqual(float(nema_mg1_derating_factor(np.array([0.12]))[0]), 0.68, places=6)
        self.assertTrue(np.isnan(float(nema_mg1_derating_factor(np.array([0.1201]))[0])))
        self.assertTrue(np.isnan(float(nema_mg1_derating_factor(np.array([0.25]))[0])))

        grid = np.linspace(0.0, 0.12, 121)
        curve = nema_mg1_derating_factor(grid)
        self.assertTrue(np.all(np.diff(curve) <= 1e-12), "Derating curve must be non-increasing")

    def test_generate_plot_writes_valid_png(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            out_png = Path(tmpdir) / "harmonic_test.png"
            generate_plot(str(out_png))
            self.assertTrue(out_png.exists())
            data = out_png.read_bytes()
            self.assertGreater(len(data), 10_000)
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_web_app_offline_scope_and_nema_curve_parity(self):
        html_path = REPO_ROOT / "index.html"
        self.assertTrue(html_path.exists(), "GitHub Pages index.html must exist")
        html = html_path.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"<script[^>]+src=['\"]https?://", html, re.IGNORECASE))
        self.assertIsNone(re.search(r"<link[^>]+href=['\"]https?://", html, re.IGNORECASE))
        self.assertIn("[0.00, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.12]", html)
        self.assertIn("[1.00, 1.00, 0.99, 0.97, 0.95, 0.92, 0.89, 0.85, 0.81, 0.77, 0.68]", html)
        self.assertIn("IEEE Std 519-2022", html)
        self.assertIn("NEMA MG 1 Part 30", html)
        self.assertIn("Part 31", html)
        self.assertIn("VFD-Polluted Bus (19.97%)", html)
        self.assertNotIn("20.51%", html)


if __name__ == "__main__":
    unittest.main()
