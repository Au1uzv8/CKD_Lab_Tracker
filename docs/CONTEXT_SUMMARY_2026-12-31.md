# Context Summary — CKD Lab Tracker (31 ธันวาคม 2026)

## Addendum — แก้ปัญหาข้อมูลไม่ครบจาก Google Sheet Sync

ผู้ใช้แจ้งว่าหน้าเว็บข้อมูลไม่ครบเมื่อเทียบกับไฟล์เก่า `Source/CKD_Lab_with_OCR/CKD_Lab_Tracker.html` และสั่งให้ผสานข้อมูลกลับมา

สาเหตุที่พบ:

- `startSheetSync()` เดิมใช้ `DB.records=records` จึงเขียนทับผล Lab เดิมทั้งหมดด้วยข้อมูลจาก Google Sheet
- ผลตาที่ไม่ได้อยู่ใน Google Sheet (3 รายการ) หายจากหน้าเว็บ และประวัติเก่าบางรายการไม่แสดง
- ข้อมูลบางส่วนอยู่ใน `localStorage` ของเบราว์เซอร์เดิม จึงไม่ปรากฏเมื่อเปิดด้วยเบราว์เซอร์หรือ origin ใหม่

สิ่งที่แก้แล้ว:

- ใช้ `mergeLabRecords()` รวมข้อมูลตามวันที่และแผนก; ค่าจาก Google Sheet ชนะเฉพาะรายการเดียวกัน และคงรายการอื่นไว้
- ใช้ `restoreLegacyDefaults()` กู้คืนข้อมูลตั้งต้นจากไฟล์เก่าเมื่อข้อมูลในเบราว์เซอร์ขาด โดยไม่ทับข้อมูลใหม่
- ข้อมูลที่ผสานได้แก่ Lab 8 รายการ ประวัติพบแพทย์ 2 รายการ การวินิจฉัย 7 รายการ ยา 9 รายการ และบันทึกรายวัน 6 รายการ
- ตรวจหน้าเว็บด้วยเบราว์เซอร์ใหม่และกับ `localStorage` ที่ข้อมูลขาด: ได้ Lab 9 รอบ (6 med + 3 eye), พบแพทย์ 5, การวินิจฉัย 9, ยา 9, บันทึกรายวัน 6, นัดหมาย 3, แพ้ยา 2
- ภาพและ Runtime ของ OCR รอบเก่ายังคงอยู่ใน Archive; ไม่ได้นำ Runtime เก่ากลับมาเป็นคิวปัจจุบัน

## วิธีใช้เอกสารนี้

อ่านเอกสารนี้ก่อนเริ่มงานต่อในเซสชันใหม่ จากนั้นอ่าน [README](../README.md) และ [PROJECT_CONTEXT](PROJECT_CONTEXT.md) สำหรับรายละเอียดสถาปัตยกรรมและคำสั่งรัน

"End Topic" ของผู้ใช้หมายถึง **ให้สร้าง Context Summary เพื่อบันทึกปัญหา การตัดสินใจ และบทเรียนก่อน Context Loss** ไม่ได้หมายถึงการปิดหรือหยุดทำงาน

## สถานะยืนยันล่าสุด

ตรวจเมื่อ 31 ธันวาคม 2026 หลัง Commit `002ea23`

- Branch `main` ตรงกับ `origin/main`
- Commit ล่าสุด: `002ea23` — `feat: publish general appointments and clear new inbox batch`
- `LAB_INBOX`: 0 ไฟล์
- `LAB_VALID`: 0 ไฟล์
- `LAB_GENERAL_VALID`: 7 ไฟล์
- `LAB_UNSUPPORTED`: 2 ไฟล์
- กลุ่ม Lab รอวันที่, pending, approved: 0
- Synthetic tests: 48 รายการผ่าน
- `node --check` ผ่าน
- GitHub Pages เผยแพร่โค้ดและ `assets/data/ocr-general-approved.js` แล้ว และหน้าเว็บจริง Auto Load นัดหมายล่วงหน้า 3 รายการ
- ยังไม่มีการเขียน Google Sheet
- ข้อมูล Lab ชุดใหม่ยังไม่เข้ามา; `LAB_VALID` ว่างเพราะข้อมูลเก่าถูก Archive และยังไม่มี Batch Lab ใหม่ผ่านการประมวลผล

