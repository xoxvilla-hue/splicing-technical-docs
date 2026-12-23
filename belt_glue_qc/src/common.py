"""ส่วนที่ train.py, capture.py และ predict_ui.py ใช้ร่วมกัน: config, ไฟล์ภาพ และผลตรวจ"""
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}


def load_config() -> dict:
    return yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))


def list_images(folder: Path) -> list[Path]:
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_EXTS)


def decode_image(data: bytes) -> np.ndarray:
    """bytes -> ภาพ BGR (หมุนตาม EXIF ของมือถือให้แล้ว)"""
    buf = np.frombuffer(data, np.uint8)
    image = cv2.imdecode(buf, cv2.IMREAD_COLOR) if buf.size else None
    if image is None:
        raise ValueError("เปิดภาพไม่ได้: ไฟล์เสียหรือไม่ใช่ไฟล์ภาพที่รองรับ (HEIC ของ iPhone ต้องแปลงเป็น JPG ก่อน)")
    return image


def read_image(path: Path) -> np.ndarray:
    # ไม่ใช้ cv2.imread เพราะบน Windows เปิด path ภาษาไทยไม่ได้
    try:
        return decode_image(path.read_bytes())
    except ValueError as e:
        raise ValueError(f"{path.name}: {e}") from e


def write_image(path: Path, image: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes())


def crop_roi(image: np.ndarray, roi: list[float]) -> np.ndarray:
    x0, y0, x1, y1 = roi
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise ValueError(f"roi ใน config.yaml ไม่ถูกต้อง: {roi} ต้องเป็น [ซ้าย, บน, ขวา, ล่าง] ค่า 0-1")
    h, w = image.shape[:2]
    return image[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]


@dataclass
class Result:
    image: np.ndarray      # ภาพ BGR หลังตัด ROI
    score_map: np.ndarray  # คะแนนต่อพิกเซล 1.0 = เกณฑ์จากภาพดี

    @property
    def score(self) -> float:
        return float(self.score_map.max())

    def defect_area_pct(self, threshold: float) -> float:
        return float((self.score_map > threshold).mean() * 100)

    def is_fail(self, threshold: float, min_area_pct: float) -> bool:
        area = self.defect_area_pct(threshold)
        return area > 0 and area >= min_area_pct

    def heatmap(self, threshold: float) -> np.ndarray:
        """ภาพซ้อน heatmap และเส้นขาวรอบบริเวณที่เกินเกณฑ์"""
        h, w = self.image.shape[:2]
        smap = cv2.resize(self.score_map, (w, h))
        # สเกลสีคงที่ (0.5-1.5 เท่าของ threshold) เพื่อให้เทียบสีข้ามภาพได้
        norm = np.clip((smap / threshold - 0.5) * 255, 0, 255).astype(np.uint8)
        out = cv2.addWeighted(self.image, 0.55, cv2.applyColorMap(norm, cv2.COLORMAP_JET), 0.45, 0)
        contours, _ = cv2.findContours((smap > threshold).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(out, contours, -1, (255, 255, 255), max(2, w // 300))
        return out
