"""Lazy SigLIP Rolex model loading and warmup for the fast service."""
import uuid

from src.config import get_settings

from src.engines.fast.crop import WatchDetector, small_watch_area
from src.engines.fast.identify import Identifier
from src.engines.common.summary import format_model_name
from src.engines.common.siglip_onnx import ImageEncoder, centre_crop, shrink
from src.engines.common.timing import STARTUP, timed

_settings = get_settings()
PROJECT_ROOT = _settings.root
HEAD_PATH = PROJECT_ROOT / "models/siglip_head.npz"
CATALOG_PATH = PROJECT_ROOT / "assets/rolex_variants.json"
GALLERY_PATH = PROJECT_ROOT / "models/variant_gallery.npz"
REFERENCE_PATH = PROJECT_ROOT / "models/reference_gallery.npz"
COLOUR_PATH = PROJECT_ROOT / "models/colour_check.npz"
SEARCH_PATH = PROJECT_ROOT / "models/reference_search.npz"
DETECTOR_PATH = PROJECT_ROOT / "models/watch_detector.onnx"


_models = None
_container = {"id": None}


def photo_views(photo, detector) -> tuple[list, list[float] | None]:
    """(views, cropped area). Views: whole photo and its centre. For a small watch: whole photo, then the watch and its centre.

    The last two are identified; the first one decides whether there is a watch at all.
    The area is [left, top, right, bottom] as shares of the photo, or None when nothing was cropped.
    """
    whole = shrink(photo)
    area = small_watch_area(photo.size, detector.find(whole))
    if area is None:
        return [whole, centre_crop(whole)], None
    watch = photo.crop(area)
    return [whole, watch, centre_crop(watch)], [side / full for side, full in zip(area, photo.size * 2)]


def predict_image(photo, detector, encoder, identifier, timings):
    """Run the fast image pipeline using already-loaded dependencies. photo: at full size, so a small watch stays sharp."""
    with timed("find_watch", timings):
        views, area = photo_views(photo, detector)
    with timed("embed", timings):
        embeddings = encoder.embed(views)
    with timed("identify", timings):
        if identifier.is_watch(embeddings[0]):
            result = identifier.identify(embeddings[-2:])
            result["model_name"] = format_model_name(result)
            result["watch_crop"] = area
        else:
            result = identifier.no_watch()
    return result


def load_models():
    """(detector, encoder, identifier), loaded once, with one blank image pushed through."""
    global _models
    if _models is None:
        from PIL import Image

        with timed("load_image_model", STARTUP):
            settings = get_settings()
            encoder = ImageEncoder(str(settings.siglip_onnx), settings.ort_threads)
        with timed("load_detector", STARTUP):
            detector = WatchDetector(DETECTOR_PATH, settings.ort_threads)
        with timed("load_head", STARTUP):
            identifier = Identifier(HEAD_PATH, CATALOG_PATH, GALLERY_PATH, REFERENCE_PATH, COLOUR_PATH,
                                    SEARCH_PATH)
        with timed("dummy_pass", STARTUP):
            blank = Image.new("RGB", (640, 480), "white")
            detector.find(blank)
            encoder.embed([blank] * 3)
        _models = detector, encoder, identifier
    return _models


def container_id() -> str:
    """Changes with every new container (made on first use, so memory snapshots do not copy it)."""
    if _container["id"] is None:
        _container["id"] = uuid.uuid4().hex[:8]
    return _container["id"]

