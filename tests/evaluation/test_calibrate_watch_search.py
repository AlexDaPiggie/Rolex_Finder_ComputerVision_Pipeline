import csv
import hashlib
import json
import pytest

from src.engines.watch_search.index import GalleryPhoto, WatchIndex
from src.evaluation.calibrate_watch_search import (
    _catalog_coverage,
    _ranking_scorecard,
    _source_access_evidence,
    calibrate,
    calibrate_frozen_runs,
    decide_result,
    evaluate,
    validate_cases,
)


def case(case_id, *, split="development", retailer="Shop", cohort="known", group=None,
         truth=None, candidate=None, watch_present=True, watch_detected=True):
    return {
        "id": case_id, "retailer": retailer, "cohort": cohort, "split": split,
        "group": group or case_id, "watch_present": watch_present,
        "watch_detected": watch_detected,
        "truth": truth if truth is not None else {"brand": "Omega", "model": "Seamaster", "reference": "210.30"},
        "candidates": [candidate] if candidate else [],
    }


def candidate(score=0.9, *, brand="Omega", model="Seamaster", reference="210.30"):
    return {"rank": 1, "brand": brand, "model": model, "reference": reference, "similarity": score,
            "catalog_key": "omega-210.30"}


def calibrated_policy():
    dev = [case(f"good-{i}", candidate=candidate()) for i in range(12)]
    dev += [case(f"bad-{i}", truth={"brand": "Seiko", "model": "5 Sports", "reference": "SRPD55"},
                 candidate=candidate(0.4)) for i in range(3)]
    return calibrate(dev)


def test_calibration_uses_only_development_and_selects_per_level_thresholds():
    rows = [case("dev", candidate=candidate(0.8)),
            case("heldout", split="heldout", candidate=candidate(0.99))]

    policy = calibrate(rows)

    assert policy["development_queries"] == 1
    assert "held-out performance is unmeasured" in policy["note"]
    for level in ("brand", "model", "reference"):
        assert policy["levels"][level]["enabled"]
        assert policy["levels"][level]["threshold"] == 0.8
        assert policy["levels"][level]["correct"] == 1


def test_policy_fails_closed_and_returns_one_same_record_with_hierarchical_suppression():
    policy = calibrated_policy()
    top = candidate(0.9)

    result = decide_result([top, candidate(0.99, brand="Rolex", model="Submariner", reference="126610")], policy)

    assert result["status"] == "match"
    assert result["candidate"]["catalog_key"] == "omega-210.30"
    assert "brand" in result["candidate"] and "reference" in result["candidate"]
    assert decide_result([], policy) == {"status": "no_match", "candidate": None}
    assert decide_result([top], policy, watch_detected=False) == {"status": "no_watch", "candidate": None}
    disabled = {"levels": {level: {"enabled": False, "threshold": None} for level in ("brand", "model", "reference")}}
    assert decide_result([top], disabled)["status"] == "no_match"

    only_brand = {"levels": {"brand": {"enabled": True, "threshold": 0.8},
                              "model": {"enabled": False, "threshold": None},
                              "reference": {"enabled": True, "threshold": 0.1}}}
    fallback = decide_result([top], only_brand)
    assert fallback["candidate"]["brand"] == "Omega"
    assert "model" not in fallback["candidate"] and "reference" not in fallback["candidate"]


def test_heldout_evaluation_is_frozen_and_reports_retailer_counts_and_intervals():
    policy = calibrated_policy()
    rows = [case("right", split="heldout", retailer="Retailer A", candidate=candidate(0.95)),
            case("wrong", split="heldout", retailer="Retailer B", cohort="absent_model",
                 truth={"brand": "Omega", "model": "Rare", "reference": "R-1"},
                 candidate=candidate(0.95, model="Seamaster", reference="210.30")),
            case("none", split="heldout", retailer="Retailer B", cohort="no_watch",
                 truth={}, candidate=candidate(0.99), watch_present=False, watch_detected=False)]

    report = evaluate(rows, policy)

    assert report["thresholds_frozen"] is True
    assert report["overall"]["queries"] == 3
    assert report["overall"]["levels"]["brand"]["displayed"] == 2
    assert report["overall"]["levels"]["brand"]["false_accepts"] == 0
    assert report["overall"]["levels"]["brand"]["accepted_precision_95pct_interval"] is not None
    assert report["overall"]["levels"]["brand"]["internal_retrieval"]["top1"]["correct"] == 2
    assert report["overall"]["detector"]["status_counts"]["no_watch"] == 1
    assert report["by_retailer"]["Retailer A"]["queries"] == 1
    assert report["by_brand"]["Omega"]["queries"] == 2
    assert report["by_retailer_brand"]["Retailer B"]["Omega"]["queries"] == 1
    assert report["by_cohort"]["no_watch"]["no_watch_queries"] == 1


