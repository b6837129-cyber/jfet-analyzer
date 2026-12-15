# JFET Analyzer (N-channel DC) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** CLI ที่คำนวณ/พล็อต N-channel JFET transfer characteristic และหา Self-Bias Q-point พร้อมตรวจช่วงโมเดลและเตือนเมื่อสมมติฐาน saturation ใช้ไม่ได้

**Architecture:** แยก 3 ชั้น — โมเดลบริสุทธิ์ (`jfet_model.py`), ตัวแก้สมการ/ตรวจ region (`self_bias.py`), และ CLI บาง ๆ (`main.py`) ที่ทำหน้าที่แปลงหน่วย/พิมพ์ผล/พล็อต ทำให้ทดสอบโมเดลได้โดยไม่ต้องแตะ I/O

**Tech Stack:** Python 3.12 (stdlib: `argparse`, `dataclasses`, `unittest`), matplotlib 3.11 สำหรับกราฟเท่านั้น

**Spec:** `docs/design.md` (requirements + contract + data flow), `docs/ideas.md` (scope ที่เจ้าของโปรเจกต์ตัดสินใจ)

## Global Constraints

- รองรับเฉพาะ N-channel JFET, DC เท่านั้น
- Convention: `VP = VGS(off) < 0` เสมอ; `VP >= 0` ต้องถูก reject
- Shockley ใช้เฉพาะ `VP <= VGS <= 0`; `VGS <= VP` = cutoff (`ID = 0`); `VGS > 0` = reject
- หน่วยที่ boundary ของ CLI: `IDSS` เป็น mA, `RD/RS` เป็น kΩ, แรงดันเป็น V
- Self-bias: `VG ≈ 0`, `VGS = -ID*RS`; ต้องตรวจ `VDS >= VGS - VP`
- ห้ามเพิ่ม dependency ใหม่ (ไม่ใช้ pytest/Flask/SPICE) — เทสต์ใช้ `unittest` ของ stdlib

## Review Focus

1. `VP` เป็นบวกหรือ `VGS > 0` → ผู้ใช้ต้องได้ error ชัดเจน ไม่ใช่ตัวเลขหลอก
2. `VGS` เท่ากับ `VP` พอดี → ต้องได้ 0 mA ไม่ใช่ค่าติดลบ/คลาดเคลื่อน
3. `VDD` ต่ำจน `VDS < VGS - VP` → ต้องเตือน ไม่ใช่รายงาน Q-point ว่าใช้ได้
4. `RS = 0` → ต้องไม่ทำให้เกิดการหารด้วยศูนย์แบบ crash เงียบ
5. หน่วย mA กับ kΩ ต้องถูกแปลงเป็น SI ก่อนคำนวณ (ผิดพลาดได้ง่ายมาก)

---

### Task 1: Transfer model

**Files:**
- Create: `src/jfet_model.py`
- Test: `tests/test_jfet_model.py`

**Interfaces:**
- Consumes: ไม่มี
- Produces: `validate_jfet_params(idss_ma: float, vp_v: float) -> None`, `shockley_id_a(vgs_v: float, idss_ma: float, vp_v: float) -> float` (A), `generate_transfer_curve(idss_ma: float, vp_v: float, points: int) -> list[TransferPoint]`, `class ValidationError(ValueError)`, `@dataclass TransferPoint(vgs_v, id_a)` + property `id_ma`

- [x] **Step 1: เขียนเทสต์ที่ยังไม่ผ่าน (J1/J2/J3 + validation)**
- [x] **Step 2: รันเทสต์ให้เห็นว่า fail** (`python -m unittest discover -s tests -v` → ImportError/AttributeError)
- [x] **Step 3: implement `shockley_id_a` + `validate_jfet_params` แบบน้อยที่สุด**
- [x] **Step 4: รันเทสต์ให้ผ่าน**
- [x] **Step 5: เพิ่ม `generate_transfer_curve` + เทสต์ monotonic/endpoints**
- [x] **Step 6: รันเทสต์ทั้งหมดให้ผ่าน** — evidence: `Ran 8 tests ... OK`
- [x] **Step 7: commit**

