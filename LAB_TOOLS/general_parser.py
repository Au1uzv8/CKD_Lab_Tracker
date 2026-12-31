# -*- coding: utf-8 -*-
"""Parser for general hospital-app pages: appointments, visits, diagnoses and allergies."""
from __future__ import annotations

import hashlib
import re
from datetime import date as Date
from typing import Any

from parser import find_dates, normalize_text

OCR_DIGIT_MAP = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "S": "5", "s": "5"})


def _stable_id(prefix: str, *parts: Any) -> str:
    raw = "|".join(str(part or "") for part in parts)
    return prefix + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:14]


def _lines(lines: list[Any]) -> list[str]:
    out = []
    for item in lines:
        if isinstance(item, dict):
            text = normalize_text(item.get("text", ""))
        else:
            text = normalize_text(str(item))
        if text:
            out.append(text)
    return out


def _clean_time(text: str) -> str:
    match = re.search(r"เวลา\s*([0-9OoIlSs]{1,2})\s*[:.]\s*([0-9OoIlSs]{2})", normalize_text(text))
    if not match:
        return ""
    hour = int(match.group(1).translate(OCR_DIGIT_MAP))
    minute = int(match.group(2).translate(OCR_DIGIT_MAP))
    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return "%02d:%02d" % (hour, minute)
    return ""


def _first_date(text: str) -> str | None:
    dates = find_dates(text)
    return dates[0]["date"] if dates else None


def _snapshot_date(lines: list[str]) -> str | None:
    for line in lines:
        if "ข้อมูล ณ วันที่" in line:
            return _first_date(line)
    return None


def classify_screen(lines: list[str]) -> str:
    joined = "\n".join(lines)
    if "กลุ่มยา" in joined and "อาการ" in joined:
        return "allergy"
    if "รายละเอียดการรักษา" in joined or "วันเวลาที่จำหน่าย" in joined:
        return "treatment_detail"
    if "โรคหลัก" in joined and "การวินิจฉัย" in joined:
        return "diagnosis"
    if "แฟ้มประวัติ" in joined and ("รายครั้ง" in joined or "การให้บริการ" in joined):
        return "history_list"
    if "นัดหมาย" in joined and "วันที่ :" in joined and ("นัดหมายออนไลน์" in joined or "ข้อมูล ณ วันที่" in joined):
        return "appointment_list"
    return "unknown"


def _dept_from_place(place: str) -> str:
    text = normalize_text(place)
    if "เจาะเลือด" in text:
        return "lab"
    if "อายุรกรรม" in text or "คุ้มเกศ" in text:
        return "med"
    if "จักษุ" in text or "คุ้มเกล้า" in text or "ห้องตรวจจั" in text:
        return "eye"
    if "โรคไต" in text:
        return "kidney"
    return "other"


def _title_for_dept(dept: str, fallback: str = "") -> str:
    return {
        "lab": "เจาะเลือด",
        "med": "นัดอายุรกรรม",
        "eye": "นัดจักษุกรรม",
        "kidney": "นัดศูนย์โรคไต",
        "other": fallback or "นัดหมาย",
    }.get(dept, fallback or "นัดหมาย")


def _clean_service(text: str) -> str:
    text = normalize_text(text)
    if "แพทย์" in text:
        return "พบแพทย์"
    return text


def _clean_place(place: str) -> tuple[str, bool]:
    place = normalize_text(place)
    place = place.replace("นัดหมายออนไลน์", " ").replace("ดูรายละเอียด", " ")
    place = re.sub(r"\s+", " ", place).strip(" :>•")
    inferred = False
    if "ห้องตรวจจั" in place and "จักษุ" not in place:
        place = "ห้องตรวจจักษุกรรม คุ้มเกล้า"
        inferred = True
    if "ห้องตรวจอายุรกรรม" in place and "ชั้น" in place and "ชั้น 1" not in place:
        place = re.sub(r"ชั้น\s*$", "ชั้น 1", place).strip()
    return place, inferred


