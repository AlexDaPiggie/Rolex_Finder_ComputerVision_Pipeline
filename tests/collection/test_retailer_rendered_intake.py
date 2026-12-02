import hashlib
from io import BytesIO
import json
from pathlib import Path

import pytest
from PIL import Image

from src.collection import retailer_rendered_intake as intake


ROOT = Path(__file__).resolve().parents[2]
LIVE = ROOT / "data" / "retailer-intake" / "live-2026-11-29"
FRAME = ROOT / "data" / "retailer-intake" / "wf2-frame-2026-11-29"


def test_saved_rendered_examples_keep_images_listing_scoped_and_prefer_full_views():
    joma = json.loads((LIVE / "jomashop-rendered.json").read_text(encoding="utf-8"))
    macys = json.loads((LIVE / "macys-rendered.json").read_text(encoding="utf-8"))

    joma_record = intake.parse_rendered("jomashop", joma, "jomashop-rendered.json")
    assert joma_record["listing_id"] == "seiko-seiko-5-watch-snk063j5.html"
    assert joma_record["model_hint"] == "SNK063J5"
    assert len(joma_record["assets"]) == 3
    assert all("snk063j5" in asset["url"] for asset in joma_record["assets"])
    assert all("width=800" in asset["url"] or "height=800" in asset["url"] or "width=" not in asset["url"]
               for asset in joma_record["assets"])
    assert all("350x350" not in asset["url"] for asset in joma_record["assets"])
    assert all(asset.get("rendition_url") for asset in joma_record["assets"])
    assert joma_record["source_record"]["flat_page_images_ignored"] > 30

    macys_record = intake.parse_rendered("macys", macys, "macys-rendered.json")
    assert macys_record["listing_id"] == "781685"
    assert macys_record["model_hint"] == "FS4795"
    assert len(macys_record["assets"]) == 1
    assert "1454191_fpx.tif" in macys_record["assets"][0]["url"]
    assert "wid=327" in macys_record["assets"][0]["url"]
    assert "wid=1200" in macys_record["assets"][0]["rendition_url"]
    assert macys_record["assets"][0]["source"] == "rendered_metadata:og:image"


def test_category_discovery_keeps_only_image_linked_product_cards_and_canonical_urls():
    joma = json.loads((FRAME / "jomashop-fashion-01.json").read_text(encoding="utf-8"))
    macys = json.loads((FRAME / "macys-watches-01.json").read_text(encoding="utf-8"))
    joma_candidates = intake.discover_listing_candidates("jomashop", joma)
    macys_candidates = intake.discover_listing_candidates("macys", macys)

    assert 50 < len(joma_candidates) < 100
    assert all(c["listing_url"].startswith("https://www.jomashop.com/") for c in joma_candidates)
    assert all(c["listing_url"].endswith(".html") for c in joma_candidates)
    assert all("cdn2.jomashop.com/media/catalog/product" in c["image_url"] for c in joma_candidates)
    assert all(c["status"] == "discovery_candidate" for c in joma_candidates)
    assert all(c["listing_id"] == "" for c in joma_candidates)  # slug is not an immutable retailer ID
    joma_category_record = intake.parse_rendered("jomashop", joma)
    macys_category_record = intake.parse_rendered("macys", macys)
    assert joma_category_record["assets"] == [] and joma_category_record["listing_id"] == ""
    assert macys_category_record["assets"] == [] and macys_category_record["listing_id"] == ""

    assert 40 < len(macys_candidates) < 70
    assert all("/shop/product/" in c["listing_url"] for c in macys_candidates)
    assert all(c["image_url"].startswith("https://slimages.macysassets.com/") for c in macys_candidates)
    assert all("cm_" not in c["listing_url"] and "&" not in c["listing_url"] for c in macys_candidates)
    assert macys_candidates[0]["listing_id"].isdigit()


class _Response:
    def __init__(self, content=None, headers=None, redirect=False, url=""):
        content = content if content is not None else _image_bytes()
        self.content = content
        self.headers = headers or {"Content-Type": "image/png"}
        self.is_redirect = redirect
        self.is_permanent_redirect = False
        self.url = url

    def raise_for_status(self):
        return None

    def iter_content(self, chunk_size):
        for start in range(0, len(self.content), chunk_size):
            yield self.content[start:start + chunk_size]


