"""ส่วนโมเดล PatchCore ที่ train.py และ predict_ui.py ใช้ร่วมกัน"""
import warnings
from pathlib import Path

import cv2
import numpy as np
import torch

# ซ่อนคำเตือนภายในของ anomalib/timm ที่ไม่เกี่ยวกับการใช้งาน
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=DeprecationWarning)
from anomalib.models.image.patchcore.torch_model import PatchcoreModel

from common import Result, crop_roi

LAYERS = ["layer2", "layer3"]
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def to_tensor(cropped: np.ndarray, size: int) -> torch.Tensor:
    rgb = cv2.cvtColor(cv2.resize(cropped, (size, size), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
    return torch.from_numpy(((rgb.astype(np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1))[None]


def get_device() -> str:
    return "cuda" if torch.cuda.is_available() else "cpu"


class Inspector:
    """โหลดโมเดลที่เทรนแล้วและตรวจภาพ ทำงานได้โดยไม่ต้องต่อเน็ต"""

    def __init__(self, model_path: Path):
        self.device = get_device()
        ckpt = torch.load(model_path, map_location=self.device, weights_only=True)
        # ใช้ ROI และขนาดภาพที่บันทึกตอนเทรน เพื่อไม่ให้ตรวจด้วยค่าที่ต่างจากตอนเทรน
        self.roi, self.size, self.limit = ckpt["roi"], ckpt["size"], ckpt["limit"]
        self.trained_at = ckpt["trained_at"]
        self.model = PatchcoreModel(layers=LAYERS, backbone=ckpt["backbone"], pre_trained=False)
        self.model.memory_bank = ckpt["state_dict"]["memory_bank"]
        self.model.load_state_dict(ckpt["state_dict"])
        self.model.to(self.device).eval()

    def inspect(self, image: np.ndarray) -> Result:
        cropped = crop_roi(image, self.roi)
        return Result(cropped, raw_score_map(self.model, cropped, self.size, self.device) / self.limit)


@torch.inference_mode()
def raw_score_map(model: PatchcoreModel, cropped: np.ndarray, size: int, device: str) -> np.ndarray:
    return model(to_tensor(cropped, size).to(device)).anomaly_map[0, 0].float().cpu().numpy()
