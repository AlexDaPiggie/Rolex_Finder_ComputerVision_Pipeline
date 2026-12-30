"""
Modal jobs that build the small watch detector (YOLO11n), taught by Grounding DINO (GDINO) boxes.

1. label_boxes: GDINO labels boxes on non-test watch photos (and real-look augmented retailer photos).
   Writes a YOLO dataset to /data/det_ds.
2. train_yolo: trains yolo11n on that dataset, exports ONNX to /data/detector/watch_yolo11n.{pt,onnx}.

The real test photos are never used to train the detector.

Setup (Git Bash: export MSYS_NO_PATHCONV=1):
    modal volume put -f rolex-training-data data/otherwatches_all /det_src/otherwatches_all
    modal volume put -f rolex-training-data data/sky_dweller_web /det_src/sky_dweller_web
    modal volume put -f rolex-training-data data/variant_web /det_src/variant_web
Run:
    modal run experiments/modal/modal_detector.py::label
    modal run experiments/modal/modal_detector.py::train

Ultralytics is AGPL-3.0.
"""
import json
from pathlib import Path

import modal

APP_ROOT = Path(__file__).resolve().parents[2]
app = modal.App("rolex-detector")
volume = modal.Volume.from_name("rolex-training-data", create_if_missing=True)
hf_secret = modal.Secret.from_name("rolex-huggingface", required_keys=["HF_TOKEN"])
DATA = "/data"
SOURCES = ("otherwatches_all", "sky_dweller_web", "variant_web")
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def download_models():
    import os

    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

    token = os.environ["HF_TOKEN"]
    AutoProcessor.from_pretrained("IDEA-Research/grounding-dino-base", token=token)
    AutoModelForZeroShotObjectDetection.from_pretrained("IDEA-Research/grounding-dino-base", token=token)
    os.makedirs("/opt/yolo", exist_ok=True)
    os.chdir("/opt/yolo")
    from ultralytics import YOLO

    YOLO("yolo11n.pt")  # downloads the pretrained weights into /opt/yolo


image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libglib2.0-0")
    .pip_install_from_requirements(str(APP_ROOT / "requirements-api.txt"))
    .pip_install("ultralytics", "onnx", "onnxslim", "onnxruntime")
    .run_function(download_models, secrets=[hf_secret])
    .add_local_dir(APP_ROOT / "src", remote_path="/app/src", copy=True)
    .add_local_dir(APP_ROOT / "models", remote_path="/app/models", copy=True)
    .add_local_file(
        APP_ROOT / "data/processed/class_mapping.json", remote_path="/app/data/processed/class_mapping.json", copy=True
    )
    .env({"PYTHONPATH": "/app", "MODEL_DEVICE": "cuda", "HF_HOME": "/root/.cache/huggingface"})
    .workdir("/app")
)


def _class_names() -> list[str]:
    mapping = json.loads(Path("/app/data/processed/class_mapping.json").read_text(encoding="utf-8"))
    return [name for name, _ in sorted(mapping.items(), key=lambda kv: kv[1])]


def _shrink(img, max_side: int = 1280):
    scale = max_side / max(img.size)
    if scale < 1:
        img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))))
    return img


