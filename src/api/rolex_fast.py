"""
The fast pipeline as an API: one SigLIP2 image model on CPU, no detector, no torch.
Shares core /predict fields with the standard API; timing and health fields differ.

    uvicorn src.api.rolex_fast:app --port 8000  # needs SIGLIP_ONNX=<path to vision.onnx>
"""
import time

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from src.engines.common.siglip_onnx import load_image
from src.engines.common.timing import STARTUP, timed
from src.api.contracts import ErrorResponse, FastHealth, FastRolexPrediction
from src.engines.fast.runtime import (
    PROJECT_ROOT, ONNX_PATH, HEAD_PATH, CATALOG_PATH, GALLERY_PATH, REFERENCE_PATH,
    COLOUR_PATH, THREADS, load_models, container_id, predict_image,
)


# Legacy names re-exported for src.api.fast and older imports.
__all__ = ["PROJECT_ROOT", "ONNX_PATH", "HEAD_PATH", "CATALOG_PATH", "GALLERY_PATH", "REFERENCE_PATH", "COLOUR_PATH", "THREADS"]

app = FastAPI(title="Rolex Classifier (fast)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://rolex-finder.vercel.app", "https://rolexfinder.onrender.com"],
    allow_origin_regex=r"https://.*\.onrender\.com|http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.post("/predict", responses={200: {"model": FastRolexPrediction}, 400: {"model": ErrorResponse}})
def predict(file: UploadFile = File(...)):
    timings: dict = {}
    start = time.perf_counter()
    encoder, identifier = load_models()
    with timed("decode", timings):
        try:
            image = load_image(file.file.read())
        except Exception:
            raise HTTPException(status_code=400, detail="There's something wrong with the uploaded image")
    result = predict_image(image, encoder, identifier, timings)
    timings["total"] = round((time.perf_counter() - start) * 1000, 1)
    result["timings_ms"] = timings
    return result


@app.get("/health", responses={200: {"model": FastHealth}})
def health():
    load_models()
    return {"status": "ok", "container": container_id(), "startup_timings_ms": STARTUP}