def test_unevidenced_levels_are_suppressed_and_group_leakage_is_rejected():
    policy = calibrate([case("bad", truth={"brand": "Seiko", "model": "5", "reference": "SRPD55"},
                             candidate=candidate())])
    assert all(not info["enabled"] and info["threshold"] is None for info in policy["levels"].values())
    with pytest.raises(ValueError, match="both splits"):
        validate_cases([case("a", group="same"), case("b", split="heldout", group="same")])


def test_schema_accepts_candidates_serialized_from_watch_index_rank():
    # WatchIndex.rank returns (GalleryPhoto, score); caller copies labels from
    # GalleryPhoto and the score into this compact schema.
    query = case("ranked", candidate=candidate())
    assert validate_cases([query])[0]["candidates"][0]["reference"] == "210.30"
    query["candidates"][0]["rank"] = 2
    with pytest.raises(ValueError, match="consecutive"):
        validate_cases([query])


def test_hierarchical_evaluation_requires_parent_identity_and_uses_actual_display():
    policy = {"levels": {level: {"enabled": True, "threshold": 0.5} for level in
                          ("brand", "model", "reference")}}
    row = case("wrong-parent", split="heldout", candidate=candidate(0.9, brand="Tudor"))
    report = evaluate([row], policy)

    assert report["overall"]["levels"]["brand"]["displayed"] == 1
    assert report["overall"]["levels"]["model"]["displayed"] == 1
    assert report["overall"]["levels"]["model"]["correct"] == 0
    assert report["overall"]["levels"]["reference"]["correct"] == 0


def test_missing_detector_data_is_unknown_operationally_but_retrieval_is_reported():
    policy = calibrated_policy()
    query = case("missing-detector", split="heldout", candidate=candidate(0.95))
    query.pop("watch_detected")

    report = evaluate([query], policy)["overall"]

    assert report["detector"]["missing_queries"] == 1
    assert report["detector"]["status_counts"]["unknown"] == 1
    assert report["levels"]["brand"]["displayed"] == 0
    assert report["levels"]["brand"]["internal_retrieval"]["top1"]["correct"] == 1


def test_absent_model_and_no_watch_rates_and_detector_schema():
    policy = calibrated_policy()
    rows = [case("absent", split="heldout", cohort="absent_model",
                 truth={"brand": "Omega", "model": "Rare", "reference": "R-1"},
                 candidate=candidate(0.95)),
            case("no-watch", split="heldout", cohort="no_watch", watch_present=False,
                 watch_detected=False, truth={})]
    summary = evaluate(rows, policy)["overall"]

    assert summary["absent_model"]["absent_model_rate"] == 1.0
    assert summary["no_watch"]["no_watch_detection_rate"] == 1.0
    rows[0]["watch_detected"] = "yes"
    with pytest.raises(ValueError, match="watch_detected"):
        validate_cases(rows)


