# ผลนำร่อง OCR และ Context Verdict — ชุดภาพ 195 ภาพ

อัปเดต 31 ธันวาคม 2026 · ข้อมูลสรุปแบบไม่ระบุตัวตน

> สถานะทำงานปัจจุบัน: ผู้ใช้เลือก Ignore ข้อมูลเก่าทั้งหมด ภาพ 195 ภาพและ Runtime เดิมถูก Archive ไป `.lab_runtime/archive_old/ignore_all_2026-12-31_092415/` แล้ว คิว `LAB_INBOX`, `LAB_VALID`, pending และ approved ถูก Reset เป็น 0 ทั้งหมด ตัวเลขในเอกสารนี้เป็นผลของรอบเก่าเพื่อการตรวจสอบย้อนหลังเท่านั้น

## Batch ปัจจุบัน (General OCR 31 ธันวาคม 2026)

- รอบล่าสุดมีภาพใหม่ 4 ภาพ: หน้า General Record 2 ภาพ และภาพยานอกขอบเขต 2 ภาพ; LAB Scanner พบ Lab fields 0 ค่า
- General OCR สะสม upcoming appointments 3 รายการ, visits 3 รายการ, diagnoses 2 รายการ และ allergies 2 รายการ
- ข้อมูลถูกส่งออกเป็น Local Export และ `assets/data/ocr-general-approved.js` ถูก Commit/Auto Load ขึ้นหน้าเว็บตามคำสั่งผู้ใช้ โดยไม่เขียน Google Sheet
- ตำแหน่งข้อมูล: `.lab_runtime/general.json` และ `.lab_runtime/export/general-approved.json`
- ภาพ General ที่ประมวลผลแล้วสะสม 7 ไฟล์ใน `LAB_GENERAL_VALID`; ภาพนอกขอบเขต 2 ไฟล์อยู่ใน `LAB_UNSUPPORTED`; `LAB_INBOX` ว่างพร้อมรับ Batch ใหม่
- หน้าเว็บ Auto Load และบันทึกนัดหมายเข้าสู่ Dashboard จากทุกโดเมน รวมถึง GitHub Pages

## ขอบเขตและโมเดล

- ภาพหน้าจอ medical record จำนวน 195 ภาพจาก Source/2026-10-07_Screenshot
- OCR: OpenThai 2.2 OCR Text (OpenVINO) แบบ Local
- Verdict: `context-verdict-v2`
- Hospital context: โรงพยาบาลภูมิพลจาก Reference Range ที่พิมพ์ในภาพผลตรวจ
- External anchors: MedlinePlus, Mayo Clinic Laboratories, published Bhumibol Hospital case reports
- Google Sheet write: 0 ครั้ง
- ไม่มีการอนุมัติโดยมนุษย์ในรายการที่ Context Verdict ผ่านเกณฑ์

## ผลการอ่านและการตัดสิน

| ตัวชี้วัด | ค่า |
|---|---:|
| ภาพทั้งหมดใน LAB_INBOX เมื่อเริ่มรอบ | 195 |
| OCR สำเร็จ (มีข้อความ) | 195 |
| OCR Error | 0 |
| ภาพที่พบตัวเลขในขอบเขตนำร่อง | 36 |
| ภาพที่ไม่พบค่าที่รองรับ | 159 |
| กลุ่ม Draft ทั้งหมด | 29 |
| ค่าที่ประเมินด้วย Context Verdict | 92 |
| `AUTO_ACCEPT` | 92 |
| `UNRESOLVED` | 0 |
| กลุ่มที่อนุมัติอัตโนมัติ | 5 |
| กลุ่มที่มีค่าหลักและรอวันที่ | 16 |
| กลุ่มที่ไม่มีค่าหลักและเก็บถาวรในเครื่อง | 8 |
| ภาพที่ย้ายเข้า LAB_VALID ทั้งหมด | 36 |
| — ภาพที่อนุมัติอัตโนมัติแล้ว | 8 |
| — ภาพของกลุ่มที่มีค่าหลักและรอวันที่ | 19 |
| — ภาพของกลุ่มที่ไม่มีค่าหลักและเก็บถาวร | 9 |
| ภาพที่ยังค้างใน LAB_INBOX | 159 |
| — ภาพ `NO_FIELDS` ที่อยู่นอกขอบเขต | 159 |
| เขียน Google Sheet | 0 |

ภาพของกลุ่มที่ผ่าน Context Verdict ทุกค่าถูกย้ายเข้า LAB_VALID แล้ว หลังใช้ Priority เหลือกลุ่มที่มีค่าหลักและรอวันที่เพียง 16 กลุ่ม (19 ภาพ) ส่วนอีก 8 กลุ่มที่ไม่มีค่าหลักถูกเก็บถาวรใน `.lab_runtime/non_core.json` (9 ภาพ) และไม่ค้างในคิว กลุ่มที่รอวันที่ยังไม่ถือว่าอนุมัติ ส่วน LAB_INBOX เหลือเฉพาะ 159 ภาพที่เป็น `NO_FIELDS` นอกขอบเขตนำร่อง

## คะแนนและหลักฐาน

| ตัวชี้วัด | ค่า |
|---|---:|
| คะแนน Context ต่ำสุด | 0.902 |
| คะแนน Context เฉลี่ย | 0.970 |
| คะแนน Context สูงสุด | 1.000 |
| ค่าที่ประเมิน Crop OCR ซ้ำ | 4 |
| ค่าที่ได้ค่าถูกต้องจาก Crop OCR หลังประเมินซ้ำ | 1 |
| ค่าที่ยังมี `low_ocr_confidence` เป็นเหตุผลประกอบ | 51 |
| ค่าที่ยังอยู่นอกช่วงอ้างอิงของแอป | 36 |
| ค่าที่ยังมี OCR-letter repair ในหลักฐานเดิม | 4 |

