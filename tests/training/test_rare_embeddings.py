import json

import numpy as np
from PIL import Image

from src.training.rare_embeddings import (
    update_extra_photo_embeddings,
    update_variant_gallery_embeddings,
)


class FakeEncoder:
    def __init__(self):
        self.calls = 0

    def embed(self, images):
        self.calls += len(images)
        vecs = np.ones((len(images), 4), dtype="float32")
        return vecs / np.linalg.norm(vecs, axis=1, keepdims=True)


def test_incremental_gallery_and_extra_embeddings(tmp_path):
    gallery_dir = tmp_path / "variant_gallery"
    (gallery_dir / "v1").mkdir(parents=True)
    (gallery_dir / "v2").mkdir(parents=True)
    Image.new("RGB", (100, 100), (10, 20, 30)).save(gallery_dir / "v1/a.jpg")
    Image.new("RGB", (100, 100), (40, 50, 60)).save(gallery_dir / "v2/b.jpg")

    list_path = tmp_path / "variant_gallery.json"
    list_path.write_text(json.dumps([
        {"variant": "v1", "file": "v1/a.jpg", "page": "p1", "credit": "c1"},
    ]), encoding="utf-8")

    out_npz = tmp_path / "variant_gallery.npz"
    enc = FakeEncoder()
    total, newly = update_variant_gallery_embeddings(list_path, gallery_dir, out_npz, encoder=enc)
    assert (total, newly, enc.calls) == (1, 1, 1)

    list_path.write_text(json.dumps([
        {"variant": "v1", "file": "v1/a.jpg", "page": "p1", "credit": "c1"},
        {"variant": "v2", "file": "v2/b.jpg", "page": "p2", "credit": "c2"},
    ]), encoding="utf-8")
    total2, newly2 = update_variant_gallery_embeddings(list_path, gallery_dir, out_npz, encoder=enc)
    assert (total2, newly2, enc.calls) == (2, 1, 2)

    vp_path = tmp_path / "variantPhotos.json"
    vp_path.write_text(json.dumps({
        "v1": {"file": "v1.jpg"},
        "v2": {"file": "v2.jpg"},
        "v3": {"file": "v3.jpg"},
    }), encoding="utf-8")
    variants_dir = tmp_path / "variants"
    variants_dir.mkdir()
    Image.new("RGB", (100, 100), (70, 80, 90)).save(variants_dir / "v3.jpg")

    extra_npz = tmp_path / "extra.npz"
    np.savez(
        extra_npz,
        photo_ids=np.array(["v1"]),
        photo_emb=np.array([[1.0, 0.0, 0.0, 0.0]], dtype="float32"),
    )
    total_p, added_p = update_extra_photo_embeddings(
        vp_path, variants_dir, out_npz, extra_npz, encoder=enc
    )
    assert (total_p, added_p) == (3, 2)
    with np.load(extra_npz, allow_pickle=False) as updated:
        assert list(updated["photo_ids"]) == ["v1", "v2", "v3"]
        assert updated["photo_emb"].shape == (3, 4)
