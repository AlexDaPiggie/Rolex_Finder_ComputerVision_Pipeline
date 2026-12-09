import csv
import hashlib
import json
import pytest

from src.evaluation.benchmark_frame import plan_frame, validate_frame


FIELDS = ["case_id", "retailer", "listing_id", "variant_id", "group_id", "cohort",
          "brand", "model", "reference", "label_status", "image_status", "local_path",
          "sha256", "perceptual_hash", "source_url", "watch_present"]


def row(case_id, retailer, listing_id, group_id, cohort="active_listing", *, scorable=True,
        brand="Seiko", model="5 Sports", phash=""):
    return {
        "case_id": case_id, "retailer": retailer, "listing_id": listing_id, "variant_id": "",
        "group_id": group_id, "cohort": cohort, "brand": brand, "model": model,
        "reference": "SRPD55" if cohort != "no_watch" else "",
        "label_status": "verified" if scorable else "unknown",
        "image_status": "accessible" if scorable else "inaccessible",
        "local_path": f"images/{case_id}.jpg", "sha256": "", "perceptual_hash": phash,
        "source_url": f"https://example.test/{listing_id}",
        "watch_present": "false" if cohort == "no_watch" else "true",
    }


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        fields = list(dict.fromkeys(FIELDS + [key for item in rows for key in item if key not in FIELDS]))
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def test_plan_is_deterministic_preserves_unknown_rows_and_adds_reserves(tmp_path):
    order = sorted(range(6), key=lambda i: hashlib.sha256(
        f"9\x1fshop\x1fp{i}\x1f\x1fag{i}".encode("utf-8")).hexdigest())
    rows = [row(f"a{i}", "shop", f"p{i}", f"ag{i}", scorable=i in order[3:]) for i in range(6)]
    rows += [row(f"u{i}", "negative_set", f"u{i}", f"ug{i}", "absent_model", brand="Citizen",
                 model="Promaster", scorable=True) for i in range(3)]
    rows += [row(f"n{i}", "negative_set", f"n{i}", f"ng{i}", "no_watch", brand="", model="",
                 scorable=True) for i in range(3)]
    source, out1, out2 = tmp_path / "frame.csv", tmp_path / "one.csv", tmp_path / "two.csv"
    rep1, rep2 = tmp_path / "one.json", tmp_path / "two.json"
    write_csv(source, rows)

    first = plan_frame(source, out1, rep1, seed=9, active_target=3, absent_target=2,
                       no_watch_target=2, calibration_fraction=0.5, required_retailers=["shop"])
    second = plan_frame(source, out2, rep2, seed=9, active_target=3, absent_target=2,
                        no_watch_target=2, calibration_fraction=0.5, required_retailers=["shop"])

    assert first["output_sha256"] == second["output_sha256"]
    assert len(list(csv.DictReader(out1.open(encoding="utf-8-sig")))) == len(rows)
    assert first["counts"]["retailers"]["shop"]["primary_draw_scorable_groups"] == 0
    assert first["counts"]["retailers"]["shop"]["reserve_extension_groups"] == 3
    assert first["counts"]["retailers"]["shop"]["final_scorable_groups"] == 3
    assert first["counts"]["retailers"]["shop"]["primary_unscorable_groups"] == 3
    assert first["missing_or_inaccessible_rows_retained"] == 3
    assert first["counts"]["cohorts"]["no_watch"]["final_scorable_groups"] == 2
    assert validate_frame(out1, rep1)["plan_report_hash_verified"] is True


def test_frame_validation_rejects_group_leakage_and_absent_model_gallery_overlap(tmp_path):
    rows = [row("a", "shop", "a", "shared"), row("b", "shop", "b", "shared")]
    source, output, report = tmp_path / "source.csv", tmp_path / "split.csv", tmp_path / "report.json"
    write_csv(source, rows)
    plan_frame(source, output, report, active_target=1, absent_target=1, no_watch_target=1,
               required_retailers=["shop"])
    data = list(csv.DictReader(output.open(encoding="utf-8-sig")))
    data[0]["benchmark_split"] = "gallery"
    data[1]["benchmark_split"] = "final_test"
    write_csv(output, data)
    with pytest.raises(ValueError, match="Group leakage"):
        validate_frame(output)

    rows = [row("g", "shop", "g", "g", "active_listing"),
                row("x", "negative_set", "x", "x", "absent_model", brand="Seiko", model="5 Sports")]
    write_csv(source, rows)
    plan_frame(source, output, report, active_target=1, absent_target=1, no_watch_target=1,
               required_retailers=["shop"])
    data = list(csv.DictReader(output.open(encoding="utf-8-sig")))
    for item in data:
        item["benchmark_split"] = "gallery"
    write_csv(output, data)
    with pytest.raises(ValueError, match="Absent-model cohort overlaps gallery"):
        validate_frame(output)


