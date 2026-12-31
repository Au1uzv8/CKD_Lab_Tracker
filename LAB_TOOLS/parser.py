# -*- coding: utf-8 -*-
"""Conservative Thai/English OCR parser for numeric CKD and eye fields."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date as Date
from typing import Any, Iterable

from schema import EYE_KEYS, FIELDS, MED_KEYS, Field

THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")
MINUS_TRANSLATION = str.maketrans({"−": "-", "–": "-", "—": "-", "﹣": "-"})

THAI_MONTHS = {
    "มกราคม": 1, "กุมภาพันธ์": 2, "มีนาคม": 3, "เมษายน": 4, "พฤษภาคม": 5, "มิถุนายน": 6,
    "กรกฎาคม": 7, "สิงหาคม": 8, "กันยายน": 9, "ตุลาคม": 10, "พฤศจิกายน": 11, "ธันวาคม": 12,
    "ม.ค.": 1, "ก.พ.": 2, "มี.ค.": 3, "เม.ย.": 4, "พ.ค.": 5, "มิ.ย.": 6,
    "ก.ค.": 7, "ส.ค.": 8, "ก.ย.": 9, "ต.ค.": 10, "พ.ย.": 11, "ธ.ค.": 12,
    "มค": 1, "กพ": 2, "มีค": 3, "เมย": 4, "พค": 5, "มิย": 6,
    "กค": 7, "สค": 8, "กย": 9, "ตค": 10, "พย": 11, "ธค": 12,
}
EN_MONTHS = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
    "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7,
    "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9, "october": 10,
    "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12,
}

# Longer phrases first so that a generic month token never shadows a full one.
_TH_MONTH_NAMES = sorted(THAI_MONTHS, key=len, reverse=True)
_EN_MONTH_NAMES = sorted(EN_MONTHS, key=len, reverse=True)
_TH_MONTH_PAT = "|".join(re.escape(x).replace(r"\.", r"\.?") for x in _TH_MONTH_NAMES)
_EN_MONTH_PAT = "|".join(re.escape(x) for x in _EN_MONTH_NAMES)


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", str(text or ""))
    text = text.translate(THAI_DIGITS).translate(MINUS_TRANSLATION)
    text = text.replace("（", "(").replace("）", ")").replace("：", ":")
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    return re.sub(r"[ \t]+", " ", text).strip()


def ascii_norm(text: str) -> str:
    text = normalize_text(text).lower()
    # Keep decimal points, minus signs, and letters/digits; punctuation becomes a boundary.
    text = re.sub(r"[^a-z0-9.%\-]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def compact(text: str) -> str:
    return re.sub(r"\s+", "", normalize_text(text).lower())


def _year(raw: str) -> int | None:
    year = int(raw)
    if year < 100:
        year = year + 2500 if year >= 50 else year + 2000
    if year > 2400:
        year -= 543
    if 1900 <= year <= 2100:
        return year
    return None


def _valid_date(year: str | int, month: int, day: str | int) -> str | None:
    y = _year(str(year)) if not isinstance(year, int) else year
    if y is None:
        return None
    try:
        return Date(y, int(month), int(day)).isoformat()
    except (TypeError, ValueError):
        return None


def find_dates(text: str) -> list[dict[str, Any]]:
    """Extract all recognisable dates from one line, without using filenames."""
    line = normalize_text(text).translate(THAI_DIGITS)
    found: list[dict[str, Any]] = []

    thai = re.compile(
        r"(?<!\d)(\d{1,2})\s*(?:วัน)?\s*(" + _TH_MONTH_PAT + r")\s*(?:พ\.?\s*ศ\.?)?\s*(\d{2,4})(?!\d)",
        re.IGNORECASE,
    )
    for match in thai.finditer(line):
        month_token = match.group(2).replace(" ", "")
        month = THAI_MONTHS.get(month_token) or THAI_MONTHS.get(month_token.replace(".", ""))
        if month:
            iso = _valid_date(match.group(3), month, match.group(1))
            if iso:
                found.append({"date": iso, "raw": match.group(0), "span": match.span()})

    iso = re.compile(r"(?<!\d)(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)")
    for match in iso.finditer(line):
        iso_date = _valid_date(match.group(1), int(match.group(2)), match.group(3))
        if iso_date:
            found.append({"date": iso_date, "raw": match.group(0), "span": match.span()})

    english = re.compile(
        r"(?<![A-Za-z])(\d{1,2})\s+(" + _EN_MONTH_PAT + r")\.?,?\s+(\d{4})(?!\d)",
        re.IGNORECASE,
    )
    for match in english.finditer(line):
        month = EN_MONTHS.get(match.group(2).lower())
        if month:
            iso_date = _valid_date(match.group(3), month, match.group(1))
            if iso_date:
                found.append({"date": iso_date, "raw": match.group(0), "span": match.span()})

    month_first = re.compile(
        r"(?<![A-Za-z])(" + _EN_MONTH_PAT + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})(?!\d)",
        re.IGNORECASE,
    )
    for match in month_first.finditer(line):
        month = EN_MONTHS.get(match.group(1).lower())
        if month:
            iso_date = _valid_date(match.group(3), month, match.group(2))
            if iso_date:
                found.append({"date": iso_date, "raw": match.group(0), "span": match.span()})

    dmy = re.compile(r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})(?!\d)")
    for match in dmy.finditer(line):
        iso_date = _valid_date(match.group(3), int(match.group(2)), match.group(1))
        if iso_date:
            found.append({"date": iso_date, "raw": match.group(0), "span": match.span()})

    # Same date can be found by multiple patterns; keep the first occurrence.
    seen: set[tuple[int, int, str]] = set()
    unique: list[dict[str, Any]] = []
    for item in found:
        key = (item["span"][0], item["span"][1], item["date"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def date_candidate(line: str, line_index: int) -> list[dict[str, Any]]:
    """Attach a conservative context score to dates found in a line."""
    lower = normalize_text(line).lower()
    score = 0
    kind = "unlabeled"
    if any(x in lower for x in ("รายงานผล", "วันที่รายงาน", "report date", "reported on")):
        score, kind = 105, "report"
    elif any(x in lower for x in ("วันที่ตรวจ", "test date", "collection date", "วันที่เก็บตัวอย่าง", "sample date")):
        score, kind = 100, "test"
    elif any(x in lower for x in ("วันที่รับบริการ", "visit date", "service date", "วันที่ให้บริการ")):
        score, kind = 90, "service"
    elif any(x in lower for x in ("ข้อมูล ณ วันที่", "as of")):
        score, kind = 30, "snapshot"
    elif "วันที่รับยา" in lower or "dispensed" in lower:
        score, kind = 10, "dispensed"
    elif any(x in lower for x in ("นัดหมาย", "นัด", "appointment")):
        score, kind = 0, "appointment"
    elif "วันที่" in lower or "date" in lower:
        score, kind = 55, "generic-date"

    results = []
    for item in find_dates(line):
        row = dict(item)
        row.update({"line_index": line_index, "context": normalize_text(line), "score": score, "kind": kind})
        results.append(row)
    return results


def choose_date(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Choose the strongest explicit medical date; never guess from a filename."""
    if not candidates:
        return {"date": None, "kind": None, "needs_review": True, "candidates": []}
    best_score = max(item["score"] for item in candidates)
    best = [item for item in candidates if item["score"] == best_score]
    best.sort(key=lambda item: item["line_index"])
    distinct = sorted({item["date"] for item in best})
    chosen = best[0]
    ambiguous = len(distinct) > 1
    unsafe_kind = chosen["kind"] in {"snapshot", "dispensed", "appointment", "unlabeled", None}
    return {
        "date": chosen["date"],
        "kind": chosen["kind"],
        "needs_review": bool(ambiguous or unsafe_kind),
        "ambiguous": ambiguous,
        "source_line_index": chosen["line_index"],
        "source_context": chosen["context"],
        "candidates": candidates,
    }


