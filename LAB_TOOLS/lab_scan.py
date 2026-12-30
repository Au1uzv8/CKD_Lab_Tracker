# -*- coding: utf-8 -*-
"""OCR new files in LAB_INBOX into a local pending queue. Never writes to Google Sheet."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workflow import scan_inbox  # noqa: E402


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="อ่านภาพใหม่ใน LAB_INBOX แบบ Local (ไม่มี Google Sheet write)")
    parser.add_argument("--recheck", action="store_true", help="ลองใหม่กับไฟล์ที่เคยไม่พบค่าหรือ ERROR")
    parser.add_argument("--json", action="store_true", help="พิมพ์ผลสรุปเป็น JSON")
    args = parser.parse_args()
    summary = scan_inbox(recheck=args.recheck)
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
        print("ยังไม่มีการเขียน Google Sheet")
        if summary.get("errors_detail"):
            for item in summary["errors_detail"]:
                print("  ERROR:", item.get("name"), "-", item.get("error"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

