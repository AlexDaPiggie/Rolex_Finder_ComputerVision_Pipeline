"""Calibrate and score a one-candidate watch-search result policy.

Input is a JSON-compatible list of per-query records produced by an actual local
CPU search. Example::

    {"id": "q1", "retailer": "SwissWatchExpo", "cohort": "known",
     "split": "development", "group": "listing-123", "watch_present": true,
     "watch_detected": true,
     "truth": {"brand": "Omega", "model": "Seamaster", "reference": "..."},
     "candidates": [{"rank": 1, "brand": "Omega", "model": "Seamaster",
                     "reference": "...", "similarity": 0.83}]}

Truth fields may be null or omitted when unknown. For ``absent_model`` and
``absent_brand``, truth can still contain known labels; absence means that the
corresponding catalog label is not represented. ``no_watch`` has no truth.
Candidate ranks are consecutive from one and similarities must be finite
numbers. Only the top ranked candidate can be returned. Callers adapting
``WatchIndex.rank`` should serialize each ``(GalleryPhoto, score)`` pair into
the candidate shape above; keep the row's labels together to preserve
same-record semantics.

Thresholds are learned only from ``development`` queries. Each hierarchy level
gets one global threshold, making the policy usable when upload retailer is
unknown. A level is enabled only when its accepted development labels meet the
requested point-precision target (or the optional Wilson lower-bound target).
Held-out evaluation applies the frozen policy and does not tune it. Calibration is development evidence; it
does not establish held-out performance.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path

from src.engines.watch_search.policy import LEVELS, POOLING_OPTIONS, decide_result

SPLITS = {"development", "heldout"}
COHORTS = {"known", "absent_model", "absent_brand", "no_watch"}
TARGET_PRECISION = 0.90



def wilson_interval(correct: int, total: int, z: float = 1.96) -> list[float] | None:
    """Return a two-sided Wilson 95% interval, or None with no observations."""
    if total == 0:
        return None
    if not 0 <= correct <= total:
        raise ValueError("correct must be between zero and total")
    fraction = correct / total
    denominator = 1 + z * z / total
    center = (fraction + z * z / (2 * total)) / denominator
    radius = z * math.sqrt((fraction * (1 - fraction) + z * z / (4 * total)) / total) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]


def _lower_bound(correct: int, total: int) -> float | None:
    interval = wilson_interval(correct, total)
    return interval[0] if interval else None


def validate_cases(cases: Sequence[Mapping]) -> list[dict]:
    """Validate records, IDs, labels, ranks, and group isolation."""
    if isinstance(cases, (str, bytes)) or not isinstance(cases, Sequence):
        raise ValueError("Cases must be a sequence of query records")
    normalized = []
    ids, group_splits = set(), {}
    for case in cases:
        if not isinstance(case, Mapping):
            raise ValueError("Every case must be an object")
        case = dict(case)
        case_id, retailer, group = case.get("id"), case.get("retailer"), case.get("group")
        split, cohort = case.get("split"), case.get("cohort")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in ids:
            raise ValueError(f"Missing or duplicate case id: {case_id!r}")
        ids.add(case_id)
        if not isinstance(retailer, str) or not retailer.strip():
            raise ValueError(f"Missing retailer: {case_id}")
        if not isinstance(group, str) or not group.strip():
            raise ValueError(f"Missing independent group: {case_id}")
        if split not in SPLITS:
            raise ValueError(f"Invalid split for {case_id}: {split!r}")
        if cohort not in COHORTS:
            raise ValueError(f"Invalid cohort for {case_id}: {cohort!r}")
        if group_splits.setdefault(group, split) != split:
            raise ValueError(f"Group appears in both splits: {group}")
        if not isinstance(case.get("watch_present"), bool):
            raise ValueError(f"watch_present must be boolean: {case_id}")
        if case["watch_present"] != (cohort != "no_watch"):
            raise ValueError(f"Cohort and watch_present disagree: {case_id}")
        if "watch_detected" in case and not isinstance(case["watch_detected"], bool):
            raise ValueError(f"watch_detected must be boolean when supplied: {case_id}")
        truth = case.get("truth", {})
        if truth is None:
            truth = {}
        if not isinstance(truth, Mapping):
            raise ValueError(f"truth must be an object: {case_id}")
        truth = {level: truth.get(level) for level in LEVELS}
        for level, value in truth.items():
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"Invalid truth {level}: {case_id}")
        if truth["reference"] is not None and truth["model"] is None:
            raise ValueError(f"Reference truth requires model truth: {case_id}")
        if truth["model"] is not None and truth["brand"] is None:
            raise ValueError(f"Model truth requires brand truth: {case_id}")
        if cohort == "no_watch" and any(truth.values()):
            raise ValueError(f"No-watch case cannot have watch labels: {case_id}")
        candidates = case.get("candidates", [])
        if not isinstance(candidates, Sequence) or isinstance(candidates, (str, bytes)):
            raise ValueError(f"candidates must be a list: {case_id}")
        clean_candidates = []
        for i, candidate in enumerate(candidates, start=1):
            if not isinstance(candidate, Mapping) or candidate.get("rank") != i:
                raise ValueError(f"Candidate ranks must be consecutive from 1: {case_id}")
            candidate = dict(candidate)
            for level in LEVELS:
                value = candidate.get(level)
                if value is not None and (not isinstance(value, str) or not value.strip()):
                    raise ValueError(f"Invalid candidate {level}: {case_id}")
            if candidate.get("model") is not None and candidate.get("brand") is None:
                raise ValueError(f"Candidate model requires brand: {case_id}")
            if candidate.get("reference") is not None and candidate.get("model") is None:
                raise ValueError(f"Candidate reference requires model: {case_id}")
            score = candidate.get("similarity")
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
                raise ValueError(f"Candidate similarity must be finite: {case_id}")
            clean_candidates.append(candidate)
        case["truth"], case["candidates"] = truth, clean_candidates
        normalized.append(case)
    return normalized


def _top(case: Mapping) -> Mapping:
    candidates = case.get("candidates") or []
    return candidates[0] if candidates else {}


def _correct(candidate: Mapping, truth: Mapping, level: str) -> bool:
    value = candidate.get(level)
    if not value or not truth.get(level) or value.casefold() != truth[level].casefold():
        return False
    # Model and reference names are only meaningful inside their parent
    # identity. For example, two brands may both have a "Seamaster" model.
    for parent in LEVELS[:LEVELS.index(level)]:
        predicted_parent, true_parent = candidate.get(parent), truth.get(parent)
        if not predicted_parent or not true_parent or predicted_parent.casefold() != true_parent.casefold():
            return False
    return True


def _level_observations(cases: Sequence[Mapping], level: str) -> list[tuple[float, bool]]:
    observations = []
    for case in cases:
        candidate = _top(case)
        if candidate.get(level) is not None:
            observations.append((float(candidate["similarity"]), _correct(candidate, case["truth"], level)))
    return observations


def _evidence(observations: Sequence[tuple[float, bool]], threshold: float | None) -> dict:
    accepted = [(score, correct) for score, correct in observations if threshold is not None and score >= threshold]
    n = len(accepted)
    correct = sum(ok for _, ok in accepted)
    return {"threshold": threshold, "accepted": n, "correct": correct, "false_accepts": n - correct,
            "precision": correct / n if n else None,
            "precision_95pct_interval": wilson_interval(correct, n)}


def _top3_references(case: Mapping) -> list[Mapping]:
    chosen, seen = [], set()
    for candidate in case.get("candidates") or []:
        key = (str(candidate.get("brand")).casefold(), str(candidate.get("reference")).casefold())
        if candidate.get("reference") and key not in seen:
            seen.add(key)
            chosen.append(candidate)
        if len(chosen) == 3:
            break
    return chosen


def _top3_hit(case: Mapping) -> bool:
    """Absent cohorts have no correct reference in the catalog, so they never count as hits."""
    if case["cohort"] != "known":
        return False
    return any(_correct(candidate, case["truth"], "reference") for candidate in _top3_references(case))


def _candidate_floor(development: Sequence[Mapping], target_precision: float) -> float | None:
    """Lowest top-1 similarity at or above which the correct reference is in the top 3 often enough."""
    observed = [(float(_top(case)["similarity"]), _top3_hit(case)) for case in development
                if case.get("watch_detected", True) and _top(case)]
    for threshold in sorted({score for score, _ in observed}):
        kept = [hit for score, hit in observed if score >= threshold]
        if sum(kept) / len(kept) >= target_precision:
            return threshold
    return None


def calibrate(cases: Sequence[Mapping], *, target_precision: float = TARGET_PRECISION,
              require_wilson_lower_bound: bool = False) -> dict:
    """Fit global score thresholds using development cases only.

    By default, among thresholds meeting the point precision target, chooses
    the one with greatest accepted count (then lower threshold). The stricter
    Wilson lower-bound gate is optional. Failed or unevidenced levels are
    returned with ``enabled=False`` and no threshold.
    """
    if not 0 < target_precision < 1:
        raise ValueError("target_precision must be between zero and one")
    rows = validate_cases(cases)
    development = [case for case in rows if case["split"] == "development"]
    if not development:
        raise ValueError("No development cases available for calibration")
    levels = {}
    for level in LEVELS:
        observations = _level_observations(development, level)
        choices = []
        for threshold in sorted({score for score, _ in observations}):
            evidence = _evidence(observations, threshold)
            metric = (_lower_bound(evidence["correct"], evidence["accepted"])
                      if require_wilson_lower_bound else evidence["precision"])
            if metric is not None and metric >= target_precision:
                choices.append((evidence["accepted"], -threshold, threshold, evidence))
        if choices:
            _, _, threshold, evidence = max(choices)
            enabled = True
        else:
            threshold, evidence, enabled = None, _evidence(observations, None), False
        levels[level] = {**evidence, "enabled": enabled,
                         "development_queries_with_label": len(observations),
                         "target_precision": target_precision,
                         "gate": "Wilson 95% lower bound" if require_wilson_lower_bound else "point precision",
                         "wilson_lower_bound_gate_requested": require_wilson_lower_bound}
    policy = {"version": 1, "target_precision": target_precision, "levels": levels,
              "development_queries": len(development),
              "note": "Development calibration evidence only; held-out performance is unmeasured."}
    floor = _candidate_floor(development, target_precision)
    if floor is not None:
        policy["candidate_floor"] = floor
    return policy


def rolex_vs_fast(cases: Sequence[Mapping], fast_cases: Sequence[Mapping]) -> dict:
    """Top-1 and top-3 reference accuracy of both engines on the same Rolex queries."""
    fast_by_id = {case["id"]: case for case in fast_cases}
    shared = [case for case in validate_cases(cases)
              if (case["truth"].get("brand") or "").casefold() == "rolex" and case["cohort"] == "known"
              and case["id"] in fast_by_id and case["truth"].get("reference")]

    def rate(rows, limit):
        hits = sum(any(_correct(candidate, case["truth"], "reference") for candidate in
                       (row.get("candidates") or [])[:limit])
                   for case, row in rows)
        return hits / len(rows) if rows else None

    unified = [(case, case) for case in shared]
    fast = [(case, fast_by_id[case["id"]]) for case in shared]
    return {"queries": len(shared),
            "unified": {"top1": rate(unified, 1), "top3": rate(unified, 3)},
            "fast": {"top1": rate(fast, 1), "top3": rate(fast, 3)}}




def _summarize(rows: Sequence[Mapping], policy: Mapping) -> dict:
    result = {"queries": len(rows), "watch_queries": sum(row["watch_present"] for row in rows),
              "no_watch_queries": sum(not row["watch_present"] for row in rows), "levels": {}}
    detector_rows = [row for row in rows if "watch_detected" in row]
    decisions = {}
    status_counts = {"match": 0, "candidates": 0, "no_match": 0, "no_watch": 0, "unknown": 0}
    for row in rows:
        if "watch_detected" not in row:
            status_counts["unknown"] += 1
            decisions[row["id"]] = None
            continue
        decision = decide_result(row["candidates"], policy, watch_detected=row["watch_detected"])
        decisions[row["id"]] = decision
        status_counts[decision["status"]] += 1
    result["detector"] = {
        "evaluable_queries": len(detector_rows), "missing_queries": len(rows) - len(detector_rows),
        "predicted_no_watch": sum(not row["watch_detected"] for row in detector_rows),
        "no_watch_rate": (sum(not row["watch_detected"] for row in detector_rows) / len(detector_rows)
                          if detector_rows else None),
        "status_counts": status_counts,
    }
    for level in LEVELS:
        policy_levels = policy.get("levels", {}) if isinstance(policy, Mapping) else {}
        gate = policy_levels.get(level, {}) if isinstance(policy_levels, Mapping) else {}
        if not isinstance(gate, Mapping):
            gate = {}
        raw_threshold = gate.get("threshold")
        threshold = (raw_threshold if gate.get("enabled") is True and
                     isinstance(raw_threshold, (int, float)) and not isinstance(raw_threshold, bool) and
                     math.isfinite(raw_threshold) else None)
        accepted = [(row, decisions[row["id"]]["candidate"]) for row in rows
                    if decisions[row["id"]] is not None and decisions[row["id"]]["status"] == "match"
                    and decisions[row["id"]]["candidate"].get(level) is not None]
        correct = sum(_correct(candidate, row["truth"], level) for row, candidate in accepted)
        eligible = sum(row["truth"].get(level) is not None for row in rows)
        internal = {}
        for name, rank_limit in (("top1", 1), ("top5", 5)):
            eligible_retrieval = [row for row in rows if row["truth"].get(level) is not None]
            hits = sum(any(_correct(candidate, row["truth"], level)
                           for candidate in row["candidates"][:rank_limit])
                       for row in eligible_retrieval)
            internal[name] = {"verified_truth_queries": len(eligible_retrieval), "correct": hits,
                              "accuracy": hits / len(eligible_retrieval) if eligible_retrieval else None,
                              "accuracy_95pct_interval": wilson_interval(hits, len(eligible_retrieval))}
        displayed_truth = sum(row["truth"].get(level) is not None for row, _ in accepted)
        result["levels"][level] = {
            "enabled": threshold is not None, "threshold": threshold,
            "displayed": len(accepted), "correct": correct,
            "false_accepts": len(accepted) - correct,
            "verified_truth_queries": eligible,
            "unknown_truth_queries": len(rows) - eligible,
            "coverage_of_verified_truth": displayed_truth / eligible if eligible else None,
            "coverage_of_verified_truth_95pct_interval": wilson_interval(displayed_truth, eligible),
            "accepted_precision": correct / len(accepted) if accepted else None,
            "accepted_precision_95pct_interval": wilson_interval(correct, len(accepted)),
            "internal_retrieval": internal,
        }
    absent_model_rows = [row for row in rows if row["cohort"] == "absent_model"]
    absent_model_displays = sum(decisions[row["id"]] is not None and
                                decisions[row["id"]]["status"] == "match" and
                                decisions[row["id"]]["candidate"].get("model") is not None
                                for row in absent_model_rows)
    result["absent_model"] = {
        "queries": len(absent_model_rows), "displayed_model": absent_model_displays,
        "absent_model_rate": absent_model_displays / len(absent_model_rows) if absent_model_rows else None,
        "absent_model_rate_95pct_interval": wilson_interval(absent_model_displays, len(absent_model_rows)),
        "detector_data_missing": sum("watch_detected" not in row for row in absent_model_rows),
    }
    no_watch_rows = [row for row in rows if row["cohort"] == "no_watch"]
    result["no_watch"] = {
        "queries": len(no_watch_rows),
        "detected_no_watch": sum(row.get("watch_detected") is False for row in no_watch_rows),
        "no_watch_detection_rate": (sum(row.get("watch_detected") is False for row in no_watch_rows) /
                                    sum("watch_detected" in row for row in no_watch_rows)
                                    if any("watch_detected" in row for row in no_watch_rows) else None),
        "no_watch_detection_rate_95pct_interval": wilson_interval(
            sum(row.get("watch_detected") is False for row in no_watch_rows),
            sum("watch_detected" in row for row in no_watch_rows)),
        "detector_data_missing": sum("watch_detected" not in row for row in no_watch_rows),
    }
    return result


def _brand_row(rows: Sequence[Mapping], policy: Mapping) -> dict:
    answered = matches = correct = 0
    for row in rows:
        if not row.get("watch_detected", True):
            continue
        decision = decide_result(row["candidates"], policy, watch_detected=True)
        if decision["status"] == "match":
            answered += 1
            matches += 1
            shown = decision["candidate"]
            deepest = next(level for level in reversed(LEVELS) if shown.get(level))
            correct += row["cohort"] == "known" and _correct(shown, row["truth"], deepest)
        elif decision["status"] == "candidates":
            answered += 1
    known = [row for row in rows if row["cohort"] == "known" and row["truth"].get("reference")]
    return {"queries": len(rows), "answered": answered,
            "match_precision": correct / matches if matches else None,
            "top3_hit_rate": sum(_top3_hit(row) for row in known) / len(known) if known else None,
            "coverage": answered / len(rows) if rows else None}


def evaluate(cases: Sequence[Mapping], policy: Mapping, *, split: str = "heldout") -> dict:
    """Evaluate the frozen policy on a split, reporting totals by retailer/cohort.

    This function does not change thresholds. Use ``split='heldout'`` for the
    untouched final scorecard; the returned counts and intervals describe that
    sample only.
    """
    if split not in SPLITS:
        raise ValueError(f"Invalid split: {split}")
    rows = [case for case in validate_cases(cases) if case["split"] == split]
    if not rows:
        raise ValueError(f"No cases for split: {split}")
    retailers = sorted({row["retailer"] for row in rows})
    brands = sorted({row["truth"]["brand"] for row in rows if row["truth"].get("brand")})
    cohorts = sorted(COHORTS)
    by_retailer_brand = {}
    for retailer in retailers:
        retailer_rows = [row for row in rows if row["retailer"] == retailer]
        retailer_brands = sorted({row["truth"]["brand"] for row in retailer_rows
                                  if row["truth"].get("brand")})
        by_retailer_brand[retailer] = {
            brand: _summarize([row for row in retailer_rows
                               if (row["truth"].get("brand") or "").casefold() == brand.casefold()], policy)
            for brand in retailer_brands
        }
    return {"split": split, "thresholds_frozen": True,
            "note": "Evaluation applies the supplied policy without tuning.",
            "overall": _summarize(rows, policy),
            "by_retailer": {name: _summarize([row for row in rows if row["retailer"] == name], policy)
                            for name in retailers},
            "by_brand": {brand: _summarize([row for row in rows
                                             if (row["truth"].get("brand") or "").casefold() == brand.casefold()], policy)
                         for brand in brands},
            "by_retailer_brand": by_retailer_brand,
            "per_brand": {brand: _brand_row([row for row in rows
                                             if (row["truth"].get("brand") or "").casefold() == brand.casefold()],
                                            policy) for brand in brands},
            "by_cohort": {name: _summarize([row for row in rows if row["cohort"] == name], policy)
                          for name in cohorts if any(row["cohort"] == name for row in rows)}}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_runner_cases(path: Path, split: str) -> tuple[list[dict], dict]:
    """Load and bind one benchmark-runner output to its metadata sidecar."""
    metadata_path = path.with_suffix(path.suffix + ".meta.json")
    if not metadata_path.is_file():
        raise ValueError(f"Missing benchmark metadata sidecar: {metadata_path}")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if metadata.get("split") != split:
        raise ValueError(f"Expected {split} benchmark output, got {metadata.get('split')!r}")
    if metadata.get("output_sha256") != _sha256(path):
        raise ValueError(f"Benchmark output checksum does not match its metadata: {path}")
    if metadata.get("failed_or_blocked_queries") != 0:
        raise ValueError(f"Benchmark output contains failed or blocked queries: {path}")
    if metadata.get("pool_views") is not False:
        raise ValueError("The live API currently uses max similarity across full and center views; "
                         "averaged query views cannot be calibrated for this endpoint")
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"Benchmark output must be a non-empty list: {path}")
    if any(not isinstance(row, Mapping) or row.get("split") != split for row in cases):
        raise ValueError(f"Benchmark rows do not all belong to the {split} split")
    return cases, metadata


def _check_absent_labels_against_index(cases: Sequence[Mapping], index_path: Path) -> dict:
    """Verify absent cohorts are absent from the exact index being calibrated."""
    from src.engines.watch_search.index import WatchIndex

    index = WatchIndex.load(index_path)
    brands = {row.brand.casefold() for row in index.rows}
    models = {(row.brand.casefold(), row.model.casefold()) for row in index.rows}
    absent_models, absent_brands = set(), set()
    for case in cases:
        truth = case["truth"]
        if case["cohort"] == "absent_model" and truth.get("brand") and truth.get("model"):
            key = (truth["brand"].casefold(), truth["model"].casefold())
            if key in models:
                absent_models.add(key)
        if case["cohort"] == "absent_brand" and truth.get("brand"):
            key = truth["brand"].casefold()
            if key in brands:
                absent_brands.add(key)
    if absent_models or absent_brands:
        raise ValueError("Absent cohorts overlap the exact runtime index: "
                         f"models={sorted(absent_models)}, brands={sorted(absent_brands)}")
    return {"checked_index_sha256": _sha256(index_path),
            "absent_model_labels_checked": sum(case["cohort"] == "absent_model" for case in cases),
            "absent_brand_labels_checked": sum(case["cohort"] == "absent_brand" for case in cases),
            "overlap": False}


def _ranking_scorecard(cases: Sequence[Mapping], index_path: Path) -> dict:
    """Report top-1/top-5 ranking metrics on the benchmark's intended cohorts."""
    from src.engines.watch_search.index import WatchIndex

    index = WatchIndex.load(index_path)
    gallery_references = {row.reference_key for row in index.rows}
    retailers = sorted({case["retailer"] for case in cases if case["split"] == "heldout"})
    result = {}
    for retailer in retailers:
        rows = [case for case in cases if case["split"] == "heldout" and case["retailer"] == retailer]
        known = [case for case in rows if case["cohort"] == "known"]
        metrics = {}
        for level in ("brand", "model"):
            eligible = [case for case in known if case["truth"].get(level) is not None]
            hits = {k: sum(any(_correct(candidate, case["truth"], level)
                               for candidate in case["candidates"][:k]) for case in eligible)
                    for k in (1, 5)}
            metrics[level] = {
                "queries": len(eligible),
                "top1_correct": hits[1],
                "top1_rate": hits[1] / len(eligible) if eligible else None,
                "top1_rate_95pct_interval": wilson_interval(hits[1], len(eligible)),
                "top5_correct": hits[5],
                "top5_rate": hits[5] / len(eligible) if eligible else None,
                "top5_rate_95pct_interval": wilson_interval(hits[5], len(eligible)),
            }
        exact = [case for case in rows if case["truth"].get("reference") is not None and
                 case["truth"].get("brand") is not None]
        present = [case for case in exact if (case["truth"]["brand"].casefold(),
                                              case["truth"]["reference"].casefold()) in gallery_references]
        metrics["reference_all_labeled"] = {
            "queries": len(exact),
            "top1_correct": sum(any(_correct(candidate, case["truth"], "reference")
                                    for candidate in case["candidates"][:1]) for case in exact),
            "top5_correct": sum(any(_correct(candidate, case["truth"], "reference")
                                    for candidate in case["candidates"][:5]) for case in exact),
        }
        metrics["reference_present_in_gallery"] = {
            "queries": len(present),
            "top1_correct": sum(any(_correct(candidate, case["truth"], "reference")
                                    for candidate in case["candidates"][:1]) for case in present),
            "top5_correct": sum(any(_correct(candidate, case["truth"], "reference")
                                    for candidate in case["candidates"][:5]) for case in present),
        }
        for key in ("reference_all_labeled", "reference_present_in_gallery"):
            denominator = metrics[key]["queries"]
            metrics[key]["top1_rate"] = metrics[key]["top1_correct"] / denominator if denominator else None
            metrics[key]["top5_rate"] = metrics[key]["top5_correct"] / denominator if denominator else None
            metrics[key]["top1_rate_95pct_interval"] = wilson_interval(metrics[key]["top1_correct"], denominator)
            metrics[key]["top5_rate_95pct_interval"] = wilson_interval(metrics[key]["top5_correct"], denominator)
        metrics["known_listing_groups"] = len(known)
        result[retailer] = metrics
    return result


