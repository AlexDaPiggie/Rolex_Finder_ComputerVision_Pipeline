"""Test watch reference search with entire retailer listings held out."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from src.collection.label_pilot import read_rows
from src.collection.swisswatchexpo.recovery import photo_key
from src.collection.validate_images import compute_sha256
from src.engines.watch_search.index import ROOT, GalleryPhoto, WatchIndex, unit_vectors
from src.engines.common.siglip_onnx import centre_crop, load_image
from src.engines.watch_search.encoder import CLIP, make_encoder
from src.evaluation.evaluate_watch_search import evaluate


def split_listings(rows):
    references = defaultdict(set)
    labels = {}
    for row in rows:
        stock = row["stock_number"]
        label = row["brand"].casefold(), row["reference"].casefold()
        if labels.setdefault(stock, label) != label:
            raise ValueError(f"Conflicting labels for stock {stock}")
        references[label].add(stock)
    if len(references) < 2 or not any(len(stocks) > 1 for stocks in references.values()):
        raise ValueError("The benchmark needs multiple references and repeat listings")

    random = Random(20261128)
    singletons = sorted(label for label, stocks in references.items() if len(stocks) == 1)
    if not singletons:
        raise ValueError("The benchmark needs distinct references to hold out as unknown")
    unknown = set(random.sample(singletons, min(25, len(singletons))))
    known_stocks = {
        random.choice(sorted(stocks)) for stocks in references.values() if len(stocks) > 1
    }
    gallery = []
    queries = {}
    for row in rows:
        stock = row["stock_number"]
        if stock in known_stocks or labels[stock] in unknown:
            # Use one photo per test listing so a listing with many photos does
            # not get more weight in the result.
            queries.setdefault(stock, dict(
                stock_number=stock, path=row["local_path"], source_url=row["product_url"],
                brand=row["brand"], reference=row["reference"],
                kind="indexed" if stock in known_stocks else "unindexed",
            ))
        else:
            gallery.append(row)
    return gallery, list(queries.values())


def gallery_features(encoder, gallery, cache, *, batch_size=12):
    cache.mkdir(parents=True, exist_ok=True)
    paths = [cache / f"{row['sha256']}.npy" for row in gallery]
    pending = [(row, path) for row, path in zip(gallery, paths, strict=True) if not path.is_file()]
    for start in range(0, len(pending), batch_size):
        batch = pending[start:start + batch_size]
        views = []
        for row, _ in batch:
            image = load_image((ROOT / row["local_path"]).read_bytes())
            views.extend((image, centre_crop(image)))
        vectors = encoder.embed(views)
        with TemporaryDirectory(dir=cache) as stage:
            for index, (_, path) in enumerate(batch):
                temporary = Path(stage) / path.name
                np.save(temporary, vectors[2 * index:2 * index + 2], allow_pickle=False)
                temporary.replace(path)
        end = start + len(batch)
        if end // 120 != start // 120:
            print(f"Embedded {end} of {len(pending)} uncached gallery photos", flush=True)
    return np.concatenate([np.load(path, allow_pickle=False) for path in paths])


def pool_views(vectors):
    """Average unit vectors for each photo's full and center-cropped views."""
    return unit_vectors(vectors).reshape(-1, 2, vectors.shape[1]).mean(axis=1)


