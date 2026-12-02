import hashlib
import json

import numpy as np

from src.collection.label_pilot import write_rows
from src.evaluation.evaluate_swe_search import frozen_split, pool_views, split_listings


def test_pool_views_normalizes_each_view_and_keeps_photos_separate():
    features = np.array([[4, 0], [0, 2], [-1, 0], [-6, 0]], dtype=np.float32)

    np.testing.assert_allclose(pool_views(features), [[0.5, 0.5], [-1, 0]])


def test_split_keeps_whole_listings_out_and_holds_out_unknown_references():
    rows = [
        {"stock_number": stock, "brand": "Rolex", "reference": reference,
         "local_path": f"{stock}-{view}.jpg", "product_url": f"https://example.com/{stock}"}
        for stock, reference in (("1", "16610"), ("2", "16610"), ("3", "16610LV"))
        for view in ("front", "side")
    ]

    gallery, queries = split_listings(rows)

    assert len(gallery) == 2
    assert len(queries) == 2
    assert {row["stock_number"] for row in gallery}.isdisjoint(
        query["stock_number"] for query in queries
    )
    assert {query["kind"]: query["reference"] for query in queries} == {
        "indexed": "16610", "unindexed": "16610LV",
    }
    assert {row["reference"] for row in gallery} == {"16610"}


def test_frozen_split_holds_out_queries_absent_labels_and_possible_copies(tmp_path):
    def photo(stock, reference, signature):
        path = tmp_path / f"{stock}.jpg"
        path.write_bytes(stock.encode())
        return dict(stock_number=stock, brand="Rolex", reference=reference, local_path=str(path),
                    product_url=f"https://example.com/{stock}", image_url=f"https://example.com/{stock}.jpg",
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(), perceptual_hash=signature)

    known = photo("1", "16610", "0000000000000000")
    absent = photo("2", "16610LV", "aa55aa55aa55aa55")
    retained = photo("3", "16610", "ffffffffffffffff")
    absent_later = photo("4", "16610LV", "9999999999999999")
    possible_copy = photo("5", "16610", "000000000000000f")
    original = tmp_path / "original.csv"
    write_rows(original, [known, absent, retained], tuple(known))
    report = tmp_path / "report.json"
    report.write_text(json.dumps(dict(
        manifest_sha256=hashlib.sha256(original.read_bytes()).hexdigest(),
        held_out_stock_numbers=["1", "2"],
        queries=[dict(query=row["local_path"], stock_number=row["stock_number"],
                      source_url=row["product_url"], expected_brand=row["brand"],
                      expected_reference=row["reference"], kind=kind)
                 for row, kind in [(known, "indexed"), (absent, "unindexed")]],
    )), encoding="utf-8")

    gallery, queries, exclusions = frozen_split(
        [known, absent, retained, absent_later, possible_copy], report, original)

    assert gallery == [retained]
    assert [case["stock_number"] for case in queries] == ["1", "2"]
    assert [row["reason"] for row in exclusions] == [
        "held_out_listing", "held_out_listing", "absent_reference", "possible_query_copy",
    ]
