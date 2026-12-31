# -*- coding: utf-8 -*-
"""Automatic second-pass OCR on a single numeric cell.

Only crops are sent to the same local OCR engine. Nothing leaves the machine.
This is used when the first reading has an OCR-letter repair, a suspicious
decimal, or a borderline contextual score.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from config import OCR_PYLIBS

if str(OCR_PYLIBS) not in sys.path:
    sys.path.insert(0, str(OCR_PYLIBS))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from ocr_engine import _load_engine  # noqa: E402
from schema import Field  # noqa: E402
from verdict import parse_numeric_crop  # noqa: E402


def _crop_rect(width: int, height: int, box: list[list[float]]) -> tuple[int, int, int, int]:
    xs = [point[0] for point in box]
    ys = [point[1] for point in box]
    left = max(0, int(min(xs)) - 20)
    top = max(0, int(min(ys)) - 10)
    right = min(width, int(max(xs)) + 35)
    bottom = min(height, int(max(ys)) + 10)
    return left, top, right, bottom


def recheck_numeric_crop(
    image_path: str | Path,
    value_box: list[list[float]] | None,
    field: Field,
    *,
    reference_range: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return the best crop interpretation, or ok=False when crop OCR fails."""
    if not value_box:
        return {"ok": False, "ambiguous": False, "candidate": None, "error": "missing_box"}
    path = Path(image_path)
    if not path.exists():
        return {"ok": False, "ambiguous": False, "candidate": None, "error": "missing_image"}
    try:
        image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    except Exception as exc:
        return {"ok": False, "ambiguous": False, "candidate": None, "error": "decode: %s" % exc}
    if image is None:
        return {"ok": False, "ambiguous": False, "candidate": None, "error": "image_unreadable"}
    height, width = image.shape[:2]
    left, top, right, bottom = _crop_rect(width, height, value_box)
    if right - left < 8 or bottom - top < 8:
        return {"ok": False, "ambiguous": False, "candidate": None, "error": "crop_too_small"}
    crop = image[top:bottom, left:right]
    try:
        engine = _load_engine()
    except Exception as exc:  # pragma: no cover - machine/runtime dependent
        return {"ok": False, "ambiguous": False, "candidate": None, "error": "engine: %s" % exc}

    attempts: list[dict[str, Any]] = []
    for scale in (3, 2, 4):
        upscaled = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        ok, encoded = cv2.imencode(".png", upscaled)
        if not ok:
            continue
        try:
            raw = engine.read(encoded.tobytes())
        except Exception as exc:
            attempts.append({"ok": False, "error": "ocr: %s" % exc, "scale": scale})
            continue
        lines = raw.get("lines") or []
        text = "\n".join(str(line.get("text", "")) for line in lines)
        confidences = [float(line.get("confidence", 0) or 0) for line in lines]
        confidence = sum(confidences) / len(confidences) if confidences else 0.0
        parsed = parse_numeric_crop(
            text, field, confidence=confidence, reference_range=reference_range
        )
        if parsed.get("ok") and parsed.get("candidate"):
            parsed["scale"] = scale
            parsed["confidence"] = round(confidence, 4)
            parsed["raw_ocr"] = text
            parsed["crop_box"] = [left, top, right, bottom]
            attempts.append(parsed)
    if not attempts:
        return {"ok": False, "ambiguous": False, "candidate": None, "error": "no_crop_text"}
    usable = [item for item in attempts if item.get("ok") and item.get("candidate")]
    if not usable:
        return attempts[0]
    usable.sort(
        key=lambda item: (
            not bool(item.get("ambiguous")),
            float(item["candidate"].get("selection_score", 0)),
            float(item.get("confidence", 0)),
        ),
        reverse=True,
    )
    best = dict(usable[0])
    best["source"] = "crop-recheck-v1"
    return best
