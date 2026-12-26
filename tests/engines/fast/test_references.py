from pathlib import Path

import numpy as np
import pytest

from src.engines.fast.identify import Identifier
from src.engines.fast.references import SHOWN_REFERENCES, ReferenceSearch, nickname

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def search(tmp_path):
    """Photos 0-2: 116610 without letters, LV, LN. Photo 3: a Datejust. Photo 4: a Date."""
    path = tmp_path / "search.npz"
    np.savez(path, vectors=np.eye(5, dtype="float16"), names=np.array(["116610", "116610LN", "116610LV", "1601", "1500"]),
             name_of=np.array([0, 2, 1, 3, 4]), exact=np.array([False, True, True, True, True]),
             families=np.array(["submariner", "submariner", "submariner", "datejust", "date"]),
             pages=np.frombuffer(b"a\nb\nc\nd\ne", dtype="uint8"),
             color_names=np.array(["black", "blue"]), color_weight=np.eye(2, 5), color_bias=np.zeros(2))
    return ReferenceSearch(path)


def test_letters_come_from_the_closest_photo_that_has_them(search):
    found = search.rank(np.array([0.9, 0.5, 0.2, 0.8, 0]), "submariner")
    assert [item["ref"] for item in found] == ["116610LV"]
    assert found[0]["photo"]["src"] == "b"


def test_number_alone_is_shown_when_no_close_photo_has_letters(search):
    hidden = np.array([False, True, True, False, False])
    assert search.rank(np.ones(5), "submariner", hidden)[0]["ref"] == "116610"


def test_only_the_family_found_is_searched(search):
    assert [item["ref"] for item in search.rank(np.arange(5.0), "datejust")] == ["1500", "1601"]
    assert search.covers("datejust") and not search.covers("sky_dweller")


def test_dial_color(search):
    assert search.dial_color(np.array([0, 1, 0, 0, 0])) == "blue"


def test_nickname_needs_the_right_color_and_reference():
    variants = {"daytona_panda": {"reference_examples": ["116500LN"]},
                "submariner_kermit_starbucks": {"reference_examples": ["16610LV", "126610LV"]},
                "submariner_comex": {"reference_examples": ["5513", "5514", "16610"]},
                "sea_dweller_comex": {"reference_examples": ["1665", "16660", "16600"]}}

    def ask(reference, color):
        return nickname(reference, list(variants), np.array([1.0, 0.5, 0.4, 0.3]), variants, color)

    assert ask("116500LN", "white") == "Panda"
    assert ask("116500LN", "black") is None
    assert ask("1601", "white") is None
    assert ask("16610LV", "black") == "Kermit"
    assert ask("126610LV", "black") == "Starbucks"
    assert ask("5513", "black") == "COMEX"
    assert ask("5513", "blue") is None
    assert ask("1665", "black") == "COMEX"


def test_answer_lists_references_of_its_own_family():
    paths = [ROOT / "models" / f"{name}.npz" for name in ("variant_gallery", "reference_gallery", "colour_check", "reference_search")]
    identifier = Identifier(ROOT / "models/siglip_head.npz", ROOT / "assets/rolex_variants.json", *paths)
    sky_idx = next(i for i, vid in enumerate(identifier.prototype_ids) if identifier.variants[vid]["family"] == "sky_dweller")
    extra = list(identifier.extra_vectors) or [identifier.prototypes[sky_idx]]
    for query in (*identifier.prototypes[::25], *extra):
        result = identifier.identify(np.stack([query, query]))
        likely = result["likely"]
        references = [item["ref"] for item in likely["references"]]
        assert 1 <= len(references) <= SHOWN_REFERENCES and len(set(references)) == len(references)
        assert likely["family"] in (result["predicted_class"], "date")


def test_per_photo_links_and_credits(tmp_path):
    path = tmp_path / "search_credits.npz"
    np.savez(path, vectors=np.eye(2, dtype="float16"), names=np.array(["1680", "1675"]),
             name_of=np.array([0, 1]), exact=np.array([True, True]),
             families=np.array(["submariner", "gmt_master"]),
             pages=np.frombuffer(b"https://img/1.jpg\nhttps://img/2.jpg", dtype="uint8"),
             links=np.frombuffer(b"https://shop/1\nhttps://shop/2", dtype="uint8"),
             credits=np.array(["Photo: hodinkee.com", "Photo: analogshift.com"]),
             credit_of=np.array([0, 1], dtype="uint8"),
             color_names=np.array(["black"]), color_weight=np.ones((1, 2)), color_bias=np.zeros(1))
    rs = ReferenceSearch(path)
    sub = rs.rank(np.array([1.0, 0.0]), "submariner")
    assert sub[0]["photo"] == {"src": "https://img/1.jpg", "page": "https://shop/1", "credit": "Photo: hodinkee.com"}
    gmt = rs.rank(np.array([0.0, 1.0]), "gmt_master")
    assert gmt[0]["photo"] == {"src": "https://img/2.jpg", "page": "https://shop/2", "credit": "Photo: analogshift.com"}
