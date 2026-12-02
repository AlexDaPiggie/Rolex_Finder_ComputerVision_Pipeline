"""Bounded intake for saved Firecrawl rendered retailer pages.

This module consumes saved Firecrawl JSON by default. Live rendering is only
available through the explicit ``--firecrawl`` option. Image downloads are also
opt-in, host-scoped, recorded with source provenance, and never overwrite files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import re
import shutil
import subprocess
import sys
import time
from io import BytesIO
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

import requests
from PIL import Image


HOSTS = {
    "jomashop": {"www.jomashop.com", "jomashop.com"},
    "macys": {"www.macys.com", "macys.com"},
}
IMAGE_HOSTS = {
    "jomashop": {"cdn2.jomashop.com"},
    "macys": {"slimages.macysassets.com"},
}
DEFAULT_MAX_URLS = 10
MAX_URLS = 25
DEFAULT_MAX_IMAGES = 8
MAX_IMAGE_BYTES = 25 * 1024 * 1024
_LAST_FIRECRAWL_START = 0.0


def _host(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def _check_page_url(retailer: str, url: str) -> None:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in HOSTS[retailer] or parsed.port not in (None, 443):
        raise ValueError(f"URL must use HTTPS on an approved {retailer} page host: {url}")


def _check_image_url(retailer: str, url: str) -> None:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or _host(url) not in IMAGE_HOSTS[retailer] or parsed.port not in (None, 443):
        raise ValueError(f"Image URL must use HTTPS on an approved {retailer} image host: {url}")


def _clean(value) -> str:
    if isinstance(value, (list, tuple)):
        return ""
    return str(value).strip() if value is not None else ""


def _preferred_jomashop(url: str) -> str:
    """Drop cache rendition and thumbnail sizing to request the source image."""
    parts = urlsplit(url)
    path = re.sub(r"/cache/[0-9a-f]+/", "/", parts.path, flags=re.I)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k.lower() not in {"width", "height", "quality", "format"}]
    return urlunsplit((parts.scheme, parts.netloc, path, urlencode(query), ""))


def _preferred_macys(url: str) -> str:
    """Ask Macy's image service for a large view while preserving the image ID."""
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k.lower() not in {"wid", "hei", "fit"}]
    query.append(("wid", "1200"))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))


def _markdown_images(markdown: str):
    # The saved rendered output uses Markdown links; this intentionally avoids
    # the Firecrawl page-wide image array, which includes recommendations.
    for alt, url in re.findall(r"!\[([^\]]*)\]\((https?://[^\s)]+)(?:\s+[^)]*)?\)", markdown):
        yield alt.strip(), url.strip()


def _listing_id(retailer: str, url: str, markdown: str) -> tuple[str, str]:
    if retailer == "macys":
        listing_id = dict(parse_qsl(urlsplit(url).query)).get("ID", "")
        if "/shop/product/" in urlsplit(url).path and listing_id:
            return listing_id, "page_url:ID"
    # Keep Jomashop's URL path as a page key. Its seller SKU and printed model
    # number are distinct identifiers and are not promoted to listing IDs.
    if _is_product_page(retailer, url, markdown):
        path = urlsplit(url).path.rstrip("/")
        return (path.rsplit("/", 1)[-1] if path else ""), "page_url:path"
    return "", "missing"


def _is_product_page(retailer: str, url: str, markdown: str) -> bool:
    path = urlsplit(url).path.lower()
    if retailer == "macys":
        return "/shop/product/" in path and bool(dict(parse_qsl(urlsplit(url).query)).get("ID"))
    return path.endswith(".html") and bool(re.search(r"####\s*(?:Model|Jomashop Sku)\s*\n+", markdown, re.I))


