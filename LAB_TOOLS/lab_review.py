# -*- coding: utf-8 -*-
"""Local reviewer CLI for OCR drafts: inspect, set date, approve/reject, publish.

No Google Sheet write path exists in this pilot. Export is local JSON/JS/CSV only.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from parser import range_status  # noqa: E402
from schema import FIELD_BY_KEY, FIELDS  # noqa: E402
from workflow import (  # noqa: E402
    apply_auto_verdicts,
    approve_group,
    load_approved,
    load_pending,
    load_rejected,
    publish_approved,
    reject_group,
    set_group_date,
)


def _date_text(group: dict) -> str:
    date = group.get("date") or "?"
    if group.get("date_needs_review"):
        return date + "~"
    return date


def _flags(group: dict) -> str:
    flags = []
    if not group.get("date"):
        flags.append("no-date")
    elif group.get("date_needs_review"):
        flags.append("date-review")
    if group.get("conflict_keys"):
        flags.append("conflict")
    verdicts = group.get("value_verdicts") or {}
    if verdicts.get("UNRESOLVED", 0) or verdicts.get("REASSESS", 0):
        flags.append("value-unresolved")
    if "field_needs_review" in group.get("needs_review_reasons", []):
        flags.append("field-review")
    if not flags:
        flags.append("auto-values")
    return ",".join(flags)


def list_groups() -> int:
    pending = load_pending()
    approved = load_approved()
    rejected = load_rejected()
    print("คิวรอตรวจ %d รายการ · อนุมัติแล้ว %d · ปฏิเสธ %d" % (
        len(pending["groups"]), len(approved), len(rejected)
    ))
    if pending["groups"]:
        print("%-8s %-12s %-6s %5s %5s %7s  %s" % ("ID", "DATE", "DEPT", "FIELDS", "FILES", "MEANCONF", "FLAGS"))
        for group in pending["groups"]:
            print("%-8s %-12s %-6s %5d %5d %7s  %s" % (
                group.get("id"),
                _date_text(group),
                group.get("department") or "?",
                len(group.get("items", {})),
                len(group.get("source_files", [])),
                group.get("mean_confidence") if group.get("mean_confidence") is not None else "-",
                _flags(group),
            ))
    print("\nคำสั่ง: --show ID | --rescore | --set-date ID YYYY-MM-DD | --approve ID [--note ...] | --reject ID [--note ...] | --publish")
    print("คิวหลักยึดค่าสำคัญของโรคตาม P0_CORE · ค่าลำดับรองที่ขัดแย้งจะถูกข้าม · รายการที่ไม่มีวันที่จะค้างเพื่อกำหนดวันที่ · ไม่มีการเขียน Google Sheet")
    return 0


def show_group(record_id: str) -> int:
    group = None
    for item in load_pending().get("groups", []):
        if item.get("id") == record_id:
            group = item
            break
    if group is None:
        for item in load_approved():
            if item.get("id") == record_id:
                group = item
                group = dict(group)
                group["status"] = "APPROVED"
                break
    if group is None:
        print("ไม่พบรายการ", record_id)
        return 1
    print("ID: %s · สถานะ: %s · แผนก: %s" % (group.get("id"), group.get("status"), group.get("department")))
    print("วันที่: %s (kind=%s, ต้องตรวจ=%s, กำกวม=%s)" % (
        group.get("date") or "?", group.get("date_kind") or "-",
        bool(group.get("date_needs_review")), bool(group.get("date_ambiguous"))
    ))
    print("แหล่งภาพ: %d ไฟล์" % len(group.get("source_files", [])))
    for name in group.get("source_files", [])[:12]:
        print("  -", name)
    if len(group.get("source_files", [])) > 12:
        print("  ... อีก %d ไฟล์" % (len(group["source_files"]) - 12))
    print("\nค่าที่อ่านได้ (ยังไม่ใช่ข้อมูลที่อนุมัติ):")
    print("%-10s %-32s %10s %8s %-11s %6s %s" % ("KEY", "ITEM", "VALUE", "CONF", "VERDICT", "SCORE", "REASONS"))
    for key in sorted(group.get("items", {})):
        field = FIELD_BY_KEY.get(key)
        meta = group.get("field_meta", {}).get(key, {})
        flag = meta.get("status") or (range_status(field, float(meta.get("value"))) if field else "")
        reasons = ",".join(meta.get("reasons", [])) or "-"
        print("%-10s %-32s %10s %8.3f %-11s %6s %s" % (
            key, (field.en if field else key)[:34], meta.get("value", ""),
            float(meta.get("confidence", 0) or 0), meta.get("verdict") or "-",
            meta.get("verdict_score", "-"), reasons
        ))
    references = []
    for key, meta in group.get("field_meta", {}).items():
        ref = meta.get("reference_range")
        if isinstance(ref, dict):
            references.append("%s=%s" % (key, ref.get("text")))
    if references:
        print("\nช่วงอ้างอิงที่พบในภาพ:", ", ".join(references))
    print("\nวันที่ที่พบในข้อความ (ไม่ใช้ชื่อไฟล์):")
    seen = set()
    for item in sorted(group.get("date_candidates", []), key=lambda x: (-x.get("score", 0), x.get("line_index", 0)))[:12]:
        key = (item.get("date"), item.get("kind"), item.get("context"))
        if key in seen:
            continue
        seen.add(key)
        print("  %s [%s score=%s] %s" % (item.get("date"), item.get("kind"), item.get("score"), item.get("context", "")[:100]))
    if group.get("review_note"):
        print("\nNote:", group.get("review_note"))
    return 0


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="ตรวจ/อนุมัติ OCR นำร่องบนเครื่อง (ไม่มี Google Sheet write)")
    parser.add_argument("--show", metavar="ID", help="แสดงรายละเอียดรายการ")
    parser.add_argument("--rescore", action="store_true", help="ให้คะแนนบริบท/ประเมินซ้ำและ Auto Verdict รายการที่พร้อม")
    parser.add_argument("--set-date", nargs=2, metavar=("ID", "YYYY-MM-DD"), help="กำหนดวันที่ตรวจจากคนตรวจ")
    parser.add_argument("--approve", metavar="ID", help="อนุมัติและย้ายภาพเข้า LAB_VALID")
    parser.add_argument("--reject", metavar="ID", help="ปฏิเสธรายการ ภาพจะค้างใน LAB_INBOX")
    parser.add_argument("--note", default="", help="บันทึกหมายเหตุของผู้ตรวจ")
    parser.add_argument("--publish", action="store_true", help="ส่งออกเฉพาะรายการที่อนุมัติเป็น JSON/JS/CSV")
    args = parser.parse_args()
    try:
        if args.show:
            return show_group(args.show)
        if args.rescore:
            stats = apply_auto_verdicts(reassess=True, auto_approve=True)
            print("ประเมินบริบท %d ค่า · ประเมินซ้ำด้วย Crop OCR %d ค่า · เปลี่ยนค่าจากหลักฐานใหม่ %d ค่า"
                  % (stats["fields_scored"], stats["fields_reassessed"], stats["fields_changed"]))
            print("Auto Verdict ผ่าน %d ค่า · unresolved เฉพาะค่าหลัก %d ค่า · ข้ามค่าลำดับรอง %d ค่า"
                  % (stats["auto_accepted_fields"], stats["unresolved_fields"], stats["skipped_low_priority_fields"]))
            print("อนุมัติอัตโนมัติ %d กลุ่ม · รอวันที่ %d กลุ่ม · กลุ่มไม่มีค่าหลักที่เก็บถาวร %d กลุ่ม · คิวคงเหลือ %d กลุ่ม"
                  % (len(stats["auto_approved_groups"]), len(stats["date_waiting_groups"]),
                     len(stats.get("non_core_groups_archived", [])), stats["pending_groups_after"]))
            print("ย้ายภาพของกลุ่มที่ผ่านค่าแล้วแต่ยังรอวันที่เข้า LAB_VALID: %d ไฟล์"
                  % len(stats.get("value_passed_files_moved", [])))
            if stats["unresolved_groups"]:
                print("ต้องประเมินเพิ่ม:", ", ".join(stats["unresolved_groups"]))
            if stats["auto_approval_errors"]:
                for item in stats["auto_approval_errors"]:
                    print("Auto-approve error", item.get("id"), "-", item.get("error"))
            print("ไม่มีการเขียน Google Sheet")
            return 0
        if args.set_date:
            group = set_group_date(args.set_date[0], args.set_date[1])
            stats = apply_auto_verdicts(reassess=True, auto_approve=True)
            still_pending = any(item.get("id") == group["id"] for item in load_pending().get("groups", []))
            merged_target = next(
                (
                    item for item in load_approved()
                    if any(h.get("from_id") == group["id"] for h in item.get("merge_history", []))
                ),
                None,
            )
            if merged_target:
                print("กำหนดวันที่ %s = %s แล้ว · รวมเข้าบันทึกที่อนุมัติแล้ว %s โดยไม่สร้างรายการซ้ำ"
                      % (group["id"], group["date"], merged_target.get("id")))
            elif still_pending:
                print("กำหนดวันที่ %s = %s แล้ว · ค่ายังไม่ผ่านหรือมีข้อขัดแย้ง ต้องประเมินเพิ่ม" % (group["id"], group["date"]))
            else:
                print("กำหนดวันที่ %s = %s แล้ว · ผ่าน Auto Verdict และอนุมัติอัตโนมัติแล้ว" % (group["id"], group["date"]))
            print("Auto Verdict รอบนี้: ผ่าน %d ค่า · unresolved %d ค่า · อนุมัติอัตโนมัติ %d กลุ่ม"
                  % (stats["auto_accepted_fields"], stats["unresolved_fields"], len(stats["auto_approved_groups"])))
            return 0
        if args.approve:
            result = approve_group(args.approve, note=args.note)
            result_move = result["move"]
            if result.get("merged"):
                print("รวม %s เข้ากับรายการที่อนุมัติแล้ว %s · ย้าย %d ไฟล์ · ข้าม %d · ไม่พบไฟล์ %d"
                      % (args.approve, result["group"].get("id"), len(result_move["moved"]),
                         len(result_move["skipped"]), len(result_move["missing"])))
            else:
                print("อนุมัติ %s แล้ว · ย้าย %d ไฟล์ · ข้าม %d · ไม่พบไฟล์ %d"
                      % (args.approve, len(result_move["moved"]), len(result_move["skipped"]), len(result_move["missing"])))
            print("ยังไม่มีการเขียน Google Sheet · ใช้ --publish เพื่อส่งออกข้อมูลที่อนุมัติ")
            return 0
        if args.reject:
            group = reject_group(args.reject, note=args.note)
            print("ปฏิเสธ %s แล้ว · ภาพยังค้างใน LAB_INBOX" % group["id"])
            return 0
        if args.publish:
            result = publish_approved()
            print("ส่งออกแล้ว %d รายการ (ข้ามรายการซ้ำ %d)" % (result["records"], len(result["duplicates_skipped"])))
            print("JSON:", result["json"])
            print("JS:  ", result["js"])
            print("CSV: ", result["csv"])
            print("ไฟล์ JS ถูก .gitignore และไม่มี Google Sheet write")
            return 0
        return list_groups()
    except ValueError as exc:
        print("ERROR:", exc)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
