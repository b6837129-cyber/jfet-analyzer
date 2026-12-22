# Validation Report - JFET Analyzer

เอกสารนี้บันทึกการตรวจสอบผลโปรแกรมเทียบกับการคำนวณตามสูตร (manual/reference) สำหรับ Lab 05

## วิธีตรวจ
- รันคำสั่งจริงด้วย `python src/main.py ...`
- เทียบค่า `Expected` (คำนวณมือจากสมการ) กับ `Observed` (ผลจากโปรแกรม)
- บันทึกสถานะ `PASS/FAIL`
- กรณีที่โมเดลไม่ควรถูกใช้ ต้องได้ Warning/Reject (ไม่ใช่ false success)

## Test Cases

| Case | Input | Expected (Manual) | Observed (Program) | PASS/FAIL | Notes |
|---|---|---|---|---|---|
| J1 Transfer (endpoint) | `IDSS=8 mA, VP=-4 V, VGS=0 V` | `ID = 8*(1-0/(-4))^2 = 8.0 mA` | `VGS=0 V -> ID=8 mA` | PASS | ตรงจุดบนสุดของ transfer curve |
| J2 Transfer (cutoff boundary) | `IDSS=8 mA, VP=-4 V, VGS=-4 V` | `VGS=VP => ID=0.0 mA` (cutoff) | จุดกราฟแสดง `VGS=-4.0000 V -> ID=0.0000 mA` | PASS | ตรวจ boundary ที่ VP |
| J3 Transfer (midpoint) | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | `ID = 8*(1-(-2)/(-4))^2 = 8*(0.5)^2 = 2.0 mA` | `VGS=-2 V -> ID=2 mA` | PASS | ตรงกับสมการ Shockley |
| J4 Self-Bias (valid saturation) | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | แก้ `ID=8(1-VGS/-4)^2`, `VGS=-ID*RS` ได้ `VGSQ=-2 V, IDQ=2 mA, VDSQ=15-2*(2+1)=9 V`; `VDS(9) >= VGS-VP(2)` | `VGSQ=-2 V, IDQ=2 mA, VDSQ=9 V, Status=VALID_SATURATION` | PASS | Q-point สมเหตุสมผลและผ่านเงื่อนไข saturation |
| J5 Self-Bias (model warning) | `VDD=6 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` (เปลี่ยนเฉพาะ VDD) | ค่าตัดกันทางคณิตศาสตร์เดิมให้ `VGSQ=-2 V, IDQ=2 mA` แต่ `VDSQ=6-2*3=0 V` ซึ่ง `0 < 2` => ไม่อยู่ใน saturation ตามสมมติฐาน Shockley | `VGSQ=-2 V, IDQ=2 mA, VDSQ=0 V, Status=WARNING_NOT_SATURATION` | PASS | โปรแกรมเตือน ไม่รายงาน false success |
| J6 Invalid input | `IDSS=8 mA, VP=+4 V, VGS=0 V` | ต้อง reject เพราะ N-channel ใช้ `VP < 0` | `INPUT ERROR: VP must be < 0 V for N-channel JFET in this lab convention.` (exit code 2) | PASS | ตรวจ validation ของอินพุต |

## ตัวอย่างคำสั่งที่ใช้ตรวจ

```bash
python src/main.py transfer --idss-ma 8 --vp-v -4 --vgs-v 0 --out outputs/transfer_curve.png
python src/main.py transfer --idss-ma 8 --vp-v -4 --vgs-v -2 --out outputs/transfer_curve_j3.png
python src/main.py self-bias --vdd 15 --rd-kohm 2 --rs-kohm 1 --idss-ma 8 --vp-v -4
python src/main.py self-bias --vdd 6 --rd-kohm 2 --rs-kohm 1 --idss-ma 8 --vp-v -4
python src/main.py transfer --idss-ma 8 --vp-v 4 --vgs-v 0 --out outputs/bad.png
```

## Manual Calculation Sample (แสดงวิธีคิด)

### Transfer (J3)
- สูตร: `ID = IDSS * (1 - VGS/VP)^2`
- แทนค่า: `ID = 8mA * (1 - (-2)/(-4))^2 = 8mA * (1 - 0.5)^2 = 8mA * 0.25 = 2mA`

### Self-Bias (J4)
- สมการโหลด self-bias: `VGS = -ID*RS = -ID*1kΩ`
- สมการอุปกรณ์ (Shockley): `ID = 8mA*(1 - VGS/(-4))^2`
- แก้ร่วมกันได้จุดตัดที่ `VGS = -2V`, `ID = 2mA`
- ตรวจวงจร: `VDS = VDD - ID*(RD+RS) = 15 - 0.002*(3000) = 9V`
- ตรวจ saturation: `VDS >= VGS - VP -> 9 >= -2 - (-4) -> 9 >= 2` (ผ่าน)

