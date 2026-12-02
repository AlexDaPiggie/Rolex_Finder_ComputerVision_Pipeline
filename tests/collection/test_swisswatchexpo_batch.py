import io
from types import SimpleNamespace

from PIL import Image
import pytest

from src.collection.label_pilot import read_rows, write_rows
from src.collection.swisswatchexpo.batch import LINK_FIELDS, REVIEW_FIELDS, collect_batch


def source(stock, reference, photo):
    return dict(stock_number=stock, brand="Rolex", model_name="Submariner", reference=reference,
                product_url=f"https://www.swisswatchexpo.com/watches/submariner-{stock}/",
                image_url=f"https://cdn.swisswatchexpo.com/productphotos/submariner-{stock}_{photo}.jpg")


@pytest.fixture
def serve_image(monkeypatch):
    urls = []

    def get(session, url, **kwargs):
        urls.append(url)
        buffer = io.BytesIO()
        Image.new("RGB", (240, 240), color="white").save(buffer, format="JPEG")
        return SimpleNamespace(content=buffer.getvalue(), status_code=200, raise_for_status=lambda: None)

    monkeypatch.setattr("requests.Session.get", get)
    return urls


def test_restart_reuses_files_and_keeps_visual_review_bound_to_bytes(tmp_path, serve_image):
    links = tmp_path / "links.csv"
    output = tmp_path / "batch"
    reviews = tmp_path / "reviews.csv"
    photos = [source("76848", "126610LN", "a"), source("76848", "126610LN", "b")]
    write_rows(links, photos, LINK_FIELDS)

    before = collect_batch(links, output)
    assert before["outcomes"] == {"review_pending": 1, "exact_duplicate": 1}
    rows = read_rows(output / "batch.csv")
    write_rows(reviews, [dict(image_url=rows[0]["image_url"], sha256=rows[0]["sha256"],
                              photo_verdict="pass", distinct_from_sha256="", review_notes="One watch")], REVIEW_FIELDS)

    after = collect_batch(links, output, reviews)
    assert after["download_attempts"] == 0
    assert after["files_reused"] == 2
    assert serve_image == [photo["image_url"] for photo in photos]
    assert after["outcomes"] == {"verified_candidate": 1, "exact_duplicate": 1}
    assert after["permission_cleared"] == 0

    Image.new("RGB", (240, 240), color="black").save(output / rows[0]["local_path"])
    assert collect_batch(links, output, reviews)["outcomes"] == {"review_pending": 2}


def test_identical_files_with_different_labels_are_both_held(tmp_path, serve_image):
    links = tmp_path / "links.csv"
    write_rows(links, [source("76848", "126610LN", "a"), source("43759", "124060", "a")], LINK_FIELDS)
    assert collect_batch(links, tmp_path / "batch")["outcomes"] == {"duplicate_label_conflict": 2}


def test_similar_pair_requires_explicit_comparison(tmp_path, serve_image):
    links = tmp_path / "links.csv"
    output = tmp_path / "batch"
    reviews = tmp_path / "reviews.csv"
    write_rows(links, [source("76848", "126610LN", "a"), source("43759", "124060", "b")], LINK_FIELDS)
    collect_batch(links, output)
    rows = read_rows(output / "batch.csv")
    # Same pixels encoded differently exercise the near-copy check without matching bytes.
    with Image.open(output / rows[0]["local_path"]) as photo:
        photo.save(output / rows[1]["local_path"], quality=90)
    collect_batch(links, output)
    rows = read_rows(output / "batch.csv")
    decisions = [dict(image_url=row["image_url"], sha256=row["sha256"], photo_verdict="pass",
                      distinct_from_sha256="", review_notes="") for row in rows]
    write_rows(reviews, decisions, REVIEW_FIELDS)
    assert collect_batch(links, output, reviews)["outcomes"]["duplicate_review_pending"] == 1

    decisions[1]["distinct_from_sha256"] = rows[0]["sha256"]
    reviews.unlink()
    write_rows(reviews, decisions, REVIEW_FIELDS)
    assert collect_batch(links, output, reviews)["outcomes"] == {"verified_candidate": 2}


def test_mismatched_photo_stock_is_rejected_before_download(tmp_path, serve_image):
    links = tmp_path / "links.csv"
    row = source("76848", "126610LN", "a")
    write_rows(links, [dict(row, image_url=row["image_url"].replace("76848", "43759"))], LINK_FIELDS)
    with pytest.raises(ValueError, match="product stock disagree"):
        collect_batch(links, tmp_path / "batch")
    assert not serve_image
