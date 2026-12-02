"""Screen SwissWatchExpo studio views using prior checksum-bound visual decisions."""

import argparse
import re
from collections import defaultdict
from pathlib import Path

from src.collection.label_pilot import read_rows
from src.collection.swisswatchexpo.recovery import REVIEW_FIELDS
from src.collection.swisswatchexpo.review import save_rows
from src.collection.validate_images import compute_sha256

REFERENCE_FORMATS = {
    "Audemars Piguet": r"\d{5}[A-Z]{2}\.[A-Z0-9]{2}\.[A-Z0-9]{5,8}\.\d{2}",
    "Breitling": r"[A-Z]{1,2}\d{5}[A-Z0-9]{6,10}|[A-Z]\d{7}/[A-Z]\d{3}",
    "Cartier": r"W[A-Z0-9]{7}",
    "Hublot": r"\d{3}\.[A-Z]{2}\.[A-Z0-9]{4}\.[A-Z]{2}(?:\.[A-Z0-9]+)?",
    "IWC": r"IW\d{6}",
    "Jaeger LeCoultre": r"Q\d{7}",
    "Omega": r"\d{3}\.\d{2}\.\d{2}\.\d{2}\.\d{2}\.\d{3}|\d{4}\.\d{2}\.\d{2}",
    "Panerai": r"PAM\d{5}",
    "Patek Philippe": r"\d{4}(?:/\d{1,4})?[A-Z]{1,3}-\d{3}",
    "Rolex": r"\d{4,6}[A-Z]{0,4}",
    "Tag Heuer": r"[A-Z0-9]{6,10}\.[A-Z0-9]{6}",
    "Tudor": r"M[0-9A-Z]{5,8}-\d{4}",
    "Vacheron Constantin": r"\d{4,5}[A-Z]?/\d{3,4}[A-Z]-[A-Z0-9]{4}",
}
FRONT = re.compile(r"\b(?:straight[- ]on|from the front|front angle|front view)\b", re.I)
ACCESSORY = re.compile(r"\b(?:warranty|case\s?back|documentation|paperwork|ruler|certificates?|tags?)\b", re.I)


def visual_features(path):
    import cv2
    import numpy as np
    from PIL import Image, ImageOps
    from skimage.feature import hog

    with Image.open(path) as image:
        image.draft("RGB", (128, 128))
        thumb = ImageOps.contain(ImageOps.exif_transpose(image).convert("RGB"), (96, 96))
    canvas = Image.new("RGB", (96, 96), "white")
    canvas.paste(thumb, ((96 - thumb.width) // 2, (96 - thumb.height) // 2))
    rgb = np.asarray(canvas)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 40, 100)
    gradients = hog(gray, pixels_per_cell=(16, 16), cells_per_block=(2, 2))
    maps = (gray / 255, edges / 255, gray < 235, gray < 160, rgb.max(2) - rgb.min(2) > 15)
    grid = [cv2.resize(values.astype(np.float32), (8, 8), interpolation=cv2.INTER_AREA).ravel()
            for values in maps]
    return np.concatenate([gradients, *grid])


def fit_visual_screen(review_dirs):
    from sklearn.ensemble import ExtraTreesClassifier

    features, labels = [], []
    for source in review_dirs:
        paths = {row["sha256"]: row["local_path"] for row in read_rows(source / "candidates.csv")}
        for row in read_rows(source / "decisions.csv", REVIEW_FIELDS):
            if "Model Number" in row["review_notes"] or "reference omits" in row["review_notes"]:
                continue  # The image model cannot learn whether the source reference is complete.
            path = Path(paths[row["sha256"]])
            if compute_sha256(path) != row["sha256"]:
                raise ValueError(f"Image differs from the visual decision: {path}")
            features.append(visual_features(path))
            labels.append(row["review_status"] == "pass")
    model = ExtraTreesClassifier(n_estimators=300, min_samples_leaf=2, random_state=42, n_jobs=3)
    return model.fit(features, labels)


ROLEX_SUFFIX_REQUIRED = frozenset({
    "116610", "116613", "116710", "126610", "126711", "126710", "126713", "126720",
})


def exact_reference_hold(row):
    """Flag stock-number conflicts and known incomplete Rolex families."""
    stock = row.get("stock_number")
    reference = row["reference"].strip().upper()
    if stock and reference == stock:
        return "Model Number equals the retailer stock ID."
    if row["brand"].casefold() == "rolex" and reference in ROLEX_SUFFIX_REQUIRED:
        return "Rolex Model Number lacks the suffix that identifies the exact reference."
    return ""


def source_review_reason(row, caption):
    pattern = REFERENCE_FORMATS.get(row["brand"])
    if exact_reference_hold(row) or not pattern or not re.fullmatch(pattern, row["reference"], re.I):
        return "review_reference"
    if ACCESSORY.search(re.sub(r"\btag[ -]heuer\b", "", caption, flags=re.I)):
        return "review_caption"
    return ""


def propose(candidates, links, model, threshold):
    captions = {row["image_url"]: row["photo_description"] for row in links}
    result = []
    scorable = []
    for row in candidates:
        caption = captions[row["image_url"]]
        finding = source_review_reason(row, caption)
        decision = dict(row, pass_probability="", screen=finding or "pending")
        result.append(decision)
        if not finding:
            scorable.append(decision)
    if not scorable:
        return result
    features = [visual_features(row["local_path"]) for row in scorable]
    probabilities = model.predict_proba(features)[:, 1]
    fronts = defaultdict(list)
    for row, probability in zip(scorable, probabilities, strict=True):
        row["pass_probability"] = round(float(probability), 6)
        row["screen"] = "proposed_pass" if probability >= threshold else "review_image"
        if row["screen"] == "proposed_pass" and FRONT.search(captions[row["image_url"]]):
            fronts[row["stock_number"]].append(row)
    for rows in fronts.values():
        ordered = sorted(rows, key=lambda row: row["pass_probability"], reverse=True)
        for row in ordered[1:]:
            row["screen"] = "review_redundant_front"
    return result


def screened_decisions(proposals):
    for row in proposals:
        if row["screen"] == "proposed_pass":
            yield dict(row, review_status="pass", review_notes=(
                f"Studio photo visual screen passed at {row['pass_probability']:.3f}. "
                "The source listing supplied the exact reference."
            ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidates", type=Path)
    parser.add_argument("links", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--training-review", type=Path, action="append", required=True)
    parser.add_argument("--threshold", type=float, default=0.95)
    parser.add_argument("--screened-decisions", type=Path, help="Save passes from the image screen")
    args = parser.parse_args()
    if not 0.0 < args.threshold <= 1.0:
        parser.error("Use a confidence threshold greater than zero and at most one")
    candidates = read_rows(args.candidates)
    model = fit_visual_screen(args.training_review)
    rows = propose(candidates, read_rows(args.links), model, args.threshold)
    fields = (*candidates[0], "pass_probability", "screen") if candidates else ("pass_probability", "screen")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    save_rows(args.output, rows, fields)
    decisions = list(screened_decisions(rows))
    if args.screened_decisions:
        save_rows(args.screened_decisions, decisions, REVIEW_FIELDS)
    print(f"Proposed {len(decisions)} of {len(rows)} photos for review")


if __name__ == "__main__":
    main()
