"""Run frozen retailer benchmark queries against a saved WatchIndex on CPU.

The primary JSON output is a list matching ``calibrate_watch_search``'s case
schema. A sibling ``.meta.json`` file records hashes, host details, timings and
failed rows. No gallery is built and no thresholds are tuned here.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

from src.engines.watch_search.index import ROOT, WatchIndex
from src.engines.common.siglip_onnx import centre_crop, load_image
from src.engines.watch_search.encoder import make_encoder
from src.evaluation.benchmark_frame import SPLIT_FIELD, sha256_file, validate_frame

TOP_K = 5
SPLIT_MAP = {"development": "calibration", "heldout": "final_test"}
COHORT_MAP = {"active_listing": "known", "known": "known", "absent_model": "absent_model",
              "absent_brand": "absent_brand", "no_watch": "no_watch"}


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError("Manifest CSV has no header")
        return list(reader)


def _truth(value: str | None) -> str | None:
    value = str(value or "").strip()
    return value or None


def _parse_box(row: dict[str, str]) -> list[float] | None:
    for field in ("ground_truth_box", "watch_box", "bbox"):
        raw = row.get(field, "").strip()
        if raw:
            try:
                value = json.loads(raw)
                if isinstance(value, (list, tuple)) and len(value) == 4:
                    box = [float(part) for part in value]
                    if all(np.isfinite(box)):
                        return box
            except (TypeError, ValueError, json.JSONDecodeError):
                pass
    fields = ("box_x1", "box_y1", "box_x2", "box_y2")
    if all(row.get(field, "").strip() for field in fields):
        try:
            box = [float(row[field]) for field in fields]
            return box if all(np.isfinite(box)) else None
        except ValueError:
            return None
    return None


def intersection_over_union(left, right) -> float | None:
    """IoU for xyxy boxes in the original image pixel coordinate frame."""
    if left is None or right is None or len(left) != 4 or len(right) != 4:
        return None
    lx1, ly1, lx2, ly2 = map(float, left)
    rx1, ry1, rx2, ry2 = map(float, right)
    if lx2 <= lx1 or ly2 <= ly1 or rx2 <= rx1 or ry2 <= ry1:
        return None
    width = max(0.0, min(lx2, rx2) - max(lx1, rx1))
    height = max(0.0, min(ly2, ry2) - max(ly1, ry1))
    intersection = width * height
    union = (lx2 - lx1) * (ly2 - ly1) + (rx2 - rx1) * (ry2 - ry1) - intersection
    return intersection / union if union > 0 else None


def _resolve_path(value: str | None, root: Path) -> Path | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    path = Path(raw)
    return path if path.is_absolute() else root / path


def _ranked_candidates(index, embeddings) -> list[dict]:
    ranked = index.rank(embeddings, limit=TOP_K)
    candidates = []
    for rank, (photo, score) in enumerate(ranked[:TOP_K], start=1):
        value = float(score)
        if not np.isfinite(value):
            continue
        candidates.append({
            "rank": rank,
            "brand": photo.brand,
            "model": photo.model,
            "reference": photo.reference,
            "similarity": value,
            "catalog_key": f"{photo.brand}|{photo.reference}",
        })
    return candidates


def _cpu_context(threads: int) -> dict:
    info = {"platform": platform.platform(), "python": sys.version.split()[0],
            "machine": platform.machine(), "processor": platform.processor(),
            "logical_cpus": os.cpu_count(), "requested_threads": threads,
            "model_device": "cpu"}
    try:
        import torch
        info["torch_version"] = torch.__version__
        info["torch_threads"] = torch.get_num_threads()
    except Exception as error:  # torch is optional for the ONNX encoder
        info["torch_context_error"] = f"{type(error).__name__}: {error}"
    try:
        import onnxruntime as ort
        info["onnxruntime_version"] = ort.__version__
        info["onnxruntime_providers"] = ort.get_available_providers()
    except Exception:
        pass
    return info


def _process_rss_bytes() -> int | None:
    """Return current process RSS when psutil is available on the local machine."""
    try:
        import psutil
        return int(psutil.Process(os.getpid()).memory_info().rss)
    except (ImportError, OSError):
        return None


def _run_detection(image):
    # Imported only when requested. MODEL_DEVICE is also set before this import
    # in run_manifest so watch_cropper's device resolver cannot select CUDA.
    from src.detection.watch_cropper import detect_watch

    result = detect_watch(image)
    boxes = result.get("boxes")
    scores = result.get("scores")
    if boxes is None or len(boxes) == 0:
        return False, None, None
    best = int(scores.argmax().item()) if scores is not None and len(scores) else 0
    box = boxes[best].detach().cpu().tolist() if hasattr(boxes[best], "detach") else list(boxes[best])
    score = float(scores[best].item()) if scores is not None and len(scores) else None
    return True, [float(part) for part in box], score


def _select_rows(rows: list[dict[str, str]], split: str) -> list[dict[str, str]]:
    source_split = SPLIT_MAP[split]
    eligible = [row for row in rows if row.get(SPLIT_FIELD, "").strip() == source_split]
    # A benchmark-frame representative is already selected from a connected
    # component. Older explicit development CSVs can omit that marker; stable
    # first-row-per-group selection is then applied below.
    represented = [row for row in eligible if row.get("representative_case", "").strip().casefold()
                   in {"true", "1", "yes"}]
    if represented:
        return represented
    chosen = {}
    for row in eligible:
        group = row.get("group_id", "").strip()
        if group and group not in chosen:
            chosen[group] = row
    return list(chosen.values())


def run_manifest(manifest: Path, index_path: Path, output_path: Path, *, split: str = "heldout",
                 report_path: Path | None = None, root: Path = ROOT, pool_views: bool = False,
                 detect: bool = False, threads: int = 4, allow_unfrozen_development: bool = True) -> tuple[list[dict], dict]:
    """Rank at most one representative case per connected group in the requested split."""
    if split not in SPLIT_MAP:
        raise ValueError(f"split must be one of: {', '.join(SPLIT_MAP)}")
    if threads < 1:
        raise ValueError("threads must be positive")
    frame_validation = None
    if split == "heldout":
        if report_path is None:
            raise ValueError("Held-out scoring requires the matching frozen report via --report")
        frame_validation = validate_frame(manifest, report_path)
    elif report_path is not None:
        frame_validation = validate_frame(manifest, report_path)
    elif not allow_unfrozen_development:
        raise ValueError("This development run requires a frozen report")

    os.environ["MODEL_DEVICE"] = "cpu"
    os.environ["ORT_THREADS"] = str(threads)
    import torch
    torch.set_num_threads(threads)
    cpu = _cpu_context(threads)
    process_rss_before_bytes = _process_rss_bytes()

    index_hash = sha256_file(index_path)
    index_started = perf_counter()
    index = WatchIndex.load(index_path)
    index_load_seconds = perf_counter() - index_started
    encoder_started = perf_counter()
    encoder = make_encoder(index.encoder_id)
    encoder_load_seconds = perf_counter() - encoder_started
    process_rss_after_model_load_bytes = _process_rss_bytes()
    rows = _read_rows(manifest)
    selected = _select_rows(rows, split)
    cases = []
    failures = []
    timings = {"decode_ms": [], "detection_ms": [], "embedding_ms": [], "ranking_ms": [],
               "query_total_ms": []}
    runner_version = 1
    for row in selected:
        cohort = COHORT_MAP.get(row.get("cohort", "").strip())
        if cohort is None:
            raise ValueError(f"Unsupported cohort for case {row.get('case_id')!r}: {row.get('cohort')!r}")
        case_split = split
        box = _parse_box(row)
        case = {
            "id": row.get("case_id") or row.get("listing_id") or f"case-{len(cases) + 1}",
            "retailer": row.get("retailer") or "unknown",
            "cohort": cohort,
            "split": case_split,
            "group": row.get("group_id") or row.get("listing_id") or row.get("case_id"),
            "watch_present": cohort != "no_watch",
            "truth": {level: _truth(row.get(field)) for level, field in
                      (("brand", "brand"), ("model", "model"), ("reference", "reference"))},
            "candidates": [],
            "source_url": _truth(row.get("source_url") or row.get("listing_url")),
            "local_path": _truth(row.get("local_path") or row.get("path")),
            "frame_status": {"label_status": row.get("label_status", ""),
                             "image_status": row.get("image_status", ""),
                             "reason": row.get("reason", "")},
        }
        if cohort == "no_watch":
            case["truth"] = {"brand": None, "model": None, "reference": None}
        if box is not None:
            case["ground_truth_box"] = box
        total_start = perf_counter()
        local_path = _resolve_path(case["local_path"], root)
        if local_path is None or not local_path.is_file():
            error = "missing_local_path" if local_path is None else "inaccessible_local_file"
            case["run_error"] = error if local_path is None else f"{error}: {local_path}"
            failures.append({"id": case["id"], "error": case["run_error"]})
            if detect:
                case["detection_error"] = case["run_error"]
            cases.append(case)
            continue
        try:
            started = perf_counter()
            image = load_image(local_path.read_bytes())
            timings["decode_ms"].append((perf_counter() - started) * 1000)
            detected_box = None
            if detect:
                started = perf_counter()
                try:
                    watch_detected, detected_box, detector_score = _run_detection(image)
                    case["watch_detected"] = watch_detected
                    case["predicted_box"] = detected_box
                    case["detector_score"] = detector_score
                    overlap = intersection_over_union(box, detected_box)
                    case["detection_iou"] = overlap
                    case["detection_iou_at_least_0_50"] = overlap >= 0.5 if overlap is not None else None
                except Exception as error:
                    case["detection_error"] = f"{type(error).__name__}: {error}"
                timings["detection_ms"].append((perf_counter() - started) * 1000)
            started = perf_counter()
            embedded = encoder.embed([image, centre_crop(image)])
            if pool_views:
                vectors = np.asarray(embedded, dtype=np.float32)
                norms = np.linalg.norm(vectors, axis=1, keepdims=True)
                unit = vectors / np.maximum(norms, 1e-12)
                embedded = unit.reshape(-1, 2, unit.shape[-1]).mean(axis=1)
            timings["embedding_ms"].append((perf_counter() - started) * 1000)
            started = perf_counter()
            case["candidates"] = _ranked_candidates(index, embedded)
            timings["ranking_ms"].append((perf_counter() - started) * 1000)
        except Exception as error:
            case["run_error"] = f"{type(error).__name__}: {error}"
            failures.append({"id": case["id"], "error": case["run_error"]})
        finally:
            timings["query_total_ms"].append((perf_counter() - total_start) * 1000)
        cases.append(case)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(cases, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    summarize = lambda values: {"count": len(values), "mean": round(float(np.mean(values)), 3) if values else None,
                                "p50": round(float(np.percentile(values, 50)), 3) if values else None,
                                "p95": round(float(np.percentile(values, 95)), 3) if values else None}
    metadata = {
        "runner_version": runner_version,
        "split": split,
        "thresholds_tuned": False,
        "manifest_path": str(manifest),
        "manifest_sha256": sha256_file(manifest),
        "frozen_report_path": str(report_path) if report_path else None,
        "frozen_frame_validation": frame_validation,
        "index_path": str(index_path),
        "index_sha256": index_hash,
        "index_bytes": index_path.stat().st_size,
        "index_encoder": index.encoder_id,
        "index_photos": len(index.rows),
        "index_min_similarity": index.min_similarity,
        "pool_views": pool_views,
        "top_k_internal": TOP_K,
        "detection_enabled": detect,
        "cpu": cpu,
        "index_load_seconds": round(index_load_seconds, 3),
        "encoder_load_seconds": round(encoder_load_seconds, 3),
        "process_rss_before_bytes": process_rss_before_bytes,
        "process_rss_after_model_load_bytes": process_rss_after_model_load_bytes,
        "process_rss_after_queries_bytes": _process_rss_bytes(),
        "selected_queries": len(selected),
        "scored_queries": sum(bool(case["candidates"]) for case in cases),
        "failed_or_blocked_queries": len(failures),
        "failures": failures,
        "timings_ms": {key: summarize(values) for key, values in timings.items()},
        "query_throughput_per_second": (round(sum(bool(case["candidates"]) for case in cases) /
                                               (sum(timings["query_total_ms"]) / 1000), 3)
                                         if sum(timings["query_total_ms"]) > 0 else None),
        "output_path": str(output_path),
        "output_sha256": sha256_file(output_path),
        "note": "Candidate list is internal ranking evidence; top five is not a user-visible result. Held-out rows were not used for threshold tuning.",
    }
    meta_path = output_path.with_suffix(output_path.suffix + ".meta.json")
    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    metadata["metadata_path"] = str(meta_path)
    return cases, metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True, help="Frozen frame CSV or explicit development CSV")
    parser.add_argument("--index", type=Path, required=True, help="Saved WatchIndex NPZ")
    parser.add_argument("--output", type=Path, required=True, help="Candidate JSON list output")
    parser.add_argument("--split", choices=("development", "heldout"), default="heldout")
    parser.add_argument("--report", type=Path, help="Matching frame plan report; required for heldout")
    parser.add_argument("--root", type=Path, default=ROOT, help="Root for relative local_path values")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--pool-views", action="store_true", help="Score paired views as their mean for averaged-view NPZ indexes")
    parser.add_argument("--detect", action="store_true", help="Run watch_cropper detector on CPU and record box/IoU evidence")
    parser.add_argument("--compare-fast", type=Path,
                        help="Saved fast-engine candidate JSON on the same queries; writes <output>.compare.json")
    args = parser.parse_args()
    _, metadata = run_manifest(args.manifest, args.index, args.output, split=args.split,
                               report_path=args.report, root=args.root, pool_views=args.pool_views,
                               detect=args.detect, threads=args.threads)
    print(json.dumps(metadata, indent=2))
    if args.compare_fast:
        from src.evaluation.calibrate_watch_search import rolex_vs_fast
        comparison = rolex_vs_fast(json.loads(args.output.read_text(encoding="utf-8")),
                                   json.loads(args.compare_fast.read_text(encoding="utf-8")))
        args.output.with_suffix(".compare.json").write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"rolex_vs_fast": comparison}, indent=2))


if __name__ == "__main__":
    main()
