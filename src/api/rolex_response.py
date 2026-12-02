"""Response mapping for the standard Rolex detector."""


def no_watch_response(names: list[str]) -> dict:
    result = dict()
    predicted_class = "No Watch Detected"
    confidence = 0.0
    probabilities = {name: 0.0 for name in names}
    
    variant_note = "No watch was detected in the image. Please upload an image that clearly shows a watch"
    variant_candidates = [
        {
            "id": "None",
            "display_name": "None",
            "score": 0.0,
            "reference_examples": None
        },
        {
            "id": "None",
            "display_name": "None",
            "score": 0.0,
            "reference_examples": None
        },
        {
            "id": "None",
            "display_name": "None",
            "score": 0.0,
            "reference_examples": None
        },
    ]

    result["predicted_class"] = predicted_class
    result["confidence"] = confidence
    result["probabilities"] = probabilities
    result["variant_note"] = variant_note
    result["variant_candidates"] = variant_candidates

    return result
