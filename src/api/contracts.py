"""Wire contracts for the two HTTP applications.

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


class LikelyReference(WireModel):
    ref: str
    family: str
    photo: dict[str, Any] | None = None


class LikelyWatch(WireModel):
    """The fast engine's best guess at the exact watch; references are closest first."""
    family: str
    nickname: str | None = None
    dial_color: str
    references: list[LikelyReference]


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
    likely: LikelyWatch | None = None
    # small watch only: the part that was identified, [left, top, right, bottom] as shares of the upright photo
    watch_crop: list[float] | None = None


class StandardHealth(WireModel):
    status: Literal["ok"]
    startup_timings_ms: dict[str, float]


class FastHealth(StandardHealth):
    container: str
