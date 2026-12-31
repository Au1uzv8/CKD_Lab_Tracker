# AGENTS.md — CKD Lab Tracker

Project-level instructions. User-level instructions still apply.

Before starting a new session or after context loss, read [docs/CONTEXT_SUMMARY_2026-12-31.md](docs/CONTEXT_SUMMARY_2026-12-31.md) for the latest verified state, decisions and lessons. "End Topic" means create a Context Summary before context loss; it does not mean closing the conversation.

## ขอบเขต

- โปรเจกต์นี้คือ Health Tracker สำหรับ CKD/จักษุกรรม แยกจาก 9AU-PORTFOLIO
- Baseline ของหน้าเว็บคือ `CKD_Lab_Tracker.html`, CSS, JS และ `ckd-data.js` ใน repo นี้
- ระบบ OCR รอบนำร่องเป็น Local Inbox (`LAB_INBOX` → `LAB_TOOLS` → `LAB_VALID`)
- รอบนำร่องนี้ไม่มี Google Sheet write และห้ามเพิ่มโดยไม่ได้รับอนุมัติ

## ข้อห้าม

- ห้าม commit `Source/`, `LAB_INBOX/`, `LAB_VALID/`, `LAB_GENERAL_VALID/`, `LAB_UNSUPPORTED/`, `.lab_runtime/`, `assets/data/lab-ocr-approved.js`; `assets/data/ocr-general-approved.js` ได้รับอนุญาตให้เผยแพร่ตามคำสั่งผู้ใช้
- ไฟล์ใน `LAB_VALID` อาจยังไม่ถูกอนุมัติหากกลุ่มรอวันที่ ให้ยึด `pending.json`/`approved.json` เป็นสถานะจริง
- เป้าหมาย OCR คือเส้นแนวโน้ม; ให้ใช้ `priority.py` โดย `P0_CORE` เท่านั้นที่บล็อก และข้ามข้อขัดแย้งของค่าลำดับรอง
- กลุ่มที่ไม่มี `P0_CORE` ต้องเก็บถาวรใน `.lab_runtime/non_core.json` ไม่ค้างในคิวหลัก
- ข้อมูลรอบเก่าถูก Archive และ Reset แล้ว อย่านำ Runtime หรือภาพจาก `archive_old` กลับมาใช้เป็นคิวปัจจุบัน
- Batch ใหม่ทั้งหมดของวันเดียวกัน: ใช้ Batch Context ตาม `workflow.py`; ห้ามเหมารวมเมื่อพบหลายวันที่ไม่ตรงกัน
- General OCR (`general_parser.py`, `lab_general.py`) ใช้สำหรับนัดหมาย/การรักษา/การวินิจฉัย/แพ้ยา; ห้ามรวมผล Lab และ General เข้าด้วยกันโดยไม่ตั้งใจ
- General OCR Export ถูก Commit และ Auto Load ขึ้นหน้าเว็บตามคำสั่งผู้ใช้ แต่ยังห้ามเขียน Google Sheet
- ภาพ General ที่รู้จักต้องถูกย้ายจาก `LAB_INBOX` ไป `LAB_GENERAL_VALID` หลังประมวลผล; ภาพที่ข้ามไป `LAB_UNSUPPORTED`; `LAB_INBOX` ต้องว่างพร้อมรับ Batch ใหม่
- ห้ามใส่ Token, API URL, Service Account หรือภาพต้นฉบับ/ไฟล์ Lab ใน repo; General appointment bridge เป็นข้อยกเว้นที่ผู้ใช้อนุมัติ
- ห้ามใช้ชื่อไฟล์หรือชื่อโฟลเดอร์เป็นวันที่ทางการแพทย์
- Auto Verdict ต้องใช้ Context Score และ Crop Recheck ตาม `verdict.py`; ห้ามลดกฎเหลือใช้ OCR Confidence เดียว และห้ามเพิ่ม approve-all
- ห้ามใช้ Token ของ 9AU-PORTFOLIO กับข้อมูลสุขภาพ
- ห้ามรัน OCR กับภาพจริงแล้วเขียนทับ `LAB` หรือ `eGFR_Tracker`
- การซิงก์ Google Sheet ต้อง merge กับ `DB.records` ตามวันที่และแผนก ห้ามเขียน `DB.records` ทับทั้งชุด และต้องคงข้อมูลจากไฟล์เก่าที่ Sheet ไม่มี

## การทำงาน

- ใช้ bundled Python/Node ตาม README (PATH ปกติไม่มี)
- ก่อนแก้โค้ดให้ดู Baseline และข้อห้ามใน `docs/PROJECT_CONTEXT.md`
- หลังแก้ ให้รัน `unittest`, `node --check` และตรวจหน้าเว็บเมื่อแก้ HTML/CSS/JS
- อัปเดต `docs/PROJECT_CONTEXT.md`, `docs/REQUIREMENTS.md`, `docs/CHANGELOG.md` เมื่อมี milestone
- ต้องอัปเดต `docs/PILOT_RESULT.md` และ Anchor Library เมื่อกฎหรือผลลัพธ์เปลี่ยน
- งานค้างของ 9AU-PORTFOLIO ต้องไม่ถูก stage หรือ commit ปนกับงานนี้
