import csv
import json

import pytest

from src.collection import retailer_product_extract as extract


def product(**overrides):
    value = {
        "@context": "https://schema.org", "@type": "Product",
        "productID": "listing-123", "name": "Seiko 5 Sports",
        "brand": {"@type": "Brand", "name": "Seiko"},
        "model": "SNK063J5", "mpn": "SNK063J5", "sku": "SHOP-44",
        "image": ["https://img.example/watch-front.jpg", "https://img.example/watch-side.jpg"],
        "offers": {"@type": "Offer", "sku": "SHOP-44", "seller": {"name": "Jomashop"}},
    }
    value.update(overrides)
    return value


def page(data):
    return '<html><head><meta property="og:image" content="https://img.example/og.jpg"></head><script type="application/ld+json">' + json.dumps(data) + "</script></html>"


def test_jomashop_jsonld_separates_sku_reference_and_emits_image_provenance():
    rows = extract.parse_page(page(product()), "jomashop", "https://www.jomashop.com/seiko-watch-snk063j5.html")
    assert len(rows) == 2
    row = rows[0]
    assert row["listing_id"] == "listing-123"
    assert row["variant_id"] == "SHOP-44"
    assert row["retailer_sku"] == "SHOP-44"
    assert row["manufacturer_reference"] == "SNK063J5"
    assert row["retailer_sku"] != row["manufacturer_reference"]
    assert row["brand_status"] == row["reference_status"] == "present"
    assert row["reference_source"] == "jsonld:Product:mpn"
    assert row["image_source"] == "jsonld:Product:image"
    assert row["seller"] == "Jomashop"


def test_macys_url_id_and_product_images_remain_scoped_to_each_product_node():
    html = page({"@graph": [product(productID="variant-a", mpn="FS4795", sku="M-1",
                                    offers={"@type": "Offer", "sku": "M-1", "seller": {"name": "Macy's"}}),
                             product(productID="variant-b", mpn="FS4800", sku="M-2",
                                     offers={"@type": "Offer", "sku": "M-2", "seller": {"name": "Macy's"}})]})
    rows = extract.parse_page(html, "macys", "https://www.macys.com/shop/product/fossil-watch?ID=781685")
    assert rows[0]["listing_id"] == "781685"
    assert len(rows) == 4
    assert {(r["manufacturer_reference"], r["retailer_sku"], r["variant_id"])
            for r in rows} == {("FS4795", "M-1", "M-1"), ("FS4800", "M-2", "M-2")}
    assert all(r["reference_status"] == "present" for r in rows)
    assert all("og.jpg" not in r["image_url"] for r in rows)
    assert {r["listing_id"] for r in rows} == {"781685"}


def test_multiple_offer_skus_do_not_assign_one_variant_to_gallery_images():
    node = product(sku=None, offers=[{"sku": "SIZE-A"}, {"sku": "SIZE-B"}])
    rows = extract.parse_page(page(node), "jomashop", "https://www.jomashop.com/watch.html")
    assert len(rows) == 2
    assert all(r["variant_id"] == "" for r in rows)
    assert all(json.loads(r["source_record"])["variant_status"] == "ambiguous" for r in rows)
    assert all(r["retailer_sku"] == "SIZE-A | SIZE-B" for r in rows)


def test_metadata_image_is_only_a_single_candidate_fallback():
    single = extract.parse_page(page(product(image=[])), "jomashop", "https://www.jomashop.com/watch.html")
    assert len(single) == 1 and single[0]["image_url"].endswith("og.jpg")
    multi = extract.parse_page(page({"@graph": [product(image=[]), product(productID="second", image=[])]}),
                               "jomashop", "https://www.jomashop.com/watch.html")
    assert len(multi) == 2
    assert all(not r["image_url"] and r["image_source"] == "missing" for r in multi)


def test_missing_labels_remain_missing_and_title_is_not_inferred():
    rows = extract.parse_page('<meta property="og:title" content="Fossil Dean FS4795">', "macys",
                              "https://www.macys.com/shop/product/watch?ID=123")
    row = rows[0]
    assert row["title"] == "Fossil Dean FS4795"
    assert row["brand_status"] == row["model_status"] == row["reference_status"] == "missing"
    assert row["manufacturer_reference"] == ""
    assert row["image_url"] == ""


