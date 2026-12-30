# CKD Lab Tracker

Health Tracker สำหรับติดตามผลตรวจโรคไตเรื้อรังและจักษุกรรม ยึดงานออกแบบปัจจุบันจาก 9AU-PORTFOLIO เป็น Baseline และแยกออกเป็น repo ของตัวเอง

- หน้าเว็บ: https://au1uzv8.github.io/CKD_Lab_Tracker/CKD_Lab_Tracker.html
- GitHub repo: https://github.com/Au1uzv8/CKD_Lab_Tracker
- URL หลักของ repo (`/CKD_Lab_Tracker/`) จะพาไปหน้า Health Tracker โดยอัตโนมัติ
- URL เดิม `https://au1uzv8.github.io/9AU-PORTFOLIO/CKD_Lab_Tracker.html` ถูกเปลี่ยนเป็น redirect มาที่หน้าใหม่แล้ว

สถานะวันที่ 30 ธันวาคม 2026

- หน้าเว็บหลักยังอ่าน Google Sheet แบบ read-only จากแท็บ `LAB` และ `eGFR_Tracker` เหมือน Baseline เดิม
- เพิ่มแท็บ **OCR นำร่อง** ซึ่งอ่านเฉพาะไฟล์ที่ผ่านการอนุมัติบนเครื่องมาแสดงเท่านั้น
- ระบบ OCR ทำงานแบบ Local Inbox: `LAB_INBOX` → `LAB_TOOLS` → ตรวจทาน → `LAB_VALID`
- ยังไม่มีโค้ดใดเขียนกลับไปยัง Google Sheet และไม่มี Token หรือ API ของชีตอยู่ใน repo นี้
- ภาพต้นฉบับ PDF ไฟล์ OCR และผลลัพธ์ที่มีข้อมูลสุขภาพอยู่ใน `.gitignore` ทั้งหมด

## โครงสร้าง

| ตำแหน่ง | หน้าที่ |
|---|---|
| `CKD_Lab_Tracker.html` | หน้าเว็บหลักและแท็บ OCR นำร่อง |
| `index.html` | ทางเข้าที่พาไป `CKD_Lab_Tracker.html` |
| `assets/css/CKD_Lab_Tracker.css` | งานออกแบบเดิมและสไตล์ของแท็บ OCR นำร่อง |
| `assets/js/CKD_Lab_Tracker.js` | โค้ดหน้าเว็บเดิมพร้อมตัวอ่านไฟล์ OCR ที่อนุมัติแล้ว |
| `assets/data/ckd-data.js` | รายการ LABS/ADV เดิม |
| `LAB_TOOLS/` | สคริปต์ OCR และคิวตรวจทานบนเครื่อง |
| `LAB_INBOX/` | ภาพใหม่ที่รอสแกนและรอตรวจ (ไม่ commit) |
| `LAB_VALID/` | ภาพที่อนุมัติและปิดงานแล้ว (ไม่ commit) |
| `Source/` | ภาพ PDF และหลักฐาน Original (ไม่ commit) |
| `.lab_runtime/` | state, OCR cache, log และไฟล์ export (ไม่ commit) |
| `tests/` | ชุดทดสอบด้วยข้อมูลสังเคราะห์ ไม่มีข้อมูลสุขภาพจริง |
| `docs/` | Context, Requirements, Changelog และผลนำร่องแบบไม่ระบุตัวตน |

## เปิดหน้าเว็บ

เปิด `CKD_Lab_Tracker.html` ผ่านเว็บเซิร์ฟเวอร์หรือ GitHub Pages หน้าเว็บจะโหลดข้อมูลจาก Google Sheet ตาม Baseline เดิม

แท็บ **OCR นำร่อง** มีไว้ดูไฟล์ที่อนุมัติแล้วเท่านั้น:

1. กด **โหลดไฟล์อนุมัติในเครื่อง** เพื่ออ่าน `assets/data/lab-ocr-approved.js` ที่สร้างจาก `lab_review.py --publish`
2. หรือกด **นำเข้าไฟล์ JSON** แล้วเลือกไฟล์ `.lab_runtime/export/lab-ocr-approved.json`
3. ข้อมูลจะแสดงในแท็บ OCR เท่านั้น ไม่ถูกเพิ่มใน Dashboard, `localStorage` หรือ Google Sheet และจะหายเมื่อรีเฟรช

ไฟล์ `assets/data/lab-ocr-approved.js` ถูก `.gitignore` เพราะอาจมีข้อมูลสุขภาพ

## OCR นำร่องบนเครื่อง

ต้องมี Python 3.12 และ OpenThai 2.2 OCR runtime ที่ติดตั้งอยู่แล้วในเครื่อง ค่าเริ่มต้นอ้างอิงถึง `D:\#DEV_BOT\DSH\DSH-Tools\ocr` และเปลี่ยนได้ด้วย environment variable `CKD_OCR_DIR`