def _image_bytes(fmt="PNG"):
    output = BytesIO()
    Image.new("RGB", (19, 13), color=(32, 70, 110)).save(output, format=fmt)
    return output.getvalue()


class _Session:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def test_mock_download_records_real_file_checksum_format_provenance_and_failures(tmp_path):
    image = _image_bytes()
    record = {
        "retailer": "jomashop", "listing_id": "listing-8",
        "assets": [
            {"ordinal": 1, "url": "https://cdn2.jomashop.com/media/watch.png", "source": "product_gallery"},
            {"ordinal": 2, "url": "https://cdn2.jomashop.com/media/bad.png", "source": "product_gallery"},
        ],
    }
    session = _Session([_Response(image), _Response(redirect=True)])
    results = intake.download_assets([record], tmp_path, session=session)[0]["download_results"]

    assert len(session.calls) == 2
    assert all(call[1]["allow_redirects"] is False for call in session.calls)
    assert results[0]["status"] == "downloaded"
    written = tmp_path / results[0]["path"]
    assert written.suffix == ".png"
    assert written.read_bytes() == image
    assert results[0]["sha256"] == hashlib.sha256(image).hexdigest()
    assert results[0]["bytes"] == len(image)
    assert results[0]["content_type"] == "image/png"
    assert results[0]["width"] == 19 and results[0]["height"] == 13
    assert results[0]["final_url"] == record["assets"][0]["url"]
    assert results[0]["retrieved_at"]
    assert results[1]["status"] == "failed" and "redirect refused" in results[1]["error"]


def test_download_and_manifest_never_overwrite(tmp_path):
    record = {"retailer": "macys", "listing_id": "781685", "assets": [
        {"ordinal": 1, "url": "https://slimages.macysassets.com/asset.tif", "source": "og:image"},
    ]}
    output_dir = tmp_path
    session = _Session([_Response(_image_bytes("TIFF"), {"Content-Type": "image/tiff"})])
    first = intake.download_assets([record], output_dir, session=session)[0]["download_results"][0]
    target = tmp_path / first["path"]
    assert target.suffix == ".tif"
    assert target.read_bytes() == _image_bytes("TIFF")
    second = intake.download_assets([record], output_dir,
                                    session=_Session([_Response(_image_bytes("TIFF"), {"Content-Type": "image/tiff"})]))[0]["download_results"][0]
    assert second["status"] == "failed" and "refusing to overwrite" in second["error"]
    assert target.read_bytes() == _image_bytes("TIFF")

    manifest = tmp_path / "manifest.json"
    manifest.write_text("keep", encoding="utf-8")
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        intake.run("macys", [], manifest)
    assert manifest.read_text(encoding="utf-8") == "keep"


def test_saved_replay_cli_writes_deterministic_manifest_and_obeys_batch_bound(tmp_path):
    source = LIVE / "macys-rendered.json"
    output = tmp_path / "manifest.json"
    intake.main(["--retailer", "macys", "--input", str(source), "--output", str(output)])
    record = json.loads(output.read_text(encoding="utf-8"))[0]
    assert record["listing_id"] == "781685"
    assert record["source_record"]["source_path"] == str(source)
    with pytest.raises(ValueError, match="limit is 1"):
        intake.run("macys", [source, source], tmp_path / "bounded.json", max_urls=1)


def test_rendered_page_and_asset_hosts_are_checked_before_use():
    payload = {
        "markdown": "",
        "metadata": {"sourceURL": "https://evil.example/item", "statusCode": 200},
        "images": [],
    }
    with pytest.raises(ValueError, match="approved macys page host"):
        intake.parse_rendered("macys", payload)
    with pytest.raises(ValueError, match="approved jomashop image host"):
        intake._check_image_url("jomashop", "https://evil.example/image.jpg")


def test_rendered_sitemap_links_are_canonicalized_as_discovery_only():
    payload = {
        "markdown": "<urlset><url><loc>https://www.macys.com/shop/product/watch?ID=55&amp;cm_sp=promo</loc></url></urlset>",
        "metadata": {"sourceURL": "https://www.macys.com/sitemap.xml"},
        "links": [],
    }
    links = intake._discover_links("macys", payload, payload["metadata"]["sourceURL"])
    assert links == ["https://www.macys.com/shop/product/watch?ID=55"]