def _entry_blocks(lines: list[str]) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in lines:
        if "ข้อมูล ณ วันที่" in line:
            continue
        if re.match(r"^วันที่\s*[:：]", line) and find_dates(line):
            if current is not None:
                blocks.append(current)
            current = {"lines": [line], "date_line": line, "date": _first_date(line), "time": _clean_time(line)}
        elif current is not None:
            current["lines"].append(line)
    if current is not None:
        blocks.append(current)
    return blocks


def _field_after_label(lines: list[str], label: str) -> str:
    for index, line in enumerate(lines):
        if label not in line:
            continue
        tail = line.split(":", 1)[-1] if ":" in line else ""
        tail = re.sub(r"^\s*" + re.escape(label) + r"\s*", "", tail).strip(" :：>")
        if tail:
            return tail
        for nxt in lines[index + 1:]:
            if nxt.strip():
                return nxt.strip()
    return ""


def _appointment_from_block(block: dict[str, Any], screen: str, source_file: str, snapshot: str | None) -> dict[str, Any]:
    block_lines = block["lines"]
    place_raw = _field_after_label(block_lines, "สถานที่")
    if place_raw and place_raw.strip() in {"1", "ชั้น 1"}:
        place_raw = ""
    # The "1" below "ชั้น" can appear as its own OCR line.
    for line in block_lines:
        if re.fullmatch(r"\d", line) and "สถานที่" in " ".join(block_lines) and "ชั้น" in _field_after_label(block_lines, "สถานที่"):
            place_raw = (_field_after_label(block_lines, "สถานที่") + " " + line).strip()
            break
    place, inferred = _clean_place(place_raw)
    dept = _dept_from_place(place_raw or place)
    reason = _field_after_label(block_lines, "สาเหตุที่นัด")
    service = _clean_service(_field_after_label(block_lines, "การให้บริการ"))
    doctor = ""
    for line in block_lines:
        if re.match(r"^(น\.อ\.|น\.พ\.|น\.ท\.|พ\.ญ\.|แพทย์)", line) or "ยังไม่ระบุชื่อแพทย์" in line:
            doctor = line.strip("() ")
            if "ยังไม่ระบุชื่อแพทย์" in doctor:
                doctor = ""
            break
    title = _title_for_dept(dept, "นัดหมาย")
    record = {
        "id": _stable_id("ga_", block["date"], block["time"], dept, title, place),
        "date": block["date"],
        "time": block["time"],
        "dept": dept,
        "type": "appointment" if screen == "appointment_list" else "history_visit",
        "title": title,
        "source_system": "hospital_app",
        "place": place,
        "place_inferred": inferred,
        "doctor": doctor,
        "reason": reason,
        "service": service,
        "snapshot_date": snapshot,
        "source_file": source_file,
    }
    return record


def _parse_appointment_screen(lines: list[str], screen: str, source_file: str) -> list[dict[str, Any]]:
    snapshot = _snapshot_date(lines)
    return [_appointment_from_block(block, screen, source_file, snapshot) for block in _entry_blocks(lines)]


def _parse_treatment_detail(lines: list[str], source_file: str) -> dict[str, Any] | None:
    date_text = _field_after_label(lines, "วันที่รักษา")
    date_iso = _first_date(date_text) if date_text else None
    if not date_iso:
        screen_date = None
        for line in lines:
            if "วันที่รักษา" in line:
                screen_date = _first_date(line)
                break
        date_iso = screen_date
    if not date_iso:
        return None
    time = _clean_time(date_text or "")
    place, inferred = _clean_place(_field_after_label(lines, "สถานที่"))
    doctor = _field_after_label(lines, "แพทย์")
    if "ไม่พบข้อมูล" in doctor or "ไม่พบข้อมู" in doctor:
        doctor = ""
    symptom = _field_after_label(lines, "อาการ")
    if "ไม่พบข้อมูล" in symptom or "ไม่พบข้อมู" in symptom:
        symptom = ""
    visit_type = _field_after_label(lines, "ประเภทผู้ป่วย")
    payment = _field_after_label(lines, "สิทธิการรักษา")
    service = _clean_service(_field_after_label(lines, "การให้บริการ"))
    dept = _dept_from_place(place)
    return {
        "id": _stable_id("gv_", date_iso, time, dept, place),
        "date": date_iso,
        "time": time,
        "dept": dept,
        "type": "treatment_detail",
        "title": service or "รายละเอียดการรักษา",
        "source_system": "hospital_app",
        "place": place,
        "place_inferred": inferred,
        "doctor": doctor,
        "symptoms": symptom,
        "visit_type": visit_type,
        "payment_right": payment,
        "service": service,
        "source_file": source_file,
    }


