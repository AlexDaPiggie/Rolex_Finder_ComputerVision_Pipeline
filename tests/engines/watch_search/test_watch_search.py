from io import BytesIO

import numpy as np
import pytest
from fastapi import HTTPException, UploadFile
from PIL import Image

from src.api import watch_search_app as watch_search
from src.engines.watch_search.index import GALLERY, GalleryPhoto, WatchIndex, catalog_photos


def test_global_search_is_unique_by_brand_and_reference_and_preserves_photo_identity(tmp_path):
    def row(brand, reference, dial):
        return GalleryPhoto(brand, "Model", reference, dial, {"src": f"/{dial}.jpg"})

    rows = [
        row("Rolex", "6536", "black"),
        row("Rolex", "6536/1", "black-alt"),
        row("Casio", "6536", "blue"),
        row("Casio", "6536", "silver"),
    ]
    index = WatchIndex(rows, [[1, 0], [1, .1], [0, 1], [.1, 1]], "test")
    path = tmp_path / "index.npz"
    index.save(path)
    result = WatchIndex.load(path).search([[0, 1]])
    assert [(item["brand"], item["reference"]) for item in result["candidates"]] == [
        ("Casio", "6536"), ("Rolex", "6536/1"), ("Rolex", "6536"),
    ]
    assert result["candidates"][0]["configuration"] == "blue"
    assert result["candidates"][0]["photo"]["src"] == "/blue.jpg"


def test_pilot_catalog_uses_existing_photos_with_attribution():
    rows = list(catalog_photos(include_legacy_rolex=False))
    assert {row.brand for row in rows} >= {"Rolex", "Omega", "Casio", "Citizen", "Seiko"}
    for row in rows:
        assert row.photo["license_url"].startswith("https://creativecommons.org/")
        assert (GALLERY / row.photo["src"].lstrip("/")).is_file()


def test_identify_returns_an_unknown_and_rejects_invalid_upload(monkeypatch):
    row = GalleryPhoto("Citizen", "Promaster", "NY0040-09EE", None, {"src": "/citizen.jpg"})
    index = WatchIndex([row], [[1, 0]], "test")

    class Encoder:
        def embed(self, views):
            assert len(views) == 2
            return np.array([[0, 1], [0, 1]])

    monkeypatch.setattr(watch_search, "runtime", lambda: (index, Encoder()))
    monkeypatch.setattr(watch_search, "has_watch", lambda image: True)
    monkeypatch.setattr(watch_search, "load_result_policy", lambda index: {
        "levels": {level: {"enabled": False, "threshold": None}
                   for level in ("brand", "model", "reference")}
    })
    image = BytesIO()
    Image.new("RGB", (60, 60), "#ccbbaa").save(image, "JPEG")
    response = watch_search.identify(UploadFile(BytesIO(image.getvalue()), filename="query.jpg"))
    assert response == {"status": "no_match", "provider": "local", "candidate": None}
    with pytest.raises(HTTPException) as invalid:
        watch_search.identify(UploadFile(BytesIO(b"bad"), filename="bad.txt"))
    assert invalid.value.status_code == 400
    monkeypatch.setattr("src.api.shared.MAX_BYTES", 2)
    with pytest.raises(HTTPException) as oversized:
        watch_search.identify(UploadFile(BytesIO(image.getvalue()), filename="big.jpg"))
    assert oversized.value.status_code == 413


def test_identify_returns_at_most_one_gated_candidate_from_one_catalog_record(monkeypatch):
    row = GalleryPhoto("Citizen", "Promaster", "NY0040-09EE", "Black dial", {
        "src": "/citizen.jpg", "source_url": "https://example.test/watch",
        "credit": "Example", "license": "CC BY", "license_url": "https://creativecommons.org/licenses/by/4.0/",
    })
    index = WatchIndex([row], [[1, 0]], "test")

    class Encoder:
        def embed(self, views):
            return np.array([[1, 0], [1, 0]])

    policy = {"levels": {level: {"enabled": True, "threshold": 0.8}
                         for level in ("brand", "model", "reference")}}
    monkeypatch.setattr(watch_search, "runtime", lambda: (index, Encoder()))
    monkeypatch.setattr(watch_search, "has_watch", lambda image: True)
    monkeypatch.setattr(watch_search, "load_result_policy", lambda index: policy)
    image = BytesIO()
    Image.new("RGB", (60, 60), "#ccbbaa").save(image, "JPEG")

    response = watch_search.identify(UploadFile(BytesIO(image.getvalue()), filename="query.jpg"))

    assert response["status"] == "match"
    assert response["provider"] == "local"
    assert response["candidate"]["reference"] == "NY0040-09EE"
    assert response["candidate"]["photo"]["source_url"] == "https://example.test/watch"
    assert "candidates" not in response