def test_catalog_coverage_keeps_inaccessible_active_listings_in_denominator(tmp_path):
    index_path = tmp_path / "index.npz"
    WatchIndex([GalleryPhoto("Omega", "Seamaster", "210.30", None, {"src": "/omega.jpg"})],
               [[1, 0]], "test").save(index_path)
    frame_path = tmp_path / "frame.csv"
    columns = ["cohort", "retailer", "group_id", "brand", "model", "reference"]
    with frame_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerow({"cohort": "active_listing", "retailer": "Shop", "group_id": "one",
                         "brand": "Omega", "model": "Seamaster", "reference": "210.30"})
        writer.writerow({"cohort": "active_listing", "retailer": "Shop", "group_id": "two",
                         "brand": "", "model": ""})
        writer.writerow({"cohort": "no_watch", "retailer": "Shop", "group_id": "three"})

    coverage = _catalog_coverage(frame_path, index_path)["by_retailer"]["Shop"]

    assert coverage["sampled_listing_groups"] == 2
    assert coverage["represented_brand_model"] == 1
    assert coverage["coverage"] == 0.5
    assert coverage["coverage_95pct_interval"] is not None
    assert coverage["exact_reference_labeled_groups"] == 1
    assert coverage["exact_reference_coverage"] == 1.0


def test_ranking_scorecard_checks_supported_exact_refs_against_runtime_index(tmp_path):
    index_path = tmp_path / "index.npz"
    WatchIndex([GalleryPhoto("Omega", "Seamaster", "210.30", None, {"src": "/omega.jpg"})],
               [[1, 0]], "test").save(index_path)
    supported = case("supported", split="heldout", retailer="Shop", group="one", candidate=candidate())
    absent = case("absent", split="heldout", retailer="Shop", cohort="absent_model", group="two",
                  truth={"brand": "Omega", "model": "Rare", "reference": "R-1"},
                  candidate=candidate())

    score = _ranking_scorecard([supported, absent], index_path)["Shop"]

    assert score["brand"]["top1_correct"] == 1
    assert score["model"]["top1_correct"] == 1
    assert score["reference_all_labeled"]["queries"] == 2
    assert score["reference_present_in_gallery"]["queries"] == 1
    assert score["reference_present_in_gallery"]["top1_rate_95pct_interval"] is not None


def test_source_access_evidence_requires_all_intended_uses(tmp_path):
    path = tmp_path / "rights.json"
    path.write_text(json.dumps({"version": 1, "sources": {"Shop": {
        "local_storage": True, "indexing": True, "evaluation": False,
        "evidence_url": "https://example.test/terms", "permission_scope": "private evaluation",
    }}}), encoding="utf-8")

    evidence = _source_access_evidence(path, ["Shop"])

    assert evidence["verified"] is False
    path.write_text(json.dumps({"version": 1, "sources": {"Shop": {
        "local_storage": True, "indexing": True, "evaluation": True,
        "evidence_url": "https://example.test/permission", "permission_scope": "private evaluation",
    }}}), encoding="utf-8")
    evidence = _source_access_evidence(path, ["Shop"])
    assert evidence["verified"] is True


