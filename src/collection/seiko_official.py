"""Private research collector for Seiko's official US product pages (seikowatches.com).

Each product page is named by its reference (``/us-en/products/5sports/srpl83``) and carries
``<REFERENCE>_NN_1x1`` product photos. Photos are kept private and are never shown by the app.

    python -m src.collection.seiko_official --out data/entry_level/seiko --limit 20
"""
import argparse
import csv
import re
import time
from pathlib import Path

import requests

BASE = "https://www.seikowatches.com"
HEADERS = {"User-Agent": "Mozilla/5.0 (private research collection)"}
SERIES = ("5sports", "astron", "coutura", "presage", "prospex", "kingseiko", "diamondcollection")
PRODUCT_SEGMENT = re.compile(r"^[a-z]{2,4}\d{2,3}[a-z0-9]{0,3}$")
PHOTO = re.compile(r"(/us-en/-/media/[^\"'\s>?]*?/([A-Z0-9]{5,12})(?:_(\d{1,2})(?:_1x1)?)?\.(?:jpg|png))")
COLUMNS = ["brand", "model", "reference", "configuration", "local_path", "listing_url", "retailer",
           "listing_id", "perceptual_hash", "sha256"]


def product_links(html: str, series: str) -> list[str]:
    links = re.findall(rf'href="(/us-en/products/{series}/([^"#?/]+))"', html)
    return sorted({path for path, segment in links if PRODUCT_SEGMENT.match(segment)})


def product_photos(html: str, segment: str) -> list[tuple[str, str]]:
    """(reference, photo path) pairs whose file name starts with this page's reference."""
    prefix = segment.upper()
    found = {}
    for path, reference, _ in PHOTO.findall(html):  # skips *_box packaging shots: they do not match
        if reference.startswith(prefix):
            found[path] = reference
    return sorted((reference, path) for path, reference in found.items())


def _get(session, url, delay):
    time.sleep(delay)
    response = session.get(url, headers=HEADERS, timeout=30)
    return response if response.ok else None


def collect(out: Path, limit: int | None = None, delay: float = 1.5) -> int:
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.csv"
    seen = set()
    if manifest.exists():
        with manifest.open(newline="", encoding="utf-8") as handle:
            seen = {row["local_path"] for row in csv.DictReader(handle)}
    session = requests.Session()
    pages = []
    for series in SERIES:
        for url in (f"/us-en/products/{series}", f"/us-en/products/{series}/lineup"):
            response = _get(session, BASE + url, delay)
            if response:
                pages += [(series, link) for link in product_links(response.text, series)]
    pages = sorted(set(pages))[:limit]
    added = 0
    with manifest.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, COLUMNS)
        if not seen:
            writer.writeheader()
        for series, link in pages:
            response = _get(session, BASE + link, delay)
            if not response:
                continue
            for reference, photo in product_photos(response.text, link.rsplit("/", 1)[1]):
                target = out / f"{reference}_{len(list(out.glob(reference + '_*'))) + 1}.{photo.rsplit('.', 1)[1]}"
                if str(target) in seen or target.exists():
                    continue
                image = _get(session, BASE + photo, delay)
                if not image:
                    continue
                target.write_bytes(image.content)
                writer.writerow({"brand": "Seiko", "model": series, "reference": reference, "configuration": "",
                                 "local_path": str(target), "listing_url": BASE + link, "retailer": "seikowatches",
                                 "listing_id": reference, "perceptual_hash": "", "sha256": ""})
                added += 1
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/entry_level/seiko"))
    parser.add_argument("--limit", type=int, help="Product pages to visit")
    parser.add_argument("--delay", type=float, default=1.5)
    args = parser.parse_args()
    print(f"{collect(args.out, args.limit, args.delay)} photos added")


if __name__ == "__main__":
    main()
