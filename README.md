# CKD Lab Tracker

> เริ่มเซสชันใหม่ อ่าน [Context Summary ล่าสุด](docs/CONTEXT_SUMMARY_2026-12-31.md) ก่อน เพื่อดูสถานะ ปัญหา และบทเรียนล่าสุด

Health Tracker สำหรับติดตามผลตรวจโรคไตเรื้อรังและจักษุกรรม ยึดงานออกแบบปัจจุบันจาก 9AU-PORTFOLIO เป็น Baseline และแยกออกเป็น repo ของตัวเอง

- หน้าเว็บ: https://au1uzv8.github.io/CKD_Lab_Tracker/CKD_Lab_Tracker.html
- GitHub repo: https://github.com/Au1uzv8/CKD_Lab_Tracker
- URL หลักของ repo (`/CKD_Lab_Tracker/`) จะพาไปหน้า Health Tracker โดยอัตโนมัติ
- URL เดิม `https://au1uzv8.github.io/9AU-PORTFOLIO/CKD_Lab_Tracker.html` ถูกเปลี่ยนเป็น redirect มาที่หน้าใหม่แล้ว

สถานะวันที่ 31 ธันวาคม 2026

- หน้าเว็บหลักยังอ่าน Google Sheet แบบ read-only จากแท็บ `LAB` และ `eGFR_Tracker` เหมือน Baseline เดิม
- เพิ่มแท็บ **OCR นำร่อง** ซึ่งอ่านเฉพาะไฟล์ที่ผ่าน Verdict หรืออนุมัติแล้วมาแสดง
- ระบบ OCR ทำงานแบบ Local Inbox: `LAB_INBOX` → `LAB_TOOLS` → Context Verdict → `LAB_VALID`
- ใช้ Context Verdict อัตโนมัติกับค่าตัวเลข ไม่ต้องให้มนุษย์ตรวจทุกค่า และไม่มีการเขียนกลับไปยัง Google Sheet
- การซิงก์ Google Sheet ผสานผล Lab กับประวัติเดิมตามวันที่และแผนก ไม่เขียนทับทั้งชุด; ข้อมูลตั้งต้นจากไฟล์เก่าที่ขาดจะถูกกู้คืนเมื่อเปิดหน้าเว็บ
- ภาพต้นฉบับ PDF ไฟล์ OCR และผลลัพธ์ที่มีข้อมูลสุขภาพอยู่ใน `.gitignore` ทั้งหมด
- ข้อมูลรอบเก่าทั้ง 195 ภาพถูก Archive ไป `.lab_runtime/archive_old/ignore_all_2026-12-31_092415/` แล้ว และ Reset คิว/โฟลเดอร์ทำงานให้ว่างเพื่อรอ Batch ใหม่
- General OCR อ่านภาพนัดหมาย รายละเอียดการรักษา การวินิจฉัย และแพ้ยาได้แล้ว โดยพบนัดหมายล่วงหน้า 3 รายการจาก Batch ปัจจุบัน
- ภาพ General OCR ที่ประมวลผลแล้ว 7 ไฟล์อยู่ใน `LAB_GENERAL_VALID`; ภาพยานอกขอบเขต 2 ไฟล์ถูกย้ายไป `LAB_UNSUPPORTED`; `LAB_INBOX` ว่างพร้อมรับ Batch ใหม่

## Context Verdict v2

ระบบแยก "ความถูกต้องของ OCR" ออกจาก "ผลทางคลินิก" อย่างชัดเจน ค่าที่สูงหรือต่ำกว่าช่วงอ้างอิงแต่พิมพ์ชัดและบริบทสอดคล้องจะไม่ถูกลดคะแนนเพียงเพราะผิดปกติ

หลักฐานที่ใช้:

