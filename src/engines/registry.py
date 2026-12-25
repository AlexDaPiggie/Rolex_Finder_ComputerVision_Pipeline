"""One list of the engines: what is live, which file serves it, where it deploys, what it needs."""
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from src.config import ROOT

MODELS = ROOT / "models"
ASSETS = ROOT / "assets"


@dataclass(frozen=True)
class EngineInfo:
    name: str
    status: Literal["production", "experimental"]
    app: str
    deploy: str
    artifacts: tuple[Path, ...]
    also_deploys: tuple[str, ...] = ()


ENGINES: dict[str, EngineInfo] = {
    "standard": EngineInfo(
        name="standard", status="production", app="src/api/standard_app.py",
        deploy="deploy/modal_standard.py", also_deploys=("deploy/Dockerfile",),
        artifacts=(MODELS / "rolex_classifier_model.pt", MODELS / "clip_head.pt", MODELS / "variant_head.pt",
                   MODELS / "open_set.pt", ASSETS / "rolex_variants.json"),
    ),
    "fast": EngineInfo(
        name="fast", status="production", app="src/api/fast_app.py", deploy="deploy/modal_fast.py",
        artifacts=(MODELS / "watch_detector.onnx", MODELS / "siglip_vision.onnx", MODELS / "siglip_head.npz", MODELS / "variant_gallery.npz", MODELS / "reference_gallery.npz",
                   MODELS / "colour_check.npz", MODELS / "reference_search.npz", ASSETS / "rolex_variants.json", ASSETS / "referencePhotoMatches.json"),
    ),
}

# Production artifacts that are not tracked in git, and the command that makes each one.
ARTIFACT_SOURCES: dict[Path, str] = {
    MODELS / "watch_detector.onnx": "modal run experiments/modal/modal_detector.py::train, saved on the volume as detector/watch_yolo11n.onnx",
    MODELS / "siglip_head.npz": "python -m src.training.siglip_head",
    MODELS / "variant_gallery.npz": "modal run experiments/modal/modal_siglip.py::gallery",
    MODELS / "reference_gallery.npz": "modal run experiments/modal/modal_siglip.py::gallery",
    MODELS / "colour_check.npz": "modal run experiments/modal/modal_siglip.py::gallery",
    MODELS / "reference_search.npz": "python -m src.training.reference_search",
    ASSETS / "referencePhotoMatches.json": "python -m src.training.variant_gallery ref-matches",
    MODELS / "siglip_vision.onnx": "external: SigLIP2 base vision encoder ONNX export, saved as models/siglip_vision.onnx",
}