@app.function(image=image, gpu="L4", cpu=8, memory=16384, timeout=2 * 3600, volumes={DATA: volume}, secrets=[hf_secret])
def label_boxes(n_grouped: int = 3000) -> dict:
    """GDINO box labels for the detector training set. Writes a YOLO dataset, one class 'watch'."""
    import random
    import shutil

    from PIL import Image, ImageOps

    from src.detection.watch_cropper import detect_watch
    from src.training.real_aug import real_look_pil

    volume.reload()
    rng = random.Random(0)
    aug = real_look_pil()

    items = []  # (path, source, augment)
    for source in SOURCES:
        for path in sorted(Path(f"{DATA}/det_src/{source}").rglob("*")):
            if path.suffix.lower() in IMAGE_SUFFIXES:
                items.append((path, source, False))
    grouped = sorted(Path(f"{DATA}/grouped/train").glob("*/*.jpg"))
    rng.shuffle(grouped)
    for i, path in enumerate(grouped[:n_grouped]):
        items.append((path, "grouped", i % 2 == 0))  # half get the real-look chain (backgrounds, tilt, close-ups)
    rng.shuffle(items)
    print(len(items), "images to label", flush=True)

    root = Path(f"{DATA}/det_ds")
    if root.exists():
        shutil.rmtree(root)
    for sub in ("images/train", "images/val", "labels/train", "labels/val"):
        (root / sub).mkdir(parents=True)

    counts = {"train": 0, "val": 0, "boxes": 0, "background": 0}
    per_source = {}
    for n, (path, source, augment) in enumerate(items):
        try:
            img = _shrink(ImageOps.exif_transpose(Image.open(path)).convert("RGB"))
        except Exception as exc:
            print("skip", path, exc, flush=True)
            continue
        if augment:
            img = aug(img)
        dets = detect_watch(img)
        boxes = dets["boxes"].tolist()
        split = "val" if rng.random() < 0.1 else "train"
        name = f"{n:05d}_{source}"
        img.save(root / f"images/{split}/{name}.jpg", quality=95)
        w, h = img.size
        lines = []
        for x1, y1, x2, y2 in boxes:
            x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
            if x2 - x1 < 2 or y2 - y1 < 2:
                continue
            lines.append(f"0 {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}")
        (root / f"labels/{split}/{name}.txt").write_text("\n".join(lines), encoding="utf-8")
        counts[split] += 1
        counts["boxes"] += len(lines)
        counts["background"] += int(not lines)
        stat = per_source.setdefault(source, {"images": 0, "with_box": 0})
        stat["images"] += 1
        stat["with_box"] += int(bool(lines))
        if n % 200 == 0:
            print(f"{n}/{len(items)}", flush=True)
    (root / "data.yaml").write_text(
        f"path: {root}\ntrain: images/train\nval: images/val\nnames:\n  0: watch\n", encoding="utf-8"
    )
    volume.commit()
    return {**counts, "per_source": per_source}


@app.function(image=image, gpu="L4", cpu=8, memory=24576, timeout=3 * 3600, volumes={DATA: volume})
def train_yolo(epochs: int = 60) -> dict:
    """Train yolo11n on the GDINO-labelled set and export ONNX."""
    import os
    import shutil

    from ultralytics import YOLO

    volume.reload()
    shutil.copytree("/opt/yolo", "/tmp/yolo", dirs_exist_ok=True)
    os.chdir("/tmp/yolo")
    model = YOLO("/tmp/yolo/yolo11n.pt")
    model.train(data=f"{DATA}/det_ds/data.yaml", epochs=epochs, imgsz=640, batch=64, seed=0, workers=8,
                project="/tmp/runs", name="watch", exist_ok=True, plots=False, cache="ram")
    best = Path("/tmp/runs/watch/weights/best.pt")
    tuned = YOLO(str(best))
    metrics = tuned.val(data=f"{DATA}/det_ds/data.yaml", imgsz=640, plots=False)
    onnx_path = tuned.export(format="onnx", imgsz=640, opset=17, simplify=True)
    out = Path(f"{DATA}/detector")
    out.mkdir(exist_ok=True)
    shutil.copy2(best, out / "watch_yolo11n.pt")
    shutil.copy2(onnx_path, out / "watch_yolo11n.onnx")
    volume.commit()
    return {"map50": float(metrics.box.map50), "map50_95": float(metrics.box.map), "epochs": epochs}


@app.local_entrypoint()
def label(n_grouped: int = 3000):
    print(label_boxes.remote(n_grouped))


@app.local_entrypoint()
def train(epochs: int = 60):
    print(train_yolo.remote(epochs))
