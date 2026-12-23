"""เก็บภาพเข้า dataset/normal หรือ dataset/abnormal

    python src/capture.py files "C:\\Users\\me\\Pictures\\glue_ok"
    python src/capture.py files "C:\\Users\\me\\Pictures\\glue_ng" --label abnormal
    python src/capture.py webcam
"""
import argparse
import hashlib
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from common import ROOT, list_images, load_config, read_image, write_image


class WebcamCamera:
    def __init__(self, cfg: dict):
        source = cfg["source"]
        # DirectShow เปิดเว็บแคมบน Windows ได้เร็วกว่าค่าเริ่มต้น
        use_dshow = sys.platform == "win32" and isinstance(source, int)
        self.cap = cv2.VideoCapture(source, cv2.CAP_DSHOW if use_dshow else cv2.CAP_ANY)
        if not self.cap.isOpened():
            self.cap.release()
            raise RuntimeError(f"เปิดกล้อง source={source} ไม่ได้: ตรวจว่าเสียบกล้องแล้วและไม่มีโปรแกรมอื่นใช้อยู่")
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg["width"])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg["height"])
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # ลดภาพค้างเก่าใน buffer

    def read(self) -> np.ndarray:
        ok, frame = self.cap.read()
        if not ok:
            raise RuntimeError("อ่านภาพจากกล้องไม่ได้: กล้องอาจหลุด")
        return frame

    def close(self) -> None:
        self.cap.release()


class GigECamera:
    """เฟส 2: เติมโค้ด SDK ของรุ่นที่ซื้อ (Basler: pypylon, Hikrobot: MVS SDK)

    ต้องมีเมธอดเหมือน WebcamCamera: read() คืนภาพ BGR uint8 และ close()
    ส่วนอื่นของโปรแกรมไม่ต้องแก้
    """

    def __init__(self, cfg: dict):
        raise NotImplementedError("กล้อง GigE เป็นงานเฟส 2 ตอนนี้ให้ตั้ง camera.type: webcam ใน config.yaml")


def open_camera(cfg: dict):
    cameras = {"webcam": WebcamCamera, "gige": GigECamera}
    if cfg["type"] not in cameras:
        raise ValueError(f"camera.type ต้องเป็น {list(cameras)} ไม่ใช่ {cfg['type']!r}")
    return cameras[cfg["type"]](cfg)


def import_files(source: Path, dest: Path) -> None:
    if not source.is_dir():
        sys.exit(f"ไม่พบโฟลเดอร์: {source}")
    added = duplicate = 0
    for path in list_images(source):
        # ตั้งชื่อจากเนื้อไฟล์ ภาพซ้ำจึงไม่ถูกเก็บสองครั้ง
        target = dest / f"{hashlib.sha256(path.read_bytes()).hexdigest()[:16]}.jpg"
        if target.exists():
            duplicate += 1
            continue
        try:
            write_image(target, read_image(path))
            added += 1
        except ValueError as e:
            print(f"ข้าม {e}")
    unsupported = [p.name for p in source.iterdir() if p.suffix.lower() in {".heic", ".heif"}]
    if unsupported:
        print(f"ข้ามไฟล์ HEIC {len(unsupported)} ไฟล์: ต้องแปลงเป็น JPG ก่อน")
    print(f"เพิ่ม {added} ภาพ, ซ้ำ {duplicate} ภาพ -> {dest} (รวม {len(list_images(dest))} ภาพ)")


def capture_webcam(cfg: dict, dest: Path) -> None:
    # ใช้ tkinter แทน cv2.imshow เพราะ opencv ที่ anomalib ติดตั้งมาไม่มีหน้าต่างแสดงผล
    import tkinter as tk

    from PIL import Image, ImageTk

    camera = open_camera(cfg)
    try:
        root = tk.Tk()
        root.title(f"เก็บภาพ -> {dest.name}")
        view = tk.Label(root)
        view.pack()
        status = tk.Label(root, text="Spacebar = ถ่าย, Esc = ออก", font=("Tahoma", 14))
        status.pack()
        state = {"frame": None, "count": 0, "error": None}

        def update():
            try:
                state["frame"] = camera.read()
            except RuntimeError as e:
                state["error"] = e
                root.destroy()
                return
            h, w = state["frame"].shape[:2]
            small = cv2.resize(state["frame"], (960, round(h * 960 / w)))
            view.image = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)))
            view.configure(image=view.image)
            root.after(30, update)

        def snap(_event):
            if state["frame"] is None:
                return
            write_image(dest / f"{datetime.now():%Y%m%d_%H%M%S_%f}.jpg", state["frame"])
            state["count"] += 1
            status.configure(text=f"ถ่ายแล้ว {state['count']} ภาพ | Spacebar = ถ่าย, Esc = ออก")

        root.bind("<space>", snap)
        root.bind("<Escape>", lambda _event: root.destroy())
        update()
        root.mainloop()
    finally:
        camera.close()
    print(f"ถ่ายเพิ่ม {state['count']} ภาพ -> {dest} (รวม {len(list_images(dest))} ภาพ)")
    if state["error"]:
        sys.exit(str(state["error"]))


def main() -> None:
    parser = argparse.ArgumentParser(description="เก็บภาพเข้า dataset")
    sub = parser.add_subparsers(dest="mode", required=True)
    files = sub.add_parser("files", help="นำเข้าภาพทั้งโฟลเดอร์")
    files.add_argument("folder", type=Path)
    webcam = sub.add_parser("webcam", help="ถ่ายจากกล้องตาม config.yaml")
    for p in (files, webcam):
        p.add_argument("--label", choices=["normal", "abnormal"], default="normal")
    args = parser.parse_args()

    cfg = load_config()
    dest = ROOT / cfg["train"][f"{args.label}_dir"]
    dest.mkdir(parents=True, exist_ok=True)
    if args.mode == "files":
        import_files(args.folder, dest)
    else:
        try:
            capture_webcam(cfg["camera"], dest)
        except (RuntimeError, NotImplementedError) as e:
            sys.exit(str(e))


if __name__ == "__main__":
    main()
