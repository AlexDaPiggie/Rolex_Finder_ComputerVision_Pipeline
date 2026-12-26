"""
How often the right reference number is found, on assets/evaluation/rolex_reference_queries.json.

- today: the fast engine's answer read from top to bottom (best variant's references, then the next variant's).
  Its family head is retrained without the tested photographer (5 folds), as in fast_served.
- search: each reference scores as its closest retailer photo, using the same image model.
- search + datejust 41: the same search with our Datejust 41 photos, which had no embeddings before.
- more photos: the same search with the photos of the Watch Detector's Rolex photos too.
- more photos + family: also adds the family head's vote, with the settings chosen on other photos.
- engine: what the app shows (Identifier.likely_references): search + datejust 41, inside the winning family only.

The complete reference (with its letters), dial color and nickname are scored on the engine's answer.

References are compared by their digits, because many retailer titles leave out the letters (116610 for 116610LV).
"covered" counts photos whose reference the method could return at all.
For "real" photos, near-copies of the tested photo are hidden. "shop" photos come from a retailer we never collected.

Needs data/ (photos), features_out/enc/ (with reference_photos.npz from experiments/modal/modal_reference_photos.py) and the fast engine's artifacts.

    python -m src.evaluation.reference_accuracy

Writes experiments/results/reference_accuracy.json.
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np

from src.config import get_settings
from src.engines.common.siglip_onnx import ImageEncoder, load_full_image
from src.engines.fast.crop import WatchDetector
from src.engines.fast.identify import Identifier, family_probabilities
from src.engines.fast.references import digits
from src.engines.fast.runtime import DETECTOR_PATH, photo_views
from src.evaluation.fast_served import NEAR, SKY_WEIGHT
from src.training import siglip_head as sh
from src.training.reference_search import SOURCE, retailer_photos, title_reference

QUERIES = Path("assets/evaluation/rolex_reference_queries.json")
OUTPUT = Path("experiments/results/reference_accuracy.json")

# Chosen on other photos by experiments/scripts/reference_search_dev.py.
NEAREST, FAMILY_WEIGHT = 3, 0.005
# Watch Detector titles; the first word found wins, so longer names come first.
FAMILY_WORDS = {"sea-dweller": "sea_dweller", "deepsea": "sea_dweller", "sky-dweller": "sky_dweller",
                "land-dweller": "land_dweller", "submariner": "submariner", "gmt": "gmt_master", "daytona": "daytona",
                "yacht": "yacht_master", "explorer": "explorer", "milgauss": "milgauss", "day-date": "president",
                "president": "president", "turn-o-graph": "turn_o_graph", "thunderbird": "turn_o_graph",
                "datejust": "datejust", "air-king": "airking", "cellini": "cellini", "oyster perpetual": "oyster_perpetual"}


def title_number(title: str) -> str:
    reference = title_reference(title)
    return digits(reference) if reference else ""


def place(ranked: list[str], truth: str) -> int | None:
    """0 for a right first guess, None when the reference is not listed."""
    return ranked.index(truth) if truth in ranked else None


def summary(places: list[int | None], covered: list[bool]) -> dict:
    result = {"photos": len(places), "covered": sum(covered)}
    for n in (1, 3, 5, 10):
        result[f"top{n}"] = sum(p is not None and p < n for p in places)
    return result


def search_pool(features: Path) -> dict:
    """Every labelled Rolex photo we may search: the engine's own photos first, then the Watch Detector's.

    Extra photos that do not look like a watch front (papers, case backs, placeholders) fail the watch check and go.
    """
    check = np.load("models/siglip_head.npz")
    ours = retailer_photos(features, include_extra=False)
    names = np.array([digits(r) for r in ours["written"]])
    with np.load(features / "reference_photos.npz") as data:
        rows = data["source"] != SOURCE
        extra = {key: data[key][rows] for key in data.files}
    found = np.array([(re.match(r"\d{4,6}", r) or [""])[0] if r else title_number(t)
                      for r, t in zip(extra["reference"], extra["title"])])
    views = extra["vectors"].astype("float32")
    margin = (views[:, 0] @ check["watch_text"].T).max(axis=1) - (views[:, 0] @ check["other_text"].T).max(axis=1)
    keep = (found != "") & views.any(axis=(1, 2)) & (margin >= float(check["watch_threshold"]))
    views = views[keep]
    with open("data/manifests/images.csv", encoding="utf-8") as file:
        votes: dict[str, Counter] = {}
        for row in csv.DictReader(file):
            if reference := title_number(row["listing_title"]):
                label = "datejust" if row["label"].startswith("datejust") else row["label"]
                votes.setdefault(reference, Counter())[label] += 1
    for reference, title in zip(found, extra["title"]):
        for word, label in FAMILY_WORDS.items():
            if reference and reference not in votes and word in title.lower():
                votes[reference] = Counter([label])

    def family_of(references, families) -> np.ndarray:
        """Index of each reference's family, or -1 when unknown."""
        labels = [votes[r].most_common(1)[0][0] if r in votes else "" for r in references]
        return np.array([families.index(label) if label in families else -1 for label in labels])

    return {"reference": np.concatenate([names, found[keep]]),
            "source": np.concatenate([np.full(len(names), SOURCE), extra["source"][keep]]),
            "title": np.concatenate([np.full(len(names), ""), extra["title"][keep]]),
            "added": np.concatenate([ours["added"], np.ones(int(keep.sum()), bool)]),
            "vectors": np.concatenate([ours["vectors"], sh.unit(sh.unit(views).mean(axis=1))]),
            "views": np.concatenate([np.zeros((len(names), 2, views.shape[-1]), dtype="float32"), views]),
            "family_of": family_of}


