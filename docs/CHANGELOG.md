# CHANGELOG

## 2026-12-30 — แยก repo และเพิ่ม OCR นำร่อง

- คัดลอก Baseline 4 ไฟล์หลักและ `app-icon.png` จาก 9AU-PORTFOLIO โดยยืนยัน SHA-256 ตรงกัน
- ตั้ง repo `CKD_Lab_Tracker` และเพิ่ม `.gitignore` สำหรับ Source, Inbox, Valid, Runtime และไฟล์ export
- เพิ่ม `LAB_TOOLS`:
  - `config.py`, `ocr_engine.py`, `warm_ocr.py`
  - `schema.py`, `parser.py`
  - `store.py`, `workflow.py`
  - `lab_monitor.py`, `lab_scan.py`, `lab_review.py`
- ใช้ OpenThai 2.2 แบบ Local พร้อม cache ตาม SHA-256 ของภาพ
- เพิ่ม canonical schema ตาม LABS ปัจจุบัน รองรับผลอายุรกรรม เคมีคลินิก/ปัสสาวะ และค่าจักษุ
- เพิ่มการประกอบบรรทัด OCR ตามแถวภาพ การซ่อมตัวอักษร O/o/I/l/S เป็นตัวเลขเฉพาะใน numeric token และการซ่อมทศนิยมที่หาย
- เพิ่มการปฏิเสธหัวตาราง Lipid, ข้อบ่งใช้ยาน้ำตาลในเลือด และ urine albumin ที่ไม่ใช่ serum albumin
- เพิ่มคิวรอตรวจ 29 กลุ่มจากภาพ 195 ภาพ โดยยังไม่อนุมัติรายการใด
- เพิ่มแท็บ OCR นำร่องในหน้าเว็บสำหรับอ่านไฟล์ที่อนุมัติแล้วแบบ read-only
- เพิ่มชุดทดสอบ synthetic 19 รายการ และตรวจ JavaScript syntax
- ตรวจหน้าเว็บด้วย Chrome headless: Dashboard เดิมและแท็บ OCR แสดงผลได้
- เพิ่ม `index.html` และ `.nojekyll` แล้ว Push ขึ้น repo `Au1uzv8/CKD_Lab_Tracker` พร้อมเปิด GitHub Pages
- เปลี่ยน `9AU-PORTFOLIO/CKD_Lab_Tracker.html` เป็น redirect ไปหน้าใหม่ ลบ CSS/JS/`ckd-data.js` เฉพาะ CKD และปรับ `SITE_MAP` โดย commit เฉพาะงาน CKD (commit `fbdbf44`)
- ตรวจ URL เดิม/ใหม่, Assets ใหม่ 200, Assets CKD เดิม 404 และหน้า Portfolio หลัก 200
- ยังไม่มีการเขียน Google Sheet
