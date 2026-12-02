"""Prepare visual review sheets and combine reviewed SwissWatchExpo photos."""

import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageOps

from src.collection.label_pilot import read_rows, write_rows
from src.collection.swisswatchexpo.batch import BATCH_FIELDS
from src.collection.swisswatchexpo.recovery import REVIEW_FIELDS, mark_duplicates, photo_key
from src.collection.validate_images import compute_sha256

FIELDS = (
    "collection_stage", "stock_number", "brand", "model_name", "reference", "product_url",
    "image_url", "page_photo_url", "photo_evidence", "local_path", "sha256", "perceptual_hash",
    "rights_verdict", "image_id", "review_notes",
)


def save_rows(path, rows, fields):
    with TemporaryDirectory(dir=path.parent) as stage:
        temporary = Path(stage) / path.name
        write_rows(temporary, ({field: row.get(field, "") for field in fields} for row in rows), fields)
        temporary.replace(path)


def reviewed_rows(recovery_paths, review_paths, batch_paths=()):
    decisions = {}
    for path in review_paths:
        for row in read_rows(path, REVIEW_FIELDS):
            key = row["image_id"], row["sha256"], row["reference"]
            decision = row["review_status"], row["review_notes"]
            if decision[0] not in {"pass", "exclude"} or decisions.setdefault(key, decision) != decision:
                raise ValueError(f"Invalid or conflicting decision for {row['image_id']}")
    rows = [row for path in recovery_paths for row in read_rows(path)]
    for path in batch_paths:
        for row in read_rows(path, BATCH_FIELDS):
            if row["status"] not in {"review_pending", "duplicate_review_pending", "verified_candidate"}:
                continue
            local = path.parent / row["local_path"]
            rows.append(dict(row, status="source_matched", review_status="pending", image_id=local.stem,
                             local_path=local.as_posix(), page_photo_url=row["image_url"],
                             photo_evidence="gallery"))
    for row in rows:
        decision = decisions.get((row["image_id"], row["sha256"], row["reference"]))
        if decision:
            row["review_status"], row["review_notes"] = decision
    return rows


