"""
Does "family = family of the best variant" keep family accuracy? Held-out photos (head probabilities from
experiments/scripts/variant_refs.py). Run: python -m experiments.scripts.family_from_variant
"""
import json
from pathlib import Path

import numpy as np

from src.training import siglip_head as sh

d = sh.load(Path("features_out/enc"))
catalog = json.loads(Path("assets/rolex_variants.json").read_text(encoding="utf-8"))
probs = np.load("features_out/enc/fast_cv_probs.npy")
names, labels = d["names"], d["labels"]
sky, ld = names.index("sky_dweller"), names.index("land_dweller")
ids, protos, source = sh.prototypes(d, catalog, site_only=sh.SITE_PHOTO_ONLY)
family_of = {v["id"]: f for f, items in catalog.items() for v in items}
fam = np.array([names.index(family_of[i]) for i in ids])
site = np.array([s == "site photo" for s in source])
groups = sh.creators(d["files"])
unique = sorted(set(groups))
np.random.default_rng(0).shuffle(unique)
fold = np.array([{g: i % sh.FOLDS for i, g in enumerate(unique)}[g] for g in groups])
test = sh.unit(d["test"].mean(axis=1))
# Sky-Dweller has no variant reference photos: one family reference, from the other folds' photos only
sky_proto = {k: sh.unit(d["test"][(labels == sky) & (fold != k), 0].mean(axis=0)) for k in range(sh.FOLDS)}
subsets = {"294": (labels != ld) & (labels != sky), "454": labels != sky, "sky": labels == sky}
ranked_head = (probs > probs[np.arange(len(labels)), labels][:, None]).sum(axis=1)
print("head alone      ", {k: (round(float((ranked_head[m] < 1).mean()) * 100, 1), round(float((ranked_head[m] < 3).mean()) * 100, 1)) for k, m in subsets.items()})
for w in (0.5, 1, 2, 3, 4, 6, 10):
    rank = np.zeros(len(labels), int)
    conf = np.zeros(len(labels))
    for n in range(len(labels)):
        sims = protos @ test[n]
        sims[site & (protos @ d["test"][n, 0] > 0.95)] = -1  # a reference that is the test photo itself
        scores = np.full(len(names), -np.inf)
        np.maximum.at(scores, fam, sh.SIM_SCALE * sims + w * np.log(probs[n][fam] + 1e-6))
        scores[sky] = sh.SIM_SCALE * float(sky_proto[fold[n]] @ test[n]) + w * np.log(probs[n][sky] + 1e-6)
        rank[n] = (scores > scores[labels[n]]).sum()
        p = np.exp(scores - scores.max())
        conf[n] = (p / p.sum()).max()
    right = rank < 1
    print(f"variant-led w={w:<4}", {k: (round(float((rank[m] < 1).mean()) * 100, 1), round(float((rank[m] < 3).mean()) * 100, 1)) for k, m in subsets.items()},
          "| share >=0.8:", round(float((conf >= 0.8).mean()), 2), "right when >=0.8:", round(float(right[conf >= 0.8].mean()), 3),
          "right when <0.5:", round(float(right[conf < 0.5].mean()), 3) if (conf < 0.5).any() else None)
