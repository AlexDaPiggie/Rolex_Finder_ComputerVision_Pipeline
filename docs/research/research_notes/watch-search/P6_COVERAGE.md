# Watch Finder P6 coverage report

This is a shareable aggregate report. Private image files, listing URLs, and row-level review evidence remain under `data/swe_milestone6/` and are not part of the P5 release package.

## Audited catalog checkpoint

Catalog `p6-v1` contains **10,051 accepted photos** against the P6 target of **100,000** (shortfall: **89,949**). The source audit found 4,851 listings, 2,358 exact brand/reference pairs, and 13 brands. It carries forward the P4 snapshot without changing any P4 row. The fresh sample's two visually usable Breitling photos are held because their source Model Number values omit the full reference suffix; they are not accepted into this catalog. Counts below are from the reproducible v1 audit.

| Brand | Photos | Listings | Exact references |
| --- | ---: | ---: | ---: |
| Audemars Piguet | 798 | 321 | 192 |
| Breitling | 271 | 101 | 77 |
| Cartier | 1,276 | 529 | 302 |
| Hublot | 15 | 4 | 4 |
| IWC | 926 | 389 | 239 |
| Jaeger LeCoultre | 970 | 409 | 146 |
| Omega | 1,216 | 539 | 301 |
| Panerai | 879 | 459 | 247 |
| Patek Philippe | 938 | 357 | 207 |
| Rolex | 1,044 | 1,031 | 264 |
| Tag Heuer | 935 | 405 | 230 |
| Tudor | 281 | 98 | 49 |
| Vacheron Constantin | 502 | 209 | 100 |

The full-resolution private photo files occupy 2,643,900,446 bytes (about 2.64 GB). The catalog preserves exact source reference strings and stable brand/reference keys. Configuration keys are blank because no separate configuration evidence was audited. Reuse status remains row-specific: 1,130 user-confirmed private reuse, 68 historically unconfirmed, and 8,853 under SwissWatchExpo's personal, noncommercial terms. These images are private research assets and are not cleared for the public demo.

## P6 source-validation pilots (not in p6-v1)

The source pilots completed November 29, 2026 remain in separate manifests. They do not change the 10,051-photo coverage totals or the frozen search benchmark.

| Route | Processed leads | Full-reference rate | Manual candidates | Accepted photos | Net-new references | Accepted photos per lead | Review time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SwissWatchExpo active catalog | 165 | 63/165 (38.2%) | 203 | 135 | 16 | 0.818 | 170 sec |
| SwissWatchExpo sold archive | 180 | 87/180 (48.3%) | 552 | 316 | 37 | 1.756 | 237 sec |

The active sample was stratified across 11 brands and catalog depth. The archive sample covered pages 1105, 1200 and 1272; all 180 archive stock IDs were new against P6 and the active pilot, and all matched their product pages. The archive's 1,273 pages × 60 cards is a 76,380 card-appearance upper bound, not an audited unique inventory count. Its stronger rate implies 8,516 additional leads (about 142 pages) for 25,000, and 51,237 (about 854 pages) for 100,000. These are conditional projections from three pages, not achieved counts. Human review took 0.84 sec per active-catalog candidate and 0.43 sec per archive candidate; at the archive rate the projections imply 3.1 and 18.7 contact-sheet review hours, excluding discovery, verification, downloading, duplicate adjudication, and rework.

The high-threshold image screen was not reliable enough to reject automatically: in the stratified active sample, it had 12/12 precision but 12/34 recall. Across the full active manual audit it found only 12/135 acceptances. In the archive it found 37/316 acceptances (11.7% recall) and had 37/40 precision. Full review decisions and screen comparisons are saved under `data/swe_milestone6/swe_pilot_review/` and `swe_archive_pilot/review/`. See [source and feasibility report](P6_SOURCES_AND_FEASIBILITY.md).

Across both routes, the standalone pilots have 451 accepted photos and 53 unique net-new brand/reference pairs versus P6-v1. Cross-route checks found no exact SHA-256 matches and no pHash<=4 pairs; the three reference pairs shared between routes were already in P6. `data/swe_milestone6/pilot_cross_route_dedup.json` records this check.

The corrected P4 yield is 8,853 additions across 7,604 unique processed leads, or 1.164 accepted photos per processed listing. The three queues held 9,068 distinct stock IDs; 1,464 were queued but unprocessed. This replaces the old 6.93 rate, which used only the 1,278-lead initial queue as the denominator. Reconciliation: `data/swe_milestone6/p4_yield_reconciliation.json`.

## Supply sample

A fresh two-page sample across six non-Rolex brands found two new listing leads, both Breitling. Their source pages linked 15 photos to two exact stock numbers but only supplied shortened Model Number values. Manual review found two usable photos and excluded 13 redundant angles or paperwork images. All 15 remain out of the accepted catalog because the references lack suffixes seen on full Breitling labels. Thus the sample yield was 0/15 accepted photo links and 0/2 accepted listings. See [P6 source and feasibility notes](P6_SOURCES_AND_FEASIBILITY.md) for the source review, current reuse terms, and planning estimates.

