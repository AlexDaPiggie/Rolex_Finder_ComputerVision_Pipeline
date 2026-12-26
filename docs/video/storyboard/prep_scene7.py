"""Pictures and numbers for scene 7. Needs data/realworld and models/clip_head.pt.

python prep_scene7.py web     -> assets/s7/web_*.jpg, everyday photos (CC0 or public domain only) from Wikimedia Commons
python prep_scene7.py space   -> assets/scene7.json, where CLIP puts real watch photos

The space is a true view of CLIP's 512 numbers. Two axes span the plane in which the trained layer
separates Daytona, Submariner and Datejust, so its borders are straight lines there and exact. The third axis points at the banana;
scene 7 draws that axis at its own scale, so it shows the order of distances, not their size.
"""
import io
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT, HERE = Path(__file__).resolve().parents[3], Path(__file__).resolve().parent
A, OUT = HERE / "assets", HERE / "assets/s7"
THINGS = ("dog", "cat", "horse", "bird", "elephant", "butterfly", "pizza", "bread", "strawberries", "coffee cup", "mountain", "beach", "waterfall", "forest",
          "city street", "bridge", "train", "bicycle", "airplane", "sailboat", "guitar", "piano", "flower", "sunflower", "castle", "lighthouse", "wrist watch",
          "pocket watch", "clock tower", "moon", "snow", "tractor", "library books", "chair", "market fruit", "hot air balloon")
FAMILIES = ("daytona", "submariner", "datejust")


def web():
    import time

    import requests
    api, head = "https://commons.wikimedia.org/w/api.php", {"User-Agent": "open-licence-image-fetch/0.1"}

    def get(url, **kw):  # one at a time and slowly, or Commons answers 429
        for wait in (0.6, 5, 15):
            time.sleep(wait)
            r = requests.get(url, headers=head, timeout=15, **kw)
            if r.status_code != 429:
                break
        return r

    def one(q):
        out = []
        for cat in ('incategory:"CC-Zero" incategory:"Quality images"', 'incategory:"CC-Zero"'):
            r = get(api, params={
                "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{q} {cat} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 8,
                "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 330})
            if r.status_code != 200:
                print(q, r.status_code)
                return out
            for x in sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda x: x["index"]):
                i = x["imageinfo"][0]
                lic = i["extmetadata"].get("LicenseShortName", {}).get("value", "")
                free = lic.startswith("CC0") or lic.startswith("Public domain")
                if len(out) == 5 or not free or x["title"] in [o[1]["title"] for o in out] or max(i["width"], i["height"]) > 2.2 * min(i["width"], i["height"]):
                    continue
                g = get(i["thumburl"])
                if g.status_code == 200:
                    im = Image.open(io.BytesIO(g.content)).convert("RGB")
                    out.append((ImageOps.fit(im, (240, 240), Image.LANCZOS), {"what": q, "title": x["title"], "licence": lic, "page": i["descriptionurl"]}))
            if len(out) == 5:
                break
        return out
    found = [x for q in THINGS for x in one(q)]
    for n, (im, _) in enumerate(found):
        im.save(OUT / f"web_{n:03d}.jpg", quality=90)
    (A / "scene7_web.json").write_text(json.dumps([r for _, r in found], indent=0, ensure_ascii=False), "utf8")
    print("END", len(found), "photos")


def space():
    import torch
    from transformers import CLIPImageProcessor, CLIPVisionModelWithProjection
    name = "openai/clip-vit-base-patch16"
    net, prep = CLIPVisionModelWithProjection.from_pretrained(name, local_files_only=True).eval(), CLIPImageProcessor.from_pretrained(name, local_files_only=True)

    def embed(ims):
        out = []
        for i in range(0, len(ims), 8):
            with torch.no_grad():
                out.append(net(**prep(images=ims[i:i + 8], return_tensors="pt")).image_embeds.numpy())
        v = np.vstack(out)
        return v / np.linalg.norm(v, axis=1, keepdims=True)
    skip = ("010", "025", "059", "061", "088", "104", "117", "121")  # the same photos scene 4 leaves out
    rows, ims = [], []
    for k, r in json.loads((A / "scene4.json").read_text("utf8")).items():
        if r["true"] in FAMILIES and k not in skip:
            im = ImageOps.exif_transpose(Image.open(r["file"])).convert("RGB")
            im.thumbnail((700, 700))
            ims.append(im)
            rows.append({"tile": k, "family": r["true"]})
    v = embed(ims)
    extra = embed([Image.open(A / "banana.jpg").convert("RGB"), Image.open(A / "daytona_black.jpg").convert("RGB")])
    c = torch.load(ROOT / "models/clip_head.pt", map_location="cpu", weights_only=False)
    ids = [c["class_names"].index(f) for f in FAMILIES]
    w, b = c["weight"].numpy()[ids], c["bias"].numpy()[ids] / c["scale"]
    fam = np.array([r["family"] for r in rows])
    mid = np.mean([v[fam == f].mean(0) for f in FAMILIES], 0)
    e1 = w[0] - w[1]
    e1 /= np.linalg.norm(e1)
    e2 = w[2] - (w[0] + w[1]) / 2
    e2 -= e2 @ e1 * e1
    e2 /= np.linalg.norm(e2)
    e3 = extra[0] - mid
    e3 -= e3 @ e1 * e1 + e3 @ e2 * e2
    e3 /= np.linalg.norm(e3)
    axes = np.vstack([e1, e2, e3])
    q, qe = (v - mid) @ axes.T, (extra - mid) @ axes.T
    guess = (v @ w.T + b).argmax(1)
    print("spread", q.std(0).round(3), "banana", qe[0].round(3), "hero", qe[1].round(3))
    for i, f in enumerate(FAMILIES):
        k = fam == f
        print(f, k.sum(), "mean", q[k].mean(0).round(3), "on its side", (guess[k] == i).mean().round(2))
    cos = v @ extra[0]
    print("banana to watches, cosine", cos.mean().round(3), "watch to watch", (v @ v.T).mean().round(3))
    for i, r in enumerate(rows):
        r.update(xyz=q[i].round(4).tolist(), side=FAMILIES[guess[i]])
    plane = {"w": (w @ axes[:2].T).round(5).tolist(), "b": (w @ mid + b).round(5).tolist()}  # score of family k at (x, y) = w[k] . (x, y) + b[k]
    data = {"photos": rows, "plane": plane, "banana": qe[0].round(4).tolist(), "hero": qe[1].round(4).tolist(), "numbers": extra[1].round(4).tolist()}
    (A / "scene7.json").write_text(json.dumps(data, ensure_ascii=False), "utf8")
    print(len(rows), "real photos")


if __name__ == "__main__":
    os.chdir(ROOT)
    OUT.mkdir(exist_ok=True)
    {"web": web, "space": space}[sys.argv[1]]()
