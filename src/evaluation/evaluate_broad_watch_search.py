"""Evaluate recorded WatchID results without transmitting photos or spending API quota."""
import argparse
import json
import math
from pathlib import Path

from src.engines.watch_search.watchid import normalize_scan


def matches(candidate, case):
    return case["brand"] is not None and case["reference"] is not None and all(
        candidate[field] and candidate[field].casefold() == case[field].casefold() for field in ("brand", "reference")
    )


def wilson_interval(correct, total):
    if not total:
        return None
    fraction = correct / total
    z = 1.96
    denominator = 1 + z * z / total
    center = (fraction + z * z / (2 * total)) / denominator
    radius = z * math.sqrt((fraction * (1 - fraction) + z * z / (4 * total)) / total) / denominator
    return [max(0, center - radius), min(1, center + radius)]


def summarize(results):
    accepted = [case for case in results if case["accepted"]]
    correct = sum(case["correct"] for case in accepted)
    known = [case for case in results if case["brand"] is not None]
    unknown = [case for case in results if case["brand"] is None]
    return {
        "queries": len(results),
        "known_queries": len(known),
        "exact_top1": sum(case["correct"] for case in known),
        "exact_top3": sum(case["top3"] for case in known),
        "accepted": len(accepted),
        "coverage": len(accepted) / len(results) if results else None,
        "accepted_precision": correct / len(accepted) if accepted else None,
        "accepted_precision_95pct_interval": wilson_interval(correct, len(accepted)),
        "unknown_queries": len(unknown),
        "unknown_rejected": sum(not case["accepted"] for case in unknown),
    }


def evaluate(cases, split, min_similarity, min_margin):
    groups, ids, results = {}, set(), []
    for case in cases:
        label, group = case["split"], case["group"]
        if label not in {"validation", "test"} or not group or (case["brand"] is None) != (case["reference"] is None):
            raise ValueError(f"Invalid case: {case['id']}")
        if case["id"] in ids:
            raise ValueError(f"Duplicate case: {case['id']}")
        ids.add(case["id"])
        if groups.setdefault(group, label) != label:
            raise ValueError(f"Photo group appears in both splits: {group}")
        if label != split:
            continue
        candidates = normalize_scan(case["response"])["candidates"]
        first = candidates[0] if candidates else {}
        score = first.get("similarity")
        second = candidates[1]["similarity"] if len(candidates) > 1 else None
        # An absent runner-up is not a measured gap.
        accepted = bool(first.get("brand")) and score is not None and score >= min_similarity and (
            min_margin == 0 or (second is not None and score - second >= min_margin)
        )
        results.append({"id": case["id"], "brand": case["brand"], "correct": bool(first) and matches(first, case),
                        "top3": any(matches(row, case) for row in candidates[:3]), "accepted": accepted})
    if not results:
        raise ValueError(f"No cases for split: {split}")
    return {"split": split, "min_similarity": min_similarity, "min_margin": min_margin,
            "overall": summarize(results),
            "by_brand": {brand: summarize([case for case in results if case["brand"] == brand])
                         for brand in sorted({case["brand"] for case in results if case["brand"]})},
            "cases": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--split", choices=("validation", "test"), default="validation")
    parser.add_argument("--min-similarity", type=float, default=0)
    parser.add_argument("--min-margin", type=float, default=0)
    args = parser.parse_args()
    if not 0 <= args.min_similarity <= 1 or not 0 <= args.min_margin <= 1:
        parser.error("Thresholds must be in [0, 1]")
    data = json.loads(args.cases.read_text(encoding="utf-8"))
    print(json.dumps(evaluate(data, args.split, args.min_similarity, args.min_margin), indent=2))


if __name__ == "__main__":
    main()