def make_sheets(recovery, existing, output, *, candidates_only=False):
    prior = read_rows(existing)
    seen = {row["sha256"] for row in prior}
    candidates = [row for row in recovery if row["status"] == "source_matched"
                  and row["sha256"] not in seen and row["review_status"] not in {"pass", "exclude"}]
    mark_duplicates(candidates, prior)
    candidates = [row for row in candidates if row["status"] == "source_matched"]
    output.mkdir(parents=True, exist_ok=True)
    save_rows(output / "candidates.csv", (dict(row, number=i) for i, row in enumerate(candidates, 1)),
              ("number", *FIELDS[1:]))
    if candidates_only:
        print(f"{len(candidates)} new source matches ready for visual review")
        return
    for start in range(0, len(candidates), 48):
        sheet = Image.new("RGB", (1024, 900), "white")
        draw = ImageDraw.Draw(sheet)
        for offset, row in enumerate(candidates[start:start + 48]):
            x, y = offset % 8 * 128, offset // 8 * 150
            with Image.open(row["local_path"]) as photo:
                photo.draft("RGB", (124, 124))
                thumb = ImageOps.contain(ImageOps.exif_transpose(photo).convert("RGB"), (124, 124))
                sheet.paste(thumb, (x + (128 - thumb.width) // 2, y + (124 - thumb.height) // 2))
            draw.text((x + 3, y + 124), f"{start + offset + 1}. {row['reference']}", fill="black")
            draw.text((x + 3, y + 136), row["stock_number"], fill="black")
        sheet.save(output / f"sheet_{start // 48 + 1:02}.jpg", quality=90)
    print(f"{len(candidates)} new source matches ready for visual review")


def assemble(recovery, existing, output, *, collection_stage="SWE-4", confirm_private_reuse=False,
             personal_noncommercial_terms=False):
    rows = read_rows(existing, FIELDS)
    seen = {row["sha256"] for row in rows}
    new = [row for row in recovery if row["status"] == "source_matched"
           and row["review_status"] == "pass" and row["sha256"] not in seen]
    mark_duplicates(new, rows)
    accepted = [dict(row, collection_stage=collection_stage, local_path=Path(row["local_path"]).as_posix())
                for row in new if row["status"] == "source_matched"]
    if personal_noncommercial_terms:
        for row in accepted:
            row["rights_verdict"] = "source_terms_personal_noncommercial"
    combined = rows + accepted
    if confirm_private_reuse:
        for row in combined:
            row["rights_verdict"] = "user_confirmed_private_reuse"
    if len({row["sha256"] for row in combined}) != len(combined):
        raise ValueError("Duplicate file content in reviewed photos")
    if len({photo_key(row["image_url"]) for row in combined}) != len(combined):
        raise ValueError("Duplicate source photo link in reviewed photos")
    output.parent.mkdir(parents=True, exist_ok=True)
    save_rows(output, combined, FIELDS)
    print(dict(photos=len(combined), new_photos=len(accepted),
               references=len({(row["brand"].casefold(), row["reference"].casefold()) for row in combined}),
               listings=len({row["stock_number"] for row in combined}),
               by_brand=dict(Counter(row["brand"] for row in combined)),
               permissions=dict(Counter(row["rights_verdict"] for row in combined))))


def audit(manifest, output):
    rows = read_rows(manifest, FIELDS)
    if len({row["sha256"] for row in rows}) != len(rows):
        raise ValueError("Duplicate file content in reviewed photos")
    if len({photo_key(row["image_url"]) for row in rows}) != len(rows):
        raise ValueError("Duplicate source photo link in reviewed photos")

    def verify(row):
        if compute_sha256(Path(row["local_path"])) != row["sha256"]:
            raise ValueError(f"Photo differs from reviewed file: {row['local_path']}")

    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in pool.map(verify, rows):
            pass
    listings = {}
    groups = defaultdict(list)
    for row in rows:
        label = (row["brand"].casefold(), row["reference"].casefold())
        if listings.setdefault(row["stock_number"], label) != label:
            raise ValueError(f"Stock appears with conflicting labels: {row['stock_number']}")
        groups[row["brand"]].append(row)

    def counts(group):
        return dict(photos=len(group), listings=len({row["stock_number"] for row in group}),
                    references=len({(row["brand"].casefold(), row["reference"].casefold()) for row in group}))

    report = dict(**counts(rows), brands=len(groups), non_rolex_photos=len(rows) - len(groups.get("Rolex", [])),
                  rights=dict(Counter(row["rights_verdict"] for row in rows)),
                  by_brand={brand: counts(group) for brand, group in sorted(groups.items())},
                  manifest_sha256=compute_sha256(manifest))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("sheets", "assemble", "audit"))
    parser.add_argument("recovery", type=Path, nargs="?", help="Existing recovery CSV, if used")
    parser.add_argument("existing", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--extra-recovery", type=Path, action="append", default=[])
    parser.add_argument("--batch", type=Path, action="append", default=[], help="Downloaded product gallery batch")
    parser.add_argument("--reviews", type=Path, action="append", default=[])
    parser.add_argument("--candidates-only", action="store_true", help="Write candidate rows without contact sheets")
    parser.add_argument("--collection-stage", default="SWE-4", help="Stage recorded for newly accepted photos")
    parser.add_argument("--confirm-private-reuse", action="store_true",
                        help="Record user-confirmed private reuse for all photos in the assembled manifest")
    parser.add_argument("--personal-noncommercial-terms", action="store_true",
                        help="Record SwissWatchExpo's personal, noncommercial terms for additions")
    args = parser.parse_args()
    if args.mode == "audit":
        audit(args.existing, args.output)
        return
    recovery_paths = ([args.recovery] if args.recovery else []) + args.extra_recovery
    if not recovery_paths and not args.batch:
        parser.error("Provide a recovery CSV or --batch")
    rows = reviewed_rows(recovery_paths, args.reviews, args.batch)
    if args.mode == "sheets":
        make_sheets(rows, args.existing, args.output, candidates_only=args.candidates_only)
    else:
        assemble(rows, args.existing, args.output, collection_stage=args.collection_stage,
                 confirm_private_reuse=args.confirm_private_reuse,
                 personal_noncommercial_terms=args.personal_noncommercial_terms)


if __name__ == "__main__":
    main()
