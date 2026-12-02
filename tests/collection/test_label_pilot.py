from src.collection.label_pilot import build_audit, import_feed, references_in


def test_reference_extraction_keeps_suffixes_and_punctuation():
    assert references_in("Air-King 14010M", {"14010", "14010M"}) == {"14010M"}
    assert references_in("Submariner 6536/1.", {"6536", "6536/1"}) == {"6536/1"}


def test_audit_uses_one_photo_per_stock_and_set_aside_title_conflicts(tmp_path):
    path = tmp_path / "photo.jpg"
    path.touch()

    def row(image_id, filename, title, digest):
        return {"image_id": image_id, "label": "airking", "listing_title": title, "listing_url": "listing",
                "image_url": f"https://example.org/{filename}.jpg", "local_path": str(path), "sha256": digest,
                "perceptual_hash": "", "status": "downloaded"}

    rows = [
        row("1", "air-king-14010-81308_12ab3_sm", "Air-King 14010", "one"),
        row("2", "air-king-14010-81308_12ab4_sm", "Air-King 14010", "two"),
        row("3", "air-king-14010-81309_12ab5_sm", "Air-King 14010M", "three"),
    ]
    counts, sample, conflicts = build_audit(rows, {"airking": [{"reference_examples": ["14010", "14010M"]}]})
    assert counts["metadata_agreement"] == 2
    assert len(sample) == counts["eligible_listing_groups"] == 1
    assert sample[0]["stock_id"] == "81308" and sample[0]["reference_verdict"] == ""
    assert [row["image_id"] for row in conflicts] == ["3"]


def test_feed_blocks_unconfirmed_rights_and_cross_reference_image_conflicts():
    base = {"brand": "Longines", "reference": "L2.793.4.78.6", "listing_id": "one",
            "listing_url": "https://example.org/item", "image_url": "https://example.org/item.jpg",
            "rights": "approved", "rights_source": "agreement"}
    counts, output = import_feed([base, base, {**base, "image_url": "https://example.org/other.jpg", "rights": ""}])
    assert counts["candidate"] == counts["duplicate"] == counts["review"] == 1
    assert output[-1]["reason"] == "photo_use_unconfirmed"
    counts, output = import_feed([base, {**base, "reference": "L2.793.4.78.3"}])
    assert counts["review"] == 2
    assert all(row["reason"] == "same_image_has_conflicting_labels" for row in output)
