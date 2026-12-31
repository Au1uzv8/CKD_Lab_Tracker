# -*- coding: utf-8 -*-
"""Synthetic tests for contextual OCR verdicts and numeric crop reassessment."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "LAB_TOOLS"))

from schema import FIELD_BY_KEY  # noqa: E402
from verdict import parse_numeric_crop, score_reading  # noqa: E402


class ScoreTests(unittest.TestCase):
    def test_clean_reading_inside_a_wider_clinical_context_is_auto(self):
        meta = {
            "value": 14.87, "raw_token": "14.87", "repaired_token": "14.87",
            "confidence": 0.975, "reasons": [], "reference_range": None,
        }
        verdict = score_reading(FIELD_BY_KEY["egfr"], meta)
        self.assertTrue(verdict["accepted"])
        self.assertEqual(verdict["verdict"], "AUTO_ACCEPT")
        self.assertGreaterEqual(verdict["score"], 0.90)

    def test_digit_repair_is_contextual_and_can_be_accepted(self):
        meta = {
            "value": 1.007, "raw_token": "1.o07", "repaired_token": "1.007",
            "confidence": 0.95, "reasons": ["ocr_digit_repaired"],
            "reference_range": {"low": 1.003, "high": 1.03, "text": "1.003 - 1.03"},
        }
        verdict = score_reading(FIELD_BY_KEY["usg"], meta)
        self.assertTrue(verdict["accepted"])
        self.assertLess(verdict["score"], 1.0)
        self.assertAlmostEqual(verdict["penalties"]["digit_repair"], 0.06)

    def test_decimal_reconstruction_is_not_silently_accepted(self):
        meta = {
            "value": 4.8, "raw_token": "48", "repaired_token": "4.8",
            "confidence": 0.99, "reasons": ["decimal_repaired"],
            "reference_range": {"low": 3.5, "high": 5.1, "text": "3.5 - 5.1"},
        }
        verdict = score_reading(FIELD_BY_KEY["k"], meta)
        self.assertFalse(verdict["accepted"])
        self.assertIn("decimal_point_reconstructed", verdict["unresolved"])

    def test_abnormal_but_clear_value_is_not_penalized_for_being_abnormal(self):
        meta = {
            "value": 3.0, "raw_token": "3", "repaired_token": "3",
            "confidence": 0.98, "reasons": [], "reference_range": {"low": 0, "high": 20, "text": "0 - 20"},
        }
        verdict = score_reading(FIELD_BY_KEY["acr"], meta)
        self.assertTrue(verdict["accepted"])


class CropInterpretationTests(unittest.TestCase):
    def test_usg_decimal_with_letter_O(self):
        result = parse_numeric_crop("1.O15", FIELD_BY_KEY["usg"], confidence=0.94)
        self.assertTrue(result["ok"])
        self.assertEqual(result["candidate"]["value"], 1.015)
        self.assertFalse(result["ambiguous"])

    def test_usg_extra_zero_artifact(self):
        result = parse_numeric_crop("1.O015", FIELD_BY_KEY["usg"], confidence=0.84)
        self.assertEqual(result["candidate"]["value"], 1.015)
        self.assertIn("extra_zero_removed", result["candidate"]["reasons"])

    def test_trailing_indicator_O_is_not_automatically_a_digit(self):
        result = parse_numeric_crop("40O ms/dL", FIELD_BY_KEY["bun"], confidence=0.83)
        self.assertEqual(result["candidate"]["value"], 40.0)
        self.assertIn("indicator_suffix_removed", result["candidate"]["reasons"])

    def test_sodium_letter_o_is_zero_in_context(self):
        result = parse_numeric_crop("14o", FIELD_BY_KEY["na"], confidence=0.89)
        self.assertEqual(result["candidate"]["value"], 140.0)
        self.assertFalse(result["ambiguous"])

    def test_missing_decimal_can_be_reconstructed_but_is_flagged(self):
        result = parse_numeric_crop("48 mmol/L", FIELD_BY_KEY["k"], confidence=0.99)
        self.assertEqual(result["candidate"]["value"], 4.8)
        self.assertIn("decimal_reconstructed", result["candidate"]["reasons"])


if __name__ == "__main__":
    unittest.main()
