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
                "submariner_kermit_starbucks": {"reference_examples": ["16610LV", "126610LV"]}}

    def ask(reference, color):
        return nickname(reference, list(variants), np.array([1.0, 0.5]), variants, color)

    assert ask("116500LN", "white") == "Panda"
    assert ask("116500LN", "black") is None
    assert ask("1601", "white") is None
    assert ask("16610LV", "black") == "Kermit"
    assert ask("126610LV", "black") == "Starbucks"


def test_answer_lists_references_of_its_own_family():
    paths = [ROOT / "models" / f"{name}.npz" for name in ("variant_gallery", "reference_gallery", "colour_check", "reference_search")]
    identifier = Identifier(ROOT / "models/siglip_head.npz", ROOT / "assets/rolex_variants.json", *paths)
    sky = identifier.extra_vectors[0]
    for query in (*identifier.prototypes[::25], sky):
        result = identifier.identify(np.stack([query, query]))
        likely = result["likely"]
        references = [item["ref"] for item in likely["references"]]
        assert 1 <= len(references) <= SHOWN_REFERENCES and len(set(references)) == len(references)
        assert likely["family"] in (result["predicted_class"], "date")