def test_no_watch_skips_catalog_policy_and_has_distinct_result(monkeypatch):
    monkeypatch.setattr(watch_search, "runtime", lambda: pytest.fail("runtime should not load for no-watch"))
    monkeypatch.setattr(watch_search, "has_watch", lambda image: False)
    image = BytesIO()
    Image.new("RGB", (60, 60), "#ccbbaa").save(image, "JPEG")

    response = watch_search.search_local(Image.open(BytesIO(image.getvalue())), None, None)

    assert response == {"status": "no_watch", "provider": "local", "candidate": None}


@pytest.mark.parametrize(("failure", "detail"), [
    ("detection", "Watch detection is unavailable"),
    ("policy", "Watch search policy is unavailable"),
    ("ranking", "Watch search is unavailable"),
])
def test_local_search_maps_service_failures_to_http(monkeypatch, failure, detail):
    def fail(*args, **kwargs):
        raise ValueError("unavailable")

    monkeypatch.setattr(watch_search, "has_watch", fail if failure == "detection" else lambda _: True)
    monkeypatch.setattr(watch_search, "load_result_policy", fail if failure == "policy" else lambda _: {})
    encoder = type("Encoder", (), {"embed": staticmethod(fail)})()
    with pytest.raises(HTTPException) as error:
        watch_search.search_local(Image.new("RGB", (20, 20)), None, encoder)
    assert (error.value.status_code, error.value.detail) == (503, detail)


def test_result_policy_requires_passing_release_gates_and_bound_evidence():
    index_hash = "a" * 64
    policy = {
        "version": 1, "target_precision": 0.95, "development_queries": 20,
        "note": "Frozen scorecard", "index_sha256": index_hash,
        "pooling_options": watch_search.POOLING_OPTIONS,
        "levels": {level: {"enabled": False, "threshold": None, "accepted": 0,
                            "correct": 0, "false_accepts": 0, "target_precision": 0.95,
                            "gate": "point precision"}
                   for level in ("brand", "model", "reference")},
        "release_gates": {"release_ready": True, "measured_gates_met": True,
                           "source_access_verified": True},
        "release_evidence": {key: "b" * 64 for key in (
            "development_output_sha256", "heldout_output_sha256", "manifest_sha256",
            "source_access_report_sha256")},
    }
    policy["release_evidence"]["index_sha256"] = index_hash

    assert watch_search.validate_result_policy(policy, index_hash) is policy
    policy["release_gates"]["release_ready"] = False
    with pytest.raises(ValueError, match="passing release scorecard"):
        watch_search.validate_result_policy(policy, index_hash)


def test_health_reports_degraded_until_a_bound_policy_is_ready(monkeypatch):
    index = type("Index", (), {"encoder_id": "test"})()

    def missing_policy(index):
        raise ValueError("policy missing")

    monkeypatch.setattr(watch_search, "runtime", lambda: (index, object()))
    monkeypatch.setattr(watch_search, "load_result_policy", missing_policy)

    assert watch_search.health() == {
        "status": "degraded", "search_available": False,
        "result_policy_ready": False, "encoder": "test",
    }

    monkeypatch.setattr(watch_search, "load_result_policy", lambda index: {"version": 1})
    assert watch_search.health()["search_available"] is True


