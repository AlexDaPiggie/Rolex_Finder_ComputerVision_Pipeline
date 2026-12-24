"""Lazy SigLIP Rolex model loading and warmup for the fast service."""
import uuid

from src.config import get_settings

from src.engines.fast.identify import Identifier
from src.engines.common.summary import format_model_name
from src.engines.common.siglip_onnx import ImageEncoder, centre_crop
from src.engines.common.timing import STARTUP, timed

_settings = get_settings()
PROJECT_ROOT = _settings.root
HEAD_PATH = PROJECT_ROOT / "models/siglip_head.npz"
CATALOG_PATH = PROJECT_ROOT / "assets/rolex_variants.json"
GALLERY_PATH = PROJECT_ROOT / "models/variant_gallery.npz"
REFERENCE_PATH = PROJECT_ROOT / "models/reference_gallery.npz"
COLOUR_PATH = PROJECT_ROOT / "models/colour_check.npz"
SEARCH_PATH = PROJECT_ROOT / "models/reference_search.npz"


_models = None
_container = {"id": None}


def predict_image(image, encoder, identifier, timings):
    """Run the fast image pipeline using already-loaded dependencies."""
    with timed("embed", timings):
        embeddings = encoder.embed([image, centre_crop(image)])
    with timed("identify", timings):
        if identifier.is_watch(embeddings[0]):
            result = identifier.identify(embeddings)
            result["model_name"] = format_model_name(result)
        else:
            result = identifier.no_watch()
    return result


def load_models():
    """Load the image model and head once, and push one blank image through."""
    global _models
    if _models is None:
        from PIL import Image

        with timed("load_image_model", STARTUP):
            settings = get_settings()
            encoder = ImageEncoder(str(settings.siglip_onnx), settings.ort_threads)
        with timed("load_head", STARTUP):
            identifier = Identifier(HEAD_PATH, CATALOG_PATH, GALLERY_PATH, REFERENCE_PATH, COLOUR_PATH,
                                    SEARCH_PATH)
        with timed("dummy_pass", STARTUP):
            encoder.embed([Image.new("RGB", (640, 480), "white")] * 2)
        _models = encoder, identifier
    return _models


def container_id() -> str:
    """Changes with every new container (made on first use, so memory snapshots do not copy it)."""
    if _container["id"] is None:
        _container["id"] = uuid.uuid4().hex[:8]
    return _container["id"]