def _product_markdown_images(retailer: str, markdown: str, page_url: str):
    if retailer != "jomashop":
        return []
    # Jomashop's primary gallery precedes the H1 product title. Stop before
    # recommendations/footer, and reject tiny thumbnail renditions.
    content = markdown.split("\n# ", 1)[0]
    output, seen = [], set()
    for alt, raw in _markdown_images(content):
        url = urljoin(page_url, raw)
        if _host(url) != "cdn2.jomashop.com":
            continue
        if re.search(r"(?:width|height)=(?:[0-9]{1,2})(?:&|$)", url, re.I):
            continue
        # Only gallery labels that describe the target page's watch. This
        # excludes product-card images if a rendering moves content around.
        if not alt or not re.search(r"\b(?:watch|image\s*#?\d+)\b", alt, re.I):
            continue
        rendition = _preferred_jomashop(url)
        if url not in seen:
            output.append((url, "rendered_markdown:product_gallery", alt, rendition if rendition != url else ""))
            seen.add(url)
    return output


def parse_rendered(retailer: str, payload: dict, source_path: str = "") -> dict:
    """Turn one saved Firecrawl output into a deterministic source record."""
    if retailer not in HOSTS:
        raise ValueError(f"Unsupported retailer: {retailer}")
    if not isinstance(payload, dict):
        raise ValueError("Rendered input must be a Firecrawl JSON object")
    metadata = payload.get("metadata") or {}
    markdown = _clean(payload.get("markdown"))
    page_url = _clean(metadata.get("sourceURL") or metadata.get("url"))
    if not page_url:
        raise ValueError("Rendered input is missing metadata.sourceURL/url")
    _check_page_url(retailer, page_url)
    product_page = _is_product_page(retailer, page_url, markdown)
    listing_id, listing_id_source = _listing_id(retailer, page_url, markdown)
    title = _clean(metadata.get("og:title") or metadata.get("title") or metadata.get("ogTitle"))
    if not title:
        title = _clean(metadata.get("description"))

    candidates = _product_markdown_images(retailer, markdown, page_url) if product_page else []
    if retailer == "macys" and product_page:
        image = _clean(metadata.get("og:image") or metadata.get("ogImage") or metadata.get("twitter:image"))
        if image:
            source_image = urljoin(page_url, image)
            rendition = _preferred_macys(source_image)
            candidates = [(source_image, "rendered_metadata:og:image", "", rendition if rendition != source_image else "")]
    # If no listing-scoped rendered image was present, leave it absent. The
    # flat images collection is discovery material only and is never assigned.
    assets = []
    for ordinal, (url, source, alt, rendition_url) in enumerate(candidates[:DEFAULT_MAX_IMAGES], 1):
        _check_image_url(retailer, url)
        asset = {"ordinal": ordinal, "url": url, "source": source, "alt": alt}
        if rendition_url:
            _check_image_url(retailer, rendition_url)
            asset["rendition_url"] = rendition_url
        assets.append(asset)
    discovery_urls = _discover_links(retailer, payload, page_url)[:MAX_URLS]
    listing_candidates = discover_listing_candidates(retailer, payload)
    return {
        "retailer": retailer,
        "listing_id": listing_id,
        "listing_id_source": listing_id_source,
        "listing_url": page_url,
        "title": title,
        "seller": "Macy's" if retailer == "macys" else "Jomashop",
        "model_hint": _model_hint(retailer, markdown, title),
        "assets": assets,
        "discovery_urls": discovery_urls,
        "listing_candidates": listing_candidates,
        "source_record": {
            "source_path": source_path,
            "renderer": "firecrawl_saved_render",
            "status_code": metadata.get("statusCode"),
            "image_candidates_total": len(candidates),
            "flat_page_images_ignored": len(payload.get("images") or []),
        },
    }


