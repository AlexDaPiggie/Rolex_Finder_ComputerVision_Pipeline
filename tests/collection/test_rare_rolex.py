import json
from pathlib import Path

from src.collection.rare_rolex import (
    RARE_KEYWORDS,
    is_noise,
    load_catalog,
    match_listing_to_variants,
    parse_tropicalwatch_detail,
    parse_tropicalwatch_index,
    rare_variant_ids,
)

ROOT = Path(__file__).resolve().parents[2]


def test_catalog_schema_and_uniqueness():
    catalog = load_catalog(ROOT / "assets/rolex_variants.json")
    assert len(catalog) == 16
    seen_ids = set()
    for family, variants in catalog.items():
        assert isinstance(variants, list) and variants, family
        for variant in variants:
            vid = variant["id"]
            assert vid not in seen_ids, f"duplicate id: {vid}"
            seen_ids.add(vid)
            assert variant["display_name"]
            assert isinstance(variant["reference_examples"], list) and variant["reference_examples"]
            assert variant["clip_text"]
    assert len(seen_ids) >= 150
    for kw_id in RARE_KEYWORDS:
        assert kw_id in seen_ids, f"RARE_KEYWORDS id missing from catalog: {kw_id}"


def test_rare_variant_ids_includes_missing(tmp_path):
    catalog = load_catalog(ROOT / "assets/rolex_variants.json")
    vp = tmp_path / "variantPhotos.json"
    vp.write_text(json.dumps({"daytona_panda": {"file": "a.jpg"}}), encoding="utf-8")
    ids = rare_variant_ids(catalog, vp)
    assert "daytona_eye_of_the_tiger" in ids
    assert "daytona_le_mans" in ids


def test_noise_detection():
    assert is_noise("Custom Aftermarket Rolex Daytona Rainbow")
    assert is_noise("Rolex Submariner 1680 Bezel Insert Only")
    assert not is_noise("1971 Rolex Submariner 1680 Red Sub")


def test_match_listing_to_variants():
    catalog = load_catalog(ROOT / "assets/rolex_variants.json")
    matches = match_listing_to_variants(
        "1972 Rolex Submariner 1680 Red Sub Feet First",
        "https://tropicalwatch.com/watches/1972-rolex-submariner-1680-red-sub/abc",
        catalog,
    )
    assert ("submariner", "submariner_red_1680") in matches
    assert match_listing_to_variants(
        "Custom Aftermarket Rolex Submariner 1680 Red Sub",
        "https://example.com/custom-red-sub",
        catalog,
    ) == []


def test_parse_tropicalwatch_index_and_detail():
    index_html = """
    <html><body>
      <a href="/brands/rolex">Rolex</a>
      <a href="/watches/1972-rolex-submariner-1680-red-sub/abc1">Red Sub</a>
      <a href="/watches/1972-rolex-submariner-1680-red-sub/abc1?ref=home">Dup</a>
      <a href="/watches/1985-rolex-day-date-18038-onyx/xyz2">Onyx</a>
    </body></html>
    """
    urls = parse_tropicalwatch_index(index_html, "https://tropicalwatch.com")
    assert urls == [
        "https://tropicalwatch.com/watches/1972-rolex-submariner-1680-red-sub/abc1",
        "https://tropicalwatch.com/watches/1985-rolex-day-date-18038-onyx/xyz2",
    ]

    detail_html = """
    <html>
      <head><title>1972 Rolex Submariner 1680 Red Sub | Tropical Watch</title></head>
      <body>
        <h1>1972 Rolex Submariner 1680 Red Sub</h1>
        <img src="https://d29ueykkv8fpnq.cloudfront.net/photo1" />
        <img src="https://d29ueykkv8fpnq.cloudfront.net/photo1" />
        <img src="/assets/logo.png" />
        <img data-src="https://d29ueykkv8fpnq.cloudfront.net/photo2" />
      </body>
    </html>
    """
    title, imgs = parse_tropicalwatch_detail(
        detail_html,
        "https://tropicalwatch.com/watches/1972-rolex-submariner-1680-red-sub/abc1",
    )
    assert title == "1972 Rolex Submariner 1680 Red Sub"
    assert imgs == [
        "https://d29ueykkv8fpnq.cloudfront.net/photo1",
        "https://d29ueykkv8fpnq.cloudfront.net/photo2",
    ]