def _alias_pattern(alias: str) -> re.Pattern[str] | None:
    norm = ascii_norm(alias)
    if not norm:
        return None
    # ASCII labels must be token-bounded so "ldl" never matches inside another word.
    tokens = [re.escape(token) for token in norm.split()]
    pattern = r"(?<![a-z0-9])" + r"\s*".join(tokens) + r"(?![a-z0-9])"
    return re.compile(pattern)


_ASCII_ALIASES: list[tuple[Field, re.Pattern[str]]] = []
for _field in FIELDS:
    for _alias in _field.aliases:
        if re.search(r"[A-Za-z]", _alias):
            _pat = _alias_pattern(_alias)
            if _pat:
                _ASCII_ALIASES.append((_field, _pat))


def _negative_match(term: str, line: str, norm: str) -> bool:
    if re.search(r"[A-Za-z]", term):
        norm_term = ascii_norm(term)
        return bool(re.search(r"(?<![a-z0-9])" + re.escape(norm_term) + r"(?![a-z0-9])", norm))
    return compact(term) in compact(line)


def find_label(line: str, field: Field) -> tuple[str, int, str] | None:
    """Return (mode, end_index, matched_alias) for the earliest alias occurrence."""
    norm = ascii_norm(line)
    original_compact = compact(line)
    candidates: list[tuple[int, int, str, str]] = []
    for alias in field.aliases:
        if re.search(r"[A-Za-z]", alias):
            pattern = _alias_pattern(alias)
            if not pattern:
                continue
            match = pattern.search(norm)
            if match:
                candidates.append((match.start(), match.end(), "ascii", alias))
        else:
            alias_compact = compact(alias)
            if not alias_compact:
                continue
            pos = original_compact.find(alias_compact)
            if pos >= 0:
                candidates.append((pos, pos + len(alias_compact), "thai", alias))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    start, end, mode, alias = candidates[0]
    for term in field.negative_terms:
        if _negative_match(term, line, norm):
            # A compound label such as "urine creatinine" is not serum creatinine.
            return None
    return mode, end, alias