def test_full_page_macy_replay_extracts_style_only_from_target_product_details():
    replay = json.loads((FRAME / "macys-full-page-probe.json").read_text(encoding="utf-8"))
    record = intake.parse_rendered("macys", replay, "macys-full-page-probe.json")
    assert record["model_hint"] == "AW1810-85L"

    replay["markdown"] = "## Also Viewed\nStyle #WRONG123\n\n## Product Details\nNo reference here"
    replay["metadata"]["og:title"] = "Plain Citizen Watch"
    assert intake.parse_rendered("macys", replay)["model_hint"] == ""


def test_product_replay_examples_parse_to_listing_scoped_records():
    joma = json.loads((FRAME / "jomashop-product-replay-v1.json").read_text(encoding="utf-8"))
    macys = json.loads((FRAME / "macys-product-replay-v1.json").read_text(encoding="utf-8"))
    assert len(joma) == len(macys) == 12
    assert all(record["listing_id"] and record["listing_url"].startswith("https://www.jomashop.com/")
               for record in joma)
    assert all(record["listing_id"] and "/shop/product/" in record["listing_url"] for record in macys)
    assert all("slimages.macysassets.com" in asset["url"]
               for record in macys for asset in record["assets"])


def test_firecrawl_uses_cross_platform_discovery_and_retailer_route(monkeypatch, tmp_path):
    entry = tmp_path / "node_modules" / "firecrawl-cli" / "dist" / "index.js"
    entry.parent.mkdir(parents=True)
    entry.touch()
    tools = {"firecrawl": str(tmp_path / "firecrawl.cmd"), "node": str(tmp_path / "node.exe")}
    monkeypatch.setattr(intake.shutil, "which", tools.get)
    monkeypatch.setattr(intake.sys, "platform", "win32")
    monkeypatch.setattr(intake.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(intake.time, "sleep", lambda seconds: None)
    calls = []
    current_raw = None

    class Result:
        returncode = 0
        stdout = '{"markdown":"## Product Details\\nStyle #AB123","metadata":{},"images":[]}'
        stderr = ""

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        current_raw.write_text(Result.stdout, encoding="utf-8")
        return Result()

    monkeypatch.setattr(intake.subprocess, "run", fake_run)
    for retailer, expected_flags in [
        ("jomashop", ["--only-main-content", "markdown,images", "1800"]),
        ("macys", ["markdown,html,images", "3500"]),
    ]:
        raw = tmp_path / f"{retailer}.json"
        current_raw = raw
        intake._run_firecrawl(retailer, "https://www.macys.com/shop/product/x?ID=1&cm=promo" if retailer == "macys"
                              else "https://www.jomashop.com/x.html", raw)
        command = calls[-1][0]
        assert command[:2] == [tools["node"], str(entry)]
        assert all(flag in command for flag in expected_flags)
        if retailer == "macys":
            assert "https://www.macys.com/shop/product/x?ID=1&cm=promo" in command


def test_live_batch_records_page_error_and_stops_after_rate_limit(monkeypatch, tmp_path):
    urls = tmp_path / "urls.txt"
    urls.write_text("\n".join([
        "https://www.macys.com/shop/product/a?ID=1",
        "https://www.macys.com/shop/product/b?ID=2",
        "https://www.macys.com/shop/product/c?ID=3",
    ]), encoding="utf-8")
    calls = []

    def fail_first(retailer, url, raw_path):
        calls.append(url)
        raise RuntimeError("Firecrawl HTTP 429 rate limit")

    monkeypatch.setattr(intake, "_run_firecrawl", fail_first)
    output = tmp_path / "manifest.json"
    records = intake.run("macys", [], output, urls_file=urls, firecrawl=True)
    assert len(calls) == 1
    assert len(records) == 3
    assert records[0]["status"] == "failed"
    assert "429" in records[0]["source_record"]["error"]
    assert records[1]["source_record"]["error"] == "Skipped after Firecrawl rate limit (429)"
    assert records[2]["source_record"]["error"] == "Skipped after Firecrawl rate limit (429)"
    assert len(json.loads(output.read_text(encoding="utf-8"))) == 3

