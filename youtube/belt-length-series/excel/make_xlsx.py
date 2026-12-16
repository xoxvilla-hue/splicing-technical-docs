"""Build Belt_Length_Calculator.xlsx — the calculator promised in the
'สั่งสายพานให้ถูก ไม่ขาด ไม่เกิน' series (EP1-EP7).

Example inputs are the same numbers used in the videos, so a viewer can
check the file against the episodes.
Usage: python3 make_xlsx.py <out.xlsx>
"""
import sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule

FONT = 'Tahoma'
NAVY, YEL, INP, OUT, HEAD = '0A1A44', 'FFD400', 'FFF4B3', 'E3F2E6', 'DCE6F7'
thin = Side(style='thin', color='9AA8C4')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)


def f(bold=False, size=11, color='000000'):
    return Font(name=FONT, bold=bold, size=size, color=color)


def title(ws, text, sub):
    ws['A1'] = text
    ws['A1'].font = f(True, 16, NAVY)
    ws['A2'] = sub
    ws['A2'].font = f(False, 10, '55607A')


def section(ws, r, text):
    ws.cell(r, 1, text).font = f(True, 12, 'FFFFFF')
    for c in range(1, 6):
        ws.cell(r, c).fill = PatternFill('solid', fgColor=NAVY)


def row(ws, r, label, value, unit, note='', kind='in', fmt=None):
    """kind: 'in' = yellow input cell, 'out' = green formula cell."""
    ws.cell(r, 1, label).font = f()
    v = ws.cell(r, 2, value)
    v.font = f(kind == 'out', 12 if kind == 'out' else 11)
    v.fill = PatternFill('solid', fgColor=INP if kind == 'in' else OUT)
    v.alignment = Alignment(horizontal='right')
    if fmt:
        v.number_format = fmt
    ws.cell(r, 3, unit).font = f()
    ws.cell(r, 4, note).font = f(False, 10, '55607A')
    for c in range(1, 5):
        ws.cell(r, c).border = BOX


def widths(ws, w):
    for col, x in zip('ABCDEF', w):
        ws.column_dimensions[col].width = x


def dv(ws, kind, op, a, b, cells, msg):
    d = DataValidation(type=kind, operator=op, formula1=str(a), formula2=None if b is None else str(b),
                       showErrorMessage=True, errorTitle='ค่าไม่ถูกต้อง', error=msg)
    ws.add_data_validation(d)
    d.add(cells)


wb = Workbook()

# ---------------------------------------------------------------- Sheet 1
ws = wb.active
ws.title = 'คำนวณความยาว'
title(ws, 'คำนวณความยาวสายพานลำเลียง สำหรับสั่งซื้อ',
      'ช่องสีเหลือง = กรอก · ช่องสีเขียว = สูตร (ห้ามพิมพ์ทับ) · ตัวอย่างตรงกับคลิป EP1–EP6')
