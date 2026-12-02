import sys
import time
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import get_settings
from src.detection.watch_cropper import crop_watch_stages
from src.api.preprocessing_preview import build_steps, encode_data_url
from src.api.contracts import ErrorResponse, StandardHealth, StandardRolexPrediction
from src.api.rolex_response import no_watch_response
from src.api.image_upload import MAX_BYTES, decode_rolex_upload as decode_image
from src.inference.timing import STARTUP, timed
from src.inference.rolex_standard_runtime import (
    get_model, load_model, get_head, get_variant_head, get_open_set,
    head_probabilities, predict_family, predict_image, family_names,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Names re-exported for importers of this module.
__all__ = ["encode_data_url", "get_model", "load_model", "get_head", "get_variant_head", "get_open_set",
           "head_probabilities", "predict_family"]

VARIANT_CATALOG_PATH = PROJECT_ROOT / 'src/identify/rolex_variants.json'
MODEL_PATH = PROJECT_ROOT / 'models/rolex_classifier_model.pt'
HEAD_PATH = PROJECT_ROOT / 'models/clip_head.pt'
VARIANT_HEAD_PATH = PROJECT_ROOT / 'models/variant_head.pt'
OPEN_SET_PATH = PROJECT_ROOT / 'models/open_set.pt'

app = FastAPI(title = 'Rolex Classifier')
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://rolex-finder.vercel.app",
        "https://rolexfinder.onrender.com",
    ],
    allow_origin_regex=r"https://.*\.onrender\.com",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

'''
FastAPI format to operate the project pipeline
'''
@app.post ('/predict', responses={200: {"model": StandardRolexPrediction}, 400: {"model": ErrorResponse}, 413: {"model": ErrorResponse}})
def predict (file: UploadFile = File(...), include_steps: bool = False): 
    '''
    include_steps=true also returns base64 images of each preprocessing step (debug only; the site does not use them).
    '''
    timings: dict = {}
    request_start = time.perf_counter()
    contents = file.file.read(MAX_BYTES + 1)
    if len(contents) > MAX_BYTES:
        raise HTTPException(413, "Image exceeds 15 MB")
    with timed ('decode', timings):
        image = decode_image (contents)
    with timed ('preprocess', timings):
        cropped_image, crop_info, stages = crop_watch_stages (image)
    if crop_info.get("reason") == "no_watch_detected":
        return no_watch_response(family_names())
    
    result = predict_image (cropped_image, timings)
    result["crop_info"] = crop_info
    if include_steps:
        result["steps"] = build_steps (image, stages, crop_info)
    timings["total"] = round ((time.perf_counter() - request_start) * 1000, 1)
    print (f"[timing] request_total={timings['total']}ms", flush = True)
    result["timings_ms"] = timings
    return result


@app.get("/health", responses={200: {"model": StandardHealth}})
async def health():
    """
    Check the health of the site
    """
    return {"status": "ok", "startup_timings_ms": STARTUP}


FRONTEND_DIST_DIR = PROJECT_ROOT / "front_end" / "dist"
if FRONTEND_DIST_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST_DIR), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    port = int(get_settings().port)
    uvicorn.run("src.api.rolex_standard:app", host="localhost", port=port, reload=True)
