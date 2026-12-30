# -*- coding: utf-8 -*-
"""Thin adapter around the local OpenThai line OCR with a hash-keyed cache."""
from __future__ import annotations

import hashlib
import io
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import ENGINE_NAME, OCR_CACHE, OCR_DIR, OCR_MODEL, OCR_PYLIBS, ensure_dirs

_ENGINE: Any = None


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _cache_path(image_hash: str) -> Path:
    return OCR_CACHE / (image_hash + ".json")


def _load_engine() -> Any:
    global _ENGINE
    if _ENGINE is not None:
        return _ENGINE
    import sys

    if not (OCR_PYLIBS / "openvino").exists():
        raise RuntimeError(
            "ไม่พบ OCR runtime ที่ %s ตั้ง CKD_OCR_DIR ให้ชี้ไปยังโฟลเดอร์ ocr ที่ติดตั้งไว้" % OCR_DIR
        )
    if not OCR_MODEL.exists():
        raise RuntimeError("ไม่พบโมเดล OpenThai ที่ %s" % OCR_MODEL)
    sys.path.insert(0, str(OCR_PYLIBS))
    sys.path.insert(0, str(OCR_MODEL))
    os.environ.setdefault("OPENVINO_TELEMETRY_DISABLED", "1")
    try:
        from runtime.line_engine import LineOCR

        _ENGINE = LineOCR(str(OCR_MODEL), threads=1)
        return _ENGINE
    except Exception as exc:  # pragma: no cover - depends on machine runtime
        raise RuntimeError("โหลด OpenThai OCR ไม่สำเร็จ: %s" % exc) from exc


def read_image(path: str | Path, use_cache: bool = True) -> dict[str, Any]:
    """OCR one image locally. The cache key is the image content hash only."""
    ensure_dirs()
    image_hash = sha256_file(path)
    cache = _cache_path(image_hash)
    if use_cache and cache.exists():
        try:
            cached = json.loads(cache.read_text(encoding="utf-8"))
            if cached.get("engine") == ENGINE_NAME and isinstance(cached.get("lines"), list):
                return cached
        except (OSError, json.JSONDecodeError):
            pass

    engine = _load_engine()
    started = time.time()
    with io.open(path, "rb") as fh:  # bytes preserves Thai filenames and avoids path issues
        raw = engine.read(fh.read())
    elapsed = time.time() - started
    lines = []
    for item in raw.get("lines", []):
        lines.append(
            {
                "text": str(item.get("text", "")),
                "confidence": float(item.get("confidence", 0) or 0),
                "box": item.get("box"),
                "row": item.get("row"),
            }
        )
    doc = {
        "schema": "lab-ocr-cache-1",
        "engine": ENGINE_NAME,
        "image_sha256": image_hash,
        "source_name": Path(path).name,
        "lines": lines,
        "dropped": raw.get("dropped", 0),
        "seconds": round(elapsed, 3),
        "cached_at": datetime.now(timezone.utc).isoformat(),
    }
    tmp = cache.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(cache)
    return doc


def text_of(doc: dict[str, Any]) -> str:
    return "\n".join(str(line.get("text", "")) for line in doc.get("lines", []))

