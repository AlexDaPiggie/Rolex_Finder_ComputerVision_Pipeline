"""
Deployment of the fast pipeline (src/api/fast_app.py) on a Modal CPU container. By default it goes to the test app
`rolex-fast-test`. With ROLEX_LIVE=on it replaces the live `rolex-watch-recognizer`, the address the website calls.

    modal run experiments/modal/modal_siglip.py          # once: puts vision.onnx on the volume
    python -m src.training.siglip_head # writes models/siglip_head.npz
    modal deploy deploy/modal_fast.py  # test app
    ROLEX_LIVE=on modal deploy deploy/modal_fast.py  # live app
    modal app stop rolex-fast-test     # remove it again

No GPU, no torch. Memory snapshots are off: in tests they did not shorten the typical cold start and gave the slowest run
(ROLEX_SNAPSHOT=on to try again).
"""
import os
from pathlib import Path

import modal

APP_ROOT = Path(__file__).resolve().parent.parent
LIVE = os.getenv("ROLEX_LIVE", "off") == "on"
app = modal.App("rolex-watch-recognizer" if LIVE else "rolex-fast-test")
volume = modal.Volume.from_name("rolex-training-data")


def copy_model():
    import shutil

    os.makedirs("/opt/model", exist_ok=True)
    shutil.copy("/data/enc/serve/vision.onnx", "/opt/model/vision.onnx")


image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("fastapi==0.115.12", "python-multipart==0.0.20", "pillow==11.2.1", "numpy==2.2.6",
                 "onnxruntime==1.22.0")
    .run_function(copy_model, volumes={"/data": volume})  # bake the weights into the image
    .env({"PYTHONPATH": "/app", "SIGLIP_ONNX": "/opt/model/vision.onnx", "ORT_THREADS": "4"})
    .add_local_dir(APP_ROOT / "src", remote_path="/app/src", copy=True)
    .add_local_dir(APP_ROOT / "deploy", remote_path="/app/deploy", copy=True)
    .add_local_file(APP_ROOT / "assets/referencePhotoMatches.json",
                    remote_path="/app/assets/referencePhotoMatches.json", copy=True)
    .add_local_file(APP_ROOT / "assets/rolex_variants.json", remote_path="/app/assets/rolex_variants.json", copy=True)
    .add_local_file(APP_ROOT / "models/watch_detector.onnx", remote_path="/app/models/watch_detector.onnx", copy=True)
    .add_local_file(APP_ROOT / "models/siglip_head.npz", remote_path="/app/models/siglip_head.npz", copy=True)
    .add_local_file(APP_ROOT / "models/variant_gallery.npz", remote_path="/app/models/variant_gallery.npz", copy=True)
    .add_local_file(APP_ROOT / "models/reference_gallery.npz", remote_path="/app/models/reference_gallery.npz", copy=True)
    .add_local_file(APP_ROOT / "models/colour_check.npz", remote_path="/app/models/colour_check.npz", copy=True)
    .add_local_file(APP_ROOT / "models/reference_search.npz", remote_path="/app/models/reference_search.npz", copy=True)
    .workdir("/app")
)

# for cold-start measurements, deploy with ROLEX_SCALEDOWN=2 so containers disappear quickly
SCALEDOWN = int(os.getenv("ROLEX_SCALEDOWN", "300"))
SNAPSHOT = os.getenv("ROLEX_SNAPSHOT", "off") == "on"


@app.cls(
    image=image,
    cpu=4.0,
    memory=2048,
    max_containers=2,
    scaledown_window=SCALEDOWN,
    timeout=120,
    enable_memory_snapshot=SNAPSHOT,
)
class RolexWatchAPI:  # the class name is part of the live URL
    @modal.enter(snap=SNAPSHOT)
    def load(self):
        from src.engines.fast.runtime import load_models

        load_models()

    @modal.asgi_app()
    def web(self):
        from src.api.fast_app import app as fastapi_app

        return fastapi_app
