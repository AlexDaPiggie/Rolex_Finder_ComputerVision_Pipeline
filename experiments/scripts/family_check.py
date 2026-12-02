"""Accuracy of the serving code itself (Identifier.rank) with held-out head probabilities.
Run: python -m experiments.scripts.family_check"""
import json
from pathlib import Path

import numpy as np

from src.engines.fast.identify import Identifier
from src.training import siglip_head as sh

d = sh.load(Path("features_out/enc"))
probs = np.load("features_out/enc/fast_cv_probs.npy")
m = Identifier("models/siglip_head.npz", "assets/rolex_variants.json", "models/variant_gallery.npz")
names, labels = d["names"], d["labels"]
sky, ld = names.index("sky_dweller"), names.index("land_dweller")
right = np.zeros(len(labels), bool)
top3 = np.zeros(len(labels), bool)
conf = np.zeros(len(labels))
for n in range(len(labels)):
    predicted, family_probs, *_ = m.rank(sh.unit(d["test"][n].mean(axis=0)), probs[n][: len(m.names)])
    right[n] = names.index(predicted) == labels[n]
    top3[n] = (family_probs > family_probs[labels[n]]).sum() < 3
    conf[n] = family_probs.max()
for name, mask in (("294", (labels != ld) & (labels != sky)), ("454", labels != sky), ("sky", labels == sky)):
    print(f"{name}: family top-1 {100 * right[mask].mean():.1f}, top-3 {100 * top3[mask].mean():.1f}")
other = labels != sky
print("share >= 0.8:", round(float((conf[other] >= 0.8).mean()), 2), "right then:", round(float(right[other & (conf >= 0.8)].mean()), 3))

al = {Path(f).name: i for i, f in enumerate(d["extra"]["real_files"])}
row = {Path(f).name: i for i, f in enumerate(d["files"])}
views = np.stack([d["extra"]["real_full"], d["extra"]["real_centre"]], axis=1)
t1 = t3 = 0
queries = json.loads(Path("experiments/results/real_variant_labels.json").read_text(encoding="utf-8"))
from src.engines.fast.identify import family_probabilities
for q in queries:
    name = Path(q["file"]).name
    v = views[al[name]]
    p = probs[row[name]][: len(m.names)] if name in row else family_probabilities(v, m.weight, m.bias, m.scale)
    ids = m.rank(sh.unit(v.mean(axis=0)), p)[2]
    t1 += ids[0] == q["variant"]
    t3 += q["variant"] in ids[:3]
print(f"variant on {len(queries)} labelled photos: top-1 {t1}, top-3 {t3}")
