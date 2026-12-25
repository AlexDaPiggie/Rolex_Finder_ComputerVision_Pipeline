from src.engines.fast import runtime as runtime
from pathlib import Path

from PIL import Image


class NoBox:
    """A detector that is not sure about any watch."""
    def __init__(self, *args):
        pass

    def find(self, image):
        return None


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
    monkeypatch.setattr(runtime, "WatchDetector", NoBox)
    first = runtime.load_models()
    assert runtime.load_models() is first
    assert [call[0] for call in calls] == ["encoder", "identifier", "warmup"]
    assert calls[-1] == ("warmup", 3)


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
    result = runtime.predict_image(Image.new("RGB", (40, 20)), NoBox(), Encoder(), Identifier(), timings)
    assert result == {"predicted_class": "no_watch"}
    assert calls == [[(40, 20), (28, 14)]]
    assert {"find_watch", "embed", "identify"} <= timings.keys()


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
    assert runtime.predict_image(Image.new("RGB", (20, 20)), NoBox(), Encoder(), Identifier(), {}) == {
        "predicted_class": "submariner", "model_name": "Submariner", "watch_crop": None}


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
    monkeypatch.setattr(runtime, "WatchDetector", NoBox)
    monkeypatch.setenv("SIGLIP_ONNX", "/later/vision.onnx")
    monkeypatch.setenv("ORT_THREADS", "2")
    runtime.load_models()
    assert seen == [(str(Path("/later/vision.onnx")), 2)]


def test_small_watch_is_identified_from_a_full_size_crop():
    calls = []

    class Detector:
        def find(self, image):
            calls.append(("find", image.size))
            return 0.5, 0.25, 0.6, 0.35

    class Encoder:
        def embed(self, images):
            calls.append(("embed", [image.size for image in images]))
            return ["whole", "watch", "centre"]

    class Identifier:
        def is_watch(self, embedding):
            return embedding == "whole"

        def identify(self, embeddings):
            calls.append(("identify", embeddings))
            return {"predicted_class": "datejust", "variant_candidates": [{"display_name": "Rolex Datejust"}]}

    photo = Image.new("RGB", (4000, 3000))
    result = runtime.predict_image(photo, Detector(), Encoder(), Identifier(), {})
    # the box is 400 x 300 px in the full photo, plus 8% on each side
    assert calls == [("find", (768, 576)), ("embed", [(768, 576), (464, 348), (324, 244)]),
                     ("identify", ["watch", "centre"])]
    assert result["watch_crop"] == [1968 / 4000, 726 / 3000, 2432 / 4000, 1074 / 3000]
    assert photo.size == (4000, 3000)
