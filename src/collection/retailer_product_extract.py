"""Extract product labels and linked image URLs from approved retailer inputs.

Offline inputs are saved product HTML or approved CSV/JSON/JSONL exports. Live
page retrieval is opt-in with ``--fetch`` and limited to the requested retailer
host family; it does not use browser impersonation or access workarounds.
"""

import argparse
import csv
import json
import time
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlsplit

import requests
from bs4 import BeautifulSoup


HOSTS = {
    "jomashop": {"jomashop.com", "www.jomashop.com"},
    "macys": {"macys.com", "www.macys.com"},
}
FIELDS = (
    "retailer", "listing_id", "variant_id", "listing_url", "seller", "title",
    "brand", "brand_status", "brand_source", "model", "model_status",
    "model_source", "manufacturer_reference", "reference_status",
    "reference_source", "retailer_sku", "sku_source", "image_url",
    "image_source", "source_record",
)


def _text(value):
    if isinstance(value, dict):
        value = value.get("name") or value.get("@id") or ""
    if isinstance(value, list):
        vals = [_text(x) for x in value]
        vals = list(dict.fromkeys(x for x in vals if x))
        return vals[0] if len(vals) == 1 else ""
    return str(value).strip() if value is not None else ""


def _nodes(data):
    if isinstance(data, list):
        for obj in data:
            yield from _nodes(obj)
    elif isinstance(data, dict):
        if data.get("@type") == "Product" or "Product" in data.get("@type", []):
            yield data
        if isinstance(data.get("@graph"), list):
            yield from _nodes(data["@graph"])


def _unique(objects, key):
    values = []
    sources = []
    for obj, source in objects:
        value = _text(obj.get(key))
        if value and value not in values:
            values.append(value)
            sources.append(source)
    if len(values) == 1:
        return values[0], "present", sources[0]
    if len(values) > 1:
        return " | ".join(values), "ambiguous", " | ".join(sources)
    return "", "missing", ""


def _listing_id(retailer, url, products):
    if retailer == "macys":
        ids = parse_qs(urlsplit(url).query).get("ID", [])
        if ids:
            return ids[0], "url:ID"
    for product, _ in products:
        for key in ("productID", "productId", "@id"):
            value = _text(product.get(key))
            if value:
                return value, f"jsonld:{key}"
    path = urlsplit(url).path.rstrip("/")
    return (path.rsplit("/", 1)[-1] if path else ""), "url:path"


