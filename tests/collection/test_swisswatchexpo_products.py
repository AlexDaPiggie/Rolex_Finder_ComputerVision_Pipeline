import pytest

from src.collection.swisswatchexpo.discover import catalog_products
from src.collection.swisswatchexpo.products import collect, parse_product

PRODUCT_URL = (
    "https://www.swisswatchexpo.com/watches/"
    "rolex-submariner-steel-black-ceramic-bezel-mens-watch-126610-76848/"
)
IMAGE = "https://cdn.swisswatchexpo.com/productphotos/1/19/rolex-126610-76848_947b7"
PAGE = f"""
<table>
 <tr><th> Stock Number: </th><td>76848</td></tr>
 <tr><th> Brand: </th><td>Rolex</td></tr>
 <tr><th> Model Name: </th><td>Rolex Submariner 126610</td></tr>
 <tr><th> Model Number: </th><td>126610LN</td></tr>
</table>
<a href="#"><img src="data:image/png;base64,AA"
  srcset="{IMAGE}_md.jpg 1090w, data:image/png;base64,AA 1w" alt="Watch from the front"></a>
<img src="{IMAGE}_sm.jpg" alt="Watch face">
<img src="{IMAGE.replace('947b7', '12345')}.jpg" alt="Watch box for black dial model">
<img src="{IMAGE.replace('947b7', '23456')}.jpg" alt="Watch face against a ruler">
<img src="{IMAGE.replace('76848', '76849')}.jpg" alt="Another watch from the front">
"""


def test_catalog_uses_matching_stock_and_brand_from_listing_cards():
    page = """
    <a href="/watches/audemars-piguet/code-1159/">Code 1159</a>
    <a href="/watches/audemars-piguet-watch-81698/">Watch Stock Number: 81698</a>
    <a href="/watches/audemars-piguet-watch-81699/">Watch Stock Number: 90000</a>
    <a href="/watches/rolex-watch-81697/">Watch Stock Number: 81697</a>
    """
    catalog = "https://www.swisswatchexpo.com/watches/audemars-piguet/"
    assert list(catalog_products(page, catalog, "audemars-piguet")) == [
        ("81698", "https://www.swisswatchexpo.com/watches/audemars-piguet-watch-81698/"),
    ]


def test_uses_model_number_and_stock_matched_responsive_image():
    rows = parse_product(PAGE, PRODUCT_URL)
    assert len(rows) == 1
    assert rows[0]["reference"] == "126610LN"
    assert rows[0]["stock_number"] == "76848"
    assert rows[0]["image_url"] == IMAGE + "_md.jpg"


def test_missing_or_conflicting_number_stays_out_of_pilot():
    with pytest.raises(ValueError, match="Missing exact model number"):
        parse_product(PAGE.replace("Model Number:", "Unknown:"), PRODUCT_URL)
    with pytest.raises(ValueError, match="Stock number"):
        parse_product(PAGE, PRODUCT_URL.replace("76848", "76849"))


def test_conflicting_title_and_gallery_code_requires_review():
    conflict = PAGE.replace("126610LN", "WSTA0028").replace("126610</td>", "W5200003</td>")
    conflict = conflict.replace("Watch from the front", "Watch W5200003 from the front")
    with pytest.raises(ValueError, match="WSTA0028 conflicts with gallery caption \\(W5200003\\)"):
        parse_product(conflict, PRODUCT_URL)


def test_caption_can_confirm_full_reference_when_title_abbreviates_it():
    page = PAGE.replace("Watch from the front", "Watch 126610LN from the front")
    assert parse_product(page, PRODUCT_URL)[0]["reference"] == "126610LN"


def test_collection_resumes_without_refetching_saved_product(tmp_path, monkeypatch):
    seen = []

    class Session:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get(self, url, timeout):
            seen.append(url)
            return self

        text = PAGE
        url = PRODUCT_URL

        def raise_for_status(self):
            pass

    monkeypatch.setattr("src.collection.swisswatchexpo.products.requests.Session", Session)
    output = tmp_path / "pilot.csv"
    collect([PRODUCT_URL], output, 30)
    collect([PRODUCT_URL], output, 30)
    assert seen == [PRODUCT_URL]
    assert len(output.read_text(encoding="utf-8-sig").splitlines()) == 2
