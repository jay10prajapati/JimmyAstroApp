"""Unit tests for modular JSON rule packs and deterministic evaluator."""
import json
import unittest
from pathlib import Path

from backend.rules.evaluator import evaluate_all_domains, evaluate_rule, load_rules
from backend.rules.schema import VALID_DOMAINS, RuleDefinition
from backend.synthesis import build_synthesis_ledger
from backend.tools import compute_chart, get_current_period
from vedic_toolkit import analysis

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = json.loads((ROOT / "examples" / "book_example_118.json").read_text())


class RulesEvaluatorTests(unittest.TestCase):
    def test_all_six_packs_load_and_validate(self):
        for dom in VALID_DOMAINS:
            rules = load_rules(dom)
            self.assertGreater(len(rules), 0, f"Domain pack {dom} should not be empty")
            for r in rules:
                self.assertEqual(r.domain, dom)
                self.assertTrue(r.source)
                self.assertTrue(r.traditional_text)
                self.assertTrue(r.coaching_text)

    def test_evaluate_all_domains_returns_structured_findings(self):
        chart = compute_chart(EXAMPLE)
        period = get_current_period(EXAMPLE)
        sens = analysis.sensitivity(EXAMPLE, minutes=5, step_seconds=60)
        ledger = build_synthesis_ledger(chart, period=period, sensitivity=sens)
        results = evaluate_all_domains(ledger)
        self.assertEqual(set(results.keys()), set(VALID_DOMAINS))
        total_hits = sum(len(v) for v in results.values())
        self.assertGreater(total_hits, 0)
        for dom, findings in results.items():
            for f in findings:
                self.assertEqual(f["domain"], dom)
                self.assertTrue(f["status_tags"])
                self.assertIn("supporting_factors", f)
                self.assertIn("contradicting_factors", f)

    def test_cancellation_and_time_sensitive_tags(self):
        chart = compute_chart(EXAMPLE)
        ledger = build_synthesis_ledger(chart)
        # Force D10 unstable to verify time_sensitive propagation
        ledger["layers"]["1_placement_stability"]["unstable_varga_placements"] = {"D10": {"Asc": ["Ar", "Ta"]}}
        rule = RuleDefinition(
            id="test.cancel",
            domain="career",
            title="Test cancellation rule",
            polarity="supportive",
            condition={"op": "always"},
            traditional_text="Traditional test.",
            coaching_text="Coaching test.",
            source="Test source",
            depends_on_varga=["D10"],
            strength_modifiers=[],
            exceptions_or_conflicts=[
                {"when": {"op": "always"}, "note": "Cancelled by test exception", "cancels": True}
            ],
        )
        finding = evaluate_rule(rule, ledger)
        self.assertIsNotNone(finding)
        self.assertIn("cancelled", finding.status_tags)
        self.assertIn("time_sensitive", finding.status_tags)
        self.assertEqual(finding.contradicting_factors, ["Cancelled by test exception"])


if __name__ == "__main__":
    unittest.main()