ตำแหน่งข้อมูลปัจจุบัน:

| ข้อมูล | ตำแหน่ง |
|---|---|
| สถานะ OCR และรายการไฟล์ | `.lab_runtime/state.json` |
| ข้อมูล General OCR | `.lab_runtime/general.json` |
| General Export สำหรับนำเข้า | `.lab_runtime/export/general-approved.json` |
| General Bridge สำหรับหน้าเว็บ | `assets/data/ocr-general-approved.js` |
| Lab Queue | `.lab_runtime/pending.json` |
| Lab Approved | `.lab_runtime/approved.json` |
| ข้อมูลเก่าที่ Archive | `.lab_runtime/archive_old/ignore_all_2026-12-31_092415/` |

## หน้าเว็บและ Repo

- Repo: https://github.com/Au1uzv8/CKD_Lab_Tracker (public)
- หน้าเว็บ: https://au1uzv8.github.io/CKD_Lab_Tracker/CKD_Lab_Tracker.html
- URL เดิม `https://au1uzv8.github.io/9AU-PORTFOLIO/CKD_Lab_Tracker.html` เปลี่ยนเป็น redirect มายังหน้าใหม่แล้ว
- Baseline เดิมคัดลอกจาก `D:\#DEV_BOT\DSH\9AU-PORTFOLIO`; งาน CKD แยกเป็น repo นี้ ไม่ใช้ Tesseract OCR เดิมเป็นฐาน
- หน้าเว็บอ่าน Google Sheet แบบ read-only เฉพาะแท็บ `LAB` และ `eGFR_Tracker`; ยังไม่มี write-back
- `index.html` และ `.nojekyll` ตั้งค่า GitHub Pages แล้ว

## สถาปัตยกรรมและโมดูลสำคัญ

Lab Pipeline:

```text
LAB_INBOX → lab_scan.py → OCR cache → parser → pending groups
          → Context Verdict → crop recheck ถ้าจำเป็น → LAB_VALID
          → General OCR สำหรับภาพที่ไม่ใช่ Lab
          → LAB_GENERAL_VALID หรือ LAB_UNSUPPORTED
```

- `LAB_TOOLS/config.py` — path และการสร้างโฟลเดอร์ รวม `GENERAL_VALID` และ `UNSUPPORTED`
- `LAB_TOOLS/ocr_engine.py` — OpenThai 2.2 OCR และ cache SHA-256
- `LAB_TOOLS/parser.py` — parse ค่า Lab วันที่ ตัวเลข และการซ่อม OCR
- `LAB_TOOLS/verdict.py` — `context-verdict-v2` และ Auto Verdict
- `LAB_TOOLS/recheck.py` — crop แล้ว OCR ใหม่เฉพาะค่า/จุดที่ต้องตรวจ
- `LAB_TOOLS/priority.py` — `P0_CORE` เป็นตัวบล็อกคิวเท่านั้น
- `LAB_TOOLS/workflow.py` — scan inbox, batch context, approve, merge, archive และ unsupported archive
- `LAB_TOOLS/lab_general.py` — สแกน General, merge ข้อมูลเดิม, export bridge, ย้ายไฟล์ที่ประมวลผลแล้ว
- `LAB_TOOLS/general_parser.py` — parse นัดหมาย ประวัติ การรักษา การวินิจฉัย และแพ้ยา
- `LAB_TOOLS/lab_scan.py` — command เดียวสำหรับ Lab + General + ย้ายไฟล์ออกจาก Inbox
- `LAB_TOOLS/lab_review.py` — review, set-date, approve, reject, publish, rescore
- `LAB_TOOLS/lab_monitor.py` — สรุปจำนวนไฟล์และสถานะคิว
- `assets/js/CKD_Lab_Tracker.js` — UI, Google Sheet read-only sync, OCR view, General Auto Load และการรวมเข้าสู่ Dashboard

