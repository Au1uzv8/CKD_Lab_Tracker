# Project Context — CKD Lab Tracker

> สำหรับสถานะ ปัญหา และบทเรียนล่าสุดแบบครบถ้วน อ่าน [Context Summary 31 ธันวาคม 2026](CONTEXT_SUMMARY_2026-12-31.md)

## สถานะล่าสุด

วันที่ 31 ธันวาคม 2026

- แยกงาน CKD ออกจาก 9AU-PORTFOLIO มาไว้ที่ repo นี้
- เผยแพร่ที่ https://au1uzv8.github.io/CKD_Lab_Tracker/CKD_Lab_Tracker.html
- หน้า CKD เดิมใน 9AU-PORTFOLIO ถูกเปลี่ยนเป็น redirect และลบ CSS/JS/Dataset เฉพาะ CKD ออกแล้ว โดยยังคง `app-icon.png` ที่ใช้ร่วมกับหน้าอื่น
- หน้าเว็บยังใช้ Google Sheet ID เดิมและอ่านเฉพาะ `LAB` กับ `eGFR_Tracker` แบบ read-only
- OCR นำร่องใช้ `context-verdict-v2` และ Auto Verdict แทนการตรวจค่าทุกค่าด้วยมนุษย์
- General OCR อ่านหน้าการวินิจฉัย รายละเอียดการรักษา นัดหมาย และแพ้ยาได้ และบันทึกนัดหมายล่วงหน้าลงแอปผ่าน `localStorage` ของเบราว์เซอร์
- ผู้ใช้เลือก Ignore ข้อมูลเก่าทั้งหมด ภาพ 195 ภาพและ Runtime เดิมถูก Archive และ Reset คิว/โฟลเดอร์ทำงานเป็น 0 แล้ว
- ยังไม่มีการเขียน Google Sheet

## การตัดสินใจสำคัญ

1. ใช้ Baseline ปัจจุบันเป็นหลัก ไม่ใช้ไฟล์ OCR เดิมเป็นฐานหลัก
2. ใช้แนวทาง Local Inbox / OCR บนเครื่อง / Context Verdict / Crop Recheck / อนุมัติอัตโนมัติ แบบเดียวกับ SLIP_INBOX
3. คง Google Sheet เป็น read-only ในรอบนำร่อง หลีกเลี่ยงการใช้ Token ของ 9AU-PORTFOLIO กับข้อมูลสุขภาพ
4. ใช้ `LAB_INBOX`, `LAB_VALID`, `LAB_TOOLS` เพื่อไม่ให้ปนกับระบบสลิปการเงิน
5. ใช้ OpenThai 2.2 OCR Text ที่ติดตั้งอยู่แล้วในเครื่อง
6. ใช้ Reference Range ของโรงพยาบาลภูมิพลที่พบในภาพเป็นหลัก และใช้ MedlinePlus/Mayo/รายงานผู้ป่วยของโรงพยาบาลเป็น Anchor ภายนอก
7. Reference Range ใช้ยึดหน่วยและตำแหน่งทศนิยม ไม่ใช่ตัวตัดสินว่าค่าผิดปกติทางคลินิก
8. ห้ามใช้ชื่อไฟล์หรือโฟลเดอร์เป็นวันที่ทางการแพทย์
9. รายการที่ไม่มีวันที่ต้องรอการกำหนดวันที่ ไม่มี approve-all
10. ภาพและผล OCR ทั้งหมดอยู่ใน `.gitignore`
11. จุดประสงค์ของ OCR คือช่วยดูเส้นแนวโน้ม ไม่ใช่แทนผลอย่างเป็นทางการของโรงพยาบาล
12. เฉพาะค่า `P0_CORE` ตาม `priority.py` ที่บล็อกคิว; ค่าลำดับรองข้ามข้อขัดแย้งได้
13. กลุ่มที่ไม่มี `P0_CORE` ถูกเก็บถาวรใน `.lab_runtime/non_core.json` และไม่ค้างในคิวหลัก
14. เมื่อกำหนดวันที่ให้ Panel ที่ตรงกับ Visit เดิม ระบบรวมฟิลด์เข้ากับ Visit ที่อนุมัติแล้ว ไม่สร้าง record ซ้ำ; ถ้าฟิลด์เดียวกันขัดแย้งจะหยุดและแจ้ง Error
15. Batch ใหม่ทั้งหมดเป็นผลของวันเดียวกัน: ถ้าพบวันที่ชัดเจนในภาพใดภาพหนึ่ง ให้ใช้กับทุกกลุ่มใน Batch นั้น; ถ้าพบหลายวันที่ไม่ตรงกันจะไม่เหมารวม
16. General OCR ต้องไม่เขียน Google Sheet; ไฟล์ `assets/data/ocr-general-approved.js` ได้รับอนุญาตให้ Commit และ Auto Load ขึ้นหน้าเว็บตามคำสั่งผู้ใช้
17. ภาพที่ตรวจแล้วแต่อยู่นอกขอบเขตความสำคัญให้ย้ายไป `LAB_UNSUPPORTED` เพื่อเคลียร์ `LAB_INBOX`
18. การซิงก์ Google Sheet ต้อง merge เข้ากับ `DB.records` ตามวันที่และแผนก ห้ามเขียนทับทั้งชุด; ค่าของ Sheet ชนะเฉพาะรายการเดียวกัน และต้องคงข้อมูลตาที่ Sheet ไม่มี
19. ไฟล์เก่า `Source/CKD_Lab_with_OCR/CKD_Lab_Tracker.html` มีข้อมูลตั้งต้นที่ใช้เปรียบเทียบได้ ระบบต้องกู้คืนข้อมูลเหล่านี้เมื่อข้อมูลเบราว์เซอร์ขาด โดยไม่ทับข้อมูลปัจจุบัน

