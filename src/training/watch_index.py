"""Build the multi-brand gallery offline from labeled local photo assets."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np

from src.engines.watch_search.index import GALLERY, ROOT, WatchIndex, catalog_photos
from src.engines.common.siglip_onnx import centre_crop, load_image
from src.engines.watch_search.encoder import CLIP, SIGLIP, make_encoder

DEFAULT_INDEX = ROOT / "models/watch_search_index.npz"


def build_index(encoder_id, include_legacy_rolex, min_similarity):
    rows = list(catalog_photos(include_legacy_rolex))
    encoder = make_encoder(encoder_id)
    features = {}
    paths = list(dict.fromkeys(row.photo["src"] for row in rows))
    for start in range(0, len(paths), 12):
        batch = paths[start : start + 12]
        images = [load_image((GALLERY / path.lstrip("/")).read_bytes()) for path in batch]
        views = [view for image in images for view in (image, centre_crop(image))]
        vectors = encoder.embed(views)
        for offset, path in enumerate(batch):
            features[path] = vectors[2 * offset : 2 * offset + 2]
    return WatchIndex([row for row in rows for _ in range(2)],
                      np.concatenate([features[row.photo["src"]] for row in rows]), encoder_id, min_similarity)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encoder", choices=(CLIP, SIGLIP), default=SIGLIP)
    parser.add_argument("--output", type=Path, default=DEFAULT_INDEX)
    parser.add_argument("--licensed-only", action="store_true")
    parser.add_argument("--min-similarity", type=float, help="Optional threshold chosen on a separate validation set")
    parser.add_argument("--report", type=Path, help="Write input and coverage evidence as JSON")
    parser.add_argument("--threads", type=int, default=4, help="CPU threads for embedding; default 4")
    args = parser.parse_args()
    if args.threads < 1:
        parser.error("--threads must be positive")
    os.environ["MODEL_DEVICE"] = "cpu"
    os.environ["ORT_THREADS"] = str(args.threads)
    try:
        import torch
        torch.set_num_threads(args.threads)
    except ImportError:
        pass
    build_started = perf_counter()
    index = build_index(args.encoder, not args.licensed_only, args.min_similarity)
    build_seconds = perf_counter() - build_started
    save_started = perf_counter()
    index.save(args.output)
    save_seconds = perf_counter() - save_started
    photos = sorted({row.photo["src"] for row in index.rows})
    report = {
        "command": "python -m src.training.watch_index " + " ".join(sys.argv[1:]),
        "encoder": index.encoder_id,
        "licensed_only": args.licensed_only,
        "catalog": "assets/watch_catalog.json",
        "catalog_sha256": hashlib.sha256((ROOT / "assets/watch_catalog.json").read_bytes()).hexdigest(),
        "brands": sorted({row.brand for row in index.rows}),
        "references": sorted({f"{row.brand} {row.reference}" for row in index.rows}),
        "photos": [{"src": src, "sha256": hashlib.sha256((GALLERY / src.lstrip("/")).read_bytes()).hexdigest()} for src in photos],
        "photo_count": len(photos),
        "reference_count": len({row.reference_key for row in index.rows}),
        "brand_count": len({row.brand for row in index.rows}),
        "vector_count": len(index.rows),
        "min_similarity": index.min_similarity,
        "index_path": str(args.output),
        "index_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "index_bytes": args.output.stat().st_size,
        "cpu_index_build_seconds": round(build_seconds, 3),
        "cpu_index_save_seconds": round(save_seconds, 3),
        "model_device": "cpu",
        "threads": args.threads,
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{report['brand_count']} brands, {report['reference_count']} references, "
          f"{report['photo_count']} photos, {report['vector_count']} vectors; encoder {index.encoder_id}")


if __name__ == "__main__":
    main()