### Task 2: Self-bias solver + region check

**Files:**
- Create: `src/self_bias.py`
- Test: `tests/test_self_bias.py`

**Interfaces:**
- Consumes: `ValidationError`, `shockley_id_a`, `validate_jfet_params` จาก Task 1
- Produces: `solve_self_bias(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v, tol_v=1e-9, max_iter=200) -> SelfBiasResult`, `@dataclass SelfBiasResult(vdd_v, rd_ohm, rs_ohm, idss_ma, vp_v, vgs_v, id_a, vds_v, status, message)` + property `id_ma`; `status ∈ {VALID_SATURATION, WARNING_NOT_SATURATION, NO_PHYSICAL_ROOT}`

- [x] **Step 1: เขียนเทสต์ J4 (คาด `VGSQ=-2V, IDQ=2mA, VDSQ=9V, VALID_SATURATION`)**
- [x] **Step 2: รันให้ fail**
- [x] **Step 3: implement bisection บนช่วง `[VP, 0]` + residual `ID_shockley(VGS) - (-VGS/RS)`**
- [x] **Step 4: รันให้ผ่าน**
- [x] **Step 5: เพิ่มเทสต์ J5 (`VDD=6V` → `WARNING_NOT_SATURATION`, `VDS < VGS-VP`)**
- [x] **Step 6: เพิ่มการตรวจ `VDS >= VGS - VP` + กัน `RS=0`, `RD<0`, `VDD<=0`**
- [x] **Step 7: รันเทสต์ทั้งหมดให้ผ่าน**
- [x] **Step 8: commit**

### Task 3: CLI + plot

**Files:**
- Create: `src/main.py`
- Modify: `README.md`

**Interfaces:**
- Consumes: `generate_transfer_curve`, `shockley_id_a`, `solve_self_bias`
- Produces: CLI `python src/main.py transfer ...` และ `python src/main.py self-bias ...`; exit code `0` สำเร็จ, `1` ได้ warning, `2` input error

- [x] **Step 1: เพิ่ม subcommand `transfer` (มี `--vgs-v` แบบ single point ได้)**
- [x] **Step 2: รันและตรวจว่ากราฟมี label หน่วย `VGS (V)` / `ID (mA)`**
- [x] **Step 3: เพิ่ม subcommand `self-bias` + พิมพ์ `VGSQ/IDQ/VDSQ/status`**
- [x] **Step 4: ตรวจ exit code: valid=0, warning=1, invalid=2** (evidence: 0 / 1 / 2)
- [x] **Step 5: commit**

### Task 4: Packaging fix (import ใช้ได้ทั้ง package และ script)

**Files:**
- Create: `src/__init__.py`
- Modify: `src/main.py`, `src/self_bias.py`, `tests/test_jfet_model.py`, `tests/test_self_bias.py`

- [x] **Step 1: เพิ่ม `src/__init__.py`**
- [x] **Step 2: เปลี่ยน import เป็น `try: from .x import y / except ImportError: from x import y`**
- [x] **Step 3: รันเทสต์ทั้งสองแบบ** (`python -m unittest discover -s tests -v` → 16 tests OK; `python -c "from src.self_bias import solve_self_bias"` → OK)
- [x] **Step 4: รัน CLI ทั้งสองคำสั่งให้ยังทำงาน** (`python src/main.py ...`)
- [x] **Step 5: commit**

### Task 5: Documentation + validation evidence

**Files:**
- Create: `docs/validation.md`, `docs/superpowers/plans/2026-12-15-jfet-analyzer.md`, `docs/superpowers/reviews/2026-12-15-jfet-analyzer-review.md`
- Modify: `README.md`

- [x] **Step 1: เขียนตาราง validation 6 เคส (Input → Expected → Observed → PASS/FAIL)**
- [x] **Step 2: เพิ่มหลักฐานเทสต์อัตโนมัติ (16 tests) ลง validation**
- [x] **Step 3: อัปเดต README (โครงสร้าง + วิธีรันเทสต์)**
- [x] **Step 4: commit + push**
