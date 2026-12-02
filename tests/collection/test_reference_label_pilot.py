import json

from PIL import Image

from src.collection import reference_label_pilot as pilot
from src.collection.label_pilot import write_rows
from src.collection.reference_label_pilot import (
    EVIDENCE_FIELDS,
    TRUTH_FIELDS,
    evidence_label,
    report,
)


def test_only_reviewed_exact_image_source_counts():
    url = "https://example.com/catalog/one"
    row = {"page_url": url, "brand": "Seiko", "reference": "6138-0040",
           "reviewed": "yes", "source_kind": "manufacturer"}
    page = {"url": url, "partialMatchingImages": [{"url": "https://example.com/image.jpg"}]}
    assert evidence_label({"pagesWithMatchingImages": [page]}, [row]) == {}
    page["fullMatchingImages"] = page["partialMatchingImages"]
    assert evidence_label({"pagesWithMatchingImages": [page]}, [row]) == row
    assert evidence_label({"pagesWithMatchingImages": [page]},
                          [row, dict(row, reference="6138-0041")]) == {}


def test_report_measures_correction_and_excludes_provisional_control(tmp_path):
    cases = [dict(case_id=case_id, group="control", image_url="https://example.com/image.jpg")
             for case_id in ("known", "provisional")]
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    url = "https://example.com/catalog/one"
    expected = {"brand": "Seiko", "reference": "6138-0040"}
    write_rows(tmp_path / "control_labels.csv",
               [dict(expected, case_id="known", source_url=url, reviewed="yes"),
                dict(expected, case_id="provisional", source_url=url, reviewed="")], TRUTH_FIELDS)
    write_rows(tmp_path / "source_evidence.csv",
               [dict(expected, case_id="known", page_url=url, reviewed="yes",
                     source_kind="manufacturer")], EVIDENCE_FIELDS)
    for provider, result in (
        ("watchid", {"candidates": [dict(expected, reference="6138-0041"), expected]}),
        ("vision", {"pagesWithMatchingImages": [{"url": url, "fullMatchingImages": [{}]}]}),
    ):
        directory = tmp_path / provider
        directory.mkdir()
        (directory / "known.json").write_text(json.dumps(result))
    report(tmp_path)
    summary = json.loads((tmp_path / "comparison.json").read_text())["summary"]
    assert summary["reviewed_controls"] == 1
    assert summary["metrics"]["watchid"]["wrong"] == 1
    assert summary["metrics"]["combined"]["correct"] == 1


def test_vision_retries_and_resumes_after_photo_error(tmp_path, monkeypatch):
    image_path = tmp_path / "watch.jpg"
    Image.new("RGB", (20, 20)).save(image_path)
    url = "https://upload.wikimedia.org/watch.jpg"
    (tmp_path / "cases.json").write_text(json.dumps([
        {"case_id": case_id, "image_url": url} for case_id in ("saved", "failed", "next")
    ]))
    (tmp_path / "vision").mkdir()
    (tmp_path / "vision/saved.json").write_text('{"existing": true}')
    payloads = []

    def detect(session, image):
        payloads.append(image)
        if len(payloads) <= 3:
            raise pilot.VisionImageError(14)
        return {"webEntities": []}

    monkeypatch.setattr(pilot, "vision_client", object)
    monkeypatch.setattr(pilot, "commons_image_paths", lambda: {url: image_path})
    monkeypatch.setattr(pilot, "web_detection", detect)
    monkeypatch.setattr(pilot.time, "sleep", lambda seconds: None)
    assert pilot.run(tmp_path, ["vision"], None) == 1
    assert len(payloads) == 4
    assert all("content" in image for image in payloads)
    assert (tmp_path / "vision/saved.json").read_text() == '{"existing": true}'
    assert not (tmp_path / "vision/failed.json").exists()
    assert (tmp_path / "vision/next.json").is_file()
    assert pilot.run(tmp_path, ["vision"], None) == 0
    assert len(payloads) == 5
    assert (tmp_path / "vision/failed.json").is_file()
