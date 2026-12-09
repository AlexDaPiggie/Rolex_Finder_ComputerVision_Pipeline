from io import BytesIO

import pytest
from fastapi import HTTPException, UploadFile
from PIL import Image

from src.api import watch_search_app as watch_search
from src.engines.watch_search.watchid import WatchIDError, normalize_scan
from src.evaluation.evaluate_broad_watch_search import evaluate


def payload():
    return {"status": "success", "results": {
        "detected_brand": "Omega", "detected_model": "3510.50.00", "detected_collection": "Speedmaster",
        "similar_models": [
            {"reference": "3510.50.00", "image": "https://catalog.example/3510.jpg", "similarity": .91},
            {"reference": "3539.50.00", "image": "https://catalog.example/3539.jpg", "similarity": .89},
        ],
    }}


def test_provider_keeps_reference_image_and_model_associated():
    first, second = normalize_scan(payload())["candidates"]
    assert (first["brand"], first["model"], first["reference"]) == ("Omega", "Speedmaster", "3510.50.00")
    assert first["photo"]["src"].endswith("/3510.jpg")
    assert second["brand"] is None and second["model"] is None
    assert second["photo"]["src"].endswith("/3539.jpg")


def test_business_example_does_not_turn_a_model_name_into_a_reference():
    data = payload()
    data["results"]["detected_model"] = "Speedmaster Date"
    data["results"]["similar_models"] = [{"reference": "3510.50.00", "image": "javascript:alert(1)"}]
    result = normalize_scan(data)
    assert result["detected"]["model"] == "Speedmaster Date"
    assert result["candidates"][0]["reference"] == "3510.50.00"
    assert result["candidates"][0]["photo"] is None


@pytest.mark.parametrize("should_fail", [False, True])
def test_explicit_watchid_scan_strips_metadata_and_revokes_link(monkeypatch, should_fail):
    monkeypatch.setenv("WATCHID_API_KEY", "test")
    monkeypatch.setenv("WATCHID_PUBLIC_ORIGIN", "https://finder.example")
    seen = []

    def fake_scan(url, key, endpoint):
        token = url.rsplit("/", 1)[1]
        seen.append(token)
        response = watch_search.provider_image(token)
        assert response.headers["cache-control"] == "no-store"
        with Image.open(BytesIO(response.body)) as relayed:
            assert not relayed.getexif()
        if should_fail:
            raise WatchIDError("provider error")
        return normalize_scan(payload())

    def local_unavailable():
        raise HTTPException(503)

    monkeypatch.setattr(watch_search, "runtime", local_unavailable)
    monkeypatch.setattr(watch_search, "scan", fake_scan)
    photo = BytesIO()
    image = Image.new("RGB", (40, 40))
    exif = Image.Exif()
    exif[270] = "private data"
    image.save(photo, "JPEG", exif=exif)
    photo.seek(0)
    if should_fail:
        with pytest.raises(HTTPException) as error:
            watch_search.identify(UploadFile(photo), mode="watchid")
        assert error.value.status_code == 502
    else:
        assert watch_search.identify(UploadFile(photo), mode="watchid")["provider"] == "watchid"
    with pytest.raises(HTTPException) as error:
        watch_search.provider_image(seen[0])
    assert error.value.status_code == 404


def test_evaluation_counts_abstention_and_refuses_cross_split_groups():
    case = {"id": "one", "split": "validation", "group": "a", "brand": "Omega", "reference": "3510.50.00",
            "response": payload()}
    report = evaluate([case], "validation", .85, .03)["overall"]
    assert report["exact_top1"] == 1
    assert report["accepted"] == 0
    assert evaluate([case], "validation", .85, .01)["overall"]["accepted_precision"] == 1
    with pytest.raises(ValueError, match="both splits"):
        evaluate([case, {**case, "id": "two", "split": "test"}], "validation", .85, .01)


def test_relay_expires_entries_and_enforces_capacity(monkeypatch):
    monkeypatch.setattr(watch_search, "relay", {"expired": (5, b"old"), "active": (20, b"new")})
    monkeypatch.setattr(watch_search, "monotonic", lambda: 10)
    monkeypatch.setattr(watch_search, "RELAY_CAPACITY", 1)
    with pytest.raises(HTTPException) as expired:
        watch_search.provider_image("expired")
    assert (expired.value.status_code, expired.value.detail) == (404, "Image unavailable")
    with pytest.raises(HTTPException) as busy:
        watch_search.search_watchid(Image.new("RGB", (8, 8)), ("key", "https://example.test", "endpoint"))
    assert (busy.value.status_code, busy.value.detail) == (503, "Broad search is busy")
    assert list(watch_search.relay) == ["active"]
