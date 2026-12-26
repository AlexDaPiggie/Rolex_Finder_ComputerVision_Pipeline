"""
Collect candidate photos for rare Rolex variants from Tropical Watch and web search.

    python -m src.collection.rare_rolex --source all --variants missing --limit 6 --max-pages 3 --out data/rare_web

Personal project: photos belong to their owners, and each candidate keeps its page URL and source credit.
All network errors, 403/429 blocks, and small/duplicate images are skipped cleanly.
"""
import argparse
import hashlib
import json
import re
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = ROOT / "assets/rolex_variants.json"
VARIANT_PHOTOS_PATH = ROOT / "assets/variantPhotos.json"
TROPICALWATCH_BASE = "https://tropicalwatch.com"
TROPICALWATCH_ROLEX = f"{TROPICALWATCH_BASE}/brands/rolex"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) RolexFinder/1.0"}

NOISE_PATTERN = re.compile(
    r"(?<![a-z])(custom|aftermarket|replica|fake|homage|tribute|modded|box-only|papers-only|bracelet-only|"
    r"bezel-insert|dial-only|clasp-only)(?![a-z])"
)

# Visual/dial keywords used to match listings and validate web results for rare variants.
RARE_KEYWORDS: dict[str, str] = {
    "airking_dominos": r"domino",
    "airking_explorer_dial": r"explorer",
    "cellini_midas_stone": r"midas|lapis|onyx|tiger|stone|malachite",
    "datejust_buckley": r"buckley",
    "datejust_floral_motif": r"floral",
    "datejust_linen": r"linen",
    "datejust_tapestry": r"tapestry",
    "datejust_wide_boy": r"wide\s*-?\s*boy",
    "daytona_beach": r"beach|chrysoprase|turquoise|pink\s+mother",
    "daytona_eye_of_the_tiger": r"eye\s+of\s+the\s+tiger|116588tbr",
    "daytona_le_mans": r"le\s*-?\s*mans|126529ln|126528ln|126525ln",
    "daytona_leopard": r"leopard|116598saco",
    "daytona_meteorite": r"meteorite",
    "daytona_paul_newman_vintage": r"paul\s+newman|exotic\s+dial",
    "daytona_platona_baguette": r"platona|baguette|116506|126506",
    "daytona_rainbow": r"rainbow|rbow",
    "daytona_zenith_porcelain": r"porcelain|floating",
    "deepsea_challenge_titanium": r"deepsea\s+challenge|126067|titanium",
    "explorer_i_1016_gilt": r"1016|gilt",
    "explorer_i_albino": r"albino",
    "explorer_ii_16550_cream": r"16550|cream|rail",
    "explorer_ii_steve_mcqueen": r"1655|mcqueen|freccione",
    "gmt_bakelite_6542": r"6542|bakelite",
    "gmt_blueberry": r"blueberry",
    "gmt_meteorite_pepsi": r"meteorite",
    "gmt_saru": r"saru",
    "gmt_tiger_eye": r"tiger\s*-?\s*eye|nipple",
    "milgauss_1019_vintage": r"1019",
    "milgauss_6541_honeycomb": r"6541|honeycomb",
    "op_california_dial": r"california|bubbleback",
    "op_tiffany_stamped": r"tiffany",
    "oysterquartz_beta21_5100": r"5100|texano|beta\s*21",
    "president_bark": r"bark",
    "president_khanjar": r"khanjar|oman",
    "president_puzzle_jigsaw": r"puzzle|jigsaw",
    "president_stella": r"stella",
    "president_stone_lapis": r"lapis",
    "president_stone_malachite": r"malachite",
    "president_stone_onyx": r"onyx",
    "president_tridor": r"tridor",
    "president_wood_dial": r"wood|mahogany|birch|walnut|burl",
    "sea_dweller_comex": r"comex",
    "sea_dweller_double_red": r"double\s+red|drsd",
    "sea_dweller_oman_khanjar": r"khanjar|oman",
    "sky_dweller_meteorite": r"meteorite",
    "sky_dweller_mint_green": r"mint\s+green",
    "submariner_big_crown": r"big\s+crown|6538|6200|5510",
    "submariner_comex": r"comex",
    "submariner_milsub": r"milsub|5517|military",
    "submariner_nipple_dial": r"nipple",
    "submariner_red_1680": r"red\s+sub|red\s+1680|1680\s+red",
    "submariner_serti": r"serti",
    "submariner_tropical_gilt": r"tropical|gilt",
    "yacht_master_falcon_eye": r"falcon\s*-?\s*eye|226659",
    "yacht_master_haribo_sats": r"haribo|sats|tutti\s+frutti",
}


