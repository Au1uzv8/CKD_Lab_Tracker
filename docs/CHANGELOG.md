# CHANGELOG

## 2026-12-31 — ผสานข้อมูล Lab เก่าและข้อมูล Google Sheet โดยไม่ทับประวัติเดิม

- พบสาเหตุข้อมูลไม่ครบ: `startSheetSync()` เขียน `DB.records` ทับข้อมูล Lab เดิมทั้งชุด ทำให้ผล Lab ตาหายและประวัติย้อนหลังบางช่วงหาย
- เปลี่ยนเป็น `mergeLabRecords()` รวมข้อมูลตามวันที่และแผนก โดยค่าจาก Google Sheet ใช้กับรายการเดียวกัน ขณะที่รายการอื่นยังคงอยู่
- เพิ่ม `restoreLegacyDefaults()` กู้คืนข้อมูลจากชุดเริ่มต้นของไฟล์เก่าเมื่อข้อมูลในเบราว์เซอร์ขาด ได้แก่ Lab 8 รายการ ประวัติพบแพทย์ 2 รายการ การวินิจฉัย 7 รายการ ยา 9 รายการ และบันทึกรายวัน 6 รายการ โดยไม่ทับข้อมูลใหม่ที่มีอยู่
- หน้าเว็บโหลดไฟล์ JS เวอร์ชันใหม่ด้วย query string เพื่อลดปัญหาไฟล์เก่าค้างใน cache
- ภาพและ Runtime ของ OCR รอบเก่ายังคงอยู่ใน Archive; รอบนี้ผสานเฉพาะข้อมูลที่ฝังอยู่ในไฟล์เก่าและข้อมูลที่หน้าเว็บใช้อยู่

## 2026-12-31 — Context Summary สำหรับส่งต่อเซสชัน

- เพิ่ม `docs/CONTEXT_SUMMARY_2026-12-31.md` สรุปสถานะ ปัญหา การตัดสินใจ และบทเรียนก่อน Context Loss
- เพิ่มจุดอ้างอิง Context Summary ใน `README.md`, `AGENTS.md` และ `docs/PROJECT_CONTEXT.md`
- ระบุความหมายของ "End Topic" ว่าคือการทำ Context Summary ไม่ใช่การปิดบทสนทนา

## 2026-12-31 — เผยแพร่นัดหมายอัตโนมัติและเคลียร์ Inbox รอบใหม่

- ประมวลผลภาพใหม่ 4 ภาพใน `LAB_INBOX`: General Record 2 ภาพย้ายไป `LAB_GENERAL_VALID`; ภาพยานอกขอบเขต 2 ภาพย้ายไป `LAB_UNSUPPORTED`
- `LAB_INBOX` กลับมาเป็น 0 ไฟล์หลังรอบใหม่
- ตามคำสั่งผู้ใช้ ให้ Commit `assets/data/ocr-general-approved.js` และ Auto Load จากทุกโดเมน รวมถึง GitHub Pages
- หน้าเว็บแสดง upcoming appointments 3 รายการโดยไม่ต้องกดนำเข้าซ้ำ
- General OCR Merge ข้อมูลเดิมกับ Batch ใหม่; ปัจจุบันมี upcoming appointments 3, visits 3, diagnoses 2, allergies 2
- Synthetic tests เพิ่มเป็น 48 รายการ
- ยังไม่มีการเขียน Google Sheet

## 2026-12-31 — Auto Save นัดหมายและเคลียร์ภาพ General ออกจาก Inbox

