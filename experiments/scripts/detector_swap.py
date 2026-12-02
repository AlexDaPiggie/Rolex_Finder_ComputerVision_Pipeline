"""
Compare Grounding DINO (GDINO) and a small YOLO detector on real photos, end to end.

    modal volume get rolex-training-data /features/real_gdino.npz features_out/
    modal volume get rolex-training-data /features/real_yolo.npz features_out/
    modal volume get rolex-training-data /detector/watch_yolo11n.onnx features_out/
    python experiments/scripts/detector_swap.py

Writes experiments/results/detector_swap.json and docs/benchmark_detector_swap.md.
"""
import argparse
import json
import math
import statistics
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.training.clip_head import creator_groups, predict, train_head, with_real, wilson  # noqa: E402
from src.training.names import load_family_names

VIEW_SETS = {"dial": (3,), "crop": (1,), "avg(full,crop,dial)": (0, 1, 3)}
# Same head settings as the live model: real photos x10, Land-Dweller photos x4 (experiments/scripts/ld_weight.py).
# Other settings are not comparable: x10 for Land-Dweller pulls the other families from about 70% to about 50%.
REAL_WEIGHT, LAND_DWELLER_WEIGHT = 10, 4


def cv_probs(xtr, ytr, emb, labels, groups, names, weight, folds=5, epochs=60, class_weight=None):
    """Creator-grouped CV like clip_head.grouped_cv, but returns correctness for several test views."""
    unique = sorted(set(groups))
    np.random.default_rng(0).shuffle(unique)
    fold_of = {g: i % folds for i, g in enumerate(unique)}
    fold = np.array([fold_of[g] for g in groups])
    correct = {k: np.zeros(len(labels), dtype=bool) for k in VIEW_SETS}
    for k in range(folds):
        train, test = fold != k, fold == k
        x, y = (xtr, ytr) if weight == 0 else with_real(xtr, ytr, emb[train], labels[train], weight, class_weight)
        head, scale = train_head(x, y, len(names), 0.1, epochs=epochs)
        for key, views in VIEW_SETS.items():
            probs = np.mean([predict(head, scale, emb[test][:, v]) for v in views], axis=0)
            correct[key][test] = probs.argmax(axis=1) == labels[test]
    return correct


def summarize(correct, labels, names):
    low, high = wilson(int(correct.sum()), len(correct))
    return {"acc": round(float(correct.mean()), 4), "ci95": [round(low, 3), round(high, 3)],
            "per_family": {names[c]: {"n": int((labels == c).sum()), "acc": round(float(correct[labels == c].mean()), 2)}
                           for c in sorted(set(labels.tolist()))}}


def exact_mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * p)


