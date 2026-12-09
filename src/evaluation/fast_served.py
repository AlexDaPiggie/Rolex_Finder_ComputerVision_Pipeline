"""
Held-out accuracy of the fast pipeline exactly as the app answers (Identifier.rank): head probabilities from
5-fold cross-validation split by photographer or website, then variant references and gallery photos.
A reference, gallery photo or Sky-Dweller reference that is (nearly) the tested photo is left out for that photo.

Needs features_out/enc/ (see src/training/siglip_head.py) and the fast engine's artifacts.

    python -m src.evaluation.fast_served

Writes experiments/results/fast_served.json.
"""
import json
from pathlib import Path

import numpy as np

from src.engines.fast.identify import Identifier, family_probabilities, watch_margin
from src.training import siglip_head as sh

NEAR = 0.95
SKY_WEIGHT = 2  # as the saved head (experiments/results/fast_pipeline.json)


def main():
    d = sh.load(Path("features_out/enc"))
    m = Identifier("models/siglip_head.npz", "assets/rolex_variants.json", "models/variant_gallery.npz",
                   colour_path="models/colour_check.npz")
    labels, names = d["labels"], d["names"]
    sky, ld = names.index("sky_dweller"), names.index("land_dweller")
    groups = sh.creators(d["files"])
    unique = sorted(set(groups))
    np.random.default_rng(0).shuffle(unique)
    fold_of = {g: i % sh.FOLDS for i, g in enumerate(unique)}
    fold = np.array([fold_of[g] for g in groups])
    probs = sh.cross_validate(d, fold, SKY_WEIGHT)["full+centre"].mean(axis=0)[:, : len(m.names)]
    sky_reference = [sh.unit(d["test"][(labels == sky) & (fold != k), 0].mean(axis=0)) for k in range(sh.FOLDS)]

    catalog = json.loads(Path("assets/rolex_variants.json").read_text(encoding="utf-8"))
    _, _, source = sh.prototypes(d, {f: v for f, v in catalog.items() if f in m.names}, site_only=sh.SITE_PHOTO_ONLY)
    site = np.array([s == "site photo" for s in source])
    gallery, prototypes, extra_vectors = m.gallery, m.prototypes, m.extra_vectors

    def rank(views: np.ndarray, p: np.ndarray, k: int | None):
        """Identifier.rank for one photo (whole, centre), with its own copies hidden."""
        full = views[0]
        m.gallery = {}
        for variant, (vectors, photos) in gallery.items():
            keep = np.flatnonzero(vectors @ full <= NEAR)
            if len(keep):
                m.gallery[variant] = vectors[keep], [photos[i] for i in keep]
        m.prototypes = prototypes.copy()
        m.prototypes[site & (prototypes @ full > NEAR)] = 0
        if k is not None:
            m.extra_vectors = sky_reference[k][None]
        answer = m.rank(sh.unit(views.mean(axis=0)), p)
        m.gallery, m.prototypes, m.extra_vectors = gallery, prototypes, extra_vectors
        return answer

    # family
    place = np.zeros(len(labels), dtype=int)
    for n in range(len(labels)):
        family_probs = rank(d["test"][n], probs[n], fold[n])[1]
        place[n] = int((family_probs > family_probs[labels[n]]).sum())

    def score(mask):
        return {"photos": int(mask.sum()), "top1": int((place[mask] < 1).sum()), "top3": int((place[mask] < 3).sum())}

    real = (labels != ld) & (labels != sky)
    result = {"family": {"real": score(real), "land_dweller": score(labels == ld), "sky_dweller": score(labels == sky)},
              "per_family": {names[c]: score(labels == c) for c in sorted(set(labels[real].tolist()))}}

    # variant, on the hand-labelled photos
    row_of = {Path(f).name: i for i, f in enumerate(d["files"])}
    extra = d["extra"]
    at = {Path(f).name: i for i, f in enumerate(extra["real_files"])}
    queries = json.loads(Path("assets/training/real_variant_labels.json").read_text(encoding="utf-8"))
    top1 = top3 = held_out = 0
    for q in queries:
        name = Path(q["file"]).name
        views = np.stack([extra["real_full"][at[name]], extra["real_centre"][at[name]]])
        if name in row_of:
            row, held_out = row_of[name], held_out + 1
            ids = rank(views, probs[row], fold[row])[2]
        else:  # never trained on, so the saved head is fair
            ids = rank(views, family_probabilities(views, m.weight, m.bias, m.scale), None)[2]
        top1 += ids[:1] == [q["variant"]]
        top3 += q["variant"] in ids[:3]
    result["variant"] = {"photos": len(queries), "top1": top1, "top3": top3, "variants": len(m.prototype_ids)}

    watches = [watch_margin(e, m.watch_text, m.other_text) for e in d["test"][:, 0]]
    others = [watch_margin(e, m.watch_text, m.other_text) for e in d["non_watch"]]
    result["watch_check"] = {"watches": len(watches), "accepted": int(sum(x >= m.watch_threshold for x in watches)),
                             "non_watches": len(others), "rejected": int(sum(x < m.watch_threshold for x in others))}
    Path("experiments/results/fast_served.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
