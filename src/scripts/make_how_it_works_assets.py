"""
Images and numbers for the diagrams on the How it works page, made by running the fast pipeline on one sample photo.

    python src/scripts/make_how_it_works_assets.py

Needs models/siglip_vision.onnx and experiments/results/fast_served.json (python -m src.evaluation.fast_served). Writes front_end/public/how/*.jpg and front_end/src/data/howItWorks.json.
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from src.engines.common.siglip_onnx import SIZE, centre_crop, load_image  # noqa: E402
from src.engines.fast.identify import family_probabilities, watch_margin  # noqa: E402
from src.engines.fast.runtime import load_models, photo_views, predict_image  # noqa: E402
from src.engines.standard.gate_prompts import NOT_WATCH_PROMPTS, WATCH_PROMPTS  # noqa: E402

# The Daytona sample photo (credits in front_end/public/examples/credits.html). It is not one of the model's stored
# photos: do not swap in one that is, because it would match itself (the Datejust sample does).
PHOTO = ROOT / "assets/how_it_works/sample_daytona.jpg"
# A photo of a person with no watch, for the watch check (credit below).
NO_WATCH = ROOT / "assets/how_it_works/no_watch.jpg"
# A harder photo: the watch is held up in front of a busy room.
BUSY = ROOT / "assets/how_it_works/busy_background.png"
TESTS = ROOT / "experiments/results/fast_served.json"
GALLERY = ROOT / "assets/gallery"
IMAGES = ROOT / "front_end/public/how"
DATA = ROOT / "front_end/src/data/howItWorks.json"
CROP = 0.7
PATCH = 16
COVER = 48  # side of the grey square hidden over each patch for the heatmap
SENTENCES_SHOWN = 3
FAMILIES_SHOWN = 5
NUMBERS_SHOWN = 48
GALLERY_FOLDERS = {"variant": "variant_gallery", "variants": "variants", "preview": "reference_previews"}


def stored_photo(photo):
    """Path of a reference photo named in the engine's answer."""
    return GALLERY / GALLERY_FOLDERS.get(photo.get("gallery"), "reference_gallery") / photo["file"]


