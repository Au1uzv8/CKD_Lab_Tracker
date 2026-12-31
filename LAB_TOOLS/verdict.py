# -*- coding: utf-8 -*-
"""Contextual weighted verdicts for numeric OCR readings.

The score answers "is this reading supported by the OCR and its context?" It is
not a clinical normal/abnormal judgement. A high eGFR or ACR that is clearly
printed in the image can still receive a perfect accuracy verdict.
"""
from __future__ import annotations

import math
import re
from typing import Any

from anchors import ANCHORS, ANCHOR_VERSION, PROFILE
from schema import Field

SCORE_VERSION = "context-verdict-v2"
AUTO_ACCEPT_THRESHOLD = 0.90
REASSESS_THRESHOLD = 0.75
WEIGHTS = {"ocr": 0.35, "decimal": 0.35, "scale": 0.10, "reference": 0.10, "binding": 0.10}
PENALTY_DIGIT_REPAIR = 0.06
PENALTY_DECIMAL_REPAIR = 0.12
CONFIRM_BONUS = 0.03

OCR_DIGIT_MAP = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "S": "5", "s": "5"})
_NUM_TOKEN_RE = re.compile(r"(?<![\w.])[-−]?[0-9OoIlSs]+(?:[.,][0-9OoIlSs]+)*(?![\w.])")
_CONFUSABLE = set("OoIlSs")


def anchor_for(field: Field) -> dict[str, Any]:
    anchor = ANCHORS.get(field.key)
    if anchor is not None:
        return anchor
    return {
        "unit": field.unit,
        "hospital_ref": (None, None),
        "general_ref": (None, None),
        "decimals": (field.typical_decimals,),
        "typical_decimals": field.typical_decimals,
        "sources": [],
    }


def allowed_decimals(field: Field, anchor: dict[str, Any] | None = None, unit: str | None = None) -> set[int]:
    anchor = anchor or anchor_for(field)
    unit = unit or field.unit
    unit_map = anchor.get("unit_decimals") or {}
    if unit in unit_map:
        return set(unit_map[unit])
    return set(anchor.get("decimals") or (field.typical_decimals,))


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _parse_number(token: str) -> float | None:
    token = token.replace("−", "-").replace("–", "-").replace("—", "-").replace(",", ".")
    try:
        return float(token)
    except ValueError:
        return None


def _count_decimals(token: str) -> int | None:
    token = token.replace(",", ".")
    if "." not in token:
        return 0
    return len(re.sub(r"\D", "", token.split(".", 1)[1]))


def _decimal_component(field: Field, value: float, meta: dict[str, Any], anchor: dict[str, Any]) -> float:
    allowed = allowed_decimals(field, anchor)
    final_token = str(meta.get("repaired_token") or meta.get("raw_token") or "")
    reasons = set(meta.get("reasons") or [])
    if reasons & {"decimal_repaired", "decimal_reconstructed"}:
        return 0.35
    decimals = _count_decimals(final_token)
    if decimals is None:
        return 0.25
    if "." not in final_token and "," not in final_token:
        return 1.0 if 0 in allowed else 0.25
    if decimals in allowed:
        return 1.0
    nearest = min(allowed, key=lambda item: abs(item - decimals))
    return 0.55 if abs(nearest - decimals) == 1 else 0.25


def _scale_component(field: Field, value: float) -> float:
    if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        return 0.0
    low_ok = field.hard_min is None or value >= field.hard_min
    high_ok = field.hard_max is None or value <= field.hard_max
    return 1.0 if low_ok and high_ok else 0.2


def _unresolved_reasons(field: Field, value: float, meta: dict[str, Any], anchor: dict[str, Any]) -> list[str]:
    reasons = set(meta.get("reasons") or [])
    unresolved = []
    if "conflicting_values" in reasons:
        unresolved.append("conflicting_values")
    if reasons & {"decimal_repaired", "decimal_reconstructed"}:
        unresolved.append("decimal_point_reconstructed")
    if "extra_zero_removed" in reasons:
        unresolved.append("extra_zero_removed")
    final_token = str(meta.get("repaired_token") or meta.get("raw_token") or "")
    decimals = _count_decimals(final_token)
    allowed = allowed_decimals(field, anchor)
    if decimals is not None:
        if "." not in final_token and "," not in final_token and 0 not in allowed:
            unresolved.append("precision_mismatch")
        elif ("." in final_token or "," in final_token) and decimals not in allowed:
            unresolved.append("precision_mismatch")
    if _scale_component(field, value) < 0.5:
        unresolved.append("outside_scale")
    return unresolved


