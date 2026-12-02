"""Wire contracts for the three HTTP applications.

These models document responses without filtering route output. Fields that are
only produced by a particular engine or outcome are optional; extra fields are
retained so that documenting a response never changes the public payload.
"""
from typing import Any, Literal

from pydantic import BaseModel


if hasattr(BaseModel, "model_validate"):
    from pydantic import ConfigDict

    class WireModel(BaseModel):
        model_config = ConfigDict(extra="allow")
else:
    class WireModel(BaseModel):
        class Config:
            extra = "allow"


class ErrorResponse(WireModel):
    detail: Any


class VariantCandidate(WireModel):
    id: str
    display_name: str
    score: float
    reference_examples: list[str] | None = None
    references: list[dict[str, Any]] | None = None
    photo: dict[str, Any] | None = None


class RolexPrediction(WireModel):
    predicted_class: str
    confidence: float
    probabilities: dict[str, float]
    variant_note: str | None = None
    variant_status: str | None = None
    variant_candidates: list[VariantCandidate] | None = None
    variant_scores: list[VariantCandidate] | None = None
    model_name: str | None = None
    timings_ms: dict[str, float] | None = None


class StandardRolexPrediction(RolexPrediction):
    """Detector/CLIP engine; no-watch responses omit timing and crop data."""
    rolex_score: float | None = None
    unknown_watch: bool | None = None
    crop_info: dict[str, Any] | None = None
    steps: dict[str, Any] | None = None


class FastRolexPrediction(RolexPrediction):
    """SigLIP engine; includes timings even for no-watch responses."""
    timings_ms: dict[str, float]


class StandardHealth(WireModel):
    status: Literal["ok"]
    startup_timings_ms: dict[str, float]


class FastHealth(StandardHealth):
    container: str


class PhotoAttribution(WireModel):
    src: str | None = None
    source_url: str | None = None
    credit: str | None = None
    license: str | None = None
    license_url: str | None = None
    modifications: str | None = None


class WatchCandidate(WireModel):
    brand: str | None = None
    model: str | None = None
    reference: str | None = None
    photo: PhotoAttribution | None = None


class LocalWatchResult(WireModel):
    status: Literal["match", "candidates", "no_match", "no_watch"]
    provider: Literal["local"]
    candidate: WatchCandidate | None
    candidates: list[WatchCandidate] = []


class ProviderWatchResult(WireModel):
    status: Literal["closest_catalog_matches", "no_confident_match"]
    provider: Literal["watchid"]
    detected: dict[str, str | None]
    candidates: list[WatchCandidate]
    experimental: bool


class WatchHealth(WireModel):
    status: Literal["ok", "degraded"]
    search_available: bool
    result_policy_ready: bool
    encoder: str


class WatchCapabilities(WireModel):
    watchid: bool
