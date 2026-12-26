"""
Embed more Rolex photos for the direct reference search, with the image model the fast engine uses.

- the Watch Detector's Rolex shop photos, read (never written) from the "watch-photos" volume
- our own retailer photos that have no saved embedding yet (the Datejust 41 line), sent with the call

Every photo gets two views, as in serving: the whole photo and its centre crop.

    modal run experiments/modal/modal_reference_photos.py            # all
    modal run experiments/modal/modal_reference_photos.py --limit 40 # quick check

Writes features_out/enc/reference_photos.npz.
"""
import csv
import re
import time
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
MODEL = "google/siglip2-base-patch16-256"
SPLIT = ROOT.parent / "Watch_Detector_DeepLearning_Model/data/shop_feeds/split.csv"
CLEAN_FULL = ROOT.parent / "Watch_Detector_DeepLearning_Model/data/shop_feeds/clean_full.csv"
OUTPUT = ROOT / "features_out/enc/reference_photos.npz"
WORKERS, BATCH = 8, 400  # small batches: one slow worker cannot hold up or lose the rest

app = modal.App("rolex-reference-photos")
photos = modal.Volume.from_name("watch-photos").read_only()
image = (modal.Image.debian_slim(python_version="3.11")
         .pip_install("torch==2.8.0", "transformers==4.57.1", "pillow==11.3.0", "numpy==2.2.6", "python-dotenv")
         .run_commands(f"python -c \"from huggingface_hub import snapshot_download; snapshot_download('{MODEL}')\"")
         .add_local_python_source("src"))


@app.function(image=image, gpu="T4", cpu=8, memory=8192, timeout=600, retries=2, volumes={"/photos": photos},
              max_containers=WORKERS)
def embed(items: list) -> bytes:
    """items: paths on the volume, or the photo's bytes. Returns float16 (n, 2, 768) as npy; zeros when unreadable."""
    import io
    from concurrent.futures import ThreadPoolExecutor

    import numpy as np
    import torch
    from transformers import SiglipVisionModel

    from src.engines.common.siglip_onnx import centre_crop, load_image, preprocess

    model = globals().get("_model")
    if model is None:
        model = globals()["_model"] = SiglipVisionModel.from_pretrained(MODEL).eval().cuda().half()

    def views(item):
        try:
            photo = load_image(item if isinstance(item, bytes) else (Path("/photos") / item).read_bytes())
        except (OSError, ValueError):
            return None
        return np.concatenate([preprocess(photo), preprocess(centre_crop(photo))])

    out = np.zeros((len(items), 2, 768), dtype=np.float16)
    with ThreadPoolExecutor(8) as pool:
        for start in range(0, len(items), 128):
            loaded = list(pool.map(views, items[start:start + 128]))
            good = [i for i, v in enumerate(loaded) if v is not None]
            if not good:
                continue
            pixels = torch.from_numpy(np.concatenate([loaded[i] for i in good])).cuda().half()
            with torch.inference_mode():
                features = model(pixel_values=pixels).pooler_output.float()
            features = torch.nn.functional.normalize(features, dim=1).cpu().numpy().reshape(len(good), 2, 768)
            out[[start + i for i in good]] = features
    buffer = io.BytesIO()
    np.save(buffer, out)
    return buffer.getvalue()


def wanted() -> list[dict]:
    """One row per photo to embed."""
    import numpy as np

    rows = []
    seen = set()
    dropped = set()
    split_retailers = set()
    with open(SPLIT, encoding="utf-8", newline="") as file:
        for r in csv.DictReader(file):
            if r["brand_key"] != "rolex":
                continue
            split_retailers.add(r["retailer"])
            if r["drop"]:
                dropped.add(r["local_path"])
                continue
            if r["split"] == "index" and re.match(r"\d{4}", r["reference_key"]):
                seen.add(r["local_path"])
                rows.append({"item": r["local_path"], "path": r["local_path"], "reference": r["reference_key"].upper(),
                             "source": r["retailer"], "title": f'{r["model"]} {r["configuration"]}'.strip(),
                             "page": r["listing_url"] or r["image_url"], "image_url": r["image_url"]})
    with open(CLEAN_FULL, encoding="utf-8", newline="") as file:
        for r in csv.DictReader(file):
            if r["brand_key"] != "rolex" or r["retailer"] in split_retailers:
                continue
            lp = r["local_path"]
            if lp in dropped or lp in seen or not re.match(r"\d{4}", r["reference_key"]):
                continue
            seen.add(lp)
            rows.append({"item": lp, "path": lp, "reference": r["reference_key"].upper(),
                         "source": r["retailer"], "title": f'{r["model"]} {r["configuration"]}'.strip(),
                         "page": r["listing_url"] or r["image_url"], "image_url": r["image_url"]})
    done = set()
    for split in ("train", "val"):
        with np.load(ROOT / f"features_out/enc/siglip2-b16-256_{split}.npz") as data:
            done |= {key.split("/")[-1] for key in data["keys"]}
    with open(ROOT / "data/manifests/images.csv", encoding="utf-8", newline="") as file:
        for r in csv.DictReader(file):
            path = ROOT / r["local_path"].replace("\\", "/")
            if r["label"] == "datejust41" and r["status"] == "downloaded" and r["image_id"] not in done and path.exists():
                rows.append({"item": path.read_bytes(), "path": r["local_path"], "reference": "", "source": r["source_name"],
                             "title": r["listing_title"], "page": r["image_url"], "image_url": r["image_url"]})
    return rows


@app.local_entrypoint()
def main(limit: int = 0):
    import io

    import numpy as np

    start = time.time()
    rows = wanted()
    print(len(rows), "photos", flush=True)
    if limit:
        rows = rows[:limit // 2] + rows[-limit // 2:]
    vectors = np.zeros((len(rows), 2, 768), dtype=np.float16)
    cached: dict[str, np.ndarray] = {}
    if not limit and OUTPUT.exists():
        with np.load(OUTPUT, allow_pickle=False) as prev:
            for p, v in zip(prev["path"], prev["vectors"]):
                if v.any():
                    cached[str(p)] = v
    todo_idx = []
    for idx, r in enumerate(rows):
        vec = cached.get(r["path"])
        if vec is not None:
            vectors[idx] = vec
        else:
            todo_idx.append(idx)
    print(f"cached {len(rows) - len(todo_idx)}, embedding {len(todo_idx)}", flush=True)
    if todo_idx:
        starts = range(0, len(todo_idx), BATCH)
        batches = [[rows[j]["item"] for j in todo_idx[i:i + BATCH]] for i in starts]
        for i, data in zip(starts, embed.map(batches)):
            chunk = np.load(io.BytesIO(data))
            for k, j in enumerate(todo_idx[i:i + BATCH]):
                vectors[j] = chunk[k]
            print("done", min(i + BATCH, len(todo_idx)), "/", len(todo_idx), round(time.time() - start), "s", flush=True)
    output = OUTPUT.with_name("reference_photos_check.npz") if limit else OUTPUT
    np.savez(output, vectors=vectors, **{k: np.array([r[k] for r in rows]) for k in ("path", "reference", "source", "title", "page", "image_url")})
    print("unreadable", int((~vectors.any(axis=(1, 2))).sum()), "saved", output, flush=True)
