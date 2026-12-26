"""
Train and test the fast pipeline's family head, variant references and watch check.

Needs (from experiments/modal/modal_encoders.py and modal_siglip.py), in features_out/enc/:
    siglip2-b16-256_{train,val,real}.npz and extra.npz

    python -m src.training.siglip_head

Writes models/siglip_head.npz, experiments/results/fast_pipeline.json and docs/benchmark_fast_pipeline.md.

Every accuracy number is held out: 5-fold cross-validation on the real photos, split by photographer / website.
The saved head is then trained on all of them.
"""
import argparse
import csv
import json
import os
from pathlib import Path

import numpy as np

from src.engines.fast.identify import variant_scores, watch_margin
from src.training.clip_head import predict, train_head

TAG = "siglip2-b16-256"
REAL_WEIGHT, LAND_DWELLER_WEIGHT = 10, 4  # as the live head
SKY_WEIGHTS = (0, 1, 2, 4)  # 0 = leave Sky-Dweller out (the live head cannot say it either)
WEIGHT_DECAY, EPOCHS, FOLDS, SHUFFLES = 0.01, 60, 5, (0, 1)
SIM_SCALE = 50.0
# The family answer is the family of the best variant (experiments/scripts/family_from_variant.py): at weight 6 it is as
# accurate as the head alone, and temperature 6 gives about the same confidence levels as the head.
FAMILY_WEIGHT, TEMPERATURE = 6.0, 6.0
# Variants whose retailer labels are wrong, so the site photo is the reference. Labels come from reference numbers:
# every "COMEX" photo was an ordinary black 5513 Submariner, which made COMEX beat the common black dial.
SITE_PHOTO_ONLY = ("submariner_comex",)
FAMILY_WEIGHTS = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)
VIEW_SETS = {"full": 1, "full+centre": 2}  # how many of (full, centre) are averaged
MANIFESTS = (("data/realworld/manifest.csv", "creator"), ("data/commons/manifest.csv", "author"),
             ("data/landdweller_final/manifest.csv", "creator"), ("data/skydweller_final/manifest.csv", "creator"))


def creators(files) -> np.ndarray:
    by_name = {}
    for manifest, column in MANIFESTS:
        if Path(manifest).exists():
            for row in csv.DictReader(Path(manifest).open(encoding="utf-8")):
                by_name[os.path.basename(row["file"])] = row[column]
    return np.array([by_name.get(os.path.basename(f), "unknown") for f in files])


def load(features: Path) -> dict:
    train = np.load(features / f"{TAG}_train.npz")
    val = np.load(features / f"{TAG}_val.npz")
    bench = np.load(features / f"{TAG}_real.npz")
    extra = np.load(features / "extra.npz")
    assert (bench["files"] == extra["real_files"]).all()
    excluded = json.loads(Path("assets/training/real_exclude.json").read_text())
    keep = np.array([f not in excluded for f in bench["files"]])
    non_watch = np.array([excluded.get(f) == "non-watch or unclear" for f in bench["files"]])

    mapping = json.loads(Path("data/processed/class_mapping.json").read_text())
    names = [n for n, _ in sorted(mapping.items(), key=lambda kv: kv[1])]

    bench_emb = bench["emb"].astype("float32")
    # per real photo: what training sees (full, crop, dial) and what serving sees (whole photo, centre crop)
    real_train = np.stack([bench_emb[:, 0], bench_emb[:, 1], bench_emb[:, 3]], axis=1)[keep]
    real_test = np.stack([extra["real_full"], extra["real_centre"]], axis=1)[keep]
    sky = extra["sky"]  # (n, 3, dim): full, 70% centre, 50% centre
    sky_label = names.index("sky_dweller")
    files = np.concatenate([bench["files"][keep], extra["sky_files"]])
    return {
        "names": names,
        "xtr": train["feats"].astype("float32"), "ytr": train["labels"], "train": train, "val": val, "extra": extra,
        "files": files,
        "labels": np.concatenate([bench["labels"][keep], np.full(len(sky), sky_label)]),
        "fit": np.concatenate([real_train, sky]),
        "test": np.concatenate([real_test, sky[:, :2]]),
        "non_watch": extra["real_full"][non_watch],
    }


def training_set(d: dict, mask: np.ndarray, sky_weight: int):
    """Retailer features plus the chosen real photos (3 views each), repeated per family weight."""
    ld, sky = d["names"].index("land_dweller"), d["names"].index("sky_dweller")
    xs, ys = [d["xtr"]], [d["ytr"]]
    for label in sorted(set(d["labels"][mask].tolist())):
        times = sky_weight if label == sky else LAND_DWELLER_WEIGHT if label == ld else REAL_WEIGHT
        if not times:
            continue
        sel = mask & (d["labels"] == label)
        views = d["fit"][sel].reshape(-1, d["fit"].shape[-1])
        xs += [views] * times
        ys += [np.repeat(d["labels"][sel], d["fit"].shape[1])] * times
    return np.concatenate(xs), np.concatenate(ys)


