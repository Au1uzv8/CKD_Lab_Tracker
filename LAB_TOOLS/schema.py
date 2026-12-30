# -*- coding: utf-8 -*-
"""Canonical lab/eye fields used by the current CKD baseline.

Aliases here are intentionally narrower than a general NLP vocabulary: the pilot
must prefer a missed value over a confident wrong value. Every draft is reviewed.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    key: str
    dept: str
    th: str
    en: str
    unit: str
    dec: int
    typical_decimals: int
    hard_min: float | None
    hard_max: float | None
    ref_min: float | None
    ref_max: float | None
    aliases: tuple[str, ...]
    negative_terms: tuple[str, ...] = ()


FIELDS: tuple[Field, ...] = (
    Field("egfr", "med", "eGFR (EPI)", "eGFR (EPI)", "mL/min", 2, 2, 1, 200, 60, None,
          ("egfr (epi)", "egfr", "gfr (epi)", "gfr")),
    Field("cr", "med", "ครีเอตินีน", "Creatinine", "mg/dL", 2, 2, 0.1, 30, 0.51, 0.95,
          ("creatinine", "creat", "ครีเอตินีน"),
          ("urine", "urinary", "clearance")),
    Field("bun", "med", "ยูเรียไนโตรเจน (BUN)", "Blood Urea Nitrogen", "mg/dL", 0, 0, 1, 250, 6, 20,
          ("blood urea nitrogen", "urea nitrogen", "bun", "uria nitrogen")),
    Field("acr", "med", "ไมโครอัลบูมินปัสสาวะ", "Urine Microalbumin", "mgA/gC", 0, 0, 0, 20000, 0, 20,
          ("microalbumin", "micro albumin", "a/c ratio", "albumin/creatinine ratio",
           "albumin creatinine ratio", "urine albumin creatinine ratio", "acr",
           "ไมโครอัลบูมิน", "อัลบูมิน/ครีเอตินีน")),
    Field("uric", "med", "กรดยูริก", "Uric acid", "mg/dL", 1, 1, 0.5, 25, 3, 7,
          ("uric acid", "uric", "กรดยูริก", "ยูริก")),
    Field("k", "med", "โพแทสเซียม", "Potassium", "mmol/L", 2, 1, 1, 12, 3.5, 5.1,
          ("potassium", "serum potassium", "โพแทสเซียม")),
    Field("na", "med", "โซเดียม", "Sodium", "mmol/L", 0, 0, 80, 190, 135, 145,
          ("sodium", "serum sodium", "โซเดียม")),
    Field("p", "med", "ฟอสฟอรัส", "Phosphorus", "mg/dL", 2, 1, 0.5, 20, 2.5, 4.5,
          ("phosphorus", "phosphate", "inorganic phosphorus", "ฟอสฟอรัส", "ฟอสเฟต")),
    Field("ca", "med", "แคลเซียม", "Calcium", "mg/dL", 2, 1, 3, 20, 8.6, 10.3,
          ("calcium", "serum calcium", "total calcium", "แคลเซียม")),
    Field("hco3", "med", "ไบคาร์บอเนต", "Bicarbonate", "mmol/L", 0, 0, 5, 50, 22, 29,
          ("bicarbonate", "hco3", "co2 content", "carbon dioxide", "ไบคาร์บอเนต")),
    Field("hb", "med", "ฮีโมโกลบิน", "Hemoglobin", "g/dL", 1, 1, 2, 25, 11, 16,
          ("hemoglobin", "haemoglobin", "ฮีโมโกลบิน")),
    Field("alb", "med", "อัลบูมินในเลือด", "Serum Albumin", "g/dL", 1, 1, 0.5, 7, 3.5, 5.2,
          ("serum albumin", "albumin", "อัลบูมิน"),
          ("urine", "urinary", "microalbumin", "micro albumin", "protein", "urinalysis")),
    Field("fbs", "med", "น้ำตาลหลังอดอาหาร", "Fasting Blood Sugar", "mg/dL", 0, 0, 20, 800, 70, 110,
          ("fasting blood sugar", "fasting plasma glucose", "fasting glucose", "fbs",
           "น้ำตาลหลังอดอาหาร"),
          ("urine", "urinary")),
    Field("a1c", "med", "น้ำตาลสะสม HbA1c", "HbA1c", "%", 1, 1, 2, 25, None, 7,
          ("hba1c", "glycated hemoglobin", "a1c", "น้ำตาลสะสม")),
    Field("chol", "med", "คอเลสเตอรอล", "Cholesterol", "mg/dL", 0, 0, 30, 1000, None, 200,
          ("total cholesterol", "cholesterol", "คอเลสเตอรอล")),
    Field("tg", "med", "ไตรกลีเซอไรด์", "Triglyceride", "mg/dL", 0, 0, 10, 3000, None, 150,
          ("triglyceride", "triglycerides", "ไตรกลีเซอไรด์")),
    Field("hdl", "med", "ไขมันดี HDL", "HDL", "mg/dL", 0, 0, 5, 200, 40, None,
          ("hdl cholesterol", "hdl-c", "hdl", "ไขมันดี")),
    Field("ldl", "med", "ไขมันเลว LDL", "LDL", "mg/dL", 0, 0, 5, 600, None, 100,
          ("ldl cholesterol", "ldl-c", "ldl", "ไขมันเลว")),
    Field("upro", "med", "โปรตีนในปัสสาวะ", "Urine Protein", "+", 0, 0, 0, 4, None, 0,
          ("urine protein", "protein (urine)", "protein (albumin)", "โปรตีนในปัสสาวะ")),
    Field("uph", "med", "ความเป็นกรดปัสสาวะ", "Urine pH", "", 1, 1, 4, 9, 5, 8,
          ("urine ph", "ph (urine)", "ph urine", "ความเป็นกรดปัสสาวะ")),
    Field("usg", "med", "ความถ่วงจำเพาะปัสสาวะ", "Specific Gravity", "", 3, 3, 1.000, 1.060, 1.003, 1.030,
          ("specific gravity", "urine specific gravity", "ความถ่วงจำเพาะปัสสาวะ",
           "ความถ่วงจำเพาะ")),
    Field("iop_od", "eye", "ความดันลูกตา ตาขวา (OD)", "Eye Pressure Right (OD)", "mmHg", 1, 1, 2, 80, 10, 21,
          ("iop od", "iop right", "iop (od)", "iop-od", "intraocular pressure right",
           "intraocular pressure od", "ความดันลูกตา ตาขวา", "ความดันลูกตาขวา")),
    Field("iop_os", "eye", "ความดันลูกตา ตาซ้าย (OS)", "Eye Pressure Left (OS)", "mmHg", 1, 1, 2, 80, 10, 21,
          ("iop os", "iop left", "iop (os)", "iop-os", "intraocular pressure left",
           "intraocular pressure os", "ความดันลูกตา ตาซ้าย", "ความดันลูกตาซ้าย")),
    Field("cdr_od", "eye", "สัดส่วนขั้วประสาทตา ขวา (CDR OD)", "Cup/Disc Ratio Right", "", 2, 2, 0, 1, None, 0.6,
          ("cdr od", "c/d od", "cup disc ratio right", "cup/disc ratio right",
           "cup-to-disc ratio right", "cdr right")),
    Field("cdr_os", "eye", "สัดส่วนขั้วประสาทตา ซ้าย (CDR OS)", "Cup/Disc Ratio Left", "", 2, 2, 0, 1, None, 0.6,
          ("cdr os", "c/d os", "cup disc ratio left", "cup/disc ratio left",
           "cup-to-disc ratio left", "cdr left")),
    Field("rnfl_od", "eye", "ความหนาเส้นประสาทตา ขวา (OCT RNFL)", "OCT RNFL Right", "um", 0, 0, 20, 300, 80, None,
          ("rnfl od", "rnfl right", "oct rnfl right", "rnfl (od)")),
    Field("rnfl_os", "eye", "ความหนาเส้นประสาทตา ซ้าย (OCT RNFL)", "OCT RNFL Left", "um", 0, 0, 20, 300, 80, None,
          ("rnfl os", "rnfl left", "oct rnfl left", "rnfl (os)")),
    Field("vf_od", "eye", "ลานสายตา ขวา (VF MD)", "Visual Field MD Right", "dB", 1, 1, -40, 5, -6, None,
          ("vf md od", "vf od", "visual field md right", "visual field right", "vf right")),
    Field("vf_os", "eye", "ลานสายตา ซ้าย (VF MD)", "Visual Field MD Left", "dB", 1, 1, -40, 5, -6, None,
          ("vf md os", "vf os", "visual field md left", "visual field left", "vf left")),
    Field("va_od", "eye", "ระดับสายตา ขวา (VA)", "Visual Acuity Right", "", 2, 2, 0.01, 2.0, 0.5, None,
          ("va od", "va right", "visual acuity right", "visual acuity od", "va (od)")),
    Field("va_os", "eye", "ระดับสายตา ซ้าย (VA)", "Visual Acuity Left", "", 2, 2, 0.01, 2.0, 0.5, None,
          ("va os", "va left", "visual acuity left", "visual acuity os", "va (os)")),
    Field("dr", "eye", "ระดับเบาหวานขึ้นจอตา (DR)", "Diabetic Retinopathy Stage", "0-4", 0, 0, 0, 4, None, 0,
          ("diabetic retinopathy stage", "dr stage")),
)

FIELD_BY_KEY = {field.key: field for field in FIELDS}
EYE_KEYS = {field.key for field in FIELDS if field.dept == "eye"}
MED_KEYS = {field.key for field in FIELDS if field.dept == "med"}
