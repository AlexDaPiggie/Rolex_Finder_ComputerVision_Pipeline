"""Private research collector for Citizen's official US site (citizenwatch.com).

Collection pages list product tiles (``/us/en/product/BN0266-07E``, 48 per ``?offset=``). The first
gallery group on a product page holds that watch's photos. Photos stay private and are never shown.

    python -m src.collection.citizen_official --out data/entry_level/citizen --limit 20
"""
import argparse
import csv
import re
import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

BASE = "https://www.citizenwatch.com/us/en/"
HEADERS = {"User-Agent": "Mozilla/5.0 (private research collection)"}
LINES = ("promaster", "attesa", "tsuyosa", "series-8", "the-citizen", "citizen-l", "eco-drive-watches")
GENERIC = ("mens", "womens")
COLUMNS = ["brand", "model", "reference", "configuration", "local_path", "listing_url", "retailer",
           "listing_id", "perceptual_hash", "sha256"]
TILE = re.compile(r'data-testid="sf-product-tile-([A-Za-z0-9\-]+)"')
WIDEN = re.compile(r"citizenwatch\.widen\.net/content/([a-z0-9]+)/(?:webp|jpeg)")


def tile_references(html: str) -> list[str]:
    return list(dict.fromkeys(TILE.findall(html)))


def gallery_ids(html: str) -> list[str]:
    """Photo ids of the main gallery: the first run of distinct images after the gallery marker."""
    start = html.find('data-testid="sf-image-gallery"')
    if start < 0:
        return []
    ids = []
    for found in WIDEN.finditer(html, start, start + 6000):
        if found.group(1) not in ids:
            ids.append(found.group(1))
    return ids


def _get(session, url, delay):
    time.sleep(delay)
    response = session.get(url, headers=HEADERS, timeout=30)
    return response if response.ok else None


def list_products(session, delay, limit=None):
    products = {}
    for collection in (*LINES, *GENERIC):
        offset = 0
        while limit is None or len(products) < limit:
            response = _get(session, f"{BASE}collection/{collection}?offset={offset}", delay)
            new = [ref for ref in tile_references(response.text) if ref not in products] if response else []
            if not new:
                break
            products.update({ref: collection for ref in new})
            offset += 48
    return dict(list(products.items())[:limit])


def collect(out: Path, limit: int | None = None, delay: float = 1.5) -> int:
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.csv"
    done = set()
    if manifest.exists():
        with manifest.open(newline="", encoding="utf-8") as handle:
            done = {row["reference"] for row in csv.DictReader(handle)}
    session = requests.Session()
    added = 0
    with manifest.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, COLUMNS)
        if not done:
            writer.writeheader()
        for reference, collection in list_products(session, delay, limit).items():
            if reference in done:
                continue
            page = _get(session, f"{BASE}product/{reference}", delay)
            for number, photo_id in enumerate(gallery_ids(page.text) if page else [], 1):
                image = _get(session, f"https://citizenwatch.widen.net/content/{photo_id}/webp", delay)
                if not image:
                    continue
                target = out / f"{reference}_{number}.jpg"
                Image.open(BytesIO(image.content)).convert("RGB").save(target, quality=92)
                model = "Citizen" if collection in GENERIC else collection.replace("-watches", "")
                writer.writerow({"brand": "Citizen", "model": model, "reference": reference, "configuration": "",
                                 "local_path": str(target), "listing_url": f"{BASE}product/{reference}",
                                 "retailer": "citizenwatch", "listing_id": reference,
                                 "perceptual_hash": "", "sha256": ""})
                added += 1
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/entry_level/citizen"))
    parser.add_argument("--limit", type=int, help="Products to visit")
    parser.add_argument("--delay", type=float, default=1.5)
    args = parser.parse_args()
    print(f"{collect(args.out, args.limit, args.delay)} photos added")


if __name__ == "__main__":
    main()