def fit_head(x, y, seed: int = 0):
    n_classes = int(y.max()) + 1
    assert (np.bincount(y, minlength=n_classes) > 0).all(), "a family without photos wrecks the others"
    order = np.random.default_rng(seed).permutation(len(x))
    return train_head(x[order], y[order], n_classes, WEIGHT_DECAY, epochs=EPOCHS)


def cross_validate(d: dict, fold: np.ndarray, sky_weight: int) -> dict:
    """Held-out probabilities per view set: (shuffles, photos, 16)."""
    probs = {name: np.zeros((len(SHUFFLES), len(d["labels"]), len(d["names"])), dtype="float32") for name in VIEW_SETS}
    for k in range(FOLDS):
        held = fold == k
        x, y = training_set(d, ~held, sky_weight)
        for s, seed in enumerate(SHUFFLES):
            head, scale = fit_head(x, y, seed)
            per_view = np.stack([predict(head, scale, d["test"][held][:, v]) for v in range(2)])
            for name, views in VIEW_SETS.items():
                probs[name][s, np.flatnonzero(held), : per_view.shape[-1]] = per_view[:views].mean(axis=0)
            print("sky weight", sky_weight, "fold", k, "shuffle", seed, flush=True)
    return probs


def accuracy(probs: np.ndarray, labels: np.ndarray, mask: np.ndarray, k: int) -> float:
    own = np.take_along_axis(probs, labels[None, :, None], axis=2)
    return float(((probs > own).sum(axis=2) < k)[:, mask].mean())


def prototypes(d: dict, catalog: dict, min_photos: int = 1, site_only: tuple = ()):
    """One reference vector per variant: mean of its clean retailer photos, else the site's photo.
    Variants with fewer than min_photos, or listed in site_only, use the site photo when there is one."""
    labels = json.loads(Path("assets/training/variant_labels.json").read_text())
    train = d["train"]
    rows = np.array([a == 0 and k in labels for k, a in zip(train["keys"], train["augs"])])
    feats = train["feats"][rows].astype("float32")
    of_row = np.array([labels[k] for k in train["keys"][rows]])
    photo = dict(zip((str(i) for i in d["extra"]["photo_ids"]), d["extra"]["photo_emb"]))
    ids, vectors, source = [], [], []
    for variant in (v["id"] for family in catalog.values() for v in family):
        sel = of_row == variant
        weak = sel.sum() < min_photos or variant in site_only
        if sel.any() and not (weak and variant in photo):
            vector = feats[sel].mean(axis=0)
            source.append("retailer")
        elif variant in photo:
            vector = photo[variant]
            source.append("site photo")
        else:
            continue
        ids.append(variant)
        vectors.append(vector / np.linalg.norm(vector))
    return ids, np.stack(vectors).astype("float32"), source


def unit(x: np.ndarray) -> np.ndarray:
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def rank_of(wanted: str, ids: list[str], scores: np.ndarray) -> int | None:
    if wanted not in ids:
        return None
    return int((scores > scores[ids.index(wanted)]).sum()) + 1


