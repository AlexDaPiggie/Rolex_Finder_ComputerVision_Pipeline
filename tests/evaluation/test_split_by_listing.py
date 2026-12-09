import pytest

from src.evaluation.split_by_listing import assign_splits

RETAILERS = ["a", "b", "c", "d", "e"]


def make_rows(n_listings=200, photos=2):
    rows = []
    for i in range(n_listings):
        brand = f"Brand{i % 4}"
        reference = f"{brand}-ref{i % 5}"
        for j in range(photos):
            rows.append({"listing_id": f"L{i}", "retailer": RETAILERS[i % 5], "perceptual_hash": f"h{i}-{j}",
                         "reference": reference, "brand": brand})
    return rows


def splits_by(rows, key):
    out = {}
    for row in rows:
        out.setdefault(row[key], set()).add(row["split"])
    return out


def test_listing_never_straddles_splits():
    rows = assign_splits(make_rows(), {"c", "d", "e"}, seed=1)
    assert all(len(s) == 1 for s in splits_by(rows, "listing_id").values())
    assert {r["split"] for r in rows} == {"index", "development", "heldout"}


def test_perceptual_duplicates_share_split():
    rows = make_rows()
    rows[2]["perceptual_hash"] = rows[40]["perceptual_hash"]  # different listings, same photo
    rows[40]["perceptual_hash"] = rows[40]["perceptual_hash"]
    out = assign_splits(rows, {"c", "d", "e"}, seed=2)
    assert all(len(s) == 1 for s in splits_by(out, "perceptual_hash").values())
    assert out[2]["split"] == out[40]["split"]


def test_heldout_needs_three_retailers():
    with pytest.raises(ValueError):
        assign_splits(make_rows(), {"c", "d"})


def test_heldout_only_from_heldout_retailers():
    out = assign_splits(make_rows(), {"c", "d", "e"}, seed=3)
    assert {r["retailer"] for r in out if r["split"] == "heldout"} <= {"c", "d", "e"}
    assert {r["retailer"] for r in out if r["split"] == "heldout"} == {"c", "d", "e"}


def test_absent_reference_has_no_index_rows():
    out = assign_splits(make_rows(), {"c", "d", "e"}, seed=4)
    absent = {(r["brand"], r["reference"]) for r in out if r.get("absent") == 1}
    assert len(absent) == 4  # one per brand with at least 3 references
    assert not [r for r in out if (r["brand"], r["reference"]) in absent and r["split"] == "index"]
    assert len({b for b, _ in absent}) == 4


def test_brand_with_two_references_has_no_absent_reference():
    rows = [{"listing_id": f"L{i}", "retailer": "a", "perceptual_hash": f"h{i}", "reference": f"r{i % 2}",
             "brand": "X"} for i in range(20)]
    out = assign_splits(rows, {"c", "d", "e"})
    assert not any(r.get("absent") == 1 for r in out)
