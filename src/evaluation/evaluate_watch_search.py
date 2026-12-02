"""Report retrieval and rejection for a small, separately sourced query manifest."""
import argparse
import json
from pathlib import Path
from time import perf_counter

from src.engines.watch_search.index import ROOT, WatchIndex
from src.engines.common.siglip_onnx import centre_crop, load_image
from src.engines.watch_search.encoder import make_encoder
from src.training.watch_index import DEFAULT_INDEX


def evaluate(index, encoder, cases, *, transform_views=None):
    gallery_sources = {row.photo["source_url"] for row in index.rows}
    results = []
    for case in cases:
        if case["source_url"] in gallery_sources:
            raise ValueError(f"Gallery source also used as a query: {case['source_url']}")
        start = perf_counter()
        image = load_image((ROOT / case["path"]).read_bytes())
        views = encoder.embed([image, centre_crop(image)])
        search_start = perf_counter()
        if transform_views is not None:
            views = transform_views(views)
        ranked = index.rank(views)
        search_ms = (perf_counter() - search_start) * 1000
        top, score = ranked[0]
        expected = (case["brand"], case["reference"])
        rank = next((i for i, (row, _) in enumerate(ranked, 1) if (row.brand, row.reference) == expected), None)
        results.append({
            "query": case["path"], "kind": case["kind"], "expected_rank": rank,
            "top_brand": top.brand, "top_reference": top.reference, "similarity": round(score, 4),
            "accepted": index.min_similarity is None or score >= index.min_similarity,
            "warm_ms": round((perf_counter() - start) * 1000),
            "search_ms": round(search_ms, 3),
        })
    known = [result for result in results if result["kind"] == "indexed"]
    unknown = [result for result in results if result["kind"] != "indexed"]
    return {
        "encoder": index.encoder_id, "threshold": index.min_similarity, "indexed_queries": len(known),
        "top1_correct": sum(result["expected_rank"] == 1 for result in known),
        "top5_correct": sum(result["expected_rank"] is not None for result in known),
        "unknown_queries": len(unknown), "unknown_rejected": sum(not result["accepted"] for result in unknown),
        "queries": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    parser.add_argument("--queries", type=Path, default=ROOT / "experiments/results/watch_search_queries.json")
    args = parser.parse_args()
    index = WatchIndex.load(args.index)
    cases = json.loads(args.queries.read_text(encoding="utf-8"))
    print(json.dumps(evaluate(index, make_encoder(index.encoder_id), cases), indent=2))


if __name__ == "__main__":
    main()
