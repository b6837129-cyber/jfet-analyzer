# Code Review — JFET Analyzer (Lab 05)

**Reviewer:** AI (superpowers:requesting-code-review pattern)
**Scope:** ทั้ง repo ณ commit ก่อนรีวิว (`6348a9a`) + การแก้ไขหลังรีวิว
**Spec ที่ใช้ตรวจ:** `docs/design.md` (FR-01..FR-04, NFR-01..02, AC-01..05)

## สรุป
- Critical: **0**
- High: **1** (แก้แล้ว)
- Medium: **2** (แก้แล้ว 1 / ยอมรับพร้อมเอกสาร 1)
- Low: **2** (ยอมรับพร้อมเอกสาร)

## Findings

### HIGH-1 — Import พังเมื่อใช้เป็น package (แก้แล้ว)
**อาการ:** `from jfet_model import ...` เป็น absolute import ที่พึ่ง `sys.path` ของ `src/` เท่านั้น
**หลักฐาน:** `python -c "from src.self_bias import solve_self_bias"` → `ModuleNotFoundError: No module named 'jfet_model'` (ก่อนแก้)
**ทำไมสำคัญ:** เทสต์ต้อง hack `sys.path` และโค้ดนำไปใช้ซ้ำ/รันจากที่อื่นไม่ได้
**แก้ไข:** เพิ่ม `src/__init__.py` + เปลี่ยนเป็น `try: from .jfet_model import ... / except ImportError: from jfet_model import ...`
**ยืนยันหลังแก้:** `python -c "from src.self_bias import solve_self_bias"` → `package import OK`; `python src/main.py ...` ยังทำงาน; เทสต์ 16/16 ผ่าน

### MEDIUM-1 — ไม่มีเทสต์อัตโนมัติ (แก้แล้ว)
**อาการ:** การตรวจสอบทั้งหมดอิงการรันมือใน `docs/validation.md` อย่างเดียว
**ความเสี่ยง:** regression เงียบเมื่อแก้สูตร/หน่วย
**แก้ไข:** เพิ่ม `tests/test_jfet_model.py` (8 เทสต์) + `tests/test_self_bias.py` (8 เทสต์) ครอบ J1–J6 + edge cases (`VGS < VP`, `VGS > 0`, `VP > 0`, `RS = 0`, `RD < 0`, `VDD <= 0`)
**ยืนยัน:** `python -m unittest discover -s tests -v` → `Ran 16 tests ... OK`

### MEDIUM-2 — ค่า `ID` ถูกเฉลี่ยระหว่างสมการอุปกรณ์กับเส้น bias (ยอมรับ)
**ตำแหน่ง:** `src/self_bias.py` (`id_a = (id_a + id_line) / 2.0`)
**เหตุผล:** ลด residual จาก tolerance ของ bisection (`tol_v = 1e-9`); ผลกระทบระดับ < 1e-6 mA
**ตัดสินใจ:** คงไว้ เพราะช่วยให้ `VGS = -ID*RS` สอดคล้องกันทางตัวเลขและมีเทสต์ยืนยัน (`test_j4_satisfies_bias_line_relation`)
**ทางเลือกในอนาคต:** ใช้ `id_line` เพียงค่าเดียวแล้วรายงาน residual แยก

### LOW-1 — สาขา `NO_PHYSICAL_ROOT` เข้าไม่ถึงในทางปฏิบัติ (ยอมรับ)
**วิเคราะห์:** สำหรับอินพุตที่ผ่าน validation, `f(0) = IDSS > 0` และ `f(VP) = -VP/RS < 0` จึงมี sign change เสมอ → bisection หา root ได้ทุกกรณี
**ตัดสินใจ:** คงไว้เป็น defensive guard (เผื่อเปลี่ยนโมเดลในอนาคต) และไม่เขียนเทสต์ที่ต้องบังคับ path นี้

### LOW-2 — exit code 1 เมื่อได้ warning (ยอมรับ)
**อาการ:** `self-bias --vdd 6 ...` คืน exit code 1 พร้อมผลลัพธ์ที่พิมพ์ครบ
**เหตุผล:** ตั้งใจให้ script/CI ตรวจจับ "ผลไม่ผ่านสมมติฐาน" ได้
**ความเสี่ยง:** ผู้ใช้อาจตีความว่าโปรแกรม crash → มีเอกสารใน README

## Checklist เทียบ Acceptance Criteria
| AC | ผล | หลักฐาน |
|---|---|---|
| AC-01 `VGS=0` → `ID=IDSS` | PASS | `test_j1_vgs_zero_gives_idss` |
| AC-02 `VGS=VP` → `ID=0` | PASS | `test_j2_vgs_at_vp_is_cutoff` |
| AC-03 J4 Q-point ถูกต้อง + region | PASS | `test_j4_q_point_matches_manual_solution` |
| AC-04 J5 ต้องเตือน ไม่ false success | PASS | `test_j5_low_vdd_reports_warning_not_false_success` |
| AC-05 `VP>=0` / `VGS>0` ถูก reject | PASS | `test_j6_positive_vp_is_rejected`, `test_positive_vgs_is_rejected` |
| NFR-01 หน่วยชัดเจน | PASS | output CLI: `VGSQ (V)`, `IDQ (mA)`, `VDSQ (V)`; แกนกราฟ `VGS (V)`/`ID (mA)` |
| NFR-02 รันซ้ำได้ + error handling | PASS | `README.md` คำสั่งครบ, exit code 0/1/2 ตรวจแล้ว |

## ข้อจำกัดที่ยังเหลือ (แจ้งตรง)
- โปรแกรมไม่ได้จำลองวงจรจริง (ไม่มี SPICE) — ผลถูกต้องตามโมเดล Shockley + สมมติฐาน DC ที่ระบุเท่านั้น
- ยังไม่รองรับ P-channel/MOSFET/AC ตาม scope ที่ตัดไว้
