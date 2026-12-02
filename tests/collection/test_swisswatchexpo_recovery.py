from types import SimpleNamespace

from PIL import Image

from src.collection.label_pilot import read_rows, write_rows
from src.collection.swisswatchexpo.products import parse_product
from src.collection.swisswatchexpo.recovery import INPUT_FIELDS, mark_duplicates, recover
from src.collection.validate_images import compute_sha256

PRODUCT = "https://www.swisswatchexpo.com/watches/rolex-submariner-126610-76848/"
GALLERY = "https://cdn.swisswatchexpo.com/productphotos/1/19/rolex-submariner-126610-76848_947b7.jpg"
PAGE = f"""
<table>
<tr><th>Stock Number</th><td>76848</td></tr>
<tr><th>Brand</th><td>Rolex</td></tr>
<tr><th>Model Name</th><td>Rolex Submariner 126610</td></tr>
<tr><th>Model Number</th><td>126610LN</td></tr>
</table>
<img src="{GALLERY}" alt="Watch face">
"""


def test_recovery_requires_gallery_match_and_reuses_page_on_restart(tmp_path, monkeypatch):
    local = tmp_path / "watch.jpg"
    Image.new("RGB", (224, 224)).save(local)
    old = dict(image_id="match", source_name="swisswatchexpo", status="downloaded",
               listing_url="https://www.swisswatchexpo.com/watches/rolex/submariner/",
               image_url=GALLERY.replace(".jpg", "_sm.jpg"), local_path=str(local),
               sha256=compute_sha256(local))
    manifest = tmp_path / "input.csv"
    write_rows(manifest, [
        old,
        dict(old, image_id="wrong_gallery", image_url=old["image_url"].replace("/1/19/", "/2/19/")),
        dict(old, image_id="changed_bytes", sha256="different"),
    ], INPUT_FIELDS)
    baseline = tmp_path / "baseline.csv"
    write_rows(baseline, [], ("status",))
    requests = []

    def get(self, url, timeout):
        requests.append(url)
        return SimpleNamespace(status_code=200, url=url, text=PAGE, raise_for_status=lambda: None)

    monkeypatch.setattr("requests.Session.get", get)
    output = tmp_path / "report"
    recover(manifest, baseline, output, 1, 0)
    results = {row["image_id"]: row for row in read_rows(output / "recovery.csv")}
    assert results["match"]["status"] == "source_matched"
    assert results["match"]["reference"] == "126610LN"
    assert results["match"]["page_photo_url"] == GALLERY
    assert results["match"]["rights_verdict"] == "permission_unconfirmed"
    assert results["wrong_gallery"]["status"] == "photo_not_linked"
    assert results["wrong_gallery"]["reference"] == ""
    assert results["changed_bytes"]["status"] == "file_checksum_unverified"

    original = (output / "recovery.csv").read_bytes()
    assert recover(manifest, baseline, output, 1, 0)["pages_reused"] == 1
    assert requests == [PRODUCT]
    assert (output / "recovery.csv").read_bytes() == original


def test_archived_preview_must_identify_the_same_page():
    preview = GALLERY.replace("947b7", "abcd")
    html = (f'<head><meta property="og:url" content="{PRODUCT}">'
            f'<meta property="og:image" content="{preview}"></head>{PAGE}')
    assert [row["image_url"] for row in parse_product(html, PRODUCT)] == [GALLERY]
    assert [row["image_url"] for row in parse_product(html, PRODUCT, include_preview=True)] == [GALLERY, preview]
    wrong = html.replace(f'content="{PRODUCT}"', f'content="{PRODUCT.replace("76848", "76849")}"')
    assert [row["image_url"] for row in parse_product(wrong, PRODUCT, include_preview=True)] == [GALLERY]


def test_duplicate_label_conflict_withholds_both_rows():
    first = dict(image_url=GALLERY, brand="Rolex", reference="126610LN",
                 sha256="one", perceptual_hash="0000000000000000", status="source_matched")
    second = dict(first, reference="126610LV", sha256="two")
    mark_duplicates([first, second], [])
    assert first["status"] == second["status"] == "duplicate_label_conflict"
