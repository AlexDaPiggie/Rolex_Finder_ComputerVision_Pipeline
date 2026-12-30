"""Central settings. Env vars are read on each get_settings() call, never at import."""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALID_DEVICE_VALUES = {"auto", "cpu", "cuda"}


@dataclass(frozen=True)
class Settings:
    root: Path
    model_device: str
    siglip_onnx: Path
    ort_threads: int

    @property
    def models_dir(self) -> Path:
        return self.root / "models"

    @property
    def assets_dir(self) -> Path:
        return self.root / "assets"


def get_settings() -> Settings:
    env = os.environ.get
    device = env("MODEL_DEVICE", "auto").strip().lower()
    if device not in VALID_DEVICE_VALUES:
        raise ValueError("MODEL_DEVICE must be one of: auto, cpu, cuda")
    models = ROOT / "models"
    return Settings(
        root=ROOT,
        model_device=device,
        siglip_onnx=Path(env("SIGLIP_ONNX", str(models / "siglip_vision.onnx"))),
        ort_threads=int(env("ORT_THREADS", "4")),
    )
