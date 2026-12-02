"""
Several photos per variant, so the site can show the one that looks most like the visitor's watch.

    python -m src.training.variant_gallery collect   # copy photos to front_end/public/variant_gallery + list them
    python -m src.training.variant_gallery sheets DIR # contact sheets, to check the photos by eye
    python -m src.training.variant_gallery refs      # photos per reference number
    python -m src.training.variant_gallery ref-matches # refresh the production display index
    python -m src.training.variant_gallery ref-gaps    # list catalog pairs needing verified photos
    modal run experiments/modal/modal_siglip.py::gallery               # embed both -> models/{variant,reference}_gallery.npz

Sources, in this order: the site's photo, retailer photos (swisswatchexpo, labelled by reference number), and for
variants with few of those the web search candidates in data/variant_web. Photos rejected by eye go in
benchmarks/gallery_exclude.json. These are other people's photos: each keeps its credit and link.
"""
import csv
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "front_end/public/variant_gallery"
LIST = ROOT / "benchmarks/variant_gallery.json"
EXCLUDE = ROOT / "benchmarks/gallery_exclude.json"
MAX_RETAILER, FEW, SIDE = 16, 6, 360

# A reference number does not fix the dial colour: where the variant's name does, the file name has to say it too.
MUST_SAY = {
    "datejust_champagne": "champagne",
    "datejust_mop": "mother-of-pearl|mop",
    "datejust_wimbledon": "wimbledon",
    "datejust_palm": "palm",
    "daytona_john_mayer": "green|john-mayer",
    "explorer_i_black": "black",
    "gmt_pepsi": "pepsi|blue-red|blue-and-red|red-blue|red-and-blue",
    "milgauss_white": "white",
    "president_platinum_ice_blue": "ice|blue|glacier",
    "president_white_gold_blue": "blue",
    "president_stella": "stella",
}
NO_RETAILER = ("submariner_comex",)  # mislabelled, see src/training/siglip_head.py


def spread(vectors: np.ndarray, n: int) -> list[int]:
    """Pick n photos that look as different from each other as possible (greedy k-centre)."""
    if len(vectors) <= n:
        return list(range(len(vectors)))
    mean = vectors.mean(axis=0)
    picked = [int((vectors @ mean).argmax())]
    nearest = vectors @ vectors[picked[0]]
    while len(picked) < n:
        picked.append(int(nearest.argmin()))
        nearest = np.maximum(nearest, vectors @ vectors[picked[-1]])
    return picked


def save(source: Path, variant: str, name: str) -> str:
    img = ImageOps.exif_transpose(Image.open(source)).convert("RGB")
    img.thumbnail((SIDE, SIDE), Image.LANCZOS)
    (OUT / variant).mkdir(parents=True, exist_ok=True)
    img.save(OUT / variant / name, quality=82, optimize=True)
    return f"{variant}/{name}"


