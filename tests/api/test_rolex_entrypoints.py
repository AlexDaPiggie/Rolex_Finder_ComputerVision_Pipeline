import torch
from io import BytesIO
from fastapi.testclient import TestClient
from PIL import Image

from src.api import fast, main, rolex_fast, rolex_standard
from src.inference.rolex_classifier import build_eval_transform, create_model
from src.training.dataset import build_transforms
from src.training.models import create_model as training_create_model


def test_legacy_api_imports_resolve_to_capability_entrypoints():
    assert main is rolex_standard
    assert fast is rolex_fast
    assert main.app is rolex_standard.app
    assert fast.app is rolex_fast.app


def test_training_and_inference_share_classifier_and_eval_preprocessing():
    assert training_create_model is create_model
    image = Image.new("RGB", (37, 19), (100, 150, 200))
    assert torch.equal(build_transforms(train=False)(image), build_eval_transform()(image))


def test_fast_route_loads_before_decode_and_maps_invalid_upload(monkeypatch):
    calls = []
    monkeypatch.setattr(rolex_fast, "load_models", lambda: calls.append("load") or (object(), object()))
    monkeypatch.setattr(rolex_fast, "predict_image", lambda *args: calls.append("predict") or {"predicted_class": "test"})
    client = TestClient(rolex_fast.app)
    response = client.post("/predict", files={"file": ("bad.jpg", b"bad", "image/jpeg")})
    assert response.status_code == 400
    assert response.json() == {"detail": "There's something wrong with the uploaded image"}
    assert calls == ["load"]

    image = BytesIO()
    Image.new("RGB", (20, 20)).save(image, "JPEG")
    response = client.post("/predict", files={"file": ("watch.jpg", image.getvalue(), "image/jpeg")})
    assert response.status_code == 200
    assert response.json()["predicted_class"] == "test"
    assert {"decode", "total"} <= response.json()["timings_ms"].keys()
    assert calls == ["load", "load", "predict"]


def test_predict_rejects_empty_upload():
    response = TestClient(rolex_standard.app).post("/predict", files={"file": ("e.jpg", b"", "image/jpeg")})
    assert response.status_code == 400


def test_predict_rejects_oversize():
    from src.api.image_upload import MAX_BYTES

    body = b"0" * (MAX_BYTES + 1)
    response = TestClient(rolex_standard.app).post("/predict", files={"file": ("big.jpg", body, "image/jpeg")})
    assert response.status_code == 413


def test_predict_is_sync_handler():
    import inspect

    assert not inspect.iscoroutinefunction(rolex_standard.predict)


def test_no_watch_lists_model_families(monkeypatch):
    monkeypatch.setattr(rolex_standard, "crop_watch_stages", lambda image: (image, {"reason": "no_watch_detected"}, {}))
    monkeypatch.setattr(rolex_standard, "family_names", lambda: ["a", "b"])
    image = BytesIO()
    Image.new("RGB", (20, 20)).save(image, "JPEG")
    response = TestClient(rolex_standard.app).post("/predict", files={"file": ("w.jpg", image.getvalue(), "image/jpeg")})
    assert response.status_code == 200
    assert response.json()["probabilities"] == {"a": 0.0, "b": 0.0}
