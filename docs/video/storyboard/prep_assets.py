"""Build assets/ for the video: open-licence photos, clean cutouts, and real numbers from the project.

    python prep_assets.py path/to/isnet-general-use.onnx     # cutout model from the rembg GitHub releases
"""
import csv
import glob
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent / "assets"
os.chdir(ROOT)
C, R, P = "data/commons/", "data/realworld/test/", "front_end/public/"
PHOTOS = {
    "panda": (C + "daytona/Rolex_Cosmograph_Daytona_Panda.jpg", "Shuntfield, CC BY-SA 4.0"),
    "gmt_black": (C + "gmt_master/Rolex_GMT_Master_II_-_16710_without_background_.jpg", "Peter Wilson / Pittigrilli, CC BY-SA 4.0"),
    "street": ("#51", "see pool"),
    "gmt_tilt": ("#99", "see pool"),
    "dj_gold": (C + "datejust/Rolex_Datejust_ref._1611_con_lavorazione_Morelli_sulla_ghiera._Anni_Settanta..jpg", "EMore98, CC BY-SA 4.0"),
    "president": (R + "president/e1a4b776-b51c-46dd-a98d-7b50e57af837.jpg", "Clyde94, CC BY-SA 2.0"),
    "sub": ("#175", "see pool"),
    "sub_box": ("#176", "see pool"),
    "deepsea": ("#154", "see pool"),
    "dj_1": (C + "datejust/Rolex_Datejust_II_116334_-_2.jpg", "hypo.physe, CC BY-SA 2.0"),
    "dj_2": (C + "datejust/Rolex_Datejust_II_116334_-_3.jpg", "hypo.physe, CC BY-SA 2.0"),
    "dj_3": (C + "datejust/Rolex_Datejust_II_116334_-_1.jpg", "hypo.physe, CC BY-SA 2.0"),
    "gold_1": (C + "daytona/Daytona_16528.jpg", "Alesili, CC BY-SA 3.0"),
    "gold_2": (C + "daytona/Detail_of_Rolex_Daytona.jpg", "Alesili, CC BY-SA 3.0"),
    "gold_3": (C + "daytona/Detailed_view_of_Rolex_Daytona_chronograph_watch_and_watchstrap.jpg", "Alesili, CC BY-SA 3.0"),
    "gold_4": (C + "daytona/Detailed_view_on_chronograph_pushers_and_crown_of_wristwatch_Rolex_Daytona_cropped_.jpg", "Alesili, CC BY-SA 3.0"),
    "jub_1": (R + "datejust/163a6e2b-b957-45d1-8017-3c4efcaaed22.jpg", "ajay_suresh, CC BY 2.0"),
    "jub_2": (R + "datejust/56b32d85-b520-4a41-a5d1-87f867d93ecb.jpg", "ajay_suresh, CC BY 2.0"),
    "jub_3": (R + "datejust/eab58dd4-7210-4c8f-9364-98e8a79c0ea1.jpg", "ajay_suresh, CC BY 2.0"),
    "daytona_black": (R + "daytona/6a581ad3-a227-4c20-a35a-b13e19f0ba95.jpg", "section215, CC BY 2.0"),
    "daytona_steel": ("#75", "see pool"),
    "fail_gmt": (R + "gmt_master/5327b95d-ab29-4de0-96e3-962a78174df5.jpg", "jikatu, CC BY-SA 2.0"),
    "oleary": (P + "how/busy.jpg", "video frame, rights unclear"),
    "jensen": (P + "how/no-watch.jpg", "Anders Eidesvik, CC BY 4.0"),
    "phong": (P + "images/phong.jpg", "own"),
    "huy": (P + "images/huy.jpg", "own"),
}
CUT = ["panda", "gmt_tilt", "sub", "deepsea", "daytona_black", "daytona_steel", "gmt_black", "tudor"]


def pool():
    """Open-licence watch photos (no NC, no ND), in the order used by the '#n' ids above."""
    seen = {}
    for m in glob.glob("data/*/manifest.csv"):
        for r in csv.DictReader(open(m, encoding="utf8")):
            lic = (r.get("licence") or r.get("license") or "").lower()
            f = (r.get("file") or r.get("path") or "").replace("\\", "/")
            fams = ("submariner", "daytona", "sea_dweller", "gmt_master", "datejust", "explorer")
            if "nc" in lic or "nd" in lic or not os.path.exists(f) or r.get("family") not in fams:
                continue
            k = os.path.basename(f)
            if "24" in k and "Daytona" in k and r["family"] == "daytona":
                continue
            seen[k] = (r["family"], lic, f, r.get("creator") or r.get("author"))
    return sorted(seen.values())


def load(path, size=1300):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    im.thumbnail((size, size))
    return im