## สิ่งที่ผู้ใช้สั่งและผลลัพธ์ล่าสุด

### General OCR

ภาพหน้า medical record ถูกแยกจาก Lab และประมวลผลด้วย General OCR ผู้ใช้สั่งให้บันทึกนัดหมายและเหตุการณ์ล่วงหน้าลงแอปทันที และไม่ต้องการให้ถามยืนยันซ้ำ

ข้อมูล General สะสมปัจจุบัน:

- นัดหมายล่วงหน้า 3 รายการ
  - 7 มกราคม 2570 เวลา 07:30 · เจาะเลือด (lab)
  - 12 มกราคม 2570 เวลา 08:30 · นัดอายุรกรรม (med)
  - 25 กุมภาพันธ์ 2570 เวลา 11:00 · นัดจักษุกรรม (eye); สถานที่บางส่วนอนุมานจาก OCR ที่ขาดหาย
- ประวัติ/visit 3 รายการ
- การวินิจฉัย 2 รายการ
- แพ้ยา 2 รายการ
- ฟิลด์ในแอป: `DB.appointments`, `DB.visits`, `DB.encounters`, `DB.diagnoses`, `DB.allergies`

General Bridge ถูก Commit และเผยแพร่สาธารณะตามคำสั่งผู้ใช้ หน้าเว็บทุกโดเมนโหลด `assets/data/ocr-general-approved.js` ผ่าน `autoLoadGeneralForApp()` แล้วเรียก `loadGeneralPayload()` และ `saveGeneralOCRToApp(true)` เพื่อรวมเข้าสู่ข้อมูลใน `localStorage` และ Dashboard

ข้อจำกัด: ข้อมูล General ปัจจุบัน publish ขึ้น GitHub Pages ตามคำสั่งผู้ใช้; Lab ยังไม่ publish และยังไม่มี Google Sheet write

### การเคลียร์ Inbox

ผู้ใช้เคยตำหนิอย่างชัดเจนว่าระบบทิ้งไฟล์ไว้ใน `LAB_INBOX` หลังตรวจ และสั่งให้ภาพที่มีความสำคัญน้อย "ปล่อยผ่าน ก้าวข้ามได้" เพื่อเคลียร์พื้นที่

- ภาพ General ที่รู้จักถูกย้ายไป `LAB_GENERAL_VALID` หลังประมวลผล
- ภาพ `NO_FIELDS`/นอกขอบเขตถูกย้ายไป `LAB_UNSUPPORTED` หลังประมวลผล
- `lab_scan.py` ทำ General OCR และ archive ต่อจาก Lab ในคำสั่งเดียว
- `LAB_INBOX` ต้องเหลือ 0 ไฟล์หลังรอบประมวลผล
- รอบGeneral ล่าสุด 4 ภาพ: General 2 ภาพย้ายเข้า `LAB_GENERAL_VALID`, ภาพรายการยาและสัญญาณชีพ 2 ภาพย้ายเข้า `LAB_UNSUPPORTED`
- ก่อนหน้านั้นมี General 5 ภาพย้ายเข้า `LAB_GENERAL_VALID`; รวมเป็น 7 ไฟล์

## ปัญหาและบทเรียนจาก OCR Lab

### 1. ห้ามใช้ Tesseract เดิมเป็นความจริง

OCR เดิมในเบราว์เซอร์ทำทศนิยมหาย (`4.8` → `48`, `2.91` → `291`) และผิดพลาดบ่อย แม้ audit เดิมอ้างว่ามี 30 regression tests แต่ไม่มีการวัดความแม่นยำกับภาพจริงครบทุกภาพ จึงไม่ควรถือผล Tesseract เดิมเป็น official

### 2. ต้องประกอบแถวจากตำแหน่งข้อความ

OCR แยก label กับ value คนละคอลัมน์ ต้องใช้ row/box coordinate จับคู่ก่อน parse ไม่ใช่เรียงข้อความแล้วเดา

### 3. Reference Range ต้องผูกกับแถวก่อนหน้าเท่านั้น

