"""
Compare image encoders on identical images (features made by experiments/modal/modal_encoders.py).

    export MSYS_NO_PATHCONV=1   # Git Bash. Get files one by one: a folder download can end up as one file.
    mkdir -p features_out/enc
    for m in clip-b16 ...; do for s in train val test real; do
        modal volume get rolex-training-data /enc/features/${m}_$s.npz features_out/enc/${m}_$s.npz; done; done
    python experiments/scripts/encoder_test.py --model clip-b16     # one per encoder, can run in parallel
    python experiments/scripts/encoder_test.py --report

--model trains the family heads and saves probabilities to features_out/enc/<model>_cv.npz.
--report also trains one retailer-only head per encoder (a few minutes), then writes experiments/results/encoder_test.json and docs/benchmark_encoders.md. It also reads the job reports in
features_out/enc/ (bench.json from the CPU benchmark, cost.json and licences.json).
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.training.clip_head import creator_groups, predict, train_head, with_real  # noqa: E402
from src.training.names import load_family_names

TAGS = ["clip-b16", "siglip2-b16-256", "siglip2-b16-384", "dinov2-base", "marqo-ecom-b", "siglip2-so400m-384"]
BASE = "clip-b16"
VIEW_SETS = {"full": (0,), "crop": (1,), "dial": (3,), "mean3": (0, 1, 3)}
REAL_WEIGHT, LAND_DWELLER_WEIGHT = 10, 4  # live head settings
WEIGHT_DECAYS = (0.01, 0.1)
SHUFFLES = (0, 1, 2)
FOLDS, EPOCHS = 5, 60
GATE = {"all": 0.793, "without_ld": 0.690}


def class_names(top_label: int) -> list[str]:
    names = load_family_names(ROOT / "data/processed")
    return names[: top_label + 1]  # classes with data only: an empty class costs about 20 points


def real_photos(features: Path, tag: str):
    data = np.load(features / f"{tag}_real.npz")
    excluded = set(json.loads((ROOT / "experiments/results/real_exclude.json").read_text()))
    keep = np.array([f not in excluded for f in data["files"]])
    return data["files"][keep], data["labels"][keep], data["emb"][keep].astype("float32")


def retailer_head(x: np.ndarray, y: np.ndarray, weight_decay: float):
    """Head on retailer photos only. Land-Dweller has none, and it is the last class: an empty class must be left out."""
    n_classes = int(y.max()) + 1
    assert (np.bincount(y, minlength=n_classes) > 0).all()
    return train_head(x, y, n_classes, weight_decay, epochs=EPOCHS)


def select_weight_decay(tag: str, features: Path):
    """Weight decay from the retailer validation split only; also the retailer test accuracy of that head."""
    train, val, test = (np.load(features / f"{tag}_{s}.npz") for s in ("train", "val", "test"))
    xtr, ytr = train["feats"].astype("float32"), train["labels"]
    selection, best = {}, None
    xv = val["feats"].astype("float32")
    for wd in WEIGHT_DECAYS:
        head, scale = retailer_head(xtr, ytr, wd)
        right = predict(head, scale, xv).argmax(axis=1) == val["labels"]
        selection[str(wd)] = {"val_clean": float(right[val["augs"] == 0].mean()), "val_aug": float(right[val["augs"] == 1].mean())}
        score = sum(selection[str(wd)].values())
        if best is None or score > best[0]:
            best = (score, wd, head, scale)
    _, wd, head, scale = best
    right = predict(head, scale, test["feats"].astype("float32")).argmax(axis=1) == test["labels"]
    retailer = {"test_clean": float(right[test["augs"] == 0].mean()), "test_aug": float(right[test["augs"] == 1].mean())}
    print(tag, "wd", wd, selection, retailer, flush=True)
    return wd, selection, retailer


def run_model(tag: str, features: Path):
    os.chdir(ROOT)  # creator_groups reads the collector manifests relative to the repo
    train = np.load(features / f"{tag}_train.npz")
    xtr, ytr = train["feats"].astype("float32"), train["labels"]
    files, labels, emb = real_photos(features, tag)
    names = class_names(int(max(ytr.max(), labels.max())))
    n_classes, ld = len(names), names.index("land_dweller")
    assert (np.bincount(np.concatenate([ytr, labels]), minlength=n_classes) > 0).all()

    wd, selection, retailer = select_weight_decay(tag, features)
    groups = creator_groups(files)
    unique = sorted(set(groups))
    np.random.default_rng(0).shuffle(unique)
    fold_of = {g: i % FOLDS for i, g in enumerate(unique)}
    fold = np.array([fold_of[g] for g in groups])
    probs = np.zeros((len(SHUFFLES), len(VIEW_SETS), len(labels), n_classes), dtype="float32")
    for k in range(FOLDS):
        mask, held = fold != k, fold == k
        x, y = with_real(xtr, ytr, emb[mask], labels[mask], REAL_WEIGHT, {ld: LAND_DWELLER_WEIGHT})
        for s, seed in enumerate(SHUFFLES):
            order = np.random.default_rng(seed).permutation(len(x))
            head, scale = train_head(x[order], y[order], n_classes, wd, epochs=EPOCHS)
            for v, views in enumerate(VIEW_SETS.values()):
                probs[s, v, held] = np.mean([predict(head, scale, emb[held][:, i]) for i in views], axis=0)
            print(tag, "fold", k, "shuffle", seed, flush=True)
    np.savez(features / f"{tag}_cv.npz", probs=probs, labels=labels, files=files, names=np.array(names),
             info=np.array(json.dumps({"weight_decay": wd, "selection": selection, "retailer": retailer,
                                       "photos": len(labels), "creators": len(unique)})))


def exact_mcnemar(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2**n)


def hits(probs: np.ndarray, labels: np.ndarray, k: int) -> np.ndarray:
    """probs (shuffles, photos, classes) -> bool (shuffles, photos): label among the k best."""
    own = np.take_along_axis(probs, labels[None, :, None], axis=2)
    return (probs > own).sum(axis=2) < k


def variant_ranking(tag: str, features: Path) -> dict:
    """Rank every variant at once (no family step) for the hand-labelled real photos."""
    train = np.load(features / f"{tag}_train.npz")
    labels = json.loads((ROOT / "experiments/results/variant_labels.json").read_text())
    rows = np.array([a == 0 and k in labels for k, a in zip(train["keys"], train["augs"])])
    gallery = train["feats"][rows].astype("float32")
    gallery /= np.linalg.norm(gallery, axis=1, keepdims=True)
    of_row = np.array([labels[k] for k in train["keys"][rows]])
    variants = np.array(sorted(set(of_row)))
    index = np.searchsorted(variants, of_row)
    prototypes = np.stack([gallery[index == i].mean(axis=0) for i in range(len(variants))])
    prototypes /= np.linalg.norm(prototypes, axis=1, keepdims=True)

    real = np.load(features / f"{tag}_real.npz")
    by_name = {Path(f).name: i for i, f in enumerate(real["files"])}
    queries = json.loads((ROOT / "experiments/results/real_variant_labels.json").read_text(encoding="utf-8"))
    emb = real["emb"][[by_name[Path(q["file"]).name] for q in queries]].astype("float32")
    wanted = [q["variant"] for q in queries]
    in_gallery = [w in set(variants) for w in wanted]
    out = {"missing_from_gallery": {w: wanted.count(w) for w in sorted(set(wanted) - set(variants))},
           "photos": len(queries), "variant_in_gallery": int(sum(in_gallery)), "gallery_images": int(rows.sum()),
           "variants": len(variants), "results": {}}
    for view, q in (("dial", emb[:, 3]), ("mean3", emb[:, [0, 1, 3]].mean(axis=1))):
        q = q / np.linalg.norm(q, axis=1, keepdims=True)
        ranked = {"prototype": [], "knn10": []}
        for vector in q:
            ranked["prototype"].append(variants[np.argsort(-(prototypes @ vector), kind="stable")])
            sims = gallery @ vector
            votes = np.zeros(len(variants))
            nearest = np.argsort(-sims)[:10]
            np.add.at(votes, index[nearest], sims[nearest])
            closest = np.full(len(variants), -np.inf)
            np.maximum.at(closest, index, sims)
            ranked["knn10"].append(variants[np.lexsort((-closest, -votes))])  # votes first, then closest image
        for method, order in ranked.items():
            rank = [int(np.where(o == w)[0][0]) + 1 if w in o else None for o, w in zip(order, wanted)]
            out["results"][f"{method}/{view}"] = {"top1": sum(r == 1 for r in rank),
                                                  "top3": sum(r is not None and r <= 3 for r in rank), "ranks": rank}
    return out


def no_real_photos(tag: str, features: Path, wd: float) -> dict:
    """Check that does not depend on the CV folds: head trained on retailer photos only, tested on the real photos.
    Land-Dweller has no retailer photos, so only the other families can be tested."""
    train = np.load(features / f"{tag}_train.npz")
    _, labels, emb = real_photos(features, tag)
    head, scale = retailer_head(train["feats"].astype("float32"), train["labels"], wd)
    keep = labels < head.out_features
    out = {"photos": int(keep.sum())}
    for view, i in (("full", 0), ("dial", 3)):
        out[view] = float((predict(head, scale, emb[keep][:, i]).argmax(axis=1) == labels[keep]).mean())
    return out


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def report(features: Path):
    tags = [t for t in TAGS if (features / f"{t}_cv.npz").exists()]
    assert BASE in tags
    result, majority = {"models": {}}, {}
    base_files = None
    for tag in tags:
        data = np.load(features / f"{tag}_cv.npz")
        probs, labels, names = data["probs"], data["labels"], [str(n) for n in data["names"]]
        info = json.loads(str(data["info"]))
        if base_files is None:
            base_files = data["files"]
        assert (data["files"] == base_files).all()
        subsets = {"all": np.ones(len(labels), dtype=bool), "without_ld": labels != names.index("land_dweller")}
        entry = {"weight_decay": info["weight_decay"], "selection": info["selection"], "retailer": info["retailer"],
                 "no_real_photos_in_training": no_real_photos(tag, features, info["weight_decay"]),
                 "cv": {}, "paired_vs_clip": {}, "per_family_dial_294": {}, "variant": variant_ranking(tag, features)}
        for v, view in enumerate(VIEW_SETS):
            top1, top3 = hits(probs[:, v], labels, 1), hits(probs[:, v], labels, 3)
            majority[tag, view] = top1.sum(axis=0) >= 2  # right in at least 2 of 3 shuffles, used for McNemar
            for subset, mask in subsets.items():
                entry["cv"][f"{subset}/{view}"] = {
                    "photos": int(mask.sum()), "top1": float(top1[:, mask].mean()), "top3": float(top3[:, mask].mean()),
                    "top1_per_shuffle": [round(float(x), 4) for x in top1[:, mask].mean(axis=1)]}
            if view == "dial":
                mask = subsets["without_ld"]
                for c in sorted(set(labels[mask].tolist())):
                    sel = labels == c
                    entry["per_family_dial_294"][names[c]] = {"n": int(sel.sum()), "top1": float(top1[:, sel].mean())}
        result["photos"], result["creators"] = info["photos"], info["creators"]
        result["models"][tag] = entry
        for view in ("dial", "mean3"):
            for subset, mask in subsets.items():
                if tag == BASE:
                    continue
                a, b_ = majority[BASE, view][mask], majority[tag, view][mask]
                b, c = int((a & ~b_).sum()), int((~a & b_).sum())
                entry["paired_vs_clip"][f"{subset}/{view}"] = {"only_clip_right": b, "only_model_right": c,
                                                              "p": float(f"{exact_mcnemar(b, c):.3g}")}

    clip = result["models"][BASE]["cv"]
    result["sanity_gate"] = {s: {"expected": GATE[s], "got": clip[f"{s}/dial"]["top1"],
                                 "pass": abs(clip[f"{s}/dial"]["top1"] - GATE[s]) <= 0.015} for s in GATE}
    bench = {b["tag"]: b for b in read_json(features / "bench.json") or []}
    for tag, entry in result["models"].items():
        entry["cpu"] = bench.get(tag)
        if tag == BASE:
            continue
        gains = {f"{view}/{k}": round(100 * (entry["cv"][f"without_ld/{view}"][k] - clip[f"without_ld/{view}"][k]), 2)
                 for view in ("dial", "mean3") for k in ("top1", "top3")}
        cpu = entry["cpu"]
        seconds = min(cpu["torch_ms_3"], cpu.get("onnx_ms_3", math.inf)) / 1000 if cpu else None
        entry["decision"] = {"gain_points_294": gains, "accuracy_pass": max(gains.values()) >= 5,
                             "cpu_3_views_s": seconds, "cpu_pass": seconds is not None and seconds <= 2}
        entry["decision"]["pass"] = entry["decision"]["accuracy_pass"] and entry["decision"]["cpu_pass"]
    result["licences"] = read_json(features / "licences.json")
    result["cost"] = read_json(features / "cost.json")
    (ROOT / "experiments/results/encoder_test.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    write_doc(result)
    print((ROOT / "docs/benchmark_encoders.md").read_text(encoding="utf-8"))


def table(header: list[str], rows: list[list]) -> list[str]:
    return ["", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + [
        "| " + " | ".join(str(c) for c in row) + " |" for row in rows]


def write_doc(r: dict):
    models = r["models"]
    pct = lambda x: f"{100 * x:.1f}"  # noqa: E731
    L = ["# Image encoder test: what could replace CLIP B/16?", "",
         f"{r['photos']} real photos from {r['creators']} creators (294 without Land-Dweller). Every model saw the same "
         "rendered images. Family head with the live settings (real photos x10, Land-Dweller x4), creator-grouped 5-fold CV, "
         f"mean of {len(SHUFFLES)} training-row orders. Weight decay picked on the retailer validation set only.", "",
         "Caution: picking the best of several models on the same photos makes the winner look better than it is. "
         "Row order alone moves accuracy by about 1 point. These models were pretrained on web images; whether any test "
         "photo was among them cannot be checked."]
    gate = r["sanity_gate"]
    L += ["", "Sanity check (CLIP, dial view): " + ", ".join(
        f"{'454' if s == 'all' else '294'} photos {pct(g['got'])}% (expected {pct(g['expected'])}%, {'ok' if g['pass'] else 'NOT ok'})"
        for s, g in gate.items()) + "."]
    for subset, label in (("without_ld", "294 photos without Land-Dweller"), ("all", "all 454 photos")):
        for k, title in (("top1", "top-1"), ("top3", "top-3")):
            L += ["", f"## Family {title}, {label} (%)"]
            L += table(["Model", "full photo", "crop", "dial", "mean of 3"],
                       [[t] + [pct(m["cv"][f"{subset}/{v}"][k]) for v in VIEW_SETS] for t, m in models.items()])
    L += ["", "full photo = no detector needed. dial = what the site uses today. mean of 3 = average of full, crop, dial."]
    L += ["", "## Is the detector needed?", "",
          "Full photo minus dial view, 294 photos, in points. Close to zero or positive means the detector adds nothing."]
    L += table(["Model", "top-1", "top-3"], [[t] + [f"{100 * (m['cv']['without_ld/full'][k] - m['cv']['without_ld/dial'][k]):+.1f}"
                                                   for k in ("top1", "top3")] for t, m in models.items()])
    detector = read_json(ROOT / "experiments/results/detector_swap.json")
    if detector and "cpu_latency" in detector:
        L += ["", f"For scale: Grounding DINO took {detector['cpu_latency']['gdino_cpu_ms_median'] / 1000:.1f} s per photo on CPU "
              f"(docs/benchmark_detector_swap.md, a different machine, {detector['cpu_latency']['cpu_threads']} threads)."]
    L += ["", "## Retailer test set and settings"]
    L += table(["Model", "weight decay", "clean top-1 %", "augmented top-1 %"],
               [[t, m["weight_decay"], pct(m["retailer"]["test_clean"]), pct(m["retailer"]["test_aug"])] for t, m in models.items()])
    L += ["", "Retailer numbers come from a head trained on retailer photos only (no real photos)."]
    L += ["", "## Same photos, head trained on retailer photos only (top-1 %)", "",
          f"Extra check: no real photo is used in training, so the cross-validation folds cannot matter here. "
          f"{models[BASE]['no_real_photos_in_training']['photos']} photos (Land-Dweller has no retailer photos)."]
    L += table(["Model", "full photo", "dial"],
               [[t] + [pct(m["no_real_photos_in_training"][v]) for v in ("full", "dial")] for t, m in models.items()])
    L += ["", "## Paired test against CLIP (McNemar)", "",
          "A photo counts as right if it is right in at least 2 of the 3 runs."]
    rows = []
    for t, m in models.items():
        for key, p in m["paired_vs_clip"].items():
            subset, view = key.split("/")
            rows.append([t, "454" if subset == "all" else "294", view, p["only_model_right"], p["only_clip_right"], "< 0.0001" if p["p"] < 1e-4 else f"{p['p']:.4f}"])
    L += table(["Model", "photos", "view", "only model right", "only CLIP right", "p"], rows)
    L += ["", "## Per family, dial view, 294 photos (top-1 %)"]
    families = models[BASE]["per_family_dial_294"]
    L += table(["Family", "n"] + list(models),
               [[f, v["n"]] + [f"{100 * m['per_family_dial_294'][f]['top1']:.0f}" for m in models.values()]
                for f, v in sorted(families.items(), key=lambda kv: -kv[1]["n"])])
    v0 = models[BASE]["variant"]
    L += ["", "## Variant ranking without a family step", "",
          f"All {v0['variants']} variants ranked at once. Gallery: {v0['gallery_images']} retailer training images. "
          f"{v0['variant_in_gallery']} of the {v0['photos']} photos have their variant in the gallery at all, so that is the ceiling. "
          f"Today's cascade: top-1 15/{v0['photos']}, top-3 27/{v0['photos']}. "
          "prototype = mean image per variant. kNN = 10 nearest images vote, weighted by similarity.", "",
          "Not in the gallery: " + ", ".join(f"{k} ({n} photo{'s' if n > 1 else ''})" for k, n in v0["missing_from_gallery"].items()) +
          ". A real replacement would need reference photos for these. 31 photos is a small set: one photo is 3 points."]
    keys = list(v0["results"])
    L += table(["Model"] + [f"{k.replace('knn10', 'kNN')} top-1 / top-3" for k in keys],
               [[t] + [f"{m['variant']['results'][k]['top1']} / {m['variant']['results'][k]['top3']}" for k in keys]
                for t, m in models.items()])
    if any(m["cpu"] for m in models.values()):
        L += ["", "## CPU speed (Modal container, 4 cores, no GPU)"]
        rows = []
        for t, m in models.items():
            c = m["cpu"]
            if c:
                rows.append([t, c["input"], c["params_m"], round(c["weights_mb"]), f"{c['load_first_s']} / {c['load_repeat_s']}",
                             round(c["torch_ms_1"]), round(c["torch_ms_3"]),
                             round(c["onnx_ms_1"]) if "onnx_ms_1" in c else "-",
                             round(c["onnx_ms_3"]) if "onnx_ms_3" in c else "-"])
        L += table(["Model", "input px", "params M", "weights MB", "load s (first / repeat)", "torch ms, 1 image",
                    "torch ms, 3 views", "ONNX ms, 1 image", "ONNX ms, 3 views"], rows)
        L += ["", "Image tower only, float32. Medians of 10 runs after warm-up. Load times are for torch and exclude library imports. "
              "The weights file had just been written, so it was still in the file cache: real cold start adds the disk read. "
              "Detector time is not included."]
        errors = {t: m["cpu"]["onnx_error"] for t, m in models.items() if m["cpu"] and "onnx_error" in m["cpu"]}
        if errors:
            L += ["", "ONNX export failed for: " + "; ".join(f"{t} ({e})" for t, e in errors.items()) + "."]
    L += ["", "## Decision rule", "",
          "Replace CLIP only if top-1 or top-3 rises 5+ points on the 294 photos (dial view or mean of 3, each against "
          "CLIP on the same view) and 3 views take 2 s of CPU or less."]
    rows = []
    for t, m in models.items():
        if "decision" in m:
            d = m["decision"]
            g = d["gain_points_294"]
            rows.append([t, f"{g['dial/top1']:+.1f} / {g['dial/top3']:+.1f}", f"{g['mean3/top1']:+.1f} / {g['mean3/top3']:+.1f}",
                         "-" if d["cpu_3_views_s"] is None else f"{d['cpu_3_views_s']:.2f}", "PASS" if d["pass"] else "fail"])
    L += table(["Model", "dial gain top-1 / top-3", "mean-of-3 gain top-1 / top-3", "3 views, s", "result"], rows)
    if r["licences"]:
        L += ["", "## Licences (from the Hugging Face model cards)"]
        L += table(["Model", "repo", "licence"],
                   [[t, v["repo"], v["licence"] or "not stated on the model card (OpenAI's CLIP code repository is MIT)"] for t, v in r["licences"].items() if t in models])
    (ROOT / "docs/benchmark_encoders.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", type=Path, default=ROOT / "features_out/enc")
    parser.add_argument("--model", choices=TAGS)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--threads", type=int, default=0)
    args = parser.parse_args()
    if args.threads:
        torch.set_num_threads(args.threads)
    if args.model:
        run_model(args.model, args.features.resolve())
    if args.report:
        report(args.features.resolve())


if __name__ == "__main__":
    main()