def collect():
    catalog = json.loads((ROOT / "src/identify/rolex_variants.json").read_text(encoding="utf-8"))
    labels = json.loads((ROOT / "benchmarks/variant_labels.json").read_text())
    rows = {r["image_id"]: r for r in csv.DictReader((ROOT / "data/manifests/images.csv").open(encoding="utf-8"))}
    train = np.load(ROOT / "features_out/enc/siglip2-b16-256_train.npz")
    clean = np.flatnonzero((train["augs"] == 0) & (train["views"] == 0))
    keys, feats = train["keys"][clean], train["feats"][clean].astype("float32")
    site = json.loads((ROOT / "front_end/src/data/variantPhotos.json").read_text(encoding="utf-8"))
    web = json.loads((ROOT / "data/variant_web/manifest.json").read_text(encoding="utf-8"))
    excluded = set(json.loads(EXCLUDE.read_text())) if EXCLUDE.exists() else set()

    if OUT.exists():
        shutil.rmtree(OUT)
    entries = []
    for variant in (v["id"] for family in catalog.values() for v in family):
        found = []
        if variant in site:
            p = site[variant]
            credit = f"Photo: {p['author']}" if p.get("web") else f"{p['author']}, {p['licence']}"
            found.append((ROOT / "front_end/public/variants" / p["file"], "site.jpg", p["page"], credit))
        pool = []
        if variant not in NO_RETAILER:
            for i, key in enumerate(keys):
                stem = key.split("/")[-1]
                if labels.get(key) != variant or stem not in rows:
                    continue
                file_name = rows[stem]["image_url"].rsplit("/", 1)[-1].lower()
                path = ROOT / rows[stem]["local_path"].replace("\\", "/")
                if variant in MUST_SAY and not re.search(rf"(?<![a-z])({MUST_SAY[variant]})(?![a-z])", file_name):
                    continue
                if path.exists():
                    pool.append((i, stem, path))
        for j in spread(feats[[i for i, _, _ in pool]], MAX_RETAILER) if pool else []:
            _, stem, path = pool[j]
            found.append((path, f"r_{stem[:12]}.jpg", rows[stem]["listing_url"], "Photo: swisswatchexpo.com"))
        if len(pool) < FEW:
            for n, item in enumerate(web.get(variant, [])):
                path = ROOT / "data/variant_web" / item["file"]
                if path.exists():
                    found.append((path, f"w_{n}.jpg", item["page"], f"Photo: {item['source']}"))
        if variant == "president_stella":  # checked by eye; "x_" photos count only past the dial-colour check
            folder = ROOT / "data/stella_web"
            pages = {r["file"]: r["page"] for r in csv.DictReader((folder / "manifest.csv").open(encoding="utf-8"))}
            for name in json.loads((folder / "keep.json").read_text()):
                domain = urlparse(pages[name]).netloc.removeprefix("www.")
                found.append((folder / name, f"x_{name[2:]}", pages[name], f"Photo: {domain}"))
        seen = []
        for source, name, page, credit in found:
            if f"{variant}/{name}" in excluded:
                continue
            small = np.asarray(Image.open(source).convert("L").resize((24, 24)), dtype="float32")
            if any(np.abs(small - other).mean() < 4 for other in seen):  # the same photo again
                continue
            seen.append(small)
            entries.append({"variant": variant, "file": save(source, variant, name), "page": page, "credit": credit})
    LIST.write_text(json.dumps(entries, indent=1), encoding="utf-8")
    size = sum(p.stat().st_size for p in OUT.rglob("*.jpg"))
    print(len(entries), "photos,", len({e["variant"] for e in entries}), "variants,", round(size / 1e6, 1), "MB")


REF_OUT = ROOT / "front_end/public/reference_gallery"
REF_LIST = ROOT / "benchmarks/reference_gallery.json"
REF_MATCHES = ROOT / "front_end/src/data/referencePhotoMatches.json"
PER_COLOUR = 2  # photos kept per (variant, reference, dial colour), so no dial colour is left out
COLOURS = ("black", "white", "silver", "blue", "champagne", "slate", "grey", "rhodium", "green", "salmon", "pink",
           "mother-of-pearl", "mop", "brown", "chocolate", "ivory", "meteorite", "red", "purple", "turquoise")


def dial_colour(file_name: str) -> str:
    """The dial colour a retailer file name states ("...-black-dial-..." or "...-black-roman-dial-..."), else "other"."""
    found = re.findall(rf"(?<![a-z])({'|'.join(COLOURS)})(?=(?:-[a-z]+){{0,3}}-dial)", file_name)
    return found[-1] if found else "other"


# Require explicit source evidence for visually distinct configurations that share references.
REFERENCE_DETAILS = {
    "cellini_moonphase_modern": r"moonphase|moon-phase",
    "datejust_fluted": r"fluted-bezel",
    "datejust_smooth": r"smooth(?:-bezel)?|domed-bezel",
    "datejust_champagne": r"champagne(?:-\w+){0,2}-dial",
    "datejust_mop": r"mother-of-pearl|mop",
    "datejust_palm": r"palm",
    "datejust_wimbledon": r"wimbledon",
    "daytona_panda": r"panda|white-dial",
    "daytona_black_dial": r"black-dial",
    "daytona_john_mayer": r"john-mayer|green-dial",
    "daytona_ice_blue": r"ice-blue|glacier-blue|blue-dial",
    "explorer_i_black": r"black-dial",
    "explorer_ii_black": r"black-dial",
    "explorer_ii_polar": r"polar|white-dial",
    "gmt_fat_lady": r"fat-lady|coke|red-and-black|black-and-red",
    "gmt_gold_green": r"green-dial",
    "milgauss_black_gv": r"black-dial",
    "milgauss_white": r"white-dial",
    "milgauss_z_blue": r"z-blue|blue-dial",
    "op_black": r"black-dial",
    "op_blue": r"(?<!turquoise-)blue-dial",
    "op_celebration": r"celebration-dial",
    "op_coral_red": r"(?:coral-)?red-dial",
    "op_green": r"green-dial",
    "op_pink": r"(?:candy-)?pink-dial",
    "op_silver": r"silver-dial",
    "op_turquoise": r"turquoise(?:-blue)?-dial",
    "op_yellow": r"yellow-dial",
    "president_platinum_ice_blue": r"ice-blue|glacier-blue|blue(?:-diamond)?-dial",
    "president_stella": r"stella",
    "president_white_gold_blue": r"blue(?:-\w+){0,2}-dial",
    "sea_dweller_double_red": r"double-red",
    "sea_dweller_great_white": r"black-dial",
    "deepsea_james_cameron": r"cameron|d-blue",
    "submariner_black_date": r"black-dial",
    "submariner_bluesy": r"bluesy|blue-dial",
    "submariner_smurf": r"smurf|blue-dial",
    "submariner_cookie_monster": r"cookie-monster|black-dial",
    "yacht_master_blue_dial": r"blue-dial",
    "yacht_master_everose_metal": r"everose|rose-gold",
    "yacht_master_yellow_gold_metal": r"yellow-gold",
    "yacht_master_rhodium": r"rhodium-dial|slate-dial",
}