def test_approved_export_and_real_cli_write_csv(tmp_path):
    source = tmp_path / "approved.json"
    source.write_text(json.dumps([{"web_id": "781685", "variant": "A", "brand": "Fossil",
                                  "model_name": "Dean", "reference": "FS4795", "sku": "MAC-2",
                                  "image_urls": ["https://img.example/a.jpg", "https://img.example/b.jpg"]}]), encoding="utf-8")
    output = tmp_path / "manifest.csv"
    extract.main(["--retailer", "macys", "--export", str(source), "--output", str(output)])
    with output.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 2
    assert rows[0]["listing_id"] == "781685"
    assert rows[0]["manufacturer_reference"] == "FS4795"
    assert rows[0]["retailer_sku"] == "MAC-2"
    assert rows[0]["image_source"] == rows[1]["image_source"] == "approved_export"
    assert rows[1]["image_url"].endswith("b.jpg")


def test_export_empty_image_list_emits_missing_image_row_and_keeps_identity(tmp_path):
    source = tmp_path / "empty.json"
    source.write_text(json.dumps([{"web_id": "item-7", "variant": "blue", "image_urls": []}]), encoding="utf-8")
    rows = extract.read_export(source, "macys")
    assert len(rows) == 1
    assert rows[0]["listing_id"] == "item-7" and rows[0]["variant_id"] == "blue"
    assert rows[0]["image_url"] == "" and rows[0]["image_source"] == "missing"


def test_export_rejects_invalid_image_urls_shape_with_record_context(tmp_path):
    source = tmp_path / "bad.json"
    source.write_text(json.dumps([{"web_id": "item-8", "image_urls": "not-an-array"}]), encoding="utf-8")
    with pytest.raises(ValueError, match="record 1 image_urls must be a list"):
        extract.read_export(source, "macys")


def test_saved_html_cli_writes_jsonl(tmp_path):
    html = tmp_path / "page.html"
    html.write_text(page(product()), encoding="utf-8")
    output = tmp_path / "manifest.jsonl"
    extract.main(["--retailer", "jomashop", "--html", str(html), "--page-url",
                  "https://www.jomashop.com/seiko-watch-snk063j5.html", "--format", "jsonl", "--output", str(output)])
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 2
    assert rows[0]["retailer"] == "jomashop"


def test_fetch_checks_redirect_domain_and_does_not_follow_out_of_scope():
    class Response:
        is_redirect = True
        is_permanent_redirect = False
        headers = {"Location": "https://other.example/watch"}

    class Session:
        called = 0

        def get(self, *args, **kwargs):
            self.called += 1
            return Response()

    session = Session()
    with pytest.raises(ValueError, match="approved jomashop host"):
        extract.fetch_page("https://www.jomashop.com/watch.html", "jomashop", 0, session)
    assert session.called == 1


def test_fetch_paces_each_allowed_redirect_and_rejects_nonstandard_port(monkeypatch):
    class Response:
        def __init__(self, redirect=False):
            self.is_redirect = redirect
            self.is_permanent_redirect = False
            self.headers = {"Location": "/final.html"} if redirect else {}
            self.text = "ok"

        def raise_for_status(self):
            pass

    class Session:
        called = 0

        def get(self, *args, **kwargs):
            self.called += 1
            return Response(redirect=self.called == 1)

    sleeps = []
    monkeypatch.setattr(extract.time, "sleep", sleeps.append)
    session = Session()
    _, final_url = extract.fetch_page("https://www.jomashop.com/watch.html", "jomashop", 0.25, session)
    assert final_url.endswith("/final.html")
    assert sleeps == [0.25, 0.25]
    with pytest.raises(ValueError, match="approved jomashop host"):
        extract._check_url("https://www.jomashop.com:8443/watch.html", "jomashop")


def test_cli_requires_explicit_fetch_and_scoped_https_urls():
    with pytest.raises(SystemExit):
        extract.main(["--retailer", "jomashop", "--url", "https://www.jomashop.com/a.html", "--output", "x.csv"])
    with pytest.raises(ValueError, match="HTTPS"):
        extract._check_url("http://www.macys.com/a", "macys")
    with pytest.raises(ValueError, match="approved macys host"):
        extract._check_url("https://evil.example/a", "macys")
