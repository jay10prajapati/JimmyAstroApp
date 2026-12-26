"""Tests for all 10 new fine-grained predictive MCP tools and clean chat schemas."""
import json
import unittest
from pathlib import Path

from backend.chat import MAX_TOOL_ROUNDS
from backend.tools import TOOL_SCHEMAS, call_tool, chat_tool_schemas

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "examples" / "book_example_118.json").read_text())
ASHA = {
    "name": "Asha",
    "date": "1990-05-12",
    "time": "06:00",
    "timeZone": "Asia/Kolkata",
    "latitude": 12.2958,
    "longitude": 76.6394,
}


class McpPredictiveToolsTests(unittest.TestCase):
    def test_max_tool_rounds_is_three(self):
        self.assertEqual(MAX_TOOL_ROUNDS, 3)

    def test_chat_schemas_omit_birth_and_settings(self):
        chat_schemas = chat_tool_schemas()
        self.assertGreaterEqual(len(chat_schemas), 20)
        for schema in chat_schemas:
            props = schema["inputSchema"]["properties"]
            self.assertNotIn("birth", props, schema["name"])
            self.assertNotIn("settings", props, schema["name"])
        # External MCP schemas keep birth on chart tools
        ext_by_name = {s["name"]: s for s in TOOL_SCHEMAS}
        self.assertIn("birth", ext_by_name["get_planet_analysis"]["inputSchema"]["properties"])
        self.assertIn("birth_b", ext_by_name["match_profiles"]["inputSchema"]["properties"])

    def test_planet_and_house_analysis_tools(self):
        sat = call_tool("get_planet_analysis", EXAMPLE, planet="Saturn")
        self.assertEqual(sat["planet"], "Saturn")
        self.assertIn("classical_planet_in_house", sat)
        self.assertIn("placement", sat)

        h7 = call_tool("get_house_analysis", EXAMPLE, house=7)
        self.assertEqual(h7["house"], 7)
        self.assertIn("lord_analysis", h7)
        self.assertIn("classical_lord_note", h7)

    def test_varga_chart_and_ashtakavarga_tools(self):
        d9 = call_tool("get_varga_chart", EXAMPLE, varga="D9")
        self.assertEqual(d9["varga"], "D9")
        self.assertIn("Moon", d9["signs"])

        av = call_tool("get_ashtakavarga", EXAMPLE)
        self.assertEqual(len(av["sav_by_house"]), 12)
        self.assertEqual(len(av["sav_by_sign"]), 12)

    def test_timing_and_varshaphal_tools(self):
        tl = call_tool("get_dasha_timeline", EXAMPLE, years_ahead=5)
        self.assertGreater(len(tl["periods"]), 0)

        tr = call_tool("get_transits_at", EXAMPLE, date="2027-06-01", varga="D9")
        self.assertEqual(tr["natal_reference"], "D9")
        self.assertIn("Saturn", tr["planets"])

        vp = call_tool("get_varshaphal", EXAMPLE, completed_years=30)
        self.assertEqual(vp["completed_years"], 30)
        self.assertIn("lagna", vp)

    def test_yoga_details_classical_text_and_match_profiles(self):
        yg = call_tool("get_yoga_details", EXAMPLE, name="Budha")
        self.assertGreaterEqual(yg["count"], 1)

        rag = call_tool("lookup_classical_text", None, query="Saturn")
        self.assertIn("local_text_hits", rag)

        match = call_tool("match_profiles", EXAMPLE, birth_b=ASHA)
        self.assertEqual(match["max"], 36)
        self.assertEqual(len(match["kootas"]), 8)
        self.assertGreaterEqual(match["total"], 0)
        self.assertLessEqual(match["total"], 36)


if __name__ == "__main__":
    unittest.main()
