import json

import numpy as np
from PIL import Image

from src.collection.rare_filter import (
    build_approved,
    decide_status,
    dedupe_variant_records,
    make_sheets,
    promote_to_site_photos,
)


def test_decide_status_paths():
    assert decide_status(
        quality_ok=False, noise=False, watch_ok=True, duplicate=False,
        keyword_ok=True, family_prob=0.8, family_rank=1,
    )[0] == "reject"
    assert decide_status(
        quality_ok=True, noise=True, watch_ok=True, duplicate=False,
        keyword_ok=True, family_prob=0.8, family_rank=1,
    )[0] == "reject"
    assert decide_status(
        quality_ok=True, noise=False, watch_ok=False, duplicate=False,
        keyword_ok=True, family_prob=0.8, family_rank=1,
    )[0] == "reject"
    assert decide_status(
        quality_ok=True, noise=False, watch_ok=True, duplicate=False,
        keyword_ok=True, family_prob=0.01, family_rank=7,
    ) == ("reject", ["wrong_family"])
    assert decide_status(
        quality_ok=True, noise=False, watch_ok=True, duplicate=False,
        keyword_ok=True, family_prob=0.45, family_rank=1,
    ) == ("keep", ["ok"])
    assert decide_status(
        quality_ok=True, noise=False, watch_ok=True, duplicate=False,
        keyword_ok=False, family_prob=0.45, family_rank=1,
    ) == ("review", ["keyword_missing"])
    assert decide_status(
        quality_ok=True, noise=False, watch_ok=True, duplicate=False,
        keyword_ok=True, family_prob=0.08, family_rank=4,
    ) == ("review", ["borderline_family"])


def test_dedupe_and_build_approved():
    records = [
        {"file": "v1/a.jpg", "variant_id": "v1", "family": "daytona", "status": "keep",
         "reasons": ["ok"], "family_prob": 0.8, "watch_margin": 0.2, "source": "s1", "page": "p1", "title": "t1"},
        {"file": "v1/b.jpg", "variant_id": "v1", "family": "daytona", "status": "keep",
         "reasons": ["ok"], "family_prob": 0.5, "watch_margin": 0.1, "source": "s2", "page": "p2", "title": "t2"},
        {"file": "v1/c.jpg", "variant_id": "v1", "family": "daytona", "status": "keep",
         "reasons": ["ok"], "family_prob": 0.7, "watch_margin": 0.15, "source": "s3", "page": "p3", "title": "t3"},
    ]
    vec_a = np.array([1.0, 0.0, 0.0], dtype="float32")
    vec_c = np.array([0.0, 1.0, 0.0], dtype="float32")
    embeddings = {"v1/a.jpg": vec_a, "v1/b.jpg": vec_a.copy(), "v1/c.jpg": vec_c}
    gray_sigs = {
        "v1/a.jpg": np.zeros((24, 24), dtype="float32"),
        "v1/b.jpg": np.ones((24, 24), dtype="float32"),
        "v1/c.jpg": np.full((24, 24), 50.0, dtype="float32"),
    }

    dedupe_variant_records(records, embeddings, gray_sigs)
    assert records[0]["status"] == "keep"
    assert records[1]["status"] == "reject"
    assert records[1]["reasons"] == ["near_duplicate"]
    assert records[2]["status"] == "keep"

    approved = build_approved(records, embeddings, max_keep=1)
    assert len(approved["v1"]) == 1


def test_review_fallback_and_promote(tmp_path):
    img_dir = tmp_path / "rare" / "daytona_le_mans"
    img_dir.mkdir(parents=True)
    Image.new("RGB", (400, 400), (20, 20, 20)).save(img_dir / "0.jpg")
    records = [
        {
            "file": "daytona_le_mans/0.jpg",
            "variant_id": "daytona_le_mans",
            "family": "daytona",
            "status": "review",
            "reasons": ["keyword_missing"],
            "family_prob": 0.65,
            "watch_margin": 0.12,
            "family_rank": 1,
            "source": "hodinkee.com",
            "page": "https://hodinkee.com/le-mans",
            "title": "Daytona 126529LN",
        }
    ]
    assert build_approved(records, {}, allow_review_fallback=False) == {}
    approved = build_approved(records, {}, allow_review_fallback=True)
    assert len(approved["daytona_le_mans"]) == 1
    assert approved["daytona_le_mans"][0]["fallback_review"] is True

    approved_path = tmp_path / "rare" / "approved.json"
    approved_path.write_text(json.dumps(approved), encoding="utf-8")
    vp_path = tmp_path / "variantPhotos.json"
    vp_path.write_text("{}", encoding="utf-8")
    variants_dir = tmp_path / "variants"

    added = promote_to_site_photos(
        approved_path,
        rare_root=tmp_path / "rare",
        variant_photos_path=vp_path,
        variants_dir=variants_dir,
    )
    assert added == 1
    vp = json.loads(vp_path.read_text(encoding="utf-8"))
    assert vp["daytona_le_mans"]["file"] == "daytona_le_mans.jpg"
    assert (variants_dir / "daytona_le_mans.jpg").is_file()


def test_make_sheets(tmp_path):
    img_dir = tmp_path / "v1"
    img_dir.mkdir()
    Image.new("RGB", (320, 320), (40, 80, 120)).save(img_dir / "0.jpg")
    report = {
        "total": 1,
        "counts": {"keep": 1, "review": 0, "reject": 0},
        "approved_variants": 1,
        "records": [
            {
                "file": "v1/0.jpg",
                "variant_id": "daytona_le_mans",
                "status": "keep",
                "family_prob": 0.91,
                "watch_margin": 0.12,
            }
        ],
    }
    report_path = tmp_path / "filter_report.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")
    sheets = make_sheets(report_path, tmp_path / "sheets", statuses=("keep", "review"), base_dir=tmp_path)
    assert len(sheets) == 1
    assert sheets[0].is_file()
