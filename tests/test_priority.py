# -*- coding: utf-8 -*-
"""Synthetic priority tests: only core trend values can block a visit."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "LAB_TOOLS"))

from priority import (  # noqa: E402
    CORE_TREND_KEYS,
    core_fields_accepted,
    core_fields_unresolved,
    priority_for,
)


class PriorityTests(unittest.TestCase):
    def test_core_trend_matches_app_key_labs_and_key_eye_fields(self):
        for key in ("k", "na", "egfr", "cr", "bun", "acr", "p", "a1c", "iop_od", "cdr_os"):
            self.assertIn(key, CORE_TREND_KEYS)
            self.assertEqual(priority_for(key), "P0_CORE")

    def test_lower_priority_classification(self):
        self.assertEqual(priority_for("alb"), "P1_SUPPORT")
        self.assertEqual(priority_for("chol"), "P2_SECONDARY")
        self.assertEqual(priority_for("usg"), "P2_SECONDARY")

    def test_lower_priority_conflict_does_not_block_core_trend(self):
        meta = {
            "k": {"accepted": True},
            "usg": {"accepted": False},
            "chol": {"accepted": False},
        }
        self.assertTrue(core_fields_accepted(meta))
        self.assertEqual(core_fields_unresolved(meta), [])

    def test_core_conflict_blocks_trend(self):
        meta = {"k": {"accepted": True}, "acr": {"accepted": False}, "chol": {"accepted": True}}
        self.assertFalse(core_fields_accepted(meta))
        self.assertEqual(core_fields_unresolved(meta), ["acr"])

    def test_group_without_core_fields_is_not_core_ready(self):
        self.assertFalse(core_fields_accepted({"alb": {"accepted": True}, "chol": {"accepted": True}}))


if __name__ == "__main__":
    unittest.main()
