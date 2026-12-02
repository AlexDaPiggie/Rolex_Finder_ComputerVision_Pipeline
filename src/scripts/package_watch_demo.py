"""Stage and verify only the cleared static assets used by the watch demo."""
import argparse
import csv
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.engines.watch_search.index import ASSETS, GALLERY, ROOT, catalog_photos

PUBLIC = ROOT / "front_end/public"
DATA = ROOT / "front_end/src/data"
FRONT_END_JSON = ("variantPhotos.json", "referencePhotoMatches.json")


def source_path(path: str) -> Path:
    """Gallery photos live in assets/gallery; the front end owns everything else under public."""
    relative = path.lstrip("/")
    gallery = GALLERY / relative
    return gallery if gallery.is_file() else PUBLIC / relative


def sync_assets():
    """Copy shared data and gallery folders into the front end (generated, gitignored)."""
    DATA.mkdir(parents=True, exist_ok=True)
    for name in FRONT_END_JSON:
        shutil.copy2(ASSETS / name, DATA / name)
    for folder in sorted(path for path in GALLERY.iterdir() if path.is_dir()):
        shutil.copytree(folder, PUBLIC / folder.name, dirs_exist_ok=True)

SAMPLES = {
    "daytona": {
        "title": "Rolex Cosmograph Daytona Panda", "creator": "Shuntfield",
        "license": "CC BY-SA 4.0", "source_url": "https://commons.wikimedia.org/wiki/File:Rolex_Cosmograph_Daytona_Panda.jpg",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    },
    "cellini": {
        "title": "Rolex Cellini Moonphase ref. 50535", "creator": "EMore98",
        "license": "CC BY-SA 4.0", "source_url": "https://commons.wikimedia.org/wiki/File:Rolex_Cellini_Moonphase_ref._50535.jpg",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    },
    "datejust": {
        "title": "Rolex Datejust 126234", "creator": "ajay_suresh",
        "license": "CC BY 2.0", "source_url": "https://commons.wikimedia.org/wiki/File:Rolex_Datejust_126234.jpg",
        "license_url": "https://creativecommons.org/licenses/by/2.0/",
    },
    "submariner": {
        "title": "The Rolex Submariner Professional", "creator": "Dr.K.",
        "license": "CC BY-SA 3.0", "source_url": "https://commons.wikimedia.org/w/index.php?curid=1610989",
        "license_url": "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    "airking": {
        "title": "Rolex Air-King ref. 126900, 2022", "creator": "EMore98",
        "license": "CC BY-SA 4.0", "source_url": "https://commons.wikimedia.org/w/index.php?curid=151027703",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    },
}


def approved_assets():
    assets = {}
    for row in catalog_photos(include_legacy_rolex=False):
        photo = row.photo
        path = photo["src"]
        if not path.startswith("/") or path.startswith("//") or ".." in Path(path).parts:
            raise ValueError(f"Catalog photo is not a safe local asset: {path}")
        if not photo.get("source_url") or not photo.get("credit") or not photo.get("license") or not photo.get("license_url"):
            raise ValueError(f"Catalog photo lacks public attribution or license evidence: {path}")
        source = source_path(path)
        if not source.is_file():
            raise FileNotFoundError(source)
        assets[path] = {
            "path": path, "source_url": photo["source_url"], "creator": photo["credit"],
            "license": photo["license"], "license_url": photo["license_url"],
            "modifications": photo.get("modifications", ""),
            "references": [{"brand": row.brand, "model": row.model, "reference": row.reference}],
        }

    examples = json.loads((ROOT / "front_end/src/data/examples.json").read_text(encoding="utf-8"))
    for sample in examples:
        meta = SAMPLES[sample["id"]]
        path = sample["image"]
        source = source_path(path)
        if not source.is_file():
            raise FileNotFoundError(source)
        assets.setdefault(path, {"path": path, **meta, "modifications": "Resized for the demo"})

    casio_path = "/watch-catalog/casio-f-91w-1.jpg"
    assert any(row.photo["src"] == casio_path for row in catalog_photos(False)), casio_path
    assets[casio_path]["sample"] = {"id": "casio-f-91w", "label": "Casio F-91W"}
    return assets


