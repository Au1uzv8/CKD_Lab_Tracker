# -*- coding: utf-8 -*-
"""Shared paths and immutable settings for the local CKD OCR pilot."""
from __future__ import annotations

import os
from pathlib import Path

# CKD_LAB_HOME lets tests point the whole pilot at a temporary directory.
ROOT = Path(os.environ.get("CKD_LAB_HOME", Path(__file__).resolve().parent.parent)).resolve()
TOOLS = ROOT / "LAB_TOOLS"
INBOX = ROOT / "LAB_INBOX"
VALID = ROOT / "LAB_VALID"
GENERAL_VALID = ROOT / "LAB_GENERAL_VALID"
UNSUPPORTED = ROOT / "LAB_UNSUPPORTED"
RUNTIME = ROOT / ".lab_runtime"
OCR_CACHE = RUNTIME / "ocr_cache"
EXPORT = RUNTIME / "export"
STATE = RUNTIME / "state.json"
PENDING = RUNTIME / "pending.json"
APPROVED = RUNTIME / "approved.json"
NON_CORE = RUNTIME / "non_core.json"
LOG = RUNTIME / "lab_scan.log"
LAST_SCAN = RUNTIME / "last_scan.json"
REVIEW_LOG = RUNTIME / "review_log.jsonl"

# Reuse the already-installed local OCR runtime; never download or upload images.
OCR_DIR = Path(os.environ.get("CKD_OCR_DIR", r"D:\#DEV_BOT\DSH\DSH-Tools\ocr"))
OCR_MODEL = OCR_DIR / "models" / "OpenThai2.2-OCR-Text"
OCR_PYLIBS = OCR_DIR / "pylibs"

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")
ENGINE_NAME = "OpenThai 2.2 OCR Text (OpenVINO)"
SCHEMA_VERSION = "lab-ocr-pilot-1"


def ensure_dirs() -> None:
    for path in (INBOX, VALID, GENERAL_VALID, UNSUPPORTED, TOOLS, RUNTIME, OCR_CACHE, EXPORT):
        path.mkdir(parents=True, exist_ok=True)


def rel(path: Path) -> str:
    """Return a project-relative string for user-facing output."""
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.name