def held_out_families(features: Path) -> tuple[np.ndarray, np.ndarray]:
    """(photo files, family probabilities) from heads that never saw the photographer. Slow once, then saved.

    One fit per fold, as the live head is one fit. Delete the saved file after changing the features or the head.
    """
    saved = features / "held_out_family.npz"
    if not saved.exists():
        d = sh.load(features)
        groups = sh.creators(d["files"])
        unique = sorted(set(groups))
        np.random.default_rng(0).shuffle(unique)
        fold_of = {g: i % sh.FOLDS for i, g in enumerate(unique)}
        fold = np.array([fold_of[g] for g in groups])
        probs = np.zeros((len(fold), len(d["names"])), dtype="float32")
        for k in range(sh.FOLDS):
            head, scale = sh.fit_head(*sh.training_set(d, fold != k, SKY_WEIGHT))
            probs[fold == k] = np.mean([sh.predict(head, scale, d["test"][fold == k][:, v]) for v in range(2)], axis=0)
            print("fold", k, flush=True)
        np.savez(saved, files=d["files"], probs=probs)
    with np.load(saved) as data:
        return data["files"], data["probs"]


def query_views(queries: list[dict]) -> np.ndarray:
    """(photos, 3, 768): the whole photo, then the two views the engine identifies. Saved after the first run."""
    saved, files = Path("features_out/enc/reference_queries_watch.npz"), [q["sha256"] for q in queries]
    if saved.exists():
        with np.load(saved) as data:
            if data["files"].tolist() == files:
                return data["views"]
    settings = get_settings()
    encoder = ImageEncoder(str(settings.siglip_onnx), settings.ort_threads)
    detector = WatchDetector(DETECTOR_PATH, settings.ort_threads)
    views = []
    for query in queries:
        found = encoder.embed(photo_views(load_full_image(Path(query["file"]).read_bytes()), detector)[0])
        views.append(np.concatenate([found[:1], found[-2:]]))
    views = np.stack(views)
    np.savez(saved, files=files, views=views)
    return views


def rank_references(similarity: np.ndarray, names: np.ndarray, vote: np.ndarray, nearest: int, weight: float) -> np.ndarray:
    """Best reference first, as indices into the sorted distinct names.

    A reference scores as the mean of its closest photos plus the family vote. Hidden photos have similarity -1.
    """
    order = np.lexsort((-similarity, names))
    ordered, values = names[order], similarity[order]
    start = np.flatnonzero(np.r_[True, ordered[1:] != ordered[:-1]])
    size = np.diff(np.r_[start, len(ordered)])
    score = np.full(len(start), -9.0)
    for i, (s, n) in enumerate(zip(start, size)):
        close = values[s:s + min(nearest, n)]
        close = close[close > -1]
        if len(close):
            score[i] = close.mean() + weight * vote[i]
    return np.argsort(-score, kind="stable")