VERIFIED_REFERENCES = ROOT / "front_end/src/data/verifiedReferencePhotos.json"
DISPLAY_OUT = ROOT / "front_end/public/reference_previews"
CATALOG_PATH = ROOT / "src/identify/rolex_variants.json"


def has_variant_detail(variant: str, description: str) -> bool:
    pattern = REFERENCE_DETAILS.get(variant) or MUST_SAY.get(variant)
    return not pattern or bool(re.search(rf"(?<![a-z])(?:{pattern})(?![a-z])", description))


def write_reference_matches():
    """Build the display index from the full inventory, independent of embedding splits."""
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    entries = json.loads(REF_LIST.read_text(encoding="utf-8"))
    with (ROOT / "data/manifests/images.csv").open(encoding="utf-8", newline="") as manifest:
        images = {row["image_id"]: row for row in csv.DictReader(manifest)}
    embedded = {}
    for entry in entries:
        embedded.setdefault((entry["variant"], entry["ref"]), []).append(entry)

    by_family = {}
    for row in images.values():
        if row["status"] == "downloaded":
            tokens = file_references(row["image_url"])
            if tokens:
                by_family.setdefault(row["label"], []).append((row, tokens))

    site = json.loads((ROOT / "front_end/src/data/variantPhotos.json").read_text(encoding="utf-8"))
    web_path = ROOT / "data/variant_web/manifest.json"
    web = json.loads(web_path.read_text(encoding="utf-8")) if web_path.is_file() else {}
    gallery = json.loads(LIST.read_text(encoding="utf-8"))
    gallery = {photo["file"]: photo for photo in gallery}
    verified = json.loads(VERIFIED_REFERENCES.read_text(encoding="utf-8"))
    approved = {}
    DISPLAY_OUT.mkdir(parents=True, exist_ok=True)

    for family, variants in catalog.items():
        family_refs = {normalise(ref) for variant in variants for ref in variant["reference_examples"]}
        for variant in variants:
            variant_id = variant["id"]
            approved[variant_id] = {}
            for ref in variant["reference_examples"]:
                photos = []
                approved[variant_id][ref] = photos
                detail = variant.get("reference_features", {}).get(ref, "")
                site_photo = site.get(variant_id)
                if site_photo and site_photo.get("reference") == ref:
                    path = f"{variant_id}/site.jpg"
                    photo = gallery.get(path)
                    if photo and (OUT / path).is_file():
                        photos.append({"file": path, "page": photo["page"], "credit": photo["credit"], "gallery": "variant"})
                    else:
                        photo = sourced_photo(variant_id, ref, family_refs, site_photo, [], {})
                        if photo:
                            photos.append(photo)
                if variant_id not in NO_RETAILER:
                    for entry in embedded.get((variant_id, ref), []):
                        row = images.get(entry["stem"])
                        if row and retailer_matches(variant_id, ref, family_refs, row, file_references(row["image_url"]), detail):
                            if (REF_OUT / entry["file"]).is_file():
                                photos.append(retailer_photo(row, entry["file"]))

                    if not photos:
                        for row, tokens in by_family.get(family, []):
                            if not retailer_matches(variant_id, ref, family_refs, row, tokens, detail):
                                continue
                            path = ROOT / row["local_path"].replace("\\", "/")
                            if path.is_file():
                                photo = save_display_photo(row, path)
                                if photo:
                                    photos.append(photo)
                                    break
                if not photos:
                    photo = verified.get(variant_id, {}).get(ref) or sourced_photo(
                        variant_id, ref, family_refs, site.get(variant_id), web.get(variant_id, []), gallery
                    )
                    if photo:
                        photos.append(photo)

    REF_MATCHES.write_text(json.dumps(approved, indent=2) + "\n", encoding="utf-8")
    total = sum(len(refs) for refs in approved.values())
    covered = sum(bool(photos) for refs in approved.values() for photos in refs.values())
    print(f"{covered}/{total} reference pairs have photos across {len(approved)} variants")


