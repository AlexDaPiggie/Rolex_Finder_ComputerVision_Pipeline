"""Runtime decisions and validation for calibrated watch-search policies."""
import math
from collections.abc import Mapping, Sequence

LEVELS = ("brand", "model", "reference")

POOLING_OPTIONS = {
    "query_views": ["full", "center_crop"],
    "view_to_photo": "max_similarity",
    "photo_to_reference": "best_ranked_photo",
}


def decide_result(candidates: Sequence[Mapping], policy: Mapping, *, watch_detected: bool = True) -> dict:
    """Apply a frozen policy: one match, up to three possible matches, or nothing.

    Fields are emitted hierarchically from the same top-ranked catalog row.
    ``watch_detected=False`` yields ``no_watch``; weak, missing, or unevidenced
    matches yield ``no_match``. The score and catalog record may be retained
    for internal use, but no alternate candidate is exposed.
    """
    if not watch_detected:
        return {"status": "no_watch", "candidate": None}
    if not candidates:
        return {"status": "no_match", "candidate": None}
    candidate = candidates[0]
    levels = policy.get("levels", {}) if isinstance(policy, Mapping) else {}
    if not isinstance(levels, Mapping):
        levels = {}
    score = candidate.get("similarity")
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
        return {"status": "no_match", "candidate": None}
    out = {key: value for key, value in candidate.items() if key not in {"rank", "similarity"}}
    out["similarity"] = float(score)
    any_field = False
    parent_enabled = True
    for level in LEVELS:
        gate = levels.get(level, {})
        if not isinstance(gate, Mapping):
            gate = {}
        value = candidate.get(level)
        threshold = gate.get("threshold")
        enabled = (gate.get("enabled") is True and isinstance(threshold, (int, float))
                   and not isinstance(threshold, bool) and math.isfinite(threshold) and value is not None)
        passed = enabled and score >= threshold
        if parent_enabled and passed:
            any_field = True
        else:
            out.pop(level, None)
        parent_enabled = parent_enabled and passed
    if not any_field:
        return _candidates(candidates, score, policy)
    return {"status": "match", "candidate": out}


def _candidates(candidates, top_score, policy):
    floor = policy.get("candidate_floor") if isinstance(policy, Mapping) else None
    if floor is None or top_score < floor:
        return {"status": "no_match", "candidate": None}
    chosen, seen = [], set()
    for candidate in candidates:
        brand, reference = candidate.get("brand"), candidate.get("reference")
        key = (str(brand).casefold(), str(reference).casefold())
        if not brand or not reference or key in seen:
            continue
        seen.add(key)
        chosen.append({field: candidate[field] for field in LEVELS if candidate.get(field)})
        if len(chosen) == 3:
            break
    if not chosen:
        return {"status": "no_match", "candidate": None}
    return {"status": "candidates", "candidate": None, "candidates": chosen}