ค่าที่อยู่นอกช่วงอ้างอิงไม่ทำให้คะแนน OCR ต่ำลง หากหน่วย จำนวนทศนิยม และข้อความในภาพสอดคล้องกัน เพราะ Reference Range ใช้เป็นหลักยึดตำแหน่งทศนิยม ไม่ใช่เกณฑ์วินิจฉัย

## ตัวอย่างการใช้บริบท

- `1.o015` ถูกอ่านครั้งแรกเป็น `1.0015` จึงไม่ผ่าน Decimal Precision ของ USG ที่ใช้ 3 ตำแหน่ง ระบบ Crop ช่องค่าและอ่านซ้ำได้ข้อความ `1.O15` แปลง O→0 เป็น `1.015` ซึ่งอยู่ใน Reference Range 1.003–1.03 และได้ `AUTO_ACCEPT`
- `40O ms/dL` ของ BUN ถูกตีความว่าเป็น `400O` ได้ถ้าอ่าน O เป็นศูนย์ทั้งตัว แต่ Context ของ BUN เป็นจำนวนเต็ม 0 ตำแหน่ง ระบบจึงแยก O ที่ตามหลังว่าเป็น Indicator/Artifact และ Crop OCR อ่านซ้ำได้ `40 mg/dL`
- `14o` ของ Sodium ถูกแปลง o→0 เป็น `140` และสอดคล้องกับ Reference Range 135–145
- ค่า Sodium 140, eGFR 14.87 และ ACR สูงยังเป็น `AUTO_ACCEPT` ได้เมื่อตัวเลข หน่วย และรูปแบบทศนิยมชัดเจน แม้ค่าจะอยู่นอกช่วงคนทั่วไป เพราะความผิดปกติทางการแพทย์ไม่ใช่ข้อผิดพลาด OCR

## Priority ของแนวโน้ม

- `P0_CORE` คือ `k`, `na`, `egfr`, `cr`, `bun`, `acr`, `p`, `a1c` และค่าตา `iop_od`, `iop_os`, `cdr_od`, `cdr_os` ตาม KEY_LAB_ORDER และคีย์หลักของแอป
- `P1_SUPPORT` คือ `alb`, `ca`, `hco3`, `hb`
- `P2_SECONDARY` คือค่าที่เหลือ เช่น `uric`, `chol`, `tg`, `hdl`, `ldl`, `upro`, `usg`
- เฉพาะ `P0_CORE` ที่บล็อกคิวและเส้นแนวโน้มหลัก ข้อขัดแย้งของ `P1_SUPPORT` และ `P2_SECONDARY` จะถูกข้าม ไม่บล็อกกลุ่ม
- กลุ่มที่ไม่มี `P0_CORE` เลยจะไม่ค้างในคิว แต่ข้อมูลค่ายังเก็บใน `.lab_runtime/non_core.json` และภาพอยู่ใน `LAB_VALID`

## ด่านวันที่ที่ยังเหลือ

- 29 กลุ่มเดิมมีวันที่ชัดเจน 5 กลุ่ม ทั้ง 5 กลุ่มผ่าน `AUTO_ACCEPT` และถูกอนุมัติอัตโนมัติแล้ว
- อีก 24 กลุ่มมีค่าทั้งหมด `AUTO_ACCEPT` แต่ภาพของกลุ่มนั้นไม่มีวันที่รับบริการ/วันที่รายงานที่ชัดเจน
- หลังใช้ Priority กลุ่มที่มี `P0_CORE` 16 กลุ่มยังต้องรอวันที่ โดยภาพ 19 ไฟล์อยู่ใน `LAB_VALID` แล้ว
- กลุ่มที่ไม่มี `P0_CORE` 8 กลุ่มถูกเก็บถาวรใน `.lab_runtime/non_core.json` และไม่ค้างในคิว
- ระบบไม่ใช้ชื่อไฟล์หรือข้อมูลของกลุ่มอื่นมาเดาวันที่ กลุ่มเหล่านี้จึงรอการกำหนดวันที่จากเอกสารต้นฉบับ

## ข้อจำกัด

- ยังไม่ได้สร้าง Ground Truth ครบทุกค่าและทุกภาพ จึงยังสรุป overall field accuracy แบบ statistically validated ไม่ได้
- ผล `AUTO_ACCEPT` เป็นการตัดสินของ Context Verdict ตามกฎที่กำหนด ไม่ใช่การรับรองทางการแพทย์
- ยังไม่มีการเชื่อม Google Sheet หรือสร้าง CKD Apps Script
- ยังไม่ถอดนัดหมาย ยา การวินิจฉัย หรือค่าจักษุเชิงตัวเลขจากชุดภาพนี้

Sources:

- [MedlinePlus Comprehensive Metabolic Panel](https://medlineplus.gov/ency/article/003468.htm)
- [MedlinePlus A1C](https://medlineplus.gov/ency/article/003640.htm)
- [MedlinePlus Microalbuminuria](https://medlineplus.gov/ency/article/003591.htm)
- [MedlinePlus GFR](https://medlineplus.gov/ency/article/007305.htm)
- [Mayo Clinic Laboratories — Creatinine with eGFR](https://test.mayocliniclabs.com/test-catalog/overview/48216)
- [Bhumibol Adulyadej Hospital case report — electrolyte and creatinine intervals](https://apcrrt2025.com/media/abstract-presentation/poster/Poster-P-52%20(RA-P-004).pdf)
- [Bhumibol Adulyadej Hospital case report — creatinine interval](https://apcrrt2025.com/media/abstract-presentation/poster/Poster-P-05%20(EO-P-013).pdf)
