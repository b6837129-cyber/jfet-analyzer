from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCREEN = ROOT / "outputs" / "screenshots"
OUT = ROOT / "outputs" / "Lab06_FET_QPoint_Report.docx"

TH_BLUE = "103658"
TH_TEAL = "087D87"
TH_PALE = "EAF4F6"
TH_GRAY = "486275"


def set_cell_shading(cell, color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, start=80, bottom=80, end=80):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar")
        tcPr.append(tcMar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcMar.find(qn("w:" + m))
        if node is None:
            node = OxmlElement("w:" + m)
            tcMar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row):
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)


def set_thai_font(run, size=None, bold=None, color=None):
    run.font.name = "Tahoma"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Tahoma")
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_heading(doc, text, level=1):
    p = doc.add_heading(level=level)
    r = p.add_run(text)
    set_thai_font(r, 16 if level == 1 else 13, True, TH_BLUE)
    return p


def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    r = p.add_run(text)
    set_thai_font(r, 10)
    return p


def add_number(doc, text):
    p = doc.add_paragraph(style="List Number")
    r = p.add_run(text)
    set_thai_font(r, 10)
    return p


doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.65)
sec.bottom_margin = Inches(0.65)
sec.left_margin = Inches(0.75)
sec.right_margin = Inches(0.75)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Tahoma"
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Tahoma")
normal.font.size = Pt(10)

# Cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("ENG29 2121 · LAB 06")
set_thai_font(r, 12, True, TH_TEAL)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("รายงาน FET Bias & Q-Point Analyzer")
set_thai_font(r, 24, True, TH_BLUE)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("JFET · d-MOSFET · e-MOSFET\nEE01–EE09 Engineering Validation")
set_thai_font(r, 14, True, TH_GRAY)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(30)
r = p.add_run("Repository: https://github.com/b6837129-cyber/jfet-analyzer.git")
set_thai_font(r, 10, False, TH_BLUE)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("จัดทำเพื่อส่งรายงาน Lab 06 · 22 ธันวาคม 2569")
set_thai_font(r, 10, False, TH_GRAY)

doc.add_page_break()

add_heading(doc, "1. สรุปโครงงาน", 1)
for text in [
    "พัฒนาระบบวิเคราะห์จุดทำงาน DC สำหรับ N-channel JFET, d-MOSFET และ e-MOSFET",
    "รองรับวงจร Fixed Bias, Self-Bias, Voltage Divider และ Drain-to-Gate Feedback",
    "แสดง IDQ, VGSQ, VDSQ, VG, VS, VD และสถานะของโมเดล",
    "แสดง Transfer Characteristic × Bias Line และ DC Drain Load Line",
    "ตรวจ Cutoff, Warning/not-saturation, invalid input และ physical root",
]:
    add_bullet(doc, text)

add_heading(doc, "2. วิธีเปิดและใช้งานระบบ", 1)
for text in [
    "เปิด Terminal ในโฟลเดอร์โปรเจกต์",
    "รันคำสั่ง: python -m http.server 8000 --directory web",
    "เปิดเบราว์เซอร์ที่ http://localhost:8000/",
    "เลือกกรณี EE01–EE09 จากช่องกรณีอ้างอิง",
    "ปรับพารามิเตอร์หรือกดคำนวณจุด Q เพื่ออัปเดตกราฟ",
]:
    add_number(doc, text)

add_heading(doc, "3. สมการอ้างอิง", 1)
p = doc.add_paragraph()
r = p.add_run("JFET/d-MOSFET:  I_D = I_DSS(1 − V_GS/V_P)^2")
set_thai_font(r, 11, True, TH_BLUE)
p = doc.add_paragraph()
r = p.add_run("e-MOSFET:  I_D = K(V_GS − V_T)^2")
set_thai_font(r, 11, True, TH_BLUE)
p = doc.add_paragraph()
r = p.add_run("Bias:  VGS = VG − ID·RS  ·  Divider: VG = VDD·R2/(R1+R2)  ·  Feedback: VGS ≈ VD = VDD−ID·RD")
set_thai_font(r, 10, False, TH_GRAY)
p = doc.add_paragraph()
r = p.add_run("Operating region:  JFET/d-MOSFET: VDS ≥ VGS−VP  ·  e-MOSFET: VDS ≥ VGS−VT")
set_thai_font(r, 10, False, TH_GRAY)