def test_frozen_run_calibration_binds_evidence_and_keeps_small_sample_unreleased(tmp_path):
    index_path = tmp_path / "runtime-index.npz"
    WatchIndex([GalleryPhoto("Omega", "Seamaster", "210.30", None, {"src": "/omega.jpg"})],
               [[1, 0]], "test").save(index_path)
    index_hash = hashlib.sha256(index_path.read_bytes()).hexdigest()
    frame_path = tmp_path / "frame.csv"
    with frame_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["cohort", "retailer", "group_id", "brand", "model"])
        writer.writeheader()
        writer.writerow({"cohort": "active_listing", "retailer": "Shop", "group_id": "gallery-1",
                         "brand": "Omega", "model": "Seamaster"})
    frame_hash = hashlib.sha256(frame_path.read_bytes()).hexdigest()
    ranked = candidate(0.95)
    development = [{"id": "dev-1", "retailer": "Shop", "cohort": "known", "split": "development",
                    "group": "dev-group", "watch_present": True,
                    "truth": {"brand": "Omega", "model": "Seamaster", "reference": "210.30"},
                    "candidates": [ranked]}]
    heldout = [
        {"id": "test-1", "retailer": "Shop", "cohort": "known", "split": "heldout",
         "group": "test-group", "watch_present": True, "watch_detected": True,
         "ground_truth_box": [0, 0, 10, 10], "detection_iou_at_least_0_50": True,
         "truth": {"brand": "Omega", "model": "Seamaster", "reference": "210.30"},
         "candidates": [ranked]},
        {"id": "no-watch-1", "retailer": "Shop", "cohort": "no_watch", "split": "heldout",
         "group": "no-watch-group", "watch_present": False, "watch_detected": False,
         "truth": {}, "candidates": []},
        {"id": "absent-1", "retailer": "Shop", "cohort": "absent_model", "split": "heldout",
         "group": "absent-group", "watch_present": True, "watch_detected": True,
         "truth": {"brand": "Omega", "model": "Rare", "reference": "R-1"},
         "candidates": [{**candidate(0.9), "rank": 1}]},
    ]
    dev_path, heldout_path = tmp_path / "development.json", tmp_path / "heldout.json"
    dev_path.write_text(json.dumps(development), encoding="utf-8")
    heldout_path.write_text(json.dumps(heldout), encoding="utf-8")
    manifest_hash = frame_hash
    common = {"manifest_sha256": manifest_hash, "index_sha256": index_hash,
              "index_encoder": "test", "pool_views": False, "failed_or_blocked_queries": 0}
    dev_meta = {**common, "split": "development", "output_sha256": hashlib.sha256(dev_path.read_bytes()).hexdigest()}
    heldout_meta = {
        **common, "split": "heldout", "output_sha256": hashlib.sha256(heldout_path.read_bytes()).hexdigest(),
        "detection_enabled": True, "manifest_path": str(frame_path),
        "frozen_frame_validation": {"valid": True, "plan_report_hash_verified": True, "plan_ready": True},
    }
    dev_path.with_suffix(".json.meta.json").write_text(json.dumps(dev_meta), encoding="utf-8")
    heldout_path.with_suffix(".json.meta.json").write_text(json.dumps(heldout_meta), encoding="utf-8")
    rights_path = tmp_path / "rights.json"
    rights_path.write_text(json.dumps({"version": 1, "sources": {"Shop": {
        "local_storage": True, "indexing": True, "evaluation": True,
        "evidence_url": "https://example.test/permission", "permission_scope": "private evaluation",
    }}}), encoding="utf-8")

    policy, report = calibrate_frozen_runs(dev_path, heldout_path, index_path,
                                          source_access_path=rights_path)

    assert policy["index_sha256"] == index_hash
    assert policy["pooling_options"]["view_to_photo"] == "max_similarity"
    assert report["evidence"]["manifest_sha256"] == manifest_hash
    assert report["release_gates"]["by_retailer"]["Shop"]["catalog_coverage"]["met"] is True
    assert report["release_gates"]["core"]["absent_model_sample_size"]["met"] is False
    assert report["release_gates"]["core"]["no_watch_sample_size"]["met"] is False
    assert report["release_gates"]["source_access_verified"] is True
    assert report["release_gates"]["release_ready"] is False
    assert "release_gates" not in policy