## สถาปัตยกรรมปัจจุบัน

```text
Source screenshots (local only)
        │
        ▼
LAB_INBOX ──lab_scan.py──► OCR cache ──parser──► pending groups
                                                   │
                                   context-verdict-v2 (per field)
                                                   │
                            ┌──────────────────────┴──────────────────────┐
                            │ score >= 0.90 and no unresolved              │
                            │                                      otherwise│
                            ▼                                              ▼
                    AUTO_ACCEPT_VALUE                         crop-recheck-v1
                            │                              (numeric cell OCR)
                            │                                      │
                            │                              score again
                            │                                      │
                            ▼                                      ▼
              complete visit + clear date → AUTO_APPROVE      UNRESOLVED ถ้ายังไม่ชัด
                            │
                            ├──► LAB_VALID
                            └──► approved.json
                                      │
                               lab_review.py --publish
                                      │
                     JSON / CSV / assets/data/lab-ocr-approved.js
                                      │
                              OCR tab in CKD_Lab_Tracker.html
                           (view only; no DB/Sheet/localStorage write)
```

## กฎการให้ Verdict

- `score = 0.35 OCR + 0.35 Decimal + 0.10 Scale + 0.10 Source Reference + 0.10 Binding`
- `AUTO_ACCEPT` เมื่อคะแนน ≥ 0.90 และไม่มีข้อขัดแย้งค้างอยู่
- `O→0`, `o→0`, `l→1`, `I→1`, `S→5` เป็นการซ่อมตามบริบทและหักคะแนนเล็กน้อย
- ถ้าจุดทศนิยมยังไม่ชัดหรือจำนวนตำแหน่งไม่ตรง ระบบ Crop เฉพาะช่องค่าและอ่านซ้ำด้วย OpenThai OCR
- ค่าที่อยู่นอกช่วงอ้างอิงแต่ชัดเจนยังได้ `AUTO_ACCEPT`; Clinical Flag แยกจาก OCR Verdict
- กลุ่มที่ทุกค่าผ่านและวันที่ชัดเจนจะ Auto Approve; กลุ่มที่ไม่มีวันที่จะยังรอวันที่
- ข้อขัดแย้งจริงที่ประเมินซ้ำแล้วยังไม่จบจะเป็น `UNRESOLVED` เท่านั้น

## ผลรอบก่อน (Archived)

ผลด้านล่างเป็นของรอบเก่าที่ถูก Ignore และ Archive แล้ว ไม่ใช่คิวปัจจุบัน สถานะทำงานปัจจุบันคือ `LAB_INBOX` ว่าง, `LAB_VALID` ว่าง, pending 0, approved 0 และ state files 0