add_heading(doc, "4. ผลลัพธ์กรณีอ้างอิง EE01–EE09", 1)
rows = [
    ["EE01", "JFET / Fixed", "-2", "2.000", "13.000", "MODEL_VALID"],
    ["EE02", "JFET / Self", "-2", "2.000", "9.000", "MODEL_VALID"],
    ["EE03", "JFET / Divider", "-1.127", "4.127", "6.746", "MODEL_VALID"],
    ["EE04", "d-MOS / Fixed", "+1", "12.500", "8.750", "MODEL_VALID"],
    ["EE05", "d-MOS / Self", "-1.528", "3.056", "10.416", "MODEL_VALID"],
    ["EE06", "d-MOS / Divider", "+0.747", "11.266", "7.114", "MODEL_VALID"],
    ["EE07", "e-MOS / Fixed", "+4", "4.000", "7.000", "MODEL_VALID"],
    ["EE08", "e-MOS / Divider", "+4", "2.000", "10.000", "MODEL_VALID"],
    ["EE09", "e-MOS / Feedback", "+4", "4.000", "4.000", "MODEL_VALID"],
]
table = doc.add_table(rows=1, cols=6)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.style = "Table Grid"
headers = ["Case", "Device / Bias", "VGSQ (V)", "IDQ (mA)", "VDSQ (V)", "Status"]
for i, h in enumerate(headers):
    cell = table.rows[0].cells[i]
    cell.text = h
    set_cell_shading(cell, TH_BLUE)
    set_cell_margins(cell)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for r in cell.paragraphs[0].runs:
        set_thai_font(r, 9, True, "FFFFFF")
set_repeat_table_header(table.rows[0])
for row in rows:
    cells = table.add_row().cells
    for i, value in enumerate(row):
        cells[i].text = str(value)
        set_cell_margins(cells[i])
        if i == 0:
            set_cell_shading(cells[i], TH_PALE)
        for r in cells[i].paragraphs[0].runs:
            set_thai_font(r, 8.5, i == 0, TH_BLUE if i == 0 else "000000")

# Screenshots
add_heading(doc, "5. หลักฐานจากหน้า Web UI", 1)
for code in ["EE01", "EE02", "EE03", "EE04", "EE05", "EE06", "EE07", "EE08", "EE09"]:
    add_heading(doc, f"{code}", 2)
    image = SCREEN / f"{code}_report.png"
    if image.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(image), width=Inches(6.3))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rr = cap.add_run(f"รูปหน้าจอกรณี {code} ที่แสดง Q-point, สัญลักษณ์วงจร และกราฟ")
        set_thai_font(rr, 9, False, TH_GRAY)

add_heading(doc, "6. การตรวจ Sensitivity และ Model Limits", 1)
for text in [
    "เปลี่ยน RS: เส้น Bias และจุดตัดกับ Transfer Curve เปลี่ยนตามความชันของสมการ VGS = VG−ID·RS",
    "เปลี่ยน Gate Voltage: สำหรับ Fixed/Divider จุดทำงานและกระแสควรเปลี่ยนตามแรงดัน Gate",
    "เปลี่ยน VT ของ e-MOSFET: หาก VGS≤VT ระบบต้องรายงาน Cutoff",
    "กรณี VDD ต่ำ: ระบบต้องคงผลแต่ระบุ WARNING_NOT_SATURATION หาก VDS ไม่ผ่านเงื่อนไข region",
]:
    add_bullet(doc, text)

for image_name, title in [
    ("eMOSFET_cutoff.png", "กรณี e-MOSFET Cutoff"),
    ("jfet_low_vdd_warning.png", "กรณี JFET Low VDD Warning"),
]:
    add_heading(doc, title, 2)
    image = SCREEN / image_name
    if image.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(image), width=Inches(6.3))

