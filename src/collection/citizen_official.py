"""Private research collector for Citizen and Bulova official US sites (same platform).

Collection pages list product tiles (``/us/en/product/BN0266-07E``, paged by ``?offset=``). The first
gallery group on a product page holds that watch's photos. Photos stay private and are never shown.

    python -m src.collection.citizen_official --site bulova --limit 20
"""
import argparse
import csv
import re
import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

HEADERS = {"User-Agent": "Mozilla/5.0 (private research collection)"}
SITES = {
    "citizen": {"brand": "Citizen", "base": "https://www.citizenwatch.com/us/en/", "retailer": "citizenwatch",
                "lines": ("promaster", "attesa", "tsuyosa", "series-8", "the-citizen", "citizen-l", "eco-drive-watches"),
                "generic": ("mens", "womens")},
    "bulova": {"brand": "Bulova", "base": "https://www.bulova.com/us/en/", "retailer": "bulova",
               "lines": ("archive-series", "frank-sinatra", "mens-marine-star", "mens-automatic-watches"),
               "generic": ("mens-watches", "womens-watches", "womens-jewelry-watches")},
}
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


def on_white(image: Image.Image) -> Image.Image:
    """Flatten the transparent source photos onto white; dropping alpha leaves black and streaks."""
    image = image.convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", image.size, "white"), image).convert("RGB")


def _get(session, url, delay):
    time.sleep(delay)
    response = session.get(url, headers=HEADERS, timeout=30)
    return response if response.ok else None


def list_products(session, site, delay, limit=None):
    products = {}
    for collection in (*site["lines"], *site["generic"]):
        offset = 0
        while limit is None or len(products) < limit:
            response = _get(session, f"{site['base']}collection/{collection}?offset={offset}", delay)
            new = [ref for ref in tile_references(response.text) if ref not in products] if response else []
            if not new:
                break
            products.update({ref: collection for ref in new})
            offset += len(tile_references(response.text))
    return dict(list(products.items())[:limit])


def collect(site_name: str, out: Path, limit: int | None = None, delay: float = 1.5) -> int:
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.csv"
    done = set()
    if manifest.exists():
        with manifest.open(newline="", encoding="utf-8") as handle:
            done = {row["reference"] for row in csv.DictReader(handle)}
    site = SITES[site_name]
    session = requests.Session()
    added = 0
    with manifest.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, COLUMNS)
        if not done:
            writer.writeheader()
        for reference, collection in list_products(session, site, delay, limit).items():
            if reference in done:
                continue
            page = _get(session, f"{site['base']}product/{reference}", delay)
            for number, photo_id in enumerate(gallery_ids(page.text) if page else [], 1):
                image = _get(session, f"https://citizenwatch.widen.net/content/{photo_id}/webp", delay)
                if not image:
                    continue
                target = out / f"{reference}_{number}.jpg"
                on_white(Image.open(BytesIO(image.content))).save(target, quality=92)
                model = site["brand"] if collection in site["generic"] else collection.replace("-watches", "")
                writer.writerow({"brand": site["brand"], "model": model, "reference": reference, "configuration": "",
                                 "local_path": str(target), "listing_url": f"{site['base']}product/{reference}",
                                 "retailer": site["retailer"], "listing_id": reference,
                                 "perceptual_hash": "", "sha256": ""})
                added += 1
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", choices=sorted(SITES), default="citizen")
    parser.add_argument("--out", type=Path, help="Default: data/entry_level/<site>")
    parser.add_argument("--limit", type=int, help="Products to visit")
    parser.add_argument("--delay", type=float, default=1.5)
    args = parser.parse_args()
    print(f"{collect(args.site, args.out or Path('data/entry_level') / args.site, args.limit, args.delay)} photos added")


if __name__ == "__main__":
    main()
