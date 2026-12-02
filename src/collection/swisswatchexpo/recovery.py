"""Match local SwissWatchExpo downloads to their original product listings."""

import argparse
import json
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from threading import Lock
from urllib.parse import urlsplit

import requests

from src.collection.label_pilot import read_rows, write_rows
from src.collection.swisswatchexpo.products import (
    PHOTO_STEM, SHOP, STOCK_IN_PRODUCT_PATH, parse_product, photo_url, product_url,
)
from src.collection.validate_images import validate_image

INPUT_FIELDS = ("image_id", "source_name", "status", "listing_url", "image_url", "local_path", "sha256")
OUTPUT_FIELDS = ("image_id", "stock_number", "listing_url", "image_url", "local_path",
                 "product_url", "page_photo_url", "photo_evidence", "gallery_caption", "brand", "model_name",
                 "reference", "sha256", "perceptual_hash", "status", "detail",
                 "review_status", "review_notes", "rights_verdict")
REVIEW_FIELDS = ("image_id", "sha256", "reference", "review_status", "review_notes")
SIZE_SUFFIX = re.compile(r"_(?:sm|md|lg)$", re.I)


def stock_number(url):
    match = STOCK_IN_PRODUCT_PATH.fullmatch(urlsplit(url).path)
    return match[1] if match else ""


def photo_key(url):
    path = Path(urlsplit(url).path)
    return path.with_name(SIZE_SUFFIX.sub("", path.stem) + path.suffix).as_posix()


def photo_lead(url):
    stem = Path(urlsplit(url).path).stem
    match = PHOTO_STEM.search(stem)
    if not match or not photo_url(url, url, match[1]):
        return "", ""
    slug = f"{stem[:match.start()]}-{match[1]}"
    if not re.fullmatch(r"[a-zA-Z0-9-]+", slug):
        return match[1], ""
    return match[1], f"https://{SHOP}/watches/{slug}/"


def fetch_product(url, cache, delay, counts, request_lock, cached_only):
    # Key the cache by the requested URL. Keep the final URL with the page to
    # recheck stock on restart, even when the server redirected the old slug.
    key = sha256(url.encode()).hexdigest()
    path = cache / f"{key}.json"
    if path.is_file():
        with request_lock:
            counts["pages_reused"] += 1
        return json.loads(path.read_text(encoding="utf-8"))
    if cached_only:
        raise ValueError("Page not cached")
    with request_lock:
        if counts["page_requests"]:
            time.sleep(delay)
        counts["page_requests"] += 1
    with requests.Session() as session:
        response = session.get(url, timeout=15)
    if response.status_code not in {404, 410}:
        response.raise_for_status()
    if response.status_code not in {200, 404, 410}:
        raise ValueError(f"Unexpected HTTP status {response.status_code}")
    saved = dict(status=response.status_code, url=response.url,
                 html=response.text if response.status_code == 200 else "")
    with TemporaryDirectory(dir=cache) as stage:
        staged = Path(stage) / path.name
        staged.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
        staged.replace(path)
    return saved


def recover_stock(stock, inputs, known_urls, fetch_page):
    urls = list(dict.fromkeys([*known_urls, *(lead for _, lead in inputs if lead)]))
    page_photos = {}
    failures = []
    labels = set()
    conflicting_page = False
    for url in urls:
        try:
            page = fetch_page(url)
            if page["status"] in {404, 410}:
                failures.append(f"HTTP {page['status']} at {url}")
                continue
            final_url = product_url(page["url"])
            if stock_number(final_url) != stock:
                raise ValueError("Redirect changed the stock number")
            photos = parse_product(page["html"], final_url, include_preview=True)
        except requests.RequestException as error:
            failures.append(str(error))
            continue
        except ValueError as error:
            failures.append(f"{url}: {error}")
            conflicting_page |= str(error).startswith(("Conflicting product values", "Model number "))
            continue
        if not photos:
            failures.append(f"No usable gallery photos at {final_url}")
        for photo in photos:
            labels.add((photo["brand"], photo["reference"]))
            page_photos.setdefault(photo_key(photo["image_url"]), photo)
        if all(photo_key(row["image_url"]) in page_photos for row, _ in inputs):
            break

    for source, _ in inputs:
        row = {field: source[field] for field in ("image_id", "listing_url", "image_url", "local_path")}
        row.update(stock_number=stock, rights_verdict="permission_unconfirmed")
        photo = page_photos.get(photo_key(source["image_url"])) if stock else None
        if not stock:
            row["status"] = "no_stock_lead"
        elif conflicting_page or len(labels) > 1:
            row.update(status="listing_label_conflict", detail=" | ".join(failures) or str(sorted(labels)))
        elif not photo:
            row.update(status="photo_not_linked" if page_photos else "listing_unverified",
                       detail=" | ".join(failures) or "The product page did not link this photo")
        else:
            row.update({field: photo[field] for field in ("product_url", "brand", "model_name", "reference")})
            caption = photo["photo_description"]
            row.update(page_photo_url=photo["image_url"], gallery_caption=caption,
                       photo_evidence="gallery" if caption else "product_preview")
            check = validate_image(Path(source["local_path"]))
            if not check.is_valid:
                row.update(status="invalid_local_file", detail=check.rejection_reason)
            elif not source["sha256"] or source["sha256"] != check.sha256:
                row.update(status="file_checksum_unverified", sha256=check.sha256)
            else:
                row.update(status="source_matched", sha256=check.sha256, perceptual_hash=check.perceptual_hash)
        yield row