def cpu_latency(onnx_path: Path, runs_yolo=20, runs_gdino=5):
    out = {}
    import onnxruntime as ort

    t0 = time.perf_counter()
    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    out["yolo_onnx_load_s"] = round(time.perf_counter() - t0, 3)
    name = sess.get_inputs()[0].name
    x = np.random.rand(1, 3, 640, 640).astype("float32")
    for _ in range(2):
        sess.run(None, {name: x})
    times = []
    for _ in range(runs_yolo):
        t0 = time.perf_counter()
        sess.run(None, {name: x})
        times.append((time.perf_counter() - t0) * 1000)
    out["yolo_onnx_cpu_ms_median"] = round(statistics.median(times), 1)
    out["yolo_onnx_size_mb"] = round(onnx_path.stat().st_size / 1e6, 1)

    import os

    os.environ["MODEL_DEVICE"] = "cpu"
    import torch
    from PIL import Image

    from src.detection import watch_cropper

    sample = next(iter(sorted((ROOT / "data/realworld_all").rglob("*.jpg"))), None)
    img = Image.open(sample).convert("RGB") if sample else Image.new("RGB", (1000, 1000), (128, 128, 128))
    t0 = time.perf_counter()
    watch_cropper.get_detector()
    out["gdino_load_s"] = round(time.perf_counter() - t0, 2)
    watch_cropper.detect_watch(img)  # warm up
    times = []
    for _ in range(runs_gdino):
        t0 = time.perf_counter()
        watch_cropper.detect_watch(img)
        times.append((time.perf_counter() - t0) * 1000)
    out["gdino_cpu_ms_median"] = round(statistics.median(times), 0)
    out["gdino_params_m"] = round(sum(p.numel() for p in watch_cropper.get_detector()[1].parameters()) / 1e6, 0)
    out["cpu_threads"] = torch.get_num_threads()
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", type=Path, default=ROOT / "features_out")
    parser.add_argument("--exclude", type=Path, default=ROOT / "experiments/results/real_exclude.json")
    parser.add_argument("--onnx", type=Path, default=ROOT / "features_out/watch_yolo11n.onnx")
    parser.add_argument("--train-info", type=Path, default=ROOT / "experiments/results/detector_train.json")
    parser.add_argument("--gpu-info", type=Path, default=ROOT / "experiments/results/detector_gpu.json")
    parser.add_argument("--no-latency", action="store_true")
    args = parser.parse_args()

    names = load_family_names(ROOT / "data/processed")
    tr = np.load(args.features / "train.npz")
    xtr, ytr = tr["feats"].astype("float32"), tr["labels"]
    paths = {k: np.load(args.features / f"real_{k}.npz") for k in ("gdino", "yolo")}
    # class_mapping.json may list families that have no photos yet (Sky-Dweller). An empty class gets a huge loss
    # weight in train_head and costs about 20 points, so keep only the classes that have data.
    names = names[: int(max(ytr.max(), paths["gdino"]["labels"].max())) + 1]
    print("classes", len(names))
    assert list(paths["gdino"]["files"]) == list(paths["yolo"]["files"]), "file lists differ"
    assert (paths["gdino"]["labels"] == paths["yolo"]["labels"]).all()

    excluded_reasons = json.loads(args.exclude.read_text()) if args.exclude.exists() else {}
    excluded = set(excluded_reasons)
    files = paths["gdino"]["files"]
    keep = np.array([f.replace("\\", "/") not in excluded for f in files])
    labels = paths["gdino"]["labels"][keep]
    groups = creator_groups(files[keep])
    print("photos kept", int(keep.sum()), "of", len(keep), "creators", len(set(groups)))

    result = {"photos": int(keep.sum()), "creators": len(set(groups)), "detection": {}, "cv": {}, "paired": {}, "box_agreement": {}}
    correct = {}
    ld = names.index("land_dweller")
    subsets = {"all": np.ones(len(labels), dtype=bool), "without Land-Dweller": labels != ld}
    for key, data in paths.items():
        emb = data["emb"][keep].astype("float32")
        det = data["detected"][keep]
        result["detection"][key] = {"detected": int(det.sum()), "rate": round(float(det.mean()), 4),
                                    "detected_all": int(data["detected"].sum()), "photos_all": len(data["detected"])}
        correct[key] = cv_probs(xtr, ytr, emb, labels, groups, names, REAL_WEIGHT, class_weight={ld: LAND_DWELLER_WEIGHT})
        for subset, mask in subsets.items():
            for view, c in correct[key].items():
                result["cv"][f"{key}/{subset}/{view}"] = summarize(c[mask], labels[mask], names)
                print(key, subset, view, result["cv"][f"{key}/{subset}/{view}"]["acc"], flush=True)

    for subset, mask in subsets.items():
        for view in VIEW_SETS:
            g, y = correct["gdino"][view][mask], correct["yolo"][view][mask]
            b, c = int((g & ~y).sum()), int((~g & y).sum())
            result["paired"][f"{subset}/{view}"] = {
                "photos": int(mask.sum()), "gdino_right_yolo_wrong": b, "yolo_right_gdino_wrong": c,
                "mcnemar_exact_p": round(exact_mcnemar(b, c), 4),
                "yolo_minus_gdino_points": round(100 * (float(y.mean()) - float(g.mean())), 2)}

    reasons = [excluded_reasons.get(f.replace(chr(92), "/")) for f in files]
    non_watch = np.array([x == "non-watch or unclear" for x in reasons])
    result["non_watch"] = {"photos": int(non_watch.sum()),
                           **{k: int((~d["detected"][non_watch]).sum()) for k, d in paths.items()}}

    det_g, det_y = paths["gdino"]["detected"][keep], paths["yolo"]["detected"][keep]
    iou = paths["gdino"]["iou"][keep]
    valid = ~np.isnan(iou)
    result["box_agreement"] = {
        "both_detected": int(valid.sum()), "only_gdino": int((det_g & ~det_y).sum()), "only_yolo": int((~det_g & det_y).sum()),
        "neither": int((~det_g & ~det_y).sum()),
        "median_iou": round(float(np.median(iou[valid])), 3) if valid.any() else None,
        "mean_iou": round(float(iou[valid].mean()), 3) if valid.any() else None,
        "share_iou_gt_0.5": round(float((iou[valid] > 0.5).mean()), 3) if valid.any() else None,
        "share_iou_gt_0.8": round(float((iou[valid] > 0.8).mean()), 3) if valid.any() else None}

    old_path = ROOT / "experiments/results/detector_swap.json"
    old = json.loads(old_path.read_text(encoding="utf-8")) if old_path.exists() else {}
    result.update({k: old[k] for k in ("detector_train", "detector_gpu", "cpu_latency") if k in old})
    for extra in (args.train_info, args.gpu_info):
        if extra.exists():
            result[extra.stem] = json.loads(extra.read_text())
    if not args.no_latency and args.onnx.exists():
        result["cpu_latency"] = cpu_latency(args.onnx)
        print(result["cpu_latency"])

    (ROOT / "experiments/results/detector_swap.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    write_doc(result)


def write_doc(r):
    L = ["# Detector swap: Grounding DINO vs YOLO11n", "",
         f"Question: how much end-to-end accuracy is lost if Grounding DINO (GDINO) is replaced by a small detector? "
         f"Ship rule: a drop of 1 point or less in creator-grouped CV. {r['photos']} real photos, {r['creators']} creators.", "",
         "YOLO11n was trained on boxes made by GDINO (non-test watch photos plus real-look augmented retailer photos), "
         "so it can at best copy GDINO. Real test photos were not used to train it. "
         "Ultralytics is AGPL-3.0, fine for this open-source repo.", "",
         "## Detection rate", "", "| Detector | Found a watch | Rate |", "|---|---|---|"]
    for k, v in r["detection"].items():
        L.append(f"| {k} | {v['detected']} | {v['rate']:.1%} |")
    L += ["", "Before the exclude list (non-watch images and duplicates): " + ", ".join(
        f"{k} {v['detected_all']}/{v['photos_all']}" for k, v in r["detection"].items()) + "."]
    p = r["paired"]
    main_rows = [v["yolo_minus_gdino_points"] for k, v in p.items() if k.endswith("/dial")]  # dial view = live pipeline
    L += ["", "## Result", "",
          f"Live pipeline (dial view): YOLO minus GDINO is {', '.join(f'{x:+.1f}' for x in main_rows)} points (all photos, without Land-Dweller). "
          f"Ship rule (drop of 1 point or less on both): {'pass' if min(main_rows) >= -1 else 'fail'}. "
          "No difference here is statistically significant: the test set is too small to resolve 1 point."]
    L += ["", "## Creator-grouped CV accuracy", "",
          f"Head settings as live: real photos x{REAL_WEIGHT}, Land-Dweller x{LAND_DWELLER_WEIGHT}.", "",
          "| Photos | Test view | GDINO | YOLO | Difference (points) | Only GDINO right | Only YOLO right | McNemar p |",
          "|---|---|---|---|---|---|---|---|"]
    for k, v in p.items():
        subset, view = k.split("/")
        g, y = r["cv"][f"gdino/{k}"], r["cv"][f"yolo/{k}"]
        L.append(f"| {subset} ({v['photos']}) | {view} | {g['acc']:.1%} | {y['acc']:.1%} | {v['yolo_minus_gdino_points']:+.1f} | "
                 f"{v['gdino_right_yolo_wrong']} | {v['yolo_right_gdino_wrong']} | {v['mcnemar_exact_p']} |")
    n = r["non_watch"]
    L += ["", "## Saying 'no watch'", "",
          f"{n['photos']} photos labelled non-watch or unclear. Rejected: GDINO {n['gdino']}, YOLO {n['yolo']}. "
          "YOLO is much worse here. Likely cause: its training set had almost no images without a watch."]
    L += ["", "## Noise floor", "",
          "Changing only the order of the head's training rows moves accuracy by about 1 point, "
          "so the 1-point ship rule is at the limit of what this test can resolve."]
    b = r["box_agreement"]
    L += ["", "## Box agreement", "", f"Both found a box: {b['both_detected']}. Only GDINO: {b['only_gdino']}. Only YOLO: {b['only_yolo']}. Neither: {b['neither']}.",
          f"Median IoU {b['median_iou']}, mean {b['mean_iou']}, share above 0.5: {b['share_iou_gt_0.5']}, above 0.8: {b['share_iou_gt_0.8']}."]
    if "detector_train" in r:
        t = r["detector_train"]
        L += ["", "## YOLO training", "", f"Validation mAP50 {t.get('map50', 0):.3f}, mAP50-95 {t.get('map50_95', 0):.3f} (against GDINO boxes, 10% held-out images). "
              "mAP is low mainly on recall: the labels keep every GDINO box above 0.30 (about 2.5 per image, many overlapping). "
              "The pipeline uses only the best box, see box agreement above."]
    if "cpu_latency" in r:
        c = r["cpu_latency"]
        L += ["", "## CPU cost (this machine, " + str(c["cpu_threads"]) + " threads)", "", "| | Load | Per image |", "|---|---|---|",
              f"| YOLO11n ONNX ({c['yolo_onnx_size_mb']} MB) | {c['yolo_onnx_load_s']} s | {c['yolo_onnx_cpu_ms_median']} ms (640 px, median of 20) |",
              f"| GDINO base (~{c['gdino_params_m']:.0f}M params) | {c['gdino_load_s']} s | {c['gdino_cpu_ms_median']:.0f} ms (median of 5) |"]
    if "detector_gpu" in r:
        g = r["detector_gpu"]
        L += ["", "## GPU (L4) per image", "", f"GDINO {g['gdino_gpu_ms_median']} ms, YOLO {g['yolo_gpu_ms_median']} ms. "
              f"Model load: GDINO {g['gdino_load_s']} s, YOLO {g['yolo_load_s']} s."]
    Path(ROOT / "docs/benchmark_detector_swap.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
