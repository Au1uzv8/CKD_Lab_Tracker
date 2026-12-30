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
    else:
        lines = [line("Sodium", 0, 10), line("138 mmol/L", 0, 300)]
    return {"lines": lines, "seconds": 0.01, "engine": config.ENGINE_NAME}


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        # Reset only this test's temporary runtime. Never touch the real project data.
        for path in (config.INBOX, config.VALID, config.RUNTIME, _TEST_ROOT / "assets"):
            if path.exists():
                shutil.rmtree(path)
        config.ensure_dirs()

    def test_inbox_group_approve_publish_roundtrip(self):
        for name, payload in {"a.jpg": b"image-a", "b.jpg": b"image-b", "c.jpg": b"image-c"}.items():
            (config.INBOX / name).write_bytes(payload)
        with patch.object(workflow, "read_image", side_effect=lambda path: ocr_for_name(Path(path).name)):
            summary = workflow.scan_inbox()
        self.assertEqual(summary["with_fields"], 3)
        self.assertEqual(summary["errors"], 0)
        pending = workflow.load_pending()
        # A and B share a date+department and become one visit with two source images.
        grouped = [g for g in pending["groups"] if g.get("date") == "2026-08-25"]
        self.assertEqual(len(grouped), 1)
        self.assertEqual(len(grouped[0]["source_files"]), 2)
        self.assertEqual(grouped[0]["items"], {"k": 4.8, "na": 138.0})

        # An undated group cannot be approved until a reviewer supplies a date.
        undated = [g for g in pending["groups"] if g.get("date") is None]
        self.assertEqual(len(undated), 1)
        with self.assertRaises(ValueError):
            workflow.approve_group(undated[0]["id"])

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
            workflow.scan_inbox()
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
            workflow.scan_inbox()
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


if __name__ == "__main__":
    unittest.main()