```powershell
$py = "D:\DSH-HOME\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"

# ดูสถานะ
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_monitor.py"

# อ่านภาพใหม่ใน LAB_INBOX เข้าคิวรอตรวจ
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_scan.py"

# ดูรายการรอตรวจ
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py"

# ดูรายละเอียดรายการ (เปลี่ยน lab-XXX เป็น ID จริงจากรายการรอตรวจ)
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --show lab-XXX

# กำหนดวันที่ตรวจจากคนตรวจ (YYYY-MM-DD) ก่อนอนุมัติรายการที่ไม่มีวันที่
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --set-date lab-XXX 2026-01-01

# ตรวจตัวเลขในภาพให้ตรงแล้วจึงอนุมัติ
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --approve lab-XXX --note "ตรวจจากภาพต้นฉบับแล้ว"

# ส่งออกเฉพาะรายการที่อนุมัติเป็น JSON, JS และ CSV
& $py "D:\#DEV_BOT\CKD\LAB_TOOLS\lab_review.py" --publish
```

ในตัวอย่างให้เปลี่ยน `lab-XXX` เป็น ID จริง และเปลี่ยน `2026-01-01` เป็นวันที่ตรวจจริงที่อ่านได้จากภาพ

ภาพของรายการที่อนุมัติจะถูกย้ายจาก `LAB_INBOX` ไป `LAB_VALID` ส่วนรายการที่ปฏิเสธหรือไม่พบค่าที่รองรับจะค้างใน `LAB_INBOX` เพื่อให้เห็นว่ายังไม่ผ่าน

### กฎของรอบนำร่อง

- วันที่ตรวจต้องมาจากข้อความในภาพ ไม่ใช้ชื่อไฟล์หรือชื่อโฟลเดอร์
- ถ้าไม่พบวันที่ ระบบต้องเว้นว่างและให้คนกำหนด ห้ามเดา
- ค่าที่อ่านได้ทุกค่าเป็นเพียง Draft ต้องตรวจทานก่อนอนุมัติ
- ค่า Confidence ต่ำ ค่าอ่านไม่ชัด ค่าที่ซ่อมทศนิยม และค่าที่อยู่นอกช่วงอ้างอิงจะถูกติดธง
- ห้ามอนุมัติด้วย Confidence อัตโนมัติ และไม่มีคำสั่ง approve-all
- `--approve` จะไม่ทำงานถ้ารายการยังไม่มีวันที่ หรือวันและแผนกซ้ำกับรายการอื่น
- `--publish` ส่งออกเฉพาะรายการที่อนุมัติแล้ว ไม่มีการเรียก Google Sheet
- ห้าม commit `Source/`, `LAB_INBOX/`, `LAB_VALID/`, `.lab_runtime/` หรือ `assets/data/lab-ocr-approved.js`

## การทดสอบ

```powershell
$py = "D:\DSH-HOME\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py -m unittest discover -s "D:\#DEV_BOT\CKD\tests" -v

$node = "D:\DSH-HOME\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
& $node --check "D:\#DEV_BOT\CKD\assets\js\CKD_Lab_Tracker.js"
```

ชุดทดสอบใช้ข้อความสังเคราะห์ ไม่มีข้อมูลผู้ป่วยจริง

## ผลนำร่องกับภาพทั้งชุด

รายละเอียดรวมอยู่ใน `docs/PILOT_RESULT.md` สรุปย่อ:

- ภาพทั้งหมด 195 ภาพ อ่านด้วย OpenThai 2.2 แบบ Local สำเร็จ 195 ภาพ ไม่มี Error
- พบตัวเลขผลตรวจที่รองรับ 36 ภาพ และรวมเป็นรายการรอตรวจ 29 กลุ่ม
- อีก 159 ภาพไม่พบตัวเลขในขอบเขตนำร่อง จึงถูกติดสถานะ `NO_FIELDS` และไม่เดาค่า
- ยังไม่มีรายการใดถูกอนุมัติหรือเขียนลง Google Sheet

## ข้อจำกัดรอบนำร่อง

- รองรับเฉพาะค่าตัวเลขของผลตรวจอายุรกรรมและค่าตาจักษุตาม schema ปัจจุบัน ยังไม่ถอดนัดหมาย ยา การวินิจฉัย หรือประวัติการรักษา
- ชุดภาพนี้ให้ผลเป็นค่าเคมีคลินิก/ปัสสาวะ ไม่พบค่าจักษุเชิงตัวเลขที่เข้า schema
- หลายหน้ามีตัวเลขแต่ไม่มีวันที่ในภาพเดียวกัน ทำให้ต้องกำหนดวันที่จากผู้ตรวจ 24 กลุ่ม
- ยังไม่ได้วัดความแม่นยำระดับทุกฟิลด์เทียบกับ Ground Truth ทั้งชุด; ตัวเลข 92 ค่าเป็น Draft ที่ต้องตรวจ
- ยังไม่มี write-back ไป Google Sheet หรือชีตพัก ตามข้อตกลงรอบแรก

## แผนถัดไป

1. ให้ผู้ตรวจยืนยันวันที่และตัวเลขใน `LAB_TOOLS` ทีละรายการ
2. ทบทวนค่าที่ถูกติดธง โดยเฉพาะค่าที่มีการซ่อมทศนิยมหรือตัวอักษรเป็นตัวเลข
3. เมื่อต้องการเชื่อมชีต ให้สร้าง Apps Script และ Token แยกสำหรับ CKD แล้วเขียนเฉพาะชีตพักก่อน
4. ขยาย parser ไปยังนัดหมาย/ยา/การวินิจฉัยในรอบถัดไป