add_heading(doc, "7. ตารางตรวจเกณฑ์ 10 คะแนน", 1)
rubric = [
    ("Device & Bias Coverage", "2", "รองรับ JFET/d-MOS/e-MOS และ EE01–EE09"),
    ("Q-point Equations & Units", "3", "แสดง IDQ(mA), VGS/VDS/Nodes(V), equations และ region check"),
    ("Engineering Graphs", "2", "Transfer/Bias intersection และ Drain Load Line"),
    ("Parameter Study & Model Validity", "2", "ปรับพารามิเตอร์, Cutoff และ Warning ใช้ข้อมูลเดียวกัน"),
    ("Demonstration & Engineering Explanation", "1", "มีตัวอย่างกรณีและอธิบายเหตุผลทางวิศวกรรม"),
]
table = doc.add_table(rows=1, cols=3)
table.style = "Table Grid"
table.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, h in enumerate(["เกณฑ์", "คะแนน", "หลักฐานในรายงาน"]):
    table.rows[0].cells[i].text = h
    set_cell_shading(table.rows[0].cells[i], TH_BLUE)
    for r in table.rows[0].cells[i].paragraphs[0].runs:
        set_thai_font(r, 9, True, "FFFFFF")
for row in rubric:
    cells = table.add_row().cells
    for i, v in enumerate(row):
        cells[i].text = v
        set_cell_margins(cells[i])
        for r in cells[i].paragraphs[0].runs:
            set_thai_font(r, 9, i == 1, TH_BLUE if i == 1 else "000000")

add_heading(doc, "8. คำถามสรุปการเรียนรู้", 1)
answers = [
    ("จุดตัด Transfer กับ Bias Line ให้ผลอะไร?", "ให้ IDQ และ VGSQ ซึ่งเป็นจุดที่สมการอุปกรณ์และสมการวงจรไบอัสใช้ร่วมกัน"),
    ("เหตุใด e-MOSFET ต้องพิจารณา VT และ Gate Bias ต่างจาก JFET?", "e-MOSFET ต้องมี VGS > VT จึงจะเกิดการนำกระแส และใช้ square-law ไม่ใช่ Shockley"),
    ("RS เปลี่ยนส่งผลต่อ Bias และ Q อย่างไร?", "RS ที่มากขึ้นทำให้ Source feedback เพิ่มแรงดัน VS และลด VGS/ID ในกรณีที่เหมาะสม"),
    ("Feedback กับ Self-Bias ต่างกันอย่างไร?", "Self-Bias ใช้ VG≈0 และ VGS=-ID·RS ส่วน Feedback กำหนด VG≈VDและเชื่อม Gate-Drain ผ่าน RG"),
    ("ผล Q ตัวเลขอาจไม่ใช่จุดใช้งานได้จริงอย่างไร?", "ต้องผ่าน physical root, cutoff และ saturation/operating-region check จึงอาจต้องเตือนหรือไม่ยืนยัน"),
]
for q, a in answers:
    p = doc.add_paragraph()
    r = p.add_run(q + " ")
    set_thai_font(r, 10, True, TH_BLUE)
    r = p.add_run(a)
    set_thai_font(r, 10, False, "000000")

add_heading(doc, "9. Checklist ก่อนส่งงาน", 1)
checklist = [
    "ระบบเปิดใช้งานได้",
    "ครอบคลุม EE01–EE09",
    "แสดงหน่วย V, kΩ และ mA ครบ",
    "แสดงจุดตัด Transfer/Bias และ Drain Load Line",
    "มีกรณีปรับพารามิเตอร์และกรณี Warning/Cutoff",
    "ทดสอบ unit test และบันทึกผล",
    "อัปเดต Repository URL และ commit ล่าสุด",
]
table = doc.add_table(rows=0, cols=2)
table.style = "Table Grid"
for text in checklist:
    row = table.add_row()
    row.cells[0].text = "☒"
    row.cells[1].text = text
    set_cell_margins(row.cells[0]); set_cell_margins(row.cells[1])
    for r in row.cells[0].paragraphs[0].runs:
        set_thai_font(r, 11, True, TH_TEAL)
    for r in row.cells[1].paragraphs[0].runs:
        set_thai_font(r, 10, False, "000000")

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(18)
r = p.add_run("— จบรายงาน —")
set_thai_font(r, 10, True, TH_GRAY)

# Metadata
props = doc.core_properties
props.title = "Lab 06 - FET Bias and Q-Point Analyzer"
props.subject = "ENG29 2121 Engineering Electronics"
props.author = "Student"

OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print(OUT)