def parse_page(html, retailer, url):
    """Return image rows scoped to the Product node that declared each image."""
    if retailer not in HOSTS:
        raise ValueError(f"Unsupported retailer: {retailer}")
    soup = BeautifulSoup(html, "html.parser")
    products = []
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            products.extend((obj, "jsonld:Product") for obj in _nodes(json.loads(script.string or script.get_text())))
        except (json.JSONDecodeError, TypeError):
            continue

    # Keep repeated copies of the same Product node from creating false conflicts.
    deduped = []
    seen = set()
    page_path = urlsplit(url).path.rstrip("/")
    page_id = parse_qs(urlsplit(url).query).get("ID") if retailer == "macys" else None
    for product, source in products:
        declared_url = _text(product.get("url"))
        if declared_url:
            declared = urlsplit(urljoin(url, declared_url))
            declared_id = parse_qs(declared.query).get("ID") if retailer == "macys" else None
            if declared.hostname not in HOSTS[retailer]:
                continue
            if page_id and declared_id:
                if page_id != declared_id:
                    continue
            elif declared.path.rstrip("/") != page_path:
                continue
        marker = json.dumps(product, sort_keys=True, ensure_ascii=False)
        if marker not in seen:
            seen.add(marker)
            deduped.append((product, source))
    products = deduped

    rows = []
    # Each Product node remains its own identity boundary. A Product image belongs
    # to that node; it is never copied to sibling nodes or recommendations.
    candidates = products or [(None, "")]
    for product, source in candidates:
        if product is None:
            title_tag = soup.select_one('meta[property="og:title"], meta[name="twitter:title"]')
            title = title_tag.get("content", "").strip() if title_tag else ""
            brand = model = reference = sku = seller = ""
            brand_status = model_status = reference_status = sku_status = "missing"
            brand_source = model_source = reference_source = sku_source = ""
            variant, variant_status = "", "missing"
            listing_id, listing_id_source = _listing_id(retailer, url, [])
        else:
            title, title_status, _ = _unique([(product, source)], "name")
            brand, brand_status, brand_source = _unique([(product, source)], "brand")
            model, model_status, model_source = _unique([(product, source)], "model")
            ref_props = []
            for key in ("mpn", "modelNumber", "manufacturerPartNumber"):
                if _text(product.get(key)):
                    ref_props.append(({"value": _text(product[key])}, f"{source}:{key}"))
            reference, reference_status, reference_source = _unique(
                [({"reference": obj["value"]}, src) for obj, src in ref_props], "reference")

            offers = product.get("offers", [])
            offers = offers if isinstance(offers, list) else [offers]
            sku_candidates, sellers = [], []
            for offer in offers:
                if not isinstance(offer, dict):
                    continue
                offer_sku = _text(offer.get("sku"))
                sku_value = offer_sku or _text(product.get("sku"))
                if sku_value:
                    sku_candidates.append(({"sku": sku_value}, f"{source}:offers.sku" if offer_sku else f"{source}:sku"))
                seller_value = _text(offer.get("seller"))
                if seller_value:
                    sellers.append(({"value": seller_value}, f"{source}:offers.seller"))
            if not sku_candidates and _text(product.get("sku")):
                sku_candidates.append(({"sku": _text(product["sku"])}, f"{source}:sku"))
            sku, sku_status, sku_source = _unique(sku_candidates, "sku")
            seller, _, _ = _unique(sellers, "value")

            offer_skus = list(dict.fromkeys(_text(o.get("sku")) for o in offers
                                             if isinstance(o, dict) and _text(o.get("sku"))))
            if len(offer_skus) == 1:
                variant, variant_status = offer_skus[0], "present"
            elif len(offer_skus) > 1:
                variant, variant_status = "", "ambiguous"
            else:
                variant = _text(product.get("sku")) or _text(product.get("productID"))
                variant_status = "present" if variant else "missing"
            listing_id, listing_id_source = _listing_id(retailer, url, [(product, source)])

        images = []
        if product is not None:
            image_values = product.get("image", [])
            image_values = image_values if isinstance(image_values, list) else [image_values]
            for image in image_values:
                if isinstance(image, dict):
                    image = image.get("url") or image.get("contentUrl")
                image = urljoin(url, str(image).strip()) if image else ""
                if image and urlsplit(image).scheme in {"http", "https"} and image not in [x[0] for x in images]:
                    images.append((image, source + ":image"))
        # Metadata is a safe fallback only for a single candidate. It is not a
        # second gallery and cannot be assigned across multiple Product nodes.
        if not images and len(products) <= 1:
            for meta in soup.select('meta[property="og:image"][content], meta[name="twitter:image"][content]'):
                value = meta.get("content", "").strip()
                image = urljoin(url, value) if value else ""
                if urlsplit(image).scheme in {"http", "https"} and image not in [x[0] for x in images]:
                    images.append((image, "meta:" + meta.get("property", meta.get("name", "image"))))
        if not images:
            images = [("", "missing")]
        for image, image_source in images:
            rows.append({
                "retailer": retailer, "listing_id": listing_id, "variant_id": variant,
                "listing_url": url, "seller": seller, "title": title, "brand": brand,
                "brand_status": brand_status, "brand_source": brand_source,
                "model": model, "model_status": model_status, "model_source": model_source,
                "manufacturer_reference": reference, "reference_status": reference_status,
                "reference_source": reference_source, "retailer_sku": sku, "sku_source": sku_source,
                "image_url": image, "image_source": image_source,
                "source_record": json.dumps({"listing_id_source": listing_id_source,
                                              "variant_status": variant_status,
                                              "title_status": title_status if product else "fallback"}, ensure_ascii=False),
            })
    return rows


def _check_url(url, retailer):
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.hostname not in HOSTS[retailer]
            or parts.username or parts.password or parts.port not in (None, 443)):
        raise ValueError(f"URL must use HTTPS on an approved {retailer} host")
    return url


def fetch_page(url, retailer, delay=1.0, session=None):
    """Fetch one explicitly supplied retailer product URL with host-checked redirects."""
    _check_url(url, retailer)
    if delay < 0:
        raise ValueError("delay must be nonnegative")
    own = session is None
    session = session or requests.Session()
    try:
        if delay:
            time.sleep(delay)
        response = session.get(url, timeout=30, allow_redirects=False,
                               headers={"User-Agent": "RolexFinderResearch/1.0"})
        redirects = 0
        while response.is_redirect or response.is_permanent_redirect:
            redirects += 1
            if redirects > 5:
                raise ValueError("Too many redirects")
            location = response.headers.get("Location")
            if not location:
                raise ValueError("Redirect has no Location")
            url = _check_url(urljoin(url, location), retailer)
            if delay:
                time.sleep(delay)
            response = session.get(url, timeout=30, allow_redirects=False,
                                   headers={"User-Agent": "RolexFinderResearch/1.0"})
        response.raise_for_status()
        return response.text, url
    finally:
        if own:
            session.close()