def _model_hint(retailer: str, markdown: str, title: str) -> str:
    if retailer == "jomashop":
        match = re.search(r"####\s*Model\s*\n+([^\n]+)", markdown, re.I)
        return match.group(1).strip() if match else ""
    # Macy's Style # is useful reference evidence only in the target product's
    # Product Details section. Do not pick up style-like strings from global
    # recommendations or page navigation.
    details = re.search(r"(?is)^##\s+Product Details\s*\n(?P<body>.*?)(?=^##\s|\Z)", markdown, re.M)
    if details:
        match = re.search(r"\bStyle\s*#\s*([A-Z0-9-]+)\b", details.group("body"), re.I)
        if match:
            return match.group(1)
    match = re.search(r"\b([A-Z]{1,5}\d{2,}[A-Z0-9-]*)\b", title)
    return match.group(1) if match else ""


def _discover_links(retailer: str, payload: dict, base_url: str):
    """Return likely product URLs from rendered category links or sitemap XML."""
    markdown = _clean(payload.get("markdown"))
    raw_links = payload.get("links") or []
    candidates = [item for item in raw_links if isinstance(item, str)]
    candidates.extend(re.findall(r"(?<!!)\[[^\]]*\]\((https?://[^\s)]+)", markdown))
    candidates.extend(re.findall(r"<loc>\s*(https?://[^<\s]+)\s*</loc>", markdown, re.I))
    links = []
    for url in candidates:
        absolute = urljoin(base_url, url)
        try:
            _check_page_url(retailer, absolute)
        except ValueError:
            continue
        path = urlsplit(absolute).path.lower()
        if retailer == "jomashop":
            if not path.endswith(".html") or path.endswith(("fashion-watches.html", "watches-by-style.html")):
                continue
        elif "/shop/product/" not in path or not dict(parse_qsl(urlsplit(absolute).query)).get("ID"):
            continue
        canonical = _canonical_listing_url(retailer, absolute)
        if canonical not in links:
            links.append(canonical)
    return links


def _canonical_listing_url(retailer: str, url: str) -> str:
    parts = urlsplit(url)
    if retailer == "macys":
        listing_id = dict(parse_qsl(parts.query)).get("ID", "")
        if not listing_id:
            raise ValueError("Macy's listing candidate has no ID query parameter")
        return urlunsplit(("https", "www.macys.com", parts.path, urlencode([("ID", listing_id)]), ""))
    return urlunsplit(("https", "www.jomashop.com", parts.path.rstrip("/"), "", ""))


def discover_listing_candidates(retailer: str, payload: dict) -> list[dict]:
    """Find category-card links with adjacent retailer product imagery.

    These are preliminary candidates, not a frozen active listing frame:
    rendered pages do not prove availability, complete pagination, variant
    identity, or eligibility.
    """
    if retailer not in HOSTS:
        raise ValueError(f"Unsupported retailer: {retailer}")
    markdown = _clean(payload.get("markdown"))
    metadata = payload.get("metadata") or {}
    page_url = _clean(metadata.get("sourceURL") or metadata.get("url"))
    _check_page_url(retailer, page_url)
    image_host = "cdn2.jomashop.com" if retailer == "jomashop" else "slimages.macysassets.com"
    candidates = []
    card_pattern = re.compile(r"(?m)^\s*-?\s*\[(?P<body>(?:!?\[[^\]]*\]\(https://[^)]+\))+?)\]\((?P<url>https://[^)]+)\)")
    for match in card_pattern.finditer(markdown):
        raw_url = match.group("url")
        images = re.findall(r"!\[([^\]]*)\]\((https://[^)]+)\)", match.group("body"))
        image_path = "/media/catalog/product/" if retailer == "jomashop" else "/is/image/MCY/products/"
        matching_images = [(alt, image_url) for alt, image_url in images
                           if _host(image_url) == image_host and image_path in urlsplit(image_url).path]
        if not matching_images:
            continue
        path = urlsplit(raw_url).path.lower()
        if retailer == "jomashop":
            if not path.endswith(".html") or path.endswith(("fashion-watches.html", "watches-by-style.html")):
                continue
        elif "/shop/product/" not in path or not dict(parse_qsl(urlsplit(raw_url).query)).get("ID"):
            continue
        canonical = _canonical_listing_url(retailer, raw_url)
        alt, image_url = matching_images[0]
        title_match = re.search(r"##\s+\[([^\]]+)\]\(", markdown[match.end():match.end() + 1100])
        title = title_match.group(1).strip() if title_match else alt.strip()
        candidates.append({
            "listing_url": canonical,
            "listing_id": dict(parse_qsl(urlsplit(canonical).query)).get("ID", "") if retailer == "macys" else "",
            "title": title, "image_url": image_url,
            "status": "discovery_candidate", "evidence": "rendered_category_product_card",
        })
    unique, seen = [], set()
    for candidate in candidates:
        if candidate["listing_url"] not in seen:
            seen.add(candidate["listing_url"])
            unique.append(candidate)
    return unique


