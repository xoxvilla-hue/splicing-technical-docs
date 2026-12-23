"""หน้าจอตรวจ QC

    streamlit run src/predict_ui.py
"""
import pandas as pd
import streamlit as st

from capture import open_camera
from common import ROOT, Result, decode_image, load_config
from inspector import Inspector
from notifier import record

st.set_page_config(page_title="ตรวจกาวผ้าใบสายพาน", layout="wide")
cfg = load_config()
model_path = ROOT / cfg["model_path"]


@st.cache_resource
def load_inspector(path: str, mtime: float) -> Inspector:  # mtime ทำให้โหลดใหม่เองหลังเทรนใหม่
    return Inspector(path)


def show(result: Result) -> None:
    failed = result.is_fail(threshold, min_area)
    color, text = ("#c62828", "FAIL - กาวไม่ทั่ว") if failed else ("#2e7d32", "PASS - กาวทั่ว")
    st.markdown(
        f"<div style='background:{color};color:white;text-align:center;font-size:3rem;"
        f"font-weight:700;padding:.4rem;border-radius:.5rem'>{text}</div>",
        unsafe_allow_html=True,
    )
    a, b = st.columns(2)
    a.metric("คะแนนผิดปกติสูงสุด", f"{result.score:.2f}", help=f"เกินเกณฑ์เมื่อมากกว่า {threshold:.2f}")
    b.metric("พื้นที่ผิดปกติ", f"{result.defect_area_pct(threshold):.2f} %")
    a.image(result.image, channels="BGR", caption="ภาพจริง (หลังตัด ROI)")
    b.image(result.heatmap(threshold), channels="BGR", caption="Heatmap (เส้นขาว = บริเวณเกินเกณฑ์)")


def save(result: Result, source: str) -> str | None:
    try:
        return record(cfg, result, source, threshold, min_area, inspector.trained_at)
    except (RuntimeError, OSError) as e:
        st.error(str(e))
        return None


st.title("ตรวจคุณภาพการทากาวบนผ้าใบสายพาน")
if not model_path.exists():
    st.error(f"ยังไม่มีโมเดลที่ {cfg['model_path']} ให้รัน: python src/train.py")
    st.stop()
inspector = load_inspector(str(model_path), model_path.stat().st_mtime)

with st.sidebar:
    st.header("เกณฑ์ตัดสิน")
    threshold = st.slider("Threshold", 0.5, 2.0, float(cfg["decision"]["threshold"]), 0.01,
                          help="ต่ำ = เข้ม (จับมากขึ้น), สูง = ผ่อน")
    min_area = st.slider("พื้นที่ขั้นต่ำที่ถือว่า FAIL (%)", 0.0, 5.0, float(cfg["decision"]["min_defect_area_pct"]), 0.05)
    st.caption("ค่านี้ใช้เฉพาะหน้าจอที่เปิดอยู่ ถ้าจะใช้ถาวรให้แก้ใน config.yaml")
    st.caption(f"โมเดลเทรนเมื่อ {inspector.trained_at} | ประมวลผลด้วย {inspector.device}")
    if inspector.roi != cfg["image"]["roi"] or inspector.size != cfg["image"]["size"]:
        st.warning("roi หรือ size ใน config.yaml ต่างจากตอนเทรน ระบบยังใช้ค่าเดิมจนกว่าจะเทรนใหม่")

tab_file, tab_live, tab_log = st.tabs(["ภาพนิ่ง", "ภาพสด", "ประวัติผลตรวจ"])

with tab_file:
    with st.form("file_form"):
        upload = st.file_uploader("เลือกภาพ", type=["jpg", "jpeg", "png", "bmp", "tif", "tiff", "webp"])
        submitted = st.form_submit_button("ตรวจและบันทึกผล", type="primary")
    if submitted:
        st.session_state.pop("checked", None)
        if upload is None:
            st.warning("ยังไม่ได้เลือกภาพ")
        else:
            try:
                result = inspector.inspect(decode_image(upload.getvalue()))
            except ValueError as e:
                st.error(str(e))
            else:
                st.session_state["checked"] = (result, upload.name, save(result, upload.name), threshold, min_area)
    if "checked" in st.session_state:
        result, name, saved, used_threshold, used_area = st.session_state["checked"]
        show(result)
        if saved:
            st.caption(f"{name}: บันทึกเป็น {saved} ที่ threshold {used_threshold:.2f}, พื้นที่ขั้นต่ำ {used_area:.2f}%")
            if (used_threshold, used_area) != (threshold, min_area):
                st.info("กำลังลองเกณฑ์ใหม่ ผลที่บันทึกไว้ยังเป็นของเกณฑ์เดิม กดตรวจอีกครั้งถ้าต้องการบันทึก")

with tab_live:
    st.caption("บันทึกผลเฉพาะเมื่อสถานะเปลี่ยน (PASS เป็น FAIL หรือกลับกัน) เพื่อไม่ให้ log ล้น")
    running = st.toggle("เปิดกล้องตรวจต่อเนื่อง")

    @st.fragment(run_every=cfg["live"]["interval_sec"] if running else None)
    def live() -> None:
        if not running:
            if "camera" in st.session_state:
                st.session_state.pop("camera").close()
            st.session_state.pop("last_verdict", None)
            return
        try:
            if "camera" not in st.session_state:
                st.session_state["camera"] = open_camera(cfg["camera"])
            frame = st.session_state["camera"].read()
        except (RuntimeError, NotImplementedError, ValueError) as e:
            if "camera" in st.session_state:
                st.session_state.pop("camera").close()  # รอบหน้าจะลองเปิดใหม่
            st.error(str(e))
            return
        result = inspector.inspect(frame)
        verdict = "FAIL" if result.is_fail(threshold, min_area) else "PASS"
        if verdict != st.session_state.get("last_verdict") and save(result, "live"):
            st.session_state["last_verdict"] = verdict
        show(result)

    live()

with tab_log:
    csv_path = ROOT / cfg["logging"]["csv"]
    if csv_path.exists():
        st.dataframe(pd.read_csv(csv_path, encoding="utf-8-sig").iloc[::-1], hide_index=True)
    else:
        st.info("ยังไม่มีผลตรวจ")
