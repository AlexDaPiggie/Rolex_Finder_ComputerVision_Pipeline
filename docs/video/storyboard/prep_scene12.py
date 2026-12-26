"""Data and photos of scene 12, from the live model. Run in the repository root:

python docs/video/storyboard/prep_scene12.py judge   -> media/l12/judged.json (slow: ten small trainings, about 10 minutes)
python docs/video/storyboard/prep_scene12.py         -> assets/scene12.json and assets/s12/ (needs judged.json)

Every test photo is judged by a head that never saw its photographer (as src/evaluation/fast_served.py does), so the
mistakes shown are real ones. A test photo without an open licence is judged like the others, but the picture on screen is
an open one of the same family ("stand_in" in the json). Needs features_out/enc/ and data/realworld_all (private).
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, ".")
from src.engines.common.siglip_onnx import centre_crop
from src.engines.fast import runtime
from src.engines.fast.identify import Identifier, family_probabilities
from src.training import siglip_head as sh

HERE = Path(__file__).parent
OUT = HERE / "assets/s12"
NEAR = 0.95
JUDGED = HERE / "media/l12/judged.json"
PHOTOS = Path("data/realworld_all")
MANIFESTS = (("data/realworld/manifest.csv", "creator"), ("data/commons/manifest.csv", "author"))


def held_out():
    """One row per real photo: file, true family, answer, how sure."""
    d = sh.load(Path("features_out/enc"))
    m = Identifier("models/siglip_head.npz", "assets/rolex_variants.json", "models/variant_gallery.npz", colour_path="models/colour_check.npz")
    labels, names = d["labels"], d["names"]
    sky, ld = names.index("sky_dweller"), names.index("land_dweller")
    groups = sh.creators(d["files"])
    unique = sorted(set(groups))
    np.random.default_rng(0).shuffle(unique)
    fold_of = {g: i % sh.FOLDS for i, g in enumerate(unique)}
    fold = np.array([fold_of[g] for g in groups])
    probs = sh.cross_validate(d, fold, 2)["full+centre"].mean(axis=0)[:, : len(m.names)]
    sky_reference = [sh.unit(d["test"][(labels == sky) & (fold != k), 0].mean(axis=0)) for k in range(sh.FOLDS)]
    catalog = json.loads(Path("assets/rolex_variants.json").read_text(encoding="utf-8"))
    _, _, source = sh.prototypes(d, {f: v for f, v in catalog.items() if f in m.names}, site_only=sh.SITE_PHOTO_ONLY)
    site = np.array([s == "site photo" for s in source])
    gallery, prototypes = m.gallery, m.prototypes
    rows = []
    for n in np.flatnonzero((labels != ld) & (labels != sky)):
        full = d["test"][n][0]
        m.gallery = {}
        for variant, (vectors, photos) in gallery.items():
            keep = np.flatnonzero(vectors @ full <= NEAR)
            if len(keep):
                m.gallery[variant] = vectors[keep], [photos[i] for i in keep]
        m.prototypes = prototypes.copy()
        m.prototypes[site & (prototypes @ full > NEAR)] = 0
        m.extra_vectors = sky_reference[fold[n]][None]
        guess, p, *_ = m.rank(sh.unit(d["test"][n].mean(axis=0)), probs[n])
        rows.append({"file": str(d["files"][n]).replace("\\", "/"), "true": names[labels[n]], "guess": guess, "sure": round(float(p.max()), 3)})
    return rows


def is_open(licence):
    return bool(licence) and not {"nc", "nd"} & set(licence.lower().replace(" ", "-").split("-"))


def square(path, n, name):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    ImageOps.fit(im, (n, n), Image.LANCZOS).save(OUT / name, quality=90)


def tudor():
    enc, idn = runtime.load_models()
    out = {}
    for f in ("tudor", "tudor_chrono"):
        im = Image.open(HERE / f"assets/{f}.jpg").convert("RGB")
        e = enc.embed([im, centre_crop(im)])
        r = idn.identify(e)
        q = e.mean(0) / np.linalg.norm(e.mean(0))
        s = idn.sim_scale * idn.similarities(q) + idn.family_weight * np.log(family_probabilities(e, idn.weight, idn.bias, idn.scale)[idn.prototype_family] + 1e-6)
        out[f] = {"watch": bool(idn.is_watch(e[0])), "family": r["predicted_class"], "sure": round(r["confidence"], 3),
                  "variant": r["variant_candidates"][0]["id"], "name": r["variant_candidates"][0]["display_name"],
                  "order": [idn.prototype_ids[i] for i in np.argsort(-s)]}
    return out


def main():
    OUT.mkdir(exist_ok=True)
    rows = json.loads(JUDGED.read_text("utf8"))
    meta = {Path(r["file"].replace("\\", "/")).name: (r[who], r["licence"]) for f, who in MANIFESTS for r in csv.DictReader(open(f, encoding="utf8", errors="ignore"))}
    used = {Path(r["file"]).name for r in rows}
    spare = {}  # open photos per family: first the ones that are not in the test, then the test photos again
    for r in csv.DictReader(open("data/commons/manifest.csv", encoding="utf8", errors="ignore")):
        f = Path(r["file"].replace("\\", "/"))
        f = next((p for p in (f, Path("data/commons") / r["family"] / f.name) if p.exists()), None)
        if f and f.name not in used and is_open(r["licence"]):
            spare.setdefault(r["family"], []).append((f, r["author"], r["licence"]))
    catalog = json.loads(Path("assets/rolex_variants.json").read_text(encoding="utf-8"))
    for f in ("airking", "turn_o_graph", "yacht_master"):  # too few open photos: the pictures of the website
        spare[f] = [(Path(f"assets/gallery/variants/{v['id']}.jpg"), "website gallery", "gallery") for v in catalog[f] if Path(f"assets/gallery/variants/{v['id']}.jpg").exists()]
        spare[f] += [(q, "website gallery", "gallery") for v in catalog[f] for q in sorted(Path("assets/gallery/variant_gallery").rglob("*.jpg")) if v["id"] in q.as_posix() and q.name != "site.jpg"][::3]
    for r in rows:
        by, licence = meta[Path(r["file"]).name]
        if is_open(licence) and r["true"] not in ("airking", "turn_o_graph", "yacht_master"):
            spare.setdefault(r["true"], []).append((PHOTOS / r["file"], by, licence))
    turn = {}
    for n, r in enumerate(rows):
        r["n"] = n
        r["by"], r["licence"] = meta[Path(r["file"]).name]
        path = PHOTOS / r["file"]
        if not is_open(r["licence"]):
            k = turn[r["true"]] = turn.get(r["true"], -1) + 1
            path, r["by"], r["licence"] = spare[r["true"]][k % len(spare[r["true"]])]
            r["stand_in"] = str(path).replace("\\", "/")
        square(path, 420 if r["true"] != r["guess"] else 220, f"{n:03d}.jpg")
    data = {"photos": rows, "tudor": tudor()}
    (HERE / "assets/scene12.json").write_text(json.dumps(data), "utf8")
    print("right", sum(r["true"] == r["guess"] for r in rows), "of", len(rows))
    for r in rows:
        if r["true"] == "datejust" and r["guess"] != "datejust":
            print(r["n"], r["guess"], r["sure"], r["by"], r["licence"], r["file"])
    print("stand-ins", sum("stand_in" in r for r in rows), [(r["n"], r["true"]) for r in rows if "stand_in" in r and (r["true"] != r["guess"] or r["true"] in ("airking", "cellini", "yacht_master", "turn_o_graph"))])
    print({k: {q: v[q] for q in v if q != "order"} | {"top": v["order"][:5]} for k, v in data["tudor"].items()})


if __name__ == "__main__":
    if "judge" in sys.argv:
        JUDGED.write_text(json.dumps(held_out()), "utf8")
        print("JUDGED")
    else:
        main()
