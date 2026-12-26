import numpy as np
import pytest

from src.training.reference_search import (
    gallery_photos,
    retailer_credit,
    shown_reference,
    title_color,
    title_reference,
)


@pytest.mark.parametrize("title, expected", [
    ("Rolex Submariner 116610LV Green Dial", "116610LV"),
    ("Rolex Datejust M126334 Blue Dial 41mm", "126334"),
    ("Rolex Datejust with a blue dial", None),
])
def test_title_reference(title, expected):
    assert title_reference(title) == expected


def test_title_color():
    assert title_color("Rolex Daytona 116528 Men's Yellow Gold Blue Dial watch") == "blue"
    assert title_color("Rolex Daytona 116528 watch") is None


def test_shown_reference_adds_letters_only_when_they_are_certain():
    known = {"116500": {"116500LN"}, "116610": {"116610LN", "116610LV"}, "16610": {"16610", "16610LV"},
             "16613": {"16613LB", "16613LN"}}
    assert shown_reference("116500", None, known) == ("116500LN", True)
    assert shown_reference("116610LV", "green", known) == ("116610LV", True)
    assert shown_reference("116610", "black", known) == ("116610", False)
    assert shown_reference("16610", "black", known) == ("16610", True)
    assert shown_reference("16613", "blue", known) == ("16613LB", True)
    assert shown_reference("16613", "champagne", known) == ("16613", False)
    assert shown_reference("1601", None, known) == ("1601", True)


def test_retailer_credit_preserves_existing_prefix():
    assert retailer_credit("Photo: hodinkee.com") == "Photo: hodinkee.com"
    assert retailer_credit("Clyde94, CC BY-SA 4.0") == "Clyde94, CC BY-SA 4.0"
    assert retailer_credit("swisswatchexpo") == "Photo: swisswatchexpo.com"


def test_gallery_photos_skips_retailer_and_indexes_rare(tmp_path):
    npz_path = tmp_path / "variant_gallery.npz"
    np.savez(
        npz_path,
        variant=np.array(["president_stella", "president_stella"]),
        path=np.array(["president_stella/r_123.jpg", "president_stella/x_001.jpg"]),
        page=np.array(["https://swe.com/1", "https://example.com/1803-stella"]),
        credit=np.array(["Photo: swisswatchexpo.com", "Photo: example.com"]),
        emb=np.array([[1.0, 0.0], [0.0, 1.0]], dtype="float16"),
    )
    catalog = {"president": [{"id": "president_stella", "reference_examples": ["1803", "18038"]}]}
    out = gallery_photos(npz_path, catalog)
    assert out["written"] == ["1803"]
    assert out["page"] == ["/variant_gallery/president_stella/x_001.jpg"]
    assert out["link"] == ["https://example.com/1803-stella"]
    assert out["source"] == ["Photo: example.com"]
