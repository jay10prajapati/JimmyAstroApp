"""Tests for heading-aware BM25 retrieval across the 5 classical Parashari .md packs."""
import unittest

from backend.rag import search_classical_texts


class RagBm25Tests(unittest.TestCase):
    def test_leo_lagna_hits_laghu_parashari_leo_section(self):
        hits = search_classical_texts("Leo Lagna yogakaraka Mars", max_hits=3)
        self.assertGreater(len(hits), 0)
        self.assertEqual(hits[0]["source"], "laghu_parashari_functional_rules.md")
        self.assertIn("Leo Lagna", hits[0]["heading"])

    def test_sade_sati_hits_phaladeepika(self):
        hits = search_classical_texts("Sade Sati Saturn rising peak setting", max_hits=3)
        self.assertGreater(len(hits), 0)
        self.assertEqual(hits[0]["source"], "phaladeepika_gochara_transits.md")
        self.assertIn("Sade Sati", hits[0]["heading"])

    def test_kemadruma_hits_yoga_cancellations(self):
        hits = search_classical_texts("Kemadruma exception Bhanga", max_hits=3)
        self.assertGreater(len(hits), 0)
        self.assertEqual(hits[0]["source"], "yoga_cancellations_exceptions.md")
        self.assertIn("Kemadruma", hits[0]["heading"])

    def test_dasha_hits_bphs(self):
        hits = search_classical_texts("Antardasha relationship to Mahadasha lord", max_hits=3)
        self.assertGreater(len(hits), 0)
        self.assertEqual(hits[0]["source"], "bphs_dasha_effects.md")
        self.assertIn("Antardasha", hits[0]["heading"])

    def test_d10_hits_divisional_charts_guide(self):
        hits = search_classical_texts("D10 Dashamsa career vocation", max_hits=3)
        self.assertGreater(len(hits), 0)
        self.assertEqual(hits[0]["source"], "divisional_charts_guide.md")
        self.assertIn("D10", hits[0]["heading"])

    def test_readme_is_excluded(self):
        hits = search_classical_texts("Formatting Tip for Best BM25 Retrieval", max_hits=5)
        self.assertTrue(all("readme" not in h["source"].lower() for h in hits))

    def test_enriched_query_router_hits_for_marriage_timing(self):
        import json
        from pathlib import Path
        from backend.query_router import build_evidence_packet
        from backend.synthesis import build_synthesis_ledger
        from backend.tools import compute_chart, get_current_period

        root = Path(__file__).resolve().parents[1]
        ex = json.loads((root / "examples" / "book_example_118.json").read_text())
        ledger = build_synthesis_ledger(compute_chart(ex), period=get_current_period(ex))
        packet = build_evidence_packet("When will I get married?", ledger)
        self.assertGreaterEqual(len(packet["rag_hits"]), 2)
        sources = {h["source"] for h in packet["rag_hits"]}
        self.assertTrue(
            sources & {"divisional_charts_guide.md", "bphs_dasha_effects.md", "phaladeepika_gochara_transits.md"}
        )


if __name__ == "__main__":
    unittest.main()
