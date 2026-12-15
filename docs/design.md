# Design Document - JFET Analyzer (Lab 05)

> สถานะ: Draft ที่ตรวจทานแล้วสำหรับใช้ลงมือพัฒนา PoC (ออกแบบโดยนักศึกษา ใช้ AI ช่วยทบทวนความครบถ้วน)

## 1. Problem Statement
นักศึกษาวิศวกรรมไฟฟ้าต้องการเครื่องมือเล็ก ๆ สำหรับคำนวณและแสดงผลลักษณะเฉพาะของ N-channel JFET ในรายวิชา Engineering Electronics เพื่อช่วยตรวจคำตอบจากการคำนวณด้วยมือให้เร็วขึ้นและลดความผิดพลาดเรื่องหน่วย/ช่วงการใช้งานของสมการ โดยโปรแกรมจะต้องคำนวณ Transfer Characteristic และจุดทำงาน Self-Bias ได้ พร้อมแสดงผลแบบตรวจสอบย้อนกลับได้

## 2. Scope

### In Scope
- N-channel JFET เท่านั้น
- DC analysis เท่านั้น
- Transfer characteristic ด้วยสมการ Shockley
- Self-bias DC Q-point (`VG≈0`, `VGS=-ID*RS`)
- แสดงผลเป็น CLI + ตารางข้อความ และสร้างกราฟ PNG (matplotlib)
- ตรวจสอบความถูกต้องของอินพุตและช่วงโมเดล

### Out of Scope
- AC small-signal analysis
- MOSFET/BJT
- เว็บแอป/GUI ซับซ้อน, Flask, SPICE/ngspice
- วงจรหลายขั้นตอนหรือหลายลูป

## 3. Requirements

### Functional Requirements (FR)
- **FR-01 (Transfer Input/Output):** โปรแกรมต้องรับ `IDSS` (mA), `VP` (V, ค่าลบสำหรับ N-channel), และสามารถสร้างค่าจุดกราฟ `ID-VGS` ในช่วง `VP <= VGS <= 0` โดยคืนค่า/แสดงค่าที่ใช้พล็อตและบันทึกกราฟได้
- **FR-02 (Transfer Calculation):** โปรแกรมต้องคำนวณ `ID = IDSS * (1 - VGS/VP)^2` เมื่ออยู่ในช่วงที่โมเดลใช้ได้, คืนค่า `ID=0` เมื่อ `VGS <= VP` (cutoff) และปฏิเสธ/เตือนเมื่อ `VGS > 0`
- **FR-03 (Self-Bias Solver):** โปรแกรมต้องรับ `VDD, RD, RS, IDSS, VP` และคำนวณ `IDQ, VGSQ, VDSQ` โดยใช้สมการ self-bias (`VGS = -ID*RS`) หา root ที่อยู่ในช่วงเชิงฟิสิกส์ `VP <= VGS <= 0`
- **FR-04 (Region/Validity Check):** โปรแกรมต้องตรวจเงื่อนไข saturation โดยประมาณ `VDS >= VGS - VP` และแสดงสถานะ `VALID_SATURATION` หรือ `WARNING_NOT_SATURATION` โดยไม่แสดงผลผิดเป็นความสำเร็จเงียบ ๆ

### Non-functional Requirements (NFR)
- **NFR-01 (Usability/Clear Units):** ผลลัพธ์ต้องแสดงหน่วยชัดเจน (V, mA, kΩ) และแสดงอินพุตที่ใช้คำนวณเพื่อให้ตรวจย้อนกลับได้
- **NFR-02 (Reproducibility/Error Handling):** โปรแกรมต้องรันด้วยคำสั่ง Python ที่ระบุใน README และต้องแจ้งข้อความผิดพลาดที่เข้าใจได้เมื่ออินพุตไม่ถูกต้อง (เช่น VP>=0, IDSS<=0, RS<=0)

## 4. Input/Output Contract

### 4.1 Transfer Command
**Input**
- `--idss-ma` : float, `> 0` (mA)
- `--vp-v` : float, `< 0` (V)
- `--vgs-v` : float (optional, ถ้าระบุจะคำนวณจุดเดียว) ต้องไม่ `> 0`
- `--points` : int, `>= 2` (จำนวนจุดสำหรับกราฟ)
- `--out` : path สำหรับไฟล์กราฟ PNG

**Output**
- สรุปอินพุต
- ค่า ID (ถ้าระบุ VGS) หรือช่วงข้อมูลที่ใช้พล็อต
- ไฟล์กราฟ PNG (แกน `VGS (V)`, `ID (mA)`)
- Exit code 0 เมื่อสำเร็จ, ไม่ใช่ 0 เมื่ออินพุตผิด