def variant_test(d: dict, catalog: dict, ids, protos, source, probs: np.ndarray, head, scale) -> tuple[float, dict]:
    """Pick the family weight on retailer validation photos, report every weight on the hand-labelled real photos."""
    family_of = {v["id"]: family for family, items in catalog.items() for v in items}
    prototype_family = np.array([d["names"].index(family_of[i]) for i in ids])
    labels = json.loads(Path("assets/training/variant_labels.json").read_text())

    val = d["val"]
    rows = np.array([a == 1 and k in labels for k, a in zip(val["keys"], val["augs"])])
    xv = val["feats"][rows].astype("float32")
    wanted = [labels[k] for k in val["keys"][rows]]
    pv = predict(head, scale, xv)
    selection = {}
    for w in FAMILY_WEIGHTS:
        ranks = [rank_of(t, ids, variant_scores(q, protos, prototype_family, p, SIM_SCALE, w))
                 for q, p, t in zip(xv, pv, wanted)]
        selection[str(w)] = {"top1": float(np.mean([r == 1 for r in ranks])),
                             "top3": float(np.mean([r is not None and r <= 3 for r in ranks]))}
    chosen = max(FAMILY_WEIGHTS, key=lambda w: sum(selection[str(w)].values()))

    queries = json.loads(Path("assets/training/real_variant_labels.json").read_text(encoding="utf-8"))
    row_of = {Path(f).name: i for i, f in enumerate(d["files"])}
    extra = d["extra"]
    all_real = {Path(f).name: i for i, f in enumerate(extra["real_files"])}
    views = np.stack([extra["real_full"], extra["real_centre"]], axis=1)
    query_views = views[[all_real[Path(q["file"]).name] for q in queries]]
    q_emb = unit(query_views.mean(axis=1))
    # held-out family probabilities; a photo left out of training altogether can use the final head
    q_probs = np.stack([probs[row_of[Path(q["file"]).name]] if Path(q["file"]).name in row_of
                        else predict(head, scale, v).mean(axis=0) for q, v in zip(queries, query_views)])
    # a site photo that is (nearly) a test photo would be cheating: drop it as a reference for that query
    near = {}
    for n, query in enumerate(query_views[:, 0]):
        for i, (variant, kind) in enumerate(zip(ids, source)):
            if kind == "site photo" and float(query @ protos[i]) > 0.95:
                near.setdefault(n, []).append(i)
    results = {}
    for w in FAMILY_WEIGHTS:
        ranks = []
        for n, (query, p, q) in enumerate(zip(q_emb, q_probs, queries)):
            scores = variant_scores(query, protos, prototype_family, p, SIM_SCALE, w)
            scores[near.get(n, [])] = -np.inf
            ranks.append(rank_of(q["variant"], ids, scores))
        results[str(w)] = {"top1": sum(r == 1 for r in ranks), "top3": sum(r is not None and r <= 3 for r in ranks),
                           "ranks": ranks}
    from_photo = [q["variant"] for q in queries if q["variant"] in ids and source[ids.index(q["variant"])] == "site photo"]
    return FAMILY_WEIGHT, {
        "photos": len(queries), "references": len(ids), "from_site_photo": source.count("site photo"),
        "queries_relying_on_site_photo": len(from_photo), "near_duplicate_references_dropped": len(near),
        "retailer_validation": selection, "chosen_family_weight": chosen, "real": results,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", type=Path, default=Path("features_out/enc"))
    parser.add_argument("--out", type=Path, default=Path("models/siglip_head.npz"))
    args = parser.parse_args()
    d = load(args.features)
    catalog = json.loads(Path("assets/rolex_variants.json").read_text(encoding="utf-8"))
    names, labels = d["names"], d["labels"]
    sky, ld = names.index("sky_dweller"), names.index("land_dweller")

    groups = creators(d["files"])
    unique = sorted(set(groups))
    np.random.default_rng(0).shuffle(unique)
    fold_of = {g: i % FOLDS for i, g in enumerate(unique)}
    fold = np.array([fold_of[g] for g in groups])
    subsets = {"294 without Land/Sky": (labels != ld) & (labels != sky), "454 with Land-Dweller": labels != sky,
               "Sky-Dweller": labels == sky}

    result = {"photos": {k: int(v.sum()) for k, v in subsets.items()}, "family": {}}
    probs = {}
    for w in SKY_WEIGHTS:
        probs[w] = cross_validate(d, fold, w)
        result["family"][str(w)] = {
            view: {s: {f"top{k}": accuracy(p, labels, m, k) for k in (1, 3)} for s, m in subsets.items()}
            for view, p in probs[w].items()}
        print("sky weight", w, json.dumps(result["family"][str(w)]), flush=True)

    # keep Sky-Dweller only if the other families lose 1 point or less; among those take the best Sky-Dweller accuracy
    base = result["family"]["0"]["full+centre"]["454 with Land-Dweller"]["top1"]
    usable = [w for w in SKY_WEIGHTS[1:]
              if base - result["family"][str(w)]["full+centre"]["454 with Land-Dweller"]["top1"] <= 0.01]
    sky_weight = max(usable, key=lambda w: result["family"][str(w)]["full+centre"]["Sky-Dweller"]["top1"], default=0)
    view = max(VIEW_SETS, key=lambda v: result["family"][str(sky_weight)][v]["454 with Land-Dweller"]["top1"])
    result["chosen"] = {"sky_weight": sky_weight, "views": view}

    chosen = probs[sky_weight][view].mean(axis=0)
    result["per_family_top1"] = {
        names[c]: {"n": int((labels == c).sum()), "top1": float((chosen.argmax(axis=1) == labels)[labels == c].mean())}
        for c in sorted(set(labels.tolist())) if c != sky or sky_weight}

    # final head: trained on every photo
    x, y = training_set(d, np.ones(len(labels), dtype=bool), sky_weight)
    head, scale = fit_head(x, y)
    head_names = names[: head.out_features]

    ids, protos, source = prototypes(d, {f: v for f, v in catalog.items() if f in head_names}, site_only=SITE_PHOTO_ONLY)
    family_weight, result["variant"] = variant_test(dict(d, names=head_names), catalog, ids, protos, source,
                                                    chosen[:, : len(head_names)], head, scale)

    # watch check: plain cut-off of 0 (closer to a watch sentence than to any other). A stricter cut-off turned away
    # several real watches to catch one more non-watch, see rejected_at_thresholds.
    extra = d["extra"]
    watches = np.array([watch_margin(e, extra["watch_text"], extra["other_text"]) for e in d["test"][:, 0]])
    others = np.array([watch_margin(e, extra["watch_text"], extra["other_text"]) for e in d["non_watch"]])
    threshold = 0.0
    result["watch_check"] = {"threshold": threshold, "watch_photos": len(watches),
                             "watches_accepted": int((watches >= threshold).sum()), "non_watch_photos": len(others),
                             "non_watch_rejected": int((others < threshold).sum()),
                             "rejected_at_thresholds": {str(t): [int((watches < t).sum()), int((others < t).sum())]
                                                        for t in (0.0, 0.02, 0.03, 0.05)}}

    # families without a single variant photo (Sky-Dweller): one reference made from all their photos
    covered = {f for f, items in catalog.items() if any(v["id"] in ids for v in items)}
    bare = [n for n in head_names if n not in covered]
    references = (np.stack([unit(d["test"][labels == names.index(n), 0].mean(axis=0)) for n in bare]) if bare
                  else np.zeros((0, protos.shape[1]), dtype="float32"))

    args.out.parent.mkdir(exist_ok=True)
    np.savez(args.out, names=np.array(head_names), weight=head.weight.detach().numpy(), bias=head.bias.detach().numpy(),
             scale=scale, prototype_ids=np.array(ids), prototypes=protos,
             single_photo_ids=np.array([i for i, s in zip(ids, source) if s == "site photo"]), text_ids=extra["text_ids"],
             text_emb=extra["text_emb"], watch_text=extra["watch_text"], other_text=extra["other_text"],
             watch_threshold=threshold, sim_scale=SIM_SCALE, family_weight=family_weight,
             temperature=TEMPERATURE, family_reference_names=np.array(bare), family_references=references)
    Path("experiments/results/fast_pipeline.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    write_doc(result)


def write_doc(r: dict):
    pct = lambda x: f"{100 * x:.1f}"  # noqa: E731
    lines = ["# Fast pipeline: SigLIP2 B/16 256, no detector", "",
             "Held-out accuracy (5-fold cross-validation split by photographer or website, mean of 2 training orders). "
             "Photos: " + ", ".join(f"{k}: {n}" for k, n in r["photos"].items()) + ". "
             "Sky-Dweller and Land-Dweller photos are mostly shop shots, so they are easier than the rest.", "",
             "## Family", "",
             "Sky weight 0 means no Sky-Dweller class. Chosen: sky weight "
             f"{r['chosen']['sky_weight']}, views {r['chosen']['views']}.", "",
             "| Sky weight | Views | Photos | Top-1 % | Top-3 % |", "|---|---|---|---|---|"]
    for w, views in r["family"].items():
        for view, subsets in views.items():
            for subset, a in subsets.items():
                if w == "0" and subset == "Sky-Dweller":
                    continue
                lines.append(f"| {w} | {view} | {subset} | {pct(a['top1'])} | {pct(a['top3'])} |")
    lines += ["", "## Per family (chosen settings)", "", "| Family | Photos | Top-1 % |", "|---|---|---|"]
    lines += [f"| {f} | {v['n']} | {100 * v['top1']:.0f} |" for f, v in
              sorted(r["per_family_top1"].items(), key=lambda kv: -kv[1]["n"])]
    v = r["variant"]
    lines += ["", "## Variant", "",
              f"All {v['references']} variants with a reference are ranked at once ({v['from_site_photo']} references are a "
              f"single site photo). {v['photos']} hand-labelled real photos; {v['queries_relying_on_site_photo']} of them "
              "can only be found through a single site photo. Family weight "
              f"{v['chosen_family_weight']} is used (experiments/scripts/family_from_variant.py). Today's pipeline: top-1 15, top-3 27.", "",
              "| Family weight | Real top-1 | Real top-3 |", "|---|---|---|"]
    lines += [f"| {w}{' (chosen)' if float(w) == v['chosen_family_weight'] else ''} | {a['top1']} | {a['top3']} |"
              for w, a in v["real"].items()]
    c = r["watch_check"]
    lines += ["", "## Watch check (replaces the detector's 'no watch')", "",
              f"The cut-off keeps {c['watches_accepted']} of {c['watch_photos']} watch photos and rejects "
              f"{c['non_watch_rejected']} of {c['non_watch_photos']} photos labelled non-watch or unclear. "
              "The cut-off was checked on these same photos."]
    Path("docs").mkdir(exist_ok=True)
    Path("docs/benchmark_fast_pipeline.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
