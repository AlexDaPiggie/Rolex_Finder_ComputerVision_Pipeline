"""
Which reference should each variant have? Compares rules for rare variants with the family head held out.

    python -m experiments.scripts.variant_refs
"""
import json
from pathlib import Path

import numpy as np

from src.training import siglip_head as sh
from src.engines.fast.identify import variant_scores
from src.training.clip_head import predict

d = sh.load(Path("features_out/enc"))
catalog = json.loads(Path("assets/rolex_variants.json").read_text(encoding="utf-8"))
sky_weight = 2

groups = sh.creators(d["files"])
unique = sorted(set(groups))
np.random.default_rng(0).shuffle(unique)
fold = np.array([{g: i % sh.FOLDS for i, g in enumerate(unique)}[g] for g in groups])
cache = Path("features_out/enc/fast_cv_probs.npy")
if cache.exists():
    probs = np.load(cache)
else:
    probs = sh.cross_validate(d, fold, sky_weight)["full+centre"].mean(axis=0)
    np.save(cache, probs)

x, y = sh.training_set(d, np.ones(len(d["labels"]), dtype=bool), sky_weight)
head, scale = sh.fit_head(x, y)

RULES = {"as now": dict(min_photos=1, site_only=()), "COMEX from site photo": dict(min_photos=1, site_only=("submariner_comex",)),
         "under 5 photos: site photo": dict(min_photos=5, site_only=()),
         "under 10 photos: site photo": dict(min_photos=10, site_only=())}
val, labels = d["val"], json.loads(Path("experiments/results/variant_labels.json").read_text())
rows = np.array([a == 1 and k in labels for k, a in zip(val["keys"], val["augs"])])
for name, rule in RULES.items():
    ids, protos, source = sh.prototypes(d, catalog, **rule)
    _, result = sh.variant_test(d, catalog, ids, protos, source, probs, head, scale)
    v, r = result["retailer_validation"]["2.0"], result["real"]["2.0"]
    print(f"{name:30s} references {len(ids)} (site photo {source.count('site photo')}) | retailer val {v['top1']:.4f} "
          f"/ {v['top3']:.4f} | real 31: {r['top1']} / {r['top3']}", flush=True)
