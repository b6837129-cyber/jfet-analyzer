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
