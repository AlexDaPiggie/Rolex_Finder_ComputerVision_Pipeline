from src.engines.common.summary import MIN_GAP, MIN_TOP, variant_status


def test_variant_status_thresholds():
    assert (MIN_TOP, MIN_GAP) == (0.35, 0.08)
    assert variant_status(0.34, 0.0)[0] == "closest_known_matches"
    assert variant_status(0.5, 0.45)[0] == "closest_known_matches"
    assert variant_status(0.5, 0.4)[0] == "matched_known_variant"
    assert variant_status(0.35, 0.0)[0] == "matched_known_variant"
    assert variant_status(0.5, 0.5 - 0.08)[0] == "matched_known_variant"
    assert variant_status(0.5, 0.4)[1].startswith("The top result is the strongest match")
    assert variant_status(0.1, 0.0)[1].startswith("The exact variant may not be in the catalog")