def _label_key_count(line: str) -> int:
    keys = []
    for field in FIELDS:
        if find_label(line, field):
            keys.append(field.key)
    return len(set(keys))


def looks_like_panel_header(line: str) -> bool:
    """Reject lipid/electrolyte panel titles that contain several analyte names.

    OCR can turn "Lipid (Chol, TG, HDL, LDL) Fasting 12 Hrs." into a line with
    decimal-looking "12". Header lines must never become lab values.
    """
    if _label_key_count(line) >= 2 and not _UNIT_HINT_RE.search(line):
        return True
    lower = ascii_norm(line)
    if "fasting" in lower and re.search(r"\b(?:hrs?|hours?)\b", lower) and not _UNIT_HINT_RE.search(line):
        return True
    return False


_NUMBER_RE = re.compile(
    r"(?<![\w.])[-−]?[0-9OoIlSs]+(?:[.,][0-9OoIlSs]+)*(?![\w.])"
)
_RANGE_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*(?:-|–|—|to|ถึง)\s*(-?\d+(?:\.\d+)?)")
_THRESHOLD_RE = re.compile(r"(<=|>=|<|>)\s*(-?\d+(?:\.\d+)?)")
_OCR_DIGIT_MAP = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "S": "5", "s": "5"})
_UNIT_HINT_RE = re.compile(
    r"(?i)(?:mg\s*/\s*dl|g\s*/\s*dl|mmol\s*/\s*l|µmol\s*/\s*l|umol\s*/\s*l|"
    r"mg\s*a?\s*/\s*g|ml\s*/\s*min|mmhg|u\s*/\s*l|iu\s*/\s*l|%|db|\bum\b)"
)


def parse_number(token: str) -> float | None:
    token = token.replace("−", "-").replace("–", "-").replace("—", "-")
    if "," in token:
        left, right = token.split(",", 1)
        if len(right) == 3 and left.lstrip("-").isdigit():
            token = left + right  # thousands separator
        else:
            token = left + "." + right
    try:
        return float(token)
    except ValueError:
        return None