widths(ws, [44, 14, 7, 58])
section(ws, 4, '1) ค่าที่วัดหน้างาน (EP1–EP2)')
row(ws, 5, 'C  ระยะศูนย์กลางเพลาหัว ถึง ศูนย์กลางเพลาท้าย', 20, 'm', 'วัดศูนย์กลางเพลา ถึง ศูนย์กลางเพลา (ไม่ใช่ขอบพูลเลย์)', fmt='0.000')
row(ws, 6, 'D₁  เส้นผ่านศูนย์กลางพูลเลย์หัว (รวมยางหุ้ม)', 630, 'mm', 'วัดไม่ได้ตรงๆ → เส้นรอบวง ÷ π', fmt='#,##0.0')
row(ws, 7, 'D₂  เส้นผ่านศูนย์กลางพูลเลย์ท้าย (รวมยางหุ้ม)', 500, 'mm', 'พูลเลย์เท่ากัน → ใส่ค่าเดียวกับ D₁', fmt='#,##0.0')
row(ws, 8, 'ใช้ความยาวจากชีต "หลายพูลเลย์" แทนสูตร 2 พูลเลย์?', 'ไม่ใช่', '', 'แนวซับซ้อน / มี snub, bend, take-up (EP4) → เลือก "ใช่"')
row(ws, 9, 'X  ย้าย take-up (+ ยาวขึ้น / − สั้นลง)', 0, 'mm', 'ความยาวเปลี่ยน 2X (ผ่านขาไป + ขากลับ) (EP4)', fmt='#,##0')
section(ws, 11, '2) รอยต่อ (EP5) — ค่าขั้นและแนวเฉียงให้ใช้ตามตารางผู้ผลิต')
row(ws, 12, 'วิธีต่อ', 'Vulcanize', '', 'Vulcanize = ต่อแบบขั้นบันได · กิ๊บ = ไม่มีช่วงซ้อน')
row(ws, 13, 'จำนวนรอยต่อ', 1, 'จุด', 'สายพาน 1 เส้น ต่อปิดวง = 1 จุด', fmt='0')
row(ws, 14, 'n  จำนวนชั้นผ้าใบ', 4, 'ชั้น', 'เช่น EP630/4 → 4 ชั้น', fmt='0')
row(ws, 15, 'ความยาวขั้น (ต่อ 1 ขั้น)', 200, 'mm', '*ค่าตัวอย่าง ใช้ค่าจากตารางผู้ผลิต', fmt='#,##0')
row(ws, 16, 'W  หน้ากว้างสายพาน', 1000, 'mm', '', fmt='#,##0')
row(ws, 17, 'ตัวคูณแนวเฉียง (× W)', 0.3, '', 'ค่าที่นิยมใช้ ≈ 0.3 — ตรวจตามคู่มือผู้ผลิต', fmt='0.00')
row(ws, 18, 'เผื่อตัดแต่ง (ต่อ 1 รอยต่อ)', 100, 'mm', 'ต่อแบบกิ๊บ: ใส่ระยะเผื่อตัดหัวให้ได้ฉาก', fmt='#,##0')
section(ws, 20, '3) ผลลัพธ์')
row(ws, 21, '2C  ช่วงตรง บน + ล่าง', '=B5*2000', 'mm', '', 'out', '#,##0.0')
row(ws, 22, 'π(D₁+D₂)/2  ส่วนโค้งรอบพูลเลย์', '=PI()*(B6+B7)/2', 'mm', '', 'out', '#,##0.0')
row(ws, 23, '(D₁−D₂)²/4C  ชดเชยพูลเลย์ไม่เท่ากัน', '=(B6-B7)^2/(4*B5*1000)', 'mm', '', 'out', '#,##0.0')
row(ws, 24, 'L  ความยาวรอบสายพาน', "=IF(B8=\"ใช่\",'หลายพูลเลย์'!F24,B21+B22+B23)", 'mm',
    'สูตร 2 พูลเลย์ หรือผลรวมจากชีต "หลายพูลเลย์"', 'out', '#,##0.0')
row(ws, 25, '+ ปรับ take-up (2X)', '=2*B9', 'mm', '', 'out', '#,##0')
row(ws, 26, 'ความยาวรอยต่อ 1 จุด', '=IF(B12="Vulcanize",(B14-1)*B15+B17*B16,0)', 'mm',
    '(n−1) × ขั้น + ตัวคูณ × W', 'out', '#,##0.0')
