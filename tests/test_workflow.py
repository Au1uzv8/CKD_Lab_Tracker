# -*- coding: utf-8 -*-
"""Synthetic inbox/review/publish tests. No real OCR or real health data is used."""
from __future__ import annotations

import json
import os
import shutil
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

_TEST_ROOT = Path(__file__).resolve().parent.parent / ".lab_runtime" / "test_sandbox"
if _TEST_ROOT.exists():
    shutil.rmtree(_TEST_ROOT)
_TEST_ROOT.mkdir(parents=True, exist_ok=True)
os.environ["CKD_LAB_HOME"] = str(_TEST_ROOT)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "LAB_TOOLS"))

import config  # noqa: E402
import workflow  # noqa: E402
from store import save_json  # noqa: E402


def line(text: str, row: int, x: int = 10, conf: float = 0.99) -> dict:
    y = 100 + row * 40
    return {"text": text, "confidence": conf, "row": row, "box": [[x, y], [x + 100, y], [x + 100, y + 20], [x, y + 20]]}


def ocr_for_name(name: str) -> dict:
    if name in {"a.jpg", "b.jpg"}:
        lines = [
            line("วันที่รายงานผล 25 สิงหาคม 2569", 0),
            line("Potassium", 1, 10),
            line("4.8 mmol/L", 1, 300),
            line("Sodium", 2, 10),
            line("138 mmol/L", 2, 300),
        ]
    elif name == "c.jpg":
        lines = [line("eGFR (EPI) 14.87 mL/min", 0), line("Creatinine 2.91 mg/dL", 1)]
    elif name == "batch-k.jpg":
        lines = [line("วันที่รายงานผล 25 สิงหาคม 2569", 0), line("Potassium 4.8 mmol/L", 1)]
    elif name == "batch-egfr.jpg":
        lines = [line("eGFR (EPI) 14.87 mL/min", 0)]
    else:
        lines = [line("Sodium", 0, 10), line("138 mmol/L", 0, 300)]
    return {"lines": lines, "seconds": 0.01, "engine": config.ENGINE_NAME}


def ocr_cr_ambiguous() -> dict:
    return {
        "lines": [
            line("วันที่รายงานผล 13 มกราคม 2569", 0),
            line("Creatinine", 1, 10, 0.97),
            line("1.9o mg/dL", 1, 300, 0.913),
        ],
        "seconds": 0.01,
        "engine": config.ENGINE_NAME,
    }


