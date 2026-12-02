"""Build a Rolex review sample and validate a structured watch photo feed."""
import argparse
import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

from src.training.variant_gallery import file_references, normalise

FEED_FIELDS = (
    "brand", "model", "reference", "variant", "listing_id", "listing_url", "image_url",
    "local_path", "rights", "rights_source",
)
REVIEW_FIELDS = (
    "reference_verdict", "photo_verdict", "rights_verdict", "review_notes",
)
STOCK_NUMBER = re.compile(r"_(\d+)_[a-z]_sm$|-(\d+)_\w{4,6}_sm$", re.IGNORECASE)


def read_rows(path, required=()):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = set(required) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} is missing columns: {', '.join(sorted(missing))}")
        return list(reader)


def write_rows(path, rows, fields):
    with path.open("x", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def references_in(text, references):
    return {ref for ref in references
            if re.search(r"(?<![A-Za-z0-9./])" + re.escape(ref) + r"(?![A-Za-z0-9]|[./][A-Za-z0-9])",
                         text, re.IGNORECASE)}


def build_audit(manifest, catalog, sample_size=300, seed=2026):
    families = {family: {ref for item in items for ref in item["reference_examples"]}
                for family, items in catalog.items()}
    counts = Counter()
    conflicts, candidates = [], []
    for row in manifest:
        if row["status"] != "downloaded":
            continue
        counts["downloaded"] += 1
        family_refs = families.get(row["label"], set())
        tokens = file_references(row["image_url"])
        filename = {ref for ref in family_refs if normalise(ref) in tokens}
        if len(filename) != 1:
            continue
        counts["filename_candidates"] += 1
        ref = next(iter(filename))
        title = references_in(row["listing_title"], family_refs)
        output = {key: row[key] for key in ("image_id", "label", "listing_title", "listing_url", "image_url",
                                          "local_path", "sha256", "perceptual_hash")}
        match = STOCK_NUMBER.search(Path(urlsplit(row["image_url"]).path).stem)
        stock = (match[1] or match[2]) if match else ""
        output.update(reference=ref, title_references=" | ".join(sorted(title)), stock_id=stock,
                      **dict.fromkeys(REVIEW_FIELDS, ""))
        if title != filename:
            counts["conflicting_or_additional" if title else "reference_missing_from_title"] += 1
            if title:
                conflicts.append(output)
            continue
        counts["metadata_agreement"] += 1
        if not Path(row["local_path"]).is_file():
            counts["local_file_missing"] += 1
            continue
        candidates.append(output)

    # Form connected groups so a copy under another stock ID still shares a sample group.
    parents = list(range(len(candidates)))
    index_by_key = {}

    def root(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for index, row in enumerate(candidates):
        for kind in ("stock_id", "sha256", "perceptual_hash"):
            if row[kind]:
                first = index_by_key.setdefault((kind, row[kind]), index)
                parents[root(index)] = root(first)
    groups = defaultdict(list)
    for index, row in enumerate(candidates):
        groups[root(index)].append(row)
    representatives = []
    for group in groups.values():
        if len({(row["label"], row["reference"]) for row in group}) > 1:
            counts["group_reference_conflicts"] += 1
            for row in group:
                row["review_notes"] = "Different references in the same stock or image group"
            conflicts.extend(group)
            continue
        # Require a stock ID somewhere in the group to support listing-level sampling.
        representative = next((row for row in group if row["stock_id"]), None)
        if representative:
            representatives.append(representative)
        else:
            counts["groups_without_stock_id"] += 1
    counts["eligible_listing_groups"] = len(representatives)
    counts["references_in_agreeing_local_photos"] = len({row["reference"] for row in candidates})
    sample = random.Random(seed).sample(representatives, min(sample_size, len(representatives)))
    counts["sampled_for_review"] = len(sample)
    return counts, sample, conflicts


def https_url(value):
    try:
        url = urlsplit(value)
        return url.scheme == "https" and bool(url.hostname) and url.username is None
    except ValueError:
        return False


def import_feed(rows):
    counts = Counter()
    output = []
    by_image = defaultdict(list)
    for row in rows:
        item = {key: (row.get(key) or "").strip() for key in FEED_FIELDS}
        item.update(status="candidate", reason="")
        if not all(item[key] for key in ("brand", "reference", "listing_id")):
            item.update(status="review", reason="missing_brand_reference_or_listing_id")
        elif not all(https_url(item[key]) for key in ("listing_url", "image_url")):
            item.update(status="review", reason="missing_https_source")
        elif item["rights"] != "approved" or not item["rights_source"]:
            item.update(status="review", reason="photo_use_unconfirmed")
        if https_url(item["image_url"]):
            url = urlsplit(item["image_url"])
            by_image[(url.netloc.casefold(), url.path, url.query)].append(item)
        output.append(item)

    for photos in by_image.values():
        labels = {(photo["brand"].casefold(), photo["reference"].casefold(), photo["variant"].casefold())
                  for photo in photos if photo["brand"] and photo["reference"]}
        if len(labels) > 1:
            for photo in photos:
                photo.update(status="review", reason="same_image_has_conflicting_labels")
        else:
            eligible = [photo for photo in photos if photo["status"] == "candidate"]
            for photo in eligible[1:]:
                photo.update(status="duplicate", reason="same_image_url")
    counts.update(item["status"] for item in output)
    counts["distinct_candidate_references"] = len({(item["brand"].casefold(), item["reference"].casefold())
                                                   for item in output if item["status"] == "candidate"})
    counts["non_rolex_candidate_brands"] = len({item["brand"].casefold()
                                                for item in output if item["status"] == "candidate" and
                                                item["brand"].casefold() != "rolex"})
    counts["locally_available_candidates"] = sum(
        bool(item["local_path"]) and Path(item["local_path"]).is_file()
        for item in output if item["status"] == "candidate"
    )
    return counts, output


def commons_feed(manifest, catalog):
    by_brand = defaultdict(list)
    for item in catalog:
        by_brand[item["brand"].casefold()].append(item)
    for row in manifest:
        known = by_brand[row["family"].replace("_", " ").casefold()]
        matches = references_in(Path(row["title"]).stem, {item["reference"] for item in known})
        reference = next(iter(matches)) if len(matches) == 1 else ""
        model = next((item for item in known if item["reference"] == reference), {})
        # Only pass through licenses explicitly recorded as reusable in this manifest.
        approved = bool(re.fullmatch(r"CC(?:0| BY(?:-SA)? \d+\.\d+)|Public domain", row["licence"]))
        yield {
            "brand": model.get("brand", row["family"].replace("_", " ").title()),
            "model": model.get("model", ""), "reference": reference, "variant": "",
            "listing_id": row["page_url"], "listing_url": row["page_url"], "image_url": row["image_url"],
            "local_path": row["file"], "rights": "approved" if approved else "",
            "rights_source": f'{row["licence"]} | {row["author"]} | {row["page_url"]}' if approved else "",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/manifests/label_pilot"))
    subparsers = parser.add_subparsers(dest="action", required=True)
    audit = subparsers.add_parser("audit")
    audit.add_argument("--manifest", type=Path, default=Path("data/manifests/images.csv"))
    audit.add_argument("--catalog", type=Path, default=Path("src/identify/rolex_variants.json"))
    audit.add_argument("--sample-size", type=int, default=300)
    feed = subparsers.add_parser("import-feed")
    feed.add_argument("input", type=Path)
    feed.add_argument("--commons", action="store_true")
    args = parser.parse_args()
    if args.action == "audit" and args.sample_size < 1:
        parser.error("--sample-size must be positive")
    args.out.mkdir(parents=True, exist_ok=True)
    if args.action == "audit":
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        counts, sample, conflicts = build_audit(read_rows(args.manifest), catalog, args.sample_size)
        fields = ("image_id", "label", "listing_title", "listing_url", "image_url", "local_path",
                  "sha256", "perceptual_hash", "reference", "title_references", "stock_id", *REVIEW_FIELDS)
        write_rows(args.out / "rolex_review_sample.csv", sample, fields)
        write_rows(args.out / "rolex_conflicts.csv", conflicts, fields)
        summary = "rolex_audit"
    else:
        rows = read_rows(args.input, () if args.commons else FEED_FIELDS)
        if args.commons:
            catalog = json.loads(Path("src/identify/watch_catalog.json").read_text(encoding="utf-8"))
            rows = commons_feed(rows, catalog)
        counts, records = import_feed(rows)
        summary = "commons_import" if args.commons else "dealer_import"
        write_rows(args.out / f"{summary}.csv", records, (*FEED_FIELDS, "status", "reason"))
    with (args.out / f"{summary}_summary.json").open("x", encoding="utf-8") as file:
        json.dump(counts, file, indent=2)
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
