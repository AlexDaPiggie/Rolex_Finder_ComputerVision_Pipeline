from src.engines.fast import runtime as runtime
from pathlib import Path

from PIL import Image


def test_fast_models_load_and_warm_once(monkeypatch):
    calls = []

    class Encoder:
        def __init__(self, path, threads):
            calls.append(("encoder", path, threads))

        def embed(self, images):
            calls.append(("warmup", len(images)))

    class Identifier:
        def __init__(self, *paths):
            calls.append(("identifier", *paths))

    monkeypatch.setattr(runtime, "_models", None)
    monkeypatch.setattr(runtime, "ImageEncoder", Encoder)
    monkeypatch.setattr(runtime, "Identifier", Identifier)
    first = runtime.load_models()
    assert runtime.load_models() is first
    assert [call[0] for call in calls] == ["encoder", "identifier", "warmup"]
    assert calls[-1] == ("warmup", 2)


def test_fast_prediction_uses_both_views_and_preserves_no_watch():
    calls = []

    class Encoder:
        def embed(self, images):
            calls.append([image.size for image in images])
            return ["full", "crop"]

    class Identifier:
        def is_watch(self, embedding):
            assert embedding == "full"
            return False

        def no_watch(self):
            return {"predicted_class": "no_watch"}

    timings = {}
    result = runtime.predict_image(Image.new("RGB", (40, 20)), Encoder(), Identifier(), timings)
    assert result == {"predicted_class": "no_watch"}
    assert calls == [[(40, 20), (28, 14)]]
    assert {"embed", "identify"} <= timings.keys()


def test_fast_prediction_formats_identified_watch(monkeypatch):
    class Encoder:
        def embed(self, images):
            return ["full", "crop"]

    class Identifier:
        def is_watch(self, embedding):
            return True

        def identify(self, embeddings):
            assert embeddings == ["full", "crop"]
            return {"predicted_class": "submariner"}

    monkeypatch.setattr(runtime, "format_model_name", lambda result: "Submariner")
    assert runtime.predict_image(Image.new("RGB", (20, 20)), Encoder(), Identifier(), {}) == {
        "predicted_class": "submariner", "model_name": "Submariner"}


def test_fast_models_read_env_set_after_import(monkeypatch):
    seen = []

    class Encoder:
        def __init__(self, path, threads):
            seen.append((str(path), threads))

        def embed(self, images):
            pass

    monkeypatch.setattr(runtime, "_models", None)
    monkeypatch.setattr(runtime, "ImageEncoder", Encoder)
    monkeypatch.setattr(runtime, "Identifier", lambda *paths: object())
    monkeypatch.setenv("SIGLIP_ONNX", "/later/vision.onnx")
    monkeypatch.setenv("ORT_THREADS", "2")
    runtime.load_models()
    assert seen == [(str(Path("/later/vision.onnx")), 2)]
