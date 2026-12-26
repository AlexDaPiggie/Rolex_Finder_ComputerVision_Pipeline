"""
Auto-filter and review rare-Rolex candidate photos using SigLIP2 ONNX, WatchDetector, and keyword rules.

    python -m src.collection.rare_filter score --manifest data/rare_web/manifest.json --out data/rare_web
    python -m src.collection.rare_filter sheets --report data/rare_web/filter_report.json --out data/rare_web/sheets --statuses keep,review

Outputs:
- filter_report.json: summary counts and per-image scores/reasons
- approved.json: kept candidates grouped by variant_id (consumed by src/training/variant_gallery.py)
- sheets/*.jpg: labeled contact sheets for quick visual review
"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from src.collection.rare_rolex import RARE_KEYWORDS, is_noise
from src.engines.common.siglip_onnx import ImageEncoder, centre_crop, shrink
from src.engines.fast.crop import WatchDetector
from src.engines.fast.identify import family_probabilities, watch_margin
from src.training.variant_gallery import spread

ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = ROOT / "assets/rolex_variants.json"
VARIANT_PHOTOS_PATH = ROOT / "assets/variantPhotos.json"
VARIANTS_DIR = ROOT / "assets/gallery/variants"
HEAD_PATH = ROOT / "models/siglip_head.npz"
SIGLIP_PATH = ROOT / "models/siglip_vision.onnx"
DETECTOR_PATH = ROOT / "models/watch_detector.onnx"

MIN_SIDE = 300
MIN_ASPECT = 0.4
MAX_ASPECT = 2.5
GRAY_DUP_L1 = 4.0
EMB_DUP_COS = 0.985


def check_keyword(variant_id: str, title: str, page: str) -> tuple[bool, bool]:
    """Return (has_rule, keyword_ok). Variants without a RARE_KEYWORDS rule pass by default."""
    pattern = RARE_KEYWORDS.get(variant_id)
    if not pattern:
        return False, True
    haystack = f"{title} {page}".lower()
    return True, bool(re.search(pattern, haystack))


def decide_status(
    *,
    quality_ok: bool,
    noise: bool,
    watch_ok: bool,
    duplicate: bool,
    keyword_ok: bool,
    family_prob: float,
    family_rank: int,
) -> tuple[str, list[str]]:
    """Pure decision rule returning (status, reasons) in {'keep', 'review', 'reject'}."""
    reasons = []
    if not quality_ok:
        reasons.append("bad_image_quality")
    if noise:
        reasons.append("noise_keyword")
    if not watch_ok:
        reasons.append("not_a_watch")
    if duplicate:
        reasons.append("near_duplicate")
    if reasons:
        return "reject", reasons

    if family_rank > 5 and family_prob < 0.02:
        return "reject", ["wrong_family"]

    if not keyword_ok:
        reasons.append("keyword_missing")
    if family_rank > 3 and family_prob < 0.15:
        reasons.append("borderline_family")

    if reasons:
        return "review", reasons
    return "keep", ["ok"]


def _gray_signature(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert("L").resize((24, 24)), dtype="float32")


def _quality_check(path: Path) -> tuple[Image.Image | None, list[str]]:
    if not path.is_file():
        return None, ["missing_file"]
    try:
        with Image.open(path) as handle:
            img = ImageOps.exif_transpose(handle).convert("RGB")
    except Exception:
        return None, ["unreadable_image"]
    w, h = img.size
    if min(w, h) < MIN_SIDE:
        return None, ["too_small"]
    aspect = w / max(h, 1)
    if aspect < MIN_ASPECT or aspect > MAX_ASPECT:
        return None, ["bad_aspect"]
    return img, []


def dedupe_variant_records(
    records: list[dict],
    embeddings: dict[str, np.ndarray],
    gray_sigs: dict[str, np.ndarray],
) -> None:
    """Mark lower-scoring near-duplicates in-place as reject/near_duplicate."""
    ordered = sorted(
        (r for r in records if r["status"] != "reject"),
        key=lambda r: (r["status"] == "keep", r["family_prob"], r["watch_margin"]),
        reverse=True,
    )
    kept_files: list[str] = []
    for rec in ordered:
        fpath = rec["file"]
        emb = embeddings.get(fpath)
        sig = gray_sigs.get(fpath)
        is_dup = False
        for other in kept_files:
            if sig is not None and other in gray_sigs:
                if float(np.abs(sig - gray_sigs[other]).mean()) < GRAY_DUP_L1:
                    is_dup = True
                    break
            if emb is not None and other in embeddings:
                if float(emb @ embeddings[other]) > EMB_DUP_COS:
                    is_dup = True
                    break
        if is_dup:
            rec["status"] = "reject"
            rec["reasons"] = ["near_duplicate"]
        else:
            kept_files.append(fpath)


def build_approved(
    records: list[dict],
    embeddings: dict[str, np.ndarray],
    max_keep: int = 8,
    allow_review_fallback: bool = False,
) -> dict[str, list[dict]]:
    """Select up to max_keep diverse kept candidates per variant_id using greedy k-centre spread."""
    by_vid: dict[str, list[dict]] = {}
    review_by_vid: dict[str, list[dict]] = {}
    for rec in records:
        if rec["status"] == "keep":
            by_vid.setdefault(rec["variant_id"], []).append(rec)
        elif rec["status"] == "review":
            review_by_vid.setdefault(rec["variant_id"], []).append(rec)

    if allow_review_fallback:
        for vid, candidates in review_by_vid.items():
            if by_vid.get(vid):
                continue
            eligible = [
                r for r in candidates
                if (r["family_rank"] <= 3 or r["family_prob"] >= 0.05) and r["watch_margin"] >= 0.0
            ]
            eligible.sort(key=lambda r: r["family_prob"] + r["watch_margin"], reverse=True)
            chosen = eligible[: min(4, max_keep)]
            for item in chosen:
                item["fallback_review"] = True
            if chosen:
                by_vid[vid] = chosen

    approved: dict[str, list[dict]] = {}
    for vid, items in sorted(by_vid.items()):
        if len(items) > max_keep and all(item["file"] in embeddings for item in items):
            vecs = np.stack([embeddings[item["file"]] for item in items])
            chosen_idx = spread(vecs, max_keep)
            chosen_set = set(chosen_idx)
            for idx, item in enumerate(items):
                if idx not in chosen_set and item["status"] == "keep":
                    item["status"] = "review"
                    item["reasons"] = ["capped_by_max_keep"]
            items = [items[i] for i in chosen_idx]
        approved[vid] = [
            {
                "file": item["file"],
                "variant_id": item["variant_id"],
                "family": item["family"],
                "source": item.get("source", ""),
                "source_type": item.get("source_type", ""),
                "page": item.get("page", ""),
                "title": item.get("title", ""),
                "family_prob": item["family_prob"],
                "watch_margin": item["watch_margin"],
                **({"fallback_review": True} if item.get("fallback_review") else {}),
            }
            for item in items
        ]
    return approved


def score_candidates(
    manifest_path: Path,
    out_dir: Path,
    *,
    catalog_path: Path = CATALOG_PATH,
    head_path: Path = HEAD_PATH,
    siglip_path: Path = SIGLIP_PATH,
    detector_path: Path = DETECTOR_PATH,
    max_keep: int = 8,
    threads: int = 4,
    allow_review_fallback: bool = False,
) -> dict:
    """Score all candidates in manifest.json and write filter_report.json and approved.json."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    variant_family = {
        v["id"]: family
        for family, variants in catalog.items()
        for v in variants
    }
    base_dir = manifest_path.parent

    head = np.load(head_path, allow_pickle=False)
    names = [str(n) for n in head["names"]]
    weight, bias, scale = head["weight"], head["bias"], float(head["scale"])
    watch_text, other_text = head["watch_text"], head["other_text"]
    watch_threshold = float(head["watch_threshold"])

    encoder = ImageEncoder(str(siglip_path), threads=threads)
    detector = WatchDetector(detector_path, threads=threads)

    records: list[dict] = []
    embeddings: dict[str, np.ndarray] = {}
    gray_sigs: dict[str, np.ndarray] = {}

    for vid, items in manifest.items():
        vid_records: list[dict] = []
        for item in items:
            rel_file = item["file"]
            img_path = base_dir / rel_file
            family = item.get("family") or variant_family.get(vid, "")
            title = item.get("title", "")
            page = item.get("page", "")
            noise = is_noise(f"{title} {page}")
            _, keyword_ok = check_keyword(vid, title, page)

            img, q_reasons = _quality_check(img_path)
            if img is None:
                vid_records.append({
                    "file": rel_file,
                    "variant_id": vid,
                    "family": family,
                    "source": item.get("source", ""),
                    "source_type": item.get("source_type", ""),
                    "page": page,
                    "title": title,
                    "status": "reject",
                    "reasons": q_reasons + (["noise_keyword"] if noise else []),
                    "watch_margin": -1.0,
                    "has_box": False,
                    "family_prob": 0.0,
                    "family_rank": len(names),
                    "predicted_family": "",
                })
                continue

            whole = shrink(img)
            box = detector.find(whole)
            views = [whole, centre_crop(whole)]
            embs = encoder.embed(views)
            mean_emb = embs.mean(axis=0)
            mean_emb = mean_emb / np.linalg.norm(mean_emb)

            w_margin = watch_margin(embs[0], watch_text, other_text)
            watch_ok = w_margin >= watch_threshold or box is not None

            probs = family_probabilities(embs, weight, bias, scale)
            order = np.argsort(-probs)
            predicted_family = names[int(order[0])]
            if family in names:
                fam_idx = names.index(family)
                fam_prob = float(probs[fam_idx])
                fam_rank = int(np.where(order == fam_idx)[0][0]) + 1
            else:
                fam_prob = 0.0
                fam_rank = len(names)

            status, reasons = decide_status(
                quality_ok=True,
                noise=noise,
                watch_ok=watch_ok,
                duplicate=False,
                keyword_ok=keyword_ok,
                family_prob=fam_prob,
                family_rank=fam_rank,
            )

            embeddings[rel_file] = mean_emb.astype("float32")
            gray_sigs[rel_file] = _gray_signature(whole)
            vid_records.append({
                "file": rel_file,
                "variant_id": vid,
                "family": family,
                "source": item.get("source", ""),
                "source_type": item.get("source_type", ""),
                "page": page,
                "title": title,
                "status": status,
                "reasons": reasons,
                "watch_margin": round(w_margin, 4),
                "has_box": box is not None,
                "family_prob": round(fam_prob, 4),
                "family_rank": fam_rank,
                "predicted_family": predicted_family,
            })

        dedupe_variant_records(vid_records, embeddings, gray_sigs)
        records.extend(vid_records)

    approved = build_approved(records, embeddings, max_keep=max_keep, allow_review_fallback=allow_review_fallback)
    counts = {
        status: sum(1 for r in records if r["status"] == status)
        for status in ("keep", "review", "reject")
    }
    report = {
        "total": len(records),
        "counts": counts,
        "approved_variants": len(approved),
        "records": records,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "filter_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    (out_dir / "approved.json").write_text(json.dumps(approved, indent=1) + "\n", encoding="utf-8")
    print(f"scored {len(records)} candidates: {counts} ({len(approved)} approved variants)")
    return report


def make_sheets(
    report_path: Path,
    out_dir: Path,
    statuses: tuple[str, ...] = ("keep", "review"),
    base_dir: Path | None = None,
) -> list[Path]:
    """Render labeled JPEG contact sheets grouped by status."""
    report = json.loads(report_path.read_text(encoding="utf-8"))
    image_root = base_dir or report_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    tag_map = {"keep": "KEEP", "review": "REV", "reject": "REJ"}
    columns, rows, cell = 6, 5, 220
    per_page = columns * rows
    written: list[Path] = []

    for status in statuses:
        items = [r for r in report["records"] if r["status"] == status]
        if not items:
            continue
        for page in range(0, len(items), per_page):
            sheet = Image.new("RGB", (columns * cell, rows * (cell + 40)), "white")
            draw = ImageDraw.Draw(sheet)
            for idx, rec in enumerate(items[page:page + per_page]):
                x = (idx % columns) * cell
                y = (idx // columns) * (cell + 40)
                img_path = image_root / rec["file"]
                if img_path.is_file():
                    try:
                        with Image.open(img_path) as handle:
                            thumb = ImageOps.exif_transpose(handle).convert("RGB")
                        thumb.thumbnail((cell - 8, cell - 8), Image.Resampling.LANCZOS)
                        sheet.paste(thumb, (x + 4, y + 4))
                    except Exception:
                        pass
                tag = tag_map.get(status, status.upper())
                fname = Path(rec["file"]).name[:18]
                line1 = f"{tag} p={rec['family_prob']:.2f} w={rec['watch_margin']:.2f}"
                line2 = f"{rec['variant_id'][:24]} {fname}"
                draw.text((x + 4, y + cell), line1, fill="black")
                draw.text((x + 4, y + cell + 14), line2[:34], fill="black")
            out_file = out_dir / f"{status}_{page // per_page}.jpg"
            sheet.save(out_file, quality=85)
            written.append(out_file)
    print(f"wrote {len(written)} contact sheet(s) in {out_dir}")
    return written


def promote_to_site_photos(
    approved_path: Path,
    rare_root: Path | None = None,
    variant_photos_path: Path = VARIANT_PHOTOS_PATH,
    variants_dir: Path = VARIANTS_DIR,
) -> int:
    """Promote the top approved photo per missing variant into assets/variantPhotos.json."""
    approved = json.loads(approved_path.read_text(encoding="utf-8"))
    site_photos = json.loads(variant_photos_path.read_text(encoding="utf-8")) if variant_photos_path.is_file() else {}
    source_root = rare_root or approved_path.parent
    variants_dir.mkdir(parents=True, exist_ok=True)
    added = 0

    for vid, items in approved.items():
        if vid in site_photos or not items:
            continue
        best = max(items, key=lambda r: float(r.get("family_prob", 0.0)) + float(r.get("watch_margin", 0.0)))
        src_path = source_root / best["file"]
        if not src_path.is_file():
            continue
        with Image.open(src_path) as handle:
            img = ImageOps.exif_transpose(handle).convert("RGB")
        img.thumbnail((800, 800), Image.Resampling.LANCZOS)
        out_name = f"{vid}.jpg"
        img.save(variants_dir / out_name, quality=88)
        page = best.get("page", "")
        author = best.get("source") or urlparse(page).netloc.removeprefix("www.") or "web"
        site_photos[vid] = {
            "file": out_name,
            "author": author,
            "web": True,
            "page": page,
        }
        added += 1

    ordered = {key: site_photos[key] for key in sorted(site_photos)}
    variant_photos_path.write_text(json.dumps(ordered, indent=1) + "\n", encoding="utf-8")
    print(f"promoted {added} variant(s) into {variant_photos_path} (total {len(ordered)})")
    return added


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score and review rare-Rolex candidate photos.")
    sub = parser.add_subparsers(dest="command", required=True)

    score_cmd = sub.add_parser("score", help="Score candidates and write filter_report.json + approved.json")
    score_cmd.add_argument("--manifest", type=Path, default=ROOT / "data/rare_web/manifest.json")
    score_cmd.add_argument("--out", type=Path, default=ROOT / "data/rare_web")
    score_cmd.add_argument("--max-keep", type=int, default=8)
    score_cmd.add_argument("--threads", type=int, default=4)
    score_cmd.add_argument("--allow-review-fallback", action="store_true")

    sheets_cmd = sub.add_parser("sheets", help="Generate labeled JPEG contact sheets")
    sheets_cmd.add_argument("--report", type=Path, default=ROOT / "data/rare_web/filter_report.json")
    sheets_cmd.add_argument("--out", type=Path, default=ROOT / "data/rare_web/sheets")
    sheets_cmd.add_argument("--statuses", default="keep,review")

    promote_cmd = sub.add_parser("promote", help="Promote approved rare photos into assets/variantPhotos.json")
    promote_cmd.add_argument("--approved", type=Path, default=ROOT / "data/rare_web/approved.json")
    promote_cmd.add_argument("--rare-root", type=Path, default=None)

    args = parser.parse_args(argv)
    if args.command == "score":
        score_candidates(
            args.manifest,
            args.out,
            max_keep=args.max_keep,
            threads=args.threads,
            allow_review_fallback=args.allow_review_fallback,
        )
    elif args.command == "sheets":
        statuses = tuple(s.strip() for s in args.statuses.split(",") if s.strip())
        make_sheets(args.report, args.out, statuses=statuses)
    else:
        promote_to_site_photos(args.approved, rare_root=args.rare_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
