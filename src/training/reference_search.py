"""
Build the reference search of the fast engine: every retailer photo with a reference number in its title.

Needs data/manifests/images.csv and, in features_out/enc/, siglip2-b16-256_{train,val}.npz (see siglip_head.py) and
reference_photos.npz (experiments/modal/modal_reference_photos.py, for the Datejust 41 photos).

    python -m src.training.reference_search

Writes models/reference_search.npz.
"""
import csv
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np

from src.engines.fast.references import digits
from src.training import siglip_head as sh

OUTPUT = Path("models/reference_search.npz")
FEATURES = Path("features_out/enc")
SOURCE = "swisswatchexpo"
REFERENCE = re.compile(r"(?<![\dA-Za-z])[mM]?(\d{4,6}[A-Za-z]{0,5})(?![\dA-Za-z])")
COLOR_NAMES = {"beige": "cream", "burgundy": "red"}
MIN_COLOR_PHOTOS = 25
# Two-tone Submariners: a title without letters still tells them apart by its dial color.
COLOR_LETTERS = {"blue": "LB", "black": "LN"}
RETAILER_CREDITS = {
    "swisswatchexpo": "Photo: swisswatchexpo.com",
    "hodinkee": "Photo: hodinkee.com",
    "craftandtailored": "Photo: craftandtailored.com",
    "analogshift": "Photo: analogshift.com",
    "bulangandsons": "Photo: bulangandsons.com",
    "exquisite": "Photo: exquisitetimepieces.com",
    "jomashop": "Photo: jomashop.com",
    "watchbase": "Photo: watchbase.com",
    "seriouswatches": "Photo: seriouswatches.com",
    "mimos": "Photo: mimosjewelry.com",
    "azfinetime": "Photo: azfinetime.com",
}
# Ordered so longer names match before shorter ones (e.g. sea-dweller before nothing, day-date before datejust).
FAMILY_WORDS = {
    "sea-dweller": "sea_dweller", "deepsea": "sea_dweller", "sky-dweller": "sky_dweller",
    "land-dweller": "land_dweller", "submariner": "submariner", "gmt": "gmt_master", "daytona": "daytona",
    "yacht": "yacht_master", "explorer": "explorer", "milgauss": "milgauss", "day-date": "president",
    "president": "president", "turn-o-graph": "turn_o_graph", "thunderbird": "turn_o_graph",
    "datejust": "datejust", "air-king": "airking", "cellini": "cellini", "oyster perpetual": "oyster_perpetual",
}


def retailer_credit(source: str) -> str:
    if source.startswith("Photo: ") or ", " in source:
        return source
    return RETAILER_CREDITS.get(source, f"Photo: {source}")


def title_family(title: str) -> str:
    low = title.lower()
    for word, family in FAMILY_WORDS.items():
        if word in low:
            return family
    return ""


def title_color(title: str) -> str | None:
    """Dial color written in one of our retailer titles, as one of the names used in the test set."""
    found = re.search(r"(Mother of Pearl|\w+) Dial\b", title)
    color = found[1].lower() if found else None
    return COLOR_NAMES.get(color, color) if color != "diamond" else None


def title_reference(title: str) -> str | None:
    """First reference number in a retailer title, with its letters if written."""
    found = REFERENCE.search(title)
    return found[1].upper() if found else None


def shown_reference(written: str, color: str | None, known: dict[str, set[str]]) -> tuple[str, bool]:
    """(reference to show, whether it is complete). known: digits -> the catalog's references with those digits."""
    number = digits(written)
    options = known.get(number, {number})
    if written in options:
        return written, True
    if len(options) == 1:
        return next(iter(options)), True
    if options == {number + letters for letters in COLOR_LETTERS.values()} and color in COLOR_LETTERS:
        return number + COLOR_LETTERS[color], True
    return number, number in options


def crop_averages(split: str, features: Path) -> tuple[list[str], np.ndarray]:
    """(image ids, unit vectors) of one split's plain photos, whole photo and dial crop averaged."""
    with np.load(features / f"{sh.TAG}_{split}.npz") as data:
        plain = data["augs"] == 0
        keys, views, feats = data["keys"][plain], data["views"][plain], data["feats"][plain].astype("float32")
    whole, crop = views == 0, views == 1
    _, first, second = np.intersect1d(keys[whole], keys[crop], return_indices=True)  # one photo has no crop
    ids = [key.split("/")[-1] for key in keys[whole][first]]
    return ids, sh.unit(sh.unit(feats[whole][first]) + sh.unit(feats[crop][second]))


