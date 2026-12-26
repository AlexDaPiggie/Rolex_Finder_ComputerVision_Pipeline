import json
from pathlib import Path

import numpy as np
import pytest

from src.engines.fast.identify import REFERENCE_MATCHES, Identifier
from src.training.variant_gallery import file_references, has_variant_detail, matches

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture(scope="module")
def identifier():
    return Identifier(ROOT / "models/siglip_head.npz", ROOT / "assets/rolex_variants.json",
                      ROOT / "models/variant_gallery.npz", ROOT / "models/reference_gallery.npz",
                      ROOT / "models/colour_check.npz")


def test_family_always_matches_the_listed_variants(identifier):
    rng = np.random.default_rng(0)
    refs = identifier.prototypes
    for _ in range(200):
        # mixtures of two references plus noise: the cases where a head and a variant ranking could disagree
        a, b = rng.choice(len(refs), 2, replace=False)
        views = refs[a] + refs[b] * rng.uniform(0, 1.5) + rng.normal(0, 0.03, (2, refs.shape[1]))
        result = identifier.identify(views / np.linalg.norm(views, axis=1, keepdims=True))
        for candidate in result["variant_candidates"]:
            assert identifier.variants[candidate["id"]]["family"] == result["predicted_class"]
        assert result["predicted_class"] == next(iter(result["probabilities"]))
        assert abs(sum(result["probabilities"].values()) - 1) < 1e-4


def test_shown_photo_is_the_closest_one_in_the_gallery(identifier):
    variant, (vectors, photos) = max(identifier.gallery.items(), key=lambda item: len(item[1][1]))
    target = len(photos) // 2
    entry = identifier._entry(variant, 0.5, vectors[target] / np.linalg.norm(vectors[target]))
    assert entry["photo"] == photos[target]
    assert (ROOT / "assets/gallery/variant_gallery" / entry["photo"]["file"]).exists()


def test_references_are_ordered_by_closeness_and_those_without_photos_come_last(identifier):
    variant, _ = max(identifier.references, key=lambda key: len(identifier.variants[key[0]]["reference_examples"]))
    reference = next(r for v, r in identifier.references if v == variant)
    vectors, _ = identifier.references[variant, reference]
    ordered = identifier.order_references(variant, vectors[0] / np.linalg.norm(vectors[0]))
    assert sorted(i["ref"] for i in ordered) == sorted(identifier.variants[variant]["reference_examples"])
    has_photo = [item["photo"] is not None for item in ordered]
    assert has_photo[0] and has_photo == sorted(has_photo, reverse=True)


def test_daytona_reference_photos_follow_dial_even_for_a_panda_query(identifier):
    for reference in ("116500LN", "126500LN"):
        vectors, photos = identifier.references["daytona_panda", reference]
        panda = next(item["photo"] for item in identifier.order_references("daytona_panda", vectors[0])
                     if item["ref"] == reference)
        black = next(item["photo"] for item in identifier.order_references("daytona_black_dial", vectors[0])
                     if item["ref"] == reference)
        assert panda == photos[0]
        assert black is not None
        assert black not in photos


def test_oyster_perpetual_reference_photos_follow_dial_for_a_celebration_query(identifier):
    query = identifier.references["op_celebration", "124300"][0][0]
    photos = {}
    for variant in ("op_celebration", "op_blue", "op_yellow"):
        photos[variant] = {item["ref"]: item["photo"] for item in identifier.order_references(variant, query)}
    assert len({pairs["124300"]["file"] for pairs in photos.values()}) == 3
    assert list(photos["op_celebration"]) == ["124300", "126000", "277200"]
    for reference in ("124300", "126000", "277200"):
        assert all(variant[reference] is not None for variant in photos.values())
        assert len({variant[reference]["page"] for variant in photos.values()}) == 3


def test_every_catalog_reference_resolves_to_an_approved_asset_or_an_explicit_gap(identifier):
    approved = json.loads(REFERENCE_MATCHES.read_text(encoding="utf-8"))
    folders = {"variant": "variant_gallery", "variants": "variants", "preview": "reference_previews"}
    query = identifier.prototypes[0]
    for variant, details in identifier.variants.items():
        expected = set(details["reference_examples"])
        assert set(approved[variant]) == expected
        ordered = identifier.order_references(variant, query)
        assert {item["ref"] for item in ordered} == expected
        for item in ordered:
            photo = item["photo"]
            choices = approved[variant][item["ref"]]
            if not choices:
                assert photo is None
                continue
            assert photo in choices
            if photo.get("src"):
                assert photo["src"].startswith("https://")
            else:
                folder = folders.get(photo.get("gallery"), "reference_gallery")
                assert (ROOT / "assets/gallery" / folder / photo["file"]).is_file()


def test_reference_evidence_excludes_retailer_stock_ids_and_nearby_dial_names():
    tokens = file_references("https://dealer.test/oyster-perpetual-36-126000-277200_0f123_sm.jpg?size=360")
    assert tokens == {"126000"}
    assert matches("126500LN", {"126500"}, {"126500ln"})
    assert not matches("126500LN", {"126500"}, {"126500ln", "126500blro"})
    assert has_variant_detail("op_blue", "oyster-perpetual-bright-blue-dial")
    assert not has_variant_detail("op_blue", "oyster-perpetual-turquoise-blue-dial")
    assert not has_variant_detail("op_yellow", "yellow-gold-oyster-perpetual-silver-dial")
    assert not has_variant_detail("datejust_fluted", "datejust-fluted-motif-dial")
    assert has_variant_detail("datejust_fluted", "datejust-black-dial-fluted-bezel")


def test_datejust_sample_photo_belongs_to_126234_and_can_rank_against_retailer_photos(identifier):
    variant = "datejust_fluted"
    vectors, photos = identifier.references[variant, "126234"]
    assert any(not photo.get("gallery") for photo in photos)
    sample_row = next(i for i, photo in enumerate(photos) if photo["file"] == "datejust_fluted/site.jpg")
    ordered = identifier.order_references(variant, vectors[sample_row])
    assert ordered[0] == {"ref": "126234", "photo": photos[sample_row]}
    other_photo = next(item["photo"] for item in ordered if item["ref"] == "126334")
    assert other_photo and other_photo["page"] != photos[sample_row]["page"]


def test_extra_stella_photos_count_only_for_bright_dials(identifier):
    n = identifier.prototype_ids.index("president_stella")
    bright, plain = identifier.colour
    for query, passes in ((bright[10], True), (plain[0], False)):  # the "purple lacquer" and "champagne gold" sentences
        query = query / np.linalg.norm(query)
        assert identifier.bright_dial(query) is passes
        with_check = identifier.similarities(query)[n]
        colour, identifier.colour = identifier.colour, None
        without = identifier.similarities(query)[n]
        identifier.colour = colour
        assert (with_check != pytest.approx(without)) is passes


def test_single_photo_variant_scores_as_its_gallery_average(identifier, monkeypatch):
    variant = "gmt_blueberry"
    assert variant in identifier.single_photo and "gmt_pepsi" not in identifier.single_photo
    n = identifier.prototype_ids.index(variant)
    query = identifier.prototypes[n]
    with_average = identifier.similarities(query)[n]
    monkeypatch.setattr(identifier, "single_photo", set())
    assert with_average < identifier.similarities(query)[n]  # its one photo no longer counts as a perfect match
