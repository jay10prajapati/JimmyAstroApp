"""Tests verifying question-specific routing, entity extraction, classical tables, and non-AI answers."""
import json
import unittest
from pathlib import Path

from backend.chat import answer_chat
from backend.knowledge import NAKSHATRA_PROFILES, get_lord_in_house, get_nakshatra_profile, get_planet_in_house
from backend.query_router import build_evidence_packet
from backend.rag import search_classical_texts
from backend.synthesis import build_synthesis_ledger
from backend.tools import compute_chart, get_current_period

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "examples" / "book_example_118.json").read_text())


class QueryRouterAndKnowledgeTests(unittest.TestCase):
    def setUp(self):
        chart = compute_chart(EXAMPLE)
        period = get_current_period(EXAMPLE)
        self.ledger = build_synthesis_ledger(chart, period=period)

    def test_classical_tables_are_complete(self):
        for planet in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
            for h in range(1, 13):
                self.assertIsNotNone(get_planet_in_house(planet, h))
        for owned in range(1, 13):
            for placed in range(1, 13):
                self.assertIsNotNone(get_lord_in_house(owned, placed, "Jupiter"))
        self.assertEqual(len(NAKSHATRA_PROFILES), 27)
        self.assertIsNotNone(get_nakshatra_profile("Swati"))
        self.assertIsNotNone(get_nakshatra_profile("Dhanishtha"))

    def test_saturn_question_targets_saturn_not_generic_mind(self):
        packet = build_evidence_packet("Tell me about Saturn in my chart", self.ledger)
        self.assertIn("planet_focus", packet["intents"])
        self.assertEqual(packet["focused_planets"][0]["planet"], "Saturn")
        self.assertNotIn("mind", packet["intents"])

    def test_married_question_routes_to_relationships_and_timing(self):
        packet = build_evidence_packet("When will I get married?", self.ledger)
        self.assertIn("relationships", packet["intents"])
        self.assertIn("timing", packet["intents"])
        house_nums = [h["house"] for h in packet["focused_houses"]]
        self.assertIn(7, house_nums)

    def test_sanskrit_aliases_and_house_number_extraction(self):
        packet = build_evidence_packet("How is Shani affecting my 10th house in D10?", self.ledger)
        self.assertIn("Saturn", packet["entities"]["planets"])
        self.assertIn(10, packet["entities"]["houses"])
        self.assertIn("D10", packet["entities"]["vargas"])

    def test_non_ai_answers_differ_by_question(self):
        saturn_res = answer_chat(EXAMPLE, "Tell me about Shani in my chart")
        marriage_res = answer_chat(EXAMPLE, "When will I get married?")
        career_res = answer_chat(EXAMPLE, "How is my 10th house and career?")
        self.assertNotEqual(saturn_res["answer"], marriage_res["answer"])
        self.assertNotEqual(marriage_res["answer"], career_res["answer"])
        self.assertIn("Saturn", saturn_res["answer"])
        self.assertIn("House 7", marriage_res["answer"])
        self.assertIn("House 10", career_res["answer"])
        self.assertIn("analysis", saturn_res)
        self.assertIn("Saturn", saturn_res["analysis"]["focused_planets"])

    def test_rag_hook_returns_list_cleanly_when_empty(self):
        hits = search_classical_texts("Saturn in eighth house")
        self.assertIsInstance(hits, list)


if __name__ == "__main__":
    unittest.main()