def test_frozen_run_calibration_releases_passing_synthetic_fixture(tmp_path):
    """Exercise the complete release path; synthetic rows are not real readiness evidence."""
    index_path = tmp_path / "runtime-index.npz"
    WatchIndex([GalleryPhoto("Omega", "Seamaster", "210.30", None, {"src": "/omega.jpg"})],
               [[1, 0]], "test").save(index_path)
    index_hash = hashlib.sha256(index_path.read_bytes()).hexdigest()
    frame_path = tmp_path / "frame.csv"
    columns = ["cohort", "retailer", "group_id", "brand", "model", "reference"]
    with frame_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for i in range(100):
            writer.writerow({"cohort": "active_listing", "retailer": "Shop", "group_id": f"frame-{i}",
                             "brand": "Omega", "model": "Seamaster", "reference": "210.30"})
    frame_hash = hashlib.sha256(frame_path.read_bytes()).hexdigest()
    exact = candidate(0.95)
    development = [
        {"id": f"dev-{i}", "retailer": "Shop", "cohort": "known", "split": "development",
         "group": f"dev-group-{i}", "watch_present": True,
         "truth": {"brand": "Omega", "model": "Seamaster", "reference": "210.30"},
         "candidates": [exact]}
        for i in range(20)
    ]
    heldout = [
        {"id": f"known-{i}", "retailer": "Shop", "cohort": "known", "split": "heldout",
         "group": f"known-group-{i}", "watch_present": True, "watch_detected": True,
         "ground_truth_box": [0, 0, 10, 10], "detection_iou_at_least_0_50": True,
         "truth": {"brand": "Omega", "model": "Seamaster", "reference": "210.30"},
         "candidates": [exact]}
        for i in range(100)
    ]
    heldout += [
        {"id": f"absent-{i}", "retailer": "Shop", "cohort": "absent_model", "split": "heldout",
         "group": f"absent-group-{i}", "watch_present": True, "watch_detected": True,
         "truth": {"brand": "Omega", "model": "Rare", "reference": "R-1"},
         "candidates": [{**candidate(0.1), "rank": 1}]}
        for i in range(50)
    ]
    heldout += [
        {"id": f"no-watch-{i}", "retailer": "Shop", "cohort": "no_watch", "split": "heldout",
         "group": f"no-watch-group-{i}", "watch_present": False, "watch_detected": False,
         "truth": {}, "candidates": []}
        for i in range(50)
    ]
    dev_path, heldout_path = tmp_path / "development.json", tmp_path / "heldout.json"
    dev_path.write_text(json.dumps(development), encoding="utf-8")
    heldout_path.write_text(json.dumps(heldout), encoding="utf-8")
    common = {"manifest_sha256": frame_hash, "index_sha256": index_hash,
              "index_encoder": "test", "pool_views": False, "failed_or_blocked_queries": 0}
    dev_meta = {**common, "split": "development",
                "output_sha256": hashlib.sha256(dev_path.read_bytes()).hexdigest()}
    heldout_meta = {
        **common, "split": "heldout", "output_sha256": hashlib.sha256(heldout_path.read_bytes()).hexdigest(),
        "detection_enabled": True, "manifest_path": str(frame_path),
        "frozen_frame_validation": {"valid": True, "plan_report_hash_verified": True, "plan_ready": True},
    }
    dev_path.with_suffix(".json.meta.json").write_text(json.dumps(dev_meta), encoding="utf-8")
    heldout_path.with_suffix(".json.meta.json").write_text(json.dumps(heldout_meta), encoding="utf-8")
    rights_path = tmp_path / "rights.json"
    rights_path.write_text(json.dumps({"version": 1, "sources": {"Shop": {
        "local_storage": True, "indexing": True, "evaluation": True,
        "evidence_url": "https://example.test/permission", "permission_scope": "private evaluation",
    }}}), encoding="utf-8")

    policy, report = calibrate_frozen_runs(dev_path, heldout_path, index_path,
                                          source_access_path=rights_path)

    from src.api.watch_search_app import validate_result_policy
    assert report["release_gates"]["release_ready"] is True
    assert "release_evidence" in policy
    assert validate_result_policy(policy, index_hash)["index_sha256"] == index_hash


def ranked_case(case_id, scores_and_refs, truth_ref, *, split="development", cohort="known", brand="Omega"):
    cands = [{"rank": i, "brand": brand, "model": "Seamaster", "reference": ref, "similarity": score}
             for i, (score, ref) in enumerate(scores_and_refs, 1)]
    return {"id": case_id, "retailer": "Shop", "cohort": cohort, "split": split, "group": case_id,
            "watch_present": True, "watch_detected": True,
            "truth": {"brand": brand, "model": "Seamaster", "reference": truth_ref}, "candidates": cands}


def test_candidate_floor_meets_top3_target():
    # high scores: truth is in top 3. Low scores (< 0.5): truth is never in top 3.
    rows = [ranked_case(f"hi{i}", [(0.8, "A"), (0.7, "B"), (0.6, "C")], "C") for i in range(20)]
    rows += [ranked_case(f"lo{i}", [(0.4, "A"), (0.3, "B"), (0.2, "C"), (0.1, "D")], "D") for i in range(20)]
    policy = calibrate(rows, target_precision=0.90)
    assert 0.4 < policy["candidate_floor"] <= 0.8
    hits = [r for r in rows if r["candidates"][0]["similarity"] >= policy["candidate_floor"]]
    assert sum(r["truth"]["reference"] in {c["reference"] for c in r["candidates"][:3]} for r in hits) / len(hits) >= 0.9
    assert policy["target_precision"] == 0.90


