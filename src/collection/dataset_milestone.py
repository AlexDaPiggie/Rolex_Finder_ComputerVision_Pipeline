"""Sample the existing photo intake and account for source-reviewed labels."""

import argparse
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

from PIL import Image

from src.collection.label_pilot import read_rows, write_rows

DATA = Path("data")
FIELDS = ("pool", "source_url", "image_url", "local_path", "author", "license", "title",
          "brand", "reference", "sha256", "status")


def page_key(url):
    return unquote(urlsplit(url).path).replace("_", " ")


def photo_digest(file):
    try:
        with Image.open(file) as photo:
            photo.load()
        return hashlib.sha256(file.read_bytes()).hexdigest()
    except OSError:
        return ""


def commons_rows(path, pool):
    for row in read_rows(path):
        yield dict(pool=pool, source_url=row["page_url"], image_url=row["image_url"],
                   local_path=row["file"], author=row["author"], license=row["licence"],
                   title=row["title"], brand="", reference="")


def audit(output, review_file):
    rng = random.Random(20261127)
    commons = {
        "commons_rolex_intake": list(commons_rows(DATA / "commons/manifest.csv", "commons_rolex_intake")),
        "commons_other_intake": list(commons_rows(DATA / "otherwatches_commons/manifest.csv", "commons_other_intake")),
    }
    dealer = [dict(pool="retailer_intake", source_url=row["listing_url"], image_url=row["image_url"],
                   local_path=row["local_path"], author="", license="", title=row["listing_title"],
                   brand="", reference="") for row in read_rows(DATA / "manifests/images.csv")]
    sample = rng.sample(dealer, 30) + rng.sample(commons["commons_rolex_intake"], 30) + commons["commons_other_intake"]
    reviews = read_rows(DATA / "manifests/reference_label_pilot/control_labels.csv")
    if review_file:
        reviews.extend(read_rows(review_file))
    reviewed = {page_key(row["source_url"]): row for row in reviews
                if row["reviewed"] == "yes" or row.get("disposition")}
    counts = defaultdict(Counter)
    samples = {id(row) for row in sample}
    extras = [row for rows in commons.values() for row in rows
              if id(row) not in samples and page_key(row["source_url"]) in reviewed]
    seen = set()
    for row in sample + extras:
        commons_source = row["pool"] != "retailer_intake"
        key = page_key(row["source_url"]) if commons_source else row["image_url"]
        review = reviewed.get(key, {}) if commons_source else {}
        row.update(brand=review.get("brand", ""), reference=review.get("reference", ""))
        digest = photo_digest(Path(row["local_path"]))
        if not digest:
            status = "missing_or_unreadable_photo"
        elif {key, digest} & seen:
            status = "duplicate_page_or_file"
        elif review.get("disposition"):
            status = review["disposition"]
        elif not re.fullmatch(r"CC(?:0| BY(?:-SA)? \d+\.\d+)|Public domain", row["license"]):
            status = "permission_unconfirmed"
        elif not row["reference"] or not row["brand"]:
            status = "exact_reference_needs_review"
        else:
            status = "source_reviewed"
        seen.update((key, digest))
        row.update(sha256=digest, status=status)
        if id(row) in samples:
            counts[row["pool"]][status] += 1

    # Reserve entire photographer groups. These are test candidates until the
    # search index is rebuilt without their groups and checked for near copies.
    holdout_authors = {"vschagow", "kansai explorer", "clyde94"}
    verified = [row for row in sample + extras if row["status"] == "source_reviewed"]
    holdout = [row for row in verified if row["author"].casefold() in holdout_authors]
    eligible = [row for row in verified if row not in holdout]
    summary = {
        "sample_counts": counts,
        "source_rows": {key: len(rows) for key, rows in commons.items()} | {"retailer_intake": len(dealer)},
        "source_reviewed_photos": len(verified),
        "holdout_candidates": len(holdout),
        "catalog_candidates": len(eligible),
        "distinct_catalog_references": len({(r["brand"], r["reference"]) for r in eligible}),
        "catalog_brands": sorted({r["brand"] for r in eligible}),
    }
    output.mkdir(parents=True, exist_ok=True)
    write_rows(output / "sample.csv", sample, FIELDS)
    write_rows(output / "catalog_candidates.csv", eligible, FIELDS)
    write_rows(output / "holdout_candidates.csv", holdout, FIELDS)
    with (output / "summary.json").open("x", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reviews", type=Path)
    args = parser.parse_args()
    audit(args.output, args.reviews)


if __name__ == "__main__":
    main()
