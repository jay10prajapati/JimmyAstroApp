"""Parity tests verifying Python vedic_toolkit matches WASM fixtures across all 6 ayanamsas."""
import json
import unittest
from pathlib import Path

from backend.birth import TOOLKIT_AYANAMSAS, to_engine_spec
from vedic_toolkit import analysis

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = json.loads((ROOT / "web" / "tests" / "fixtures" / "charts.json").read_text())
EXAMPLE = json.loads((ROOT / "examples" / "book_example_118.json").read_text())


class WasmParityTests(unittest.TestCase):
    def test_all_six_ayanamsas_supported_without_fallback(self):
        expected = {"lahiri", "raman", "krishnamurti", "true_citra", "true_pushya", "yukteshwar"}
        self.assertEqual(TOOLKIT_AYANAMSAS, expected)
        for ayanamsa in sorted(expected):
            spec, warnings = to_engine_spec(EXAMPLE, {"ayanamsa": ayanamsa})
            self.assertEqual(spec["settings"]["ayanamsa"], ayanamsa)
            self.assertEqual(warnings, [])
            chart = analysis.chart(spec, include_boundaries=False)
            self.assertEqual(chart["calculation_settings"]["ayanamsa"], ayanamsa)
            self.assertIn("Moon", chart["positions"])
            self.assertIn("Asc", chart["positions"])

    def test_unknown_ayanamsa_raises_clear_error(self):
        with self.assertRaises(ValueError):
            to_engine_spec(EXAMPLE, {"ayanamsa": "not_a_real_ayanamsa"})

    def test_ayanamsa_differences_are_nonzero_and_physically_bounded(self):
        longs = {}
        for ayanamsa in ("lahiri", "raman", "krishnamurti", "true_citra", "true_pushya", "yukteshwar"):
            spec, _ = to_engine_spec(EXAMPLE, {"ayanamsa": ayanamsa})
            chart = analysis.chart(spec, include_boundaries=False)
            longs[ayanamsa] = chart["positions"]["Sun"]["longitude"]
        self.assertNotAlmostEqual(longs["lahiri"], longs["raman"], places=2)
        self.assertNotAlmostEqual(longs["lahiri"], longs["yukteshwar"], places=2)
        for name, value in longs.items():
            diff = abs((value - longs["lahiri"] + 180) % 360 - 180)
            self.assertLess(diff, 3.0, f"{name} drifted too far from Lahiri: {diff}")

    def test_fixture_charts_match_python_engine(self):
        charts = FIXTURES["charts"]
        sampled = charts[:6]
        for row in sampled:
            spec = dict(row["input"])
            spec["settings"] = row["settings"]
            chart = analysis.chart(spec, include_boundaries=False)
            for body in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu", "Asc"):
                py_lon = chart["positions"][body]["longitude"]
                fx_lon = row["positions"][body]["longitude"]
                delta = abs((py_lon - fx_lon + 180) % 360 - 180)
                self.assertLess(delta, 1e-4, f"{row['id']} {body} delta={delta}")
            self.assertEqual(
                chart["positions"]["Moon"]["nakshatra"]["name"],
                row["positions"]["Moon"]["nakshatra"]["name"],
                row["id"],
            )
            for varga_name in ("D1", "D9", "D10", "D24", "D27"):
                fx_signs = row["vargas"][varga_name]
                for body, sign_idx in fx_signs.items():
                    py_sign = chart["divisional_charts"][varga_name]["signs"][body]
                    self.assertEqual(
                        ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"].index(py_sign),
                        sign_idx,
                        f"{row['id']} {varga_name} {body}",
                    )


if __name__ == "__main__":
    unittest.main()
