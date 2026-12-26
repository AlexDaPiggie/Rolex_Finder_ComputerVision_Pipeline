"""Data and photos of scene 10, from the live model: python docs/video/storyboard/prep_scene10.py (run in the repository root).

Writes assets/scene10.json and assets/s10/. The outline of California is public domain (US Census, via PublicaMundi).
"""
import csv
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, ".")
from src.engines.common.siglip_onnx import centre_crop
from src.engines.fast import runtime
from src.engines.fast.identify import family_probabilities

HERE = Path(__file__).parent
OUT = HERE / "assets/s10"
OUT.mkdir(exist_ok=True)
AVERAGED = "daytona_steel_bezel"  # the variant whose photos melt into one point
STATES = "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json"


def square(path, n, name):
    im = Image.open(path).convert("RGB")
    s = min(im.size)
    x, y = (im.width - s) // 2, (im.height - s) // 2
    im.crop((x, y, x + s, y + s)).resize((n, n), Image.LANCZOS).save(OUT / name, quality=92)


def main():
    enc, idn = runtime.load_models()

    def ask(im):
        """Similarity and final score of every variant, and the family votes."""
        e = enc.embed([im, centre_crop(im)])
        p = family_probabilities(e, idn.weight, idn.bias, idn.scale)
        q = e.mean(0)
        q /= np.linalg.norm(q)
        s = idn.similarities(q)
        return q, s, idn.sim_scale * s + idn.family_weight * np.log(p[idn.prototype_family] + 1e-6), p

    q, sim, score, p = ask(Image.open(HERE / "assets/panda.jpg").convert("RGB"))
    ids = idn.prototype_ids
    mid = idn.prototypes.mean(0)
    axes = np.linalg.svd(idn.prototypes - mid, full_matrices=False)[2][:3]
    photos, files = idn.gallery[AVERAGED][0], [f["file"] for f in idn.gallery[AVERAGED][1]]
    place = lambda v: np.round((v - mid) @ axes.T, 4).tolist()
    for i in ids:
        square(f"assets/gallery/variants/{i}.jpg", 260, f"{i}.jpg")
    for n, f in enumerate(files):
        square(f"assets/gallery/variant_gallery/{f}", 200, f"avg_{n:02d}.jpg")

    tests = []
    meta = {Path(r["file"].replace("\\", "/")).name: r for r in csv.DictReader(open("data/realworld/manifest.csv", encoding="utf8", errors="ignore"))}
    for n, r in enumerate(json.loads(Path("experiments/results/real_variant_results.json").read_text("utf8"))):
        im = Image.open(r["file"]).convert("RGB")
        s = ask(im)[2]
        s[ids.index("submariner_comex")] = -99  # the site never puts it first
        order = np.argsort(-s)
        m = meta.get(Path(r["file"]).name)
        licence = m["licence"] if m else "commons"
        square(r["file"], 300, f"test_{n:02d}.jpg")
        tests.append({"variant": r["variant"], "family": r["family"], "licence": licence, "by": m["creator"] if m else r["title"],
                      "before": r["ids"][0] == r["variant"], "after": ids[order[0]] == r["variant"], "margin": round(float(s[order[0]] - s[order[1]]), 2)})
    comex = [r["local_path"] for r in csv.DictReader(open("data/manifests/images.csv", encoding="utf8", errors="ignore"))
             if r["label"] == "submariner" and " 5513 " in r["listing_title"]]
    for n, f in enumerate(comex):
        square(f.replace("\\", "/"), 500, f"comex_{n}.jpg")
    im = Image.open("assets/gallery/variants/submariner_comex.jpg")
    print("comex photo", im.size, "shop photos", len(comex))
    square("assets/gallery/variants/submariner_comex.jpg", 900, "comex_real.jpg")

    states = json.loads(urllib.request.urlopen(STATES, timeout=30).read())
    shape = next(f for f in states["features"] if f["properties"]["name"] == "California")["geometry"]["coordinates"]
    fam = [idn.names[k] for k in idn.prototype_family]
    Path(HERE / "assets/scene10.json").write_text(json.dumps({
        "ids": ids, "names": [idn.variants[i]["display_name"] for i in ids], "family": fam,
        "sim": np.round(sim, 4).tolist(), "score": np.round(score, 2).tolist(), "gmt": round(float(p[idn.names.index("gmt_master")]), 4),
        "count": [len(idn.gallery[i][1]) if i in idn.gallery else 0 for i in ids], "xyz": place(idn.prototypes), "hero": place(q), "avg": place(photos),
        "tests": tests, "files": [Path(t["file"]).name for t in json.loads(Path("experiments/results/real_variant_results.json").read_text("utf8"))], "comex": len(comex), "california": shape}), "utf8")
    print("before", sum(t["before"] for t in tests), "after", sum(t["after"] for t in tests), [t["licence"] for t in tests])


main()