row(ws, 27, 'รวมเผื่อรอยต่อ', '=B13*(B26+B18)', 'mm', 'จำนวนรอยต่อ × (รอยต่อ + เผื่อตัดแต่ง)', 'out', '#,##0.0')
row(ws, 28, 'ความยาวรวมที่ต้องใช้', '=B24+B25+B27', 'mm', '', 'out', '#,##0.0')
row(ws, 29, 'ความยาวสั่งซื้อ (ปัดขึ้นเป็นเมตรเต็ม)', '=ROUNDUP(B28/1000,0)', 'm', 'ใช้ค่านี้ในใบสั่งซื้อ', 'out', '0')
ws['B29'].font = f(True, 16, NAVY)
ws['B29'].fill = PatternFill('solid', fgColor=YEL)
ws['A31'] = 'ตรวจข้อมูล'
ws['A31'].font = f(True)
ws['B31'] = ('=IF(OR(B5<=0,B6<=0,B7<=0),"⚠ C, D₁, D₂ ต้องมากกว่า 0",'
             'IF(AND(B12="Vulcanize",B14<2),"⚠ Vulcanize ต้องมีผ้าใบอย่างน้อย 2 ชั้น",'
             'IF(B5*1000<(B6+B7),"⚠ C สั้นผิดปกติ ตรวจหน่วย (C เป็นเมตร)","✓ ข้อมูลครบ")))')
ws['B31'].font = f(True)
ws.merge_cells('B31:D31')
ws.conditional_formatting.add('B31', FormulaRule(formula=['LEFT(B31,1)="⚠"'], font=Font(name=FONT, bold=True, color='C00000')))
ws.conditional_formatting.add('B31', FormulaRule(formula=['LEFT(B31,1)="✓"'], font=Font(name=FONT, bold=True, color='1E7B34')))
section(ws, 33, 'สเปกที่ต้องแจ้งผู้ขายพร้อมความยาว (EP7)')
for i, (k, ex) in enumerate([('หน้ากว้าง', '=TEXT(B16,"#,##0")&" mm"'), ('ชนิด/ชั้นผ้าใบ', 'EP630/4'), ('ยางหน้า / ยางหลัง', '6 + 2 mm'),
                             ('ความยาว', '=B29&" m"'), ('วิธีต่อ', '=B12')]):
    r = 34 + i
    row(ws, r, k, ex, '', 'ตัวอย่าง — แก้ให้ตรงงานจริง' if i in (1, 2) else '', 'in' if i in (1, 2) else 'out')
dv(ws, 'decimal', 'greaterThan', 0, None, 'B5:B7', 'ต้องเป็นตัวเลขมากกว่า 0')
dv(ws, 'decimal', 'between', -100000, 100000, 'B9', 'ใส่ระยะเป็น mm (ติดลบได้)')
dv(ws, 'whole', 'between', 0, 20, 'B13', 'จำนวนรอยต่อ 0–20')
dv(ws, 'whole', 'between', 1, 10, 'B14', 'จำนวนชั้น 1–10')
dv(ws, 'decimal', 'between', 0, 5000, 'B15:B16', 'ตัวเลข 0–5,000 mm')
dv(ws, 'decimal', 'between', 0, 1, 'B17', 'ตัวคูณ 0–1')
dv(ws, 'decimal', 'between', 0, 1000, 'B18', 'ตัวเลข 0–1,000 mm')
lst = DataValidation(type='list', formula1='"ไม่ใช่,ใช่"', showErrorMessage=True)
ws.add_data_validation(lst)
lst.add('B8')
lst2 = DataValidation(type='list', formula1='"Vulcanize,กิ๊บ"', showErrorMessage=True)
ws.add_data_validation(lst2)
lst2.add('B12')

# ---------------------------------------------------------------- Sheet 2
w2 = wb.create_sheet('หลายพูลเลย์')
title(w2, 'แนวสายพานซับซ้อน — ช่วงตรง + ส่วนโค้ง (EP4)',
      'หยุดเครื่อง + LOTO ก่อนวัด · ส่วนโค้ง = π × D × มุมโอบ ÷ 360 · ตั้ง take-up ไว้ 25–30% ของระยะเลื่อนก่อนวัด')
widths(w2, [30, 16, 4, 30, 14, 16])
for c, h in zip('ABDEF', ['ช่วงตรง (ชื่อ/ตำแหน่ง)', 'ยาว (mm)', 'พูลเลย์ (ชื่อ)', 'D (mm)', 'มุมโอบ (องศา)']):
    w2[f'{c}4'] = h
    w2[f'{c}4'].font = f(True)
    w2[f'{c}4'].fill = PatternFill('solid', fgColor=HEAD)
