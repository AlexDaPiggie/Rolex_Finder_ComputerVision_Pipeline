"""Photo quotas per brand, ranked by retailer listing count."""


def plan_quotas(listing_counts: dict[str, int], total_photos: int, min_per_reference: int = 3) -> dict[str, int]:
    """Give every listed brand the minimum, then share the rest in proportion to listing count."""
    active = {brand: count for brand, count in listing_counts.items() if count > 0}
    floor = min_per_reference * len(active)
    if floor > total_photos:
        raise ValueError("total_photos is too small for the per-brand minimum")
    order = sorted(active, key=lambda brand: (-active[brand], brand))
    spare = total_photos - floor
    weight = sum(active.values())
    return {brand: min_per_reference + spare * active[brand] // weight for brand in order}


def main():
    import argparse
    import csv
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts_csv", help="CSV with columns brand,listings")
    parser.add_argument("--total", type=int, default=40000)
    args = parser.parse_args()
    with open(args.counts_csv, newline="", encoding="utf-8") as handle:
        counts = {row["brand"]: int(row["listings"]) for row in csv.DictReader(handle)}
    print(json.dumps(plan_quotas(counts, args.total), indent=2))


if __name__ == "__main__":
    main()
