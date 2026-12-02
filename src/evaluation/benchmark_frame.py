"""Freeze and check an active-listing benchmark frame without fetching images.

Input CSV has one row per candidate listing/image case. Required identity fields are
``case_id``, ``retailer``, ``listing_id``, ``group_id`` and ``cohort``. ``group_id``
must be a connected-component key across listing, watch-instance, checksum, shared
photo, near-copy and known capture/session relationships. See ``--help`` for CLI use.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

SPLIT_FIELD = "benchmark_split"
OUTPUT_FIELDS = (SPLIT_FIELD, "draw_tier", "selection_rank", "primary_case", "representative_case",
                 "retailer_roles")
REQUIRED_FIELDS = ("case_id", "retailer", "listing_id", "group_id", "cohort")
COHORTS = {"active_listing", "absent_model", "no_watch"}
SPLITS = {"gallery", "calibration", "final_test", "frame_only"}
DEFAULT_SEED = 20261129
DEFAULT_REQUIRED_RETAILERS = ("SwissWatchExpo", "Jomashop", "Macy's")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _stable_rank(seed: int, retailer: str, listing_id: str, variant_id: str, group_id: str) -> str:
    parts = (str(seed), retailer, listing_id, variant_id, group_id)
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def _truthy(value: str | None) -> bool:
    return str(value or "").strip().casefold() in {"1", "true", "yes", "y"}


def _scorable(row: dict[str, str]) -> bool:
    explicit = row.get("scorable", "").strip()
    if explicit and not _truthy(explicit):
        return False
    image = row.get("image_status", "").strip().casefold()
    label = row.get("label_status", "").strip().casefold()
    image_ok = image in {"available", "accessible", "downloaded", "present", "verified"}
    label_ok = label in {"verified", "adjudicated", "confirmed"}
    if row["cohort"] == "no_watch":
        # A negative is usable only when both the image and its no-watch truth
        # have been reviewed. Keep legacy/unverified negatives visible in-frame.
        watch_present = row.get("watch_present", "").strip().casefold()
        return image_ok and label_ok and watch_present in {"0", "false", "no"}
    if explicit:
        return _truthy(explicit)
    return image_ok and label_ok


def _model_key(row: dict[str, str]) -> tuple[str, str] | None:
    brand = re.sub(r"\s+", " ", row.get("brand", "").strip()).casefold()
    model = re.sub(r"\s+", " ", row.get("model", "").strip()).casefold()
    return (brand, model) if brand and model else None


def _read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = list(reader.fieldnames or [])
        missing = set(REQUIRED_FIELDS) - set(fields)
        if missing:
            raise ValueError(f"Input is missing required columns: {', '.join(sorted(missing))}")
        rows = list(reader)
    seen: set[str] = set()
    for line, row in enumerate(rows, start=2):
        for field in REQUIRED_FIELDS:
            if not row.get(field, "").strip():
                raise ValueError(f"Row {line} has an empty {field}")
        if row["case_id"] in seen:
            raise ValueError(f"Duplicate case_id: {row['case_id']}")
        seen.add(row["case_id"])
        if row["cohort"] not in COHORTS:
            raise ValueError(f"Unknown cohort {row['cohort']!r} at row {line}")
        if row["cohort"] == "no_watch":
            if row.get("watch_present", "").strip().casefold() not in {"0", "false", "no"}:
                raise ValueError(f"No-watch case must have verified watch_present=false at row {line}")
            if any(row.get(field, "").strip() for field in ("brand", "model", "reference")):
                raise ValueError(f"No-watch case cannot carry watch labels at row {line}")
    return rows, fields


def _group_records(rows: list[dict[str, str]], seed: int):
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        groups[row["group_id"]].append(row)
    records = []
    for group_id, members in groups.items():
        cohorts = {row["cohort"] for row in members}
        if len(cohorts) != 1:
            raise ValueError(f"Connected group {group_id!r} has multiple cohorts: {sorted(cohorts)}")
        cohort = next(iter(cohorts))
        retailers = sorted({row["retailer"] for row in members})
        ranked_members = sorted(
            ((_stable_rank(seed, row["retailer"], row["listing_id"], row.get("variant_id", ""), group_id), row)
             for row in members), key=lambda item: (item[0], item[1]["case_id"]))
        scorable_members = [item for item in ranked_members if _scorable(item[1])]
        # Prefer a scorable member so the chosen query has usable truth/assets.
        representative = (scorable_members or ranked_members)[0][1]
        retailer_ranks = {}
        for retailer in retailers:
            retailer_ranks[retailer] = min(
                _stable_rank(seed, row["retailer"], row["listing_id"], row.get("variant_id", ""), group_id)
                for row in members if row["retailer"] == retailer)
        records.append({
            "group_id": group_id,
            "members": members,
            "cohort": cohort,
            "retailers": retailers,
            "retailer_ranks": retailer_ranks,
            "rank": min(retailer_ranks.values()),
            "primary_case": representative["case_id"],
            "scorable": any(_scorable(row) for row in members),
            "model_keys": {_model_key(row) for row in members} - {None},
        })
    return records


def _choose_final(records, target: int, target_scorable: int):
    ordered = sorted(records, key=lambda record: (record["rank"], record["group_id"]))
    primary = ordered[:target]
    selected = list(primary)
    scorable = sum(record["scorable"] for record in primary)
    reserve = []
    for record in ordered[target:]:
        if scorable >= target_scorable:
            break
        reserve.append(record)
        selected.append(record)
        scorable += record["scorable"]
    return primary, reserve, selected


def plan_frame(input_path: Path, output_path: Path, report_path: Path, *, seed: int = DEFAULT_SEED,
               active_target: int = 100, absent_target: int = 50, no_watch_target: int = 50,
               calibration_fraction: float = 0.2,
               required_retailers: tuple[str, ...] | list[str] | None = None) -> dict:
    """Write a deterministic split CSV and an auditable readiness report."""
    if min(active_target, absent_target, no_watch_target) < 1:
        raise ValueError("All target group sizes must be positive")
    if not 0 < calibration_fraction < 1:
        raise ValueError("calibration_fraction must be between 0 and 1")
    rows, fields = _read_csv(input_path)
    groups = _group_records(rows, seed)
    by_cohort: dict[str, list[dict]] = defaultdict(list)
    for record in groups:
        by_cohort[record["cohort"]].append(record)

    required_retailers = tuple(required_retailers if required_retailers is not None
                               else DEFAULT_REQUIRED_RETAILERS)
    if not required_retailers or any(not isinstance(item, str) or not item.strip() for item in required_retailers):
        raise ValueError("required_retailers must contain at least one retailer name")
    if len(set(required_retailers)) != len(required_retailers):
        raise ValueError("required_retailers must not contain duplicates")
    group_roles: dict[str, dict[str, dict]] = defaultdict(dict)
    assignment: dict[str, tuple[str, str]] = {}
    records_by_group = {record["group_id"]: record for record in groups}
    stats = {"retailers": {}, "cohorts": {}}

    # Main active-listing draw: fixed 100-group primary frame per retailer, then
    # deterministic reserve extension only until 100 scorable final groups.
    retailers = sorted(set(required_retailers) | {retailer for record in by_cohort["active_listing"]
                                                   for retailer in record["retailers"]})
    for retailer in retailers:
        candidates = [dict(record, rank=record["retailer_ranks"][retailer])
                      for record in by_cohort["active_listing"] if retailer in record["retailers"]]
        primary, reserve, selected = _choose_final(candidates, active_target, active_target)
        selected_ids = {record["group_id"] for record in selected}
        rank_by_group = {record["group_id"]: record["rank"] for record in candidates}
        for record in primary:
            group_roles[record["group_id"]][retailer] = {
                "draw_tier": "primary_draw", "selection_rank": rank_by_group[record["group_id"]],
                "intended_split": "final_test"}
        for record in reserve:
            group_roles[record["group_id"]][retailer] = {
                "draw_tier": "reserve_extension", "selection_rank": rank_by_group[record["group_id"]],
                "intended_split": "final_test"}
        remaining = [record for record in candidates if record["group_id"] not in selected_ids]
        # Split remaining scorable groups deterministically; unscorable cases stay visible in
        # the frame and never become gallery/calibration images.
        remaining = sorted(remaining, key=lambda record: (record["rank"], record["group_id"]))
        scorable_remaining = [record for record in remaining if record["scorable"]]
        n_cal = int(round(len(scorable_remaining) * calibration_fraction))
        cal_ids = {record["group_id"] for record in scorable_remaining[:n_cal]}
        for record in remaining:
            tier, intended_split = (("calibration", "calibration") if record["group_id"] in cal_ids
                                    else ("gallery", "gallery") if record["scorable"]
                                    else ("not_scorable", "frame_only"))
            group_roles[record["group_id"]][retailer] = {
                "draw_tier": tier, "selection_rank": rank_by_group[record["group_id"]],
                "intended_split": intended_split}
        scorable_primary = sum(record["scorable"] for record in primary)
        scorable_reserve = sum(record["scorable"] for record in reserve)
        stats["retailers"][retailer] = {
            "frame_groups": len(candidates),
            "primary_draw_groups": len(primary),
            "primary_draw_scorable_groups": scorable_primary,
            "reserve_extension_groups": len(reserve),
            "reserve_extension_scorable_groups": scorable_reserve,
            "final_groups": len(selected),
            "final_scorable_groups": scorable_primary + scorable_reserve,
            "target_final_groups": active_target,
            "target_scorable_groups": active_target,
            "primary_draw_denominator": len(primary),
            "primary_unscorable_groups": sum(not record["scorable"] for record in primary),
            "reserve_added_to_reach_scorable_target": len(reserve),
            "ready": len(primary) >= active_target and scorable_primary + scorable_reserve >= active_target,
        }

    for cohort, target in (("absent_model", absent_target), ("no_watch", no_watch_target)):
        candidates = by_cohort[cohort]
        primary, reserve, selected = _choose_final(candidates, target, target)
        selected_ids = {record["group_id"] for record in selected}
        for record in primary:
            for retailer in record["retailers"]:
                group_roles[record["group_id"]][retailer] = {
                    "draw_tier": "primary_draw", "selection_rank": record["rank"],
                    "intended_split": "final_test"}
        for record in reserve:
            for retailer in record["retailers"]:
                group_roles[record["group_id"]][retailer] = {
                    "draw_tier": "reserve_extension", "selection_rank": record["rank"],
                    "intended_split": "final_test"}
        for record in candidates:
            if record["group_id"] not in selected_ids:
                if record["scorable"]:
                    for retailer in record["retailers"]:
                        group_roles[record["group_id"]][retailer] = {
                            "draw_tier": "calibration_negative", "selection_rank": record["rank"],
                            "intended_split": "calibration"}
                else:
                    for retailer in record["retailers"]:
                        group_roles[record["group_id"]][retailer] = {
                            "draw_tier": "not_scorable", "selection_rank": record["rank"],
                            "intended_split": "frame_only"}
        stats["cohorts"][cohort] = {
            "frame_groups": len(candidates), "primary_draw_groups": len(primary),
            "primary_draw_scorable_groups": sum(record["scorable"] for record in primary),
            "primary_draw_denominator": len(primary),
            "reserve_extension_groups": len(reserve),
            "reserve_extension_scorable_groups": sum(record["scorable"] for record in reserve),
            "final_groups": len(selected),
            "final_scorable_groups": sum(record["scorable"] for record in selected),
            "target_final_groups": target, "target_scorable_groups": target,
            "ready": len(primary) >= target and sum(record["scorable"] for record in selected) >= target,
        }

    # A connected component receives exactly one split. A final-test role wins
    # over calibration, then gallery; roles retain each retailer's draw outcome.
    for record in groups:
        roles = group_roles[record["group_id"]]
        splits = {role["intended_split"] for role in roles.values()}
        effective = ("final_test" if "final_test" in splits else
                     "calibration" if "calibration" in splits else
                     "gallery" if "gallery" in splits else "frame_only")
        tiers = {role["draw_tier"] for role in roles.values()}
        group_tier = next((tier for tier in ("primary_draw", "reserve_extension", "calibration",
                                              "calibration_negative", "gallery", "not_scorable")
                           if tier in tiers), "not_scorable")
        assignment[record["group_id"]] = (effective, group_tier)
        for role in roles.values():
            role["effective_split"] = effective
    for retailer in retailers:
        stats["retailers"][retailer]["assigned_final_groups"] = sum(
            assignment[record["group_id"]][0] == "final_test"
            for record in by_cohort["active_listing"] if retailer in record["retailers"])
    stats["pooled"] = {
        "active_frame_groups": len(by_cohort["active_listing"]),
        "active_primary_groups": sum(any(role.get("draw_tier") == "primary_draw"
                                          for role in group_roles[record["group_id"]].values())
                                      for record in by_cohort["active_listing"]),
        "active_reserve_groups": sum(any(role.get("draw_tier") == "reserve_extension"
                                          for role in group_roles[record["group_id"]].values())
                                      for record in by_cohort["active_listing"]),
        "active_final_groups": sum(assignment[record["group_id"]][0] == "final_test"
                                   for record in by_cohort["active_listing"]),
        "absent_model_frame_groups": len(by_cohort["absent_model"]),
        "no_watch_frame_groups": len(by_cohort["no_watch"]),
        "counting_unit": "unique connected group_id",
    }

    # Verify known absent models do not leak into the gallery; missing labels remain a
    # readiness limitation rather than being silently treated as absent from the gallery.
    gallery_models = set().union(*(record["model_keys"] for record in groups
                                   if assignment[record["group_id"]][0] == "gallery"))
    absent_records = by_cohort["absent_model"]
    known_absent_models = set().union(*(record["model_keys"] for record in absent_records)) if absent_records else set()
    overlap = sorted(known_absent_models & gallery_models)
    unknown_absent = sum(not record["model_keys"] for record in absent_records)
    stats["absence_check"] = {
        "known_absent_models": len(known_absent_models),
        "absent_models_in_gallery": [list(key) for key in overlap],
        "rows_without_brand_or_model_evidence": unknown_absent,
        "cannot_establish_for_missing_evidence": unknown_absent > 0,
        "scope": "input frame groups assigned to gallery only",
        "external_gallery_checked": False,
        "caveat": "Does not inspect a runtime or external evaluation gallery; recheck against the exact frozen gallery before scoring.",
        "ready": not overlap and unknown_absent == 0,
    }

    # Preserve all source rows, including missing labels and inaccessible assets.
    extra_fields = [field for field in OUTPUT_FIELDS if field not in fields]
    output_fields = fields + extra_fields
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=output_fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            split, tier = assignment[row["group_id"]]
            record = records_by_group[row["group_id"]]
            out = dict(row)
            role = group_roles[record["group_id"]].get(row["retailer"], {})
            out.update({SPLIT_FIELD: split,
                        "draw_tier": role.get("draw_tier", tier),
                        "selection_rank": role.get("selection_rank", record["rank"]),
                        "primary_case": str(row["case_id"] == record["primary_case"]).lower(),
                        "representative_case": str(row["case_id"] == record["primary_case"]).lower(),
                        "retailer_roles": json.dumps(group_roles[record["group_id"]], sort_keys=True,
                                                     separators=(",", ":"))})
            writer.writerow(out)

    # Hash-connected leakage checks supplement explicit group IDs. Exact-checksum duplicates
    # with different group IDs are invalid; near hashes are flagged for manual review.
    source_hash_groups: dict[str, set[str]] = defaultdict(set)
    phash_groups: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        if row.get("sha256", "").strip():
            source_hash_groups[row["sha256"].strip().casefold()].add(row["group_id"])
        if row.get("perceptual_hash", "").strip():
            phash_groups[row["perceptual_hash"].strip().casefold()].add(row["group_id"])
    exact_conflicts = sorted(key for key, values in source_hash_groups.items() if len(values) > 1)
    phash_conflicts = sorted(key for key, values in phash_groups.items() if len(values) > 1)
    stats["hash_group_checks"] = {"exact_checksum_group_conflicts": exact_conflicts,
                                    "perceptual_hash_group_conflicts": phash_conflicts}

    report = {
        "protocol": "WF2 active-listing benchmark frame",
        "protocol_version": 1,
        "seed": seed,
        "input_path": str(input_path).replace("\\", "/"),
        "input_sha256": sha256_file(input_path),
        "output_path": str(output_path).replace("\\", "/"),
        "output_sha256": sha256_file(output_path),
        "row_count": len(rows),
        "connected_group_count": len(groups),
        "missing_or_inaccessible_rows_retained": sum(
            not _scorable(row) for row in rows
        ),
        "rules": {"required_retailers": list(required_retailers),
                  "active_primary_groups_per_retailer": active_target,
                  "active_scorable_reserve_target": active_target,
                  "absent_model_final_groups": absent_target,
                  "no_watch_final_groups": no_watch_target,
                  "calibration_fraction_of_remaining_scorable_active_groups": calibration_fraction,
                  "grouping_key": "group_id; connected listing/watch/checksum/shared-photo/near-copy/capture component",
                  "cross_retailer_connected_groups": "allowed and assigned to one split; counted once pooled and in each represented retailer's local frame denominator",
                  "no_watch_scorability": "requires accessible image, verified/adjudicated label_status, and watch_present=false",
                  "unscorable_negative_assignment": "frame_only; excluded from calibration",
                  "final_test_is_excluded_from_gallery_and_calibration": True},
        "counts": stats,
        "ready": all(stats["retailers"].get(name, {}).get("ready", False) for name in required_retailers)
            and stats["cohorts"]["absent_model"]["ready"]
            and stats["cohorts"]["no_watch"]["ready"]
            and stats["absence_check"]["ready"]
            and not exact_conflicts and not phash_conflicts,
        "readiness_notes": [
            "A frame can be frozen while readiness is false; unresolved and inaccessible rows remain in the frame denominator.",
            "A missing brand/model on an absent-model case cannot establish gallery absence.",
            "The absent-model overlap check covers only this frame's gallery rows; check against the exact runtime evaluation gallery before scoring.",
            "Cross-retailer connected groups remain whole; pooled independent-group counts deduplicate them by group_id.",
            "Perceptual-hash conflicts require manual copy review and connected-group correction.",
        ],
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def validate_frame(manifest_path: Path, report_path: Path | None = None) -> dict:
    """Check frozen hashes, split isolation, and absence from gallery."""
    rows, _ = _read_csv(manifest_path)
    required = {SPLIT_FIELD, "draw_tier", "selection_rank", "primary_case", "representative_case", "retailer_roles"}
    with manifest_path.open(encoding="utf-8-sig", newline="") as stream:
        fields = set(csv.DictReader(stream).fieldnames or [])
    if not required <= fields:
        raise ValueError(f"Frozen frame is missing columns: {', '.join(sorted(required - fields))}")
    frozen = None
    manifest_hash = sha256_file(manifest_path)
    if report_path:
        frozen = json.loads(report_path.read_text(encoding="utf-8"))
        if frozen.get("output_sha256") != manifest_hash:
            raise ValueError("Frozen manifest hash does not match the plan report")
    for row in rows:
        if row[SPLIT_FIELD] not in SPLITS:
            raise ValueError(f"Invalid benchmark_split for {row['case_id']}: {row[SPLIT_FIELD]}")
        if row["cohort"] == "no_watch" and (
                row.get("watch_present", "").strip().casefold() not in {"0", "false", "no"}
                or any(row.get(field, "").strip() for field in ("brand", "model", "reference"))):
            raise ValueError(f"Invalid no-watch truth for {row['case_id']}")
    split_by_group: dict[str, str] = {}
    cohort_by_group: dict[str, str] = {}
    roles_by_group: dict[str, str] = {}
    representatives_by_group: Counter = Counter()
    file_by_sha: dict[str, tuple[str, str]] = {}
    group_by_phash: dict[str, tuple[str, str]] = {}
    for row in rows:
        group, split = row["group_id"], row[SPLIT_FIELD]
        if group in split_by_group and split_by_group[group] != split:
            raise ValueError(f"Group leakage: {group} appears in {split_by_group[group]} and {split}")
        split_by_group[group] = split
        if group in cohort_by_group and cohort_by_group[group] != row["cohort"]:
            raise ValueError(f"Group {group} crosses benchmark cohorts")
        cohort_by_group[group] = row["cohort"]
        role_json = row.get("retailer_roles", "").strip()
        if role_json:
            try:
                role_map = json.loads(role_json)
            except json.JSONDecodeError as error:
                raise ValueError(f"Invalid retailer_roles JSON for {row['case_id']}") from error
            canonical = json.dumps(role_map, sort_keys=True, separators=(",", ":"))
            if roles_by_group.setdefault(group, canonical) != canonical:
                raise ValueError(f"Connected group {group} has inconsistent retailer roles")
        if _truthy(row.get("representative_case", "")):
            representatives_by_group[group] += 1
        checksum = row.get("sha256", "").strip().casefold()
        if checksum:
            prior = file_by_sha.setdefault(checksum, (group, split))
            if prior != (group, split):
                raise ValueError(f"Exact checksum appears in distinct group/split: {checksum}")
        phash = row.get("perceptual_hash", "").strip().casefold()
        if phash:
            prior = group_by_phash.setdefault(phash, (group, split))
            if prior[0] != group:
                raise ValueError(f"Exact perceptual hash appears in distinct groups: {phash}")
    if representatives_by_group and any(representatives_by_group[group] != 1 for group in split_by_group):
        raise ValueError("Each connected group must have exactly one representative_case")
    gallery_models = {_model_key(row) for row in rows if row[SPLIT_FIELD] == "gallery"}
    gallery_models.discard(None)
    absent_models = {_model_key(row) for row in rows if row["cohort"] == "absent_model"}
    absent_models.discard(None)
    overlap = sorted(absent_models & gallery_models)
    if overlap:
        raise ValueError(f"Absent-model cohort overlaps gallery models: {overlap}")
    for group, role_json in roles_by_group.items():
        role_map = json.loads(role_json)
        if any(role.get("effective_split") != split_by_group[group] for role in role_map.values()):
            raise ValueError(f"Connected group {group} retailer role split does not match its assignment")
    tiers = Counter(row["draw_tier"] for row in rows)
    out = {"manifest_sha256": manifest_hash, "rows": len(rows),
           "groups": len(split_by_group), "rows_by_split": dict(Counter(row[SPLIT_FIELD] for row in rows)),
           "rows_by_draw_tier": dict(tiers), "absent_model_gallery_overlap": [],
           "absence_check_scope": "manifest gallery rows only; external/runtime gallery not checked",
           "valid": True}
    if frozen is not None:
        out["plan_report_hash_verified"] = True
        out["plan_ready"] = bool(frozen.get("ready"))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="make a deterministic frame/split and readiness report")
    plan.add_argument("manifest", type=Path)
    plan.add_argument("output", type=Path)
    plan.add_argument("report", type=Path)
    plan.add_argument("--seed", type=int, default=DEFAULT_SEED)
    plan.add_argument("--active-target", type=int, default=100)
    plan.add_argument("--absent-target", type=int, default=50)
    plan.add_argument("--no-watch-target", type=int, default=50)
    plan.add_argument("--calibration-fraction", type=float, default=0.2)
    plan.add_argument("--required-retailer", action="append", dest="required_retailers",
                      help="required retailer name; repeat to override the three-retailer default")
    check = commands.add_parser("check", help="validate split isolation and frozen hashes")
    check.add_argument("manifest", type=Path)
    check.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.command == "plan":
        result = plan_frame(args.manifest, args.output, args.report, seed=args.seed,
                            active_target=args.active_target, absent_target=args.absent_target,
                            no_watch_target=args.no_watch_target,
                            calibration_fraction=args.calibration_fraction,
                            required_retailers=args.required_retailers)
    else:
        result = validate_frame(args.manifest, args.report)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
