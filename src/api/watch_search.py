"""Multi-brand watch search API. Run with uvicorn src.api.watch_search:app."""
import logging
import json
from io import BytesIO
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from typing import Annotated, Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from PIL import Image

from src.config import get_settings
from src.engines.watch_search.watchid import SCAN_URLS, WatchIDError, public_https, scan
from src.engines.watch_search.policy import LEVELS, POOLING_OPTIONS, decide_result, validate_result_policy
from src.engines.watch_search.local_search import (DetectionUnavailable, PolicyUnavailable, SearchUnavailable,
                                       public_candidate as _public_candidate, search as search_catalog)
from src.api.contracts import ErrorResponse, LocalWatchResult, ProviderWatchResult, WatchCapabilities, WatchHealth
from src.engines.watch_search.runtime import load_runtime, load_result_policy
from src.api.image_upload import MAX_BYTES, decode_watch_upload

# Legacy names re-exported for older imports and tests.
__all__ = ["LEVELS", "POOLING_OPTIONS", "decide_result", "validate_result_policy", "_public_candidate"]

app = FastAPI(title="Watch Finder")
app.add_middleware(CORSMiddleware, allow_origins=get_settings().watch_origins,
                   allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
logger = logging.getLogger(__name__)
MAX_PIXELS = 50_000_000
relay_lock = Lock()
relay = {}
RELAY_SECONDS = 90
RELAY_CAPACITY = 8


def runtime():
    try:
        return load_runtime()
    except (OSError, ValueError, RuntimeError, KeyError, ImportError):
        logger.exception("Watch search index or encoder unavailable")
        raise HTTPException(503, "Watch search is unavailable") from None






def detect_watch(image):
    """Lazy injectable boundary to the existing CPU-capable watch detector."""
    from src.detection.watch_cropper import detect_watch as detector
    return detector(image)


def has_watch(image):
    detections = detect_watch(image)
    if not isinstance(detections, dict) or "boxes" not in detections:
        raise ValueError("watch detector returned an invalid result")
    boxes = detections["boxes"]
    try:
        return len(boxes) > 0
    except TypeError as exc:
        raise ValueError("watch detector returned invalid boxes") from exc


def search_local(image, index, encoder):
    try:
        return search_catalog(image, index, encoder, has_watch=has_watch, load_policy=load_result_policy)
    except DetectionUnavailable:
        logger.exception("Watch detector unavailable or invalid")
        raise HTTPException(503, "Watch detection is unavailable") from None
    except PolicyUnavailable:
        logger.exception("Watch result policy is unavailable or invalid")
        raise HTTPException(503, "Watch search policy is unavailable") from None
    except SearchUnavailable:
        logger.exception("Watch catalog ranking failed")
        raise HTTPException(503, "Watch search is unavailable") from None


@app.get("/health", responses={200: {"model": WatchHealth}, 503: {"model": ErrorResponse}})
def health():
    index, _ = runtime()
    try:
        load_result_policy(index)
        policy_ready = True
    except (OSError, ValueError, json.JSONDecodeError):
        policy_ready = False
    return {"status": "ok" if policy_ready else "degraded",
            "search_available": policy_ready,
            "result_policy_ready": policy_ready,
            "encoder": index.encoder_id}


def watchid_settings():
    settings = get_settings()
    key = settings.watchid_api_key
    origin = public_https(settings.watchid_public_origin)
    endpoint = settings.watchid_scan_url
    if not key or origin is None or endpoint not in SCAN_URLS:
        return None
    url = urlsplit(origin)
    if url.path not in ("", "/") or url.query or url.fragment:
        return None
    return key, origin.rstrip("/"), endpoint


@app.get("/identify/capabilities", responses={200: {"model": WatchCapabilities}})
def capabilities():
    return {"watchid": watchid_settings() is not None}


@app.get("/provider-image/{token}")
def provider_image(token: str):
    with relay_lock:
        entry = relay.get(token)
        if not entry or entry[0] <= monotonic():
            relay.pop(token, None)
            raise HTTPException(404, "Image unavailable")
    return Response(entry[1], media_type="image/jpeg", headers={"Cache-Control": "no-store"})


def search_watchid(image, settings):
    key, origin, endpoint = settings
    jpeg = BytesIO()
    # Rebuild the pixel image so EXIF and other source metadata never enter the JPEG.
    Image.frombytes("RGB", image.size, image.tobytes()).save(jpeg, format="JPEG", quality=90)
    token = token_urlsafe(24)
    with relay_lock:
        now = monotonic()
        for expired in [name for name, (deadline, _) in relay.items() if deadline <= now]:
            del relay[expired]
        if len(relay) >= RELAY_CAPACITY:
            raise HTTPException(503, "Broad search is busy")
        relay[token] = (now + RELAY_SECONDS, jpeg.getvalue())
    try:
        result = scan(f"{origin}/provider-image/{token}", key, endpoint)
    except WatchIDError:
        raise HTTPException(502, "Broad search could not get a result from WatchID") from None
    finally:
        with relay_lock:
            relay.pop(token, None)

    # This explicit provider remains experimental. It is never presented as a
    # calibrated local catalog result and never exposes its alternate ranks.
    result["candidates"] = result["candidates"][:1]
    result["experimental"] = True
    return result


@app.post("/identify", responses={200: {"model": LocalWatchResult | ProviderWatchResult},
                                  400: {"model": ErrorResponse}, 413: {"model": ErrorResponse},
                                  502: {"model": ErrorResponse}, 503: {"model": ErrorResponse}})
def identify(file: UploadFile = File(...), mode: Annotated[Literal["local", "watchid"], Form()] = "local"):
    contents = file.file.read(MAX_BYTES + 1)
    if len(contents) > MAX_BYTES:
        raise HTTPException(413, "Image exceeds 15 MB")
    image = decode_watch_upload(contents, MAX_PIXELS)
    if mode == "watchid":
        settings = watchid_settings()
        if settings is None:
            raise HTTPException(503, "Broad search is unavailable")
        return search_watchid(image, settings)
    index, encoder = runtime()
    return search_local(image, index, encoder)