w2['F4'].value = 'มุมโอบ (องศา)'
w2['G4'] = 'ส่วนโค้ง (mm)'
w2['G4'].font = f(True)
w2['G4'].fill = PatternFill('solid', fgColor=HEAD)
w2.column_dimensions['G'].width = 16
for r in range(5, 21):
    for c in 'ABDEF':
        w2[f'{c}{r}'].fill = PatternFill('solid', fgColor=INP)
        w2[f'{c}{r}'].border = BOX
        w2[f'{c}{r}'].font = f()
    w2[f'G{r}'] = f'=IF(OR(E{r}="",F{r}=""),"",PI()*E{r}*F{r}/360)'
    w2[f'G{r}'].fill = PatternFill('solid', fgColor=OUT)
    w2[f'G{r}'].border = BOX
    w2[f'G{r}'].number_format = '#,##0.0'
    w2[f'B{r}'].number_format = '#,##0'
w2['D5'], w2['E5'], w2['F5'] = 'ตัวอย่าง EP4: พูลเลย์หัว', 630, 210
w2['A22'] = 'รวมช่วงตรง (mm)'
w2['B22'] = '=SUM(B5:B20)'
w2['D22'] = 'รวมส่วนโค้ง (mm)'
w2['G22'] = '=SUM(G5:G20)'
w2['D24'] = 'L รวม (mm) → ใช้ในชีตแรกเมื่อเลือก "ใช่"'
w2['F24'] = '=B22+G22'
for c in ('A22', 'B22', 'D22', 'G22', 'D24', 'F24'):
    w2[c].font = f(True)
for c in ('B22', 'G22', 'F24'):
    w2[c].number_format = '#,##0.0'
    w2[c].fill = PatternFill('solid', fgColor=OUT)
w2['A26'] = 'ตัวอย่างแถวแรกคือค่าจากคลิป EP4 (π × 630 × 210 ÷ 360 = 1,154.5 mm) — ลบแล้วกรอกค่าจริง'
w2['A26'].font = f(False, 10, '55607A')
dv(w2, 'decimal', 'between', 0, 1000000, 'B5:B20', 'ความยาวเป็น mm (0 ขึ้นไป)')
dv(w2, 'decimal', 'between', 1, 5000, 'E5:E20', 'D เป็น mm')
dv(w2, 'decimal', 'between', 0, 360, 'F5:F20', 'มุมโอบ 0–360 องศา')

# ---------------------------------------------------------------- Sheet 3
w3 = wb.create_sheet('สายพานเก่า')
title(w3, 'คำนวณจากสายพานเส้นเก่า (EP3)', 'วางราบ ไม่ดึง วัดหัวถึงท้าย · สายพานเก่ายืดแล้ว ต้องหักส่วนที่ยืดออก')
widths(w3, [46, 14, 7, 56])
row(w3, 4, 'ความยาวสายพานเก่าที่วัดได้', 42.6, 'm', '', fmt='0.00')
row(w3, 5, 'ระยะเลื่อน take-up ทั้งหมด', 600, 'mm', '', fmt='#,##0')
row(w3, 6, 'ตำแหน่ง take-up ปัจจุบัน (นับจากจุดเริ่ม)', 550, 'mm', '', fmt='#,##0')
row(w3, 7, 'ตำแหน่งที่ควรตั้ง (% ของระยะเลื่อน)', 0.25, '', '25–30% (คำแนะนำผู้ผลิตทั่วไป)', fmt='0%')
row(w3, 9, 'ตำแหน่งที่ควรตั้ง', '=B5*B7', 'mm', '', 'out', '#,##0')
row(w3, 10, 'เลื่อนเกินไป', '=B6-B9', 'mm', '', 'out', '#,##0')
row(w3, 11, 'ความยาวที่ยืดออก (× 2 ขาไป-กลับ)', '=2*B10', 'mm', '', 'out', '#,##0')
row(w3, 12, 'ความยาวรอบสายพาน ที่ควรสั่ง (ก่อนเผื่อรอยต่อ)', '=B4-B11/1000', 'm', '', 'out', '0.00')
row(w3, 14, 'เทียบกับสูตร (ชีตแรก L)', "='คำนวณความยาว'!B24/1000", 'm', '', 'out', '0.00')
row(w3, 15, 'ต่างกัน', '=IF(B14=0,"",ABS(B12-B14)/B14)', '', '', 'out', '0.0%')
row(w3, 16, 'เกณฑ์ยอมรับ', 0.02, '', '*สมมติฐาน 2% — ปรับตามมาตรฐานหน้างาน', fmt='0%')
w3['A17'] = 'ผล'
w3['A17'].font = f(True)
w3['B17'] = '=IF(B15="","",IF(B15<=B16,"✓ ใกล้กัน เชื่อถือได้","⚠ ต่างกันมาก กลับไปวัดใหม่"))'
w3['B17'].font = f(True)
w3.merge_cells('B17:D17')
dv(w3, 'decimal', 'greaterThan', 0, None, 'B4:B5', 'ต้องมากกว่า 0')
dv(w3, 'decimal', 'between', 0, 1, 'B7', '0–100%')

