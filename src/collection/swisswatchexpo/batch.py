"""Download and check the reviewed SwissWatchExpo photo-link batch."""

import argparse
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import requests

from src.collection.label_pilot import read_rows, write_rows
from src.collection.remove_dup_images import hamming_distance
from src.collection.swisswatchexpo.products import STOCK_IN_PRODUCT_PATH, photo_url, product_url
from src.collection.validate_images import validate_image

LINK_FIELDS = ("stock_number", "brand", "model_name", "reference", "product_url", "image_url")
REVIEW_FIELDS = ("image_url", "sha256", "photo_verdict", "distinct_from_sha256", "review_notes")
BATCH_FIELDS = LINK_FIELDS + (
    "local_path", "width", "height", "sha256", "perceptual_hash", "visual_status",
    "review_notes", "similar_to", "status", "detail", "rights_verdict",
)


def validate_links(rows):
    stocks = {}
    images = {}
    for row in rows:
        page = product_url(row["product_url"])
        stock = STOCK_IN_PRODUCT_PATH.fullmatch(urlsplit(page).path)[1]
        link = row["image_url"]
        if stock != row["stock_number"] or photo_url(link, page, stock) != link:
            raise ValueError(f"Photo URL and product stock disagree: {link}")
        identity = (row["brand"], row["reference"])
        if not all(identity) or not row["model_name"] or stocks.setdefault(stock, identity) != identity:
            raise ValueError(f"Missing or conflicting label for stock {stock}")
        if row.get("caption_reference") and row["caption_reference"].casefold() != row["reference"].casefold():
            raise ValueError(f"Caption and listing reference disagree: {link}")
        if link in images and images[link] != row:
            raise ValueError(f"Conflicting source rows for {link}")
        images[link] = row
    return images.values()


def collect_batch(links, output, reviews=None, extra_links=(), *, workers=1, screen_source=False):
    required = (*LINK_FIELDS, "photo_description") if screen_source else LINK_FIELDS
    sources = list(validate_links([
        row for path in (links, *extra_links) for row in read_rows(path, required)
    ]))
    deferred = []
    if screen_source:
        from src.collection.swisswatchexpo.visual import source_review_reason

        selected = []
        for source in sources:
            reason = source_review_reason(source, source["photo_description"])
            if reason:
                deferred.append(dict(image_url=source["image_url"], finding=reason))
            else:
                selected.append(source)
        sources = selected
    reviewed = {}
    if reviews:
        for row in read_rows(reviews, REVIEW_FIELDS):
            key = (row["image_url"], row["sha256"])
            if key in reviewed or row["photo_verdict"] not in {"pass", "exclude"}:
                raise ValueError(f"Duplicate or invalid visual review for {row['image_url']}")
            reviewed[key] = row

    photos = output / "photos"
    photos.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as stage:
        stage = Path(stage)

        def check_source(source, session):
            row = {field: source[field] for field in LINK_FIELDS}
            row["rights_verdict"] = "permission_unconfirmed"
            link = row["image_url"]
            name = hashlib.sha256(link.encode()).hexdigest()
            local = photos / (name + Path(urlsplit(link).path).suffix)
            row["local_path"] = local.relative_to(output).as_posix()
            check = validate_image(local)
            reused = check.is_valid
            if not reused:
                try:
                    response = session.get(link, timeout=20, allow_redirects=False)
                    response.raise_for_status()
                    if response.status_code != 200:
                        raise ValueError(f"Unexpected HTTP status {response.status_code}")
                except (requests.RequestException, ValueError) as error:
                    row.update(status="download_failed", detail=str(error))
                    return row, reused
                temporary = stage / local.name
                temporary.write_bytes(response.content)
                check = validate_image(temporary)
                if check.is_valid:
                    temporary.replace(local)
            if not check.is_valid:
                row.update(status="invalid_photo", detail=check.rejection_reason)
                return row, reused
            review = reviewed.get((link, check.sha256), {})
            row.update(width=check.width, height=check.height, sha256=check.sha256,
                       perceptual_hash=check.perceptual_hash, visual_status=review.get("photo_verdict", "pending"),
                       review_notes=review.get("review_notes", ""))
            return row, reused

        def check_group(group):
            with requests.Session() as session:
                return [(index, check_source(source, session)) for index, source in group]

        indexed = list(enumerate(sources))
        groups = [indexed[index::workers] for index in range(workers)]
        with ThreadPoolExecutor(max_workers=workers) as pool:
            groups = list(pool.map(check_group, groups))
        checked = [result for _, result in sorted(item for group in groups for item in group)]
        rows = [row for row, _ in checked]
        reused = sum(reused for _, reused in checked)
        fetched = len(rows) - reused

        for index, row in enumerate(rows):
            if "status" in row:
                continue
            if row["visual_status"] == "exclude":
                row["status"] = "review_exclusion"
                continue
            earlier = rows[:index]
            exact = [other for other in rows if other.get("sha256") == row["sha256"]]
            # Keep all copies out when identical bytes have different labels.
            if len({(other["brand"], other["reference"]) for other in exact}) > 1:
                row["status"] = "duplicate_label_conflict"
                continue
            original = next((other for other in earlier if other.get("sha256") == row["sha256"]
                             and other["status"] != "review_exclusion"), None)
            similar = [other for other in earlier
                       if other.get("perceptual_hash") and other["sha256"] != row["sha256"]
                       and other["visual_status"] != "exclude"
                       and hamming_distance(row["perceptual_hash"], other["perceptual_hash"]) <= 4]
            row["similar_to"] = " | ".join(other["image_url"] for other in similar)
            review = reviewed.get((row["image_url"], row["sha256"]), {})
            compared = set(review.get("distinct_from_sha256", "").split())
            if original:
                row.update(status="exact_duplicate", detail=original["image_url"])
            elif row["visual_status"] == "pending":
                row["status"] = "review_pending"
            elif any(other["sha256"] not in compared for other in similar):
                row["status"] = "duplicate_review_pending"
            else:
                row["status"] = "verified_candidate"

        verified = [row for row in rows if row["status"] == "verified_candidate"]
        summary = dict(input_links=len(rows), download_attempts=fetched, files_reused=reused,
                       outcomes=dict(Counter(row["status"] for row in rows)),
                       candidate_stocks=len({row["stock_number"] for row in verified}),
                       candidate_references=len({(row["brand"], row["reference"]) for row in verified}),
                       candidate_brands=sorted({row["brand"] for row in verified}),
                       near_duplicate_flags=sum(bool(row.get("similar_to")) for row in rows),
                       permission_cleared=0)
        write_rows(stage / "batch.csv", rows, BATCH_FIELDS)
        if screen_source:
            report = stage / "source_review_pending.csv"
            write_rows(report, deferred, ("image_url", "finding"))
            report.replace(output / report.name)
        (stage / "batch.csv").replace(output / "batch.csv")
        print(json.dumps(summary, indent=2))
        return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("links", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--extra-links", type=Path, action="append", default=[])
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--screen-source", action="store_true",
                        help="Defer links that need a manual source review")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    collect_batch(args.links, args.output, args.reviews, args.extra_links,
                  workers=args.workers, screen_source=args.screen_source)


if __name__ == "__main__":
    main()