def _catalog_coverage(frame_path: Path, index_path: Path) -> dict:
    """Measure represented brand/model pairs over every sampled active listing."""
    from src.engines.watch_search.index import WatchIndex

    index = WatchIndex.load(index_path)
    gallery_models = {(row.brand.casefold(), row.model.casefold()) for row in index.rows}
    gallery_references = {row.reference_key for row in index.rows}
    groups: dict[str, dict[str, object]] = {}
    with frame_path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row.get("cohort", "").strip() != "active_listing":
                continue
            retailer = row.get("retailer", "").strip()
            group = row.get("group_id", "").strip()
            if not retailer or not group:
                raise ValueError("Active listing frame row is missing retailer or independent group")
            key = f"{retailer.casefold()}::{group}"
            entry = groups.setdefault(key, {"retailer": retailer, "represented": False,
                                            "exact_labeled": False, "exact_represented": False})
            brand = row.get("brand", "").strip().casefold()
            model = row.get("model", "").strip().casefold()
            if brand and model and (brand, model) in gallery_models:
                entry["represented"] = True
            reference = row.get("reference", "").strip()
            if brand and reference:
                entry["exact_labeled"] = True
                if (brand, reference.casefold()) in gallery_references:
                    entry["exact_represented"] = True
    by_retailer: dict[str, dict[str, int | float | None]] = {}
    for entry in groups.values():
        name = str(entry["retailer"])
        item = by_retailer.setdefault(name, {
            "sampled_listing_groups": 0,
            "represented_brand_model": 0,
            "exact_reference_labeled_groups": 0,
            "exact_reference_represented_groups": 0,
        })
        item["sampled_listing_groups"] += 1
        item["represented_brand_model"] += int(bool(entry["represented"]))
        item["exact_reference_labeled_groups"] += int(bool(entry["exact_labeled"]))
        item["exact_reference_represented_groups"] += int(bool(entry["exact_represented"]))
    for item in by_retailer.values():
        denominator = item["sampled_listing_groups"]
        item["coverage"] = item["represented_brand_model"] / denominator if denominator else None
        item["coverage_95pct_interval"] = wilson_interval(item["represented_brand_model"], denominator)
        exact_denominator = item["exact_reference_labeled_groups"]
        item["exact_reference_coverage"] = (
            item["exact_reference_represented_groups"] / exact_denominator if exact_denominator else None
        )
        item["exact_reference_coverage_95pct_interval"] = wilson_interval(
            item["exact_reference_represented_groups"], exact_denominator)
    return {"frame_path": str(frame_path), "frame_sha256": _sha256(frame_path), "by_retailer": by_retailer}