# ---------------------------------------------------------------- Sheet 4
w4 = wb.create_sheet('ตรวจรับม้วน')
title(w4, 'ตรวจรับม้วนสายพาน (EP6)', 'L = π(D² − d²) ÷ 4t · ทุกค่าเป็น mm · วัดหลายจุดแล้วเฉลี่ย')
widths(w4, [46, 14, 7, 56])
row(w4, 4, 'เส้นรอบวงนอกม้วน จุดที่ 1', 2733, 'mm', 'พันสายวัดรอบม้วน', fmt='#,##0')
row(w4, 5, 'เส้นรอบวงนอกม้วน จุดที่ 2', None, 'mm', 'เว้นว่างได้', fmt='#,##0')
row(w4, 6, 'เส้นรอบวงนอกม้วน จุดที่ 3', None, 'mm', 'เว้นว่างได้', fmt='#,##0')
row(w4, 7, 'd  เส้นผ่านศูนย์กลางแกน', 300, 'mm', '', fmt='#,##0')
row(w4, 8, 't  ความหนาสายพาน จุดที่ 1', 12, 'mm', 'รวมยางหน้า + ผ้าใบ + ยางหลัง (วัดด้วยเวอร์เนีย)', fmt='0.0')
row(w4, 9, 't  ความหนาสายพาน จุดที่ 2', None, 'mm', 'เว้นว่างได้', fmt='0.0')
row(w4, 10, 't  ความหนาสายพาน จุดที่ 3', None, 'mm', 'เว้นว่างได้', fmt='0.0')
row(w4, 11, 'ความยาวที่สั่ง', "='คำนวณความยาว'!B29", 'm', 'ดึงจากชีตแรก — พิมพ์ทับได้ถ้าตรวจม้วนอื่น', 'in', '0.00')
row(w4, 12, 'เกณฑ์ฉิวเฉียด (เผื่อเหนือค่าสั่ง)', 0.01, '', '*สมมติฐาน 1% — ต่ำกว่านี้ให้คลี่วัดจริง', fmt='0%')
row(w4, 14, 'D เฉลี่ย = เส้นรอบวง ÷ π', '=IF(COUNT(B4:B6)=0,"",AVERAGE(B4:B6)/PI())', 'mm', '', 'out', '#,##0.0')
row(w4, 15, 't เฉลี่ย', '=IF(COUNT(B8:B10)=0,"",AVERAGE(B8:B10))', 'mm', '', 'out', '0.00')
row(w4, 16, 'L ความยาวในม้วน (คำนวณ)', '=IF(OR(B14="",B15="",B15<=0),"",PI()*(B14^2-B7^2)/(4*B15)/1000)',
    'm', '', 'out', '0.00')
