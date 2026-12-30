# -*- coding: utf-8 -*-
"""Synthetic parser regression tests. No real health data is used."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "LAB_TOOLS"))

from parser import (  # noqa: E402
    find_dates,
    parse_document,
    parse_line,
    repair_missing_decimal,
)
from schema import FIELD_BY_KEY  # noqa: E402


def line(text: str, row: int, x: int = 10, conf: float = 0.99) -> dict:
    y = 100 + row * 40
    return {"text": text, "confidence": conf, "row": row, "box": [[x, y], [x + 100, y], [x + 100, y + 20], [x, y + 20]]}


def doc(*lines: dict) -> dict:
    parsed = parse_document(list(lines))
    return parsed


class DateTests(unittest.TestCase):
    def test_thai_buddhist_full_month(self):
        self.assertEqual(find_dates("วันที่รายงานผล 25 สิงหาคม 2569")[0]["date"], "2026-08-25")

    def test_thai_abbreviated_months_and_two_digit_year(self):
        self.assertIn("2026-08-25", [x["date"] for x in find_dates("25 ส.ค. 69")])
        self.assertIn("2026-05-12", [x["date"] for x in find_dates("12 พ.ค. 2569")])

    def test_gregorian_and_iso(self):
        dates = [x["date"] for x in find_dates("Report date: 25 Aug 2026; backup 2026-08-25")]
        self.assertIn("2026-08-25", dates)

    def test_appointment_and_snapshot_are_not_treated_as_report_date(self):
        parsed = doc(
            line("นัดหมาย 25 กันยายน 2569", 0),
            line("ข้อมูล ณ วันที่ 20 ตุลาคม 2569", 1),
            line("วันที่รายงานผล 25 สิงหาคม 2569", 2),
            line("Potassium", 3, 10),
            line("4.8 mmol/L", 3, 300),
        )
        self.assertEqual(parsed["date"], "2026-08-25")
        self.assertEqual(parsed["date_kind"], "report")

    def test_missing_date_is_not_invented(self):
        parsed = doc(line("Potassium 4.8 mmol/L", 0))
        self.assertIsNone(parsed["date"])
        self.assertTrue(parsed["date_needs_review"])


class ValueTests(unittest.TestCase):
    def test_label_and_value_on_separate_columns(self):
        parsed = doc(
            line("วันที่รายงานผล 25 สิงหาคม 2569", 0),
            line("Potassium", 1, 10),
            line("4.3 mmol/L", 1, 300),
            line("ค่าอ้างอิง [ 3.5 - 5.1 ]", 2, 200),
        )
        self.assertEqual(parsed["items"]["k"], 4.3)
        self.assertEqual(parsed["field_meta"]["k"]["reference_range"]["low"], 3.5)

    def test_missing_decimal_is_repaired_and_flagged(self):
        parsed = parse_line("Potassium 48 mmol/L", 0, 0.99)[0]
        self.assertEqual(parsed["value"], 4.8)
        self.assertTrue(parsed["repaired"])
        self.assertIn("decimal_repaired", parsed["reasons"])
        cr = parse_line("Creatinine 291 mg/dL", 0, 0.99)[0]
        self.assertEqual(cr["value"], 2.91)

    def test_ocr_digit_letter_confusion_inside_number(self):
        parsed = parse_line("Specific Gravity 1.O07", 0, 0.99)[0]
        self.assertEqual(parsed["value"], 1.007)
        self.assertIn("ocr_digit_repaired", parsed["reasons"])

    def test_lipid_panel_header_does_not_become_hdl_ldl(self):
        self.assertEqual(parse_line("Lipid (Chol,TG,HDL, LDL) Fasting 12 Hrs.", 0, 0.99), [])

    def test_drug_indication_does_not_become_fbs(self):
        self.assertEqual(parse_line("น้ำตาลในเลือด (ยาเบาหวาน) เก็บยาในตู้เย็น 2-8", 0, 0.99), [])

    def test_urine_protein_albumin_is_not_serum_albumin(self):
        fields = parse_line("Protein(Albumin) 2+", 0, 0.99)
        keys = [x["key"] for x in fields]
        self.assertIn("upro", keys)
        self.assertNotIn("alb", keys)

    def test_reference_range_is_not_borrowed_from_another_field(self):
        parsed = doc(
            line("HB A1C 5.9 %", 0),
            line("ค่าอ้างอิง [ -5.7 ]", 1),
            line("Hct 40.5 %", 2),
            line("ค่าอ้างอิง [ 37.0 -45.7 ]", 3),
        )
        self.assertEqual(parsed["items"]["a1c"], 5.9)
        self.assertIsNone(parsed["field_meta"]["a1c"].get("reference_range"))

    def test_eye_fields(self):
        parsed = doc(
            line("วันที่ตรวจ 20 พฤษภาคม 2569", 0),
            line("IOP OD 22.0 mmHg", 1),
            line("IOP OS 18.0 mmHg", 2),
            line("CDR OD 0.65", 3),
        )
        self.assertEqual(parsed["department"], "eye")
        self.assertEqual(parsed["items"]["iop_od"], 22.0)
        self.assertEqual(parsed["items"]["cdr_od"], 0.65)

    def test_negative_value(self):
        parsed = parse_line("VF MD OD -7.2 dB", 0, 0.99)[0]
        self.assertEqual(parsed["value"], -7.2)


class RepairTests(unittest.TestCase):
    def test_plausible_value_is_not_changed(self):
        value, repaired = repair_missing_decimal(4.8, FIELD_BY_KEY["k"])
        self.assertEqual(value, 4.8)
        self.assertFalse(repaired)

    def test_hard_impossible_value_is_not_silently_invented(self):
        value, repaired = repair_missing_decimal(99999, FIELD_BY_KEY["k"])
        self.assertEqual(value, 99999)
        self.assertFalse(repaired)


if __name__ == "__main__":
    unittest.main()

