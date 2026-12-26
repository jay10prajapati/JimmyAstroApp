"""Tests for the 7-Layer Chart Synthesis Ledger."""
import json
import unittest
from pathlib import Path

from backend.synthesis import build_synthesis_ledger
from backend.tools import compute_chart, get_current_period
from vedic_toolkit import analysis

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "examples" / "book_example_118.json").read_text())


class SynthesisLedgerTests(unittest.TestCase):
    def test_all_seven_layers_are_populated(self):
        chart = compute_chart(EXAMPLE)
        period = get_current_period(EXAMPLE)
        sens = analysis.sensitivity(EXAMPLE, minutes=5, step_seconds=60)
        ledger = build_synthesis_ledger(chart, period=period, sensitivity=sens)

        layers = ledger["layers"]
        for key in (
            "1_placement_stability",
            "2_lordship_functional",
            "3_dignity_strength",
            "4_interactions",
            "5_yogas_exceptions",
            "6_confirmation",
            "7_timing_activation",
        ):
            self.assertIn(key, layers)

        # Layer 1 has cusp warnings and all 9 planets
        self.assertEqual(len(layers["1_placement_stability"]["planets"]), 9)
        self.assertIsInstance(layers["1_placement_stability"]["bhava_chalit_cusp_warnings"], list)

        # Layer 4 includes conjunctions, aspects, and dispositor chains
        self.assertIn("Moon", layers["4_interactions"]["dispositor_chains"])
        self.assertIsInstance(layers["4_interactions"]["graha_aspects"], list)

        # Layer 6 checks all 6 domains with explicit status tags
        confirm = layers["6_confirmation"]
        for domain in ("core", "mind", "career", "relationships", "wealth_dharma", "timing"):
            self.assertIn(domain, confirm)
            self.assertTrue(confirm[domain]["status_tags"])
            self.assertIn("D1_lagna", confirm[domain]["frames_checked"])
            self.assertIn("chandra_lagna", confirm[domain]["frames_checked"])

        # Layer 7 includes active dasha & chain_promise
        self.assertIsNotNone(layers["7_timing_activation"]["mahadasha"])
        self.assertIsNotNone(layers["7_timing_activation"]["chain_promise"])


if __name__ == "__main__":
    unittest.main()
