"""Scene 4 data: the real version one pipeline on open-licence photos (family guess and how sure it is).

modal run prep_scene4.py     -> assets/scene4.json (about a minute, four small GPUs)
The photos are the ones in assets/tiles, same numbers.
"""
import json
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
SKIP = (123, 128, 158, 58, 98, 124, 125, 127, 173, 133, 136, 148, 143, 178)


def weights():
    from huggingface_hub import snapshot_download
    snapshot_download("IDEA-Research/grounding-dino-base", ignore_patterns=["*.bin", "*.pth"])


image = (modal.Image.debian_slim("3.11")
         .pip_install("torch==2.6.0", "torchvision==0.21.0", "transformers==4.51.3", "opencv-python-headless", "pillow", "numpy", "python-dotenv", "huggingface_hub")
         .run_function(weights))
if modal.is_local():
    ROOT = HERE.parents[2]
    image = image.add_local_dir(ROOT / "src", "/root/src", ignore=["**/__pycache__"]).add_local_file(ROOT / "models/rolex_classifier_model.pt", "/root/v1.pt")
app = modal.App("rolex-video-scene4", image=image)


@app.function(gpu="T4", timeout=600)
def run(batch):
    import io

    import torch
    from PIL import Image

    from src.detection import watch_cropper as crop
    from src.engines.common.rolex_classifier import build_eval_transform, create_model
    c = torch.load("/root/v1.pt", map_location="cpu", weights_only=False)
    net = create_model(len(c["class_names"]), pretrained=False)
    net.load_state_dict(c["model_state_dict"])
    net.eval()
    out = []
    for k, raw in batch:
        dial, info, _ = crop.crop_watch_stages(Image.open(io.BytesIO(raw)).convert("RGB"))
        with torch.no_grad():
            q = net(build_eval_transform()(dial.convert("RGB"))[None]).softmax(1)[0]
        out.append((k, c["class_names"][int(q.argmax())], round(float(q.max()), 4), info.get("reason") != "no_watch_detected"))
    return out


@app.local_entrypoint()
def main():
    import io

    import numpy as np
    from PIL import ImageOps

    from prep_assets import load, pool  # this also moves to the project root
    hashes, rows, jobs = [], [], []
    for i, (fam, lic, f, who) in enumerate(pool()):
        if i in SKIP:
            continue
        h = np.asarray(ImageOps.fit(load(f, 700), (240, 240)).convert("L").resize((9, 8)), int)
        h = (h[:, 1:] > h[:, :-1]).ravel()
        if any((h != o).sum() < 9 for o in hashes):
            continue
        hashes.append(h)
        b = io.BytesIO()
        load(f, 1300).save(b, "JPEG", quality=95)
        jobs.append((f"{len(rows):03d}", b.getvalue()))
        rows.append((fam, lic, f, who))
    done = {}
    for part in run.map([jobs[i::4] for i in range(4)]):
        for k, guess, sure, found in part:
            fam, lic, f, who = rows[int(k)]
            done[k] = {"file": f, "true": fam, "guess": guess, "sure": sure, "found": found, "who": who, "licence": lic}
    (HERE / "assets/scene4.json").write_text(json.dumps(dict(sorted(done.items())), indent=1, ensure_ascii=False), "utf8")
    print("END", len(done), "photos,", sum(d["true"] == d["guess"] for d in done.values()), "right")
