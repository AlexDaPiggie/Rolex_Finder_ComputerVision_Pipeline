"""
Build the reference search of the fast engine: every retailer photo with a reference number in its title.

Needs data/manifests/images.csv and, in features_out/enc/, siglip2-b16-256_{train,val}.npz (see siglip_head.py) and
reference_photos.npz (experiments/modal/modal_reference_photos.py, for the Datejust 41 photos).

    python -m src.training.reference_search

Writes models/reference_search.npz.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np

from src.engines.fast.references import digits
from src.training import siglip_head as sh

OUTPUT = Path("models/reference_search.npz")
FEATURES = Path("features_out/enc")
SOURCE = "swisswatchexpo"
REFERENCE = re.compile(r"(?<![\dA-Za-z])[mM]?(\d{4,6}[A-Za-z]{0,5})(?![\dA-Za-z])")
COLOR_NAMES = {"beige": "cream", "burgundy": "red"}
MIN_COLOR_PHOTOS = 25
# Two-tone Submariners: a title without letters still tells them apart by its dial color.
COLOR_LETTERS = {"blue": "LB", "black": "LN"}


def title_color(title: str) -> str | None:
    """Dial color written in one of our retailer titles, as one of the names used in the test set."""
    found = re.search(r"(Mother of Pearl|\w+) Dial\b", title)
    color = found[1].lower() if found else None
    return COLOR_NAMES.get(color, color) if color != "diamond" else None


def title_reference(title: str) -> str | None:
    """First reference number in a retailer title, with its letters if written."""
    found = REFERENCE.search(title)
    return found[1].upper() if found else None


def shown_reference(written: str, color: str | None, known: dict[str, set[str]]) -> tuple[str, bool]:
    """(reference to show, whether it is complete). known: digits -> the catalog's references with those digits."""
    number = digits(written)
    options = known.get(number, {number})
    if written in options:
        return written, True
    if len(options) == 1:
        return next(iter(options)), True
    if options == {number + letters for letters in COLOR_LETTERS.values()} and color in COLOR_LETTERS:
        return number + COLOR_LETTERS[color], True
    return number, number in options


def crop_averages(split: str, features: Path) -> tuple[list[str], np.ndarray]:
    """(image ids, unit vectors) of one split's plain photos, whole photo and dial crop averaged."""
    with np.load(features / f"{sh.TAG}_{split}.npz") as data:
        plain = data["augs"] == 0
        keys, views, feats = data["keys"][plain], data["views"][plain], data["feats"][plain].astype("float32")
    whole, crop = views == 0, views == 1
    _, first, second = np.intersect1d(keys[whole], keys[crop], return_indices=True)  # one photo has no crop
    ids = [key.split("/")[-1] for key in keys[whole][first]]
    return ids, sh.unit(sh.unit(feats[whole][first]) + sh.unit(feats[crop][second]))


def retailer_photos(features: Path) -> dict:
    """One row per retailer photo with a reference in its title. added: photos embedded later (Datejust 41)."""
    with open("data/manifests/images.csv", encoding="utf-8") as file:
        manifest = {row["image_id"]: row for row in csv.DictReader(file)}
    ids, vectors = map(list, zip(*(crop_averages(split, features) for split in ("train", "val"))))
    with np.load(features / "reference_photos.npz") as data:
        views = data["vectors"][data["source"] == SOURCE].astype("float32")
        paths = data["path"][data["source"] == SOURCE]
    # papers, case backs and placeholders fail the engine's watch check
    check = np.load("models/siglip_head.npz")
    margin = (views[:, 0] @ check["watch_text"].T).max(axis=1) - (views[:, 0] @ check["other_text"].T).max(axis=1)
    keep = views.any(axis=(1, 2)) & (margin >= float(check["watch_threshold"]))
    ids.append([re.split(r"[\\/]", str(p))[-1].rsplit(".", 1)[0] for p in paths[keep]])
    vectors.append(sh.unit(sh.unit(views[keep]).mean(axis=1)))
    added = np.repeat([False, False, True], [len(i) for i in ids])
    records = [manifest[i] for part in ids for i in part]
    written = [title_reference(r["listing_title"]) for r in records]
    rows = [i for i, reference in enumerate(written) if reference]
    records = [records[i] for i in rows]
    return {"written": [written[i] for i in rows], "vectors": np.concatenate(vectors)[rows], "added": added[rows],
            "color": np.array([title_color(r["listing_title"]) or "" for r in records]),
            "label": ["datejust" if r["label"].startswith("datejust") else r["label"] for r in records],
            "page": [r["image_url"] for r in records]}


def fit_colors(vectors: np.ndarray, colors: np.ndarray) -> tuple[list[str], np.ndarray, np.ndarray]:
    """(color names, weight, bias) of one linear layer trained on the title colors."""
    names = np.array(sorted(c for c, n in Counter(colors.tolist()).items() if c and n >= MIN_COLOR_PHOTOS))
    rows = np.isin(colors, names)
    head, _ = sh.fit_head(vectors[rows], np.searchsorted(names, colors[rows]))
    return names.tolist(), head.weight.detach().numpy(), head.bias.detach().numpy()


def main():
    photos = retailer_photos(FEATURES)
    catalog = json.loads(Path("assets/rolex_variants.json").read_text(encoding="utf-8"))
    known: dict[str, set[str]] = {}
    for variant in (v for items in catalog.values() for v in items):
        for reference in variant.get("reference_examples", []):
            known.setdefault(digits(reference), set()).add(reference)
    shown = [shown_reference(w, c, known) for w, c in zip(photos["written"], photos["color"])]
    names, name_of = np.unique([name for name, _ in shown], return_inverse=True)
    exact = dict(shown)
    votes: dict[str, Counter] = {}  # one family per number: single titles are sometimes filed under the wrong one
    for (name, _), label in zip(shown, photos["label"]):
        votes.setdefault(digits(name), Counter())[label] += 1
    color_names, weight, bias = fit_colors(photos["vectors"], photos["color"])
    np.savez(OUTPUT, vectors=photos["vectors"].astype("float16"), names=names, name_of=name_of.astype("int16"),
             exact=np.array([exact[n] for n in names]),
             families=np.array([votes[digits(n)].most_common(1)[0][0] for n in names]),
             pages=np.frombuffer("\n".join(photos["page"]).encode(), dtype="uint8"),
             color_names=np.array(color_names), color_weight=weight, color_bias=bias)
    print(len(name_of), "photos,", len(names), "references,", len(votes), "numbers,",
          round(OUTPUT.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