def parse_numeric_token(token: str) -> tuple[float | None, str]:
    """Repair common OCR digit/letter confusions only inside a numeric token.

    For example, OCR "1.O07" is converted to "1.007" before parsing.
    A token must contain at least one real digit, so words such as "mL" are ignored.
    """
    token = token.replace("−", "-").replace("–", "-").replace("—", "-")
    if not re.search(r"\d", token):
        return None, token
    repaired = token.translate(_OCR_DIGIT_MAP)
    return parse_number(repaired), repaired


def repair_missing_decimal(raw: float, field: Field) -> tuple[float, bool]:
    """Repair a missing decimal only when the raw value is implausible.

    Example: OCR "48" for potassium becomes 4.8. The raw value is preserved by the caller.
    """
    def plausible(value: float) -> bool:
        if field.hard_min is not None and value < field.hard_min:
            return False
        if field.hard_max is not None and value > field.hard_max:
            return False
        return True

    if plausible(raw) or raw != int(raw):
        return raw, False
    preferred = field.typical_decimals
    for shift in (preferred, 1, 2, 3):
        if shift <= 0:
            continue
        repaired = raw / (10 ** shift)
        if plausible(repaired):
            return round(repaired, max(shift, field.dec)), True
    return raw, False


def range_status(field: Field, value: float) -> str:
    if field.ref_max is not None and value > field.ref_max:
        return "high"
    if field.ref_min is not None and value < field.ref_min:
        return "low"
    return "ok"


def _extract_after(line: str, mode: str, end: int) -> str:
    if mode == "ascii":
        return ascii_norm(line)[end:].strip()
    # Thai labels can have spaces inserted by OCR, so use the compact representation.
    return compact(line)[end:]


def _reference_range(tail: str) -> dict[str, Any] | None:
    match = _RANGE_RE.search(tail)
    if match:
        low, high = parse_numeric_token(match.group(1))[0], parse_numeric_token(match.group(2))[0]
        if low is not None and high is not None and low <= high:
            return {"low": low, "high": high, "text": match.group(0)}
    match = _THRESHOLD_RE.search(tail)
    if match:
        value = parse_numeric_token(match.group(2))[0]
        if value is not None:
            return {"operator": match.group(1), "value": value, "text": match.group(0)}
    return None


def parse_line(line: str, line_index: int = 0, confidence: float = 0.0) -> list[dict[str, Any]]:
    """Return field candidates found in one OCR line.

    A line can contain more than one analyte, but ambiguous duplicate matches are
    deferred to group-level conflict detection rather than silently picked here.
    """
    results: list[dict[str, Any]] = []
    norm = ascii_norm(line)
    if looks_like_panel_header(line):
        return []
    for field in FIELDS:
        label = find_label(line, field)
        if not label:
            continue
        mode, end, alias = label
        tail = _extract_after(line, mode, end)
        # A bare label with no numeric evidence is not a medical value.
        match = _NUMBER_RE.search(tail)
        if not match:
            continue
        raw_token = match.group(0)
        raw_value, repaired_token = parse_numeric_token(raw_token)
        if raw_value is None:
            continue
        after_value = tail[match.end():]
        value, repaired = repair_missing_decimal(raw_value, field)
        reasons: list[str] = []
        if repaired_token != raw_token:
            reasons.append("ocr_digit_repaired")
        if repaired:
            reasons.append("decimal_repaired")
        if confidence and confidence < 0.95:
            reasons.append("low_ocr_confidence")
        if value < (field.hard_min if field.hard_min is not None else float("-inf")) or value > (
            field.hard_max if field.hard_max is not None else float("inf")
        ):
            reasons.append("outside_hard_plausibility_range")
        status = range_status(field, value)
        if status != "ok":
            reasons.append("outside_app_reference_range")
        # A range immediately after the label is safer than reading the label as a value.
        reference = _reference_range(after_value)
        results.append(
            {
                "key": field.key,
                "dept": field.dept,
                "value": value,
                "raw_value": raw_value,
                "raw_token": raw_token,
                "repaired_token": repaired_token,
                "raw_line": normalize_text(line),
                "line_index": line_index,
                "alias": alias,
                "confidence": round(float(confidence), 4),
                "unit": field.unit,
                "needs_review": bool(reasons),
                "reasons": reasons,
                "status": status,
                "repaired": repaired,
                "reference_range": reference,
            }
        )
    return results