ถ้าค้นช่วงอ้างอิงกว้างเกินไป ค่าอ้างอิงอาจไปติดฟิลด์ผิดตัว ต้องใช้ immediate previous row และตรวจ unit/scale

### 4. False positive ที่พบจริง

- Header `Lipid (Chol,TG,HDL,LDL) Fasting 12 Hrs.` ถูก parse เป็น HDL/LDL เท่ากับ 12
- ข้อความข้อบ่งใช้ยา `น้ำตาลในเลือด (ยาเบาหวาน) ... 2-8` กลายเป็น FBS 8
- Urine `Protein(Albumin) 2+` ถูกเข้าใจผิดเป็น serum albumin
- แนวทางแก้คือตรวจบริบทของ label, unit, specimen และตำแหน่ง ไม่ใช่ regex เดี่ยว

### 5. OCR digit confusion ต้องขึ้นกับบริบท

- `O/o → 0`, `I/l → 1`, `S/s → 5` ใช้แบบเหมารวมไม่ได้
- ตัว `O` ท้ายค่าอาจเป็น indicator/arrow เช่น BUN `40O` หมายถึง 40 ไม่ใช่ 400
- พบ extra zero artifacts เช่น `1.o015` กับ `1.O15`
- การตัดสินทศนิยมต้องใช้ unit, reference interval ของโรงพยาบาล, reporting precision, source context และ crop re-OCR ไม่ใช่นับจำนวนหลักอย่างเดียว

### 6. ค่าผิดปกติทางคลินิกไม่ใช่ OCR error

ค่าสูงหรือต่ำกว่า reference interval ไม่ได้ลดคะแนนความถูกต้องของ OCR และห้ามส่งกลับให้ตรวจเพียงเพราะค่าผิดปกติ เป้าหมายคือความถูกต้องของตัวเลขสำหรับแนวโน้ม ไม่ใช่การวินิจฉัยแทนโรงพยาบาล

### 7. วันที่ต้องมาจากเอกสารเท่านั้น

ห้ามใช้ชื่อไฟล์ screenshot, วันที่ capture, วันที่นัดหมาย หรือ snapshot date เป็นวันที่ผล Lab ถ้าไม่พบวันที่ให้คง pending ห้ามประดิษฐ์วันที่

### 8. หลาย Panel ใน Batch เดียวกันอาจเป็น Visit เดียวกัน

เมื่อได้วันที่และแผนกที่ตรงกับ Visit เดิม ให้ merge Panel เข้า Visit เดิม (`merge_history`) ไม่สร้าง visit ซ้ำ และถ้าฟิลด์เดียวกันขัดแย้งให้หยุดแทนการทับข้อมูล

### 9. Priority ทำให้คิวเล็กลง

- `P0_CORE` เท่านั้นที่บล็อก: `k`, `na`, `egfr`, `cr`, `bun`, `acr`, `p`, `a1c` และค่าจักษุสำคัญ `iop_od`, `iop_os`, `cdr_od`, `cdr_os`
- `P1_SUPPORT`: `alb`, `ca`, `hco3`, `hb` — เก็บเมื่อผ่าน; ข้อขัดแย้งไม่บล็อก
- `P2_SECONDARY`: ค่าที่เหลือ — เก็บเมื่อผ่าน; ข้อขัดแย้งข้ามได้
- กลุ่มที่ไม่มี `P0_CORE` ถูกเก็บใน `.lab_runtime/non_core.json` ไม่ค้างคิว

### 10. Context Verdict v2

คะแนนรวม:

```text
S = 0.35×OCR + 0.35×Decimal + 0.10×Scale + 0.10×Source Reference + 0.10×Binding
```

- Penalty: OCR-letter repair −0.06, decimal repair/reconstruction −0.12
- Confirm bonus: +0.03
- Threshold `AUTO_ACCEPT` = 0.90
- คะแนนนี้ใช้วัดความน่าเชื่อถือของ OCR ไม่ใช่วัดว่าผลตรวจผิดปกติหรือไม่
- External anchors: MedlinePlus, Mayo Clinic Laboratories; โรงพยาบาลภูมิพล (ช่วงอ้างอิงในแอปและ poster case report)
- ห้ามลดกฎเหลือใช้ OCR confidence เดียว และห้าม approve-all

