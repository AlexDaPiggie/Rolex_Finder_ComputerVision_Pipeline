"""Local multi-brand search, independent of the HTTP adapter."""
from collections.abc import Callable, Mapping
from typing import Any, Protocol

from PIL import Image

from src.engines.watch_search.policy import decide_result
from src.engines.common.siglip_onnx import centre_crop


class Encoder(Protocol):
    def embed(self, images: list[Image.Image]) -> Any: ...


class SearchIndex(Protocol):
    def rank(self, query: Any, limit: int) -> Any: ...


class DetectionUnavailable(Exception):
    pass


class PolicyUnavailable(Exception):
    pass


class SearchUnavailable(Exception):
    pass


def public_candidate(candidate: Mapping | None) -> dict | None:
    """Expose only gated identity and approved photo attribution fields."""
    if not isinstance(candidate, dict):
        return None
    public = {key: candidate[key] for key in ("brand", "model", "reference") if candidate.get(key)}
    if "brand" not in public:
        return None
    photo = candidate.get("photo")
    if public.get("reference") and isinstance(photo, dict):
        public["photo"] = {key: photo[key] for key in
                           ("src", "source_url", "credit", "license", "license_url", "modifications")
                           if photo.get(key)}
    return public


def search(image: Image.Image, index: SearchIndex, encoder: Encoder, *,
           has_watch: Callable[[Image.Image], bool],
           load_policy: Callable[[SearchIndex], Mapping]) -> dict:
    try:
        detected = has_watch(image)
    except Exception as exc:
        raise DetectionUnavailable from exc
    if not detected:
        return {"status": "no_watch", "provider": "local", "candidate": None}
    try:
        policy = load_policy(index)
    except (OSError, ValueError) as exc:
        raise PolicyUnavailable from exc
    try:
        query = encoder.embed([image, centre_crop(image)])
        ranked = index.rank(query, limit=5)
    except (OSError, RuntimeError, ValueError, IndexError) as exc:
        raise SearchUnavailable from exc
    candidates = [{**row.result(), "rank": rank, "similarity": score}
                  for rank, (row, score) in enumerate(ranked, 1)]
    decision = decide_result(candidates, policy, watch_detected=True)
    result = {"status": decision["status"], "provider": "local",
              "candidate": public_candidate(decision.get("candidate"))}
    if decision["status"] == "candidates":
        result["candidates"] = [item for item in map(public_candidate, decision["candidates"]) if item]
    return result