def retailer_photos(features: Path, include_extra: bool = True) -> dict:
    """One row per retailer photo with a reference in its title. added: photos embedded later."""
    with open("data/manifests/images.csv", encoding="utf-8") as file:
        manifest = {row["image_id"]: row for row in csv.DictReader(file)}
    ids, vectors = map(list, zip(*(crop_averages(split, features) for split in ("train", "val"))))
    swe_records = [manifest[i] for part in ids for i in part]
    swe_written = [title_reference(r["listing_title"]) for r in swe_records]
    swe_rows = [i for i, reference in enumerate(swe_written) if reference]
    swe_records = [swe_records[i] for i in swe_rows]

    all_written = [swe_written[i] for i in swe_rows]
    all_vectors = [np.concatenate(vectors)[swe_rows]]
    all_added = [np.zeros(len(swe_rows), dtype=bool)]
    all_color = [title_color(r["listing_title"]) or "" for r in swe_records]
    all_label = ["datejust" if r["label"].startswith("datejust") else r["label"] for r in swe_records]
    all_page = [r["image_url"] for r in swe_records]
    all_link = [r["image_url"] for r in swe_records]
    all_source = [SOURCE] * len(swe_records)

    with np.load(features / "reference_photos.npz") as data:
        views = data["vectors"].astype("float32")
        sources = data["source"]
        paths = data["path"]
        refs = data["reference"]
        titles = data["title"]
        pages = data["page"]
        image_urls = data["image_url"] if "image_url" in data.files else pages
    check = np.load("models/siglip_head.npz")
    margin = (views[:, 0] @ check["watch_text"].T).max(axis=1) - (views[:, 0] @ check["other_text"].T).max(axis=1)
    keep = views.any(axis=(1, 2)) & (margin >= float(check["watch_threshold"]))
    if not include_extra:
        keep &= (sources == SOURCE)

    extra_idx = []
    for i in np.flatnonzero(keep):
        src = str(sources[i])
        if src == SOURCE:
            image_id = re.split(r"[\\/]", str(paths[i]))[-1].rsplit(".", 1)[0]
            rec = manifest.get(image_id)
            if not rec:
                continue
            ref = title_reference(rec["listing_title"])
            if not ref:
                continue
            img_url = rec["image_url"]
            if not img_url:
                continue
            extra_idx.append(i)
            all_written.append(ref)
            all_color.append(title_color(rec["listing_title"]) or "")
            all_label.append("datejust" if rec["label"].startswith("datejust") else rec["label"])
            all_page.append(img_url)
            all_link.append(img_url)
            all_source.append(SOURCE)
        else:
            ref_raw = str(refs[i]).strip().upper()
            title = str(titles[i])
            ref = ref_raw if REFERENCE.fullmatch(ref_raw) else title_reference(title)
            img_url = str(image_urls[i]).strip()
            if not ref or not img_url:
                continue
            extra_idx.append(i)
            all_written.append(ref)
            all_color.append(title_color(title) or "")
            all_label.append(title_family(title))
            all_page.append(img_url)
            all_link.append(str(pages[i]).strip() or img_url)
            all_source.append(src)

    if extra_idx:
        all_vectors.append(sh.unit(sh.unit(views[extra_idx]).mean(axis=1)))
        all_added.append(np.ones(len(extra_idx), dtype=bool))

    return {"written": all_written, "vectors": np.concatenate(all_vectors), "added": np.concatenate(all_added),
            "color": np.array(all_color), "label": all_label, "page": all_page, "link": all_link, "source": all_source}


def fit_colors(vectors: np.ndarray, colors: np.ndarray) -> tuple[list[str], np.ndarray, np.ndarray]:
    """(color names, weight, bias) of one linear layer trained on the title colors."""
    names = np.array(sorted(c for c, n in Counter(colors.tolist()).items() if c and n >= MIN_COLOR_PHOTOS))
    rows = np.isin(colors, names)
    head, _ = sh.fit_head(vectors[rows], np.searchsorted(names, colors[rows]))
    return names.tolist(), head.weight.detach().numpy(), head.bias.detach().numpy()


