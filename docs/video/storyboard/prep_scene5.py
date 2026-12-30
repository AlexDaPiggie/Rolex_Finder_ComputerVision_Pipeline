"""Real shop photos for scene 5, each on the side where the first random split really put it. Needs data/processed.

Twins: a test photo and a training photo with almost the same picture (256-bit difference hash, distance 6 or less).
In 493 of all 494 such pairs the two photos show watches with different stock numbers.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.training.dedupe_splits import dhash  # noqa: E402
from src.training.group_split import group_key  # noqa: E402

# test photo, training photo: the first pair is the one shown big, the second is the other look-alike that gets thrown out
PAIRS = [["d671205f3a2d48ccb12bf8cf2f1223cf", "55cda1d32fe84c0880f86f0b3f943387"],
         ["803c72ee5d084ba9b4420d03d241e018", "d3e7405cc8fe404990727f70726d91ce"],
         ["cf303b0705ac4653b5c422598bf5803e", "deea16dd18dc407f8bb65e53edaecf04"],
         ["9a8a36b656c348e297b92b7534787da5", "b27aeb4bb36e4e9fba87bde6524a5bc9"],
         ["ed4137815c55497aa0603a45c553b455", "4f6e13567d434a729eeb8a8f25402843"],
         ["7548d8734ea641aea37a32c6f113242e", "39c7dbca5b99495e96f55286de0467f4"],
         ["e63c45610eb34898b5c6dc0d32afeb17", "5952c76fb887404cbf26ceb33e2a785b"],
         ["3adc032c233e4a4abfb9342d6d14a88b", "caa193f23bbc4282abf315aa199681a9"],
         ["a35df91990a84a6aa4ae94ad6df053b4", "5a5594b29c9b49d3a59f23d56cbed385"],
         ["ff5865ce8220413b860041e34777a86d", "fa1126f5e8b942bb876e18133e6be940"],
         ["5ada32b34df44ddb96250a1f07d01006", "650d8dcf119a4d25970dd9b58e744247"],
         ["541e8a5f31bc4e8e99098dbf5cc0b8ee", "ecdd74b326d94808a668f9134983c26e"],
         ["531b2a1a1a58410d9bd08eda1c2df13b", "5405f34e63da4069b7733251264f73a3"]]
HEROES = ["e1ed2da2d7254acb92ff576a29f4bfae",
          "6bc95e942ca8464a8ba8b231b91cfd18",
          "55cda1d32fe84c0880f86f0b3f943387",
          "c0186d646f8b49f1b3ac34d7484a3e56",
          "d3e7405cc8fe404990727f70726d91ce"]
LISTING = "rolex-air-king-34-salmon-dial-domed-bezel-steel-unisex-watch-14000"
OUT = Path(__file__).parent / "assets/s5"

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    where = {p.stem: p for p in (ROOT / "data/processed").rglob("*.jpg")}
    side = {s: p.parts[-3] for s, p in where.items()}
    mates = defaultdict(list)
    for r in csv.DictReader(open(ROOT / "data/manifests/images.csv", encoding="utf8")):
        s = Path(r["local_path"].replace("\\", "/")).stem
        if s in where:
            mates[group_key(r["image_url"], r["image_id"])].append(s)
    listing = [next(s for s in mates[LISTING] if side[s] == "test"), *[s for s in mates[LISTING] if side[s] == "train"]]
    fixed = {s for p in PAIRS for s in p} | set(HEROES) | set(listing)
    pool = {k: sorted(s for s, v in side.items() if v == k and s not in fixed) for k in ("train", "test")}
    rng = np.random.default_rng(5)
    train_hash = np.stack([dhash(where[s]) for s in side if side[s] == "train"])

    def fits(s, check):
        a = np.asarray(Image.open(where[s]).convert("RGB").resize((90, 90)))
        large = (a.min(2) < 235).mean() > 0.42 and min(a[2:14, 2:14].min(), a[-14:, -14:].min()) > 235
        return large and not (check and np.unpackbits(train_hash ^ dhash(where[s]), axis=1).sum(1).min() <= 6)

    def take(kind, n):
        out = []
        for s in rng.permutation(pool[kind]):
            if fits(s, kind == "test"):
                out.append(str(s))
                if len(out) == n:
                    return out

    test_free = take("test", 87)
    data = {"pairs": PAIRS, "heroes": HEROES, "listing": listing, "test": test_free,
            "train": take("train", 98 - len({p[1] for p in PAIRS} | set(HEROES)) - 2 + 65)}
    for s in {*fixed, *data["test"], *data["train"]}:
        assert side[s] in ("train", "test")
        Image.open(where[s]).convert("RGB").save(OUT / f"{s}.jpg", quality=92)
    assert all(side[a] == "test" and side[b] == "train" for a, b in PAIRS) and all(side[s] == "train" for s in HEROES)
    (OUT.parent / "scene5.json").write_text(json.dumps(data))
    print({k: len(v) for k, v in data.items()})
