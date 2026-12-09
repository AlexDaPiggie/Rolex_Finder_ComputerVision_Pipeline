"""Check representative wire shapes without loading or downloading models."""
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from src.api import fast_app as fast, standard_app as main, watch_search_app as watch_search
from src.api.contracts import (
    ErrorResponse, FastHealth, FastRolexPrediction, LocalWatchResult,
    ProviderWatchResult, StandardHealth, StandardRolexPrediction, WatchHealth,
)


def assert_wire(model, payload):
    # exclude_unset is essential: absent optional fields must stay absent.
    if hasattr(model, "model_validate"):
        assert model.model_validate(payload).model_dump(exclude_unset=True) == payload
    else:
        assert model.parse_obj(payload).dict(exclude_unset=True) == payload


def image_bytes():
    image = BytesIO()
    Image.new("RGB", (8, 8), "white").save(image, format="PNG")
    return image.getvalue()


def test_rolex_contracts_preserve_optional_and_engine_specific_fields():
    no_watch = {"predicted_class": "No Watch Detected", "confidence": 0.0,
                "probabilities": {"daytona": 0.0}, "variant_candidates": [
                    {"id": "None", "display_name": "None", "score": 0.0, "reference_examples": None}]}
    assert_wire(StandardRolexPrediction, no_watch)
    assert_wire(FastRolexPrediction, {**no_watch, "timings_ms": {"total": 1.0}})
    assert_wire(StandardRolexPrediction, {"predicted_class": "daytona", "confidence": 0.8,
        "probabilities": {"daytona": 0.8}, "unknown_watch": True, "rolex_score": 0.3,
        "crop_info": {"reason": "detected"}, "steps": None})
    assert_wire(StandardHealth, {"status": "ok", "startup_timings_ms": {}})
    assert_wire(FastHealth, {"status": "ok", "container": "123", "startup_timings_ms": {}})
    assert_wire(ErrorResponse, {"detail": "Upload a readable image"})


def test_watch_contracts_cover_local_provider_and_degraded_health():
    for status, candidate in [("match", {"brand": "Omega", "model": "Seamaster"}),
                              ("no_match", None), ("no_watch", None)]:
        assert_wire(LocalWatchResult, {"provider": "local", "status": status, "candidate": candidate})
    assert_wire(ProviderWatchResult, {"provider": "watchid", "status": "no_confident_match",
        "detected": {"brand": None, "model": None}, "candidates": [], "experimental": True})
    assert_wire(WatchHealth, {"status": "degraded", "search_available": False,
                             "result_policy_ready": False, "encoder": "siglip"})


def test_contract_accepts_candidates():
    assert_wire(LocalWatchResult, {"provider": "local", "status": "candidates", "candidate": None,
                                   "candidates": [{"brand": "Omega", "model": "Seamaster", "reference": "1"}]})


def test_fast_route_no_watch_and_invalid_image_without_model_download(monkeypatch):
    class Encoder:
        def embed(self, images):
            return [None, None]

    class Identifier:
        def is_watch(self, embedding):
            return False

        def no_watch(self):
            return {"predicted_class": "No Watch Detected", "confidence": 0.0, "probabilities": {}}

    monkeypatch.setattr(fast, "load_models", lambda: (Encoder(), Identifier()))
    client = TestClient(fast.app)
    response = client.post("/predict", files={"file": ("image.png", image_bytes(), "image/png")})
    assert response.status_code == 200
    assert_wire(FastRolexPrediction, response.json())
    invalid = client.post("/predict", files={"file": ("bad.png", b"bad", "image/png")})
    assert invalid.status_code == 400
    assert_wire(ErrorResponse, invalid.json())


def test_fast_route_identifies_watch_without_model_download(monkeypatch):
    class Encoder:
        def embed(self, images):
            assert len(images) == 2
            return [None, None]

    class Identifier:
        def is_watch(self, embedding):
            return True

        def identify(self, embeddings):
            return {"predicted_class": "gmt_master", "confidence": 0.9,
                    "probabilities": {"gmt_master": 0.9}, "variant_status": "closest_known_matches",
                    "variant_candidates": []}

    monkeypatch.setattr(fast, "load_models", lambda: (Encoder(), Identifier()))
    response = TestClient(fast.app).post(
        "/predict", files={"file": ("image.png", image_bytes(), "image/png")})
    assert response.status_code == 200
    assert response.json()["model_name"] == "Gmt-Master"
    assert_wire(FastRolexPrediction, response.json())


def test_watch_search_http_maps_invalid_and_unavailable_inputs(monkeypatch):
    client = TestClient(watch_search.app)
    invalid = client.post("/identify", files={"file": ("bad.png", b"bad", "image/png")})
    assert invalid.status_code == 400
    assert_wire(ErrorResponse, invalid.json())
    monkeypatch.setattr(watch_search, "watchid_settings", lambda: None)
    unavailable = client.post("/identify", data={"mode": "watchid"},
                              files={"file": ("image.png", image_bytes(), "image/png")})
    assert unavailable.status_code == 503
    assert_wire(ErrorResponse, unavailable.json())


def test_applications_publish_distinct_contracts_without_initializing_models():
    for app, endpoint, schema in [(main.app, "/predict", "StandardRolexPrediction"),
                                  (fast.app, "/predict", "FastRolexPrediction"),
                                  (watch_search.app, "/identify", "LocalWatchResult")]:
        spec = app.openapi()
        assert endpoint in spec["paths"]
        assert schema in spec["components"]["schemas"]
