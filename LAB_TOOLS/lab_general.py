# -*- coding: utf-8 -*-
"""Extract general hospital-app records and write a local, approved appointments export.

This does not move lab images and does not write Google Sheet.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date as Date, datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import ENGINE_NAME, EXPORT, IMAGE_EXTENSIONS, INBOX, ROOT, RUNTIME, ensure_dirs  # noqa: E402
from general_parser import parse_general_lines  # noqa: E402
from ocr_engine import read_image  # noqa: E402


def _id(prefix: str, *parts: Any) -> str:
    raw = "|".join(str(part or "") for part in parts)
    return prefix + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:14]


def _merge_visits(visits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for visit in visits:
        key = "%s|%s|%s" % (visit.get("date"), visit.get("time") or "", visit.get("dept") or "")
        if key not in merged:
            merged[key] = dict(visit)
            merged[key]["id"] = _id("gv_", *key.split("|"))
            merged[key]["source_files"] = [visit.get("source_file")] if visit.get("source_file") else []
            continue
        current = merged[key]
        if visit.get("source_file") and visit["source_file"] not in current["source_files"]:
            current["source_files"].append(visit["source_file"])
        for field in ("place", "doctor", "service", "symptoms", "visit_type", "payment_right", "title", "place_inferred"):
            if not current.get(field) and visit.get(field):
                current[field] = visit[field]
    return list(merged.values())


def _merge_by_id(items: list[dict[str, Any]], id_key: str = "id") -> list[dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for item in items:
        key = str(item.get(id_key) or "")
        if not key or key in out:
            continue
        out[key] = item
    return list(out.values())


def _encounter_from_visit(visit: dict[str, Any]) -> dict[str, Any]:
    dept = visit.get("dept") or "other"
    return {
        "id": _id("genc_", visit.get("date"), visit.get("time"), dept),
        "date": visit.get("date"),
        "category": "general_visit",
        "department": dept,
        "facility": visit.get("place") or "",
        "physician": visit.get("doctor") or "",
        "time": visit.get("time") or "",
        "visitType": visit.get("visit_type") or "",
        "paymentRight": visit.get("payment_right") or "",
        "title": visit.get("title") or "การเข้ารับการรักษาทั่วไป",
        "symptoms": visit.get("symptoms") or "",
        "diagnosis": "",
        "medications": [],
        "vitals": {},
        "source_images": visit.get("source_files") or ([visit.get("source_file")] if visit.get("source_file") else []),
        "source_file": visit.get("source_file") or "",
        "general_source": "ocr",
        "review_status": "confirmed",
    }


def scan_general(source: Path | None = None) -> dict[str, Any]:
    ensure_dirs()
    source = source or INBOX
    files = sorted(
        p for p in source.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )
    screens: list[dict[str, Any]] = []
    appointments: list[dict[str, Any]] = []
    visits: list[dict[str, Any]] = []
    diagnoses: list[dict[str, Any]] = []
    allergies: list[dict[str, Any]] = []
    for path in files:
        doc = read_image(path)
        parsed = parse_general_lines(doc.get("lines", []), path.name)
        screens.append({"file": path.name, "screen": parsed.get("screen"), "engine": ENGINE_NAME})
        appointments.extend(parsed.get("appointments", []))
        visits.extend(parsed.get("visits", []))
        diagnoses.extend(parsed.get("diagnoses", []))
        allergies.extend(parsed.get("allergies", []))
    appointments = _merge_by_id(appointments)
    appointments.sort(key=lambda item: (item.get("date") or "", item.get("time") or "", item.get("dept") or ""))
    visits = _merge_visits(visits)
    visits.sort(key=lambda item: (item.get("date") or "", item.get("time") or "", item.get("dept") or ""))
    diagnoses = _merge_by_id(diagnoses)
    for diagnosis in diagnoses:
        code = diagnosis.get("code") or ""
        diagnosis["domain"] = {
            "H40.1": "glaucoma",
            "E11.9": "diabetes",
            "N18.9": "ckd",
            "I10": "hypertension",
        }.get(code, "general")
    allergies = _merge_by_id(allergies)
    today = Date.today().isoformat()
    upcoming = [item for item in appointments if (item.get("date") or "") >= today]
    encounters = [_encounter_from_visit(visit) for visit in visits]
    payload = {
        "schema": "ocr-general-approved-1",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "local general OCR; Google Sheet is not modified",
        "records": {
            "appointments": appointments,
            "upcoming_appointments": upcoming,
            "visits": visits,
            "encounters": encounters,
            "diagnoses": diagnoses,
            "allergies": allergies,
        },
        "screens": screens,
    }
    (RUNTIME / "general.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (EXPORT / "general-approved.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    bridge = ROOT / "assets" / "data" / "ocr-general-approved.js"
    bridge.parent.mkdir(parents=True, exist_ok=True)
    bridge.write_text(
        "/* Generated locally by LAB_TOOLS. Gitignored: may contain health data. */\n"
        "window.OCR_GENERAL_APPROVED = " + json.dumps(payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    return {
        "files": len(files),
        "screens": dict(
            (screen, sum(1 for item in screens if item.get("screen") == screen))
            for screen in sorted({item.get("screen") for item in screens})
        ),
        "appointments": len(appointments),
        "upcoming_appointments": len(upcoming),
        "visits": len(visits),
        "diagnoses": len(diagnoses),
        "allergies": len(allergies),
        "bridge": str(bridge),
        "now": today,
    }


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="อ่านหน้าการวินิจฉัย/การรักษา/นัดหมาย/แพ้ยาแบบ Local")
    parser.add_argument("--source", default=str(INBOX), help="folder containing images")
    args = parser.parse_args()
    result = scan_general(Path(args.source))
    print("สแกนภาพทั่วไป %d ไฟล์" % result["files"])
    print("ประเภทหน้า:", result["screens"])
    print("นัดหมายทั้งหมด %d · ล่วงหน้า %d · ประวัติการรักษา %d · การวินิจฉัย %d · แพ้ยา %d"
          % (result["appointments"], result["upcoming_appointments"], result["visits"],
             result["diagnoses"], result["allergies"]))
    print("ส่งออกไฟล์:", result["bridge"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