w4['A18'] = 'ผลตรวจรับ'
w4['A18'].font = f(True, 12)
w4['B18'] = ('=IF(B16="","",IF(B16<B11,"✗ ไม่ผ่าน — สั้นกว่าที่สั่ง",'
             'IF(B16<B11*(1+B12),"⚠ ฉิวเฉียด — คลี่วัดจริง","✓ ผ่าน")))')
w4['B18'].font = f(True, 14)
w4.merge_cells('B18:D18')
for txt, col in (('✗', 'C00000'), ('⚠', 'C55A00'), ('✓', '1E7B34')):
    w4.conditional_formatting.add('B18', FormulaRule(formula=[f'LEFT(B18,1)="{txt}"'], font=Font(name=FONT, bold=True, size=14, color=col)))
w4['A20'] = 'ตรวจป้ายม้วนให้ตรงใบสั่งซื้อด้วย: หน้ากว้าง · ชนิด/ชั้นผ้าใบ · ความหนายางหน้า/หลัง · ความยาว'
w4['A21'] = 'ม้วนหลวม → ค่าที่คำนวณสูงเกินจริง · D ผิด 1 cm หรือ t ผิด 0.5 mm → ความยาวต่างได้ 1–2 m'
for c in ('A20', 'A21'):
    w4[c].font = f(False, 10, '55607A')
dv(w4, 'decimal', 'greaterThan', 0, None, 'B4:B10', 'ต้องมากกว่า 0')

# ---------------------------------------------------------------- Sheet 5
w5 = wb.create_sheet('วิธีใช้ & ทดสอบ')
title(w5, 'วิธีใช้ เงื่อนไข และชุดทดสอบ', 'ไฟล์ประกอบซีรีส์ "สั่งสายพานให้ถูก ไม่ขาด ไม่เกิน" 7 ตอน')
widths(w5, [34, 12, 12, 12, 14, 12, 12, 12, 12])
notes = [
    'เงื่อนไขการใช้',
    '1. หน่วย: C เป็นเมตร (m) · D, ขั้น, W, X, t, d เป็นมิลลิเมตร (mm)',
    '2. สูตร 2 พูลเลย์ ใช้ได้เฉพาะแนวตรง พูลเลย์หัว–ท้าย 2 ลูก · แนวซับซ้อนให้ใช้ชีต "หลายพูลเลย์"',
    '3. D ต้องวัดรวมยางหุ้มพูลเลย์ · C วัดจากศูนย์กลางเพลา ถึงศูนย์กลางเพลา',
    '4. ความยาวขั้น / ตัวคูณแนวเฉียง 0.3 เป็นค่าตัวอย่าง — ใช้ค่าจากตารางผู้ผลิตจริง · สายพานลวดเหล็กใช้ตารางแยก',
    '5. วัดทุกครั้งต้องหยุดเครื่อง + LOTO ห้ามวัดขณะสายพานวิ่ง',
    '6. เกณฑ์ 1% / 2% ในชีตตรวจรับและสายพานเก่า เป็นค่าสมมติ ปรับตามมาตรฐานหน้างาน',
    '',
    'วิธีตรวจความถูกต้อง: ตารางด้านล่างคำนวณซ้ำด้วยสูตรเดียวกัน แล้วเทียบกับค่าที่คิดมือ/ในคลิป — ทุกแถวต้องขึ้น PASS',
]
for i, t in enumerate(notes):
    w5.cell(4 + i, 1, t).font = f(i in (0, 8), 11 if i in (0, 8) else 10)
hdr = ['ทดสอบ', 'C (m)', 'D₁', 'D₂', 'L (สูตร)', 'คาดหวัง', 'ผล']
r0 = 15
for j, h in enumerate(hdr):
    c = w5.cell(r0, 1 + j, h)
    c.font = f(True)
    c.fill = PatternFill('solid', fgColor=HEAD)
