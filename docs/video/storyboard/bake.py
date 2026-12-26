"""Pictures and numbers made with the project's own code: v1 steps, augmentations, embeddings. Run after prep_assets.py."""
import json
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

HERE = Path(__file__).parent
ROOT, A = HERE.resolve().parents[2], HERE / "assets"
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
A = HERE.resolve() / "assets"

import torch  # noqa: E402

from src.engines.common.siglip_onnx import load_image  # noqa: E402
from src.engines.fast.runtime import load_models  # noqa: E402
from src.training.real_aug import RandomBackground, RandomBlur, RandomGlare  # noqa: E402


def seed(n):
    random.seed(n), np.random.seed(n), torch.manual_seed(n)


def augment():
    im = ImageOps.pad(Image.open(A / "deepsea.jpg").convert("RGB"), (640, 640), color="white")
    im.save(A / "aug_0.jpg", quality=92)
    real_choice = random.choice
    for i, (cls, s) in enumerate(((RandomBackground, 11), (RandomGlare, 5), (RandomBlur, 3)), 1):
        best = -1.0
        for k in range(25):  # the strongest of 25 random draws, so the effect is visible in a video
            seed(s + k)
            # of the training backgrounds, show the leather one
            random.choice = lambda seq: "leather" if "leather" in seq else real_choice(seq)
            op = cls()
            op.p = 1.0
            cand = op(im)
            score = np.abs(np.asarray(cand, float) - np.asarray(im, float)).mean()
            if score > best:
                best, out = score, cand
        im = out
        im.save(A / f"aug_{i}.jpg", quality=92)
    random.choice = real_choice


def points():
    enc, ident = load_models()
    z = np.load("features_out/enc/extra.npz", allow_pickle=True)
    e = np.load("features_out/enc/siglip2-b16-256_real.npz", allow_pickle=True)
    from collections import defaultdict
    import csv
    import glob
    free = {}
    for m in glob.glob("data/*/manifest.csv"):
        for r in csv.DictReader(open(m, encoding="utf8")):
            lic = (r.get("licence") or r.get("license") or "").lower()
            f = (r.get("file") or r.get("path") or "").replace("\\", "/")
            if "nc" not in lic and "nd" not in lic and os.path.exists(f):
                free[os.path.basename(f)] = (f, r.get("creator") or r.get("author"), lic)
    drop = json.load(open("assets/training/real_exclude.json"))
    names = [str(f) for f in z["real_files"]]
    fam = defaultdict(list)
    for i, f in enumerate(names):
        k = f.replace("\\", "/").split("/")[0]
        if k in ("submariner", "sea_dweller", "daytona") and f not in drop and os.path.basename(f) in free:
            fam[k].append(i)
    ids = [i for v in fam.values() for i in v]
    y = np.array([k for k, v in fam.items() for _ in v])
    X = z["real_full"][ids]
    (A / "pts").mkdir(exist_ok=True)
    out = []
    for n, (i, k) in enumerate(zip(ids, y)):
        f, who, lic = free[os.path.basename(names[i])]
        ImageOps.fit(ImageOps.exif_transpose(Image.open(f)).convert("RGB"), (160, 160)).save(A / f"pts/{n:03d}.jpg", quality=88)
        out.append({"img": f"pts/{n:03d}.jpg", "family": k, "credit": f"{who}, {lic}"})
    clip_space(out)
    json.dump(out, open(A / "points.json", "w"), indent=0)
    print({k: len(v) for k, v in fam.items()})

    image = load_image((A / "panda.jpg").read_bytes())
    v = np.asarray(enc.embed([image]) if hasattr(enc, "embed") else enc([image])).reshape(-1, 768)[0]
    v = v / np.linalg.norm(v)
    sims = z["photo_emb"] / np.linalg.norm(z["photo_emb"], axis=1, keepdims=True) @ v
    json.dump({"embedding": [round(float(a), 4) for a in v],
               "gmt": [round(float(a), 4) for a in enc.embed([load_image((A / "v1_photo.jpg").read_bytes())]).reshape(-1)[:768]],
               "variants": [[str(a), round(float(b), 4)] for a, b in sorted(zip(z["photo_ids"], sims), key=lambda t: -t[1])]}, open(A / "panda.json", "w"))
    print(sorted(zip(sims.round(3), z["photo_ids"]))[::-1][:8], sims.min())


def clip_space(out):
    """Positions from CLIP, the model this part of the story is about. Same scale on all three axes, so distances are fair:
    axis 0 points from the average watch to the banana, axes 1 and 2 are where the watches differ most."""
    from transformers import CLIPModel, CLIPProcessor
    name = "openai/clip-vit-base-patch16"
    m, p = CLIPModel.from_pretrained(name, local_files_only=True).eval(), CLIPProcessor.from_pretrained(name, local_files_only=True)
    ims = [Image.open(A / f).convert("RGB") for f in [o["img"] for o in out] + ["panda.jpg", "banana.jpg"]]
    with torch.no_grad():
        v = m.visual_projection(m.vision_model(**p(images=ims, return_tensors="pt")).pooler_output).numpy()
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    c = v - v[:-2].mean(0)
    a = c[-1] / np.linalg.norm(c[-1])
    rest = c - np.outer(c @ a, a)
    axes = np.vstack([a, np.linalg.svd(rest[:-2], full_matrices=False)[2][:2]])
    q = (c @ axes.T).round(4).tolist()
    for o, xyz in zip(out, q):
        o["xyz"] = xyz
    json.dump({"panda": q[-2], "banana": q[-1], "numbers": v[-2][:6].round(4).tolist()}, open(A / "clip.json", "w"))
    print("spread of the watches", np.std(q[:-2], axis=0).round(3), "banana", q[-1], "panda", q[-2])


def tilted():
    """The v1 steps on one real tilted photo: box, upright, dial crop."""
    full = Image.open(A / "gmt_tilt.jpg").convert("RGB")
    w, h = full.size
    c = (0.436 * w, 0.487 * h)  # middle of the dial
    crop = lambda im, r: im.crop((int(c[0] - r * h), int(c[1] - r * h), int(c[0] + r * h), int(c[1] + r * h))).resize((700, 700), Image.LANCZOS)
    up = full.rotate(-58, resample=Image.BICUBIC, center=c, fillcolor=(150, 28, 62))
    left = int(0.123 * w)
    full.crop((left, 0, left + h, h)).save(A / "v1_photo.jpg", quality=93)
    crop(up, 0.4).save(A / "v1_up.jpg", quality=93)
    crop(up, 0.275).save(A / "v1_dial.jpg", quality=93)


if __name__ == "__main__":
    tilted()
    augment()
    points()
