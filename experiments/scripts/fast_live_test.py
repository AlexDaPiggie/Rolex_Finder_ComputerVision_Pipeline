"""
Test the deployed fast pipeline (deploy/modal_fast.py) from this machine.

    python experiments/scripts/fast_live_test.py e2e  URL            # same answers as computing locally?
    python experiments/scripts/fast_live_test.py cold URL --runs 8   # deploy with ROLEX_SCALEDOWN=2 first

URL is the app's base address, without /predict.
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.engines.fast.identify import Identifier  # noqa: E402

SAMPLE = ROOT / "assets/gallery/variants/submariner_black_date.jpg"


def post(url: str, path: Path) -> tuple[dict, float]:
    start = time.perf_counter()
    with path.open("rb") as handle:
        response = requests.post(f"{url}/predict", files={"file": (path.name, handle, "image/jpeg")}, timeout=180)
    response.raise_for_status()
    return response.json(), time.perf_counter() - start


def e2e(url: str, limit: int):
    extra = np.load(ROOT / "features_out/enc/extra.npz")
    identifier = Identifier(ROOT / "models/siglip_head.npz", ROOT / "assets/rolex_variants.json")
    local = {p.name: p for folder in ("data/realworld", "data/realworld_all", "data/commons", "data/landdweller_final")
             for p in (ROOT / folder).rglob("*") if p.is_file()}
    rows = [i for i, f in enumerate(extra["real_files"]) if Path(f).name in local]
    rows = rows[:: max(1, len(rows) // limit)][:limit]
    same_class = same_variant = same_watch = 0
    server_ms, wrong = [], []
    for n, i in enumerate(rows):
        name = Path(extra["real_files"][i]).name
        got, _ = post(url, local[name])
        embeddings = np.stack([extra["real_full"][i], extra["real_centre"][i]])
        want = identifier.identify(embeddings) if identifier.is_watch(embeddings[0]) else identifier.no_watch()
        watch_ok = (got["predicted_class"] == "No Watch Detected") == (want["predicted_class"] == "No Watch Detected")
        same_watch += watch_ok
        class_ok = got["predicted_class"] == want["predicted_class"]
        same_class += class_ok
        same_variant += got["variant_candidates"][0]["id"] == want["variant_candidates"][0]["id"]
        if not class_ok:
            wrong.append((name, got["predicted_class"], want["predicted_class"]))
        server_ms.append(got.get("timings_ms", {}).get("total"))
        if n % 25 == 0:
            print(f"{n}/{len(rows)}", flush=True)
    times = [t for t in server_ms if t]
    print(json.dumps({"photos": len(rows), "same_family": same_class, "same_top_variant": same_variant,
                      "same_watch_answer": same_watch, "server_ms_median": statistics.median(times),
                      "server_ms_p95": float(np.percentile(times, 95)), "different": wrong[:15]}, indent=2))


def cold(url: str, runs: int, wait: int):
    samples, last = [], None
    for n in range(runs):
        time.sleep(wait)  # longer than the test deployment's scaledown window
        _, seconds = post(url, SAMPLE)
        health = requests.get(f"{url}/health", timeout=180).json()
        is_cold = health["container"] != last
        last = health["container"]
        _, warm = post(url, SAMPLE)
        samples.append({"run": n, "seconds": round(seconds, 2), "cold": is_cold, "warm_seconds": round(warm, 2),
                        "startup_ms": health["startup_timings_ms"]})
        print(json.dumps(samples[-1]), flush=True)
    colds = [s["seconds"] for s in samples if s["cold"]]
    print(json.dumps({"cold_runs": len(colds), "cold_median_s": statistics.median(colds) if colds else None,
                      "cold_min_s": min(colds, default=None), "cold_max_s": max(colds, default=None),
                      "warm_median_s": statistics.median(s["warm_seconds"] for s in samples)}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["e2e", "cold"])
    parser.add_argument("url")
    parser.add_argument("--runs", type=int, default=8)
    parser.add_argument("--wait", type=int, default=45)
    parser.add_argument("--limit", type=int, default=150)
    args = parser.parse_args()
    url = args.url.rstrip("/")
    e2e(url, args.limit) if args.mode == "e2e" else cold(url, args.runs, args.wait)


if __name__ == "__main__":
    main()