def _source_access_evidence(path: Path | None, retailers: Sequence[str]) -> dict:
    """Require explicit source-specific rights evidence for all measured retailers."""
    if path is None:
        return {"verified": False, "sources": {}, "reason": "No source-access report supplied."}
    report = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(report, Mapping) or report.get("version") != 1:
        raise ValueError("Source-access report must be a version 1 object")
    sources = report.get("sources")
    if not isinstance(sources, Mapping):
        raise ValueError("Source-access report must include a sources object")
    normalized = {str(name).casefold(): value for name, value in sources.items()}
    verified = {}
    for retailer in retailers:
        source = normalized.get(retailer.casefold())
        if not isinstance(source, Mapping):
            verified[retailer] = False
            continue
        grants = ("local_storage", "indexing", "evaluation")
        has_grants = all(source.get(grant) is True for grant in grants)
        evidence = source.get("evidence_url")
        scope = source.get("permission_scope")
        verified[retailer] = bool(has_grants and isinstance(evidence, str) and evidence.strip() and
                                  isinstance(scope, str) and scope.strip())
    return {"verified": bool(verified) and all(verified.values()),
            "report_path": str(path), "report_sha256": _sha256(path), "sources": verified}


def _release_gates(scorecard: Mapping, ranking: Mapping, detection: Mapping,
                   coverage: Mapping, source_access: Mapping, target_precision: float = TARGET_PRECISION,
                   research_only: bool = False) -> dict:
    """Compare held-out measurements with the approved first-release targets."""
    by_retailer = scorecard["by_retailer"]
    retailers = {}
    for retailer in coverage["by_retailer"]:
        if retailer not in by_retailer:
            retailers[retailer] = {
                "heldout_test_present": {"target": 1, "observed": 0, "met": False},
                "all_measured_gates_met": False,
            }
    for retailer, summary in by_retailer.items():
        levels = summary["levels"]
        rank = ranking.get(retailer, {})
        known_groups = rank.get("known_listing_groups", 0)
        checks = {
            "minimum_known_groups": {"target": 100, "observed": known_groups, "met": known_groups >= 100},
        }
        for level in ("brand", "model"):
            observed = levels[level]
            precision = observed["accepted_precision"]
            label_coverage = observed["coverage_of_verified_truth"]
            checks[f"{level}_label_precision"] = {
                "target": target_precision, "observed": precision,
                "met": precision is not None and precision >= target_precision,
            }
            checks[f"{level}_label_coverage"] = {
                "target": 0.50, "observed": label_coverage,
                "met": label_coverage is not None and label_coverage >= 0.50,
            }
        reference_precision = levels["reference"]["accepted_precision"]
        checks["reference_label_precision"] = {
            "target": target_precision, "observed": reference_precision,
            "met": reference_precision is not None and reference_precision >= target_precision,
        }
        coverage_result = coverage["by_retailer"].get(retailer, {})
        catalog_coverage = coverage_result.get("coverage")
        checks["catalog_coverage"] = {
            "target": 0.70, "observed": catalog_coverage,
            "denominator": coverage_result.get("sampled_listing_groups", 0),
            "represented": coverage_result.get("represented_brand_model", 0),
            "met": catalog_coverage is not None and catalog_coverage >= 0.70,
        }
        for name, metric, target in (
            ("brand_top1", rank.get("brand", {}).get("top1_rate"), 0.85),
            ("model_top1", rank.get("model", {}).get("top1_rate"), 0.65),
            ("model_top5", rank.get("model", {}).get("top5_rate"), 0.80),
            ("reference_present_top1", rank.get("reference_present_in_gallery", {}).get("top1_rate"), 0.60),
            ("reference_present_top5", rank.get("reference_present_in_gallery", {}).get("top5_rate"), 0.80),
        ):
            checks[name] = {"target": target, "observed": metric,
                            "met": metric is not None and metric >= target}
        checks["all_measured_gates_met"] = all(item["met"] for item in checks.values())
        retailers[retailer] = checks
    core = {
        "absent_model_sample_size": {
            "target": 50,
            "observed": scorecard["overall"]["absent_model"]["queries"],
            "met": scorecard["overall"]["absent_model"]["queries"] >= 50,
        },
        "no_watch_sample_size": {
            "target": 50,
            "observed": scorecard["overall"]["no_watch"]["queries"],
            "met": scorecard["overall"]["no_watch"]["queries"] >= 50,
        },
        "watch_detection_iou_0_50": {
            "target": detection["watch_detection_target"],
            "observed": detection["watch_detection_rate"],
            "met": detection["watch_detection_target_met"],
        },
        "no_watch_rejection": {
            "target": detection["no_watch_target"],
            "observed": detection["no_watch_rejection_rate"],
            "met": detection["no_watch_target_met"],
        },
        "absent_model_avoids_model_label": {
            "target_maximum": 0.10,
            "observed": scorecard["overall"]["absent_model"]["absent_model_rate"],
            "met": (scorecard["overall"]["absent_model"]["absent_model_rate"] is not None and
                    scorecard["overall"]["absent_model"]["absent_model_rate"] <= 0.10),
        },
    }
    all_checks = [check for values in retailers.values() for name, check in values.items()
                  if name != "all_measured_gates_met"]
    all_checks.extend(core.values())
    measured = bool(all_checks) and all(check["met"] for check in all_checks)
    source_verified = source_access.get("verified") is True
    return {"by_retailer": retailers, "core": core, "catalog_coverage": coverage,
            "source_access": source_access, "measured_gates_met": measured,
            "source_access_verified": source_verified,
            "research_only": research_only,
            "release_ready": measured and (source_verified or research_only),
            "note": "Release requires every measured quality gate and source-specific storage, indexing, and evaluation rights."}


