"""Collect and compare reference label proposals for an offline dataset pilot."""

import argparse
import base64
import hashlib
import io
import json
import os
import time
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageOps

from src.collection.label_pilot import read_rows, write_rows
from src.engines.watch_search.watchid import scan

VISION_URL = "https://vision.googleapis.com/v1/images:annotate"
SCOPE = "https://www.googleapis.com/auth/cloud-platform"
TRUTH_FIELDS = ("case_id", "brand", "reference", "source_url", "reviewed")
EVIDENCE_FIELDS = ("case_id", "page_url", "brand", "reference", "source_kind", "reviewed")
COMMONS_MANIFESTS = (Path("data/otherwatches_commons/manifest.csv"), Path("data/commons/manifest.csv"))


class VisionImageError(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__(f"Vision image error {code}")


def image_url_key(url):
    return urlsplit(url)._replace(query="", fragment="").geturl()


def prepare(import_csv, output, controls_csv=None):
    cases = {}
    truth = []
    rows = [("gap", row) for row in read_rows(import_csv) if row["status"] == "review"]
    if controls_csv:
        rows.extend(("control", row) for row in read_rows(controls_csv))
    for group, row in rows:
        uri = urlsplit(row["image_url"])
        if uri.scheme != "https" or uri.netloc != "upload.wikimedia.org" or row["rights"] != "approved":
            raise ValueError("The pilot requires public Wikimedia images with recorded reuse rights")
        url = image_url_key(row["image_url"])
        case_id = hashlib.sha256(url.encode()).hexdigest()[:20]
        if case_id in cases:
            raise ValueError("The same image appears twice in the pilot")
        cases[case_id] = {"case_id": case_id, "group": group, "image_url": url,
                          "source_url": row["listing_url"], "rights_source": row["rights_source"]}
        if group == "control":
            truth.append({"case_id": case_id, "brand": row["brand"], "reference": row["reference"],
                          "source_url": row["listing_url"], "reviewed": row.get("reviewed", "")})
    output.mkdir(parents=True, exist_ok=True)
    with (output / "cases.json").open("x", encoding="utf-8") as file:
        json.dump(list(cases.values()), file, indent=2)
    write_rows(output / "control_labels.csv", truth, TRUTH_FIELDS)
    write_rows(output / "source_evidence.csv", [], EVIDENCE_FIELDS)
    print(f"Prepared {len(cases) - len(truth)} gaps and {len(truth)} controls.")


def vision_client():
    import google.auth
    from google.auth.transport.requests import AuthorizedSession

    credentials, _ = google.auth.default(scopes=[SCOPE])
    return AuthorizedSession(credentials)


def commons_image_paths():
    paths = {}
    for manifest in COMMONS_MANIFESTS:
        if manifest.is_file():
            for row in read_rows(manifest, ("image_url", "file")):
                path = Path(row["file"])
                if path.is_file():
                    paths.setdefault(image_url_key(row["image_url"]), path)
    return paths


def vision_image(image_url, path):
    if path is None:
        return {"source": {"imageUri": image_url}}
    with Image.open(path) as original, io.BytesIO() as buffer:
        image = ImageOps.exif_transpose(original).convert("RGB")
        image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        image.save(buffer, format="JPEG", quality=92)
        return {"content": base64.b64encode(buffer.getvalue()).decode("ascii")}


def web_detection(session, image):
    body = {"requests": [{"image": image,
                          "features": [{"type": "WEB_DETECTION", "maxResults": 15}]}]}
    response = session.post(VISION_URL, json=body, timeout=25)
    if not response.ok:
        # Avoid printing credential or project details from the provider body.
        status = response.json().get("error", {}).get("status", "HTTP error")
        raise RuntimeError(f"Vision HTTP {response.status_code} ({status})")
    result = response.json()["responses"][0]
    if "error" in result:
        raise VisionImageError(result["error"].get("code", "unknown"))
    return result.get("webDetection", {})


def detect_with_retry(session, image):
    for delay in (1, 2, None):
        try:
            return web_detection(session, image)
        except VisionImageError as error:
            if error.code != 14 or delay is None:
                raise
            time.sleep(delay)


def run(output, providers, limit):
    cases = json.loads((output / "cases.json").read_text(encoding="utf-8"))
    key = os.getenv("WATCHID_API_KEY", "").strip()
    if "watchid" in providers and not key:
        raise RuntimeError("WATCHID_API_KEY is missing")
    session = vision_client() if "vision" in providers else None
    local_images = commons_image_paths() if session is not None else {}
    total_failures = 0
    for provider in providers:
        completed = 0
        failures = 0
        destination = output / provider
        destination.mkdir(exist_ok=True)
        for case in cases:
            path = destination / f"{case['case_id']}.json"
            if path.exists():
                continue
            if limit is not None and completed + failures >= limit:
                break
            url = case["image_url"]
            if provider == "watchid":
                response = scan(url, key)
            else:
                try:
                    image = vision_image(url, local_images.get(url))
                except OSError:
                    image = vision_image(url, None)
                try:
                    response = detect_with_retry(session, image)
                except VisionImageError as error:
                    failures += 1
                    print(f"vision: {case['case_id']} skipped ({error})", flush=True)
                    continue
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(response, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(path)
            completed += 1
        print(f"{provider}: saved {completed} new responses.")
        if failures:
            print(f"{provider}: {failures} photos still need a response. Rerun to retry them.")
        total_failures += failures
    return total_failures


def label_key(row):
    return tuple((row.get(field) or "").strip().casefold() for field in ("brand", "reference"))


def evidence_label(vision, evidence):
    pages = {page["url"] for page in vision.get("pagesWithMatchingImages", [])
             if page.get("url") and page.get("fullMatchingImages")}
    matches = {label_key(row): row for row in evidence
               if row["page_url"] in pages and row["reviewed"] == "yes"
               and row["source_kind"] in {"manufacturer", "original_dealer"} and all(label_key(row))}
    return next(iter(matches.values())) if len(matches) == 1 else {}


def saved_response(output, provider, case_id):
    path = output / provider / f"{case_id}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def report(output):
    cases = json.loads((output / "cases.json").read_text(encoding="utf-8"))
    truth = {row["case_id"]: row for row in read_rows(output / "control_labels.csv", TRUTH_FIELDS)
             if row["reviewed"] == "yes" and all(label_key(row))}
    evidence = read_rows(output / "source_evidence.csv", EVIDENCE_FIELDS)
    metrics = {method: dict(correct=0, wrong=0, unresolved=0, untested=0)
               for method in ("watchid", "combined")}
    responses = dict.fromkeys(("watchid", "vision"), 0)
    rows = []
    for case in cases:
        case_id = case["case_id"]
        watch = saved_response(output, "watchid", case_id)
        vision = saved_response(output, "vision", case_id)
        completed = {provider: (output / provider / f"{case_id}.json").is_file()
                     for provider in responses}
        for provider, available in completed.items():
            responses[provider] += available
        candidates = watch.get("candidates", [])
        top = candidates[0] if candidates else {}
        source = evidence_label(vision, [row for row in evidence if row["case_id"] == case_id])
        combined = next((candidate for candidate in candidates
                         if source and label_key(candidate) == label_key(source)), {})
        for method, answer, tested in (("watchid", top, completed["watchid"]),
                                       ("combined", combined, all(completed.values()))):
            if case_id in truth:
                result = "unresolved" if tested else "untested"
                if tested and all(label_key(answer)):
                    result = "correct" if label_key(answer) == label_key(truth[case_id]) else "wrong"
                metrics[method][result] += 1
        rows.append({"case_id": case_id, "group": case["group"], "image_url": case["image_url"],
                     "watchid": {key: top.get(key) for key in ("brand", "model", "reference")},
                     "combined": {key: combined.get(key) for key in ("brand", "model", "reference")},
                     "source_url": source.get("page_url") if combined else None})
    summary = {"provider_responses": responses, "reviewed_controls": len(truth), "metrics": metrics,
               "accepted_gaps": sum(row["group"] == "gap" and row["source_url"] is not None for row in rows)}
    (output / "comparison.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2),
                                            encoding="utf-8")
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/manifests/reference_label_pilot"))
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("prepare")
    setup.add_argument("imports", type=Path)
    setup.add_argument("--controls", type=Path)
    live = commands.add_parser("run")
    live.add_argument("--provider", choices=("watchid", "vision"), action="append", required=True)
    live.add_argument("--limit", type=int)
    commands.add_parser("report")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.imports, args.out, args.controls)
    elif args.command == "run":
        if args.limit is not None and args.limit < 1:
            parser.error("--limit must be positive")
        if run(args.out, args.provider, args.limit):
            raise SystemExit(1)
    else:
        report(args.out)


if __name__ == "__main__":
    main()