def _fingerprint(dept: str, date_iso: str | None, items: dict[str, float]) -> str:
    canonical = dept + "|" + (date_iso or "undated") + "|" + ",".join(
        "%s=%s" % (key, format(float(items[key]), ".6g")) for key in sorted(items)
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def parse_document(lines: Iterable[Any]) -> dict[str, Any]:
    """Parse OCR lines for one image into one draft candidate (not yet deduplicated)."""
    normalized_lines: list[dict[str, Any]] = []
    for index, item in enumerate(lines):
        if isinstance(item, dict):
            text = normalize_text(item.get("text", ""))
            confidence = float(item.get("confidence", 0) or 0)
            box = item.get("box")
            row = item.get("row")
        else:
            text, confidence, box, row = normalize_text(str(item)), 0.0, None, None
        normalized_lines.append(
            {"index": index, "text": text, "confidence": confidence, "box": box, "row": row}
        )

    # The OCR engine returns separate lines for the left label and right value.
    # Reconstruct visual rows so "Potassium" and "4.3 mmol/L" become one parse unit.
    rows: dict[Any, list[dict[str, Any]]] = {}
    row_order: list[Any] = []
    for line in normalized_lines:
        key: Any
        if line.get("row") is not None:
            key = ("r", line["row"])
        elif line.get("box"):
            y_center = sum(point[1] for point in line["box"]) / len(line["box"])
            key = ("y", round(y_center / 10.0))
        else:
            key = ("line", line["index"])
        if key not in rows:
            rows[key] = []
            row_order.append(key)
        rows[key].append(line)

    visual_rows: list[dict[str, Any]] = []
    for key in row_order:
        group = rows[key]
        if len(group) > 1 and all(item.get("box") for item in group):
            group = sorted(group, key=lambda item: min(point[0] for point in item["box"]))
        confidence = min((item["confidence"] for item in group if item["confidence"]), default=0.99)
        boxes = [item["box"] for item in group if item.get("box")]
        row_box = None
        if boxes:
            xs = [point[0] for box in boxes for point in box]
            ys = [point[1] for box in boxes for point in box]
            row_box = [[min(xs), min(ys)], [max(xs), min(ys)], [max(xs), max(ys)], [min(xs), max(ys)]]
        value_item = next((item for item in reversed(group) if item.get("box")), group[-1])
        visual_rows.append(
            {
                "index": group[0]["index"],
                "text": " ".join(item["text"] for item in group),
                "confidence": confidence,
                "box": group[0].get("box"),
                "row_box": row_box,
                "value_box": value_item.get("box"),
                "value_text": value_item.get("text", ""),
                "source_lines": [item["index"] for item in group],
            }
        )

    dates: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    previous_row_candidates: list[dict[str, Any]] = []
    for line in visual_rows:
        dates.extend(date_candidate(line["text"], line["index"]))
        confidence = line["confidence"] or 0.99  # synthetic/test lines without OCR confidence
        row_candidates = parse_line(line["text"], line["index"], confidence)
        if not row_candidates:
            row_norm = ascii_norm(line["text"])
            if ("ค่าอ้างอิง" in line["text"] or "reference" in row_norm) and previous_row_candidates:
                reference = _reference_range(row_norm)
                if reference:
                    for previous in previous_row_candidates:
                        if not previous.get("reference_range"):
                            previous["reference_range"] = reference
                            previous["reference_range_source"] = "next_row"
        for candidate in row_candidates:
            candidate["source_box"] = line["box"]
            candidate["source_row_box"] = line.get("row_box")
            candidate["source_value_box"] = line.get("value_box")
            candidate["source_value_text"] = line.get("value_text")
            candidate["source_lines"] = line["source_lines"]
            candidates.append(candidate)
        previous_row_candidates = row_candidates

    # One value per field per image. Conflicting readings are kept as alternatives.
    by_key: dict[str, list[dict[str, Any]]] = {}
    for candidate in candidates:
        by_key.setdefault(candidate["key"], []).append(candidate)
    fields: dict[str, dict[str, Any]] = {}
    conflicts: dict[str, list[dict[str, Any]]] = {}
    for key, options in by_key.items():
        values = {round(float(option["value"]), 6) for option in options}
        best = sorted(options, key=lambda option: (-option["confidence"], option["line_index"]))[0]
        if len(values) > 1:
            conflicts[key] = [
                {"value": option["value"], "raw_value": option["raw_value"], "line_index": option["line_index"]}
                for option in options
            ]
            best = dict(best)
            best["needs_review"] = True
            best["reasons"] = sorted(set(best.get("reasons", [])) | {"conflicting_values"})
        fields[key] = best

    dept = "med" if any(key in MED_KEYS for key in fields) else ("eye" if fields else None)
    date_info = choose_date(dates)
    items = {key: meta["value"] for key, meta in fields.items()}
    reasons: list[str] = []
    if not fields:
        reasons.append("no_supported_fields")
    if date_info["needs_review"]:
        reasons.append("date_needs_review")
    for key, meta in fields.items():
        if meta.get("needs_review"):
            reasons.append("field_needs_review")
            break
    if conflicts:
        reasons.append("conflicting_values")
    draft = {
        "department": dept,
        "date": date_info.get("date"),
        "date_kind": date_info.get("kind"),
        "date_needs_review": bool(date_info["needs_review"]),
        "date_ambiguous": bool(date_info.get("ambiguous")),
        "date_candidates": date_info.get("candidates", []),
        "items": items,
        "field_meta": fields,
        "conflicts": conflicts,
        "raw_text": "\n".join(line["text"] for line in normalized_lines),
        "raw_lines": normalized_lines,
        "visual_rows": visual_rows,
        "needs_review_reasons": sorted(set(reasons)),
        "content_fingerprint": _fingerprint(dept or "", date_info.get("date"), items) if fields else None,
        "source_file": None,
    }
    return draft


def merge_field_candidates(target: dict[str, dict[str, Any]], incoming: dict[str, dict[str, Any]]) -> None:
    """Merge fields from another image/page of the same visit.

    The caller records conflicting values; this helper keeps the higher-confidence
    reading and never marks a conflicting field as settled.
    """
    for key, meta in incoming.items():
        if key not in target:
            target[key] = dict(meta)
            continue
        existing = target[key]
        if round(float(existing["value"]), 6) == round(float(meta["value"]), 6):
            old_sources = set(existing.get("source_files") or [])
            existing["source_files"] = sorted(old_sources | set(meta.get("source_files") or []))
            continue
        existing["needs_review"] = True
        existing["reasons"] = sorted(set(existing.get("reasons", [])) | {"conflicting_values"})
        existing["conflict_values"] = sorted(
            set(existing.get("conflict_values", [existing["value"]])) | {meta["value"]}
        )
        if meta.get("confidence", 0) > existing.get("confidence", 0):
            source_files = sorted(set(existing.get("source_files") or []) | set(meta.get("source_files") or []))
            target[key] = dict(meta)
            target[key]["source_files"] = source_files
            target[key]["needs_review"] = True
            target[key]["reasons"] = sorted(set(meta.get("reasons", [])) | {"conflicting_values"})
            target[key]["conflict_values"] = existing.get("conflict_values", [existing["value"], meta["value"]])


def fingerprint_for(department: str, date_iso: str | None, items: dict[str, float]) -> str:
    return _fingerprint(department, date_iso, items)
