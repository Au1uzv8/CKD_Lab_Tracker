# -*- coding: utf-8 -*-
"""SLIP-style monitor: new files, pending review, unsupported files, and valid store."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workflow import finalize_ready, monitor_summary  # noqa: E402


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="สรุปสถานะ LAB_INBOX / คิวรอตรวจ / LAB_VALID")
    parser.add_argument("--finalize", action="store_true", help="ย้ายไฟล์ของรายการที่อนุมัติแล้วแต่ยังค้างอยู่")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    summary = monitor_summary()
    if args.finalize:
        result = finalize_ready()
        summary["finalize"] = result
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        statuses = summary.get("status_counts", {})
        print("INBOX: %d ไฟล์ · ใหม่ %d · กลุ่มรอวันที่ %d · อนุมัติแล้ว %d กลุ่ม · VALID %d ไฟล์"
              % (summary["inbox_files"], summary["new_files"], summary["date_pending_groups"],
                 summary["approved_groups"], summary["valid_files"]))
        print("ใน INBOX: PENDING %d · NO_FIELDS %d · REJECTED %d · ERROR %d"
              % (statuses.get("PENDING", 0), statuses.get("NO_FIELDS", 0),
                 statuses.get("REJECTED", 0), statuses.get("ERROR", 0)))
        if summary["date_pending_groups"]:
            print("ภาพของกลุ่มที่ผ่านค่าทุกตัวแล้วแต่ยังรอวันที่ อยู่ใน LAB_VALID แล้ว (ยังไม่ถือว่าอนุมัติ)")
        if summary.get("non_core_groups"):
            print("กลุ่มค่าลำดับรองที่ไม่มีค่าหลัก: %d กลุ่ม ถูกเก็บถาวรในเครื่องและไม่ค้างในคิว (ไม่นับเป็นตัวชี้วัดแนวโน้มหลัก)" % summary["non_core_groups"])
        if summary.get("general_archived_files"):
            print("General OCR ที่ประมวลผลแล้วใน LAB_GENERAL_VALID: %d ไฟล์" % summary["general_archived_files"])
        if summary.get("unsupported_archived_files"):
            print("ภาพนอกขอบเขตที่ข้ามแล้วใน LAB_UNSUPPORTED: %d ไฟล์" % summary["unsupported_archived_files"])
        print("สถานะ: ยังไม่มีการเขียน Google Sheet · ไฟล์ที่ไม่อยู่ในขอบเขตจะค้างใน INBOX ตามแบบ SLIP")
        if args.finalize:
            result = summary["finalize"]
            print("finalize: moved %d · skipped %d · missing %d"
                  % (len(result["moved"]), len(result["skipped"]), len(result["missing"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
