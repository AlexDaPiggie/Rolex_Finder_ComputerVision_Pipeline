"""
The serving code with the Stella photos and dial-colour check. The Stella photos are in the shipped gallery here, so
Stella accuracy cannot be measured this way (use experiments/scripts/stella.py); this checks that nothing else changed.

    python -m experiments.scripts.stella_check
"""
import json
from pathlib import Path

import numpy as np

from src.engines.fast.identify import Identifier, family_probabilities
from src.training import siglip_head as sh

STELLA = "president_stella"
m = Identifier("models/siglip_head.npz", "assets/rolex_variants.json", "models/variant_gallery.npz",
               "models/reference_gallery.npz", "models/colour_check.npz")
d = sh.load(Path("features_out/enc"))
probs = np.load("features_out/enc/fast_cv_probs.npy")
queries = sh.unit(d["test"].mean(axis=1))
out = [m.rank(queries[n], probs[n]) for n in range(len(d["labels"]))]
right = np.array([m.names.index(o[0]) == label for o, label in zip(out, d["labels"])])
mask = d["labels"] != d["names"].index("sky_dweller")
president = np.flatnonzero(d["labels"] == d["names"].index("president"))
print(f"family top-1 on {mask.sum()} real photos: {100 * right[mask].mean():.1f}%")
print("real President photos called Stella:", sum(out[n][2][0] == STELLA for n in president), "of", len(president))

al = {Path(f).name: i for i, f in enumerate(d["extra"]["real_files"])}
row = {Path(f).name: i for i, f in enumerate(d["files"])}
views = np.stack([d["extra"]["real_full"], d["extra"]["real_centre"]], axis=1)
t1 = t3 = 0
for q in json.loads(Path("experiments/results/real_variant_labels.json").read_text(encoding="utf-8")):
    name = Path(q["file"]).name
    v = views[al[name]]
    p = probs[row[name]] if name in row else family_probabilities(v, m.weight, m.bias, m.scale)
    ids = m.rank(sh.unit(v.mean(axis=0)), p)[2]
    t1 += ids[0] == q["variant"]
    t3 += q["variant"] in ids[:3]
print(f"variant on labelled real photos: top-1 {t1}, top-3 {t3}")

book = np.load("features_out/enc/stella.npz")["tests"][0, :2]
predicted, _, ids, _, _ = m.rank(sh.unit(book.mean(axis=0)), family_probabilities(book, m.weight, m.bias, m.scale))
print("book cover:", predicted, ids[:3])