- 92 ค่าจาก Draft เดิมได้ `AUTO_ACCEPT` ทั้งหมด
- ประเมิน Crop OCR ซ้ำ 4 ค่า และมี 1 ค่าที่แก้เป็นค่าที่ถูกต้องจากภาพ
- Auto Approve 5 กลุ่ม และย้าย 8 ภาพเข้า `LAB_VALID`
- หลังใช้ Priority เหลือ 16 กลุ่มที่มี `P0_CORE` รอวันที่ (19 ภาพใน `LAB_VALID`)
- 8 กลุ่มที่ไม่มี `P0_CORE` ถูกเก็บถาวรใน `.lab_runtime/non_core.json` (9 ภาพใน `LAB_VALID`) และไม่ค้างในคิว
- ภาพของกลุ่มที่รอวันที่ถูกย้ายเข้า `LAB_VALID` แล้ว โดยกลุ่มยังค้างในคิวรอวันที่และยังไม่ถือว่าอนุมัติ
- `LAB_INBOX` เหลือเฉพาะ 159 ภาพ `NO_FIELDS` ที่อยู่นอกขอบเขตนำร่อง
- `UNRESOLVED` 0 ค่า
- Google Sheet ยังไม่ถูกแก้ไข

Archive ล่าสุดอยู่ที่ `.lab_runtime/archive_old/ignore_all_2026-12-31_092415/` และมี `MANIFEST.json` สำหรับตรวจย้อนหลัง

## Batch ปัจจุบัน (General OCR)

- รอบล่าสุดมีภาพใหม่ 4 ภาพ: เป็นหน้า General Record 2 ภาพ และภาพยานอกขอบเขต 2 ภาพ (สัญญาณชีพ/รายการยา); ไม่พบ Lab fields
- General OCR พบ upcoming appointments 3 รายการ, visits 3 รายการ, diagnoses 2 รายการ และ allergies 2 รายการ
- ภาพ General ที่ประมวลผลแล้วสะสม 7 ไฟล์ใน `LAB_GENERAL_VALID`; ภาพนอกขอบเขต 2 ไฟล์อยู่ใน `LAB_UNSUPPORTED`; `LAB_INBOX` ว่าง
- ไฟล์ `.lab_runtime/general.json`, `.lab_runtime/export/general-approved.json` และ `assets/data/ocr-general-approved.js`
- หน้าเว็บ Auto Load `ocr-general-approved.js` จากทุกโดเมน และรวมเข้าสู่ `DB.appointments`/`DB.visits`/`DB.encounters`/`DB.diagnoses`/`DB.allergies` อัตโนมัติ
- ปุ่มนำเข้า JSON ยังคงไว้สำหรับนำเข้าข้อมูลใหม่เอง
- `lab_scan.py` ประมวลผล General OCR ต่อจาก Lab ย้ายไฟล์ที่รู้จักไป `LAB_GENERAL_VALID` และย้ายภาพนอกขอบเขตไป `LAB_UNSUPPORTED`

## Anchor Library

- `LAB_TOOLS/anchors.py` เก็บ Hospital Context, General Range, Decimal Patterns, Unit, Source URLs และวันที่สืบค้น
- แหล่งหลัก: ภาพผลตรวจโรงพยาบาลภูมิพล, MedlinePlus, Mayo Clinic Laboratories, published Bhumibol Hospital case reports
- ต้องอัปเดตเมื่อมี Reference Range ใหม่จากโรงพยาบาลหรือเมื่อพบว่า Hospital Profile เปลี่ยน

## สิ่งที่ต้องทำต่อ

- รอ Batch ผล Lab วันเดียวกันชุดใหม่ใน `LAB_INBOX` แล้วรัน `lab_scan.py`
- ใช้ Batch Context กำหนดวันที่ร่วมและ Context Verdict ตาม Priority
- ตรวจหลายวันที่ไม่ตรงกันหากมีใน Batch อนาคต
- ตรวจ `UNRESOLVED` หากมีในชุดข้อมูลอนาคต
- ออกแบบ CKD Apps Script แยกและชีตพักเมื่อพร้อมเขียนกลับ
- ขยาย parser ไปยังนัดหมาย ยา การวินิจฉัย และข้อมูลจักษุเมื่อมีภาพรองรับ

## ข้อควรระวัง

- Baseline มีกราฟและป้ายเดิมบางส่วนที่ยังใช้ข้อความ Best Case/Worst Case แม้ Context เดิมจะระบุว่าเปลี่ยนเป็น Scenario แล้ว อย่าแก้โดยไม่อยู่ในขอบเขตงาน
- `python` และ `gh` ใน PATH ใช้งานไม่ได้ ต้องใช้ bundled runtime ที่ README ระบุ
- Chrome headless ใช้ได้เมื่ออยู่นอก file sandbox และใช้เพื่อตรวจหน้าจอเท่านั้น
- ห้าม commit runtime, approval export, source images หรือ secrets
- อ่าน `docs/PILOT_RESULT.md` ก่อนสรุปตัวเลขผลลัพธ์รอบใหม่
