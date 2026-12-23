"""เทรน PatchCore จากภาพที่ทากาวสมบูรณ์ใน dataset/normal

    python src/train.py

เรียก PatchcoreModel ของ anomalib โดยตรง ไม่ผ่าน Engine/Folder เพราะต้องตัด ROI,
หมุนภาพตาม EXIF และตั้งเกณฑ์จากภาพดีที่กันไว้เอง
"""
import random
import sys
import time
from datetime import datetime

import numpy as np
import torch
from timm.models import load_state_dict

from common import ROOT, crop_roi, list_images, load_config, read_image
from inspector import LAYERS, Inspector, PatchcoreModel, get_device, raw_score_map, to_tensor

MIN_IMAGES = 10


def build_model(cfg: dict) -> PatchcoreModel:
    weights = cfg["backbone_weights"]
    model = PatchcoreModel(layers=LAYERS, backbone=cfg["backbone"], pre_trained=not weights)
    if weights:
        extractor = model.feature_extractor.feature_extractor
        missing = extractor.load_state_dict(load_state_dict(ROOT / weights), strict=False).missing_keys
        if missing:
            sys.exit(f"ไฟล์ {weights} ไม่ตรงกับ backbone {cfg['backbone']}")
    return model


def main() -> None:
    cfg = load_config()
    tcfg, roi, size = cfg["train"], cfg["image"]["roi"], cfg["image"]["size"]
    device = get_device()
    started = time.time()

    paths = list_images(ROOT / tcfg["normal_dir"])
    if len(paths) < MIN_IMAGES:
        sys.exit(f"มีภาพใน {tcfg['normal_dir']} {len(paths)} ภาพ ต้องมีอย่างน้อย {MIN_IMAGES} (แนะนำ 50-100)")
    random.Random(0).shuffle(paths)
    n_holdout = max(3, round(len(paths) * tcfg["holdout_ratio"]))
    holdout, train = paths[:n_holdout], paths[n_holdout:]
    print(f"อุปกรณ์: {device} | ภาพดี: เทรน {len(train)}, ตั้งเกณฑ์ {len(holdout)}")

    torch.manual_seed(0)
    model = build_model(tcfg).to(device)
    model.train()
    for path in train:
        model(to_tensor(crop_roi(read_image(path), roi), size).to(device))
    model.subsample_embedding(tcfg["coreset_ratio"])
    model.eval()

    # เกณฑ์ = คะแนนสูงสุดที่ภาพดีซึ่งโมเดลไม่เคยเห็นทำได้ เผื่อด้วย mean + 3 SD
    peaks = np.array([raw_score_map(model, crop_roi(read_image(p), roi), size, device).max() for p in holdout])
    limit = float(max(peaks.max(), peaks.mean() + 3 * peaks.std()))

    model_path = ROOT / cfg["model_path"]
    model_path.parent.mkdir(parents=True, exist_ok=True)
    if model_path.exists():
        stamp = datetime.fromtimestamp(model_path.stat().st_mtime)
        backup = model_path.with_name(f"{model_path.stem}_{stamp:%Y%m%d_%H%M%S}{model_path.suffix}")
        model_path.replace(backup)
        print(f"สำรองโมเดลเดิมไว้ที่ {backup.name}")
    torch.save(
        {
            "state_dict": model.state_dict(),
            "backbone": tcfg["backbone"],
            "roi": roi,
            "size": size,
            "limit": limit,
            "trained_at": f"{datetime.now():%Y-%m-%d %H:%M:%S}",
        },
        model_path,
    )
    print(f"บันทึกโมเดล {model_path} ({time.time() - started:.0f} วินาที)")

    evaluate(cfg, holdout)


def evaluate(cfg: dict, holdout: list) -> None:
    inspector = Inspector(ROOT / cfg["model_path"])
    threshold, min_area = cfg["decision"]["threshold"], cfg["decision"]["min_defect_area_pct"]
    abnormal = list_images(ROOT / cfg["train"]["abnormal_dir"])
    print(f"\nผลตรวจที่ threshold={threshold}, พื้นที่ขั้นต่ำ={min_area}%")
    fails = {}
    for label, paths in (("normal", holdout), ("abnormal", abnormal)):
        fails[label] = 0
        for path in paths:
            r = inspector.inspect(read_image(path))
            failed = r.is_fail(threshold, min_area)
            fails[label] += failed
            print(f"  {label:8} {'FAIL' if failed else 'PASS'} score={r.score:.2f} area={r.defect_area_pct(threshold):5.2f}% {path.name}")
    print(f"ภาพดีที่ตีเป็นเสีย (Overkill): {fails['normal']}/{len(holdout)} (เกณฑ์ตั้งจากภาพชุดนี้เอง ตัวเลขจึงดูดีกว่าหน้างานจริง)")
    if abnormal:
        print(f"ภาพเสียที่หลุด (Escape): {len(abnormal) - fails['abnormal']}/{len(abnormal)}")
    else:
        print("ยังไม่มีภาพใน dataset/abnormal จึงยังวัดไม่ได้ว่าจับจุดเสียได้จริงหรือไม่")


if __name__ == "__main__":
    main()