def gallery_photos(gallery_npz: Path, catalog: dict) -> dict:
    """Index non-retailer variant_gallery.npz photos so rare dials (e.g. Stella) appear in reference search."""
    empty = {"written": [], "vectors": np.zeros((0, 768), dtype="float32"), "added": np.zeros(0, dtype=bool),
             "color": np.array([], dtype=str), "label": [], "page": [], "link": [], "source": []}
    if not gallery_npz.is_file():
        return empty
    by_var = {
        v["id"]: (family, v.get("reference_examples", []))
        for family, items in catalog.items()
        for v in items
    }
    with np.load(gallery_npz, allow_pickle=False) as g:
        variants = g["variant"]
        paths = g["path"]
        pages = g["page"]
        credits = g["credit"]
        embs = g["emb"].astype("float32")

    written, vectors, label, page_out, link_out, source_out = [], [], [], [], [], []
    for vid, rel_path, url, credit, vec in zip(variants, paths, pages, credits, embs):
        vid_s, path_s, url_s, credit_s = str(vid), str(rel_path), str(url), str(credit)
        if Path(path_s).name.startswith("r_") or vid_s not in by_var:
            continue
        family, refs = by_var[vid_s]
        if not refs:
            continue
        url_ref = title_reference(url_s)
        ref = next((r for r in refs if url_ref and digits(r) == digits(url_ref)), refs[0])
        norm = float(np.linalg.norm(vec))
        vectors.append((vec / norm) if norm > 0 else vec)
        written.append(ref)
        label.append(family)
        page_out.append(f"/variant_gallery/{path_s}")
        link_out.append(url_s)
        source_out.append(credit_s)

    if not written:
        return empty
    return {
        "written": written,
        "vectors": np.stack(vectors).astype("float32"),
        "added": np.ones(len(written), dtype=bool),
        "color": np.array([""] * len(written)),
        "label": label,
        "page": page_out,
        "link": link_out,
        "source": source_out,
    }


def save_compact(path: Path, **arrays):
    """np.savez with everything but the vectors compressed: GitHub refuses files over 100 MiB, and vectors barely shrink."""
    with zipfile.ZipFile(path, "w") as archive:
        for name, array in arrays.items():
            buffer = io.BytesIO()
            np.save(buffer, array, allow_pickle=False)
            kind = zipfile.ZIP_STORED if name == "vectors" else zipfile.ZIP_DEFLATED
            archive.writestr(f"{name}.npy", buffer.getvalue(), compress_type=kind)


def main():
    photos = retailer_photos(FEATURES)
    catalog = json.loads(Path("assets/rolex_variants.json").read_text(encoding="utf-8"))
    extra = gallery_photos(Path("models/variant_gallery.npz"), catalog)
    if extra["written"]:
        photos = {
            "written": photos["written"] + extra["written"],
            "vectors": np.concatenate([photos["vectors"], extra["vectors"]]),
            "added": np.concatenate([photos["added"], extra["added"]]),
            "color": np.concatenate([photos["color"], extra["color"]]),
            "label": photos["label"] + extra["label"],
            "page": photos["page"] + extra["page"],
            "link": photos["link"] + extra["link"],
            "source": photos["source"] + extra["source"],
        }
    known: dict[str, set[str]] = {}
    catalog_family: dict[str, str] = {}
    for family, items in catalog.items():
        for variant in items:
            for reference in variant.get("reference_examples", []):
                known.setdefault(digits(reference), set()).add(reference)
                catalog_family.setdefault(digits(reference), family)
    shown = [shown_reference(w, c, known) for w, c in zip(photos["written"], photos["color"])]
    votes: dict[str, Counter] = {}  # one family per number: single titles are sometimes filed under the wrong one
    for (name, _), label in zip(shown, photos["label"]):
        if label:
            votes.setdefault(digits(name), Counter())[label] += 1
    for num, family in catalog_family.items():
        if num not in votes:
            votes[num] = Counter([family])
    keep = [i for i, (name, _) in enumerate(shown) if digits(name) in votes]
    shown = [shown[i] for i in keep]
    vectors = photos["vectors"][keep]
    colors = photos["color"][keep]
    sources = np.array([photos["source"][i] for i in keep])
    pages = [photos["page"][i] for i in keep]
    links = [photos["link"][i] for i in keep]

    names, name_of = np.unique([name for name, _ in shown], return_inverse=True)
    exact = dict(shown)
    swe = sources == SOURCE
    color_names, weight, bias = fit_colors(vectors[swe], colors[swe])
    credit_list = [retailer_credit(s) for s in sources]
    credits, credit_of = np.unique(credit_list, return_inverse=True)
    credit_dtype = "uint16" if len(credits) > 255 else "uint8"
    save_compact(OUTPUT, vectors=vectors.astype("float16"), names=names, name_of=name_of.astype("int16"),
             exact=np.array([exact[n] for n in names]),
             families=np.array([votes[digits(n)].most_common(1)[0][0] for n in names]),
             pages=np.frombuffer("\n".join(pages).encode(), dtype="uint8"),
             links=np.frombuffer("\n".join(links).encode(), dtype="uint8"),
             credits=credits, credit_of=credit_of.astype(credit_dtype),
             color_names=np.array(color_names), color_weight=weight, color_bias=bias)
    print(len(name_of), "photos,", len(names), "references,", len({digits(n) for n in names}), "numbers,",
          round(OUTPUT.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