def load_catalog(catalog_path: Path = CATALOG_PATH) -> dict[str, list[dict]]:
    return json.loads(catalog_path.read_text(encoding="utf-8"))


def rare_variant_ids(
    catalog: dict[str, list[dict]],
    variant_photos_path: Path | None = VARIANT_PHOTOS_PATH,
) -> list[str]:
    """Return variant IDs missing a site photo or registered in RARE_KEYWORDS."""
    have = set()
    if variant_photos_path and variant_photos_path.is_file():
        have = set(json.loads(variant_photos_path.read_text(encoding="utf-8")).keys())
    ids = []
    for variants in catalog.values():
        for variant in variants:
            vid = variant["id"]
            if vid not in have or vid in RARE_KEYWORDS:
                ids.append(vid)
    return ids


def normalise_text(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def is_noise(text: str) -> bool:
    return bool(NOISE_PATTERN.search(normalise_text(text)))


def _extract_ref_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"[^0-9a-z]+", " ", text.lower())
    return set(re.findall(r"(?<![0-9a-z])(\d{4,6}[a-z]{0,5})(?![0-9a-z])", cleaned))


def _normalise_ref(ref: str) -> str:
    return re.sub(r"[^0-9a-z]", "", ref.lower())


def match_listing_to_variants(
    title: str,
    url: str,
    catalog: dict[str, list[dict]],
    allowed_ids: set[str] | None = None,
) -> list[tuple[str, str]]:
    """Match a listing title and URL to (family, variant_id) pairs using refs and RARE_KEYWORDS."""
    combined = f"{title} {url}"
    if is_noise(combined):
        return []
    lower = combined.lower()
    tokens = _extract_ref_tokens(combined)
    matches = []
    for family, variants in catalog.items():
        for variant in variants:
            vid = variant["id"]
            if allowed_ids is not None and vid not in allowed_ids:
                continue
            refs = {_normalise_ref(r) for r in variant.get("reference_examples", [])}
            ref_hit = bool(refs & tokens)
            kw_pattern = RARE_KEYWORDS.get(vid)
            kw_hit = bool(kw_pattern and re.search(kw_pattern, lower))
            if kw_pattern:
                if kw_hit and (ref_hit or not refs or any(r in lower for r in refs)):
                    matches.append((family, vid))
            elif ref_hit:
                matches.append((family, vid))
    return matches


def parse_tropicalwatch_index(html: str, base_url: str = TROPICALWATCH_BASE) -> list[str]:
    """Extract unique watch detail URLs from a Tropical Watch listing page."""
    soup = BeautifulSoup(html, "html.parser")
    seen = set()
    urls = []
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].split("?", 1)[0].strip()
        if not href.startswith("/watches/") or href.count("/") < 3:
            continue
        full = urljoin(base_url, href)
        if full not in seen:
            seen.add(full)
            urls.append(full)
    return urls


def parse_tropicalwatch_detail(html: str, page_url: str) -> tuple[str, list[str]]:
    """Extract listing title and high-res product image URLs from a Tropical Watch detail page."""
    soup = BeautifulSoup(html, "html.parser")
    title = ""
    h1 = soup.find("h1")
    if h1 and h1.get_text(strip=True):
        title = h1.get_text(" ", strip=True)
    elif soup.title and soup.title.string:
        title = soup.title.string.split("|", 1)[0].strip()

    seen = set()
    images = []
    for img in soup.find_all("img"):
        src = (img.get("src") or img.get("data-src") or "").strip()
        if not src:
            continue
        full = urljoin(page_url, src)
        host = urlparse(full).netloc.lower()
        if "cloudfront.net" not in host and "/watches/" not in full.lower():
            continue
        if full not in seen:
            seen.add(full)
            images.append(full)
    return title, images


def _thumbnail_md5(img: Image.Image) -> str:
    return hashlib.md5(img.resize((32, 32)).tobytes()).hexdigest()


