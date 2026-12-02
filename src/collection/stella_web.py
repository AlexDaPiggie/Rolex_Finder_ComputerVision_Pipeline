"""
Photos of Rolex Day-Date "Stella" (bright lacquer) dials by web image search, one query per dial colour. The shop
photos the other variants learn from have none. Every download is checked by eye afterwards (data/stella_web/keep.json).
Personal project: the photos belong to their owners; the source page is recorded.

    python -m src.collection.stella_web
"""
import csv
import hashlib
import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/stella_web"
HEADERS = {"User-Agent": "Mozilla/5.0 (RolexFinder hobby project)"}
COLOURS = ("purple", "lavender", "turquoise", "blue", "red", "oxblood", "green", "yellow", "orange", "coral", "pink",
           "salmon")
PER_QUERY = 10


def main():
    from ddgs import DDGS

    OUT.mkdir(parents=True, exist_ok=True)
    rows, seen = [], set()
    for colour in COLOURS:
        query = f"Rolex Day-Date Stella dial {colour} watch"
        try:
            with DDGS() as ddgs:
                results = list(ddgs.images(query, max_results=PER_QUERY * 2, type_image="photo"))
        except Exception as exc:
            print("search failed", colour, exc)
            time.sleep(5)
            continue
        kept = 0
        for result in results:
            if kept >= PER_QUERY:
                break
            try:
                response = requests.get(result["image"], headers=HEADERS, timeout=20)
                response.raise_for_status()
                img = Image.open(BytesIO(response.content)).convert("RGB")
            except Exception:
                continue
            digest = hashlib.md5(img.resize((32, 32)).tobytes()).hexdigest()
            if digest in seen or min(img.size) < 200:
                continue
            seen.add(digest)
            img.thumbnail((900, 900))
            name = f"s_{len(rows):03d}.jpg"
            img.save(OUT / name, quality=90)
            rows.append({"file": name, "colour_searched": colour, "page": result.get("url", ""),
                         "title": result.get("title", "")})
            kept += 1
        print(colour, kept, flush=True)
        time.sleep(2)
    with (OUT / "manifest.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["file", "colour_searched", "page", "title"])
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "photos in", OUT)


if __name__ == "__main__":
    main()
