import csv
import json

import numpy as np
from PIL import Image
import pytest

from src.evaluation.benchmark_frame import plan_frame
from src.evaluation import run_retailer_watch_benchmark as runner


def write_source(path, rows, fields=None):
    fields = fields or list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


class FakePhoto:
    brand = "Omega"
    model = "Seamaster"
    reference = "210.30"


class FakeIndex:
    encoder_id = "fake-cpu-encoder"
    min_similarity = 0.84
    rows = [FakePhoto()]

    def rank(self, embeddings, limit):
        self.embeddings = np.asarray(embeddings)
        return [(FakePhoto(), 0.93)]


class FakeEncoder:
    def embed(self, images):
        return np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)


def patch_models(monkeypatch, index):
    monkeypatch.setattr(runner.WatchIndex, "load", lambda path: index)
    monkeypatch.setattr(runner, "make_encoder", lambda encoder_id: FakeEncoder())


def test_heldout_requires_matching_frozen_report_and_scores_representative(tmp_path, monkeypatch):
    image_path = tmp_path / "watch.jpg"
    Image.new("RGB", (32, 32), "white").save(image_path)
    source = tmp_path / "source.csv"
    fields = ["case_id", "retailer", "listing_id", "group_id", "cohort", "brand", "model",
              "reference", "label_status", "image_status", "local_path", "source_url", "scorable"]
    write_source(source, [dict(case_id="q1", retailer="Shop", listing_id="listing-1", group_id="g1",
                               cohort="active_listing", brand="Omega", model="Seamaster", reference="210.30",
                               label_status="verified", image_status="accessible", local_path=str(image_path),
                               source_url="https://shop.test/item", scorable="true")], fields)
    frozen, report, index_path = tmp_path / "frozen.csv", tmp_path / "plan.json", tmp_path / "index.npz"
    plan_frame(source, frozen, report, active_target=1, required_retailers=("Shop",))
    index_path.write_bytes(b"synthetic index bytes")
    fake_index = FakeIndex()
    patch_models(monkeypatch, fake_index)
    monkeypatch.setattr(runner, "_run_detection", lambda image: (True, [2, 2, 20, 20], 0.9))

    cases, metadata = runner.run_manifest(frozen, index_path, tmp_path / "cases.json", split="heldout",
                                          report_path=report, root=tmp_path, pool_views=True, detect=True)

    assert len(cases) == 1
    assert cases[0]["split"] == "heldout" and cases[0]["cohort"] == "known"
    assert cases[0]["candidates"][0]["rank"] == 1
    assert cases[0]["candidates"][0]["reference"] == "210.30"
    assert cases[0]["watch_detected"] is True
    assert cases[0]["detection_iou"] is None  # no annotated box was fabricated
    assert fake_index.embeddings.shape == (1, 2)
    assert metadata["frozen_frame_validation"]["plan_report_hash_verified"] is True
    assert metadata["index_sha256"]
    assert metadata["index_bytes"] == index_path.stat().st_size
    assert metadata["query_throughput_per_second"] > 0
    assert "process_rss_after_model_load_bytes" in metadata
    assert json.loads((tmp_path / "cases.json.meta.json").read_text())["thresholds_tuned"] is False


def test_explicit_development_csv_keeps_blocked_rows_and_uses_one_case_per_group(tmp_path, monkeypatch):
    source = tmp_path / "development.csv"
    write_source(source, [
        {"case_id": "blocked", "retailer": "Shop", "listing_id": "1", "group_id": "same",
         "cohort": "active_listing", "benchmark_split": "calibration", "local_path": "missing.jpg",
         "brand": "Omega", "model": "Seamaster", "reference": "210.30", "label_status": "verified",
         "image_status": "inaccessible", "representative_case": "true"},
        {"case_id": "copy", "retailer": "Shop", "listing_id": "2", "group_id": "same",
         "cohort": "active_listing", "benchmark_split": "calibration", "local_path": "other.jpg",
         "brand": "Omega", "model": "Seamaster", "reference": "210.30", "label_status": "verified",
         "image_status": "accessible", "representative_case": "false"},
    ])
    index_path = tmp_path / "index.npz"
    index_path.write_bytes(b"fake")
    patch_models(monkeypatch, FakeIndex())

    cases, metadata = runner.run_manifest(source, index_path, tmp_path / "dev-cases.json",
                                          split="development", root=tmp_path)

    assert len(cases) == 1
    assert cases[0]["id"] == "blocked"
    assert cases[0]["run_error"] == "inaccessible_local_file: " + str(tmp_path / "missing.jpg")
    assert cases[0]["candidates"] == []
    assert metadata["failed_or_blocked_queries"] == 1
    assert metadata["timings_ms"]["query_total_ms"]["count"] == 0


def test_heldout_rejects_missing_or_mismatched_report(tmp_path):
    manifest = tmp_path / "heldout.csv"
    write_source(manifest, [])
    index = tmp_path / "index.npz"
    index.write_bytes(b"index")
    with pytest.raises(ValueError, match="matching frozen report"):
        runner.run_manifest(manifest, index, tmp_path / "out.json", split="heldout")


def test_box_iou_validates_xyxy_geometry():
    assert runner.intersection_over_union([0, 0, 10, 10], [5, 5, 15, 15]) == pytest.approx(1 / 7)
    assert runner.intersection_over_union([0, 0, 0, 10], [0, 0, 2, 2]) is None