def _parse_diagnosis(lines: list[str], source_file: str) -> dict[str, Any] | None:
    joined = "\n".join(lines)
    date_iso = None
    time = ""
    for line in lines:
        if "วันที่" in line:
            date_iso = _first_date(line)
            time = _clean_time(line)
            if date_iso:
                break
    if not date_iso:
        return None
    code_match = re.search(r"\(([A-Z0-9OoIlSs]{3,6})\s*[:：]", joined)
    code = code_match.group(1).translate(OCR_DIGIT_MAP) if code_match else ""
    if code and "." not in code and len(code) > 3:
        code = code[:3] + "." + code[3:]
    th = ""
    for index, line in enumerate(lines):
        if "โรคหลัก" in line:
            for nxt in lines[index + 1:]:
                if nxt and not nxt.startswith("(") and not find_dates(nxt) and "H4" not in nxt and " diagnoses" not in nxt:
                    if re.search(r"[ก-๙]", nxt) and "โรค" not in nxt:
                        th = nxt.strip()
                        break
            break
    en = ""
    code_text = re.search(r"\([^:：]+[:：]\s*(.+?)\)", joined, re.S)
    if code_text:
        en = " ".join(code_text.group(1).split())
        en = en.title()
    dept = "eye" if code.startswith("H") or "จักษุ" in joined else "med"
    return {
        "id": _stable_id("gd_", date_iso, code, th, source_file),
        "date": date_iso,
        "time": time,
        "dept": dept,
        "code": code,
        "th": th,
        "en": en,
        "level": "primary" if "โรคหลัก" in joined else "secondary",
        "source_file": source_file,
    }


def _parse_allergies(lines: list[str], source_file: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in lines:
        drug = re.search(r"กลุ่มยา\s+(.+)", line)
        if drug:
            if current:
                entries.append(current)
            current = {"drug": drug.group(1).strip(), "reaction": "", "recorded_date": None, "source_file": source_file}
            continue
        if current is None:
            continue
        if "อาการ" in line:
            current["reaction"] = line.split(":", 1)[-1].strip() if ":" in line else line.strip("อาการ :")
        if "วันที่บันทึก" in line:
            current["recorded_date"] = _first_date(line)
    if current:
        entries.append(current)
    for entry in entries:
        entry["id"] = _stable_id("gall_", entry.get("drug"), entry.get("reaction"), entry.get("recorded_date"))
    return entries


def parse_general_lines(lines: list[Any], source_file: str) -> dict[str, Any]:
    texts = _lines(lines)
    screen = classify_screen(texts)
    result: dict[str, Any] = {
        "source_file": source_file,
        "screen": screen,
        "appointments": [],
        "visits": [],
        "diagnoses": [],
        "allergies": [],
    }
    if screen == "appointment_list":
        result["appointments"] = _parse_appointment_screen(texts, screen, source_file)
    elif screen == "history_list":
        result["visits"] = _parse_appointment_screen(texts, screen, source_file)
    elif screen == "treatment_detail":
        visit = _parse_treatment_detail(texts, source_file)
        if visit:
            result["visits"] = [visit]
    elif screen == "diagnosis":
        diagnosis = _parse_diagnosis(texts, source_file)
        if diagnosis:
            result["diagnoses"] = [diagnosis]
    elif screen == "allergy":
        result["allergies"] = _parse_allergies(texts, source_file)
    return result
