"""Central settings. Env vars are read on each get_settings() call, never at import."""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALID_DEVICE_VALUES = {"auto", "cpu", "cuda"}
DEFAULT_SCAN_URL = "https://api.watchid.app/scan"


@dataclass(frozen=True)
class Settings:
    root: Path
    model_device: str
    family_model: str
    variant_model: str
    open_set: bool
    siglip_onnx: Path
    ort_threads: int
    watch_index: Path
    watch_result_policy: Path | None
    watch_origins: list[str]
    watchid_api_key: str
    watchid_public_origin: str
    watchid_scan_url: str
    hf_token: str | None
    port: int

    @property
    def models_dir(self) -> Path:
        return self.root / "models"

    @property
    def frontend_dist(self) -> Path:
        return self.root / "front_end" / "dist"

    @property
    def assets_dir(self) -> Path:
        return self.root / "assets"


def get_settings() -> Settings:
    env = os.environ.get
    device = env("MODEL_DEVICE", "auto").strip().lower()
    if device not in VALID_DEVICE_VALUES:
        raise ValueError("MODEL_DEVICE must be one of: auto, cpu, cuda")
    models = ROOT / "models"
    policy = env("WATCH_RESULT_POLICY", "").strip()
    return Settings(
        root=ROOT,
        model_device=device,
        family_model=env("FAMILY_MODEL", "clip_head"),
        variant_model=env("VARIANT_MODEL", "head"),
        open_set=env("OPEN_SET", "off") == "on",
        siglip_onnx=Path(env("SIGLIP_ONNX", str(models / "siglip_vision.onnx"))),
        ort_threads=int(env("ORT_THREADS", "4")),
        watch_index=Path(env("WATCH_INDEX", str(models / "watch_search_index.npz"))),
        watch_result_policy=Path(policy) if policy else models / "watch_search_policy.json",
        watch_origins=env("WATCH_ORIGINS", "").split(),
        watchid_api_key=env("WATCHID_API_KEY", "").strip(),
        watchid_public_origin=env("WATCHID_PUBLIC_ORIGIN", ""),
        watchid_scan_url=env("WATCHID_SCAN_URL", DEFAULT_SCAN_URL),
        hf_token=env("HF_TOKEN"),
        port=int(env("PORT", "8000")),
    )