def cutout(session, im):
    """RGBA cutout, trimmed to the subject."""
    x = np.asarray(im.resize((1024, 1024), Image.LANCZOS)).astype(np.float32) / 255 - 0.5
    m = session.run(None, {session.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    m = (m - m.min()) / (m.max() - m.min())
    a = cv2.resize(m, im.size, interpolation=cv2.INTER_CUBIC)
    a = np.clip((a - 0.25) / 0.6, 0, 1)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 0.4).astype(np.uint8))
    if n > 1:
        a *= cv2.dilate((lab == 1 + stats[1:, 4].argmax()).astype(np.uint8), np.ones((5, 5)))
    rgba = np.dstack([np.asarray(im), (a * 255).astype(np.uint8)])
    ys, xs = np.where(a > 0.3)
    return Image.fromarray(rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1])


def main():
    rows, credits = pool(), {}
    OUT.mkdir(exist_ok=True)
    for name, (path, who) in PHOTOS.items():
        if "#" in path:
            _, lic, path, author = rows[int(path.split("#")[1])]
            who = f"{author}, {lic}"
        load(path).save(OUT / f"{name}.jpg", quality=92)
        credits[name] = who
    extra = Path(sys.argv[1]).parent  # tudor and banana come from Wikimedia Commons
    for name, src, who in (("tudor", "TudorBlackBay_8.jpg", "EMore98, CC BY-SA 4.0"), ("tudor_chrono", "TudorBlackBay_9.jpg", "EMore98, CC BY-SA 4.0"),
                           ("banana", "Bananasingle_1.jpg", "Evan-Amos, CC BY-SA 3.0")):
        if (extra / src).exists():
            load(extra / src).save(OUT / f"{name}.jpg", quality=92)
        credits[name] = who
    session = ort.InferenceSession(sys.argv[1], providers=["CPUExecutionProvider"])
    for name in CUT + ["banana"]:
        cutout(session, Image.open(OUT / f"{name}.jpg").convert("RGB")).save(OUT / f"{name}_cut.png")

    # square tiles for the walls of photos
    tiles = OUT / "tiles"
    tiles.mkdir(exist_ok=True)
    hashes, n = [], 0
    for i, (fam, lic, f, who) in enumerate(rows):
        if i in (123, 128, 158, 58, 98, 124, 125, 127, 173, 133, 136, 148, 143, 178):  # not a watch photo, or unreadable at tile size
            continue
        im = ImageOps.fit(load(f, 700), (240, 240))
        h = np.asarray(im.convert("L").resize((9, 8)), int)
        h = (h[:, 1:] > h[:, :-1]).ravel()
        if any((h != o).sum() < 9 for o in hashes):
            continue
        hashes.append(h)
        im.save(tiles / f"{n:03d}.jpg", quality=88)
        credits[f"tiles/{n:03d}"] = f"{who}, {lic}"
        n += 1

    # the 38 photos labelled "non-watch or unclear", with what each model did
    z = np.load("features_out/enc/siglip2-b16-256_real.npz", allow_pickle=True)
    ex = json.load(open("assets/training/real_exclude.json"))
    from src.engines.fast.identify import Identifier
    ident = Identifier(ROOT / "models/siglip_head.npz", ROOT / "assets/rolex_variants.json")
    feats = np.load("features_out/enc/extra.npz", allow_pickle=True)
    at = {str(f): i for i, f in enumerate(feats["real_files"])}
    local = {os.path.basename(p): p for d in ("data/realworld", "data/realworld_all", "data/commons") for p in glob.glob(d + "/**/*", recursive=True)}
    lic = {}
    for m in glob.glob("data/*/manifest.csv"):
        for r in csv.DictReader(open(m, encoding="utf8")):
            f = (r.get("file") or r.get("path") or "").replace("\\", "/")
            lic[os.path.basename(f)] = ((r.get("licence") or r.get("license") or "").lower(), r.get("creator") or r.get("author"))
    cars = []
    (OUT / "nowatch").mkdir(exist_ok=True)
    for i, f in enumerate(map(str, z["files"])):
        if ex.get(f) != "non-watch or unclear":
            continue
        licence, who = lic[os.path.basename(f)]
        free = "nc" not in licence and "nd" not in licence
        k = len(cars)
        if free:
            ImageOps.fit(load(local[os.path.basename(f)], 700), (300, 200)).save(OUT / f"nowatch/{k:02d}.jpg", quality=88)
            credits[f"nowatch/{k:02d}"] = f"{who}, {licence}"
        cars.append({"id": k, "free": free, "gdino_caught": bool(not z["detected"][i]), "siglip_caught": bool(not ident.is_watch(feats["real_full"][at[f]]))})
    json.dump(cars, open(OUT / "nowatch.json", "w"), indent=1)
    (OUT / "credits.txt").write_text("\n".join(f"{k}: {v}" for k, v in credits.items()) + "\n", encoding="utf-8")
    print(n, "tiles;", [c["id"] for c in cars if not c["siglip_caught"]], "missed by SigLIP2;", sum(c["gdino_caught"] for c in cars), "caught by DINO")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main()
