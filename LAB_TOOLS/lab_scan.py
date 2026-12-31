# -*- coding: utf-8 -*-
"""OCR new files in LAB_INBOX into a local pending queue. Never writes to Google Sheet."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workflow import archive_unsupported_files, scan_inbox  # noqa: E402
from lab_general import archive_general_processed, scan_general  # noqa: E402


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="อ่านภาพใหม่ใน LAB_INBOX แบบ Local (ไม่มี Google Sheet write)")
    parser.add_argument("--recheck", action="store_true", help="ลองใหม่กับไฟล์ที่เคยไม่พบค่าหรือ ERROR")
    parser.add_argument("--no-auto-verdict", action="store_true", help="ไม่ให้คะแนนบริบท/ไม่ Auto Verdict ในรอบนี้")
    parser.add_argument("--no-general", action="store_true", help="ไม่ประมวลผลหน้า General OCR ในรอบนี้")
    parser.add_argument("--json", action="store_true", help="พิมพ์ผลสรุปเป็น JSON")
    args = parser.parse_args()
    summary = scan_inbox(recheck=args.recheck, auto_verdict=not args.no_auto_verdict)
    general = None
    unsupported = None
    if not args.no_general:
        general_result = scan_general()
        general_archive = archive_general_processed(general_result.get("screens_detail", []))
        unsupported_archive = archive_unsupported_files()
        unsupported = unsupported_archive.get("moved", [])
        general = {
            "files": general_result.get("files", 0),
            "screens": general_result.get("screens", {}),
            "appointments": general_result.get("appointments", 0),
            "upcoming_appointments": general_result.get("upcoming_appointments", 0),
            "visits": general_result.get("visits", 0),
            "diagnoses": general_result.get("diagnoses", 0),
            "allergies": general_result.get("allergies", 0),
            "files_moved_from_inbox": general_archive.get("moved", []),
            "unsupported_moved_from_inbox": unsupported,
        }
        summary["general"] = general
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(
            "LAB_INBOX: %d ไฟล์ · สแกนใหม่ %d · พบค่า %d · ไม่พบค่าที่รองรับ %d · ERROR %d"
            % (
                summary["inbox_files"],
                summary["new_scanned"],
                summary["with_fields"],
                summary["no_fields"],
                summary["errors"],
            )
        )
        print("คิวรอตรวจ: %d รายการ · กลุ่มซ้ำที่รวมแล้ว: %d" % (
            summary["pending_groups"], summary["duplicate_groups_merged"]
        ))
        batch = summary.get("batch_context") or {}
        if batch.get("status") == "assigned":
            print("Batch Context: ใช้วันที่ %s กับ %d กลุ่ม" % (
                batch.get("batch_date"), len(batch.get("assigned", []))
            ))
        elif batch.get("status") == "multiple_batch_dates":
            print("Batch Context: พบหลายวันที่ไม่ตรงกัน (%s) จึงยังไม่เหมารวม" % ", ".join(batch.get("dates", [])))
        elif batch.get("status") == "conflict":
            print("Batch Context: พบวันที่ใน Batch ขัดกับวันที่ของบางกลุ่ม จึงยังไม่เหมารวม")
        auto = summary.get("auto_verdict") or {}
        if auto:
            print("Auto Verdict: ค่าผ่าน %d · ค่าติด unresolved %d · กลุ่มอนุมัติอัตโนมัติ %d · รอวันที่ %d"
                  % (auto.get("auto_accepted_fields", 0), auto.get("unresolved_fields", 0),
                     len(auto.get("auto_approved_groups", [])), len(auto.get("date_waiting_groups", []))))
        if general:
            print("General OCR: นัดหมายล่วงหน้า %d · ประวัติการรักษา %d · การวินิจฉัย %d · แพ้ยา %d · เก็บไฟล์ออกจาก INBOX %d"
                  % (general["upcoming_appointments"], general["visits"], general["diagnoses"],
                     general["allergies"], len(general["files_moved_from_inbox"])))
            if unsupported:
                print("ข้าม/เก็บภาพนอกขอบเขตออกจาก LAB_INBOX: %d ไฟล์" % len(unsupported))
        print("ยังไม่มีการเขียน Google Sheet")
        if summary.get("errors_detail"):
            for item in summary["errors_detail"]:
                print("  ERROR:", item.get("name"), "-", item.get("error"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