def _read_json(path: Path):
    value = json.loads(path.read_text(encoding="utf-8"))
    return value if isinstance(value, list) else [value]


def _run_firecrawl(retailer: str, url: str, raw_path: Path) -> dict:
    """Save a rendered markdown/images response and normalize it for parsing."""
    global _LAST_FIRECRAWL_START
    executable = shutil.which("firecrawl")
    if not executable:
        raise FileNotFoundError("firecrawl CLI was not found on PATH")
    if retailer == "macys":
        # Macy's product details are omitted by --only-main-content. Full page
        # capture is needed to retain the target item's Product Details block.
        command = [executable, "scrape", url, "--format", "markdown,html,images",
                   "--wait-for", "3500", "-o", str(raw_path)]
    else:
        command = [executable, "scrape", url, "--only-main-content", "--format", "markdown,images",
                   "--wait-for", "1800", "-o", str(raw_path)]
    # Invoke the npm entry point directly on Windows so URLs stay literal argv
    # values instead of being interpreted by cmd.exe.
    if sys.platform == "win32" and Path(executable).suffix.lower() in {".cmd", ".bat"}:
        entry = Path(executable).parent / "node_modules" / "firecrawl-cli" / "dist" / "index.js"
        node = shutil.which("node")
        if not entry.is_file() or not node:
            raise FileNotFoundError("Install the Firecrawl npm CLI and Node.js, or put a native Firecrawl executable on PATH")
        command = [node, str(entry), *command[1:]]
    elapsed = time.monotonic() - _LAST_FIRECRAWL_START
    if _LAST_FIRECRAWL_START and elapsed < 6.0:
        time.sleep(6.0 - elapsed)
    _LAST_FIRECRAWL_START = time.monotonic()
    result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=120)
    log_path = raw_path.with_suffix(raw_path.suffix + ".log")
    log_path.write_text(f"exit_code: {result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}", encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"firecrawl exited {result.returncode}: {result.stderr.strip() or result.stdout.strip()}; "
                           f"raw output: {raw_path}; log: {log_path}")
    if not raw_path.exists() and result.stdout:
        raw_path.write_text(result.stdout, encoding="utf-8")
    text = raw_path.read_text(encoding="utf-8") if raw_path.exists() else result.stdout
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        payload = {"markdown": text, "images": [], "metadata": {}}
    if not isinstance(payload, dict):
        raise ValueError("Firecrawl output was not a JSON object or markdown text")
    payload.setdefault("metadata", {})
    payload["metadata"].setdefault("sourceURL", url)
    payload.setdefault("markdown", "")
    payload.setdefault("images", [])
    payload["_raw_path"] = str(raw_path)
    if payload["metadata"].get("statusCode") == 429 or payload.get("error"):
        raise RuntimeError(f"Firecrawl response error: {payload.get('error') or 'HTTP 429'}; raw output: {raw_path}")
    return payload


def _sniff_extension(content: bytes, content_type: str) -> str:
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return ".webp"
    if content.startswith((b"II*\x00", b"MM\x00*")):
        return ".tif"
    media_type = content_type.split(";", 1)[0].strip().lower()
    return mimetypes.guess_extension(media_type) or ".bin"


