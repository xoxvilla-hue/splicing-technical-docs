# belt_glue_qc: ตรวจกาวทาไม่ทั่วบนผ้าใบสายพาน

เทรนจากภาพ "ทากาวสมบูรณ์" อย่างเดียว (PatchCore) แล้วไฮไลต์จุดที่ต่างออกไป ทำงานในเครื่องทั้งหมด

| ไฟล์ | หน้าที่ |
|---|---|
| `config.yaml` | กล้อง, ROI, เกณฑ์ตัดสิน, path |
| `src/capture.py` | นำเข้าภาพจากโฟลเดอร์ หรือถ่ายจากเว็บแคม (จุดต่อ GigE อยู่ที่คลาส `GigECamera`) |
| `src/train.py` | เทรน ตั้งเกณฑ์ และรายงานผล Overkill/Escape |
| `src/predict_ui.py` | หน้าจอตรวจ Pass/Fail + Heatmap |
| `src/notifier.py` | บันทึก CSV และภาพ Fail |
| `src/common.py`, `src/inspector.py` | โค้ดที่ไฟล์ข้างบนใช้ร่วมกัน |

## ติดตั้ง (Windows 11, ทำครั้งเดียว ต้องต่อเน็ต)

เปิด PowerShell ในโฟลเดอร์ `belt_glue_qc`:

```powershell
winget install Python.Python.3.11
# ปิดแล้วเปิด PowerShell ใหม่
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## ทดสอบเฟส 1

**1. นำภาพเข้า** รองรับ JPG/PNG (iPhone ตั้ง Settings > Camera > Formats > Most Compatible)

```powershell
.\.venv\Scripts\python src\capture.py files "C:\Users\me\Pictures\glue_ok"
.\.venv\Scripts\python src\capture.py files "C:\Users\me\Pictures\glue_ng" --label abnormal
```

หรือถ่ายจากเว็บแคม (Spacebar = ถ่าย, Esc = ออก): `.\.venv\Scripts\python src\capture.py webcam`

- `normal` 50-100 ภาพ: ต้องทากาวครบจริงทุกภาพ ภาพเสียที่ปนเข้ามาทำให้ระบบมองจุดเสียแบบนั้นเป็นปกติ
- `abnormal` 10-20 ภาพ: ไม่ใช้เทรน ใช้วัดว่าจับได้จริงหรือไม่

**2. ตั้ง ROI** ใน `config.yaml` ถ้าภาพมีพื้น โต๊ะ หรือขอบสายพานติดมา

**3. เทรน** ครั้งแรกจะโหลด backbone จาก Hugging Face หลังจากนั้นไม่ต้องใช้เน็ต

```powershell
.\.venv\Scripts\python src\train.py
```

**4. เปิดหน้าจอตรวจ** ที่ http://localhost:8501 (หยุดด้วย Ctrl+C)

```powershell
.\.venv\Scripts\streamlit run src\predict_ui.py
```

### เทรนบน Google Colab (เมื่อโน้ตบุ๊กช้าเกินไป)

ภาพจะถูกส่งขึ้น Google จึงต้องได้รับอนุญาตจากโรงงานก่อน

1. zip โฟลเดอร์ `belt_glue_qc` (ไม่รวม `.venv`) อัปโหลดเข้า Colab แล้วเลือก Runtime แบบ GPU
2. รัน `!unzip -q belt_glue_qc.zip` แล้ว `!pip install -q anomalib==2.9.1` แล้ว `!python belt_glue_qc/src/train.py`
3. ดาวน์โหลด `belt_glue_qc/models/patchcore.pt` มาวางใน `models/` ของโน้ตบุ๊ก

## ถ่ายภาพให้ใช้ได้

- ระยะ มุม และไฟต้องเหมือนกันทุกภาพ ใช้ขาตั้ง ปิดแฟลช ล็อกโฟกัสและแสง
- ไฟส่องเฉียงจากด้านข้าง ให้ผิวกาวเงาต่างจากผ้าใบด้าน
- ถ้าตาคนมองในภาพไม่ออกว่าตรงไหนไม่มีกาว โมเดลก็มองไม่ออก ให้แก้ที่ไฟก่อน
- เปลี่ยนกล้อง ไฟ ระยะ ชนิดกาว หรือชนิดผ้าใบ ต้องเก็บภาพและเทรนใหม่

## ปรับเกณฑ์

คะแนน 1.0 คือเกณฑ์ที่ `train.py` ตั้งจากภาพดี 20% ที่กันไว้ ลองปรับในหน้าจอ แล้วนำค่าที่ใช้ได้ไปใส่ `config.yaml`

- ของเสียหลุด: ลด `threshold`
- ของดีโดนตีเสีย: เพิ่มภาพดีให้ครอบคลุมสภาพจริงแล้วเทรนใหม่ก่อน ถ้ายังไม่หายค่อยเพิ่ม `threshold`
- `defect_area_pct` ใช้เทียบระหว่างภาพเท่านั้น ไม่ใช่พื้นที่จริงของจุดเสีย เพราะ heatmap กว้างกว่าจุดเสียจริง

ถอยกลับโมเดลเก่า: ทุกครั้งที่เทรน โมเดลเดิมจะถูกเก็บเป็น `models/patchcore_<วันเวลา>.pt` ให้เปลี่ยนชื่อกลับเป็น `patchcore.pt`

## ปัญหาที่พบบ่อย

| อาการ | วิธีแก้ |
|---|---|
| "qc_result.csv ถูกล็อก" | ปิดไฟล์ใน Excel แล้วตรวจซ้ำ |
| เปิดกล้องไม่ได้ | ปิด Teams/Zoom หรือเปลี่ยน `camera.source` เป็น 1 |
| เครื่องเทรนไม่มีเน็ต | โหลด `model.safetensors` ของ `timm/resnet18.a1_in1k` จากเครื่องอื่น ใส่ path ที่ `train.backbone_weights` |
| อัปเดตแล้วพังเรื่อง `cv2` | อย่าติดตั้ง `opencv-python` เพิ่ม ให้ลบ `.venv` แล้วติดตั้งใหม่ |
