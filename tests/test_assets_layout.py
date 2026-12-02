from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {"src/scripts/package_watch_demo.py"}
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
    for name in ("rolex_variants.json", "watch_catalog.json", "referencePhotoMatches.json",
                 "variantPhotos.json", "verifiedReferencePhotos.json"):
        assert (ROOT / "assets" / name).is_file(), name
    for folder in ("reference_gallery", "reference_previews", "variant_gallery", "watch-catalog", "variants"):
        assert (ROOT / "assets/gallery" / folder).is_dir(), folder


def _dist(tmp_path, **files):
    dist = tmp_path / "dist"
    for name, text in files.items():
        path = dist / name.replace("__", "/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return dist


def test_check_dist_rejects_retailer_cdn_host(tmp_path):
    import pytest
    from src.scripts.package_watch_demo import check_dist
    dist = _dist(tmp_path, **{"assets__app.js": 'fetch("https://cdn.shop.example/p/1.jpg")'})
    with pytest.raises(SystemExit, match="private"):
        check_dist(dist, blocked_hosts=["cdn.shop.example"])


def test_check_dist_rejects_private_index_file(tmp_path):
    import pytest
    from src.scripts.package_watch_demo import check_dist
    dist = _dist(tmp_path, **{"models__watch_search_index.npz": "x"})
    with pytest.raises(SystemExit, match="private"):
        check_dist(dist)


def test_check_dist_rejects_manifest_local_paths_and_listing_urls(tmp_path):
    import pytest
    from src.scripts.package_watch_demo import check_dist
    manifest = tmp_path / "m.csv"
    manifest.write_text("brand,model,reference,configuration,local_path,listing_url,retailer,listing_id,split\n"
                        "O,S,1,,data/private/a.jpg,https://shop.example/l/1,shop,1,index\n", encoding="utf-8")
    for leak in ("data/private/a.jpg", "https://shop.example/l/1"):
        dist = _dist(tmp_path / leak.replace("/", "_").replace(":", ""), **{"index.html": f"<p>{leak}</p>"})
        with pytest.raises(SystemExit, match="private"):
            check_dist(dist, private_manifest=manifest)
