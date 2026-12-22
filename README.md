# FET Bias & Q-Point Analyzer (Lab 05/06)

โปรเจกต์ต่อยอดจาก Lab 5 สำหรับวิเคราะห์ DC ของ N-channel JFET, d-MOSFET และ e-MOSFET ครบกรณี EE01–EE09 และแสดง Transfer/Bias intersection พร้อม Drain DC Load Line

## เปิด Web UI

```bash
python -m http.server 8000 --directory web
```

เปิด `http://localhost:8000/` จากเบราว์เซอร์ ระบบรองรับ preset EE01–EE09, ปรับค่าพารามิเตอร์แบบโต้ตอบ และรายงาน Cutoff / Warning / Invalid Root

## โครงสร้างส่วน Lab 06

- `web/index.html` — ส่วนติดต่อผู้ใช้และ schematic
- `web/styles.css` — การออกแบบ responsive UI
- `web/app.js` — คำนวณจุด Q และวาดกราฟบน Canvas
- `src/fet_analyzer.py` — โมเดลรวมสำหรับ FET ทั้งสามชนิดและวงจรไบอัส
- `tests/test_fet_analyzer.py` — เทสต์อ้างอิง EE01–EE09 และ model limits

## การทดสอบ

```bash
python -m unittest discover -s tests -v
```

ชุดทดสอบปัจจุบันรวม Lab 5 JFET และ Lab 6 EE01–EE09 ในการตรวจค่าคำนวณ Cutoff และ Operating-Region warning

## JFET Analyzer (Lab 05)

โปรแกรม Python ขนาดเล็กสำหรับวิเคราะห์ **N-channel JFET** (DC) ตามขอบเขต Lab 05:
- วาด/คำนวณ **Transfer Characteristic** ด้วยสมการ Shockley
- หาจุดทำงาน **Self-Bias Q-point** และตรวจเงื่อนไข Saturation

## ขอบเขต
- รองรับเฉพาะ N-channel JFET, DC
- ใช้โมเดล Shockley: `ID = IDSS * (1 - VGS/VP)^2` ในช่วง `VP <= VGS <= 0` (กำหนด `VP < 0`)
- `VGS <= VP` ถือเป็น Cutoff (`ID ≈ 0`)
- `VGS > 0` อยู่นอกขอบเขต (ปฏิเสธ/เตือน)
- Self-bias: `VG≈0`, `VGS = -ID*RS`, ตรวจ `VDS >= VGS - VP` (เงื่อนไข Saturation โดยประมาณ)

## โครงสร้างโปรเจกต์
```text
.
├─ README.md
├─ .gitignore
├─ docs/
│  ├─ ideas.md        # Before AI + AI Review
│  ├─ design.md       # Requirements, contract, diagram
│  ├─ validation.md   # ผลตรวจสอบเทียบกรณีทดสอบ
│  └─ superpowers/
│     ├─ plans/       # implementation plan (task ย่อย + TDD steps)
│     └─ reviews/     # code review findings by severity
├─ src/
│  ├─ __init__.py
│  ├─ jfet_model.py   # Transfer model
│  ├─ self_bias.py    # Self-bias solver + region check
│  └─ main.py         # CLI
├─ tests/
│  ├─ test_jfet_model.py  # J1-J3 + input validation
│  └─ test_self_bias.py   # J4-J5 + validation
└─ outputs/
   └─ transfer_curve.png
```

## วิธีติดตั้ง/ตรวจสอบ
```bash
python --version
python -c "import matplotlib; print(matplotlib.__version__)"
```

ถ้ายังไม่มี matplotlib:
```bash
python -m pip install matplotlib
```

## วิธีรัน

### 1) สร้าง Transfer Curve (ค่าเริ่มต้น J1: IDSS=8mA, VP=-4V)
```bash
python src/main.py transfer --idss-ma 8 --vp-v -4 --out outputs/transfer_curve.png
```

### 2) คำนวณ Self-Bias Q-point (ค่าเริ่มต้น J4)
```bash
python src/main.py self-bias --vdd 15 --rd-kohm 2 --rs-kohm 1 --idss-ma 8 --vp-v -4
```

### 3) กรณีที่ควรเตือน (J5: VDD ต่ำ)
```bash
python src/main.py self-bias --vdd 6 --rd-kohm 2 --rs-kohm 1 --idss-ma 8 --vp-v -4
```

## ตัวอย่าง Input/Output
- Input: `IDSS=8 mA, VP=-4 V, VGS=0 V` -> Output: `ID=8.0 mA` (Transfer)
- Input: `VDD=15 V, RD=2kΩ, RS=1kΩ, IDSS=8mA, VP=-4V` -> Output: `IDQ, VGSQ, VDSQ` และสถานะ region

### Exit codes ของ `self-bias`
| Code | ความหมาย |
|---|---|
| `0` | ได้ Q-point ที่ผ่านเงื่อนไข `VDS >= VGS - VP` (`VALID_SATURATION`) |
| `1` | คำนวณได้แต่ **ไม่ผ่านสมมติฐาน saturation** (`WARNING_NOT_SATURATION`) — ใช้ให้ CI/สคริปต์จับได้ |
| `2` | อินพุตไม่ถูกต้อง (เช่น `VP >= 0`, `RS = 0`, `VDD <= 0`) |

## การทดสอบ (unittest, ไม่ต้องติดตั้งเพิ่ม)
```bash
python -m unittest discover -s tests -v
```
ผลที่คาดหวัง: `Ran 16 tests ... OK` ครอบคลุมกรณี J1–J6, boundary ของ cutoff, และการ reject อินพุตผิด

เทสต์ import โมดูลได้ทั้งสองแบบ:
```bash
python -c "from src.self_bias import solve_self_bias; print('package import OK')"
python src/main.py transfer --idss-ma 8 --vp-v -4 --out outputs/transfer_curve.png
```

## หมายเหตุ
- โปรแกรมนี้เป็นเครื่องมือคำนวณเชิงการศึกษา ไม่ใช่ตัวจำลอง SPICE
- ผลลัพธ์ควรถูกตรวจสอบร่วมกับการวิเคราะห์ทางวิศวกรรมและเอกสาร `docs/validation.md`
