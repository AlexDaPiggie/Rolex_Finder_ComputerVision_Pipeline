"""Scene 3 data: the version one models on one real photo (box, family scores, variant scores).

python prep_scene3.py detect | scores
"""
import json
import sys
from pathlib import Path

import torch
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
A = Path(__file__).parent / "assets"
torch.set_num_threads(4)
CENTER, TILT, DIAL = (557, 362), 32, 240  # middle of the dial, degrees, half size of the dial crop


def detect():
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor
    n = "IDEA-Research/grounding-dino-base"
    p, m = AutoProcessor.from_pretrained(n, local_files_only=True), AutoModelForZeroShotObjectDetection.from_pretrained(n, local_files_only=True).eval()
    im = Image.open(A / "daytona_black.jpg").convert("RGB")
    x = p(images=im, text="a wrist watch.", return_tensors="pt")
    with torch.no_grad():
        o = m(**x)
    k = o.logits[0].sigmoid().max(-1).values.argmax()
    cx, cy, w, h = o.pred_boxes[0, k].tolist()
    return {"box": [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], "box_score": o.logits[0, k].sigmoid().max().item()}


def scores():
    from transformers import pipeline
    from src.engines.common.rolex_classifier import build_eval_transform, create_model
    im = Image.open(A / "daytona_black.jpg").convert("RGB").rotate(-TILT, resample=Image.BICUBIC, center=CENTER)
    dial = im.crop((CENTER[0] - DIAL, CENTER[1] - DIAL, CENTER[0] + DIAL, CENTER[1] + DIAL))
    dial.save(A / "s3_dial.jpg", quality=93)
    c = torch.load(ROOT / "models/rolex_classifier_model.pt", map_location="cpu", weights_only=False)
    print({k: (v if not hasattr(v, "keys") else "dict") for k, v in c.items()} if len(c) < 20 else "plain state")
    names = c.get("class_names") or c.get("classes") or sorted(json.loads((ROOT / "assets/rolex_variants.json").read_text("utf8")))
    m = create_model(len(names), pretrained=False)
    m.load_state_dict(c.get("model_state_dict") or c.get("state_dict") or c)
    with torch.no_grad():
        q = m.eval()(build_eval_transform()(dial)[None]).softmax(1)[0].tolist()
    v = json.loads((ROOT / "assets/rolex_variants.json").read_text("utf8"))["daytona"]
    d = pipeline("zero-shot-image-classification", model="openai/clip-vit-base-patch16", device=-1)
    r = d(dial, candidate_labels=[x["clip_text"] for x in v])
    ids = {x["clip_text"]: x["id"] for x in v}
    return {"family": sorted(zip(names, q), key=lambda t: -t[1]), "variant": [(ids[x["label"]], x["score"]) for x in r]}


f = A / "scene3.json"
data = json.loads(f.read_text()) if f.exists() else {}
data.update(globals()[sys.argv[1]]())
f.write_text(json.dumps(data, indent=1))
print(json.dumps(data)[:1800])
