"""Real photos for scene 6. Needs data/processed, data/grouped, data/realworld and data/commons.

Labels: four photos that really had the wrong family (experiments/results/label_decisions.json).
Families: photos of five families, one picture for about 85 training photos (sizes from data/grouped).
Ruined: the project's own training code (src/training/real_aug.py) on the photos of scene 5.
Flip: a shop photo that the old rotation code (git 7bb94b1^) turns by 270 degrees when it lies on its side.
Real: 133 open-licence photos. The first 133 test photos are private, so these only show how many there were.
"""
import glob
import json
import os
import random
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(HERE)]
os.chdir(ROOT)
from src.training import real_aug  # noqa: E402

OUT = HERE / "assets/s6"
FAMILIES = (("datejust", 72), ("president", 32), ("submariner", 18), ("daytona", 8), ("milgauss", 2))
FIXED = (("explorer", "submariner", 0), ("explorer", "gmt_master", 0), ("gmt_master", "sea_dweller", 0), ("airking", "oyster_perpetual", 0))
SKIP = ("010", "025", "059", "061", "088", "104", "117", "121")  # the same photos scene 4 leaves out


def old_align():
    """The rotation step as it was before the fix."""
    def stub(name, **kw):
        m = types.ModuleType(name)
        m.__dict__.update(kw)
        sys.modules.setdefault(name, m)
    stub("transformers", AutoModelForZeroShotObjectDetection=None, AutoProcessor=None)
    stub("src.inference", __path__=[])
    stub("src.inference.device", resolve_device=None)
    m = types.ModuleType("old_cropper")
    exec(subprocess.run(["git", "show", "7bb94b1^:src/detection/watch_cropper.py"], capture_output=True, text=True, encoding="utf8", check=True).stdout, m.__dict__)
    return m.align_watch_crop


def studio(p):
    """A square photo on white with a large watch."""
    a = np.asarray(Image.open(p).convert("RGB").resize((90, 90)))
    return (a.min(2) < 235).mean() > 0.42 and min(a[2:14, 2:14].min(), a[-14:, -14:].min()) > 235


def open_photos():
    """Open-licence photos (no NC, no ND) of the families that scene 4 did not use."""
    import csv
    for m in ("data/commons/manifest.csv", "data/realworld/manifest.csv"):
        for r in csv.DictReader(open(m, encoding="utf8")):
            lic, f = r["licence"].lower(), r["file"].replace("\\", "/")
            if "nc" not in lic and "nd" not in lic and os.path.exists(f):
                yield f, r.get("creator") or r.get("author"), lic


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    s5 = json.loads((HERE / "assets/scene5.json").read_text())
    have = {p.stem for p in (HERE / "assets/s5").glob("*.jpg")}
    data = {"counts": {f: len(glob.glob(f"data/grouped/train/{f}/*")) for f, _ in FAMILIES}}
    save = lambda im, name, q=92: im.convert("RGB").save(OUT / f"{name}.jpg", quality=q)

    done, data["labels"] = json.loads(Path("experiments/results/label_decisions.json").read_text()), []
    for old, new, k in FIXED:
        d = [x for x in done if (x["given_label"], x["new_label"]) == (old, new)][k]
        save(Image.open(d["path"]), Path(d["path"]).stem)
        data["labels"].append([Path(d["path"]).stem, old, new])

    data["families"] = {}
    rng = np.random.default_rng(3)
    for f, n in FAMILIES:
        files = sorted(glob.glob(f"data/grouped/train/{f}/*.jpg"))
        files = [files[i] for i in rng.permutation(len(files))]
        # photos already on screen in scene 5 come first, so they can travel to their column
        files.sort(key=lambda p: Path(p).stem not in s5["train"][:80] + [q[1] for q in s5["pairs"]])
        names = []
        for p in files:
            if len(names) == n:
                break
            s = Path(p).stem
            if s in names or not studio(p):
                continue
            if s not in have:
                save(Image.open(p).convert("RGB").resize((420, 420), Image.LANCZOS), s)
            names.append(s)
        data["families"][f] = names

    align, side = old_align(), []
    for p in sorted(glob.glob("data/processed/train/*/*.jpg"))[::9]:
        im = Image.open(p).convert("RGB")
        info = align(im.rotate(-90, expand=True))[1]
        if abs(info["rotation_degrees"] - 270) < 3 and studio(p):
            side.append([Path(p).as_posix(), round(float(info["rotation_degrees"]), 1)])
        if len(side) == 40:
            break
    data["side"] = side
    for p, _ in side:
        save(Image.open(p), Path(p).stem)

    hero = s5["heroes"][0]
    random.seed(6), np.random.seed(6)
    for kind in ("wood", "skin", "cloth", "dark"):
        pick = random.choice
        random.choice = lambda seq, kind=kind: kind if "marble" in seq else pick(seq)
        save(Image.fromarray(real_aug.make_background(560).astype("uint8")), f"bg_{kind}", 95)
        random.choice = pick
    ruin = real_aug.real_look_pil()
    ruin.transforms[2].p = 1.0  # every photo gets a new background here, 70% do in training
    (OUT / "ruined").mkdir(exist_ok=True)
    for p in sorted((HERE / "assets/s5").glob("*.jpg")):
        ruin(Image.open(p).convert("RGB").resize((224, 224), Image.LANCZOS)).save(OUT / f"ruined/{p.stem}.jpg", quality=92)

    tiles = [f"tiles/{p.stem}.jpg" for p in sorted((HERE / "assets/tiles").glob("*.jpg")) if p.stem not in SKIP]
    used = {Path(v["file"]).name for v in json.loads((HERE / "assets/scene4.json").read_text("utf8")).values()}
    extra, who = [], []
    for f, name, lic in open_photos():
        if Path(f).name not in used and f.split("/")[-2] not in ("submariner", "daytona", "sea_dweller", "gmt_master", "datejust", "explorer"):
            extra.append(f), who.append([name, lic])
    data["extra"], data["extra_who"] = extra, who
    for i, f in enumerate(extra):
        save(ImageOps.fit(ImageOps.exif_transpose(Image.open(f)).convert("RGB"), (200, 200)), f"real_{i:03d}")
    data["tiles"] = tiles
    (HERE / "assets/scene6.json").write_text(json.dumps(data, ensure_ascii=False), "utf8")
    print(data["counts"], {k: len(v) for k, v in data["families"].items()}, len(side), "sideways", len(tiles), "tiles", len(extra), "extra")
