"""Pictures and facts for scene 8. Needs data/ (private) and the detector results.

python prep_scene8.py DIR     -> assets/s8/*.jpg, assets/scene8.json
DIR holds real_gdino.npz and real_yolo.npz (modal volume get rolex-training-data /features/real_yolo.npz DIR)

The 35 photos without a watch and what each detector did with them are the real test. One of them has no open licence,
so another crop of a neighbour stands in for its picture (both detectors let that photo through).
"""
import csv
import glob
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT, HERE = Path(__file__).resolve().parents[3], Path(__file__).resolve().parent
A, OUT = HERE / "assets", HERE / "assets/s8"
CAR = (760, 460)
STAND_IN = {13: (11, (0.35, 0.0, 1.0, 0.75))}
VARIANTS = {"submariner": ("submariner_black_date", "submariner_kermit_starbucks", "submariner_hulk", "submariner_bluesy", "submariner_two_tone", "submariner_smurf", "submariner_cookie_monster", "submariner_comex"),
            "sea_dweller": ("sea_dweller_double_red", "sea_dweller_red", "sea_dweller_great_white", "sea_dweller_two_tone", "deepsea_james_cameron")}


def main(folder):
    os.chdir(ROOT)
    OUT.mkdir(exist_ok=True)
    stopped = {}
    for k in ("gdino", "yolo"):
        z = np.load(Path(folder) / f"real_{k}.npz", allow_pickle=True)
        stopped[k] = {str(f).replace("\\", "/"): not d for f, d in zip(z["files"], z["detected"])}
    why = json.loads((ROOT / "assets/training/real_exclude.json").read_text())
    order = [f for f in map(str, np.load("features_out/enc/siglip2-b16-256_real.npz", allow_pickle=True)["files"]) if why.get(f) == "non-watch or unclear"][:35]
    local = {os.path.basename(p): p for d in ("data/realworld", "data/realworld_all", "data/commons") for p in glob.glob(d + "/**/*", recursive=True)}
    who = {}
    for m in glob.glob("data/*/manifest.csv"):
        for r in csv.DictReader(open(m, encoding="utf8")):
            who[os.path.basename((r.get("file") or r.get("path") or "").replace("\\", "/"))] = (r.get("licence") or r.get("license") or "").lower()
    cars = []
    for i, f in enumerate(order):
        src, part = STAND_IN.get(i, (i, (0, 0, 1, 1)))
        name = os.path.basename(order[src])
        assert "nc" not in who[name] and "nd" not in who[name], name
        im = Image.open(local[name]).convert("RGB")
        im = im.crop([int(v * s) for v, s in zip(part, im.size * 2)])
        ImageOps.fit(im, CAR, Image.LANCZOS).save(OUT / f"car_{i:02d}.jpg", quality=90)
        cars.append({"slow": bool(stopped["gdino"][f]), "tiny": bool(stopped["yolo"][f])})
    print("stopped:", sum(c["slow"] for c in cars), "slow,", sum(c["tiny"] for c in cars), "tiny")
    match = json.loads((ROOT / "assets/referencePhotoMatches.json").read_text("utf8"))
    for v in (v for s in VARIANTS.values() for v in s):
        shots = [ROOT / "assets/gallery/reference_gallery" / p["file"] for ref in match[v].values() for p in ref]
        shot = next((p for p in shots if p.exists() and v != "submariner_two_tone"), ROOT / f"assets/gallery/variants/{v}.jpg")
        ImageOps.fit(Image.open(shot).convert("RGB"), (260, 260), Image.LANCZOS).save(OUT / f"{v}.jpg", quality=92)
    tiles = json.loads((A / "scene4.json").read_text("utf8"))
    Image.open(tiles["100"]["file"]).convert("RGB").save(OUT / "letter.jpg", quality=93)
    (A / "scene8.json").write_text(json.dumps({"cars": cars, "variants": VARIANTS, "letter": tiles["100"], "daytonas": [k for k, t in tiles.items() if t["true"] == "daytona"]}, indent=0), "utf8")


if __name__ == "__main__":
    main(sys.argv[1])
