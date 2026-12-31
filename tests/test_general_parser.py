# -*- coding: utf-8 -*-
"""Synthetic tests for general medical-record OCR parsing."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "LAB_TOOLS"))

from general_parser import classify_screen, parse_general_lines  # noqa: E402


CHUNKS = {
    "appointment_list": [
        "9:40", "นัดหมาย", "ข้อมูล ณ วันที่ 31 ธ.ค. 2569 เวลา 9:39 น.", "มกราคม 2570",
        "วันที่ : พฤ. 7 มกราคม 2570 เวลา 7:30 น.", "สถานที่ : ห้องเจาะเลือด",
        "น.อ.หญิง สุรีย์ อยู่รวงกุล", "สาเหตุที่นัด : เพื่อการวินิจฉัยและการรักษา",
        "วันที่ : อ. 12 มกราคม 2570 เวลา 8:30 น.", "สถานที่ : ห้องตรวจอายุรกรรม (คุ้มเกศ) ชั้น", "1",
        "น.อ.หญิง สุรีย์ อยู่รวงกุล", "สาเหตุที่นัด : เพื่อการวินิจฉัยและการรักษา",
        "วันที่ : พุธ. 25 กุมภาพันธ์ 2570 เวลา 11:00 น.", "สถานที่ : ห้องตรวจจั", "25",
        "น.อ.หญิง จุติมา พั", "นัดหมายออนไลน์", "สาเหตุที่นัด : เพื่อการวินิจฉัยและการรักษา",
    ],
    "history_list": [
        "9:40", "แฟ้มประวัติ", "รายครั้ง", "ภาพรวม", "พฤศจิกายน 2569",
        "วันที่ : จ. 30 พฤศจิกายน 2569 เวลา 8:51 น.", "สถานที่ : ห้องตรวจจักษุกรรม คุ้มเกล้า",
        "น.อ.หญิง จุติมา พัตรลิดานนท์", "การให้บริการ : WUแพทย์",
        "วันที่ : ศ. 27 พฤศจิกายน 2569 เวลา 12:25 น.", "สถานที่ : ห้องตรวจจักษุกรรม คุ้มเกล้า",
        "(ยังไม่ระบุชื่อแพทย์)", "การให้บริการ : WUแพทย์",
    ],
    "treatment_detail": [
        "9:40", "รายละเอียดการรักษา", "วันที่รักษา", "ศ. 27 พฤศจิกายน 2569 เวลา 12:25 น.",
        "แพทย์", "(ไม่พบข้อมูล)", "สถานที่", "ห้องตรวจจักษุกรรม คุ้มเกล้า", "อาการ",
        "(ไม่พบข้อมูล)", "ประเภทผู้ป่วย", "ผู้ป่วยนอก", "สิทธิการรักษา", "บัตรจ่ายตรง",
        "การให้บริการ", "WUแพทย์", "วันเวลาที่จำหน่าย", "ศ. 27 พฤศจิกายน 2569 เวลา 12:25 น.",
    ],
    "diagnosis": [
        "9:40", "การวินิจฉัย", "โรคหลัก", "ต้อหิน", "(H4O1: PRIMARY OPEN-ANGLE", "GLAUCOMA)",
        "วันที่รับบริการ 27 พ.ย 2569 เวลา 12:25 น.",
    ],
    "allergy": [
        "9:40", "แพ้ยา", "ข้อมูลเฉพาะที่เภสัชกรยืนยันแล้ว", "กลุ่มยา ALLOPURINOL", "อาการ : ผื่น",
        "วันที่บันทึก 3 เม.ย. 2561", "กลุ่มยา CANDESARTAN CILEXETIL", "อาการ : คัน",
        "วันที่บันทึก 12 ก.พ. 2556",
    ],
}


class GeneralParserTests(unittest.TestCase):
    def test_classifies_all_five_page_types(self):
        for expected, lines in CHUNKS.items():
            self.assertEqual(classify_screen(lines), expected)

    def test_appointment_list_with_truncated_eye_place(self):
        parsed = parse_general_lines(CHUNKS["appointment_list"], "appointments.jpg")
        self.assertEqual(len(parsed["appointments"]), 3)
        first, second, third = parsed["appointments"]
        self.assertEqual((first["date"], first["time"], first["dept"]), ("2027-01-07", "07:30", "lab"))
        self.assertEqual(first["title"], "เจาะเลือด")
        self.assertEqual(first["place"], "ห้องเจาะเลือด")
        self.assertEqual((second["date"], second["time"], second["dept"]), ("2027-01-12", "08:30", "med"))
        self.assertEqual(second["place"], "ห้องตรวจอายุรกรรม (คุ้มเกศ) ชั้น 1")
        self.assertEqual((third["date"], third["time"], third["dept"]), ("2027-02-25", "11:00", "eye"))
        self.assertTrue(third["place_inferred"])
        self.assertEqual(third["place"], "ห้องตรวจจักษุกรรม คุ้มเกล้า")

    def test_history_list_is_visits_not_new_appointments(self):
        parsed = parse_general_lines(CHUNKS["history_list"], "history.jpg")
        self.assertEqual(parsed["appointments"], [])
        self.assertEqual(len(parsed["visits"]), 2)
        self.assertEqual(parsed["visits"][0]["date"], "2026-11-30")
        self.assertEqual(parsed["visits"][0]["service"], "พบแพทย์")
        self.assertEqual(parsed["visits"][1]["doctor"], "")

    def test_treatment_detail(self):
        parsed = parse_general_lines(CHUNKS["treatment_detail"], "treatment.jpg")
        self.assertEqual(len(parsed["visits"]), 1)
        visit = parsed["visits"][0]
        self.assertEqual(visit["date"], "2026-11-27")
        self.assertEqual(visit["time"], "12:25")
        self.assertEqual(visit["doctor"], "")
        self.assertEqual(visit["dept"], "eye")
        self.assertEqual(visit["visit_type"], "ผู้ป่วยนอก")
        self.assertEqual(visit["payment_right"], "บัตรจ่ายตรง")
        self.assertEqual(visit["service"], "พบแพทย์")

    def test_diagnosis_code_letters_and_english_name(self):
        parsed = parse_general_lines(CHUNKS["diagnosis"], "diagnosis.jpg")
        self.assertEqual(len(parsed["diagnoses"]), 1)
        diagnosis = parsed["diagnoses"][0]
        self.assertEqual(diagnosis["code"], "H40.1")
        self.assertEqual(diagnosis["date"], "2026-11-27")
        self.assertEqual(diagnosis["dept"], "eye")
        self.assertEqual(diagnosis["th"], "ต้อหิน")
        self.assertIn("Primary Open-Angle Glaucoma", diagnosis["en"])

    def test_allergy_list(self):
        parsed = parse_general_lines(CHUNKS["allergy"], "allergy.jpg")
        self.assertEqual(len(parsed["allergies"]), 2)
        self.assertEqual(parsed["allergies"][0]["drug"], "ALLOPURINOL")
        self.assertEqual(parsed["allergies"][0]["reaction"], "ผื่น")
        self.assertEqual(parsed["allergies"][0]["recorded_date"], "2018-04-03")


if __name__ == "__main__":
    unittest.main()
