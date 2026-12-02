"""
How often is the true reference number first when references are ordered by closeness?
Retailer validation and test photos (their reference is in the file name; the reference photos are all from the
training split). The variant is taken as known: this measures the ordering inside a variant.

    python -m experiments.scripts.reference_order
"""
import csv
import json
from pathlib import Path

import numpy as np

from src.engines.fast.identify import Identifier
from src.training.variant_gallery import file_references, matches, normalise

m = Identifier("models/siglip_head.npz", "assets/rolex_variants.json",
               "models/variant_gallery.npz", "models/reference_gallery.npz")
labels = json.loads(Path("experiments/results/variant_labels.json").read_text())
rows = {r["image_id"]: r for r in csv.DictReader(Path("data/manifests/images.csv").open(encoding="utf-8"))}
family_refs = {}
for v in m.variants.values():
    family_refs.setdefault(v["family"], set()).update(normalise(r) for r in v.get("reference_examples", []))

ranks, chance1, chance3, first_listed, no_photo = [], [], [], 0, 0
for split in ("val", "test"):
    data = np.load(f"features_out/enc/siglip2-b16-256_{split}.npz")
    for i in np.flatnonzero((data["augs"] == 0) & (data["views"] == 0)):
        key = str(data["keys"][i])
        variant, stem = labels.get(key), key.split("/")[-1]
        if variant not in m.variants or stem not in rows:
            continue
        listed = m.variants[variant]["reference_examples"]
        tokens = file_references(rows[stem]["image_url"])
        true = [r for r in listed if matches(r, tokens, family_refs[m.variants[variant]["family"]])]
        if len(true) != 1:
            continue
        query = data["feats"][i].astype("float32")
        ordered = m.order_references(variant, query / np.linalg.norm(query))
        with_photo = [item["ref"] for item in ordered if item["photo"]]
        if len(with_photo) < 2:
            continue  # nothing to order
        if true[0] not in with_photo:
            no_photo += 1
            continue
        ranks.append(with_photo.index(true[0]) + 1)
        chance1.append(1 / len(with_photo))
        chance3.append(min(3, len(with_photo)) / len(with_photo))
        first_listed += next(r for r in listed if r in with_photo) == true[0]

ranks = np.array(ranks)
print(f"photos {len(ranks)} (true reference has no photo: {no_photo})")
print(f"closest-looking order: first {100 * (ranks == 1).mean():.1f}%, top 3 {100 * (ranks <= 3).mean():.1f}%")
print(f"catalog order (today): first {100 * first_listed / len(ranks):.1f}%")
print(f"random order:          first {100 * np.mean(chance1):.1f}%, top 3 {100 * np.mean(chance3):.1f}%")