def score_reading(
    field: Field,
    meta: dict[str, Any],
    *,
    confirmed: bool = False,
    binding: float | None = None,
) -> dict[str, Any]:
    """Score one candidate reading and return an embeddable verdict object."""
    anchor = anchor_for(field)
    value = float(meta.get("value"))
    ocr = _clamp(float(meta.get("confidence", 0) or 0))
    decimal = _decimal_component(field, value, meta, anchor)
    scale = _scale_component(field, value)
    reference = 1.0 if meta.get("reference_range") else 0.90
    bind = _clamp(float(binding if binding is not None else meta.get("binding_score", 1.0)))
    components = {"ocr": round(ocr, 4), "decimal": round(decimal, 4), "scale": scale,
                  "reference": reference, "binding": round(bind, 4)}
    raw_score = (
        WEIGHTS["ocr"] * ocr
        + WEIGHTS["decimal"] * decimal
        + WEIGHTS["scale"] * scale
        + WEIGHTS["reference"] * reference
        + WEIGHTS["binding"] * bind
    )
    reasons = set(meta.get("reasons") or [])
    penalty_digit = (
        PENALTY_DIGIT_REPAIR if reasons & {"ocr_digit_repaired", "indicator_suffix_removed"} else 0.0
    )
    penalty_decimal = (
        PENALTY_DECIMAL_REPAIR if reasons & {"decimal_repaired", "decimal_reconstructed"} else 0.0
    )
    bonus = CONFIRM_BONUS if confirmed else 0.0
    score = round(_clamp(raw_score - penalty_digit - penalty_decimal + bonus), 4)
    unresolved = _unresolved_reasons(field, value, meta, anchor)
    accepted = score >= AUTO_ACCEPT_THRESHOLD and not unresolved
    if accepted:
        status = "AUTO_ACCEPT"
    elif score < REASSESS_THRESHOLD or unresolved:
        status = "REASSESS"
    else:
        status = "REASSESS"
    return {
        "verdict_version": SCORE_VERSION,
        "verdict": status,
        "accepted": accepted,
        "score": score,
        "threshold": AUTO_ACCEPT_THRESHOLD,
        "components": components,
        "penalties": {"digit_repair": penalty_digit, "decimal_repair": penalty_decimal, "confirm_bonus": bonus},
        "unresolved": unresolved,
        "anchor_version": ANCHOR_VERSION,
        "anchor": {
            "profile": PROFILE,
            "unit": anchor.get("unit"),
            "hospital_ref": anchor.get("hospital_ref"),
            "general_ref": anchor.get("general_ref"),
            "allowed_decimals": sorted(allowed_decimals(field, anchor)),
            "typical_decimals": anchor.get("typical_decimals", field.typical_decimals),
            "sources": anchor.get("sources", []),
            "note": anchor.get("note", ""),
        },
    }


def _distance_to_interval(value: float, interval: tuple[float | None, float | None] | None) -> float:
    if not interval:
        return 1.0
    low, high = interval
    if low is not None and value < low:
        if value <= 0:
            return 99.0
        return abs(math.log(low / value))
    if high is not None and value > high:
        if value <= 0:
            return 99.0
        base = high if high > 0 else 1.0
        return abs(math.log(value / base))
    return 0.0


def _candidate_context(anchor: dict[str, Any], reference_range: dict[str, Any] | None, value: float) -> float:
    if reference_range:
        low = reference_range.get("low")
        high = reference_range.get("high")
        if low is not None or high is not None:
            return _distance_to_interval(value, (low, high))
    hospital = anchor.get("hospital_ref") or (None, None)
    general = anchor.get("general_ref") or (None, None)
    return min(_distance_to_interval(value, hospital), _distance_to_interval(value, general))


def _add_interpretation(
    found: list[dict[str, Any]],
    field: Field,
    anchor: dict[str, Any],
    raw_original: str,
    mapped_token: str,
    *,
    direct: bool,
    reconstructed: bool,
    reason: str | None,
    reference_range: dict[str, Any] | None,
    confidence: float,
) -> None:
    value = _parse_number(mapped_token)
    if value is None:
        return
    allowed = allowed_decimals(field, anchor)
    decimals = _count_decimals(mapped_token)
    hard_low = field.hard_min is not None and value >= field.hard_min
    hard_high = field.hard_max is not None and value <= field.hard_max
    in_scale = hard_low and hard_high
    decimal_ok = decimals is not None and (
        (0 in allowed and "." not in mapped_token) or (decimals in allowed and ("." in mapped_token or "," in mapped_token))
    )
    context_distance = _candidate_context(anchor, reference_range, value)
    selection = (
        (1.4 if in_scale else -1.8)
        + (1.0 if decimal_ok else -0.9)
        + (0.55 if direct else 0.0)
        + (0.35 if not reconstructed else -0.55)
        + (0.30 if context_distance < 0.05 else (0.12 if context_distance < 0.7 else 0.0))
    )
    reasons: list[str] = []
    if reason:
        reasons.append(reason)
    found.append(
        {
            "value": value,
            "raw_token": raw_original,
            "repaired_token": mapped_token,
            "original_token_mapped": mapped_token,
            "reasons": reasons,
            "confidence": round(float(confidence), 4),
            "reference_range": reference_range,
            "selection_score": round(selection, 4),
            "valid_scale": in_scale,
            "decimal_ok": decimal_ok,
            "reconstructed": reconstructed,
            "context_distance": round(context_distance, 4),
        }
    )


