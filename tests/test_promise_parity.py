"""Verify backend/promise.py matches the core semantics of web/src/engine/promise.ts."""
import json
import unittest
from pathlib import Path

from backend.promise import chain_promise, natal_promise, placement_value
from backend.tools import compute_chart

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "examples" / "book_example_118.json").read_text())


class PromiseParityTests(unittest.TestCase):
    def test_placement_value_rules(self):
        self.assertEqual(placement_value("Jupiter", 5, False), 1.0)
        self.assertEqual(placement_value("Saturn", 6, False), 0.5)
        self.assertEqual(placement_value("Mars", 3, False), 0.5)
        self.assertEqual(placement_value("Venus", 6, False), -1.0)
        self.assertEqual(placement_value("Venus", 6, True), 0.5)
        self.assertEqual(placement_value("Mercury", 10, False), 0.5)

    def test_natal_promise_covers_all_nine_planets(self):
        chart = compute_chart(EXAMPLE)
        promise = natal_promise(chart)
        self.assertEqual(len(promise), 9)
        for planet, row in promise.items():
            self.assertGreaterEqual(row["score"], -1.0)
            self.assertLessEqual(row["score"], 1.0)
            self.assertIn(row["effect"], (-1, 0, 1))
        # Leo lagna: Mars is yogakaraka (owns 4 and 9)
        self.assertTrue(promise["Mars"]["yogakaraka"])
        # Rahu/Ketu borrow dispositor
        self.assertIn("dispositor", promise["Rahu"])
        self.assertIn("dispositor", promise["Ketu"])

    def test_chain_promise_bounds_and_relation(self):
        chart = compute_chart(EXAMPLE)
        promise = natal_promise(chart)
        cp = chain_promise(promise, ["Jupiter", "Mars", "Saturn"], chart["positions"])
        self.assertGreaterEqual(cp["score"], -1.0)
        self.assertLessEqual(cp["score"], 1.0)
        self.assertIn(cp["effect"], (-1, 0, 1))
        self.assertIsNotNone(cp["from_main"])


if __name__ == "__main__":
    unittest.main()
