"""Listing-grouped index, development and held-out splits for the private retailer manifest."""
import argparse
import csv
import random
from pathlib import Path

MANIFEST_COLUMNS = ["brand", "model", "reference", "configuration", "local_path", "listing_url",
                    "retailer", "listing_id", "split"]


def _groups(rows):
    """Union rows that share a listing id or a perceptual hash."""
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, row in enumerate(rows):
        for key in (("listing", row["listing_id"]), ("hash", row.get("perceptual_hash") or None)):
            if key[1] is None:
                continue
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i
    groups = {}
    for i in range(len(rows)):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


def assign_splits(rows: list[dict], heldout_retailers: set[str], dev_fraction: float = 0.15,
                  seed: int = 0) -> list[dict]:
    if len(heldout_retailers) < 3:
        raise ValueError("The held-out split needs at least 3 retailers")
    rng = random.Random(seed)
    refs = {}
    for row in rows:
        refs.setdefault(row.get("brand", ""), set()).add(row["reference"])
    absent = {(brand, rng.choice(sorted(names))) for brand, names in sorted(refs.items()) if len(names) >= 3}
    out = [dict(row) for row in rows]
    for row in out:
        row["absent"] = int((row.get("brand", ""), row["reference"]) in absent)
    for members in sorted(_groups(out), key=lambda m: min(m)):
        retailers = {out[i]["retailer"] for i in members}
        has_absent = any(out[i]["absent"] for i in members)
        if retailers <= heldout_retailers:
            split = "heldout"  # a group touching any other retailer is never held out
        elif has_absent or rng.random() < dev_fraction:
            split = "development"
        else:
            split = "index"
        for i in members:
            out[i]["split"] = split
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="CSV: brand,model,reference,configuration,local_path,"
                        "listing_url,retailer,listing_id,perceptual_hash")
    parser.add_argument("output", type=Path)
    parser.add_argument("--heldout-retailers", nargs="+", required=True)
    parser.add_argument("--dev-fraction", type=float, default=0.15)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    with args.input.open(newline="", encoding="utf-8") as handle:
        rows = assign_splits(list(csv.DictReader(handle)), set(args.heldout_retailers), args.dev_fraction, args.seed)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, MANIFEST_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    counts = {}
    for row in rows:
        counts[row["split"]] = counts.get(row["split"], 0) + 1
    print(counts, "absent rows:", sum(row["absent"] for row in rows))


if __name__ == "__main__":
    main()