- Reference Range และรูปแบบทศนิยมที่พิมพ์อยู่บนหน้าผลตรวจของโรงพยาบาลภูมิพล
- Reference Range ภายนอกที่เลือกใช้เป็น Anchor เช่น MedlinePlus และ Mayo Clinic Laboratories
- หน่วยของค่า (mmol/L, mg/dL, mgA/gC, mL/min, %)
- ตำแหน่งชื่อค่า ค่า และหน่วยในภาพ
- กฎซ่อมตัวอักษร OCR เช่น `O→0`, `o→0`, `l/I→1`, `S→5`
- จำนวนตำแหน่งทศนิยมที่ Hospital Profile และแหล่งอ้างอิงรองรับ
- ชุดค่าของผู้ป่วยในหน้าเดียวกัน ภาพเดียวกัน และ Visit เดียวกัน
- ถ้าคะแนนยังไม่พอหรือพบจุดทศนิยมผิดปกติ ระบบจะ Crop เฉพาะช่องค่ามาอ่านซ้ำด้วย OpenThai OCR แบบ Independent แล้วจึงให้ Verdict ใหม่

คะแนนต่อค่า:

`S = 0.35×OCR + 0.35×Decimal + 0.10×Scale + 0.10×Source Reference + 0.10×Binding`

- `AUTO_ACCEPT` เมื่อคะแนน ≥ 0.90 และไม่มีข้อขัดแย้งค้างอยู่
- `UNRESOLVED` เมื่อประเมินซ้ำกับ Crop OCR แล้วยังไม่มีข้อยุติจริง ๆ เท่านั้น
- กลุ่มที่ทุกค่าผ่าน Verdict และมีวันที่ชัดเจนจะถูกอนุมัติอัตโนมัติและย้ายภาพเข้า `LAB_VALID`
- กลุ่มที่ทุกค่าผ่าน Verdict แต่ยังไม่มีวันที่ จะย้ายภาพเข้า `LAB_VALID` แล้วเช่นกัน แต่กลุ่มยังค้างในคิวรอวันที่และยังไม่ถือว่าอนุมัติ
- กลุ่มที่ไม่มีวันที่ในภาพจะยังรอวันที่อยู่ เพราะวันที่เป็นข้อเท็จจริงแยกจากความแม่นยำ OCR และห้ามเดาจากชื่อไฟล์

### Priority ของแนวโน้ม

วัตถุประสงค์ของ OCR รอบนี้คือช่วยดูเส้นแนวโน้ม ไม่ใช่แทนผลอย่างเป็นทางการของโรงพยาบาล จึงให้เฉพาะค่าหลักของโรคเป็นตัวกำหนดว่ากลุ่มยังต้องค้างหรือไม่

| ระดับ | ค่า | ผลต่อคิว |
|---|---|---|
| `P0_CORE` | `k`, `na`, `egfr`, `cr`, `bun`, `acr`, `p`, `a1c` และค่าตา `iop_od`, `iop_os`, `cdr_od`, `cdr_os` | ต้องผ่าน Verdict และมีวันที่จึงจะจบงาน |
| `P1_SUPPORT` | `alb`, `ca`, `hco3`, `hb` | เก็บไว้เมื่อผ่าน; ถ้าขัดแย้งจะไม่บล็อกความครบของเส้นแนวโน้มหลัก |
| `P2_SECONDARY` | `uric`, `fbs`, `chol`, `tg`, `hdl`, `ldl`, `upro`, `uph`, `usg` และค่าตาอื่นที่ไม่ใช่ค่าหลัก | เก็บไว้เมื่อผ่าน; ถ้าขัดแย้งจะถูกข้ามไม่ให้ค้าง |

กลุ่มที่ไม่มีค่า `P0_CORE` เลยจะถูกย้ายไปเก็บถาวรใน `.lab_runtime/non_core.json` และไม่นับเป็นงานค้างในคิวหลัก ภาพของกลุ่มนั้นยังคงอยู่ใน `LAB_VALID`

### Hospital และ External Anchors

