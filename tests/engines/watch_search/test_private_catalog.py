import csv

from src.engines.watch_search.local_search import public_candidate
from src.engines.watch_search.private_catalog import load_private_catalog

COLUMNS = ["brand", "model", "reference", "configuration", "local_path", "listing_url", "retailer",
           "listing_id", "split"]


def write_manifest(tmp_path, rows):
    manifest = tmp_path / "manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, COLUMNS)
        writer.writeheader()
        for i, row in enumerate(rows):
            path = tmp_path / f"p{i}.jpg"
            path.write_bytes(b"x")
            writer.writerow({"configuration": "", "local_path": path.name, "listing_url": f"https://shop/{i}",
                             "retailer": "shop", "listing_id": str(i), "split": "index", "model": "M", **row})
    return manifest


def test_only_requested_split_is_loaded(tmp_path):
    manifest = write_manifest(tmp_path, [
        {"brand": "Omega", "reference": "1", "split": "index"},
        {"brand": "Omega", "reference": "2", "split": "heldout"},
        {"brand": "Omega", "reference": "", "split": "index"},
    ])
    assert [p.reference for p in load_private_catalog(manifest, tmp_path)] == ["1"]
    assert [p.reference for p in load_private_catalog(manifest, tmp_path, "heldout")] == ["2"]


def test_missing_file_is_skipped(tmp_path):
    manifest = write_manifest(tmp_path, [{"brand": "Omega", "reference": "1"}])
    (tmp_path / "p0.jpg").unlink()
    assert load_private_catalog(manifest, tmp_path) == []


def test_punctuated_reference_keys_stay_distinct(tmp_path):
    manifest = write_manifest(tmp_path, [
        {"brand": "Omega", "reference": "6536/1"},
        {"brand": "Omega", "reference": "65361"},
        {"brand": "Rolex", "reference": "6536/1"},
    ])
    keys = {p.reference_key for p in load_private_catalog(manifest, tmp_path)}
    assert len(keys) == 3


def test_public_candidate_omits_local_path_and_retailer(tmp_path):
    manifest = write_manifest(tmp_path, [{"brand": "Omega", "reference": "1"}])
    row = load_private_catalog(manifest, tmp_path)[0].result()
    assert set(row["photo"]) == {"source_url", "retailer", "local_path"}
    assert set(public_candidate(row)["photo"]) <= {"source_url"}


def test_private_index_pools_two_views_into_one_unit_row_per_photo(tmp_path, monkeypatch):
    import numpy as np
    from io import BytesIO
    from PIL import Image
    from src.training import watch_index

    manifest = write_manifest(tmp_path, [{"brand": "Omega", "reference": "1"}, {"brand": "Omega", "reference": "2"}])
    for i in range(2):
        buffer = BytesIO()
        Image.new("RGB", (16, 16), (i * 100, 0, 0)).save(buffer, "JPEG")
        (tmp_path / f"p{i}.jpg").write_bytes(buffer.getvalue())

    class Stub:
        def embed(self, images):
            return np.array([[1.0, 0.0], [0.0, 1.0]] * (len(images) // 2), dtype=np.float32)

    monkeypatch.setattr(watch_index, "make_encoder", lambda _: Stub())
    index = watch_index.build_private_index(manifest, tmp_path, "stub")
    assert len(index.rows) == 2
    assert index.storage_dtype == "float16"
    assert np.allclose(index.vectors, [[0.7071, 0.7071]] * 2, atol=1e-3)
