"""
Should the gallery photos also decide the ranking? A variant's similarity becomes
(1 - a) * similarity to its reference vector + a * mean similarity of its k closest gallery photos.

    python -m experiments.scripts.gallery_rank

Three test sets. A gallery photo that is (nearly) the query itself is hidden for that query.
  real31   hand-labelled real photos
  web      web photos of variants that have a single reference (the site photo), checked by eye; the rare variants
  retail   retailer validation photos (augmented), variant from the reference number
Also reports family accuracy on the held-out real photos.
"""
import json
from pathlib import Path

import numpy as np

from src.engines.fast.identify import Identifier, family_probabilities, softmax
from src.training import siglip_head as sh
from src.training.clip_head import predict

NEAR = 0.95
RULES = [(0.0, 1)] + [(a, k) for k in (1, 3) for a in (0.25, 0.5, 0.75, 1.0)]

d = sh.load(Path("features_out/enc"))
m = Identifier("models/siglip_head.npz", "assets/rolex_variants.json", "models/variant_gallery.npz")
cv = np.load("features_out/enc/fast_cv_probs.npy")[:, : len(m.names)]
catalog = json.loads(Path("assets/rolex_variants.json").read_text(encoding="utf-8"))
_, _, source = sh.prototypes(d, {f: v for f, v in catalog.items() if f in m.names}, site_only=sh.SITE_PHOTO_ONLY)
site_only = {i for i, s in zip(m.prototype_ids, source) if s == "site photo"}
gallery = np.load("models/variant_gallery.npz")
G = gallery["emb"].astype("float32")
G /= np.linalg.norm(G, axis=1, keepdims=True)
column = {v: i for i, v in enumerate(m.prototype_ids)}
members = [np.flatnonzero(gallery["variant"] == v) for v in m.prototype_ids]
sky = m.names.index("sky_dweller")
sky_ids = [i for i, v in m.variants.items() if v["family"] == "sky_dweller"]


def head_probs(x: np.ndarray) -> np.ndarray:
    return softmax(m.scale * (x @ m.weight.T + m.bias))


def evaluate(query, full, probs, a, k):
    """(predicted family index, variant ids of that family best first)."""
    proto = m.prototypes @ query
    sims = G @ query
    hidden = (G @ full) > NEAR
    sims[hidden] = -1
    best = proto.copy()
    for n, rows in enumerate(members):
        top = np.sort(sims[rows][sims[rows] > -1])[-k:]
        if len(top):
            best[n] = top.mean()
    # blending changes the scale of the similarities, so shift every variant's blend back onto the prototype's level
    blend = (1 - a) * proto + a * (best - (best - proto).mean())
    scores = m.sim_scale * blend + m.family_weight * np.log(probs[m.prototype_family] + 1e-6)
    family = np.full(len(m.names), -np.inf)
    np.maximum.at(family, m.prototype_family, scores)
    family[sky] = m.sim_scale * float(m.extra_vectors[0] @ query) + m.family_weight * np.log(probs[sky] + 1e-6)
    f = int(family.argmax())
    own = np.flatnonzero(m.prototype_family == f)
    ids = [m.prototype_ids[i] for i in own[np.argsort(-scores[own], kind="stable")]]
    return f, ids, family


def variant_set(items, a, k):
    """items: (query, full view, head probabilities, wanted variant). -> top1, top3 counts."""
    top1 = top3 = 0
    for query, full, probs, wanted in items:
        ids = evaluate(query, full, probs, a, k)[1]
        if ids and ids[0] == "submariner_comex" and len(ids) > 1:
            ids = ids[1:2] + ids[:1] + ids[2:]
        top1 += ids[:1] == [wanted]
        top3 += wanted in ids[:3]
    return top1, top3


views = np.stack([d["extra"]["real_full"], d["extra"]["real_centre"]], axis=1)
at = {Path(f).name: i for i, f in enumerate(d["extra"]["real_files"])}
row = {Path(f).name: i for i, f in enumerate(d["files"])}
real31 = []
for q in json.loads(Path("experiments/results/real_variant_labels.json").read_text(encoding="utf-8")):
    name = Path(q["file"]).name
    v = views[at[name]]
    p = cv[row[name]] if name in row else family_probabilities(v, m.weight, m.bias, m.scale)
    real31.append((sh.unit(v.mean(axis=0)), v[0], p, q["variant"]))

web = [(G[i], G[i], head_probs(G[i]), str(gallery["variant"][i])) for i in range(len(G))
       if str(gallery["path"][i]).split("/")[-1].startswith("w_") and str(gallery["variant"][i]) in site_only]

labels = json.loads(Path("experiments/results/variant_labels.json").read_text())
val = d["val"]
rows = np.flatnonzero([a == 1 and k in labels for k, a in zip(val["keys"], val["augs"])])
xv = val["feats"][rows].astype("float32")
retail = [(x, x, head_probs(x), labels[k]) for x, k in zip(xv, val["keys"][rows]) if labels[k] in column]

real_labels = d["labels"]
subsets = {"294": (real_labels != d["names"].index("land_dweller")) & (real_labels != sky), "454": real_labels != sky}
queries = sh.unit(d["test"].mean(axis=1))

print(f"{'a':>5} {'k':>2} | real31 ({len(real31)}) | web ({len(web)}) | retail ({len(retail)}) % | family 294 / 454 %")
for a, k in RULES:
    r, w, v = variant_set(real31, a, k), variant_set(web, a, k), variant_set(retail, a, k)
    right = np.array([evaluate(queries[n], d["test"][n, 0], cv[n], a, k)[0] == real_labels[n] for n in range(len(real_labels))])
    fam = " / ".join(f"{100 * right[s].mean():.1f}" for s in subsets.values())
    print(f"{a:5} {k:2} | {r[0]:2} / {r[1]:2} | {w[0]:3} / {w[1]:3} | {100 * v[0] / len(retail):.1f} / {100 * v[1] / len(retail):.1f} | {fam}", flush=True)