def frozen_split(rows, frozen_report, frozen_manifest):
    report = json.loads(frozen_report.read_text(encoding="utf-8"))
    if hashlib.sha256(frozen_manifest.read_bytes()).hexdigest() != report["manifest_sha256"]:
        raise ValueError("Frozen query manifest differs from the original benchmark")
    original = read_rows(frozen_manifest)
    by_path = {row["local_path"]: row for row in original}
    stocks = set(report["held_out_stock_numbers"])
    queries = []
    for case in report["queries"]:
        row = by_path[case["query"]]
        if (row["stock_number"], row["product_url"], row["brand"], row["reference"]) != (
            case["stock_number"], case["source_url"], case["expected_brand"], case["expected_reference"]
        ) or compute_sha256(ROOT / row["local_path"]) != row["sha256"]:
            raise ValueError(f"Frozen query provenance changed: {case['query']}")
        queries.append(dict(stock_number=row["stock_number"], path=row["local_path"],
                            source_url=row["product_url"], brand=row["brand"],
                            reference=row["reference"], kind=case["kind"]))
    if len(queries) != len(stocks) or {query["stock_number"] for query in queries} != stocks:
        raise ValueError("Frozen report must contain one query per held-out listing")
    absent = {(query["brand"].casefold(), query["reference"].casefold())
              for query in queries if query["kind"] == "unindexed"}
    historical_stocks = set(report.get("excluded_historical_query_stock_numbers", []))
    held_rows = [row for row in original if row["stock_number"] in stocks]
    query_hashes = {row["sha256"] for row in held_rows}
    query_links = {photo_key(row["image_url"]) for row in held_rows}
    signatures = [int(row["perceptual_hash"], 16) for row in held_rows]
    gallery, exclusions = [], []
    for row in rows:
        signature = int(row["perceptual_hash"], 16)
        if row["stock_number"] in stocks:
            reason = "held_out_listing"
        elif row["stock_number"] in historical_stocks:
            reason = "historical_query_listing"
        elif (row["brand"].casefold(), row["reference"].casefold()) in absent:
            reason = "absent_reference"
        elif row["sha256"] in query_hashes or photo_key(row["image_url"]) in query_links:
            reason = "query_copy"
        elif any((signature ^ other).bit_count() <= 4 for other in signatures):
            reason = "possible_query_copy"
        else:
            gallery.append(row)
            continue
        exclusions.append(dict(sha256=row["sha256"], stock_number=row["stock_number"], reason=reason))
    labels = {(row["brand"].casefold(), row["reference"].casefold()) for row in gallery}
    if any((query["brand"].casefold(), query["reference"].casefold()) not in labels
           for query in queries if query["kind"] == "indexed"):
        raise ValueError("The gallery lost a frozen known reference")
    return gallery, queries, exclusions


def query_metrics(results):
    known = [row for row in results if row["kind"] == "indexed"]
    absent = [row for row in results if row["kind"] == "unindexed"]
    return dict(known=len(known), top1=sum(row["expected_rank"] == 1 for row in known),
                top5=sum(row["expected_rank"] is not None for row in known), absent=len(absent),
                absent_rejected=sum(not row["accepted"] for row in absent),
                median_query_ms=median(row["warm_ms"] for row in results))