- เพิ่ม `GENERAL_VALID` และย้ายภาพ General OCR 5 ไฟล์จาก `LAB_INBOX` ไป `LAB_GENERAL_VALID`
- `LAB_INBOX` กลับมาเป็น 0 ไฟล์พร้อมรับ Batch ใหม่
- หน้าเว็บ Auto Load `ocr-general-approved.js` และบันทึกนัดหมาย/เหตุการณ์ลง `localStorage` อัตโนมัติเมื่อเปิดจาก `file:` หรือ `localhost`
- หน้า GitHub Pages สาธารณะยังต้องกดนำเข้า JSON หนึ่งครั้งต่อเบราว์เซอร์ เนื่องจากไม่ Commit ข้อมูลสุขภาพ
- `lab_scan.py` เรียก General OCR และย้ายไฟล์ General ที่ประมวลผลแล้วออกจาก Inbox อัตโนมัติ
- ข้อมูล General เดิมถูก Merge เก็บไว้เมื่อมี Batch ใหม่; ไม่ล้างนัดหมายเดิมเมื่อไม่พบหน้า General ใหม่
- Synthetic tests ผ่าน 47 รายการ
- ยังไม่มีการเขียน Google Sheet

## 2026-12-31 — General OCR สำหรับนัดหมาย การรักษา การวินิจฉัย และแพ้ยา

- เพิ่ม `general_parser.py` และ `lab_general.py` สำหรับภาพ General Medical Record
- แยกหน้า `appointment_list`, `history_list`, `treatment_detail`, `diagnosis` และ `allergy` ได้
- Batch ปัจจุบัน 5 ภาพ: upcoming appointments 3, visits 3, diagnoses 1, allergies 2
- เพิ่ม `ocr-general-approved.js` และ `general-approved.json` ใน Local Runtime โดยไม่ Commit
- เพิ่มการ์ด General OCR ในแท็บ OCR นำร่อง และปุ่ม “นำเข้านัดหมายจาก OCR” ที่การ์ดนัดหมายล่วงหน้า
- นำเข้าข้อมูลเป็น `DB.appointments`, `DB.visits`, `DB.encounters`, `DB.diagnoses`, `DB.allergies` และเก็บใน `localStorage` เท่านั้น
- เพิ่มชุดทดสอบ General Parser รวมเป็น 47 รายการ
- ยังไม่มีการเขียน Google Sheet

## 2026-12-31 — Archive รอบเก่า, Reset ระบบ และ Batch Context

- ตามการตัดสินใจแบบ A: Archive ข้อมูลเก่าทั้ง 195 ภาพ (INBOX 159 + VALID 36), Runtime, Cache, Export และไฟล์ Approved JS ไป `.lab_runtime/archive_old/ignore_all_2026-12-31_092415/`
- Reset `LAB_INBOX`, `LAB_VALID`, `pending`, `approved`, `non_core`, `state` และไฟล์แสดงผล Approved เดิมเป็น 0 ทั้งหมด
- เพิ่ม Batch Context: ถ้า Batch ใหม่มีวันที่ชัดเจนแม้ภาพเดียว ใช้กับทุกกลุ่มใน Batch; ถ้าพบหลายวันที่ไม่ตรงกันจะไม่เหมารวม
- รองรับหลาย Panel ของวันที่เดียวกันโดยรวมเข้ากับ Visit เดียวและไม่ปฏิเสธเพราะมีรายการค้างวันเดียวกัน
- เพิ่มชุดทดสอบเป็น 41 รายการ
- ข้อมูลใน `PILOT_RESULT.md` ถูกระบุว่าเป็นผลรอบเก่า (Archived) ไม่ใช่คิวปัจจุบัน
- ยังไม่มีการเขียน Google Sheet

## 2026-12-31 — รวม Panel เมื่อวันที่ตรงกับ Visit เดิม

- `set_group_date` ไม่ปฏิเสธวันที่ที่ตรงกับ Visit ที่อนุมัติแล้ว แต่จะรวมฟิลด์ของ Panel เข้ากับ Visit เดิม
- ถ้าฟิลด์เดียวกันมีค่าขัดแย้งกัน ระบบหยุดและแจ้ง Error ไม่ทับข้อมูลเดิม
- เพิ่ม `merge_history` และ Audit ใน state ว่า Panel ใดถูกรวมเข้า Visit ใด
- เพิ่มชุดทดสอบเป็น 39 รายการ
- ยังไม่มีการเขียน Google Sheet

## 2026-12-31 — Priority ของเส้นแนวโน้ม

