"""Read exact references and photo links from public SwissWatchExpo product pages."""

import argparse
import csv
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

from src.collection.label_pilot import read_rows, references_in, write_rows

SHOP = "www.swisswatchexpo.com"
PHOTOS = "cdn.swisswatchexpo.com"
STOCK_IN_PRODUCT_PATH = re.compile(r"^/watches/.+-(\d{4,})/?$")
PHOTO_STEM = re.compile(r"[-_](\d{4,})[_-][a-z0-9]{1,16}(?:_(?:sm|md|lg))?$", re.I)
ACCESSORY = re.compile(r"\b(?:box|papers|manual|certificate|accessories|packaging)\b", re.I)
FACE = re.compile(r"\b(?:face|dial|front)\b", re.I)
DETAIL = re.compile(r"\b(?:close[- ]up|movement|case ?back|back view|rotor|engraving|ruler)\b", re.I)
REFERENCE_TOKEN = re.compile(r"\b[a-z0-9]+(?:[./-][a-z0-9]+)*\b", re.I)
PHOTO_SIZE = {"_sm": 0, "_md": 1, "_lg": 2}
FIELDS = ("stock_number", "brand", "model_name", "reference", "product_url",
          "image_url", "photo_description")


@dataclass(frozen=True)
class Product:
    stock_number: str
    brand: str
    model_name: str
    reference: str
    product_url: str