def download_assets(records: list[dict], output_dir: Path, session=None, timeout=30) -> list[dict]:
    """Download each asset without overwriting; return per-asset results/errors."""
    session = session or requests.Session()
    for record in records:
        results = []
        for asset in record["assets"]:
            result = {"ordinal": asset["ordinal"], "url": asset["url"], "source": asset["source"]}
            try:
                _check_image_url(record["retailer"], asset["url"])
                request_urls = [asset["url"]]
                if asset.get("rendition_url") and asset["rendition_url"] not in request_urls:
                    request_urls.append(asset["rendition_url"])
                last_error = None
                for requested_url in request_urls:
                    try:
                        response = session.get(requested_url, timeout=timeout, allow_redirects=False, stream=True)
                        if response.is_redirect or response.is_permanent_redirect:
                            raise ValueError("image redirect refused")
                        response.raise_for_status()
                        content_type = response.headers.get("Content-Type", "")
                        declared_length = response.headers.get("Content-Length")
                        if declared_length and int(declared_length) > MAX_IMAGE_BYTES:
                            raise ValueError(f"image exceeds {MAX_IMAGE_BYTES} byte limit")
                        chunks, total = [], 0
                        for chunk in response.iter_content(chunk_size=64 * 1024):
                            if not chunk:
                                continue
                            total += len(chunk)
                            if total > MAX_IMAGE_BYTES:
                                raise ValueError(f"image exceeds {MAX_IMAGE_BYTES} byte limit")
                            chunks.append(chunk)
                        content = b"".join(chunks)
                        with Image.open(BytesIO(content)) as img:
                            img.verify()
                        with Image.open(BytesIO(content)) as img:
                            dimensions = list(img.size)
                        final_url = getattr(response, "url", requested_url) or requested_url
                        if _host(final_url) not in IMAGE_HOSTS[record["retailer"]] or urlsplit(final_url).scheme != "https":
                            raise ValueError(f"unapproved final image URL: {final_url}")
                        break
                    except Exception as exc:
                        last_error = exc
                        if requested_url == request_urls[-1]:
                            raise
                else:
                    raise last_error or ValueError("no image URL available")
                ext = _sniff_extension(content, content_type)
                digest = hashlib.sha256(content).hexdigest()
                name_key = hashlib.sha256((record["retailer"] + "\0" + record["listing_id"] + "\0" + asset["url"]).encode()).hexdigest()[:20]
                relative = Path("assets") / f"{record['retailer']}-{name_key}{ext}"
                destination = output_dir / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.exists():
                    raise FileExistsError(f"refusing to overwrite {destination}")
                with destination.open("xb") as stream:
                    stream.write(content)
                result.update({"status": "downloaded", "path": relative.as_posix(),
                               "bytes": len(content), "sha256": digest,
                               "content_type": content_type,
                               "final_url": final_url, "width": dimensions[0], "height": dimensions[1],
                               "retrieved_at": datetime.now(timezone.utc).isoformat()})
            except Exception as exc:  # retain failures in the result manifest
                result.update({"status": "failed", "error": f"{type(exc).__name__}: {exc}"})
            results.append(result)
        record["download_results"] = results
    return records