cases = [('EP1 ตัวอย่างหลัก', 20, 630, 500, 41775.3), ('พูลเลย์เท่ากัน = 2C + πD', 10, 500, 500, 21570.8),
         ('C ผิดจากวัดขอบ (EP2) สั้น 565 mm', 19.435, 630, 500, 40645.3)]
for i, (nm, C, d1, d2, exp) in enumerate(cases):
    r = r0 + 1 + i
    w5.cell(r, 1, nm).font = f()
    for j, v in enumerate((C, d1, d2)):
        w5.cell(r, 2 + j, v).font = f()
    w5.cell(r, 5, f'=B{r}*2000+PI()*(C{r}+D{r})/2+(C{r}-D{r})^2/(4*B{r}*1000)').number_format = '#,##0.0'
    w5.cell(r, 6, exp).number_format = '#,##0.0'
    w5.cell(r, 7, f'=IF(ABS(E{r}-F{r})<0.1,"PASS","FAIL")').font = f(True)
r1 = r0 + 5
for j, h in enumerate(['ทดสอบ', 'ค่า 1', 'ค่า 2', 'ค่า 3', 'ผล (สูตร)', 'คาดหวัง', 'ผล']):
    c = w5.cell(r1, 1 + j, h)
    c.font = f(True)
    c.fill = PatternFill('solid', fgColor=HEAD)
extra = [('รอยต่อ (n=4, ขั้น 200, W 1000)', 4, 200, 1000, '=(B{r}-1)*C{r}+0.3*D{r}', 900),
         ('สั่งซื้อ 41,775.2 + 1,000 → m', 41775.2, 1000, None, '=ROUNDUP((B{r}+C{r})/1000,0)', 43),
         ('ม้วน D 870, d 300, t 12 → m', 870, 300, 12, '=PI()*(B{r}^2-C{r}^2)/(4*D{r})/1000', 43.6485),
         ('ม้วน D 860 (ผิด 1 cm) → m', 860, 300, 12, '=PI()*(B{r}^2-C{r}^2)/(4*D{r})/1000', 42.5162),
         ('ส่วนโค้ง D 630 มุม 210° (EP4)', 630, 210, None, '=PI()*B{r}*C{r}/360', 1154.5353),
         ('ย้าย take-up X = 150 → 2X', 150, None, None, '=2*B{r}', 300),
         ('สายพานเก่า 42.6, เกิน 400 mm → m', 42.6, 400, None, '=B{r}-2*C{r}/1000', 41.8)]
for i, (nm, a, b, c, fx, exp) in enumerate(extra):
    r = r1 + 1 + i
    w5.cell(r, 1, nm).font = f()
    for j, v in enumerate((a, b, c)):
        if v is not None:
            w5.cell(r, 2 + j, v).font = f()
    w5.cell(r, 5, fx.format(r=r)).number_format = '#,##0.000'
    w5.cell(r, 6, exp).number_format = '#,##0.000'
    w5.cell(r, 7, f'=IF(ABS(E{r}-F{r})<0.01,"PASS","FAIL")').font = f(True)
last = r1 + len(extra)
w5.cell(last + 2, 1, 'สรุปชุดทดสอบ').font = f(True, 12)
w5.cell(last + 2, 2, f'=IF(COUNTIF(G{r0+1}:G{last},"FAIL")=0,"✓ ผ่านทั้งหมด","✗ มีรายการไม่ผ่าน")').font = f(True, 12)
w5.cell(last + 3, 1, 'ชีตแรก (ค่าตัวอย่างเดิม) ต้องได้: L 41,775.2 mm · รอยต่อ 900 · รวม 42,775.2 · สั่ง 43 m · ตรวจรับม้วน 43.64 m ✓ ผ่าน').font = f(False, 10, '55607A')

for s in wb.worksheets:
    s.sheet_view.showGridLines = False
    s.freeze_panes = 'A4'
wb.calculation.fullCalcOnLoad = True
wb.save(sys.argv[1])
print('saved', sys.argv[1])