def stage(output: Path):
    assets = approved_assets()
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    for asset in assets.values():
        relative = asset["path"].lstrip("/")
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path(relative), target)
    shutil.copy2(PUBLIC / "favicon.svg", output / "favicon.svg")
    (output / "demo-assets.json").write_text(json.dumps(list(assets.values()), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    review_manifest = ROOT / "docs/research/research_notes/watch-search/P5_DEMO_ASSETS.json"
    review_manifest.parent.mkdir(parents=True, exist_ok=True)
    review_manifest.write_text(json.dumps(list(assets.values()), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    credits = ["<!doctype html><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Demo photo credits</title><main><h1>Demo photo credits</h1><ul>"]
    for asset in assets.values():
        credit = asset.get("creator", "Photo credit")
        license_name = asset.get("license", "")
        source_url = asset.get("source_url", "")
        license_url = asset.get("license_url", "")
        credits.append(f'<li><a href="{source_url}">{credit}: {asset["path"]}</a> · <a href="{license_url}">{license_name}</a>{" · " + asset["modifications"] if asset.get("modifications") else ""}</li>')
    credits.append("</ul></main>")
    (output / "examples/credits.html").parent.mkdir(parents=True, exist_ok=True)
    (output / "examples/credits.html").write_text("\n".join(credits), encoding="utf-8")
    return assets


TEXT_SUFFIXES = {".js", ".mjs", ".css", ".html", ".json", ".map", ".txt", ".svg"}


def check_private(dist: Path, private_manifest: Path | None = None, blocked_hosts=()):
    """Fail if the build carries the private retailer index or anything that points at its sources."""
    problems = [path.relative_to(dist).as_posix() for path in dist.rglob("*")
                if path.is_file() and (path.suffix == ".npz" or "watch_search_index" in path.name)]
    needles = list(blocked_hosts)
    if private_manifest:
        with Path(private_manifest).open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                needles += [value for value in (row.get("local_path"), row.get("listing_url")) if value]
    needles = sorted({n for n in needles if n} | {n.replace("\\", "/") for n in needles if n})
    for path in dist.rglob("*"):
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
            text = path.read_text(encoding="utf-8", errors="ignore")
            problems += [f"{path.relative_to(dist).as_posix()} mentions {needle}" for needle in needles if needle in text]
    if problems:
        raise SystemExit(f"Dist leaks private retailer data (private index check failed): {problems[:10]}")


def check_dist(dist: Path, private_manifest: Path | None = None, blocked_hosts=()):
    check_private(dist, private_manifest, blocked_hosts)
    assets = approved_assets()
    expected = {asset["path"].lstrip("/") for asset in assets.values()} | {"demo-assets.json", "examples/credits.html", "favicon.svg", "index.html"}
    found = {path.relative_to(dist).as_posix() for path in dist.rglob("*") if path.is_file() and path.parent != dist / "assets"}
    # Vite's generated JS, CSS and maps live under assets/; everything else is copied public content.
    unexpected = found - expected
    missing = expected - found
    if unexpected or missing:
        raise SystemExit(f"Demo asset check failed. Unexpected: {sorted(unexpected)}; missing: {sorted(missing)}")
    approved_images = {asset["path"].lstrip("/") for asset in assets.values()} | {"favicon.svg"}
    image_suffixes = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"}
    built_images = {
        path.relative_to(dist).as_posix()
        for path in dist.rglob("*")
        if path.is_file() and path.suffix.lower() in image_suffixes
    }
    if built_images != approved_images:
        raise SystemExit(f"Built image files do not match approved list. Unexpected: {sorted(built_images - approved_images)}; missing: {sorted(approved_images - built_images)}")
    source = (ROOT / "front_end/src/utils/demoAssets.js").read_text(encoding="utf-8")
    allowlist = source.split("const APPROVED_PATHS = new Set([", 1)[1].split("]);", 1)[0]
    allowed_urls = set(re.findall(r'"(/[^"\n]+)"', allowlist))
    if allowed_urls != set(assets):
        raise SystemExit(f"Frontend candidate image URLs differ from approved list. Unexpected: {sorted(allowed_urls - set(assets))}; missing: {sorted(set(assets) - allowed_urls)}")
    print(f"PASS demo asset check: {len(assets)} approved image URLs; no private gallery files in dist")
    for path in sorted(assets):
        if not (dist / path.lstrip("/")).is_file():
            raise SystemExit(f"Missing approved image URL from built output: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", action="store_true", help="Copy assets/ data and galleries into front_end")
    parser.add_argument("--stage", type=Path, help="Output directory used by the production Vite build")
    parser.add_argument("--check-dist", type=Path, help="Check a built frontend directory against the approved list")
    parser.add_argument("--private-manifest", type=Path, help="Retailer manifest whose paths and URLs must not appear in dist")
    parser.add_argument("--blocked-host", action="append", default=[], help="Retailer CDN host that must not appear in dist")
    args = parser.parse_args()
    if args.sync:
        sync_assets()
    if args.stage:
        assets = stage(args.stage)
        print(f"Staged {len(assets)} approved image URLs")
    if args.check_dist:
        check_dist(args.check_dist, args.private_manifest, args.blocked_host)
    if not (args.sync or args.stage or args.check_dist):
        parser.error("choose --sync, --stage or --check-dist")


if __name__ == "__main__":
    main()