### 11. Batch Context

- Batch ใหม่ทั้งหมดถือเป็นผลของวันเดียวกัน
- ถ้าพบวันที่ที่เชื่อถือได้อย่างน้อยหนึ่งใน Batch ให้นำไปใช้กับทุกกลุ่ม
- ถ้าพบหลายวันที่ยอดนิยมขัดกัน ให้หยุด auto-merge และรอตรวจ
- Metadata เช่น `date_source: batch_context` และ evidence ถูกเก็บไว้
- ภาพ Lab ที่ยังไม่มีวันที่สามารถย้ายเข้า `LAB_VALID` ได้หลังค่าหลักผ่าน แต่ group ต้องคงสถานะ pending date จนกว่าจะกำหนดวันที่

### 12. General OCR เป็นคนละ pipeline กับ Lab

หน้า classification: `appointment_list`, `history_list`, `treatment_detail`, `diagnosis`, `allergy` General pages ต้องไม่ถูกนำไปรวมกับ Lab และต้องไม่ถูก parse เป็น Lab fields โดยไม่ตั้งใจ นอกจากนี้ General scan ต้อง merge ข้อมูลเดิม ไม่ล้างนัดหมายเก่าเมื่อไม่มีภาพใหม่

## ปัญหาเรื่องกระบวนการทำงานและบทเรียนด้านการสื่อสาร

### 1. ความเป็นส่วนตัว

ผู้ใช้ระบุชัดเจนหลายครั้งว่าไม่มีปัญหาเรื่องความเป็นส่วนตัว หากกังวลจะแจ้งเอง ห้ามตัดสินใจแทนและห้ามขอ confirmation ซ้ำ ตัวอย่างที่ผิดพลาดในอดีตคือการไม่ publish ข้อมูลนัดหมายทั้งที่ผู้ใช้สั่ง และให้ผู้ใช้กด import เอง

### 2. Bouncing Message

ผู้ใช้ไม่ต้องการข้อความถามยืนยันหรือเด้งไปมาโดยไม่จำเป็น ต้องทำตามคำสั่งให้จบ ตรวจสอบด้วยตัวเองก่อนรายงาน และไม่ถามซ้ำในเรื่องที่ตัดสินใจแล้ว

### 3. Inbox ต้องว่างหลังทำงาน

ผู้ใช้ต้องการให้ย้ายไฟล์ที่ตรวจและบันทึกแล้วออกทันที รวมถึงภาพที่มีความสำคัญน้อยที่ข้ามได้ หากมีข้อสงสัยให้เลือกเก็บใน archive ที่เหมาะสมแทนการทิ้งไฟล์ค้างใน Inbox

### 4. "End Topic" มีความหมายเฉพาะ

ผู้ใช้ชี้แจงว่า "End Topic" หมายถึงการสร้าง Context Summary เพื่อบันทึกปัญหาและบทเรียนก่อน Context Loss ไม่ใช่การปิด conversation

## การตัดสินใจที่ล็อกไว้

1. ใช้ Baseline หน้าเว็บเดิมและแยก CKD เป็น repo ใหม่ ไม่ปนกับ 9AU-PORTFOLIO
2. Local Inbox + OpenThai 2.2 + Context Verdict + Crop Recheck + Auto Verdict
3. Google Sheet ยัง read-only; ยังไม่มี write-back
4. ใช้ Reference Range ของโรงพยาบาลภูมิพลเป็นหลัก และใช้ external anchors เป็นตัวช่วย
5. Priority ตาม `P0_CORE`; ค่าลำดับรองข้ามข้อขัดแย้งได้
6. กลุ่มที่ไม่มีค่าหลักเก็บถาวร ไม่ค้างคิว
7. Merge panel เข้า Visit เดิมเมื่อวันที่/แผนกตรง; หยุดเมื่อข้อมูลทับกัน
8. วันที่ห้ามมาจากชื่อไฟล์; ภาพไม่ทราบวันที่ต้องรอ
9. Batch เดียวกันใช้ batch date เว้นแต่หลายวันขัดกัน
10. General OCR แยกจาก Lab และ merge กับข้อมูลเดิม
11. General Bridge publish ได้ตามคำสั่งผู้ใช้; Lab bridge ยัง ignored/local
12. ห้าม commit ภาพต้นฉบับ PDF ไฟล์ OCR runtime หรือข้อมูล Lab; General appointment bridge เป็นข้อยกเว้นที่ผู้ใช้อนุมัติ
13. หลังประมวลผลต้องย้ายไฟล์ออกจาก `LAB_INBOX`: General → `LAB_GENERAL_VALID`, นอกขอบเขต → `LAB_UNSUPPORTED`
14. ไม่ตัดสินใจด้านความเป็นส่วนตัวแทนผู้ใช้ และไม่ถามยืนยันซ้ำ

