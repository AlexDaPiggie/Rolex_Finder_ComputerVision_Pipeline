"""Load a reviewed private retailer manifest. Photos stay on the backend."""
import csv
from pathlib import Path

from src.engines.watch_search.index import GalleryPhoto


def load_private_catalog(manifest: Path, root: Path, split: str = "index") -> list[GalleryPhoto]:
    photos = []
    with Path(manifest).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            reference = (row.get("reference") or "").strip()
            if row.get("split") != split or not reference:
                continue
            path = Path(root) / row["local_path"]
            if not path.is_file():
                continue
            photos.append(GalleryPhoto(
                row["brand"].strip(), row["model"].strip(), reference,
                (row.get("configuration") or "").strip() or None,
                {"source_url": row["listing_url"], "retailer": row["retailer"], "local_path": str(path.resolve())},
            ))
    return photos
