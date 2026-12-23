"""บันทึกผลตรวจลง CSV และเก็บภาพลง logs/

เฟส 2: เพิ่มการแจ้งเตือน (ESP32 / LINE) ต่อท้าย record() เมื่อ failed เป็น True
"""
import csv
from datetime import datetime

from common import ROOT, Result, write_image

COLUMNS = ["timestamp", "source", "result", "score", "defect_area_pct", "threshold", "min_defect_area_pct", "model_trained_at", "image"]


def record(cfg: dict, result: Result, source: str, threshold: float, min_area_pct: float, model_trained_at: str) -> str:
    """คืนค่า PASS หรือ FAIL หลังบันทึกแล้ว"""
    now = datetime.now()
    failed = result.is_fail(threshold, min_area_pct)
    verdict = "FAIL" if failed else "PASS"
    csv_path = ROOT / cfg["logging"]["csv"]
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    # เปิด CSV ก่อนเก็บภาพ ถ้าไฟล์ถูกล็อกจะได้ไม่มีภาพที่ไม่มีแถวข้อมูลคู่กัน
    try:
        f = csv_path.open("a", newline="", encoding="utf-8-sig" if not csv_path.exists() else "utf-8")
    except PermissionError as e:
        raise RuntimeError(f"ยังไม่ได้บันทึกผล: {csv_path.name} ถูกล็อก ให้ปิดไฟล์ใน Excel แล้วตรวจซ้ำ") from e
    with f:
        image_name = ""
        if failed or cfg["logging"]["save_pass_images"]:
            image_path = ROOT / cfg["logging"]["dir"] / verdict.lower() / f"{now:%Y%m%d}" / f"{now:%H%M%S_%f}.jpg"
            write_image(image_path, result.image)
            write_image(image_path.with_name(f"{image_path.stem}_heatmap.jpg"), result.heatmap(threshold))
            image_name = image_path.relative_to(ROOT).as_posix()
        writer = csv.writer(f)
        if f.tell() == 0:
            writer.writerow(COLUMNS)
        writer.writerow([
            f"{now:%Y-%m-%d %H:%M:%S}", source, verdict, f"{result.score:.3f}",
            f"{result.defect_area_pct(threshold):.3f}", threshold, min_area_pct, model_trained_at, image_name,
        ])
    return verdict