def test_catalog_photos_skips_unknown_variant(monkeypatch, tmp_path):
    import json
    from src.engines.watch_search import index as ws
    from pathlib import Path

    names = json.loads((ws.ASSETS / "rolex_variants.json").read_text(encoding="utf-8"))
    known = next(v["id"] for items in names.values() for v in items)
    photo = {"file": "a.jpg", "gallery": None, "page": "p", "credit": "c"}
    matches = tmp_path / "assets/referencePhotoMatches.json"
    matches.parent.mkdir(parents=True)
    matches.write_text(json.dumps({"no_such_variant": {"1": [photo]}, known: {"2": [photo]}}), encoding="utf-8")
    seed = tmp_path / "seed.json"
    real_assets = ws.ASSETS
    seed.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(ws, "ASSETS", tmp_path / "assets")
    (tmp_path / "assets/rolex_variants.json").write_text((real_assets / "rolex_variants.json").read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(ws, "SEED_CATALOG", seed)
    rows = list(ws.catalog_photos())
    assert [row.reference for row in rows] == ["2"]


def _random_index(storage_dtype=None, n=500):
    rng = np.random.default_rng(0)
    vectors = rng.normal(size=(n, 768)).astype(np.float32)
    rows = [GalleryPhoto("B", "M", f"ref{i}", None, {"source_url": "u"}) for i in range(n)]
    kwargs = {} if storage_dtype is None else {"storage_dtype": storage_dtype}
    return WatchIndex(rows, vectors, "stub", **kwargs), vectors


def test_float16_index_round_trips_and_ranks_like_float32(tmp_path):
    full, vectors = _random_index()
    half, _ = _random_index("float16")
    query = vectors[7:8]
    expected = [row.reference_key for row, _ in full.rank(query, 5)]
    assert [row.reference_key for row, _ in half.rank(query, 5)] == expected
    half.save(tmp_path / "i.npz")
    loaded = WatchIndex.load(tmp_path / "i.npz")
    assert loaded.storage_dtype == "float16"
    assert loaded.vectors.dtype == np.float16
    assert [row.reference_key for row, _ in loaded.rank(query, 5)] == expected


def test_float16_file_is_about_half_the_size(tmp_path):
    full, _ = _random_index()
    half, _ = _random_index("float16")
    full.save(tmp_path / "full.npz")
    half.save(tmp_path / "half.npz")
    assert (tmp_path / "half.npz").stat().st_size < 0.65 * (tmp_path / "full.npz").stat().st_size


def test_old_index_without_dtype_key_loads_as_float32(tmp_path):
    full, _ = _random_index(n=5)
    full.save(tmp_path / "i.npz")
    assert WatchIndex.load(tmp_path / "i.npz").storage_dtype == "float32"


from src.engines.watch_search.local_search import search as local_search_fn
from src.engines.watch_search.policy import decide_result


def _ranked(score, n=4):
    return [{"brand": f"B{i % 2}", "model": f"M{i}", "reference": f"R{i}", "similarity": score, "rank": i + 1,
             "photo": {"source_url": "u"}} for i in range(n)]


GATES_OFF = {"levels": {level: {"enabled": False, "threshold": None} for level in ("brand", "model", "reference")},
             "candidate_floor": 0.5}


def test_candidates_state_between_floor_and_gates():
    result = decide_result(_ranked(0.55), GATES_OFF)
    assert result["status"] == "candidates"
    assert result["candidate"] is None
    assert len(result["candidates"]) == 3
    assert len({(c["brand"], c["reference"]) for c in result["candidates"]}) == 3
    assert all(set(c) <= {"brand", "model", "reference"} for c in result["candidates"])


def test_below_floor_is_no_match():
    assert decide_result(_ranked(0.45), GATES_OFF) == {"status": "no_match", "candidate": None}


def test_missing_floor_never_gives_candidates():
    policy = {"levels": GATES_OFF["levels"]}
    assert decide_result(_ranked(0.9), policy) == {"status": "no_match", "candidate": None}


def test_absent_reference_never_returns_reference_field_when_gate_fails():
    policy = {"candidate_floor": 0.5, "levels": {
        "brand": {"enabled": True, "threshold": 0.6},
        "model": {"enabled": False, "threshold": None},
        "reference": {"enabled": False, "threshold": None}}}
    result = decide_result(_ranked(0.7), policy)
    assert result["status"] == "match"
    assert "reference" not in result["candidate"] and "model" not in result["candidate"]


def _valid_policy(target):
    index_hash = "a" * 64
    policy = {
        "version": 1, "target_precision": target, "development_queries": 20,
        "note": "Frozen scorecard", "index_sha256": index_hash,
        "pooling_options": watch_search.POOLING_OPTIONS,
        "levels": {level: {"enabled": False, "threshold": None, "accepted": 0, "correct": 0,
                            "false_accepts": 0, "target_precision": target, "gate": "point precision"}
                   for level in ("brand", "model", "reference")},
        "release_gates": {"release_ready": True, "measured_gates_met": True, "source_access_verified": True},
        "release_evidence": {key: "b" * 64 for key in (
            "development_output_sha256", "heldout_output_sha256", "manifest_sha256", "source_access_report_sha256")},
    }
    policy["release_evidence"]["index_sha256"] = index_hash
    return policy, index_hash


def test_policy_accepts_090_target_and_candidate_floor():
    policy, index_hash = _valid_policy(0.90)
    policy["candidate_floor"] = 0.4
    assert watch_search.validate_result_policy(policy, index_hash) is policy


@pytest.mark.parametrize("target", [0.4, 1.01])
def test_policy_rejects_target_outside_range(target):
    policy, index_hash = _valid_policy(target)
    with pytest.raises(ValueError, match="target precision"):
        watch_search.validate_result_policy(policy, index_hash)


@pytest.mark.parametrize("floor", [1.5, float("nan"), True])
def test_policy_rejects_bad_candidate_floor(floor):
    policy, index_hash = _valid_policy(0.90)
    policy["candidate_floor"] = floor
    with pytest.raises(ValueError, match="candidate_floor"):
        watch_search.validate_result_policy(policy, index_hash)


def test_enabled_level_is_held_to_the_policy_target():
    policy, index_hash = _valid_policy(0.90)
    policy["levels"]["brand"].update(enabled=True, threshold=0.5, accepted=10, correct=9, false_accepts=1,
                                      precision=0.9)
    assert watch_search.validate_result_policy(policy, index_hash) is policy
    policy["levels"]["brand"].update(correct=8, false_accepts=2, precision=0.8)
    with pytest.raises(ValueError, match="below target"):
        watch_search.validate_result_policy(policy, index_hash)


def test_search_handles_one_by_four_thousand_image():
    class Encoder:
        def embed(self, images):
            return np.array([[1.0, 0.0]] * len(images))

    index = WatchIndex([GalleryPhoto("Omega", "Sea", "1", None, {"source_url": "u"})], [[1, 0]], "stub")
    result = local_search_fn(Image.new("RGB", (4000, 1)), index, Encoder(), has_watch=lambda _: True,
                             load_policy=lambda _: GATES_OFF)
    assert result["status"] == "candidates"
    assert result["candidates"] == [{"brand": "Omega", "model": "Sea", "reference": "1"}]
    assert "candidate" in result and result["candidate"] is None


def test_search_result_never_exposes_private_fields():
    class Encoder:
        def embed(self, images):
            return np.array([[1.0, 0.0]] * len(images))

    row = GalleryPhoto("Omega", "Sea", "1", None,
                       {"source_url": "https://shop/1", "retailer": "shop", "local_path": "C:/secret/a.jpg"})
    policy = {"candidate_floor": 0.5, "levels": {level: {"enabled": True, "threshold": 0.5}
                                                  for level in ("brand", "model", "reference")}}
    result = local_search_fn(Image.new("RGB", (40, 40)), WatchIndex([row], [[1, 0]], "stub"), Encoder(),
                             has_watch=lambda _: True, load_policy=lambda _: policy)
    assert result["status"] == "match"
    assert result["candidate"]["photo"] == {"source_url": "https://shop/1"}
    assert "secret" not in str(result) and "retailer" not in str(result)


def test_policy_without_source_grants_needs_explicit_research_only_flag():
    policy, index_hash = _valid_policy(0.90)
    policy["release_gates"]["source_access_verified"] = False
    with pytest.raises(ValueError, match="passing release scorecard"):
        watch_search.validate_result_policy(policy, index_hash)
    policy["research_only"] = True
    assert watch_search.validate_result_policy(policy, index_hash) is policy
    policy["research_only"] = "yes"
    with pytest.raises(ValueError, match="research_only"):
        watch_search.validate_result_policy(policy, index_hash)


def test_research_only_policy_needs_no_source_report_hash():
    policy, index_hash = _valid_policy(0.90)
    policy["release_gates"]["source_access_verified"] = False
    policy["research_only"] = True
    del policy["release_evidence"]["source_access_report_sha256"]
    assert watch_search.validate_result_policy(policy, index_hash) is policy
    policy["research_only"] = False
    with pytest.raises(ValueError):
        watch_search.validate_result_policy(policy, index_hash)
