from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# both only write front-end assets; neither is part of the backend
ALLOWED = {"src/scripts/sync_front_end_assets.py", "src/scripts/make_how_it_works_assets.py"}
DEPLOY_FILES = ("modal_fast.py", "modal_standard.py", "Dockerfile")


def test_backend_does_not_read_front_end():
    offenders = []
    for base in ("src", "deploy", "experiments"):
        for path in (ROOT / base).rglob("*"):
            if not path.is_file() or path.suffix in {".pyc", ".npz", ".json", ".jpg"}:
                continue
            rel = path.relative_to(ROOT).as_posix()
            if rel in ALLOWED:
                continue
            if "front_end/" in path.read_text(encoding="utf-8", errors="ignore"):
                offenders.append(rel)
    assert offenders == []


def test_deploy_copies_assets():
    missing = [name for name in DEPLOY_FILES if "assets" not in (ROOT / "deploy" / name).read_text(encoding="utf-8")]
    assert missing == []


def test_shared_assets_exist():
    for name in ("rolex_variants.json", "referencePhotoMatches.json",
                 "variantPhotos.json", "verifiedReferencePhotos.json"):
        assert (ROOT / "assets" / name).is_file(), name
    for folder in ("reference_gallery", "reference_previews", "variant_gallery", "variants"):
        assert (ROOT / "assets/gallery" / folder).is_dir(), folder