def product_url(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc != SHOP or not STOCK_IN_PRODUCT_PATH.fullmatch(parts.path):
        raise ValueError("Expected a SwissWatchExpo product URL with a stock number")
    return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/") + "/", "", ""))


def product_specs(soup):
    fields = {"brand", "stock number", "model name", "model number"}
    specs = {}
    for label in soup.find_all(["td", "th", "dt"]):
        key = label.get_text(" ", strip=True).rstrip(":").strip().casefold()
        if key not in fields:
            continue
        value_node = label.find_next_sibling("dd" if label.name == "dt" else ["td", "th"])
        if value_node is None:
            continue
        value = value_node.get_text(" ", strip=True)
        if value and key in specs and specs[key] != value:
            raise ValueError(f"Conflicting product values for {key}")
        if value:
            specs[key] = value
    return specs


def photo_url(value, page_url, stock):
    parts = urlsplit(urljoin(page_url, value))
    path = Path(parts.path)
    if parts.scheme != "https" or parts.netloc != PHOTOS or not parts.path.startswith("/productphotos/"):
        return None
    match = PHOTO_STEM.search(path.stem)
    if path.suffix.casefold() not in {".jpg", ".jpeg", ".png", ".webp"} or not match or match[1] != stock:
        return None
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def parse_product(html, url, *, include_preview=False, prefer_medium=False):
    url = product_url(url)
    soup = BeautifulSoup(html, "html.parser")
    specs = product_specs(soup)
    stock = STOCK_IN_PRODUCT_PATH.fullmatch(urlsplit(url).path)[1]
    if specs.get("stock number") != stock:
        raise ValueError("Stock number on the page does not match the product URL")
    reference = specs.get("model number", "")
    if not specs.get("brand") or not re.search(r"\d", reference) or not specs.get("model name"):
        raise ValueError("Missing exact model number, brand, or model name")
    product = Product(stock, specs["brand"], specs["model name"], reference, url)
    # A title may shorten the manufacturer's reference. Only flag a different
    # code if a stock-matched gallery caption repeats it and omits the exact one.
    title_codes = {
        token for token in REFERENCE_TOKEN.findall(product.model_name)
        if sum(char.isdigit() for char in token) >= 5
        and token.casefold() not in reference.casefold()
    }

    photos = {}
    for image in soup.find_all("img"):
        description = image.get("alt", "").strip()
        if ACCESSORY.search(description) or DETAIL.search(description) or not FACE.search(description):
            continue
        anchor = image.find_parent("a", href=True)
        # The live gallery uses a placeholder src and puts the image in srcset.
        srcset = re.findall(r"https?://[^\s,]+", image.get("srcset", ""))
        addresses = [anchor["href"] if anchor else "", image.get("data-src", ""), image.get("src", ""), *srcset]
        for address in addresses:
            link = photo_url(address, url, stock) if address else None
            if link:
                conflicts = references_in(description, title_codes)
                if conflicts and not references_in(description, {reference}):
                    codes = ", ".join(sorted(conflicts))
                    raise ValueError(f"Model number {reference} conflicts with gallery caption ({codes})")
                path = Path(urlsplit(link).path)
                ending = path.stem[-3:].casefold()
                size = 4 if prefer_medium and ending == "_md" else PHOTO_SIZE.get(ending, 3)
                key = path.with_name(path.stem[:-3]) if ending in PHOTO_SIZE else path.with_suffix("")
                if key not in photos or size > photos[key][0]:
                    photos[key] = (size, link, description)
    rows = [dict(asdict(product), image_url=link, photo_description=description)
            for _, link, description in photos.values()]
    if include_preview:
        # Archived listings often link their original thumbnail only in the
        # page preview. Require the preview to identify this exact product URL.
        preview_pages = soup.select('head meta[property="og:url"][content]')
        preview_images = soup.select('head meta[property="og:image"][content]')
        if (len(preview_pages) == len(preview_images) == 1
                and preview_pages[0]["content"].rstrip("/") == url.rstrip("/")):
            link = photo_url(preview_images[0]["content"], url, stock)
            if link:
                rows.append(dict(asdict(product), image_url=link, photo_description=""))
    return rows


def collect(urls, output, limit):
    urls = list(dict.fromkeys(product_url(line) for line in urls))[:limit]
    saved_rows = read_rows(output, FIELDS) if output.exists() else []
    seen = {row["product_url"] for row in saved_rows}
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists():
        write_rows(output, [], FIELDS)
    listings = photos = 0
    with requests.Session() as session, output.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        for url in urls:
            if url in seen:
                continue
            if listings:
                time.sleep(2)
            listings += 1
            try:
                response = session.get(url, timeout=20)
                response.raise_for_status()
                final_url = product_url(response.url)
                requested_stock = STOCK_IN_PRODUCT_PATH.fullmatch(urlsplit(url).path)[1]
                final_stock = STOCK_IN_PRODUCT_PATH.fullmatch(urlsplit(final_url).path)[1]
                if requested_stock != final_stock:
                    raise ValueError("Redirect changed the stock number")
                if final_url in seen:
                    continue
                rows = parse_product(response.text, final_url)
                if not rows:
                    print(f"Review: no matching face photo | {url}")
                writer.writerows(rows)
                file.flush()
                photos += len(rows)
                if rows:
                    seen.add(final_url)
            except ValueError as error:
                print(f"Review: {error} | {url}")
            except requests.HTTPError as error:
                if error.response.status_code not in {404, 410}:
                    raise
                print(f"Unavailable: {url}")
    print(f"Checked {listings} product pages. Saved {photos} photo links.")


def collect_cached(urls, output, limit, cache, *, cached_only=False, prefer_medium=False, delay=1.0):
    from src.collection.swisswatchexpo.recovery import fetch_product, stock_number

    urls = list(dict.fromkeys(product_url(line) for line in urls))[:limit]
    cache.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    lock = Lock()

    def check(url):
        try:
            page = fetch_product(url, cache, delay, counts, lock, cached_only)
            if page["status"] != 200:
                return url, f"HTTP {page['status']}", []
            final = product_url(page["url"])
            if stock_number(final) != stock_number(url):
                raise ValueError("Redirect changed the stock number")
            rows = parse_product(page["html"], final, prefer_medium=prefer_medium)
            return url, "source_matched" if rows else "no_matching_face_photo", rows
        except (requests.RequestException, ValueError) as error:
            return url, str(error), []

    output.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = list(pool.map(check, urls))
    links = {row["image_url"]: row for _, _, rows in pages for row in rows}
    report = output.with_suffix(".pages.csv")
    with TemporaryDirectory(dir=output.parent) as stage:
        staged_links = Path(stage) / output.name
        staged_report = Path(stage) / report.name
        write_rows(staged_links, links.values(), FIELDS)
        write_rows(staged_report, (dict(url=url, finding=finding, links=len(rows))
                                   for url, finding, rows in pages), ("url", "finding", "links"))
        staged_links.replace(output)
        staged_report.replace(report)
    print(f"Checked {len(pages)} product pages. Saved {len(links)} photo links. {dict(counts)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urls", type=Path, help="Text file with one product URL per line")
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--page-cache", type=Path, help="Keep product pages and listing check results for restart")
    parser.add_argument("--cached-only", action="store_true")
    parser.add_argument("--prefer-medium", action="store_true",
                        help="Use the listing's medium-size gallery link when available")
    parser.add_argument("--page-delay", type=float, default=1.0, help="Seconds between cached collector requests")
    args = parser.parse_args()
    if args.limit < 1 or args.page_delay < 0:
        parser.error("Use a positive limit and a nonnegative page delay")
    urls = [line.strip() for line in args.urls.read_text(encoding="utf-8-sig").splitlines()
            if line.strip() and not line.lstrip().startswith("#")]
    if (args.cached_only or args.prefer_medium) and not args.page_cache:
        parser.error("--cached-only and --prefer-medium require --page-cache")
    if args.page_cache:
        collect_cached(urls, args.output, args.limit, args.page_cache, cached_only=args.cached_only,
                       prefer_medium=args.prefer_medium, delay=args.page_delay)
        return
    try:
        collect(urls, args.output, args.limit)
    except requests.RequestException as error:
        parser.exit(1, f"Stopped fetching product pages. Saved rows can be reused. {error}\n")


if __name__ == "__main__":
    main()
