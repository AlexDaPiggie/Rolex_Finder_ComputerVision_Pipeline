"""
Control for experiments/scripts/stella.py: the Stella photos are casual web shots, so check casual photos of OTHER watches
too. Counts how often they are called Stella before and after adding the Stella photos to reference and gallery, and
family accuracy on the held-out real photos.

    python -m experiments.scripts.stella_control
"""
import json
from pathlib import Path

import numpy as np

from experiments.scripts.stella import CACHE, STELLA, add_stella
from src.engines.fast.identify import Identifier, family_probabilities
from src.training import siglip_head as sh

HEAD, CATALOG, GALLERY = "models/siglip_head.npz", "assets/rolex_variants.json", "models/variant_gallery.npz"
extra = np.load(CACHE)["emb"]
before = Identifier(HEAD, CATALOG, GALLERY)
after = Identifier(HEAD, CATALOG, GALLERY)
add_stella(after, extra, *after.gallery[STELLA])

d = sh.load(Path("features_out/enc"))
probs = np.load("features_out/enc/fast_cv_probs.npy")
president = d["names"].index("president")

g = np.load(GALLERY)
web = [i for i in range(len(g["variant"])) if str(g["variant"][i]).startswith("president_") and g["variant"][i] != STELLA
       and not str(g["path"][i]).split("/")[-1].startswith("r_")]
real = np.flatnonzero(d["labels"] == president)

for name, m in (("before", before), ("after", after)):
    web_hits = []
    for i in web:
        views = g["emb"][i : i + 1].astype("float32")
        views = views / np.linalg.norm(views)
        predicted, _, ids, _, _ = m.rank(views[0], family_probabilities(views, m.weight, m.bias, m.scale))
        web_hits.append(ids[0] == STELLA)
    real_hits = []
    for n in real:
        predicted, _, ids, _, _ = m.rank(sh.unit(d["test"][n].mean(axis=0)), probs[n])
        if ids[0] == STELLA:
            real_hits.append(str(d["files"][n]))
    right = np.array([m.names.index(m.rank(sh.unit(d["test"][n].mean(axis=0)), probs[n])[0]) == d["labels"][n]
                      for n in range(len(d["labels"]))])
    mask = d["labels"] != d["names"].index("sky_dweller")
    print(f"{name:6s}: web photos of other President variants called Stella {sum(web_hits)}/{len(web)} | real President photos "
          f"called Stella {len(real_hits)}/{len(real)} {real_hits} | family top-1 on {mask.sum()} real photos "
          f"{100 * right[mask].mean():.1f}%")

# the labelled real photos: variant accuracy must not drop
al = {Path(f).name: i for i, f in enumerate(d["extra"]["real_files"])}
row = {Path(f).name: i for i, f in enumerate(d["files"])}
views_all = np.stack([d["extra"]["real_full"], d["extra"]["real_centre"]], axis=1)
for name, m in (("before", before), ("after", after)):
    t1 = t3 = 0
    for q in json.loads(Path("experiments/results/real_variant_labels.json").read_text(encoding="utf-8")):
        f = Path(q["file"]).name
        v = views_all[al[f]]
        p = probs[row[f]] if f in row else family_probabilities(v, m.weight, m.bias, m.scale)
        ids = m.rank(sh.unit(v.mean(axis=0)), p)[2]
        t1 += ids[0] == q["variant"]
        t3 += q["variant"] in ids[:3]
    print(f"{name:6s}: variant on labelled real photos top-1 {t1}, top-3 {t3}")
