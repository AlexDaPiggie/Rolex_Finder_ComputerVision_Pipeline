"""Global reference retrieval over a versioned gallery of source-attributed photos."""
import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

from src.config import get_settings

ROOT = get_settings().root
ASSETS = get_settings().assets_dir
GALLERY = ASSETS / "gallery"
SEED_CATALOG = ASSETS / "watch_catalog.json"
GALLERY_FOLDERS = {"variant": "variant_gallery", "variants": "variants", "preview": "reference_previews"}


@dataclass(frozen=True)
class GalleryPhoto:
    brand: str
    model: str
    reference: str
    configuration: str | None
    photo: dict

    @property
    def reference_key(self):
        # The punctuation in a manufacturer reference can be meaningful.
        return self.brand.casefold(), self.reference.casefold()

    def result(self):
        return {
            "brand": self.brand,
            "model": self.model,
            "reference": self.reference,
            "configuration": self.configuration,
            "photo": self.photo,
        }


def catalog_photos(include_legacy_rolex: bool = True):
    """Use labeled local assets. Keep the existing Rolex gallery opt-in for public deployments."""
    seed = json.loads(SEED_CATALOG.read_text(encoding="utf-8"))
    for record in seed:
        for photo in record["photos"]:
            yield GalleryPhoto(record["brand"], record["model"], record["reference"], record["configuration"], photo)
    if not include_legacy_rolex:
        return
    source = ASSETS / "referencePhotoMatches.json"
    names = json.loads((ASSETS / "rolex_variants.json").read_text(encoding="utf-8"))
    variants = {v["id"]: (family, v["display_name"]) for family, items in names.items() for v in items}
    for variant, refs in json.loads(source.read_text(encoding="utf-8")).items():
        if variant not in variants:
            continue
        family, configuration = variants[variant]
        for ref, photos in refs.items():
            local = [item for item in photos if item.get("file")]
            for item in local[:2]:
                folder = GALLERY_FOLDERS.get(item.get("gallery"), "reference_gallery")
                yield GalleryPhoto("Rolex", family.replace("_", " ").title(), ref, configuration.removeprefix("Rolex "), {
                    "src": f'/{folder}/{item["file"]}', "source_url": item["page"], "credit": item["credit"],
                })


def unit_vectors(values):
    values = np.asarray(values, dtype=np.float32)
    if values.ndim != 2 or not all(values.shape):
        raise ValueError("Embeddings must be a non-empty matrix")
    norms = np.linalg.norm(values, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or (norms == 0).any():
        raise ValueError("Embeddings must be finite and nonzero")
    return values / norms


class WatchIndex:
    def __init__(self, rows, vectors, encoder_id, min_similarity=None, storage_dtype="float32"):
        if storage_dtype not in ("float32", "float16"):
            raise ValueError("storage_dtype must be float32 or float16")
        self.rows = tuple(rows)
        self.storage_dtype = storage_dtype
        self.vectors = unit_vectors(vectors).astype(storage_dtype)
        if len(self.rows) != len(self.vectors):
            raise ValueError("Gallery rows and embeddings do not align")
        self.encoder_id = encoder_id
        self.min_similarity = min_similarity

    def rank(self, query, limit=5):
        if limit < 1:
            raise ValueError("At least one result must be requested")
        views = unit_vectors(query)
        # Each reference gets one result, with its highest-scoring configuration/photo.
        similarities = (views @ self.vectors.astype(np.float32).T).max(axis=0)
        candidates = {}
        for index in np.argsort(-similarities, kind="stable"):
            row = self.rows[index]
            if row.reference_key not in candidates:
                candidates[row.reference_key] = (row, float(similarities[index]))
            if len(candidates) >= limit:
                break
        return list(candidates.values())

    def search(self, query, limit=5):
        ranked = self.rank(query, limit)
        if self.min_similarity is not None and ranked[0][1] < self.min_similarity:
            return {"status": "no_confident_match", "candidates": [], "encoder": self.encoder_id}
        return {
            "status": "closest_catalog_matches",
            "candidates": [row.result() for row, _ in ranked],
            "encoder": self.encoder_id,
        }

    def save(self, path):
        path = Path(path)
        rows = json.dumps([row.result() for row in self.rows], ensure_ascii=False)
        with NamedTemporaryFile(dir=path.parent, suffix=".npz", delete=False) as temporary:
            temp_path = Path(temporary.name)
        try:
            np.savez_compressed(temp_path, rows=rows, vectors=self.vectors, encoder=self.encoder_id,
                                min_similarity=json.dumps(self.min_similarity), storage_dtype=self.storage_dtype)
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            rows = [GalleryPhoto(**row) for row in json.loads(data["rows"].item())]
            dtype = data["storage_dtype"].item() if "storage_dtype" in data.files else "float32"
            return cls(rows, data["vectors"], data["encoder"].item(), json.loads(data["min_similarity"].item()), dtype)