def download_candidate(
    image_url: str,
    dest_dir: Path,
    filename: str,
    seen_md5: set[str],
    min_side: int = 400,
    max_side: int = 1000,
    session: requests.Session | None = None,
) -> dict | None:
    """Download, validate, and save a candidate JPEG image. Returns file metadata or None."""
    getter = session or requests
    try:
        resp = getter.get(image_url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        img = ImageOps.exif_transpose(Image.open(BytesIO(resp.content))).convert("RGB")
    except Exception:
        return None
    if min(img.size) < min_side:
        return None
    digest = _thumbnail_md5(img)
    if digest in seen_md5:
        return None
    seen_md5.add(digest)
    img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_path = dest_dir / filename
    img.save(out_path, quality=88)
    w, h = img.size
    return {"width": w, "height": h, "md5": digest}


def _load_manifest(manifest_path: Path) -> dict[str, list[dict]]:
    if manifest_path.is_file():
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    return {}


def _save_manifest(manifest_path: Path, manifest: dict[str, list[dict]]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")


def _seen_md5s(manifest: dict[str, list[dict]]) -> dict[str, set[str]]:
    seen: dict[str, set[str]] = {}
    for vid, items in manifest.items():
        seen[vid] = {item["md5"] for item in items if item.get("md5")}
    return seen


def collect_tropicalwatch(
    catalog: dict[str, list[dict]],
    target_ids: set[str],
    out_dir: Path,
    manifest: dict[str, list[dict]],
    max_pages: int = 3,
    per_listing: int = 2,
    delay: float = 1.5,
) -> int:
    """Scrape Tropical Watch Rolex listings and save matched rare-variant candidates."""
    manifest_path = out_dir / "manifest.json"
    seen_by_vid = _seen_md5s(manifest)
    existing_pages = {item.get("page") for items in manifest.values() for item in items}
    session = requests.Session()
    added = 0

    for page_num in range(1, max_pages + 1):
        index_url = TROPICALWATCH_ROLEX if page_num == 1 else f"{TROPICALWATCH_ROLEX}?page={page_num}"
        try:
            resp = session.get(index_url, headers=HEADERS, timeout=20)
            if resp.status_code in (403, 429):
                print(f"tropicalwatch stopped on HTTP {resp.status_code} at page {page_num}")
                break
            resp.raise_for_status()
        except Exception as exc:
            print(f"tropicalwatch page {page_num} failed: {exc}")
            break

        detail_urls = parse_tropicalwatch_index(resp.text, TROPICALWATCH_BASE)
        if not detail_urls:
            break

        for detail_url in detail_urls:
            if detail_url in existing_pages:
                continue
            time.sleep(delay)
            try:
                d_resp = session.get(detail_url, headers=HEADERS, timeout=20)
                if d_resp.status_code in (403, 429):
                    print(f"tropicalwatch detail HTTP {d_resp.status_code}: {detail_url}")
                    continue
                d_resp.raise_for_status()
            except Exception:
                continue

            title, img_urls = parse_tropicalwatch_detail(d_resp.text, detail_url)
            matched = match_listing_to_variants(title, detail_url, catalog, target_ids)
            if not matched or not img_urls:
                continue

            for family, vid in matched:
                kept = manifest.setdefault(vid, [])
                seen = seen_by_vid.setdefault(vid, set())
                saved_here = 0
                for img_url in img_urls:
                    if saved_here >= per_listing:
                        break
                    name = f"tw_{len(kept)}.jpg"
                    meta = download_candidate(img_url, out_dir / vid, name, seen, session=session)
                    if not meta:
                        continue
                    kept.append({
                        "file": f"{vid}/{name}",
                        "variant_id": vid,
                        "family": family,
                        "source": "tropicalwatch.com",
                        "source_type": "tropicalwatch",
                        "page": detail_url,
                        "title": title,
                        "image_url": img_url,
                        "query": "tropicalwatch",
                        **meta,
                    })
                    saved_here += 1
                    added += 1
                if saved_here:
                    print(f"tropicalwatch {vid}: +{saved_here} ({title[:60]})")
            _save_manifest(manifest_path, manifest)
        time.sleep(delay)
    return added


def _ddgs_image_search(query: str, max_results: int) -> list[dict]:
    from ddgs import DDGS

    with DDGS() as ddgs:
        return list(ddgs.images(query, max_results=max_results, type_image="photo"))


def collect_web(
    catalog: dict[str, list[dict]],
    target_ids: list[str],
    out_dir: Path,
    manifest: dict[str, list[dict]],
    limit: int = 6,
    delay: float = 1.5,
) -> int:
    """Search DuckDuckGo images for rare variants and download up to limit candidates each."""
    manifest_path = out_dir / "manifest.json"
    seen_by_vid = _seen_md5s(manifest)
    by_id = {
        v["id"]: (family, v)
        for family, variants in catalog.items()
        for v in variants
    }
    session = requests.Session()
    added = 0

    for vid in target_ids:
        if vid not in by_id:
            print(f"unknown variant: {vid}")
            continue
        family, variant = by_id[vid]
        kept = manifest.setdefault(vid, [])
        if len(kept) >= limit:
            continue
        seen = seen_by_vid.setdefault(vid, set())
        existing_urls = {item.get("image_url") for item in kept}

        ref = variant["reference_examples"][0] if variant.get("reference_examples") else ""
        queries = [f"{variant['display_name']} {ref} wristwatch".strip()]
        if len(kept) < limit:
            queries.append(f"{variant['display_name']} vintage auction watch".strip())

        for query in queries:
            if len(kept) >= limit:
                break
            try:
                results = _ddgs_image_search(query, max_results=limit * 3)
            except Exception as exc:
                print(f"web search failed {vid}: {exc}")
                time.sleep(max(delay, 3.0))
                continue

            for result in results:
                if len(kept) >= limit:
                    break
                image_url = result.get("image") or ""
                if not image_url or image_url in existing_urls:
                    continue
                title = result.get("title") or ""
                page = result.get("url") or ""
                if is_noise(f"{title} {page}"):
                    continue
                name = f"web_{len(kept)}.jpg"
                meta = download_candidate(image_url, out_dir / vid, name, seen, session=session)
                if not meta:
                    continue
                existing_urls.add(image_url)
                kept.append({
                    "file": f"{vid}/{name}",
                    "variant_id": vid,
                    "family": family,
                    "source": result.get("source") or urlparse(page).netloc.removeprefix("www.") or "web",
                    "source_type": "web",
                    "page": page,
                    "title": title,
                    "image_url": image_url,
                    "query": query,
                    **meta,
                })
                added += 1
            time.sleep(delay)
        print(f"web {vid}: {len(kept)} total")
        _save_manifest(manifest_path, manifest)
    return added


def resolve_target_variants(
    variants_arg: str,
    catalog: dict[str, list[dict]],
    variant_photos_path: Path = VARIANT_PHOTOS_PATH,
) -> list[str]:
    if variants_arg == "missing":
        return rare_variant_ids(catalog, variant_photos_path)
    if variants_arg == "all":
        return [v["id"] for vs in catalog.values() for v in vs]
    return [item.strip() for item in variants_arg.split(",") if item.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collect candidate photos for rare Rolex variants.")
    parser.add_argument("--source", choices=("all", "tropicalwatch", "web"), default="all")
    parser.add_argument("--variants", default="missing", help="'missing', 'all', or comma-separated variant IDs")
    parser.add_argument("--limit", type=int, default=6, help="Target max candidates per variant for web search")
    parser.add_argument("--per-listing", type=int, default=2, help="Max photos per Tropical Watch listing")
    parser.add_argument("--max-pages", type=int, default=3, help="Max Tropical Watch index pages")
    parser.add_argument("--delay", type=float, default=1.5, help="Delay between requests in seconds")
    parser.add_argument("--out", type=Path, default=ROOT / "data/rare_web")
    args = parser.parse_args(argv)

    catalog = load_catalog(CATALOG_PATH)
    targets = resolve_target_variants(args.variants, catalog, VARIANT_PHOTOS_PATH)
    manifest = _load_manifest(args.out / "manifest.json")

    total_added = 0
    if args.source in ("all", "tropicalwatch"):
        total_added += collect_tropicalwatch(
            catalog, set(targets), args.out, manifest,
            max_pages=args.max_pages, per_listing=args.per_listing, delay=args.delay,
        )
    if args.source in ("all", "web"):
        total_added += collect_web(
            catalog, targets, args.out, manifest,
            limit=args.limit, delay=args.delay,
        )
    print(f"done: +{total_added} candidates in {args.out / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