def main():
    queries = json.loads(QUERIES.read_text(encoding="utf-8"))
    truths = [digits(q["reference"]) for q in queries]
    views = query_views(queries)
    pool = search_pool(Path("features_out/enc"))
    names, pool_name = np.unique(pool["reference"], return_inverse=True)
    m = Identifier("models/siglip_head.npz", "assets/rolex_variants.json", "models/variant_gallery.npz",
                   "models/reference_gallery.npz", "models/colour_check.npz", "models/reference_search.npz")
    family = pool["family_of"](names, m.names)
    files, held_out = held_out_families(Path("features_out/enc"))
    held_out = held_out[:, : len(m.names)]
    row_of = {Path(f).name: i for i, f in enumerate(files)}
    gallery, saved_references = m.gallery, m.references
    today_can = {digits(r) for v in m.variants.values() for r in v.get("reference_examples", [])}
    ours = pool["source"] == SOURCE
    first_set = ours & ~pool["added"]
    pools = {"search": (first_set, 1, 0.0), "search + datejust 41": (ours, 1, 0.0),
             "more photos": (np.ones(len(ours), bool), 1, 0.0),
             "more photos + family": (np.ones(len(ours), bool), NEAREST, FAMILY_WEIGHT)}
    catalog_only = {digits(r) for v in m.variants.values() if not m.search.covers(v["family"])
                    for r in v.get("reference_examples", [])}
    can = {"today": today_can, **{k: set(pool["reference"][rows].tolist()) for k, (rows, _, _) in pools.items()},
           "engine": set(m.search.numbers.tolist()) | catalog_only}

    def without_copies(photos_by_key, whole):
        kept = {}
        for key, (embeddings, photos) in photos_by_key.items():
            rows = np.flatnonzero(embeddings @ whole <= NEAR)
            if len(rows):
                kept[key] = embeddings[rows], [photos[i] for i in rows]
        return kept

    cases = []
    for q, truth, e in zip(queries, truths, views):
        real = q["set"] == "real"
        if real:
            probs = held_out[row_of[Path(q["file"]).name]]
            m.gallery, m.references = without_copies(gallery, e[0]), without_copies(saved_references, e[0])
        else:
            probs = family_probabilities(e[1:], m.weight, m.bias, m.scale)
        query = sh.unit(e[1:].mean(axis=0))
        ids = m.rank(query, probs)[2]
        today = list(dict.fromkeys(digits(item["ref"]) for i in ids for item in m.order_references(i, query)))
        likely = m.likely_references(query, probs, m.search.vectors @ e[0] > NEAR if real else None)
        m.gallery, m.references = gallery, saved_references
        case = {"file": q["file"], "set": q["set"], "reference": q["reference"], "nickname": q["nickname"],
                "today": place(today, truth), "today_first": today[:3]}

        similarity = pool["vectors"] @ query
        if real:
            similarity[pool["vectors"] @ e[0] > NEAR] = -1
        logp = np.log(probs + 1e-6)
        vote = np.where(family >= 0, logp[family], np.log(1 / len(m.names)))
        for name, (rows, nearest, weight) in pools.items():
            ranked = names[rank_references(np.where(rows, similarity, -1), pool_name, vote, nearest, weight)].tolist()
            ranked = [r for r in ranked if r in can[name]]
            case[name], case[f"{name}_first"] = place(ranked, truth), ranked[:3]
        shown = [item["ref"] for item in likely["references"]]
        case["engine"], case["engine_first"] = place([digits(r) for r in shown], truth), shown[:3]
        case["nickname_given"], case["color"], case["color_guess"] = likely["nickname"], q["dial_color"], likely["dial_color"]
        cases.append(case)

    result = {"references": {name: len(refs) for name, refs in can.items()}, "methods": {}}
    for name in can:
        result["methods"][name] = {}
        for group in ("real", "shop", "all"):
            chosen = [c for c in cases if group in (c["set"], "all")]
            result["methods"][name][group] = summary([c[name] for c in chosen],
                                                     [digits(c["reference"]) in can[name] for c in chosen])
    # only photos whose complete reference has letters and whose number was found
    lettered = [c for c in cases if c["reference"] != digits(c["reference"]) and (c["engine"] or 0) < 3
                and c["engine"] is not None]
    result["letters"] = {"photos": len(lettered), "right": sum(c["reference"] in c["engine_first"] for c in lettered)}
    named = [c for c in cases if c["nickname"]]
    result["nickname"] = {"photos with one": len(named), "right": sum(c["nickname_given"] == c["nickname"] for c in named),
                          "given to photos without one": sum(bool(c["nickname_given"]) for c in cases if not c["nickname"])}
    result["dial color"] = {group: {
        "photos": sum(c["set"] == group for c in cases),
        "right": sum(c["set"] == group and c["color"] == c["color_guess"] for c in cases)} for group in ("real", "shop")}
    print(json.dumps(result["references"]), json.dumps(result["letters"]), json.dumps(result["nickname"]), json.dumps(result["dial color"]))
    for name, groups in result["methods"].items():
        print(name, *(f"| {g} {r}" for g, r in groups.items()))
    OUTPUT.write_text(json.dumps({**result, "cases": cases}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