def test_candidate_floor_omitted_when_top3_target_never_met():
    rows = [ranked_case(f"x{i}", [(0.8, "A"), (0.7, "B"), (0.6, "C"), (0.5, "D")], "D") for i in range(10)]
    assert "candidate_floor" not in calibrate(rows)


def test_report_has_per_brand_rows():
    policy = calibrated_policy()
    rows = [case("o1", split="heldout", candidate=candidate(0.95)),
            case("o2", split="heldout", candidate=candidate(0.1)),
            case("s1", split="heldout", truth={"brand": "Seiko", "model": "5", "reference": "S1"},
                 candidate=candidate(0.95, brand="Seiko", model="5", reference="S1"))]
    per_brand = evaluate(rows, policy)["per_brand"]
    assert set(per_brand) == {"Omega", "Seiko"}
    assert per_brand["Omega"]["queries"] == 2
    assert per_brand["Omega"]["match_precision"] == 1.0
    assert per_brand["Omega"]["top3_hit_rate"] == 1.0
    assert per_brand["Omega"]["coverage"] == 0.5
    assert per_brand["Seiko"]["coverage"] == 1.0


def test_absent_queries_never_counted_as_correct_matches():
    policy = calibrated_policy()
    absent = case("abs", split="heldout", cohort="absent_model", candidate=candidate(0.95))
    summary = evaluate([absent], policy)["per_brand"]["Omega"]
    assert summary["match_precision"] == 0.0
    assert summary["top3_hit_rate"] is None  # no known-reference queries
    assert summary["answered"] == 1


def test_candidates_status_is_counted_not_a_key_error():
    policy = {"candidate_floor": 0.5, "levels": {l: {"enabled": False, "threshold": None}
                                                 for l in ("brand", "model", "reference")}}
    summary = evaluate([case("c", split="heldout", candidate=candidate(0.6))], policy)["overall"]
    assert summary["detector"]["status_counts"]["candidates"] == 1


def test_rolex_vs_fast_compares_top1_and_top3_on_common_queries():
    from src.evaluation.calibrate_watch_search import rolex_vs_fast
    unified = [ranked_case("r1", [(0.9, "A"), (0.8, "B")], "B", brand="Rolex"),
               ranked_case("r2", [(0.9, "A")], "A", brand="Rolex"),
               ranked_case("o1", [(0.9, "A")], "A")]
    fast = [ranked_case("r1", [(0.9, "B")], "B", brand="Rolex"), ranked_case("r2", [(0.9, "X")], "A", brand="Rolex")]
    out = rolex_vs_fast(unified, fast)
    assert out["queries"] == 2
    assert out["unified"] == {"top1": 0.5, "top3": 1.0}
    assert out["fast"] == {"top1": 0.5, "top3": 0.5}


def _gate_inputs(sources_verified):
    absent = {"queries": 50, "absent_model_rate": 0.0}
    scorecard = {"by_retailer": {}, "overall": {"absent_model": absent, "no_watch": {"queries": 50}}}
    detection = {"watch_detection_target": 0.95, "watch_detection_rate": 1.0, "watch_detection_target_met": True,
                 "no_watch_target": 0.95, "no_watch_rejection_rate": 1.0, "no_watch_target_met": True}
    return scorecard, {}, detection, {"by_retailer": {}}, {"verified": sources_verified}


def test_research_only_releases_without_grants_but_is_marked():
    from src.evaluation.calibrate_watch_search import _release_gates
    blocked = _release_gates(*_gate_inputs(False))
    assert blocked["measured_gates_met"] and not blocked["release_ready"]
    research = _release_gates(*_gate_inputs(False), research_only=True)
    assert research["release_ready"] and research["research_only"] is True
    assert research["source_access_verified"] is False