def validate_result_policy(policy, index_sha256):
    """Validate calibrated evidence and its exact index/pooling binding."""
    if not isinstance(policy, dict):
        raise ValueError("result policy must be an object")
    allowed = {"version", "target_precision", "levels", "development_queries", "note",
               "index_sha256", "pooling_options", "release_gates", "release_evidence", "candidate_floor", "research_only"}
    if set(policy) - allowed:
        raise ValueError("result policy has unknown fields")
    if type(policy.get("version")) is not int or policy["version"] != 1:
        raise ValueError("unsupported result policy version")
    if policy.get("index_sha256") != index_sha256:
        raise ValueError("result policy index binding does not match")
    if policy.get("pooling_options") != POOLING_OPTIONS:
        raise ValueError("result policy pooling binding does not match")
    release_gates = policy.get("release_gates")
    research_only = policy.get("research_only", False)
    if not isinstance(research_only, bool):
        raise ValueError("result policy research_only must be true or false")
    if (not isinstance(release_gates, dict) or release_gates.get("release_ready") is not True or
            release_gates.get("measured_gates_met") is not True or
            (release_gates.get("source_access_verified") is not True and not research_only)):
        raise ValueError("result policy does not have a passing release scorecard")
    evidence = policy.get("release_evidence")
    if not isinstance(evidence, dict) or evidence.get("index_sha256") != index_sha256:
        raise ValueError("result policy release evidence does not match the index")
    for field in ("development_output_sha256", "heldout_output_sha256", "manifest_sha256",
                  "source_access_report_sha256"):
        value = evidence.get(field)
        if research_only and field == "source_access_report_sha256" and value is None:
            continue
        if not isinstance(value, str) or len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
            raise ValueError(f"result policy is missing valid {field} evidence")
    target = policy.get("target_precision")
    if (isinstance(target, bool) or not isinstance(target, (int, float)) or not math.isfinite(target)
            or not 0.5 <= target <= 1.0):
        raise ValueError("result policy target precision must be between 0.5 and 1.0")
    floor = policy.get("candidate_floor")
    if "candidate_floor" in policy and (isinstance(floor, bool) or not isinstance(floor, (int, float))
                                        or not math.isfinite(floor) or not -1 <= floor <= 1):
        raise ValueError("result policy candidate_floor must be a finite number from -1 to 1")
    queries = policy.get("development_queries")
    if type(queries) is not int or queries < 1:
        raise ValueError("result policy needs development evidence")
    if not isinstance(policy.get("note"), str) or not policy["note"].strip():
        raise ValueError("result policy note is required")
    levels = policy.get("levels")
    if not isinstance(levels, dict) or set(levels) != set(LEVELS):
        raise ValueError("result policy must define every hierarchy level")
    enabled = {}
    for name in LEVELS:
        gate = levels[name]
        if not isinstance(gate, dict) or type(gate.get("enabled")) is not bool:
            raise ValueError(f"invalid {name} policy gate")
        if gate.get("target_precision") != target:
            raise ValueError(f"invalid {name} target precision")
        if not isinstance(gate.get("gate"), str) or gate["gate"] not in {
            "point precision", "Wilson 95% lower bound"
        }:
            raise ValueError(f"invalid {name} evidence gate")
        accepted, correct, false_accepts = (gate.get(field) for field in ("accepted", "correct", "false_accepts"))
        if any(type(value) is not int or value < 0 for value in (accepted, correct, false_accepts)):
            raise ValueError(f"invalid {name} evidence counts")
        if correct + false_accepts != accepted:
            raise ValueError(f"inconsistent {name} evidence counts")
        enabled[name] = gate["enabled"]
        threshold = gate.get("threshold")
        if gate["enabled"]:
            precision = gate.get("precision")
            if (accepted < 1 or isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or
                    not math.isfinite(threshold) or not -1 <= threshold <= 1):
                raise ValueError(f"invalid enabled {name} threshold")
            if (isinstance(precision, bool) or not isinstance(precision, (int, float)) or
                    not math.isfinite(precision) or not math.isclose(precision, correct / accepted, abs_tol=1e-12)):
                raise ValueError(f"invalid {name} precision evidence")
            if gate["gate"] == "point precision" and precision < target:
                raise ValueError(f"{name} point precision is below target")
            if gate["gate"] == "Wilson 95% lower bound":
                interval = gate.get("precision_95pct_interval")
                if (not isinstance(interval, list) or len(interval) != 2 or
                        any(isinstance(value, bool) or not isinstance(value, (int, float)) or
                            not math.isfinite(value) for value in interval) or
                        not 0 <= interval[0] <= interval[1] <= 1 or interval[0] < target):
                    raise ValueError(f"{name} Wilson evidence is below target")
        elif threshold is not None or accepted != 0:
            raise ValueError(f"disabled {name} gate must have no accepted evidence")
    if enabled["model"] and not enabled["brand"]:
        raise ValueError("model gate requires brand gate")
    if enabled["reference"] and not enabled["model"]:
        raise ValueError("reference gate requires model gate")
    return policy