### 4.2 Self-Bias Command
**Input**
- `--vdd` : float, `> 0` (V)
- `--rd-kohm` : float, `>= 0` (kΩ)
- `--rs-kohm` : float, `> 0` (kΩ) (self-bias ต้องมี RS)
- `--idss-ma` : float, `> 0` (mA)
- `--vp-v` : float, `< 0` (V)

**Output**
- อินพุตสรุป
- `VGSQ (V), IDQ (mA), VDSQ (V), VP (V)`
- สถานะ: `VALID_SATURATION` หรือ `WARNING_NOT_SATURATION` หรือ `NO_PHYSICAL_ROOT`
- คำเตือนเมื่ออยู่นอกช่วงสมมติฐานโมเดล

### 4.3 Validation/Error Cases
- `VP >= 0` -> error: ต้องเป็น N-channel และ VP ต้องลบ
- `VGS > 0` -> error/warning ตามโหมด: นอกขอบเขตโมเดลนี้
- `IDSS <= 0`, `RS <= 0`, `VDD <= 0` -> error
- ไม่มี root ในช่วง `VP <= VGS <= 0` -> แจ้ง `NO_PHYSICAL_ROOT` พร้อมค่า diagnostic

## 5. Acceptance Criteria
- **AC-01:** กรณี `IDSS=8mA, VP=-4V, VGS=0V` ต้องได้ `ID=8.0 mA`
- **AC-02:** กรณี `IDSS=8mA, VP=-4V, VGS=-4V` ต้องได้ `ID=0.0 mA` (cutoff boundary)
- **AC-03:** กรณี `VDD=15V, RD=2kΩ, RS=1kΩ, IDSS=8mA, VP=-4V` ต้องได้ Q-point ที่สอดคล้องกับ `VGS=-ID*RS` และรายงานค่า `IDQ,VGSQ,VDSQ` พร้อมสถานะ region
- **AC-04:** กรณี `VDD=6V, RD=2kΩ, RS=1kΩ, IDSS=8mA, VP=-4V` โปรแกรมต้องไม่รายงานผลลวงว่าถูกต้อง หากไม่ผ่านเงื่อนไข saturation ต้องแสดง `WARNING_NOT_SATURATION` หรือสถานะเตือนที่เหมาะสม
- **AC-05:** กรณี `VP >= 0` หรือ `VGS > 0` ต้องถูกปฏิเสธด้วยข้อความอธิบายชัดเจน

## 6. Architecture / Data Flow

```mermaid
flowchart LR
    A[User Input\nCLI args] --> B[Validate Inputs\nunits/ranges/sign]
    B -->|invalid| E[Error / Warning Message]
    B -->|valid transfer| C[Transfer Model\nShockley equation]
    B -->|valid self-bias| D[Self-Bias Solver\nfind root for VGS]
    C --> F[Results\nTable / Plot PNG]
    D --> G[Region Check\nVDS >= VGS - VP ?]
    G --> H[Q-point Result\nVALID or WARNING]
    F --> I[Student Verify\nmanual cases]
    H --> I
```

### Module Responsibilities
- `src/jfet_model.py`: ฟังก์ชันคำนวณ ID จาก Shockley, สร้างชุดจุด transfer curve, ตรวจช่วง VGS/VP/IDSS
- `src/self_bias.py`: ฟังก์ชันแก้สมการ self-bias (bisection) และตรวจ operating region
- `src/main.py`: CLI parsing, แปลงหน่วยอินพุต, เรียกโมเดล, พิมพ์ผล, สร้างกราฟ
- `docs/validation.md`: บันทึกผลเทียบ manual/expected

## 7. Design Decision (approved by student)
- เลือกใช้ **Python CLI** เพราะ implement และทดสอบได้เร็วในคาบเดียว และเหมาะกับการแสดงผลเชิงตัวเลข+กราฟ
- เลือก **Bisection** สำหรับ self-bias เพราะเสถียรและอธิบายได้ง่ายเมื่อกำหนดช่วง `VP..0`
- แยกโมเดลคำนวณออกจาก CLI เพื่อให้ทดสอบและตรวจสอบสูตรได้ง่าย
- ไม่ใช้เว็บ/GUI/SPICE เพื่อคุมขอบเขตให้จบใน Lab 05
- กำหนดสัญลักษณ์ `VP < 0` สำหรับ N-channel เพื่อหลีกเลี่ยงความกำกวม

**Design reviewed and approved by me (student):** อนุมัติให้พัฒนา PoC ตามเอกสารนี้ โดยยึดขอบเขต N-channel JFET DC (Transfer + Self-Bias) และต้องมี validation/warning ตาม acceptance criteria
