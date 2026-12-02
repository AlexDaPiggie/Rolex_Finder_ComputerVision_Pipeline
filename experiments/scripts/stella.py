"""
Do web photos of Stella dials make the pipeline find them, without calling ordinary Day-Dates "Stella"?

    python -m experiments.scripts.stella embed IMAGE...   # embeds the kept photos and the given test images (Modal)
    python -m experiments.scripts.stella test

Held out: the kept photos are split into 4 folds by source website. For each fold the head, the Stella reference and
the Stella gallery are rebuilt without it. Test images passed to "embed" are never used for building.
"""
import csv
import io
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

import numpy as np

from src.engines.fast.identify import Identifier, family_probabilities
from src.engines.common.siglip_onnx import centre_crop, load_image
from src.training import siglip_head as sh

CACHE = Path("features_out/enc/stella.npz")
FOLDS = 4
STELLA = "president_stella"


def embed(tests: list[str]):
    from experiments.modal.modal_siglip import app, embed_files

    kept = json.loads(Path("data/stella_web/keep.json").read_text())
    paths = [Path("data/stella_web") / name for name in kept] + [Path(t) for t in tests]
    blobs = []
    for path in paths:
        img = load_image(path.read_bytes())
        for view in (img, centre_crop(img, 0.7), centre_crop(img, 0.5)):
            buffer = io.BytesIO()
            view.save(buffer, format="PNG")
            blobs.append(buffer.getvalue())
    with app.run():
        emb = np.stack(embed_files.remote(blobs)).astype("float32")
    emb = sh.unit(emb).reshape(len(paths), 3, -1)
    near = (emb[len(kept):, 0] @ emb[: len(kept), 0].T).max(axis=1)
    print("closest training photo to each test image (cosine):", near.round(3))
    np.savez(CACHE, files=np.array(kept), emb=emb[: len(kept)], tests=emb[len(kept):],
             test_names=np.array([Path(t).name for t in tests]))


def build(d: dict, extra: np.ndarray, weight: int, head_cache: dict):
    """Identifier with the Stella photos `extra` (n, 3 views, dim) added to head training, reference and gallery."""
    names = d["names"]
    president = names.index("president")
    x, y = sh.training_set(d, np.ones(len(d["labels"]), dtype=bool), 2)
    if len(extra) and weight:
        x = np.concatenate([x] + [extra.reshape(-1, extra.shape[-1])] * weight)
        y = np.concatenate([y] + [np.full(extra.shape[0] * 3, president)] * weight)
    head, scale = sh.fit_head(x, y)
    m = Identifier("models/siglip_head.npz", "assets/rolex_variants.json", "models/variant_gallery.npz")
    m.weight, m.bias, m.scale = head.weight.detach().numpy(), head.bias.detach().numpy(), scale
    return m


def add_stella(m: Identifier, extra: np.ndarray, base_vectors: np.ndarray, base_photos: list):
    """Reference vector = mean of the site photo and the new photos; gallery = old photos plus the new ones."""
    i = m.prototype_ids.index(STELLA)
    m.prototypes = m.prototypes.copy()
    new = extra[:, 0]
    m.prototypes[i] = sh.unit(np.concatenate([m.prototypes[i:i + 1], new]).mean(axis=0))
    m.gallery[STELLA] = (np.concatenate([base_vectors, new]), base_photos + [{}] * len(new))


def stella_rank(m: Identifier, views: np.ndarray) -> tuple[str, int | None]:
    probs = family_probabilities(views, m.weight, m.bias, m.scale)
    query = sh.unit(views.mean(axis=0))
    predicted, _, ids, _, _ = m.rank(query, probs)
    return predicted, ids.index(STELLA) + 1 if predicted == "president" else None


def test():
    data = np.load(CACHE)
    emb, files = data["emb"], [str(f) for f in data["files"]]
    pages = {r["file"]: urlparse(r["page"]).netloc for r in csv.DictReader(
        open("data/stella_web/manifest.csv", encoding="utf-8"))}
    sources = sorted({pages[f] for f in files})
    np.random.default_rng(0).shuffle(sources)
    # largest sources first into the smallest fold
    counts = {s: sum(pages[f] == s for f in files) for s in sources}
    folds, size = {}, [0] * FOLDS
    for source in sorted(sources, key=lambda s: -counts[s]):
        k = int(np.argmin(size))
        folds[source], size[k] = k, size[k] + counts[source]
    fold = np.array([folds[pages[f]] for f in files])
    print(len(files), "photos from", len(sources), "websites, fold sizes", size)

    d = sh.load(Path("features_out/enc"))
    labels = json.loads(Path("experiments/results/variant_labels.json").read_text())
    val = d["val"]
    ordinary = np.flatnonzero([a == 0 and labels.get(k, "").startswith("president_") and v == 0
                               for k, a, v in zip(val["keys"], val["augs"], val["views"])])
    ordinary_views = val["feats"][ordinary].astype("float32")[:, None, :]
    wanted_ordinary = [labels[k] for k in val["keys"][ordinary]]

    for weight in (0, 3, 10):
        for use_reference in (False, True):
            if weight == 0 and not use_reference:
                settings = "as now"
            else:
                settings = f"head weight {weight}, reference+gallery {'yes' if use_reference else 'no'}"
            held = []
            for k in range(FOLDS):
                m = build(d, emb[fold != k], weight, {})
                if use_reference:
                    add_stella(m, emb[fold != k], *m.gallery[STELLA])
                held += [stella_rank(m, emb[n, :2]) for n in np.flatnonzero(fold == k)]
            m = build(d, emb, weight, {})
            if use_reference:
                add_stella(m, emb, *m.gallery[STELLA])
            as_stella = variant_right = family_right = 0
            for views, wanted in zip(ordinary_views, wanted_ordinary):
                probs = family_probabilities(views, m.weight, m.bias, m.scale)
                predicted, _, ids, _, _ = m.rank(views[0], probs)
                family_right += predicted == "president"
                variant_right += ids[0] == wanted
                as_stella += ids[0] == STELLA
            tests = []
            for name, views in zip(data["test_names"], data["tests"]):
                tests.append(f"{name}: {stella_rank(m, views[:2])}")
            n = len(held)
            print(f"{settings:38s} | held-out Stella: family {sum(p == 'president' for p, _ in held)}/{n}, "
                  f"1st {sum(r == 1 for _, r in held)}, top 3 {sum(r is not None and r <= 3 for _, r in held)} | "
                  f"ordinary Day-Date ({len(ordinary)}): family {family_right}, variant {variant_right}, "
                  f"called Stella {as_stella} | {'; '.join(tests)}", flush=True)


if __name__ == "__main__":
    embed(sys.argv[2:]) if sys.argv[1] == "embed" else test()