def test_plan_marks_missing_absence_evidence_not_ready(tmp_path):
    source, output, report = tmp_path / "source.csv", tmp_path / "split.csv", tmp_path / "report.json"
    write_csv(source, [row("x", "negative_set", "x", "x", "absent_model", brand="", model="", scorable=False)])
    result = plan_frame(source, output, report, absent_target=1, required_retailers=["shop"])
    absence = result["counts"]["absence_check"]
    assert absence["cannot_establish_for_missing_evidence"] is True
    assert result["ready"] is False
    assert validate_frame(output)["valid"] is True


def test_frozen_report_detects_manifest_mutation(tmp_path):
    source, output, report = tmp_path / "source.csv", tmp_path / "split.csv", tmp_path / "report.json"
    write_csv(source, [row("a", "shop", "a", "a")])
    plan_frame(source, output, report, active_target=1, required_retailers=["shop"])
    data = list(csv.DictReader(output.open(encoding="utf-8-sig")))
    data[0]["benchmark_split"] = "calibration"
    write_csv(output, data)
    with pytest.raises(ValueError, match="Frozen manifest hash"):
        validate_frame(output, report)


def test_cross_retailer_connected_group_stays_whole_and_uses_scorable_representative(tmp_path):
    shared = [
        row("shared-bad", "Shop A", "a-1", "same-stock-photo", scorable=False),
        row("shared-good", "Shop B", "b-1", "same-stock-photo", scorable=True),
    ]
    for item in shared:
        item["sha256"] = "shared-stock-image-checksum"
    shared += [row("absent", "negative_set", "absent", "absent", "absent_model",
                   brand="Citizen", model="Promaster", scorable=True)]
    shared += [row("no-watch", "negative_set", "no-watch", "no-watch", "no_watch",
                   brand="", model="", scorable=True)]
    source, output, report = tmp_path / "source.csv", tmp_path / "frame.csv", tmp_path / "report.json"
    write_csv(source, shared)

    result = plan_frame(source, output, report, active_target=1, absent_target=1, no_watch_target=1,
                        required_retailers=["Shop A", "Shop B"])

    rows = list(csv.DictReader(output.open(encoding="utf-8-sig")))
    active = [item for item in rows if item["group_id"] == "same-stock-photo"]
    assert {item["benchmark_split"] for item in active} == {"final_test"}
    assert sum(item["representative_case"] == "true" for item in active) == 1
    assert next(item for item in active if item["representative_case"] == "true")["case_id"] == "shared-good"
    roles = json.loads(active[0]["retailer_roles"])
    assert set(roles) == {"Shop A", "Shop B"}
    assert roles["Shop A"]["effective_split"] == roles["Shop B"]["effective_split"] == "final_test"
    assert result["counts"]["retailers"]["Shop A"]["primary_draw_denominator"] == 1
    assert result["counts"]["retailers"]["Shop B"]["primary_draw_denominator"] == 1
    assert result["counts"]["pooled"]["active_final_groups"] == 1
    assert result["connected_group_count"] == len({item["group_id"] for item in rows})
    assert result["ready"] is True
    assert result["counts"]["absence_check"]["external_gallery_checked"] is False
    assert "runtime or external" in result["counts"]["absence_check"]["caveat"]
    assert validate_frame(output)["valid"] is True


def test_default_readiness_requires_all_agreed_retailers_and_unscorable_negative_stays_frame_only(tmp_path):
    rows = [row("active", "SwissWatchExpo", "a", "a")]
    rows += [row("absent-a", "negative_set", "na", "na", "absent_model", scorable=False),
             row("absent-b", "negative_set", "nb", "nb", "absent_model", scorable=False),
             row("negative", "negative_set", "nn", "nn", "no_watch", brand="", model="", scorable=False)]
    source, output, report = tmp_path / "source.csv", tmp_path / "frame.csv", tmp_path / "report.json"
    write_csv(source, rows)

    result = plan_frame(source, output, report, active_target=1, absent_target=1, no_watch_target=1)

    assert result["ready"] is False
    assert set(result["rules"]["required_retailers"]) == {"SwissWatchExpo", "Jomashop", "Macy's"}
    output_rows = list(csv.DictReader(output.open(encoding="utf-8-sig")))
    assert all(item["benchmark_split"] != "calibration" for item in output_rows if item["cohort"] == "no_watch")
    assert all(item["benchmark_split"] != "calibration" for item in output_rows if item["cohort"] != "active_listing")
    assert result["counts"]["cohorts"]["absent_model"]["primary_draw_scorable_groups"] == 0


def test_no_watch_truth_requires_explicit_absence_and_verified_label(tmp_path):
    source, output, report = tmp_path / "source.csv", tmp_path / "frame.csv", tmp_path / "report.json"
    invalid = row("bad", "negative_set", "bad", "bad", "no_watch", brand="", model="", scorable=True)
    invalid["watch_present"] = "true"
    write_csv(source, [invalid])
    with pytest.raises(ValueError, match="watch_present=false"):
        plan_frame(source, output, report, required_retailers=["shop"])
