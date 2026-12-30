# Project Context — CKD Lab Tracker

## สถานะล่าสุด

วันที่ 30 ธันวาคม 2026

- แยกงาน CKD ออกจาก 9AU-PORTFOLIO มาไว้ที่ repo นี้
- เผยแพร่ที่ https://au1uzv8.github.io/CKD_Lab_Tracker/CKD_Lab_Tracker.html
- หน้า CKD เดิมใน 9AU-PORTFOLIO ถูกเปลี่ยนเป็น redirect และลบ CSS/JS/Dataset เฉพาะ CKD ออกแล้ว โดยยังคง `app-icon.png` ที่ใช้ร่วมกับหน้าอื่น
- ตรวจแล้วว่า URL เดิมพาไปหน้าใหม่ หน้าใหม่และ Assets ตอบ HTTP 200 ส่วน Assets CKD เดิมตอบ HTTP 404 และหน้า index ของพอร์ตโฟลิโอยังใช้งานได้
- Baseline คือหน้าเว็บที่ใช้งานจริงก่อนแยก: `CKD_Lab_Tracker.html`, CSS, JS และ `ckd-data.js` ซึ่งตรงกับหน้าเว็บ GitHub Pages เดิม
- หน้าเว็บยังใช้ Google Sheet ID เดิมและอ่านเฉพาะ `LAB` กับ `eGFR_Tracker` แบบ read-only
- เพิ่มระบบ OCR นำร่องแบบ Local Inbox ตามแนวทาง SLIP_INBOX แต่ไม่ใช้โค้ดตัวอ่านสลิปการเงิน
- ยังไม่มีการอนุมัติข้อมูลจาก OCR และยังไม่มีการเขียน Google Sheet

## การตัดสินใจสำคัญ

1. ใช้ Baseline ปัจจุบันเป็นหลัก ไม่ใช้ไฟล์ OCR เดิมเป็นฐานหลัก
2. ใช้แนวทาง Local Inbox / OCR บนเครื่อง / รอตรวจ / อนุมัติ / ย้ายไฟล์ แบบ SLIP_INBOX
3. คง Google Sheet เป็น read-only ในรอบนำร่อง หลีกเลี่ยงการใช้ Token ของ 9AU-PORTFOLIO กับข้อมูลสุขภาพ
4. ใช้ `LAB_INBOX`, `LAB_VALID`, `LAB_TOOLS` เพื่อไม่ให้ปนกับระบบสลิปการเงิน
5. ใช้ OpenThai 2.2 OCR Text ที่ติดตั้งอยู่แล้วในเครื่อง
6. ห้ามใช้ชื่อไฟล์หรือโฟลเดอร์เป็นวันที่ทางการแพทย์
7. รายการที่ไม่มีวันที่ต้องรอคนกำหนด และไม่มี approve-all
8. ภาพและผล OCR ทั้งหมดอยู่ใน `.gitignore`

## สถาปัตยกรรมปัจจุบัน

```text
Source screenshots (local only)
        │
        ▼
LAB_INBOX ──lab_scan.py──► OCR cache ──parser──► pending groups
                                                   │
                         lab_review.py --show ────┤
                         --set-date / --reject ───┤
                         --approve ───────────────┘
                                  │
                                  ├──► LAB_VALID (source images)
                                  └──► approved.json (runtime)
                                             │
                                      --publish
                                             │
                         JSON / CSV / lab-ocr-approved.js
                                             │
                              OCR tab in CKD_Lab_Tracker.html
                                  (view only; no DB/Sheet write)
```

## สิ่งที่กันข้อมูลรั่ว

- `Source/`, `LAB_INBOX/`, `LAB_VALID/`, `.lab_runtime/`, `assets/data/lab-ocr-approved.js` ถูก ignore
- test fixtures เป็นข้อมูลสังเคราะห์ชัดเจน
- ไม่มี API URL, Token, Service Account หรือ Secret ใน repo
- หน้าเว็บไม่โหลดภาพจาก OCR มาไว้ใน Dashboard โดยอัตโนมัติ
- การโหลด OCR ในหน้าเว็บไม่บันทึกลง `localStorage`

## งานที่ยังต้องทำ

- ตรวจทาน 29 กลุ่มที่ค้างอยู่
- กำหนดวันที่ให้ 24 กลุ่มที่ไม่มีวันที่
- ตรวจค่าที่ถูกติดธง 66 ค่าจาก 92 ค่า
- ออกแบบ CKD Apps Script แยกและชีตพักเมื่อพร้อมเขียนกลับ
- ขยาย parser ให้รองรับนัดหมาย ยา การวินิจฉัย และข้อมูลจักษุเมื่อมีภาพที่รองรับ

## ข้อควรระวัง

- Baseline มีกราฟและป้ายเดิมบางส่วนที่ยังใช้ข้อความ Best Case/Worst Case แม้ Context เดิมจะระบุว่าเปลี่ยนเป็น Scenario แล้ว อย่าแก้โดยไม่อยู่ในขอบเขตงาน
- `python` และ `gh` ใน PATH ใช้งานไม่ได้ ต้องใช้ bundled runtime ที่ README ระบุ
- Chrome headless ใช้ได้เมื่ออยู่นอก file sandbox; ใช้ตรวจหน้าจอเท่านั้น ไม่ใช่ส่วนหนึ่งของแอป
- `LAB_TOOLS` แยก state และ approved ไว้ใน `.lab_runtime` ไม่ปนกับข้อมูล production
