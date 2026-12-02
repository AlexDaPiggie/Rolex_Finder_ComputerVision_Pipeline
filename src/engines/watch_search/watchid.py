"""Translate the documented WatchID response without guessing photo ownership."""
import json
import math
import re
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

DEFAULT_SCAN_URL = "https://api.watchid.app/scan"
SCAN_URLS = {DEFAULT_SCAN_URL, "https://identification.nepita.io/scan"}


class WatchIDError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def clean_text(value):
    return value.strip() if isinstance(value, str) and value.strip() else None


def public_https(value):
    value = clean_text(value)
    if value is None:
        return None
    try:
        url = urlsplit(value)
        if url.scheme == "https" and url.hostname and not url.username and not url.password:
            return value
    except ValueError:
        pass
    return None


def similarity(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and 0 <= value <= 1:
        return float(value)
    return None


def normalize_scan(payload):
    if not isinstance(payload, dict) or payload.get("status") != "success" or not isinstance(payload.get("results"), dict):
        raise WatchIDError("WatchID did not return a successful scan")
    data = payload["results"]
    detected_brand = clean_text(data.get("detected_brand"))
    detected_model = clean_text(data.get("detected_model"))
    collection = clean_text(data.get("detected_collection"))
    raw_candidates = data.get("similar_models") or []
    if not isinstance(raw_candidates, list):
        raise WatchIDError("Invalid WatchID candidate list")
    # The scanner docs use detected_model for the reference. The public business
    # example instead puts a model name there. Keep the two cases distinct.
    references = {ref.casefold() for row in raw_candidates if isinstance(row, dict)
                  if (ref := clean_text(row.get("reference")))}
    detected_ref = clean_text(data.get("detected_reference"))
    if detected_ref is None and detected_model:
        looks_like_ref = (re.fullmatch(r"[A-Z0-9][A-Z0-9./-]*", detected_model) and
                          any(ch.isdigit() for ch in detected_model))
        if detected_model.casefold() in references or looks_like_ref:
            detected_ref = detected_model
    model_name = collection if detected_ref == detected_model else detected_model or collection
    candidates = []
    seen = set()
    for row in raw_candidates:
        if not isinstance(row, dict):
            continue
        ref = clean_text(row.get("reference"))
        if not ref:
            continue
        row_brand = clean_text(row.get("brand"))
        primary = (detected_ref is not None and ref.casefold() == detected_ref.casefold()
                   and (not row_brand or not detected_brand or row_brand.casefold() == detected_brand.casefold()))
        brand = row_brand or (detected_brand if primary else None)
        model = clean_text(row.get("model_name")) or clean_text(row.get("collection")) or (model_name if primary else None)
        key = ((brand or "").casefold(), ref.casefold())
        if key in seen:
            continue
        seen.add(key)
        image = public_https(row.get("image"))
        candidates.append({"brand": brand, "model": model, "reference": ref, "configuration": None,
                           "similarity": similarity(row.get("similarity")),
                           "photo": {"src": image, "source_url": image, "credit": "WatchID reference photo"} if image else None})
    if detected_ref and detected_brand and (detected_brand.casefold(), detected_ref.casefold()) not in seen:
        candidates.insert(0, {"brand": detected_brand, "model": model_name, "reference": detected_ref,
                              "configuration": None, "similarity": None, "photo": None})
    return {
        "status": "closest_catalog_matches" if candidates else "no_confident_match",
        "provider": "watchid",
        "detected": {"brand": detected_brand, "model": model_name},
        "candidates": candidates[:5],
    }


def scan(image_url, api_key, endpoint=DEFAULT_SCAN_URL):
    if endpoint not in SCAN_URLS:
        raise WatchIDError("Unsupported WatchID endpoint")
    body = json.dumps({"image_url": image_url, "api_key": api_key, "pricing": 0}).encode()
    request = Request(endpoint, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with build_opener(NoRedirect()).open(request, timeout=20) as response:
            payload = json.loads(response.read(512 * 1024))
    except (URLError, OSError, ValueError) as exc:
        raise WatchIDError("WatchID request failed") from exc
    return normalize_scan(payload)
