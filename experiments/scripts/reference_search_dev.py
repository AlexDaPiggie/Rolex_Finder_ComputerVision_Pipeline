"""
Choose the reference search settings without touching the test set.

Development questions: one Watch Detector shop photo per (shop, reference), answered with that whole shop hidden.
Compares the photo pool, how many close photos count per reference, and the weight of the family vote.

    python experiments/scripts/reference_search_dev.py
"""
import itertools
from pathlib import Path

import numpy as np

from src.engines.fast.identify import Identifier, family_probabilities
from src.evaluation.reference_accuracy import search_pool

NEAREST, FAMILY = (1, 2, 3, 5), (0.0, 0.005, 0.01, 0.02, 0.04)


def main():
    pool = search_pool(Path("features_out/enc"))
    m = Identifier("models/siglip_head.npz", "assets/rolex_variants.json")
    names, first = np.unique(pool["reference"], return_inverse=True)
    family = pool["family_of"](names, m.names)
    print(len(names), "references,", len(pool["reference"]), "photos, no family:", int((family < 0).sum()))
    outside = np.flatnonzero(pool["source"] != "swisswatchexpo")
    rng = np.random.default_rng(0)
    chosen = {}
    for i in rng.permutation(outside):
        chosen.setdefault((pool["source"][i], pool["reference"][i]), i)
    order = np.argsort(first, kind="stable")
    starts = np.flatnonzero(np.r_[True, np.diff(first[order]) > 0])
    results = {}
    for i in chosen.values():
        hidden = pool["source"] == pool["source"][i]
        if not (~hidden & (first == first[i])).any():
            continue
        query, views = pool["vectors"][i], pool["views"][i]
        logp = np.log(family_probabilities(views, m.weight, m.bias, m.scale) + 1e-6)
        vote = np.where(family >= 0, logp[family], np.log(1 / len(m.names)))
        similarity = pool["vectors"] @ query
        similarity[hidden] = -1
        grouped = np.split(similarity[order], starts[1:])
        top = [np.sort(g)[::-1][:max(NEAREST)] for g in grouped]
        for k, w in itertools.product(NEAREST, FAMILY):
            score = np.array([t[:k][t[:k] > -1].mean() if t[0] > -1 else -9 for t in top]) + w * vote
            results.setdefault((k, w), []).append(int((score > score[first[i]]).sum()))
    n = len(results[1, 0.0])
    print(n, "questions")
    for key, places in results.items():
        p = np.array(places)
        print("nearest", key[0], "family", key[1], *(f"top{t} {(p < t).mean():.3f}" for t in (1, 3, 5)))


if __name__ == "__main__":
    main()