def run(retailer: str, input_paths: list[Path], output: Path, *, urls_file: Path | None = None,
        firecrawl: bool = False, download: bool = False, max_urls: int = DEFAULT_MAX_URLS,
        session=None) -> list[dict]:
    if retailer not in HOSTS:
        raise ValueError(f"Unsupported retailer: {retailer}")
    if max_urls < 1 or max_urls > MAX_URLS:
        raise ValueError(f"max_urls must be between 1 and {MAX_URLS}")
    if output.exists():
        raise FileExistsError(f"refusing to overwrite output manifest: {output}")
    pages = []
    for path in input_paths:
        pages.extend((payload, str(path)) for payload in _read_json(path))
    if urls_file:
        urls = [line.strip() for line in urls_file.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.lstrip().startswith("#")]
        if len(urls) > max_urls:
            raise ValueError(f"URL batch has {len(urls)} entries; limit is {max_urls}")
        if not firecrawl:
            raise ValueError("URL input requires explicit --firecrawl")
        raw_dir = output.parent / (output.stem + "-raw-pages")
        raw_dir.mkdir(parents=True, exist_ok=True)
        rate_limited = False
        for index, url in enumerate(urls):
            raw_path = None
            try:
                _check_page_url(retailer, url)
                raw_path = raw_dir / f"page-{index + 1:03d}-{hashlib.sha256(url.encode()).hexdigest()[:12]}.json"
                if raw_path.exists() or raw_path.with_suffix(raw_path.suffix + ".log").exists():
                    raise FileExistsError(f"refusing to overwrite raw Firecrawl artifact: {raw_path}")
                pages.append((_run_firecrawl(retailer, url, raw_path), f"firecrawl:{url}"))
            except Exception as exc:
                pages.append(({"metadata": {"sourceURL": url}, "markdown": "", "images": [],
                               "_intake_error": f"{type(exc).__name__}: {exc}",
                               "_raw_path": str(raw_path) if raw_path else ""}, f"firecrawl:{url}"))
                if "429" in str(exc) or "rate limit" in str(exc).lower():
                    rate_limited = True
            if rate_limited:
                for remaining in urls[index + 1:]:
                    pages.append(({"metadata": {"sourceURL": remaining}, "markdown": "", "images": [],
                                   "_intake_error": "Skipped after Firecrawl rate limit (429)",
                                   "_raw_path": ""}, f"firecrawl:{remaining}"))
                break
    if len(pages) > max_urls:
        raise ValueError(f"input batch has {len(pages)} entries; limit is {max_urls}")
    records = []
    for payload, source in pages:
        if payload.get("_intake_error"):
            records.append({"retailer": retailer, "listing_url": payload["metadata"].get("sourceURL", ""),
                            "status": "failed", "assets": [], "source_record": {
                                "source_path": source, "renderer": "firecrawl_cli",
                                "error": payload["_intake_error"], "raw_path": payload.get("_raw_path", "")}})
            continue
        record = parse_rendered(retailer, payload, source)
        if payload.get("_raw_path"):
            record["source_record"]["raw_artifact_path"] = payload["_raw_path"]
        records.append(record)
    if download:
        output.parent.mkdir(parents=True, exist_ok=True)
        records = download_assets(records, output.parent, session=session)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(records, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    return records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retailer", choices=sorted(HOSTS), required=True)
    parser.add_argument("--input", type=Path, action="append", default=[], help="Saved Firecrawl JSON; repeatable")
    parser.add_argument("--urls", type=Path, help="Explicit URL batch for --firecrawl, one URL per line")
    parser.add_argument("--firecrawl", action="store_true", help="Explicitly render the supplied --urls with Firecrawl CLI")
    parser.add_argument("--download", action="store_true", help="Download listing-scoped images")
    parser.add_argument("--max-urls", type=int, default=DEFAULT_MAX_URLS,
                        help=f"Maximum pages in this run (default {DEFAULT_MAX_URLS}; hard limit {MAX_URLS})")
    parser.add_argument("--output", type=Path, required=True, help="New JSON result manifest; existing file is rejected")
    args = parser.parse_args(argv)
    records = run(args.retailer, args.input, args.output, urls_file=args.urls,
                  firecrawl=args.firecrawl, download=args.download, max_urls=args.max_urls)
    print(f"Wrote {len(records)} rendered listing records to {args.output}")
    failed = sum(result["status"] == "failed" for record in records for result in record.get("download_results", []))
    if failed:
        print(f"Image download failures: {failed}")


if __name__ == "__main__":
    main()
