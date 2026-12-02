from PIL import Image
import pytest

from src.engines.watch_search.local_search import DetectionUnavailable, PolicyUnavailable, SearchUnavailable, search


def test_no_watch_does_not_load_policy_or_rank():
    def fail(_):
        pytest.fail("policy should not load")

    assert search(Image.new("RGB", (8, 8)), None, None, has_watch=lambda _: False, load_policy=fail) == {
        "status": "no_watch", "provider": "local", "candidate": None,
    }


def test_search_gates_identity_and_only_exposes_public_photo_fields():
    class Row:
        def result(self):
            return {"brand": "Omega", "model": "Seamaster", "reference": "123",
                    "photo": {"src": "/photo.jpg", "credit": "Example", "private": "secret"}}

    class Index:
        def rank(self, query, limit):
            assert limit == 5
            return [(Row(), 0.9)]

    class Encoder:
        def embed(self, images):
            assert len(images) == 2
            return object()

    policy = {"levels": {level: {"enabled": True, "threshold": 0.8}
                         for level in ("brand", "model", "reference")}}
    result = search(Image.new("RGB", (8, 8)), Index(), Encoder(),
                    has_watch=lambda _: True, load_policy=lambda _: policy)
    assert result == {"status": "match", "provider": "local", "candidate": {
        "brand": "Omega", "model": "Seamaster", "reference": "123",
        "photo": {"src": "/photo.jpg", "credit": "Example"}}}


def test_search_exposes_focused_failure_types():
    image = Image.new("RGB", (8, 8))

    def fail(_):
        raise ValueError("unavailable")

    with pytest.raises(DetectionUnavailable):
        search(image, None, None, has_watch=fail, load_policy=fail)
    with pytest.raises(PolicyUnavailable):
        search(image, None, None, has_watch=lambda _: True, load_policy=fail)
    class Encoder:
        def embed(self, images):
            raise RuntimeError("unavailable")
    with pytest.raises(SearchUnavailable):
        search(image, None, Encoder(), has_watch=lambda _: True, load_policy=lambda _: {})