def run(manifest, output, *, pool=False, cache=None, frozen_report=None, frozen_manifest=None):
    manifest_sha256 = hashlib.sha256(manifest.read_bytes()).hexdigest()
    rows = sorted(read_rows(manifest), key=lambda row: (row["stock_number"], row["sha256"]))
    if len({row["sha256"] for row in rows}) != len(rows):
        raise ValueError("The reviewed photo list contains duplicate checksums")
    for row in rows:
        if compute_sha256(ROOT / row["local_path"]) != row["sha256"]:
            raise ValueError(f"File has changed since review: {row['local_path']}")
    exclusions = []
    if frozen_report:
        gallery, queries, exclusions = frozen_split(rows, frozen_report, frozen_manifest)
    else:
        gallery, queries = split_listings(rows)
    query_stocks = {query["stock_number"] for query in queries}
    gallery_hashes = [int(row["perceptual_hash"], 16) for row in gallery]
    by_path = {row["local_path"]: row for row in rows}
    near_copy_queries = [] if frozen_report else [
        query["path"] for query in queries
        if any((int(by_path[query["path"]]["perceptual_hash"], 16) ^ signature).bit_count() <= 4
               for signature in gallery_hashes)
    ]
    queries = [query for query in queries if query["path"] not in near_copy_queries]
    if {query["kind"] for query in queries} != {"indexed", "unindexed"}:
        raise ValueError("The duplicate screen left no queries for one of the two groups")
    start = perf_counter()
    encoder = make_encoder(CLIP)
    encoder_load_seconds = perf_counter() - start
    start = perf_counter()
    features = gallery_features(encoder, gallery, cache or output.parent / f"{CLIP}-full-and-center")
    photos = [
        GalleryPhoto(row["brand"], row["model_name"], row["reference"], None, {
            "src": row["local_path"], "source_url": row["product_url"],
        })
        for row in gallery for _ in range(1 if pool else 2)
    ]
    if pool:
        features = pool_views(features)
    index = WatchIndex(photos, features, CLIP, min_similarity=0.84)
    gallery_setup_seconds = perf_counter() - start
    start = perf_counter()
    report = evaluate(index, encoder, queries, transform_views=pool_views if pool else None)
    query_run_seconds = perf_counter() - start
    for result, query in zip(report["queries"], queries, strict=True):
        result.update(stock_number=query["stock_number"], source_url=query["source_url"],
                      expected_brand=query["brand"], expected_reference=query["reference"])
    results_by_brand = defaultdict(list)
    for result in report["queries"]:
        results_by_brand[result["expected_brand"]].append(result)
    index_path = output.with_suffix(".npz")
    output.parent.mkdir(parents=True, exist_ok=True)
    if frozen_report:
        index.save(index_path)
    frozen_report_data = (json.loads(frozen_report.read_text(encoding="utf-8"))
                          if frozen_report else {})
    report.update(
        view_scoring="pooled_views" if pool else "max_pair_similarity",
        gallery_version=rows[0].get("catalog_version", "unversioned") if rows else "empty",
        query_set_version=frozen_report_data.get("benchmark_version", "deterministic_split"),
        query_set_sha256=compute_sha256(frozen_report) if frozen_report else None,
        encoder_load_seconds=round(encoder_load_seconds, 2),
        gallery_setup_seconds=round(gallery_setup_seconds, 2),
        query_run_seconds=round(query_run_seconds, 2),
        gallery_embedding_bytes=index.vectors.nbytes,
        manifest_sha256=manifest_sha256,
        reviewed_photos=len(rows),
        gallery_photos=len(gallery),
        gallery_listings=len({row["stock_number"] for row in gallery}),
        gallery_references=len({photo.reference_key for photo in photos}),
        gallery_stock_numbers=sorted({row["stock_number"] for row in gallery}),
        held_out_stock_numbers=sorted(query_stocks),
        potential_near_copy_queries_excluded=near_copy_queries,
        gallery_photo_checksums=[row["sha256"] for row in gallery],
        gallery_exclusions=exclusions,
        index_file_bytes=index_path.stat().st_size if frozen_report else None,
        median_query_ms=query_metrics(report["queries"])["median_query_ms"],
        median_search_ms=median(result["search_ms"] for result in report["queries"]),
        by_brand={brand: query_metrics(results) for brand, results in sorted(results_by_brand.items())},
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if not isinstance(value, list)}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pool-views", action="store_true", help="Average the two views before ranking")
    parser.add_argument("--cache", type=Path, help="Reuse a CLIP full-and-center feature cache")
    parser.add_argument("--frozen-report", type=Path, help="Original benchmark defining queries and their order")
    parser.add_argument("--frozen-manifest", type=Path, help="Original reviewed photos used to check query provenance")
    args = parser.parse_args()
    if bool(args.frozen_report) != bool(args.frozen_manifest):
        parser.error("Provide both frozen query inputs")
    run(args.manifest, args.output, pool=args.pool_views, cache=args.cache,
        frozen_report=args.frozen_report, frozen_manifest=args.frozen_manifest)


if __name__ == "__main__":
    main()
