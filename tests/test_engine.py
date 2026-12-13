import os
import unittest
from unittest import mock

from officelook.cli import EXAMPLES
from officelook.engine import recommend
from officelook.grok import get_grok_advice, grok_available
from officelook.server import process_recommend_request


def outfit(situation="interview", temp=8, top=("shirt", "white"),
           bottom=("slacks", "navy"), shoes=("loafers", "black"),
           outer=("coat", "charcoal"), budget="balanced"):
    def item(pair):
        return {"type": pair[0], "color": pair[1]} if pair else {"type": "none", "color": "white"}
    return {
        "situation": situation, "temperature_c": temp, "budget": budget,
        "items": {"top": item(top), "bottom": item(bottom),
                  "shoes": item(shoes), "outer": item(outer)},
    }


class EngineTests(unittest.TestCase):
    def test_interview_outfit_scores_high(self):
        result = recommend(outfit())
        self.assertGreaterEqual(result["score"], 85)
        self.assertEqual(result["situation_label"], "면접")

    def test_lab_casual_outfit_is_fine_for_lab(self):
        result = recommend(outfit(
            situation="lab", temp=5, top=("hoodie", "gray"),
            bottom=("jeans", "blue"), shoes=("sneakers", "white"),
            outer=("padding", "black")))
        self.assertGreaterEqual(result["score"], 70)

    def test_same_casual_outfit_is_risky_for_interview(self):
        result = recommend(outfit(
            situation="interview", temp=18, top=("hoodie", "gray"),
            bottom=("jeans", "blue"), shoes=("sneakers", "white"), outer=None))
        self.assertLess(result["score"], 70)
        self.assertTrue(result["risky_items"])

    def test_missing_shoes_flagged_and_checklisted(self):
        result = recommend(outfit(shoes=None))
        self.assertTrue(any("신발" in text for text in result["risky_items"]))
        self.assertTrue(any("신발" in text for text in result["shopping_checklist"]))
        self.assertLess(result["scores"]["completeness"], 100)

    def test_colour_clash_lowers_colour_score(self):
        good = recommend(outfit())
        clash = recommend(outfit(top=("shirt", "red"), bottom=("slacks", "green")))
        self.assertLess(clash["scores"]["color_harmony"], good["scores"]["color_harmony"])

    def test_cold_without_outer_is_flagged(self):
        result = recommend(outfit(temp=-3, outer=None))
        self.assertTrue(any("아우터" in text for text in result["risky_items"]))
        self.assertLess(result["scores"]["weather_fit"], 100)

    def test_always_three_suggestions_and_checklist(self):
        for payload in (outfit(), outfit(situation="lab"), outfit(shoes=None)):
            result = recommend(payload)
            self.assertGreaterEqual(len(result["suggestions"]), 3)
            self.assertGreaterEqual(len(result["shopping_checklist"]), 1)

    def test_no_fake_prices_in_checklist(self):
        result = recommend(outfit(shoes=None, budget="value"))
        joined = " ".join(result["shopping_checklist"])
        self.assertNotIn("원", joined.replace("원칙", ""))
        self.assertNotIn("₩", joined)

    def test_unknown_situation_rejected(self):
        with self.assertRaises(ValueError):
            recommend(outfit(situation="party"))

    def test_builtin_examples_all_run(self):
        for name, payload in EXAMPLES.items():
            with self.subTest(example=name):
                self.assertIn("score", recommend(payload))


class GrokAndServerTests(unittest.TestCase):
    def test_grok_disabled_without_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(grok_available())
            self.assertIsNone(get_grok_advice(outfit(), recommend(outfit())))

    def test_server_logic_demo_mode(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            result = process_recommend_request({"outfit": outfit(), "use_grok": True})
        self.assertEqual(result["mode"], "local-rule-engine")
        self.assertFalse(result["grok_available"])
        self.assertNotIn("grok_advice", result)


if __name__ == "__main__":
    unittest.main()