def retailer_matches(variant, reference, family_refs, row, tokens, reference_detail=""):
    name = urlparse(row["image_url"]).path.rsplit("/", 1)[-1].lower()
    detail = has_variant_detail(variant, name) or (
        bool(reference_detail) and has_variant_detail(variant, reference_detail)
    )
    return matches(reference, tokens, family_refs) and detail and not is_modified(name)


def retailer_photo(row, file, gallery=None):
    host = urlparse(row["image_url"]).netloc.removeprefix("cdn.").removeprefix("www.")
    photo = {"file": file, "page": row["image_url"], "credit": f"Photo: {host}"}
    if gallery:
        photo["gallery"] = gallery
    return photo


def save_display_photo(row, path):
    name = f'{row["image_id"]}.jpg'
    target = DISPLAY_OUT / name
    if not target.is_file():
        try:
            with Image.open(path) as original:
                image = ImageOps.exif_transpose(original).convert("RGB")
        except OSError:
            return None
        image.thumbnail((SIDE, SIDE), Image.Resampling.LANCZOS)
        image.save(target, quality=82, optimize=True)
    return retailer_photo(row, name, "preview")


def is_modified(description):
    return bool(re.search(r"(?<![a-z])(?:custom|aftermarket)(?![a-z])", description))


def sourced_photo(variant, ref, family_refs, site, web, gallery):
    sources = []
    if site and (ROOT / "front_end/public/variants" / site["file"]).is_file():
        credit = f'Photo: {site["author"]}' if site.get("web") else f'{site["author"]}, {site["licence"]}'
        sources.append((site["page"], {"file": site["file"], "page": site["page"], "credit": credit, "gallery": "variants"}))
    for index, entry in enumerate(web):
        photo = gallery.get(f"{variant}/w_{index}.jpg")
        if photo and (OUT / photo["file"]).is_file():
            page = photo["page"]
            credit = photo["credit"] if entry.get("source") else f"Photo: {urlparse(page).netloc.removeprefix('www.')}"
            sources.append((f'{entry.get("title", "")} {page}', {"file": photo["file"], "page": page,
                                                                "credit": credit, "gallery": "variant"}))
    for description, photo in sources:
        # Use source titles and product slugs. Ignore image IDs, tracking parameters and other references.
        page = urlparse(photo["page"]).path
        product = description.removesuffix(photo["page"]) + page
        tokens = set(re.findall(r"(?<![0-9a-z])(?:m)?(\d{4,6}[a-z]{0,5})(?![0-9a-z])", product.lower()))
        qualifier = re.sub(r"[^a-z0-9]+", "-", product.lower())
        explicitly_verified = photo["gallery"] == "variants" and site.get("reference") == ref
        if (not is_modified(qualifier) and (explicitly_verified or has_variant_detail(variant, qualifier))
                and [r for r in sorted(family_refs) if matches(r, tokens, family_refs)] == [normalise(ref)]):
            return photo
    return None


def normalise(reference: str) -> str:
    return re.sub(r"[^0-9a-z]", "", reference.lower())


def file_references(image_url: str) -> set[str]:
    """Reference-number-like tokens of a retailer file name, without the shop's stock number at the end."""
    name = Path(urlparse(image_url).path).stem.lower()
    name = re.sub(r"(_\d+_[a-z]_sm|(-\d+)?_[0-9a-f]{4,6}_sm)$", "", name)
    return set(re.findall(r"(?<![0-9a-z])(\d{4,6}[a-z]{0,5})(?![0-9a-z])", name))


def matches(reference: str, tokens: set[str], family_references: set[str]) -> bool:
    """Exact match. A file that gives only the digits counts when the family has one reference with those digits."""
    wanted = normalise(reference)
    if wanted in tokens:
        return True
    suffix = re.fullmatch(r"(\d+)[a-z]+", wanted)
    if not suffix or suffix[1] not in tokens:
        return False
    return sum(re.sub(r"[a-z]+$", "", ref) == suffix[1] for ref in family_references) == 1


def print_reference_gaps():
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    approved = json.loads(REF_MATCHES.read_text(encoding="utf-8"))
    for variants in catalog.values():
        for variant in variants:
            for reference in variant["reference_examples"]:
                if not approved.get(variant["id"], {}).get(reference):
                    print(f'{variant["id"]}\t{reference}\t{variant["display_name"]} {reference}')


