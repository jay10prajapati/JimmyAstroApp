"""Canonical reference-chart benchmark verification suite."""
import json
import unittest
from pathlib import Path

from backend.tools import compute_chart

ROOT = Path(__file__).resolve().parents[1]
BENCHMARKS = json.loads((ROOT / "tests" / "fixtures" / "reference_charts.json").read_text())


class BenchmarkChartTests(unittest.TestCase):
    def test_reference_charts_match_expected_placements(self):
        for case in BENCHMARKS["charts"]:
            with self.subTest(case=case["id"]):
                chart = compute_chart(case["birth"], case["settings"])
                exp = case["expected"]
                self.assertEqual(chart["positions"]["Asc"]["sign"], exp["lagna_sign"])
                self.assertEqual(chart["positions"]["Moon"]["sign"], exp["moon_sign"])
                self.assertEqual(chart["positions"]["Moon"]["nakshatra"]["name"], exp["moon_nakshatra"])


if __name__ == "__main__":
    unittest.main()