## สรุป
- ผ่านเคสทดสอบที่บันทึกไว้ 6/6 (รวมเคสเตือนและเคสอินพุตผิด)
- โปรแกรมแสดงหน่วยและสถานะ region ชัดเจน
- จุดที่ควรระวัง: ผลลัพธ์ self-bias เป็นไปตามโมเดล Shockley + สมมติฐาน DC ที่กำหนดเท่านั้น ไม่ใช่การจำลองวงจรจริงทุกสภาวะ

## หลักฐานเทสต์อัตโนมัติ (เพิ่มภายหลัง)

รันคำสั่ง:
```bash
python -m unittest discover -s tests -v
```

ผลจริง (สด):
```text
Ran 16 tests in 0.000s

OK
```

การแมปเคสในใบงานกับเทสต์:

| Case | Test |
|---|---|
| J1 | `test_jfet_model.TestTransferEndpoints.test_j1_vgs_zero_gives_idss` |
| J2 | `test_jfet_model.TestTransferEndpoints.test_j2_vgs_at_vp_is_cutoff` (+ `test_j2_below_vp_stays_cutoff`) |
| J3 | `test_jfet_model.TestTransferEndpoints.test_j3_midpoint_matches_manual` |
| J4 | `test_self_bias.TestSelfBiasValidSaturation.test_j4_q_point_matches_manual_solution` |
| J5 | `test_self_bias.TestSelfBiasWarning.test_j5_low_vdd_reports_warning_not_false_success` |
| J6 | `test_jfet_model.TestInputValidation.test_j6_positive_vp_is_rejected` |

ตรวจ exit code ของ CLI ด้วยมือ:
| คำสั่ง | Exit code ที่วัดได้ |
|---|---|
| `self-bias --vdd 15 ...` (J4) | `0` |
| `self-bias --vdd 6 ...` (J5) | `1` (warning ตามออกแบบ) |
| `transfer --vp-v 4` (J6) | `2` (input error) |

## ผลการทวนสอบล่าสุด (2026-12-15)

รันทวนสอบโปรแกรมและชุดทดสอบอัตโนมัติอีกครั้ง ได้ผลดังนี้:

| รายการ | ผลที่สังเกตได้ | สรุป |
|---|---|---|
| Transfer curve (`IDSS=8 mA`, `VP=-4 V`) | `VGS=-4 V -> ID=0 mA`, `VGS=0 V -> ID=8 mA`; บันทึกกราฟ `outputs/transfer_curve.png` | PASS |
| Self-Bias (`VDD=15 V`, `RD=2 kΩ`, `RS=1 kΩ`) | `VGSQ=-2 V`, `IDQ=2 mA`, `VDSQ=9 V`; `9 V >= VGSQ - VP = 2 V` (`VALID_SATURATION`) | PASS |
| Self-Bias (`VDD=6 V`, ค่าอื่นเหมือนเดิม) | `VGSQ=-2 V`, `IDQ=2 mA`, `VDSQ=0 V`; `0 V < 2 V` (`WARNING_NOT_SATURATION`) | PASS — เตือนถูกต้อง |
| Automated tests | `Ran 16 tests ... OK` | PASS |

ผลนี้ยืนยันทั้งค่าคำนวณ Transfer, จุด Q-point และการตรวจเงื่อนไข physical region ตามเกณฑ์ `VDS >= VGS - VP` สำหรับกรณี saturation.

## Lab 06 — FET / Bias Coverage Update

ระบบต่อยอดมีโมเดลรวม `src/fet_analyzer.py` และ Web UI แบบโต้ตอบใน `web/` สำหรับกรณี EE01–EE09

| Case | Device | Bias | Reference check |
|---|---|---|---|
| EE01 | JFET | Fixed | VGS = VG; Shockley | PASS |
| EE02 | JFET | Self-Bias | VGS = -ID*RS | PASS |
| EE03 | JFET | Voltage Divider | VG divider; solve Shockley + source relation | PASS |
| EE04 | d-MOSFET | Fixed | supports positive VGS | PASS |
| EE05 | d-MOSFET | Self-Bias | Shockley with positive-capable model | PASS |
| EE06 | d-MOSFET | Voltage Divider | divider/source relation | PASS |
| EE07 | e-MOSFET | Fixed | K square-law and VT cutoff | PASS |
| EE08 | e-MOSFET | Voltage Divider | VG divider plus ID*RS | PASS |
| EE09 | e-MOSFET | Drain Feedback | VGS = VD = VDD-ID*RD | PASS |

รันทดสอบล่าสุด:

```text
python -m unittest discover -s tests -v
Ran 31 tests ... OK
```

ขอบเขตที่ยืนยันด้วย Warning/Cutoff:
- JFET/d-MOSFET ตรวจ `VDS >= VGS-VP`
- e-MOSFET ตรวจ `VGS > VT` และ `VDS >= VGS-VT`
- ไม่มีรากทางฟิสิกส์จะรายงาน `NO_PHYSICAL_ROOT`
- อินพุตผิดหรือโมเดลนอกขอบเขตจะรายงาน `INPUT_ERROR`