## ข้อจำกัดและความเสี่ยงที่ยังเปิดอยู่

- ยังไม่มีการวัด Ground Truth accuracy ครบทุกฟิลด์กับภาพจริงทุกภาพ; AUTO_ACCEPT อิง Context และภาพที่ตรวจเทียบ
- General OCR ยังไม่มี UI แก้ไขนัดหมายที่นำเข้า และการอนุมานสถานที่จากข้อความที่ OCR ขาดหายยังต้องตรวจเมื่อมีข้อมูลครบ
- Google Sheet ยังไม่มี write-back หรือชีตพักสำหรับข้อมูลสุขภาพ
- `LAB_VALID` ว่างเพราะยังไม่มี Batch Lab ใหม่ ไม่ใช่ว่าระบบ Lab ถูกถอดออก
- งานค้างของ 9AU-PORTFOLIO ต้องไม่ถูก stage ปนกับ repo นี้

## ขั้นตอนทำงานครั้งถัดไป

1. รอ Batch ผล Lab และภาพ General ชุดใหม่จากผู้ใช้ใน `LAB_INBOX`
2. รัน:

```powershell
$py = "D:\DSH-HOME\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_scan.py"
```

3. ตรวจผล Lab, Batch Context, Auto Verdict และสรุป General OCR
4. ตรวจว่า `LAB_INBOX` = 0 และไฟล์ไปอยู่ `LAB_VALID`, `LAB_GENERAL_VALID` หรือ `LAB_UNSUPPORTED` ตามประเภท
5. ถ้า General เปลี่ยน ให้ตรวจ `assets/data/ocr-general-approved.js` และ Commit/Push ตามคำสั่งผู้ใช้
6. รัน `unittest` และ `node --check` ทุกครั้งที่แก้โค้ดหรือหน้าเว็บ
7. อัปเดต `docs/PROJECT_CONTEXT.md`, `docs/REQUIREMENTS.md`, `docs/CHANGELOG.md`, `docs/PILOT_RESULT.md` เมื่อมี milestone

คำสั่งตรวจสอบที่มีประโยชน์:

```powershell
$py = "D:\DSH-HOME\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$node = "D:\DSH-HOME\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"

& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_scan.py"
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_general.py"
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --rescore
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_monitor.py"
& $py -m unittest discover -s "D:\#DEV_BOT\CKD\tests"
& $node --check "D:\#DEV_BOT\CKD\assets\js\CKD_Lab_Tracker.js"
```

## เอกสารอ้างอิง

- [README](../README.md) — ภาพรวมโปรเจกต์ วิธีรัน และสถานะ
- [PROJECT_CONTEXT](PROJECT_CONTEXT.md) — สถาปัตยกรรมและการตัดสินใจ
- [REQUIREMENTS](REQUIREMENTS.md) — สิ่งที่ต้องทำและสถานะ
- [CHANGELOG](CHANGELOG.md) — ประวัติการเปลี่ยนแปลง
- [PILOT_RESULT](PILOT_RESULT.md) — ผลรอบนำร่องเดิมที่ Archive และ addendum ปัจจุบัน
- [AGENTS.md](../AGENTS.md) — กฎเฉพาะโปรเจกต์สำหรับ Agent