def read_export(path, retailer):
    """Read flat approved exports; normalize common names into manifest rows."""
    path = Path(path)
    if path.suffix.casefold() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            records = list(csv.DictReader(f))
    else:
        text = path.read_text(encoding="utf-8-sig")
        if path.suffix.casefold() == ".jsonl":
            records = [json.loads(line) for line in text.splitlines() if line.strip()]
        else:
            data = json.loads(text)
            records = data if isinstance(data, list) else data.get("products", [data])
    rows = []
    aliases = {"listing_id": ("listing_id", "product_id", "id", "web_id"),
               "variant_id": ("variant_id", "variant",), "listing_url": ("listing_url", "url"),
               "seller": ("seller", "seller_name"), "title": ("title", "name"),
               "brand": ("brand",), "model": ("model", "model_name"),
               "manufacturer_reference": ("manufacturer_reference", "reference", "mpn", "model_number"),
               "retailer_sku": ("retailer_sku", "sku", "item_number"),
               "image_url": ("image_url", "image", "image_link")}
    for record_index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise ValueError(f"Export record {record_index} must be an object")
        row = {"retailer": retailer}
        for field, keys in aliases.items():
            value = next((record[k] for k in keys if record.get(k) not in (None, "")), "")
            row[field] = _text(value)
        row.update({"brand_status": "present" if row["brand"] else "missing",
                    "brand_source": "approved_export" if row["brand"] else "",
                    "model_status": "present" if row["model"] else "missing",
                    "model_source": "approved_export" if row["model"] else "",
                    "reference_status": "present" if row["manufacturer_reference"] else "missing",
                    "reference_source": "approved_export" if row["manufacturer_reference"] else "",
                    "sku_source": "approved_export" if row["retailer_sku"] else "",
                    "source_record": json.dumps(record, ensure_ascii=False, default=str)})
        if "image_urls" in record:
            images = record["image_urls"]
            if not isinstance(images, list):
                raise ValueError(f"Export record {record_index} image_urls must be a list")
        else:
            images = [row["image_url"]] if row["image_url"] else []
        if not images:
            images = [""]
        for image in images:
            if image is not None and not isinstance(image, str):
                raise ValueError(f"Export record {record_index} image entries must be strings")
            image = image or ""
            rows.append({**row, "image_url": image,
                         "image_source": "approved_export" if image else "missing"})
    return rows


def write_rows(rows, output, fmt):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "jsonl":
        with output.open("w", encoding="utf-8", newline="") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    else:
        with output.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retailer", required=True, choices=sorted(HOSTS))
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--html", type=Path, help="Saved product HTML; supply its canonical URL too")
    source.add_argument("--export", type=Path, help="Approved CSV, JSON, or JSONL product export")
    source.add_argument("--url", help="Single product URL; requires --fetch for live retrieval")
    source.add_argument("--url-list", type=Path, help="Text file with one explicitly supplied product URL per line")
    parser.add_argument("--page-url", help="Canonical URL for --html")
    parser.add_argument("--fetch", action="store_true", help="Explicitly retrieve supplied URLs")
    parser.add_argument("--delay", type=float, default=1.0)
    parser.add_argument("--format", choices=("csv", "jsonl"), default="csv")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.delay < 0:
            parser.error("--delay must be nonnegative")
        rows = []
        if args.html:
            if not args.page_url:
                parser.error("--html requires --page-url")
            _check_url(args.page_url, args.retailer)
            rows = parse_page(args.html.read_text(encoding="utf-8"), args.retailer, args.page_url)
        elif args.export:
            rows = read_export(args.export, args.retailer)
        else:
            if not args.fetch:
                parser.error("--url/--url-list requires explicit --fetch")
            urls = [args.url] if args.url else [line.strip() for line in args.url_list.read_text(encoding="utf-8-sig").splitlines()
                                                  if line.strip() and not line.lstrip().startswith("#")]
            for url in urls:
                html, final_url = fetch_page(url, args.retailer, args.delay)
                rows.extend(parse_page(html, args.retailer, final_url))
        write_rows(rows, args.output, args.format)
    except (OSError, ValueError, requests.RequestException, json.JSONDecodeError) as error:
        parser.exit(1, f"Extraction failed: {error}\n")
    print(f"Wrote {len(rows)} image-linked manifest rows to {args.output}")


if __name__ == "__main__":
    main()