## Independent benchmark

The `p6-independent-holdout-v2` split was frozen before scoring in `data/swe_milestone6/holdout/p6_frozen_holdout.json`. It contains 952 listing-grouped queries: 927 known references and 25 absent references. No listing overlaps P3's historical query set; all 165 P3 query listings are excluded from both the new test and gallery. The audit found zero query-to-query near-copy pairs at the project's pHash threshold and verified that absent labels are outside the gallery.

Both methods used the same 7,776-photo, 3,734-listing, 2,310-reference gallery from catalog `p6-v1`, encoded with `clip-vit-base-patch16`. The P4 setting averages full and center-cropped views; it raised exact top-1 by 51 queries and exact top-5 by 15 queries on this new split. Neither setting rejected an absent reference at threshold 0.84. The project has no agreed P6 accuracy passing score, so these are measured results, not a pass/fail claim.

| Measure | Max pair score | Average full and center views |
| --- | ---: | ---: |
| Exact top-1 | 514/927 (55.4%) | 565/927 (61.0%) |
| Exact top-5 | 735/927 (79.3%) | 750/927 (80.9%) |
| Absent references rejected | 0/25 (0%) | 0/25 (0%) |
| Median query time | 363 ms | 360 ms |
| Median ranking time | 35.18 ms | 1.66 ms |
| Gallery vectors | 31,850,496 bytes | 15,925,248 bytes |
| Saved index | 30,672,645 bytes | 15,703,614 bytes |

| Brand | Known queries | Absent | Max pair top-1 | Max pair top-5 | Averaged top-1 | Averaged top-5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Audemars Piguet | 67 | 3 | 32/67 (47.8%) | 54/67 (80.6%) | 37/67 (55.2%) | 54/67 (80.6%) |
| Breitling | 17 | 0 | 14/17 (82.4%) | 15/17 (88.2%) | 15/17 (88.2%) | 16/17 (94.1%) |
| Cartier | 113 | 4 | 51/113 (45.1%) | 82/113 (72.6%) | 62/113 (54.9%) | 85/113 (75.2%) |
| Hublot | 0 | 0 | — | — | — | — |
| IWC | 87 | 3 | 54/87 (62.1%) | 77/87 (88.5%) | 60/87 (69.0%) | 79/87 (90.8%) |
| Jaeger LeCoultre | 78 | 1 | 41/78 (52.6%) | 57/78 (73.1%) | 44/78 (56.4%) | 57/78 (73.1%) |
| Omega | 108 | 2 | 63/108 (58.3%) | 91/108 (84.3%) | 73/108 (67.6%) | 89/108 (82.4%) |
| Panerai | 106 | 3 | 40/106 (37.7%) | 73/106 (68.9%) | 46/106 (43.4%) | 73/106 (68.9%) |
| Patek Philippe | 92 | 3 | 64/92 (69.6%) | 79/92 (85.9%) | 64/92 (69.6%) | 80/92 (87.0%) |
| Rolex | 104 | 2 | 47/104 (45.2%) | 73/104 (70.2%) | 48/104 (46.2%) | 77/104 (74.0%) |
| Tag Heuer | 92 | 3 | 67/92 (72.8%) | 80/92 (87.0%) | 71/92 (77.2%) | 84/92 (91.3%) |
| Tudor | 16 | 1 | 10/16 (62.5%) | 15/16 (93.8%) | 13/16 (81.3%) | 16/16 (100%) |
| Vacheron Constantin | 47 | 0 | 31/47 (66.0%) | 39/47 (83.0%) | 32/47 (68.1%) | 40/47 (85.1%) |

Query-time figures are medians from the local CPU run. Search times and index sizes describe this gallery and machine only. This test is fresh at the listing and query level, but the available photos all come from SwissWatchExpo's standardized studio process. Photographer identities, wrist shots, screenshots, and varied capture conditions are not available here. It does not show how performance transfers to those photos or to other sellers. Full checks and per-query results are in `data/swe_milestone6/holdout/p6_benchmark_audit.json` and the paired JSON/index files.

## Reproduction

```powershell
python data/swe_milestone6/build_catalog.py
python data/swe_milestone6/audit_catalog.py data/swe_milestone6/catalog_p6_v1.csv data/swe_milestone6/p6_v1_coverage.json
python data/swe_milestone6/freeze_p6_holdout.py
$root = 'data/swe_milestone6/holdout'
$manifest = 'data/swe_milestone6/catalog_p6_v1.csv'
$cache = 'data/swe_milestone3/clip-vit-base-patch16-full-and-center'
python -m src.training.evaluate_swe_search $manifest "$root/p6_original.json" --cache $cache --frozen-report "$root/p6_frozen_holdout.json" --frozen-manifest $manifest
python -m src.training.evaluate_swe_search $manifest "$root/p6_averaged.json" --pool-views --cache $cache --frozen-report "$root/p6_frozen_holdout.json" --frozen-manifest $manifest
python data/swe_milestone6/audit_p6_benchmark.py
python data/swe_milestone6/trace_source_photo.py
```