def mark_duplicates(rows, baseline):
    matched = [row for row in rows if row["status"] == "source_matched"]
    labels_by_hash = defaultdict(set)
    labels_by_photo = defaultdict(set)
    for row in [*baseline, *matched]:
        identity = (row["brand"], row["reference"])
        labels_by_hash[row["sha256"]].add(identity)
        labels_by_photo[photo_key(row["image_url"])].add(identity)

    by_photo = {photo_key(row["image_url"]): row for row in baseline}
    by_hash = {row["sha256"]: row for row in baseline}
    hashes = [(int(row["perceptual_hash"], 16), row) for row in baseline]
    for row in matched:
        digest = row["sha256"]
        image = photo_key(row["image_url"])
        duplicate = by_hash.get(digest) or by_photo.get(image)
        signature = int(row["perceptual_hash"], 16)
        if len(labels_by_hash[digest]) > 1 or len(labels_by_photo[image]) > 1:
            row.update(status="duplicate_label_conflict")
        elif duplicate:
            row.update(status="duplicate_photo", detail=duplicate["image_url"])
        else:
            similar = next((other for value, other in hashes if (signature ^ value).bit_count() <= 4), None)
            if similar:
                row.update(status="near_duplicate_review", detail=similar["image_url"])
        by_hash.setdefault(digest, row)
        by_photo.setdefault(image, row)
        hashes.append((signature, row))


def save_manifest(output, filename, rows):
    with TemporaryDirectory(dir=output) as stage:
        staged = Path(stage) / filename
        write_rows(staged, rows, OUTPUT_FIELDS)
        staged.replace(output / filename)


def recover(manifest, baseline_path, output, limit, delay, extra_urls=(), cached_only=False, reviews_path=None,
            workers=4, save_progress=False, offset=0):
    reviews = {}
    for review in read_rows(reviews_path, REVIEW_FIELDS) if reviews_path else ():
        key = (review["image_id"], review["sha256"], review["reference"])
        if key in reviews or review["review_status"] not in {"pass", "exclude"}:
            raise ValueError(f"Duplicate or invalid review for {review['image_id']}")
        reviews[key] = review
    known = defaultdict(list)
    baseline = [row for row in read_rows(baseline_path) if row["status"] == "verified_candidate"]
    for url in [*(row["product_url"] for row in baseline), *extra_urls]:
        url = product_url(url)
        known[stock_number(url)].append(url)
    stocks = defaultdict(list)
    for row in read_rows(manifest, INPUT_FIELDS):
        if row["source_name"] == "swisswatchexpo" and row["status"] == "downloaded":
            stock, lead = photo_lead(row["image_url"])
            stocks[(stock, "" if stock else row["image_id"])].append((row, lead))

    keys = list(stocks)
    Random(20261128).shuffle(keys)
    selected = keys[offset:offset + limit]
    cache = output / "pages"
    cache.mkdir(parents=True, exist_ok=True)
    counts = Counter(page_requests=0, pages_reused=0)
    request_lock = Lock()

    def fetch_page(url):
        return fetch_product(url, cache, delay, counts, request_lock, cached_only)

    def check_group(key):
        return list(recover_stock(key[0], stocks[key], known.get(key[0], ()), fetch_page))

    rows = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for position, group in enumerate(pool.map(check_group, selected), 1):
            rows.extend(group)
            if position % 25 == 0:
                print(f"Checked {position}/{len(selected)} groups: {dict(Counter(row['status'] for row in rows))}",
                      flush=True)
                if save_progress:
                    save_manifest(output, "source_progress.csv", rows)
    mark_duplicates(rows, baseline)
    matched = [row for row in rows if row["status"] == "source_matched"]
    for row in matched:
        review = reviews.get((row["image_id"], row["sha256"], row["reference"]), {})
        row.update(review_status=review.get("review_status", "pending"),
                   review_notes=review.get("review_notes", ""))
    checked = [row for row in matched if row["review_status"] == "pass"]
    summary = dict(counts, available_downloads=sum(map(len, stocks.values())), selected_groups=len(selected),
                   selected_photos=len(rows), outcomes=dict(Counter(row["status"] for row in rows)),
                   matched_stocks=len({row["stock_number"] for row in matched}),
                   matched_references=len({(row["brand"], row["reference"]) for row in matched}),
                   matched_brands=sorted({row["brand"] for row in matched}),
                   review_outcomes=dict(Counter(row["review_status"] for row in matched)),
                   reviewed_references=len({(row["brand"], row["reference"]) for row in checked}),
                   permission_cleared=0)
    save_manifest(output, "recovery.csv", rows)
    print(json.dumps(summary, indent=2))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("baseline", type=Path, help="Reviewed SwissWatchExpo batch CSV")
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, default=100, help="Number of stock groups to check")
    parser.add_argument("--offset", type=int, default=0, help="Skip this many groups in the fixed sample order")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds between new page requests")
    parser.add_argument("--product-urls", type=Path, help="Additional known product URLs, one per line")
    parser.add_argument("--cached-only", action="store_true", help="Recheck saved pages without sending requests")
    parser.add_argument("--reviews", type=Path, help="Decisions keyed to the file checksum and reference")
    parser.add_argument("--workers", type=int, default=4, help="Maximum concurrent product page requests")
    parser.add_argument("--save-progress", action="store_true", help="Save source matches before review every 25 groups")
    args = parser.parse_args()
    if args.limit < 1 or args.workers < 1 or args.offset < 0 or args.delay < 0:
        parser.error("Use positive group and worker limits and a non-negative offset and delay")
    urls = args.product_urls.read_text(encoding="utf-8-sig").splitlines() if args.product_urls else []
    recover(args.manifest, args.baseline, args.output, args.limit, args.delay,
            extra_urls=[url.strip() for url in urls if url.strip() and not url.lstrip().startswith("#")],
            cached_only=args.cached_only, reviews_path=args.reviews, workers=args.workers,
            save_progress=args.save_progress, offset=args.offset)


if __name__ == "__main__":
    main()