def refs():
    """Different-looking retailer photos of every dial colour, per (variant, reference). Training split only, so the
    validation and test photos can measure how well references are ordered (benchmarks/exp/reference_order.py)."""
    catalog = json.loads((ROOT / "src/identify/rolex_variants.json").read_text(encoding="utf-8"))
    rows = {r["image_id"]: r for r in csv.DictReader((ROOT / "data/manifests/images.csv").open(encoding="utf-8"))}
    train = np.load(ROOT / "features_out/enc/siglip2-b16-256_train.npz")
    clean = np.flatnonzero((train["augs"] == 0) & (train["views"] == 0))
    feats = train["feats"][clean].astype("float32")
    by_family: dict[str, list] = {}
    for i, key in enumerate(train["keys"][clean]):
        _, family, stem = key.split("/")
        if stem in rows:
            path = ROOT / rows[stem]["local_path"].replace("\\", "/")
            if path.exists():
                url = rows[stem]["image_url"]
                by_family.setdefault(family, []).append((i, stem, path, url.rsplit("/", 1)[-1].lower(), file_references(url)))

    if REF_OUT.exists():
        shutil.rmtree(REF_OUT)
    REF_OUT.mkdir(parents=True)
    entries, listed = [], 0
    for family, variants in catalog.items():
        family_refs = {normalise(r) for v in variants for r in v.get("reference_examples", [])}
        for variant in variants:
            for reference in variant.get("reference_examples", []):
                listed += 1
                if variant["id"] in NO_RETAILER:
                    continue
                say = MUST_SAY.get(variant["id"])
                pool = [p for p in by_family.get(family, []) if matches(reference, p[4], family_refs)
                        and (not say or re.search(rf"(?<![a-z])({say})(?![a-z])", p[3]))]
                chosen = []
                for colour in sorted({dial_colour(p[3]) for p in pool}):
                    same = [p for p in pool if dial_colour(p[3]) == colour]
                    chosen += [same[j] for j in spread(feats[[p[0] for p in same]], PER_COLOUR)]
                for _, stem, path, _, _ in chosen:
                    name = f"{stem[:16]}.jpg"
                    if not (REF_OUT / name).exists():
                        img = Image.open(path).convert("RGB")
                        img.thumbnail((SIDE, SIDE), Image.LANCZOS)
                        img.save(REF_OUT / name, quality=82, optimize=True)
                    entries.append({"variant": variant["id"], "ref": reference, "file": name,
                                    "page": rows[stem]["listing_url"], "stem": stem})
    REF_LIST.write_text(json.dumps(entries, indent=1), encoding="utf-8")
    write_reference_matches()
    files = list(REF_OUT.glob("*.jpg"))
    print(len(entries), "entries,", len(files), "photos,", round(sum(p.stat().st_size for p in files) / 1e6, 1), "MB;",
          len({(e["variant"], e["ref"]) for e in entries}), "of", listed, "listed references have a photo")


def sheets(folder: str, only: str = "w_|site"):
    """Contact sheets of the photos whose file name matches `only` (default: the unchecked web and site photos)."""
    entries = [e for e in json.loads(LIST.read_text(encoding="utf-8")) if re.search(only, e["file"].split("/")[-1])]
    columns, rows, cell = 8, 6, 200
    for page in range(0, len(entries), columns * rows):
        sheet = Image.new("RGB", (columns * cell, rows * (cell + 28)), "white")
        draw = ImageDraw.Draw(sheet)
        for n, entry in enumerate(entries[page:page + columns * rows]):
            img = Image.open(OUT / entry["file"])
            img.thumbnail((cell - 6, cell - 6))
            x, y = (n % columns) * cell, (n // columns) * (cell + 28)
            sheet.paste(img, (x + 3, y + 3))
            variant, name = entry["file"].split("/")
            draw.text((x + 3, y + cell), f"{page + n} {name[:10]}", fill="black")
            draw.text((x + 3, y + cell + 12), variant[:32], fill="black")
        sheet.save(Path(folder) / f"gallery_{page // (columns * rows)}.jpg", quality=85)
    print(len(entries), "photos on", -(-len(entries) // (columns * rows)), "sheets")


if __name__ == "__main__":
    if sys.argv[1] == "collect":
        collect()
    elif sys.argv[1] == "refs":
        refs()
    elif sys.argv[1] == "ref-matches":
        write_reference_matches()
    elif sys.argv[1] == "ref-gaps":
        print_reference_gaps()
    else:
        sheets(sys.argv[2], *sys.argv[3:])