| รายการ | Hospital Context ที่พบ | External Anchor | แหล่ง |
|---|---|---|---|
| Potassium | 3.5–5.1 mmol/L; ปกติ 1 ตำแหน่ง | 3.7–5.2 mmol/L | [MedlinePlus CMP](https://medlineplus.gov/ency/article/003468.htm), [Bhumibol case report](https://apcrrt2025.com/media/abstract-presentation/poster/Poster-P-52%20(RA-P-004).pdf) |
| Sodium | 135–145 mmol/L; จำนวนเต็ม | 135–145 mmol/L | [MedlinePlus CMP](https://medlineplus.gov/ency/article/003468.htm), [Bhumibol case report](https://apcrrt2025.com/media/abstract-presentation/poster/Poster-P-52%20(RA-P-004).pdf) |
| Creatinine | 0.51–0.95 mg/dL; mg/dL ใช้ 2 ตำแหน่ง | 0.6–1.3 mg/dL; Mayo แนะนำ 2 ตำแหน่งสำหรับ mg/dL และจำนวนเต็มสำหรับ SI | [MedlinePlus CMP](https://medlineplus.gov/ency/article/003468.htm), [Mayo](https://test.mayocliniclabs.com/test-catalog/overview/48216), [Bhumibol case report](https://apcrrt2025.com/media/abstract-presentation/poster/Poster-P-05%20(EO-P-013).pdf) |
| eGFR | ≥60; พบรายงาน 2 ตำแหน่งใน Lab นี้ | 90–120 mL/min/1.73m² ในคนทั่วไป; Mayo แนะนำจำนวนเต็ม | [MedlinePlus GFR](https://medlineplus.gov/ency/article/007305.htm), [Mayo](https://test.mayocliniclabs.com/test-catalog/overview/48216) |
| HbA1c | <5.7%; 1 ตำแหน่ง | <5.7%; 1 ตำแหน่ง | [MedlinePlus A1C](https://medlineplus.gov/ency/article/003640.htm) |
| Urine ACR | 0–20 mgA/gC; จำนวนเต็ม | <30 mg/g | [MedlinePlus Microalbuminuria](https://medlineplus.gov/ency/article/003591.htm) |
| USG | 1.003–1.03; 3 ตำแหน่ง | ใช้ Hospital Context เป็นหลัก | Hospital app screenshots |
| Albumin | 3.5–5.5 g/dL; 1 ตำแหน่ง | 3.4–5.4 g/dL | [MedlinePlus CMP](https://medlineplus.gov/ency/article/003468.htm) |
| Calcium | 8.4–10.2 mg/dL; 1–2 ตำแหน่ง | 8.5–10.2 mg/dL | [MedlinePlus CMP](https://medlineplus.gov/ency/article/003468.htm) |
| BUN | 6–20 mg/dL; จำนวนเต็ม | 6–20 mg/dL | [MedlinePlus CMP](https://medlineplus.gov/ency/article/003468.htm) |

ช่วง Hospital Context มาจากหน้าผลตรวจของโรงพยาบาลภูมิพลที่ใช้ใน Pilot และบางช่วงได้รับการสนับสนุนจากรายงานผู้ป่วยที่ตีพิมพ์ของโรงพยาบาล ไม่ใช่คู่มือปฏิบัติการอย่างเป็นทางการของโรงพยาบาลทุกเวอร์ชัน ค่ารายการอื่นอยู่ใน [anchors.py](LAB_TOOLS/anchors.py) พร้อม URL และวันที่สืบค้น

## โครงสร้าง

| ตำแหน่ง | หน้าที่ |
|---|---|
| `CKD_Lab_Tracker.html` | หน้าเว็บหลักและแท็บ OCR นำร่อง |
| `index.html` | ทางเข้าที่พาไป `CKD_Lab_Tracker.html` |
| `assets/js/CKD_Lab_Tracker.js` | โค้ดหน้าเว็บและตัวอ่านไฟล์ OCR ที่อนุมัติแล้ว |
| `LAB_TOOLS/` | OCR, Anchors, Verdict, Crop Recheck และ Workflow บนเครื่อง |
| `LAB_INBOX/` | ภาพใหม่ ภาพที่มีค่าติด unresolved และภาพ `NO_FIELDS` นอกขอบเขต (ไม่ commit) |
| `LAB_VALID/` | ภาพที่ผ่านค่าทุกตัวแล้ว ไม่ว่าจะอนุมัติแล้วหรือยังรอวันที่ (ไม่ commit) |
| `LAB_GENERAL_VALID/` | ภาพ General OCR ที่ประมวลผลแล้วและย้ายออกจาก Inbox (ไม่ commit) |
| `LAB_UNSUPPORTED/` | ภาพที่ตรวจแล้วแต่ข้ามเพราะอยู่นอกขอบเขตความสำคัญ (ไม่ commit) |
| `Source/` | ภาพ PDF และหลักฐาน Original (ไม่ commit) |
| `.lab_runtime/` | state, cache, log, backup, archive ของกลุ่มนอกแนวโน้มหลัก และ export (ไม่ commit) |
| `tests/` | ชุดทดสอบด้วยข้อมูลสังเคราะห์ ไม่มีข้อมูลสุขภาพจริง |
| `docs/` | Context, Requirements, Changelog และผลนำร่องแบบไม่ระบุตัวตน |

## เปิดหน้าเว็บ

เปิด `CKD_Lab_Tracker.html` ผ่านเว็บเซิร์ฟเวอร์หรือ GitHub Pages หน้าเว็บจะโหลดข้อมูลจาก Google Sheet ตาม Baseline เดิม

แท็บ **OCR นำร่อง** ใช้ดูไฟล์ที่ผ่าน Verdict แล้วเท่านั้น:

1. กด **โหลดไฟล์อนุมัติในเครื่อง** เพื่ออ่าน `assets/data/lab-ocr-approved.js` ที่สร้างจาก `lab_review.py --publish`
2. หรือกด **นำเข้าไฟล์ JSON** แล้วเลือกไฟล์ `.lab_runtime/export/lab-ocr-approved.json`
3. ข้อมูลจะแสดงในแท็บ OCR เท่านั้น ไม่ถูกเพิ่มใน Dashboard, `localStorage` หรือ Google Sheet และจะหายเมื่อรีเฟรช

## OCR นำร่องบนเครื่อง

ต้องมี Python 3.12 และ OpenThai 2.2 OCR runtime ที่ติดตั้งอยู่แล้วในเครื่อง ค่าเริ่มต้นอ้างอิงถึง `D:\#DEV_BOT\DSH\DSH-Tools\ocr` และเปลี่ยนได้ด้วย environment variable `CKD_OCR_DIR`

```powershell
$py = "D:\DSH-HOME\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"

# ดูสถานะ
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_monitor.py"

# อ่านภาพใหม่ + Context Verdict + Auto Approve รายการที่พร้อม
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_scan.py"

# ให้คะแนน/ประเมินซ้ำ Draft เดิม และ Auto Approve รายการที่พร้อม
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --rescore

# ดูรายการที่ยังรออยู่
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py"

# ดูรายละเอียดรายการ
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --show lab-XXX

# กำหนดวันที่ตรวจจากคนตรวจ (YYYY-MM-DD) แล้วระบบจะ Auto Verdict ต่อทันที
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --set-date lab-XXX 2026-01-01

# อนุมัติด้วยมือเฉพาะรายการที่ยัง unresolved (ไม่ใช่ขั้นตอนปกติ)
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --approve lab-XXX --note "ตรวจจากภาพต้นฉบับแล้ว"

# ส่งออกเฉพาะรายการที่อนุมัติเป็น JSON, JS และ CSV
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --publish
```

เปลี่ยน `lab-XXX` เป็น ID จริง และเปลี่ยน `2026-01-01` เป็นวันที่ตรวจจริงจากภาพ

ถ้าวันที่และแผนกที่กำหนดตรงกับ Visit ที่อนุมัติแล้ว ระบบจะรวม Panel ของกลุ่มนั้นเข้ากับ Visit เดิมโดยตรง ไม่สร้างรายการซ้ำและไม่ต้องย้ายภาพซ้ำ ถ้ามีค่าของฟิลด์เดียวกันขัดแย้งกัน ระบบจะหยุดและแจ้ง Error เพื่อไม่ให้ทับข้อมูลเดิม

## General OCR: นัดหมาย การรักษา การวินิจฉัย และแพ้ยา

ภาพที่ไม่ใช่ผล Lab แต่เป็นหน้าการวินิจฉัย รายละเอียดการรักษา นัดหมาย และแพ้ยา ถูกแยกออกจาก Lab Pipeline และประมวลผลด้วย General OCR

```powershell
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_general.py"
```

ผลลัพธ์จะถูกบันทึกเป็น `.lab_runtime/general.json`, `.lab_runtime/export/general-approved.json` และ `assets/data/ocr-general-approved.js` โดยไม่เขียน Google Sheet ตามคำสั่งผู้ใช้ ไฟล์ `ocr-general-approved.js` ถูก Commit และเผยแพร่บน GitHub Pages เพื่อให้นัดหมายแสดงบนหน้าเว็บอัตโนมัติ

การนำนัดหมายเข้าสู่แอป:

1. เปิดหน้าเว็บ ระบบจะโหลด `assets/data/ocr-general-approved.js` และรวมนัดหมาย/เหตุการณ์เข้าสู่ Dashboard และ `localStorage` ให้เอง
2. หากต้องการนำเข้าไฟล์ชุดใหม่เอง ใช้ปุ่ม **นำเข้านัดหมายจาก OCR** ที่การ์ดนัดหมาย หรือปุ่มในแท็บ **OCR นำร่อง**

`lab_scan.py` จะเรียก General OCR ย้ายภาพประเภทนัดหมาย/การรักษา/การวินิจฉัย/แพ้ยาที่ประมวลผลแล้วออกจาก `LAB_INBOX` ไป `LAB_GENERAL_VALID` และย้ายภาพที่ข้ามไป `LAB_UNSUPPORTED` โดยอัตโนมัติ

ข้อมูล General OCR ถูกเผยแพร่ตามคำสั่งผู้ใช้ แต่ยังไม่มีการเขียน Google Sheet

## กฎของ Context Verdict

- วันที่ตรวจต้องมาจากข้อความในภาพ ไม่ใช้ชื่อไฟล์หรือชื่อโฟลเดอร์
- ถ้า Batch ใหม่มีวันที่ชัดเจนแม้เพียงบรรทัดเดียว ระบบใช้วันที่นั้นกับทุกกลุ่มใน Batch เดียวกัน (Batch Context)
- ถ้าพบหลายวันที่ไม่ตรงกันใน Batch เดียวกัน ระบบจะไม่เหมารวมอัตโนมัติ
- ถ้าไม่พบวันที่เลยใน Batch ระบบต้องเว้นว่างและให้คนกำหนด ห้ามเดา
- ค่า Confidence ต่ำอย่างเดียวไม่ทำให้ต้องตรวจอีกต่อไป แต่จะลดคะแนนตามน้ำหนัก
- O/o/I/l/S ใน numeric token ถูกซ่อมตามบริบทและหักคะแนนเล็กน้อย
- จุดทศนิยมที่ต้องเดาหรือผิดตำแหน่งจะไม่ถูก Auto Accept จนกว่าจะประเมิน Crop OCR ซ้ำหรือมีหลักฐานชัดเจน
- ค่าที่อยู่นอกช่วง Reference Range ยังถือว่า OCR ถูกต้องได้ หากหน่วย จำนวนทศนิยม และข้อความในภาพสอดคล้อง
- ภาพของกลุ่มที่ทุกค่าผ่าน Verdict จะถูกย้ายเข้า `LAB_VALID` ทันที แม้กลุ่มยังรอวันที่ก็ตาม ไฟล์ใน `LAB_VALID` จึงยังไม่เท่ากับอนุมัติแล้วเสมอไป ให้ตรวจสถานะใน `pending.json` ด้วย
- เฉพาะค่าลำดับ `P0_CORE` เท่านั้นที่ทำให้กลุ่มค้างในคิว; ข้อขัดแย้งของ `P1_SUPPORT` และ `P2_SECONDARY` ไม่บล็อกแนวโน้มหลัก
- `--set-date` ของกลุ่มที่ตรงกับ Visit เดิมจะรวมฟิลด์ที่เสริมกันเข้ากับ Visit นั้น; ถ้าค่าเดียวกันขัดแย้งกันจะไม่รวมอัตโนมัติ
- ค่าที่ขัดแย้งกันจริง ๆ จะไม่ถูกเลือกข้างอัตโนมัติ ระบบจะเก็บไว้เป็น `UNRESOLVED` ให้ประเมินเพิ่ม
- ไม่มี approve-all และไม่มีการเขียน Google Sheet
- ห้าม commit `Source/`, `LAB_INBOX/`, `LAB_VALID/`, `.lab_runtime/` หรือ `assets/data/lab-ocr-approved.js`

## การทดสอบ

```powershell
$py = "D:\DSH-HOME\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py -m unittest discover -s "D:\#DEV_BOT\CKD\tests" -v

$node = "D:\DSH-HOME\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
& $node --check "D:\#DEV_BOT\CKD\assets\js\CKD_Lab_Tracker.js"
```

ชุดทดสอบใช้ข้อความสังเคราะห์ ไม่มีข้อมูลผู้ป่วยจริง

## ผล Context Verdict รอบก่อน (Archived)

ผลด้านล่างเป็นของรอบเก่าที่ถูก Ignore และ Archive แล้ว ไม่ใช่คิวปัจจุบัน สถานะทำงานปัจจุบันคือ `LAB_INBOX` ว่าง, `LAB_VALID` ว่าง, คิวรอ 0 และ approved 0

- ค่าทั้ง 92 ค่าได้ `AUTO_ACCEPT`
- ประเมิน Crop OCR ซ้ำ 4 ค่า และมี 1 ค่าที่ได้ค่าถูกต้องจากภาพหลังประเมินซ้ำ
- ไม่มีค่าที่เป็น `UNRESOLVED`
- อนุมัติอัตโนมัติ 5 กลุ่ม จาก 5 กลุ่มที่มีวันที่ชัดเจน และย้ายภาพ 8 ไฟล์เข้า `LAB_VALID`
- อีก 24 กลุ่มมีค่า AUTO_ACCEPT ทั้งหมดแต่ไม่มีวันที่ในภาพ จึงย้ายภาพเข้า `LAB_VALID` แล้วเพื่อแยกงานด้านค่าออกจากงานด้านวันที่
- หลังใช้ Priority เหลือกลุ่มที่มีค่าหลักและรอวันที่เพียง 16 กลุ่ม (ภาพ 19 ไฟล์) ส่วนอีก 8 กลุ่มที่ไม่มีค่าหลักถูกเก็บถาวรใน `.lab_runtime/non_core.json` (ภาพ 9 ไฟล์) และไม่ค้างในคิว
- `LAB_INBOX` เหลือเฉพาะ 159 ภาพ `NO_FIELDS` ที่อยู่นอกขอบเขตนำร่อง
- คะแนน Context อยู่ในช่วง 0.902–1.000 และไม่มีการเขียน Google Sheet

รายละเอียดรวมอยู่ใน [PILOT_RESULT.md](docs/PILOT_RESULT.md)

## ข้อจำกัดรอบนำร่อง (historical)

- รองรับเฉพาะค่าตัวเลขของผลตรวจอายุรกรรมและค่าจักษุตาม schema ปัจจุบัน ยังไม่ถอดนัดหมาย ยา การวินิจฉัย หรือประวัติการรักษา
- ชุดภาพนี้ให้ผลเป็นค่าเคมีคลินิก/ปัสสาวะ ไม่พบค่าจักษุเชิงตัวเลขที่เข้า schema
- 16 กลุ่มที่มีค่าหลักยังไม่มีวันที่ในภาพเดียวกันในรอบเก่า ทั้งหมดถูก Archive แล้วพร้อมข้อมูลเก่าอื่น
- 8 กลุ่มที่ไม่มีค่าหลักถูกเก็บถาวรในรอบเก่าและถูก Archive ตามไปด้วย
- ยังไม่ได้วัด Ground Truth accuracy ครบทุกฟิลด์กับภาพทุกภาพ; ผล AUTO_ACCEPT มาจาก Context และภาพที่ตรวจเทียบ
- ยังไม่มี write-back ไป Google Sheet หรือชีตพัก

## แผนถัดไป

1. รอ Batch ผล Lab ใหม่ทั้งหมดของวันเดียวกันใน `LAB_INBOX`
2. รัน `lab_scan.py` ระบบจะใช้ Batch Context กำหนดวันที่ร่วม แล้วจึง Context Verdict ตาม Priority
3. ถ้าพบหลายวันที่ไม่ตรงกัน ระบบจะไม่เหมารวมและรอตรวจวันที่
4. เมื่อต้องการเชื่อมชีต ให้สร้าง Apps Script และ Token แยกสำหรับ CKD แล้วเขียนเฉพาะชีตพักก่อน
