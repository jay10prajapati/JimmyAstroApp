import json
import unittest
from pathlib import Path

from backend.chat import answer_chat
from backend.grounded import classify
from backend.tools import call_tool, compute_chart

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "examples" / "book_example_118.json").read_text())


class ChartToolTests(unittest.TestCase):
    def test_book_example_moon_is_capricorn(self):
        chart = compute_chart(EXAMPLE)
        self.assertEqual(chart["positions"]["Moon"]["sign"], "Cp")
        self.assertEqual(chart["positions"]["Asc"]["sign"], "Le")

    def test_profile_chart_tool_returns_lagna_and_planets(self):
        data = call_tool("get_profile_chart", EXAMPLE)
        self.assertEqual(data["lagna"]["sign"], "Leo")
        names = {row["planet"] for row in data["planets"]}
        self.assertIn("Moon", names)
        moon = next(row for row in data["planets"] if row["planet"] == "Moon")
        self.assertEqual(moon["sign"], "Capricorn")

    def test_chat_requires_tools_and_cites_chart(self):
        result = answer_chat(EXAMPLE, "How does my mind usually work?")
        self.assertIn("get_profile_chart", result["tools_used"])
        self.assertIn("Moon", result["answer"])
        self.assertTrue(result["citations"])
        self.assertEqual(result["mode"], "grounded")
        skipped = answer_chat(EXAMPLE, "How does my mind usually work?", use_ai=False)
        self.assertEqual(skipped["mode"], "grounded")

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(ValueError):
            call_tool("invent_chart", EXAMPLE)

    def test_starter_prompts_classify_correctly(self):
        self.assertEqual(classify("How does my mind usually work?"), "mind")
        self.assertEqual(classify("What are my strongest skills for career?"), "career")
        self.assertEqual(classify("I want to achieve this goal. What path fits me?"), "goal")
        self.assertEqual(classify("I am struggling with this. How can I use my strengths?"), "struggle")
        self.assertEqual(classify("What is working for me right now?"), "period")

    def test_struggle_answer_uses_compensating_strength(self):
        result = answer_chat(EXAMPLE, "I am struggling with this. How can I use my strengths?")
        self.assertEqual(result["kind"], "struggle")
        self.assertIn("compensating strength", result["answer"])
        self.assertIn("get_strengths", result["tools_used"])


if __name__ == "__main__":
    unittest.main()