- เพิ่ม `priority.py` กำหนด `P0_CORE`, `P1_SUPPORT`, `P2_SECONDARY`
- `P0_CORE` อิง KEY_LAB_ORDER ของแอป (`k`, `na`, `egfr`, `cr`, `bun`, `acr`, `p`) บวก `a1c` และค่าตา `iop`/`cdr`
- เฉพาะ `P0_CORE` ที่ทำให้กลุ่มค้างหรือไม่ผ่าน; ข้อขัดแย้งของค่าลำดับรองถูกข้ามและไม่บล็อกเส้นแนวโน้ม
- กลุ่มที่ไม่มี `P0_CORE` เก็บถาวรใน `.lab_runtime/non_core.json` และไม่ค้างในคิวหลัก
- คิวคงเหลือลดจาก 24 กลุ่มเป็น 16 กลุ่ม; 8 กลุ่มถูกเก็บถาวร; `LAB_VALID` ยังมี 36 ภาพ และ `LAB_INBOX` เหลือ 159 ภาพ `NO_FIELDS`
- เพิ่มชุดทดสอบเป็น 38 รายการ
- ยังไม่มีการเขียน Google Sheet

## 2026-12-31 — แยกไฟล์ผ่านค่าแล้วออกจาก LAB_INBOX

- เปลี่ยนการย้ายไฟล์เป็นย้ายทันทีเมื่อทุกค่าในกลุ่มได้ `AUTO_ACCEPT` แม้กลุ่มยังรอวันที่
- `LAB_VALID` จึงมีทั้งภาพที่อนุมัติแล้วและภาพของกลุ่มที่ผ่านค่าแต่ยังรอวันที่; สถานะอนุมัติยังยึด `pending.json` และ `approved.json`
- ถ้ากลุ่มที่รอวันที่ถูกปฏิเสธ ระบบย้ายภาพกลับเข้า `LAB_INBOX`
- `LAB_INBOX` เหลือเฉพาะภาพ `NO_FIELDS` นอกขอบเขตและภาพที่ยังมีค่าที่เป็น unresolved
- ย้ายภาพ 28 ไฟล์ของ 24 กลุ่มที่รอวันที่เข้า `LAB_VALID`; ตอนนี้ VALID มี 36 ไฟล์ และ INBOX เหลือ 159 ไฟล์
- เพิ่มชุดทดสอบเป็น 32 รายการ
- ยังไม่มีการเขียน Google Sheet

## 2026-12-31 — Context Verdict v2 และ Auto Approve

- เพิ่ม `anchors.py` เก็บ Hospital Context ของโรงพยาบาลภูมิพล, External Anchors, จำนวนทศนิยมที่รองรับ และแหล่งอ้างอิง
- เพิ่ม `verdict.py` ให้คะแนน `OCR 0.35 + Decimal 0.35 + Scale 0.10 + Source Reference 0.10 + Binding 0.10`
- แยก Clinical Flag ออกจาก OCR Accuracy แล้ว; ค่าที่ผิดปกติแต่ชัดเจนไม่ถูกลดคะแนน
- เพิ่ม `recheck.py` สำหรับ Crop เฉพาะช่องค่ามาอ่านซ้ำด้วย OpenThai OCR และประเมินใหม่
- รองรับ O→0, o→0, I/l→1 และ S→5 ตามบริบทของ numeric token โดยไม่เหมารวมตัวอักษรท้ายค่า
- เพิ่ม Auto Verdict และ Auto Approve กลุ่มที่ทุกค่าผ่านกับวันที่ชัดเจน
- ลบการบังคับให้มนุษย์ตรวจทุกค่า; เหลือ `UNRESOLVED` เฉพาะข้อขัดแย้งจริง
- ปรับ `lab_scan.py`, `lab_review.py` และหน้าเว็บให้แสดง Verdict/Crop Reassessment
- ประเมิน Draft 92 ค่า: `AUTO_ACCEPT` 92, Crop Recheck 4, แก้ค่า 1, Auto Approve 5 กลุ่ม, รอวันที่ 24 กลุ่ม
- เพิ่มชุดทดสอบ Synthetic รวมเป็น 31 รายการ
- ยังไม่มีการเขียน Google Sheet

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