def calibrate_frozen_runs(development_path: Path, heldout_path: Path, index_path: Path, *,
                          require_wilson_lower_bound: bool = False,
                          source_access_path: Path | None = None,
                          target_precision: float = TARGET_PRECISION,
                          compare_fast_path: Path | None = None,
                          research_only: bool = False) -> tuple[dict, dict]:
    """Calibrate on a clean development run and score one frozen final-test run.

    Runner sidecars bind the image outputs to their split, index, scorer, and
    frozen frame. The held-out frame must be ready and have a matching plan
    report. This function never tunes on held-out rows.
    """
    development, development_meta = _load_runner_cases(development_path, "development")
    heldout, heldout_meta = _load_runner_cases(heldout_path, "heldout")
    index_hash = _sha256(index_path)
    shared_fields = ("manifest_sha256", "index_sha256", "index_encoder", "pool_views")
    for field in shared_fields:
        if development_meta.get(field) != heldout_meta.get(field):
            raise ValueError(f"Development and held-out runs do not share {field}")
    if development_meta.get("index_sha256") != index_hash:
        raise ValueError("Benchmark index checksum does not match the supplied runtime index")
    frozen = heldout_meta.get("frozen_frame_validation") or {}
    if frozen.get("valid") is not True or frozen.get("plan_report_hash_verified") is not True:
        raise ValueError("Held-out run is not tied to a validated frozen frame and report")
    if frozen.get("plan_ready") is not True:
        raise ValueError("Frozen benchmark frame is not ready; refusing to create a release policy")
    if heldout_meta.get("detection_enabled") is not True:
        raise ValueError("Held-out scoring must include the watch detector")
    all_cases = validate_cases([*development, *heldout])
    if any("watch_detected" not in case for case in heldout):
        raise ValueError("Held-out detector results are incomplete")
    if any(case["watch_present"] and case.get("ground_truth_box") is not None and
           case.get("detection_iou_at_least_0_50") is None for case in heldout):
        raise ValueError("Held-out detector IoU results are incomplete")
    absent_check = _check_absent_labels_against_index(all_cases, index_path)
    policy = calibrate(all_cases, target_precision=target_precision,
                       require_wilson_lower_bound=require_wilson_lower_bound)
    policy["index_sha256"] = index_hash
    policy["pooling_options"] = POOLING_OPTIONS
    scorecard = evaluate(all_cases, policy, split="heldout")
    frame_path = Path(heldout_meta["manifest_path"])
    if not frame_path.is_file() or _sha256(frame_path) != heldout_meta.get("manifest_sha256"):
        raise ValueError("Frozen benchmark frame is unavailable or its checksum differs from the scored run")
    coverage = _catalog_coverage(frame_path, index_path)
    source_access = _source_access_evidence(source_access_path, list(coverage["by_retailer"]))
    annotated_watches = [case for case in heldout
                         if case["watch_present"] and case.get("ground_truth_box") is not None]
    no_watch_cases = [case for case in heldout if case["cohort"] == "no_watch"]
    detected_boxes = sum(case.get("watch_detected") is True for case in annotated_watches)
    iou_hits = sum(case.get("detection_iou_at_least_0_50") is True for case in annotated_watches)
    no_watch_rejections = sum(case.get("watch_detected") is False for case in no_watch_cases)
    detection = {
        "annotated_watch_queries": len(annotated_watches),
        "detected_watch_boxes": detected_boxes,
        "iou_at_least_0_50": iou_hits,
        "watch_detection_rate": iou_hits / len(annotated_watches) if annotated_watches else None,
        "watch_detection_rate_95pct_interval": wilson_interval(iou_hits, len(annotated_watches)),
        "watch_detection_target": 0.95,
        "watch_detection_target_met": bool(annotated_watches) and iou_hits / len(annotated_watches) >= 0.95,
        "no_watch_queries": len(no_watch_cases),
        "no_watch_rejections": no_watch_rejections,
        "no_watch_rejection_rate": (no_watch_rejections / len(no_watch_cases) if no_watch_cases else None),
        "no_watch_rejection_rate_95pct_interval": wilson_interval(no_watch_rejections, len(no_watch_cases)),
        "no_watch_target": 0.95,
        "no_watch_target_met": bool(no_watch_cases) and no_watch_rejections / len(no_watch_cases) >= 0.95,
    }
    ranking = _ranking_scorecard(all_cases, index_path)
    gates = _release_gates(scorecard, ranking, detection, coverage, source_access, target_precision, research_only)
    if gates["release_ready"]:
        policy["note"] = "Thresholds were selected on development data; the passing frozen held-out scorecard is bound below."
        policy["release_gates"] = gates
        if research_only:
            policy["research_only"] = True
        policy["release_evidence"] = {
            "development_output_sha256": _sha256(development_path),
            "heldout_output_sha256": _sha256(heldout_path),
            "manifest_sha256": heldout_meta["manifest_sha256"],
            "index_sha256": index_hash,
        }
        if "report_sha256" in source_access:
            policy["release_evidence"]["source_access_report_sha256"] = source_access["report_sha256"]
    report = {
        "policy": policy,
        "scorecard": scorecard,
        "ranking": ranking,
        "detection": detection,
        "release_gates": gates,
        "per_brand": scorecard["per_brand"],
        "rolex_vs_fast": (rolex_vs_fast(heldout, json.loads(compare_fast_path.read_text(encoding="utf-8")))
                          if compare_fast_path else None),
        "evidence": {
            "development_output_sha256": _sha256(development_path),
            "heldout_output_sha256": _sha256(heldout_path),
            "manifest_sha256": heldout_meta["manifest_sha256"],
            "index_sha256": index_hash,
            "absent_label_check": absent_check,
            "development_queries": len(development),
            "heldout_queries": len(heldout),
        },
    }
    return policy, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Calibrate and score a one-candidate watch-search policy")
    parser.add_argument("--development", type=Path, required=True,
                        help="JSON output from run_retailer_watch_benchmark --split development")
    parser.add_argument("--heldout", type=Path, required=True,
                        help="Frozen JSON output from run_retailer_watch_benchmark --split heldout")
    parser.add_argument("--index", type=Path, required=True, help="Exact runtime WatchIndex NPZ")
    parser.add_argument("--policy-output", type=Path, required=True)
    parser.add_argument("--report-output", type=Path, required=True)
    parser.add_argument("--source-access-report", type=Path,
                        help="Reviewed JSON grants for local storage, indexing and evaluation by retailer")
    parser.add_argument("--require-wilson-lower-bound", action="store_true",
                        help="Require the 95%% Wilson precision lower bound to meet 95%%")
    parser.add_argument("--target-precision", type=float, default=TARGET_PRECISION,
                        help="Precision target for answered queries; default 0.90")
    parser.add_argument("--research-only", action="store_true",
                        help="Release without source grants. Marks the policy research-only: photos stay private")
    parser.add_argument("--compare-fast", type=Path,
                        help="Saved fast-engine candidate JSON on the same held-out queries")
    args = parser.parse_args()
    policy, report = calibrate_frozen_runs(
        args.development, args.heldout, args.index,
        require_wilson_lower_bound=args.require_wilson_lower_bound,
        source_access_path=args.source_access_report,
        target_precision=args.target_precision,
        compare_fast_path=args.compare_fast,
        research_only=args.research_only,
    )
    args.report_output.parent.mkdir(parents=True, exist_ok=True)
    args.report_output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not report["release_gates"]["release_ready"]:
        raise SystemExit("Release gates are not met; scorecard saved, runtime policy was not written.")
    args.policy_output.parent.mkdir(parents=True, exist_ok=True)
    args.policy_output.write_text(json.dumps(policy, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["evidence"], indent=2))


if __name__ == "__main__":
    main()