def attention_map(encoder, view):
    """How much the 768 numbers change when the area around each patch is hidden. 0 to 1, row by row."""
    square = view.resize((SIZE, SIZE), Image.BICUBIC)
    original = encoder.embed([square])[0]
    cells = SIZE // PATCH
    covered = []
    for row in range(cells):
        for column in range(cells):
            x, y = column * PATCH + PATCH // 2, row * PATCH + PATCH // 2
            image = square.copy()
            ImageDraw.Draw(image).rectangle([x - COVER // 2, y - COVER // 2, x + COVER // 2, y + COVER // 2], (127,) * 3)
            covered.append(image)
    changed = np.concatenate([encoder.embed(covered[n : n + 16]) for n in range(0, len(covered), 16)])
    change = np.clip(1 - changed @ original, 0, None)
    return [round(float(v), 3) for v in change / change.max()]


def sentence_check(encoder, identifier, image):
    """The closest watch and non-watch sentences for one photo, and which side wins."""
    query = encoder.embed([image])[0]

    def closest(sentences, vectors):
        scores = vectors @ query
        return [{"text": sentences[i], "score": round(float(scores[i]), 3)}
                for i in np.argsort(-scores)[:SENTENCES_SHOWN]]

    return {
        "watch": closest(WATCH_PROMPTS, identifier.watch_text),
        "other": closest(NOT_WATCH_PROMPTS, identifier.other_text),
        "passes": watch_margin(query, identifier.watch_text, identifier.other_text) >= identifier.watch_threshold,
    }


def variant_rows(identifier, query, probs):
    """The three best variants and the best one from another family, with both parts of their score."""
    similarity = identifier.similarities(query)
    bonus = identifier.family_weight * np.log(probs[identifier.prototype_family] + 1e-6)
    score = identifier.sim_scale * similarity + bonus
    order = [int(n) for n in np.argsort(-score)]
    best_family = identifier.prototype_family[order[0]]
    other = max((n for n in order if identifier.prototype_family[n] != best_family), key=lambda n: similarity[n])
    rows = []
    for n in [*order[:3], other]:
        variant = identifier.prototype_ids[n]
        vectors, photos = identifier.gallery[variant]
        photo = photos[int((vectors @ query).argmax())]
        name = f"variant-{len(rows)}.jpg"
        shutil.copy(GALLERY / "variant_gallery" / photo["file"], IMAGES / name)
        rows.append({
            "name": identifier.variants[variant]["display_name"].removeprefix("Rolex "),
            "image": name,
            "credit": photo["credit"].removeprefix("Photo:").strip(),
            "similarity": round(float(similarity[n]), 3),
            "familyGuess": round(float(probs[identifier.prototype_family[n]]), 4),
            "looks": round(float(identifier.sim_scale * similarity[n]), 1),
            "penalty": round(float(bonus[n]), 1),
            "score": round(float(score[n]), 1),
        })
    return rows


def busy_photo(detector, encoder, identifier):
    """A small watch in a busy photo, with what each stage of the pipeline makes of it."""
    photo = load_image(BUSY.read_bytes())
    photo.save(IMAGES / "busy.jpg", quality=88)
    box = detector.find(photo)
    views, _ = photo_views(photo, detector)  # whole photo, watch, centre of the watch
    assert len(views) == 3, "the watch in the busy photo is no longer cropped"
    for name, view in zip(("busy-whole", "busy-watch"), views):
        view.resize((SIZE, SIZE), Image.BICUBIC).save(IMAGES / f"{name}.jpg", quality=90)
    embeddings = encoder.embed(views)
    probs = family_probabilities(embeddings[-2:], identifier.weight, identifier.bias, identifier.scale)
    check = sentence_check(encoder, identifier, photo)
    result = predict_image(photo, detector, encoder, identifier, {})

    candidates = []
    for n, candidate in enumerate(result["variant_candidates"]):
        shutil.copy(GALLERY / "variant_gallery" / candidate["photo"]["file"], IMAGES / f"busy-variant-{n}.jpg")
        candidates.append({"name": candidate["display_name"].removeprefix("Rolex "), "share": round(candidate["score"], 3),
                           "image": f"busy-variant-{n}.jpg", "credit": candidate["photo"]["credit"]})
    reference = result["variant_candidates"][0]["references"][0]
    match = reference["photo"] or dict(result["variant_candidates"][0]["photo"], gallery="variant")
    shutil.copy(stored_photo(match), IMAGES / "busy-reference.jpg")
    return {
        "width": photo.width,
        "height": photo.height,
        "box": [round(side, 3) for side in box],
        "numbers": [[round(float(v), 4) for v in row[:NUMBERS_SHOWN]] for row in embeddings[:2]],
        "watchCheck": {"watch": check["watch"][0], "other": check["other"][0], "passes": check["passes"]},
        "families": [{"id": identifier.names[i], "share": round(float(probs[i]), 4)}
                     for i in np.argsort(-probs)[:3]],
        "family": result["predicted_class"],
        "confidence": round(result["confidence"], 3),
        "candidates": candidates,
        "reference": reference["ref"],
        "referenceCredit": match["credit"],
        "otherReferences": [r["ref"] for r in result["variant_candidates"][0]["references"][1:]],
    }


def main():
    detector, encoder, identifier = load_models()
    photo = load_image(PHOTO.read_bytes())
    views = [photo, centre_crop(photo, CROP)]
    IMAGES.mkdir(parents=True, exist_ok=True)
    photo.save(IMAGES / "photo.jpg", quality=88)
    for name, view in zip(("whole", "centre"), views):
        view.resize((SIZE, SIZE), Image.BICUBIC).save(IMAGES / f"{name}.jpg", quality=90)
    result = predict_image(photo, detector, encoder, identifier, {})
    top = result["variant_candidates"][0]
    # the stored photo of the winning variant that is closest to this one
    shutil.copy(GALLERY / "variant_gallery" / top["photo"]["file"], IMAGES / "match.jpg")

    embeddings = encoder.embed(views)
    probs = family_probabilities(embeddings, identifier.weight, identifier.bias, identifier.scale)
    query = embeddings.mean(axis=0)
    query /= np.linalg.norm(query)
    no_watch = load_image(NO_WATCH.read_bytes())
    no_watch.thumbnail((480, 480), Image.BICUBIC)
    no_watch.save(IMAGES / "no-watch.jpg", quality=86)

    candidates = []
    for n, candidate in enumerate(result["variant_candidates"]):
        reference = candidate["references"][0]
        # some references have no photo of their own: use the variant's closest gallery photo
        match = reference["photo"] or dict(candidate["photo"], gallery="variant")
        shutil.copy(stored_photo(match), IMAGES / f"reference-{n}.jpg")
        candidates.append({
            "name": candidate["display_name"].removeprefix("Rolex "),
            "share": round(candidate["score"], 3),
            "reference": reference["ref"],
            "image": f"reference-{n}.jpg",
            "credit": match["credit"].removeprefix("Photo:").strip(),
        })

    DATA.write_text(json.dumps({
        "photo": {"width": photo.width, "height": photo.height},
        "crop": CROP,
        "size": SIZE,
        "patch": PATCH,
        "embedding": [round(float(v), 4) for v in embeddings[0]],
        "attention": attention_map(encoder, photo),
        "watchCheck": {
            "sample": sentence_check(encoder, identifier, photo),
            "noWatch": sentence_check(encoder, identifier, no_watch),
        },
        "families": [{"id": identifier.names[i], "share": round(float(probs[i]), 4)}
                     for i in np.argsort(-probs)[:FAMILIES_SHOWN]],
        "familyCount": len(identifier.names),
        "variantCount": len(identifier.prototype_ids),
        "variantRows": variant_rows(identifier, query, probs),
        "family": result["predicted_class"],
        "confidence": round(result["confidence"], 3),
        "variant": top["display_name"],
        "candidates": candidates,
        # what the result page puts first: closest retailer photos, loaded from the retailer as on that page
        "likely": {
            "nickname": result["likely"]["nickname"],
            "dialColor": result["likely"]["dial_color"],
            "references": [{"reference": r["ref"], "image": r["photo"]["src"], "credit": r["photo"]["credit"].removeprefix("Photo:").strip()}
                           for r in result["likely"]["references"]],
        },
        "searchPhotos": len(identifier.search.name_of),
        "searchReferences": len(identifier.search.numbers),
        "photoCredit": "Shuntfield, CC BY-SA 4.0",
        "busy": busy_photo(detector, encoder, identifier),
        "tests": json.loads(TESTS.read_text(encoding="utf-8")),
        "reference": top["reference_examples"][0],
        "matchCredit": top["photo"]["credit"],
    }, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