def parse_numeric_crop(
    text: str,
    field: Field,
    *,
    confidence: float = 0.0,
    reference_range: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Interpret a numeric-only crop, keeping all plausible OCR-letter repairs.

    Examples:
      "1.O15" -> 1.015 (O treated as zero, 3 decimals fit USG context)
      "40O mg/dL" -> 40 (the trailing O is an indicator/OCR artifact, not a digit)
      "14o" -> 140 (o maps to zero, value fits Sodium's scale)
    """
    anchor = anchor_for(field)
    allowed = allowed_decimals(field, anchor)
    normalized = str(text or "").replace("−", "-").replace("–", "-").replace("—", "-")
    normalized = normalized.replace("，", ",").replace("。", ".")
    found: list[dict[str, Any]] = []
    for match in _NUM_TOKEN_RE.finditer(normalized):
        token = match.group(0)
        if not re.search(r"\d", token):
            continue
        # 1) Directly apply contextual O/o/I/l/S digit repairs.
        mapped = token.translate(OCR_DIGIT_MAP)
        direct = mapped != token
        _add_interpretation(
            found, field, anchor, token, mapped,
            direct=not direct, reconstructed=False,
            reason="ocr_digit_repaired" if direct else None,
            reference_range=reference_range, confidence=confidence,
        )
        # 2) A trailing O/o/l/I/S can be an arrow/indicator; try it as a suffix.
        stripped = re.sub(r"[OoIlSs]+$", "", token)
        if stripped and stripped != token and re.search(r"\d", stripped):
            _add_interpretation(
                found, field, anchor, token, stripped,
                direct=False, reconstructed=False, reason="indicator_suffix_removed",
                reference_range=reference_range, confidence=confidence,
            )
        # 3) No decimal point but this analyte requires decimal reporting.
        if "." not in token and "," not in token and 0 not in allowed:
            numeric = _parse_number(mapped)
            if numeric is not None:
                for shift in (1, 2, 3):
                    candidate = numeric / (10 ** shift)
                    decimals = shift
                    if decimals not in allowed:
                        continue
                    mapped_token = ("%." + str(decimals) + "f") % candidate
                    _add_interpretation(
                        found, field, anchor, token, mapped_token,
                        direct=False, reconstructed=True, reason="decimal_reconstructed",
                        reference_range=reference_range, confidence=confidence,
                    )
        # 4) Too many fractional digits: a single extra zero is a common OCR artifact.
        if "." in mapped:
            head, frac = mapped.split(".", 1)
            if frac.isdigit() and len(frac) > max(allowed):
                for index, char in enumerate(frac):
                    if char != "0":
                        continue
                    reduced = frac[:index] + frac[index + 1:]
                    if len(reduced) in allowed:
                        _add_interpretation(
                            found, field, anchor, token, head + "." + reduced,
                            direct=False, reconstructed=True, reason="extra_zero_removed",
                            reference_range=reference_range, confidence=confidence,
                        )
    if not found:
        return {"ok": False, "ambiguous": False, "candidate": None, "raw_text": str(text or "")}
    found.sort(key=lambda item: (item["selection_score"], item["confidence"]), reverse=True)
    best = found[0]
    distinct = {round(item["value"], 6) for item in found if item["selection_score"] >= best["selection_score"] - 0.25}
    ambiguous = len(distinct) > 1
    return {
        "ok": True,
        "ambiguous": ambiguous,
        "candidate": best,
        "alternatives": [
            {"value": item["value"], "selection_score": item["selection_score"], "reasons": item["reasons"]}
            for item in found if round(item["value"], 6) != round(best["value"], 6)
        ][:6],
        "raw_text": str(text or ""),
    }


def summarize_verdicts(field_meta: dict[str, Any]) -> dict[str, int]:
    counts = {"AUTO_ACCEPT": 0, "REASSESS": 0, "UNRESOLVED": 0, "SKIPPED_LOW_PRIORITY": 0}
    for meta in field_meta.values():
        verdict = meta.get("verdict") or (meta.get("context_verdict") or {}).get("verdict") or "REASSESS"
        if verdict in counts:
            counts[verdict] += 1
        else:
            counts["REASSESS"] += 1
    return counts


def all_fields_accepted(field_meta: dict[str, Any]) -> bool:
    return bool(field_meta) and all(
        bool(meta.get("accepted")) and (meta.get("verdict") == "AUTO_ACCEPT")
        for meta in field_meta.values()
    )