def ocr_secondary_only() -> dict:
    return {
        "lines": [
            line("Cholesterol 180 mg/dL", 0),
            line("Triglyceride 120 mg/dL", 1),
        ],
        "seconds": 0.01,
        "engine": config.ENGINE_NAME,
    }


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        # Reset only this test's temporary runtime. Never touch the real project data.
        for path in (config.INBOX, config.VALID, config.GENERAL_VALID, config.UNSUPPORTED, config.RUNTIME, _TEST_ROOT / "assets"):
            if path.exists():
                shutil.rmtree(path)
        config.ensure_dirs()

    def test_inbox_group_approve_publish_roundtrip(self):
        for name, payload in {"a.jpg": b"image-a", "b.jpg": b"image-b"}.items():
            (config.INBOX / name).write_bytes(payload)
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            summary = workflow.scan_inbox(auto_verdict=False)
        self.assertEqual(summary["with_fields"], 2)
        self.assertEqual(summary["errors"], 0)
        pending = workflow.load_pending()
        # A and B share a date+department and become one visit with two source images.
        grouped = [g for g in pending["groups"] if g.get("date") == "2026-08-25"]
        self.assertEqual(len(grouped), 1)
        self.assertEqual(len(grouped[0]["source_files"]), 2)
        self.assertEqual(grouped[0]["items"], {"k": 4.8, "na": 138.0})

        approved = workflow.approve_group(grouped[0]["id"], note="synthetic test")
        self.assertEqual(len(approved["move"]["moved"]), 2)
        self.assertTrue((config.VALID / "a.jpg").exists())
        self.assertTrue((config.VALID / "b.jpg").exists())
        self.assertFalse((config.INBOX / "a.jpg").exists())
        self.assertEqual(len(workflow.load_approved()), 1)

        published = workflow.publish_approved()
        payload = json.loads(Path(published["json"]).read_text(encoding="utf-8"))
        self.assertEqual(payload["schema"], "lab-ocr-approved-1")
        self.assertEqual(len(payload["records"]), 1)
        self.assertFalse(payload["records"][0]["sheet_synced"])
        self.assertTrue(payload["records"][0]["pilot"])
        self.assertFalse(payload["records"][0]["field_meta"]["k"]["needs_review"])
        js = Path(published["js"]).read_text(encoding="utf-8")
        self.assertTrue(js.startswith("/* Generated locally by LAB_TOOLS."))
        self.assertIn("window.LAB_OCR_APPROVED", js)
        self.assertTrue(Path(published["csv"]).exists())

    def test_reject_keeps_file_in_inbox_and_publish_empty(self):
        (config.INBOX / "a.jpg").write_bytes(b"image-a")
        (config.INBOX / "b.jpg").write_bytes(b"image-b")
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            workflow.scan_inbox(auto_verdict=False)
        group = [g for g in workflow.load_pending()["groups"] if g.get("date") == "2026-08-25"][0]
        workflow.reject_group(group["id"], note="synthetic rejection")
        self.assertTrue((config.INBOX / "a.jpg").exists())
        self.assertTrue((config.INBOX / "b.jpg").exists())
        self.assertEqual(len(workflow.load_rejected()), 1)
        self.assertEqual(len(workflow.load_pending()["groups"]), 0)

        published = workflow.publish_approved()
        self.assertEqual(published["records"], 0)

    def test_publish_skips_duplicate_content_fingerprint(self):
        for name, payload in {"a.jpg": b"image-a", "b.jpg": b"image-b"}.items():
            (config.INBOX / name).write_bytes(payload)
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            workflow.scan_inbox(auto_verdict=False)
        group = [g for g in workflow.load_pending()["groups"] if g.get("date") == "2026-08-25"][0]
        workflow.approve_group(group["id"])
        approved = workflow.load_approved()
        duplicate = dict(approved[0])
        duplicate["id"] = "lab-dup"
        approved.append(duplicate)
        save_json(config.APPROVED, approved)
        published = workflow.publish_approved()
        self.assertEqual(published["records"], 1)
        self.assertEqual(published["duplicates_skipped"], ["lab-dup"])

    def test_auto_verdict_approves_ready_visit_and_waits_for_missing_date(self):
        (config.INBOX / "c.jpg").write_bytes(b"image-c")
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            summary = workflow.scan_inbox()
        auto = summary["auto_verdict"]
        self.assertEqual(len(auto["auto_approved_groups"]), 0)
        self.assertEqual(auto["unresolved_fields"], 0)
        self.assertEqual(auto["date_waiting_groups"], ["lab-001"])
        pending = workflow.load_pending()
        self.assertEqual(len(pending["groups"]), 1)
        waiting = pending["groups"][0]
        self.assertIsNone(waiting["date"])
        self.assertTrue(waiting["auto_value_ready"])
        self.assertEqual(waiting["value_verdicts"]["AUTO_ACCEPT"], 2)
        self.assertTrue((config.VALID / "c.jpg").exists())
        self.assertFalse((config.INBOX / "c.jpg").exists())
        self.assertEqual(auto["value_passed_files_moved"], ["c.jpg"])
        c_hash = workflow.sha256_file(config.VALID / "c.jpg")
        self.assertEqual(workflow.load_state()["files"][c_hash]["status"], "PENDING")
        self.assertEqual(workflow.load_state()["files"][c_hash]["file_location"], "LAB_VALID")
        self.assertEqual(len(workflow.load_approved()), 0)

        workflow.set_group_date(waiting["id"], "2026-01-13")
        workflow.apply_auto_verdicts(reassess=True, auto_approve=True)
        self.assertEqual(workflow.load_pending()["groups"], [])
        self.assertEqual(len(workflow.load_approved()), 1)
        self.assertEqual(workflow.load_state()["files"][c_hash]["status"], "MOVED")

    def test_context_verdict_reassesses_suspect_decimal_with_crop_ocr(self):
        (config.INBOX / "a.jpg").write_bytes(b"image-a")
        crop_result = {
            "ok": True,
            "ambiguous": False,
            "confidence": 0.96,
            "raw_ocr": "1.90 mg/dL",
            "candidate": {
                "value": 1.90, "raw_token": "1.90", "repaired_token": "1.90",
                "reasons": [], "valid_scale": True,
                "decimal_ok": True, "selection_score": 3.1,
            },
        }
        with patch.object(workflow, "read_image", return_value=ocr_cr_ambiguous()):
            workflow.scan_inbox(auto_verdict=False)
            first = workflow.load_pending()["groups"][0]["field_meta"]["cr"]["value"]
            self.assertEqual(first, 1.90)
            with patch("recheck.recheck_numeric_crop", return_value=crop_result):
                stats = workflow.apply_auto_verdicts(reassess=True, auto_approve=False)
        self.assertEqual(stats["fields_reassessed"], 1)
        self.assertEqual(stats["fields_changed"], 0)
        group = workflow.load_pending()["groups"][0]
        self.assertEqual(group["field_meta"]["cr"]["value"], 1.90)
        self.assertEqual(group["field_meta"]["cr"]["verdict"], "AUTO_ACCEPT")
        self.assertTrue(group["auto_value_ready"])
        self.assertEqual(group["field_meta"]["cr"]["reassessment"]["after"]["raw_ocr"], "1.90 mg/dL")

    def test_conflicting_series_is_reassessed_and_stays_unresolved_if_crops_disagree(self):
        (config.INBOX / "a.jpg").write_bytes(b"image-a")
        (config.INBOX / "b.jpg").write_bytes(b"image-b")
        group = {"source_files": ["a.jpg", "b.jpg"]}
        meta = {
            "value": 1.007, "raw_token": "1.o07", "repaired_token": "1.007",
            "confidence": 0.80, "reasons": ["conflicting_values"],
            "conflict_values": [1.007, 1.07], "reference_range": None,
        }
        box = [[300.0, 100.0], [400.0, 100.0], [400.0, 120.0], [300.0, 120.0]]
        parsed_sources = {
            "a.jpg": {"field_meta": {"usg": {"source_value_box": box}}},
            "b.jpg": {"field_meta": {"usg": {"source_value_box": box}}},
        }
        def crop(value):
            return {
                "ok": True, "ambiguous": False, "confidence": 0.95, "raw_ocr": str(value),
                "candidate": {
                    "value": value, "raw_token": str(value), "repaired_token": str(value),
                    "reasons": [], "valid_scale": True, "decimal_ok": True, "selection_score": 3.0,
                },
            }
        with patch("recheck.recheck_numeric_crop", side_effect=[crop(1.007), crop(1.015)]):
            _, reassessment = workflow._reassess_field_from_crops(
                group, "usg", meta, parsed_sources
            )
        self.assertFalse(reassessment["accepted"])
        self.assertEqual(reassessment["reason"], "conflicting_crop_values")
        self.assertEqual(reassessment["distinct_values"], [1.007, 1.015])

    def test_reject_date_pending_group_returns_image_to_inbox(self):
        (config.INBOX / "c.jpg").write_bytes(b"image-c")
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            workflow.scan_inbox()
        self.assertTrue((config.VALID / "c.jpg").exists())
        self.assertEqual(len(workflow.load_pending()["groups"]), 1)
        workflow.reject_group("lab-001", note="synthetic date rejection")
        self.assertTrue((config.INBOX / "c.jpg").exists())
        self.assertFalse((config.VALID / "c.jpg").exists())
        self.assertEqual(workflow.load_pending()["groups"], [])
        self.assertEqual(len(workflow.load_rejected()), 1)

    def test_secondary_only_group_is_archived_and_not_left_pending(self):
        (config.INBOX / "d.jpg").write_bytes(b"image-d")
        with patch.object(workflow, "read_image", return_value=ocr_secondary_only()):
            summary = workflow.scan_inbox()
        self.assertEqual(summary["auto_verdict"]["non_core_groups_archived"], ["lab-001"])
        self.assertEqual(workflow.load_pending()["groups"], [])
        archived = workflow.load_non_core()
        self.assertEqual(len(archived), 1)
        self.assertEqual(archived[0]["status"], "NON_CORE_ARCHIVED")
        self.assertTrue((config.VALID / "d.jpg").exists())
        self.assertFalse((config.INBOX / "d.jpg").exists())
        entry = workflow.load_state()["files"][workflow.sha256_file(config.VALID / "d.jpg")]
        self.assertEqual(entry["status"], "NON_CORE")
        self.assertEqual(entry["file_location"], "LAB_VALID")

    def test_date_matching_existing_visit_merges_complementary_fields(self):
        for name, payload in {"a.jpg": b"image-a", "b.jpg": b"image-b"}.items():
            (config.INBOX / name).write_bytes(payload)
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            workflow.scan_inbox(auto_verdict=False)
        first = [g for g in workflow.load_pending()["groups"] if g.get("date") == "2026-08-25"][0]
        workflow.approve_group(first["id"])
        (config.INBOX / "c.jpg").write_bytes(b"image-c")
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            workflow.scan_inbox()
        waiting = workflow.load_pending()["groups"][0]
        self.assertIsNone(waiting["date"])
        workflow.set_group_date(waiting["id"], "2026-08-25")
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            workflow.apply_auto_verdicts(reassess=True, auto_approve=True)
        self.assertEqual(workflow.load_pending()["groups"], [])
        approved = workflow.load_approved()
        self.assertEqual(len(approved), 1)
        self.assertEqual(sorted(approved[0]["items"]), ["cr", "egfr", "k", "na"])
        self.assertEqual(len(approved[0]["merge_history"]), 1)
        self.assertTrue((config.VALID / "c.jpg").exists())
        self.assertFalse((config.INBOX / "c.jpg").exists())

    def test_single_date_in_batch_is_applied_to_undated_panel_and_merged(self):
        for name in ("batch-k.jpg", "batch-egfr.jpg"):
            (config.INBOX / name).write_bytes(name.encode())
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            summary = workflow.scan_inbox()
        batch = summary["batch_context"]
        self.assertEqual(batch["status"], "assigned")
        self.assertEqual(batch["batch_date"], "2026-08-25")
        self.assertEqual(batch["assigned"], ["lab-001"])
        approved = workflow.load_approved()
        self.assertEqual(len(approved), 1)
        self.assertEqual(approved[0]["date"], "2026-08-25")
        self.assertEqual(sorted(approved[0]["items"]), ["egfr", "k"])
        self.assertEqual(approved[0]["date_source"], "batch_context")
        self.assertEqual(workflow.load_pending()["groups"], [])
        self.assertTrue((config.VALID / "batch-k.jpg").exists())
        self.assertTrue((config.VALID / "batch-egfr.jpg").exists())

    def test_multiple_batch_dates_are_not_collapsed(self):
        pending = {"groups": [{"id": "g1", "date": None, "source_hashes": ["h1"], "field_meta": {}}]}
        candidates = [
            {"date": "2026-08-25", "kind": "report", "score": 105, "context": "report A"},
            {"date": "2026-05-12", "kind": "report", "score": 105, "context": "report B"},
        ]
        result = workflow._apply_batch_context_date(pending, {"h1"}, candidates)
        self.assertEqual(result["status"], "multiple_batch_dates")
        self.assertIsNone(pending["groups"][0]["date"])

    def test_scanned_unknown_file_is_moved_to_unsupported_not_left_in_inbox(self):
        (config.INBOX / "unknown.jpg").write_bytes(b"image-unknown")
        with patch.object(workflow, "read_image", return_value={"lines": [line("unknown content", 0)]}):
            summary = workflow.scan_inbox(auto_verdict=False)
        self.assertEqual(summary["no_fields"], 1)
        self.assertTrue((config.INBOX / "unknown.jpg").exists())
        result = workflow.archive_unsupported_files()
        self.assertEqual(result["moved"], ["unknown.jpg"])
        self.assertFalse((config.INBOX / "unknown.jpg").exists())
        self.assertTrue((config.UNSUPPORTED / "unknown.jpg").exists())
        entry = workflow.load_state()["files"][workflow.sha256_file(config.UNSUPPORTED / "unknown.jpg")]
        self.assertEqual(entry["status"], "UNSUPPORTED_ARCHIVED")


if __name__ == "__main__":
    unittest.main()
