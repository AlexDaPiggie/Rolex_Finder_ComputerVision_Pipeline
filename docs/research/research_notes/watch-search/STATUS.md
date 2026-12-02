# Watch Finder project status

## Watch Finder brief review

**November 29, 2026 — Brief approved.** The user approved the retailer set and scorecard with one change. Multi-brand search returns a single high-precision candidate or no match. The [approved brief](../../docs/SPEC.md) records the revised result policy. The old 25,000- and 100,000-photo targets below are historical planning assumptions.

Reviewed on `main` at `a627094` with existing workspace changes. The saved `p6-v1` audit records 10,051 photos, 4,851 listings, 2,358 exact references, and 13 brands. The saved averaged-view holdout ranked 565 of 927 known references first and 750 within five, and rejected 0 of 25 absent references. All holdout photos came from SwissWatchExpo. [Coverage and benchmark](P6_COVERAGE.md) · [Source pilots](P6_SOURCES_AND_FEASIBILITY.md) · [Separate demo index](P5_DEMO_INDEX.json)

**WF1 — Complete, November 29, 2026.** Verified listing examples and documented source decisions, backup retailers, and the CPU benchmark protocol. Checked the scorecard against the approved brief and saved P6 audit. [Protocol and evidence](WF1_PROTOCOL.md)

**WF2 — Live source pilot downloaded.** On November 29, 2026, the user directed collection from accessible shop pages. Saved 80 byte-distinct image files with matching manifest checksums and valid image formats. SwissWatchExpo contributed 71 files from 10 listings, Jomashop five files from one listing, Macy’s one file from one listing, and Seiko three files from official product pages. Rendered pages provided the Jomashop and Macy’s product data. Raw images include thumbnails, alternate views, and paperwork. Review labels and image suitability before inclusion in the evaluation catalog. WF3 and WF4 depend on the new data and benchmark. [Live intake](../../data/retailer-intake/live-2026-11-29/) · [Collection commands](RETAILER_COLLECTION.md)

**Retailer extraction.** Added a Jomashop and Macy’s product manifest CLI for saved HTML, flat exports and explicit product-page retrieval. The collection test suite passed (50 tests). A separate offline CLI check kept two variants and their images distinct. The existing SwissWatchExpo CLI produced 57 image links from eight saved pages. Jomashop and Macy’s required a rendered-page fallback in the live pilot. [Collection commands](RETAILER_COLLECTION.md)

**WF2 discovery and baseline.** Saved discovery captures with 419 image-linked Jomashop product URLs, 320 distinct Macy’s listing IDs in raw links, and 660 SwissWatchExpo listing leads. These are unresolved leads. Saved product replays cover 12 Jomashop and 12 Macy’s leads, with a full-page Macy’s capture recovering style and availability fields missed by the short render. Reproduced the historical SwissWatchExpo CPU baseline on the frozen 952-query set. Exact top-1 was 565/927, top-5 was 750/927, and unknown rejections were 0/25. Median query time was 627 ms. Next, establish active listing status, verify images and labels, and freeze the independent retailer groups. [WF2 evidence](../../data/retailer-intake/wf2-frame-2026-11-29/) · [Baseline rerun](../../data/retailer-intake/wf2-frame-2026-11-29/p6-averaged-reproduction.json)

**WF2 development checks.** Visually reviewed 12 Jomashop and 12 Macy’s product images and verified their checksums. The sample has 18 named models and 17 source-listed references or style codes. The historical CPU gallery had zero correct brands in the top five on these 24 development queries. The no-watch collection has 78 reviewed images in 67 independent groups, with 50 reserved for the final test. The preliminary 1,399-link frame still needs retailer group and absent-model evidence before release scoring. [Development cases](../../data/retailer-intake/wf2-frame-2026-11-29/reviewed-multi-retailer-development-v1.csv) · [Rankings](../../data/retailer-intake/wf2-frame-2026-11-29/development-cross-retailer-p6-v1.json) · [Negative split](../../data/retailer-intake/wf2-frame-2026-11-29/no-watch-intake/openverse-followup-v2/group-split-v1.json)

**WF2 detection experiment.** On development groups, Grounding DINO detected 9/17 no-watch photos as watches. A separate CPU CLIP semantic check accepted 23/24 watches and rejected 16/17 no-watch photos. The final groups were not scored. SwissWatchExpo supplied 103 active product links from 120 pages; 102 have reviewed model names. Of the 103, 74 stock IDs overlap the historical catalog and need gallery removal if held out. [Detector evidence](../../data/retailer-intake/wf2-frame-2026-11-29/no-watch-intake/openverse-followup-v2/detector-development-v1.json) · [Semantic check](../../data/retailer-intake/wf2-frame-2026-11-29/clip-semantic-gate-development-v1.json) · [SwissWatchExpo labels](../../data/retailer-intake/wf2-frame-2026-11-29/swe-primary-model-labels-v1.csv)

**WF2 gallery and intake.** A CPU pilot with 17 reviewed gallery additions raised brand top-one from 0 to 7 of 24 on the same development cases. Correct model top-one stayed at 0 of 18 with named model truth. SwissWatchExpo review found 89 usable primary watch images from 103 downloads, with 88 model-scorable. Fourteen listings need a replacement photo because the first image showed paperwork, a caseback or a small part. The first Jomashop and Macy’s review added 21 and 10 model-scorable candidates before duplicate grouping. [Expanded gallery score](../../data/retailer-intake/wf2-frame-2026-11-29/development-cross-retailer-expanded-v2.json) · [SwissWatchExpo image review](../../data/retailer-intake/wf2-frame-2026-11-29/swe-active-primary-batch-v1/reviewed-primary-v1.csv) · [Retailer review](../../data/retailer-intake/wf2-frame-2026-11-29/retailer-acquisition-prefix-40/image-wave-1/reviewed-frame-prefix-v1.csv)

**WF2 provisional benchmark readiness.** Replaced all 14 unsuitable SwissWatchExpo views and visually checked 150 box annotations across retailers. The latest split validates with 100/100 model-scorable SwissWatchExpo, 28/100 Jomashop, 27/100 Macy’s, 50/50 no-watch, and 50/50 provisional absent-model groups. Recheck absent models against the final runtime gallery and exclude same-stock and possible duplicate images from that gallery. The full plan remains unready and the final split has not been scored. [Readiness report](../../data/retailer-intake/wf2-frame-2026-11-29/provisional-audited-readiness-v4.json) · [Gallery exclusion candidates](../../data/retailer-intake/wf2-frame-2026-11-29/swe-p6-gallery-exclusion-candidates-v1.csv)

**WF3 — Implementation in progress.** The local API returns `status` plus zero or one `candidate`. The result panel handles that contract, distinguishes `no_watch` from `no_match`, omits unavailable reference labels, and shows only allowlisted demo photos with attribution. The separate WatchID response and legacy Rolex flow remain supported. Health now reports degraded search readiness when the release policy is missing or invalid. Added a frozen-run calibration command that binds scorer, index, frame and absent-label checks; reports per-retailer and per-brand ranking, label, catalog-coverage, detection and no-watch rates with 95% intervals; reports exact-reference coverage; and writes a runtime policy only when quality and source-rights gates pass. It enforces the 100 active-group, 50 absent-model and 50 no-watch minimums. Synthetic tests cover both a passing frozen run whose generated policy is accepted by the API and an undersized run that cannot produce a release policy. It rejects averaged-view runs because their scorer does not match the current API. Index creation is explicitly CPU-only, and benchmark outputs record CPU indexing and save time, index size, query throughput and process RSS snapshots. Built and reloaded the licensed demo index on CPU: five brands, 10 references, 12 photos and 24 vectors; the report checksum matches the saved index. Verification: 138 collection, identification and training tests passed before the latest scorecard additions; the latest focused API/benchmark/calibration run passed (24 tests); `npm run lint` and `npm run build` passed. The current WF2 frame v4 is still unready (only 28/100 Jomashop and 27/100 Macy's model-scorable final groups), and source use grants are not verified for all retailers, so no runtime policy was created. Grounding DINO is not cached in this workspace; its attempted Hugging Face fetch failed because network access was refused, so the real detector path still needs an offline-model or connected-environment smoke check. Full real-upload lifecycle and release scoring remain open.

## Historical project roadmap

| Milestone | State | Evidence needed |
| --- | --- | --- |
| P1. Prove the SwissWatchExpo reader | Complete for the public listing pilot | 30 browser checks, 17 matched listings, and 106 photo links across 14 exact references and six brands. |
| P2. Verify 100 photos and prepare a test set | Source review underway | Checked photos, exclusion counts and a measured route to 1,000. |
| P3. Reach 1,000 and measure search | Accepted November 28, 2026 | 1,046 source-reviewed photos. Exact reference ranked first for 60 of 140 known queries, and 0 of 25 absent references were rejected. The user confirmed reuse permission for these retailer photos. |
| P4. Reach 10,000 and improve search | Ready for review, November 28, 2026 | 10,051 audited photos across 13 brands and matched original versus averaged-view search reports on the frozen P3 queries. |
| P5. Ship a portfolio demo | Ready for review, November 28, 2026 | Cleared demo package, 10-reference index, live upload smoke checks, P4 case study, build and test evidence below. |
| P6. Scale to 100,000 photos | Incomplete; P6.1 complete and P6.2 ready for review, November 29, 2026 | P6-v1 remains at 10,051 audited photos, with 14,949 needed for 25,000. The P6.1 sample found 3,514 new stock IDs directly and estimated 52,978 full-reference listings across the archive. The estimate supports a path on paper, while the direct sample and one 120-lead yield batch do not justify bulk scaling. The larger v2 holdout benchmark is complete. |
| P7. Add price history | Optional, after stable reference IDs and a suitable price source | A traceable price chart that identifies asking or sold prices and dates. |

The photo target, distinct reference target and brand target are different counts. The earlier goal of 100,000 references across 500 brands remains a long-term coverage goal to revisit once there is evidence for sufficient source supply.

P6 started November 28, 2026 from `main` at `a6270949d2a72f920f23f0c592ff848e3444f262`, with the tracked and untracked workspace changes present at handoff preserved. P4 and P5 remain ready for review. The P4 final snapshot, reports, and evidence files remain unchanged. P6 will record its own versioned output under `data/swe_milestone6/`.

Latest project decision (November 28, 2026). The user directed P4 to prioritize brands other than Rolex and removed separate permission confirmation as a gate for new photos in the private hobby dataset. Record actual reuse status for each source. The user previously accepted P3 and confirmed private reuse for the existing SwissWatchExpo downloads. The [P4 plan](PLAN.md#p4-reach-10000-photos-and-compare-search) tracks acquisition, coverage, and the search comparison.

## P6 progress

**P6.1 result, November 29, 2026.** The sold archive page sample yielded 3,514 new stock IDs after deduplication against P6-v1 and both prior pilots. A timed 120-lead batch accepted 312 photos, or 2.60 per processed lead, with 27 reference holds. The sample-based inventory estimate exceeds the 12,840 leads required at the corrected P4 yield, while only 3,514 leads were directly enumerated. Decision is **no-go for bulk expansion** pending one more weighted batch and a fuller stock-ID count. See the [P6.1 report](../../data/swe_milestone6/p6_1/report.md), [saved evidence and reproduction files](../../data/swe_milestone6/p6_1/), and [alternative source screen](../../data/swe_milestone6/p6_1_sources.md). The [extended P6 plan](PLAN.md#p6-scale-the-audited-catalog-to-100000-photos) covers later catalog audits and unknown-watch evaluation.

**P6.2 corrected result, November 29, 2026.** The standalone batch accepts 567 photos from 200 processed leads (2.835 per lead) after rejecting the stock 63626 caseback. Three rebuilds produced the same accepted-manifest checksum; all 567 files and eight protected catalog/benchmark checksums pass offline. The earlier 32-photo cached replay remains comparison evidence. The fresh 40-listing timed batch accepted 129 photos (3.225 per all processed leads), with 3 full-reference holds and 1 listing conflict. Its assistant-led final visual pass covered 169 candidates; 37 possible near copies remain held. The measured sample projects 4,636 leads and 12.8 elapsed hours for the remaining 14,949-photo gap to 25,000; sample limits are in the report. [Corrected report](../../data/swe_milestone6/p6_2/report.md) · [Workload forecast](../../data/swe_milestone6/p6_2/workload_forecast.json) · [Base verification](../../data/swe_milestone6/p6_2/verification.json) · [Timed-batch verification](../../data/swe_milestone6/p6_2/timed_closeout/offline_verification.json).

**P6.2 ready for review.** The caseback is excluded, both standalone manifests verify offline, all eight protected checksums pass, and the workload forecast uses the fresh timed run. Possible near copies and incomplete labels remain held. Catalog merging and the scale decision stay in P6.3.

**State: P6.1 complete; P6.2 ready for review; P6 remains incomplete and not ready for review.** Tested revision: `a6270949d2a72f920f23f0c592ff848e3444f262` on `main`, with the pre-existing tracked and untracked handoff work preserved. P4 and P5 remain ready for review. P6 did not change their states or add private images/indexes to the P5 release paths.

- **Catalog:** `p6-v1` has 10,051 photos, 4,851 listings, 2,358 exact references, and 13 brands. It carries the P4 final snapshot forward row for row. The audit found no missing files, checksum mismatches, duplicate photo URLs, duplicate files, or key errors. Configuration keys are empty when the source does not support a separate value. The 100,000-photo goal is short by 89,949. [Coverage by brand](P6_COVERAGE.md) · [Version/checksum manifest](../../data/swe_milestone6/p6_v1_manifest.json).
- **P4 starting evidence:** The P4 verifier rechecked 10,051 source/review records and both paired reports: 9,855 gallery photos, 165 historical queries, and the saved exclusions. The P4 snapshot and reports remain unchanged.
- **P4 yield recalculation:** The three saved P4 queues contain 9,068 unique stock IDs. Batch URL manifests and page outcomes verify 7,604 processed leads, with 1,464 queued leads unprocessed. The audited P4 increase was 8,853 photos, so the verifiable rate is **1.164 accepted photos per processed listing**. The earlier 6.93 calculation used only the first 1,278-lead queue as its denominator and is withdrawn. See `data/swe_milestone6/p4_yield_reconciliation.json`.
- **SwissWatchExpo active pilot:** 165 brand- and depth-stratified listings from 1,800 discovered IDs produced 135 standalone manual acceptances from 61 listings and 16 net-new reference pairs. Full-reference rate was 63/165 (38.2%); yield was 0.818 accepted photos per processed listing. Review took 170 seconds. Three batch rows were within-batch exact duplicates, six photos exactly matched P6, and 169 more were near-copy holds. This high-threshold image screen proposed 12/135 accepted photos; it missed 123 and is not suitable for automatic rejection.
- **SwissWatchExpo archive pilot:** Three pages (1105, 1200, 1272) yielded 180 distinct IDs, all new against P6-v1 and the active pilot. Stock numbers matched product pages; old asset IDs differed on every page and are stored separately. Eighty-seven listings had full-format references (48.3%). Full manual review accepted 316 photos from 86 listings and rejected 236 of 552 candidates; 70 possible near copies were held. The accepted set has 37 net-new brand/reference pairs and yields 1.756 photos per processed lead. Review took 237 seconds. The image screen proposed 40, of which 37 passed, but found only 37/316 manual acceptances. Results are standalone and not merged into `p6-v1`. The 1,273-page archive suggests a theoretical 76,380 card appearances at 60 per page, but only 180 IDs have been checked; unique eligible inventory is not yet verified.
- **Other sources and held labels:** Chrono24 has stable listing codes, full-reference fields, and listing-linked photos, but collection and photo reuse are blocked on written permission. Sotheby's, Phillips, and Christie's are similarly not eligible without permission; no photos were downloaded or contacts sent. The Chrono24 outreach draft remains unsent. Same-stock checks for the held Breitling listings still show only `UB2010` (85524) and `UB2030` (85528); both photos remain held with no suffix inferred. [Source/feasibility notes](P6_SOURCES_AND_FEASIBILITY.md) · [Other-source screen and unsent draft](../../data/swe_milestone6/alternative_source_screen.md).
- **Separate search-test reserve:** Ten individually licensed Commons images across six exact references were deduplicated against P6 and grouped into six conservative gallery/capture groups. They cover six labels absent from P6; the source pool had no P6-known exact reference. No exact or pHash<=4 copy was found against P6. The frozen benchmark remains unchanged. This reserve is not catalog supply. See `data/swe_milestone6/alternate_capture_test_reserve.csv` and its contact sheet.
- **25,000 recommendation:** **GO for a bounded next archive tranche; NO-GO for a bulk merge or claiming the target is secured.** At the observed archive yield, +14,949 photos requires about 8,516 leads (142 pages at 60 cards/page) and about 3.1 hours of contact-sheet review at the observed 0.43 seconds per candidate. This assumes the unsurveyed archive pages have similar full-reference rate and acceptance. About 51,237 leads and 854 pages are implied for the remaining 89,949 photos to 100,000, requiring roughly 18.7 contact-sheet review hours under the same assumptions. Discovery, page verification, downloads, duplicate adjudication, and rework are additional. The archive inventory must first be scanned and deduplicated; a further 100–200 listing batch should validate page-age yield before large scale. P6 remains incomplete until the 100,000-photo catalog and its audit are complete.
- **Independent search test:** The frozen v2 holdout contains 927 known-reference and 25 absent-reference queries from 952 listings, with no listing overlap with P3 and all 165 P3 query listings excluded from the gallery. Max-pair CLIP scored 514/927 top-1 (55.4%) and 735/927 top-5 (79.3%). Averaged full/center views scored 565/927 (61.0%) and 750/927 (80.9%). Both returned candidates for all 25 absent references. There was no agreed P6 accuracy pass score. Results and per-brand counts are in [the coverage report](P6_COVERAGE.md) and [benchmark audit](../../data/swe_milestone6/holdout/p6_benchmark_audit.json).
- **Verification:** `python -m pytest tests/collection tests/identify tests/training -q` passed, 90 tests. The live demo health check and release preview returned HTTP 200; a real local Daytona image search returned five candidates. A private P6 index search ranked a source-backed Omega photo's exact reference first. No package or shared demo data paths changed, so the release asset check was not rerun.

**What remains:** Audit enough unique, full-reference archive stock IDs to support the 25,000 checkpoint, then expand in reviewable batches and run the accepted-photo audit and benchmark on a new catalog version. The corrected P4 rate is 1.164 photos per processed lead; the stronger archive pilot rate is 1.756, but it comes from only 180 listings across three pages. At that rate, 100,000 requires about 51,237 additional unique eligible leads; only 180 archive leads have been checked, so the 100,000 target is not yet supported by verified inventory. Chrono24 and auction archives need written photo permissions before collection. The 10-image Commons reserve is for a future independent search test, not catalog supply. P7 and public deployment remain separate milestones.

## P5 portfolio demo

**State: ready for review.** The dev preview is running at [http://127.0.0.1:5173/](http://127.0.0.1:5173/); the built release preview is at [http://127.0.0.1:4173/](http://127.0.0.1:4173/). Both use the API at `http://127.0.0.1:8000`. The build was tested from worktree `a6270949d2a72f920f23f0c592ff848e3444f262` plus the workspace changes present during this task.

The release build stages cleared assets only. The [asset manifest](P5_DEMO_ASSETS.json) lists each file, source page, creator, license, and license URL. There are 17 approved image URLs: 12 catalog photos and five sample photos. The build checker compares the actual Vite output and frontend candidate-photo allowlist with that manifest; it passed with no extra images or private research gallery files. The [index report](P5_DEMO_INDEX.json) records the input file checksums, catalog checksum, output checksum, command, and coverage. The CLIP index has 5 brands, 10 references, 12 photos and 24 vectors. It has no similarity cutoff.

The case study is on the app's **How it works** page. It distinguishes the 10-reference demo catalog from the private P4 research data and reports the frozen P4 comparison: 10,051 photos, 2,358 exact references and 13 brands; exact top-1 improved from 41.4% to 50.7%, top-5 from 73.6% to 80.0%, on the same 140 known-reference queries. 138 queries were Rolex; neither method rejected any of 25 absent-reference queries. These are repeated-test results, not an independent accuracy estimate.

Acceptance checks:

- `python -m pytest tests/collection tests/identify tests/training/test_evaluate_swe_search.py -q` — **64 passed**.
- `npm run lint` — **passed**. `npm run build` with `VITE_WATCH_API_URL=http://127.0.0.1:8000` — **passed**. The built preview on port 4173 returned the F-91W result through the real API. `python -m src.training.package_watch_demo --check-dist front_end/dist` — **passed**.
- `GET /health` returned `ok` with `clip-vit-base-patch16`. Live local uploads returned Rolex 126234 and Omega 121.1740 with their matching catalog photos. The Casio F-91W sample returned its catalog candidate and attribution.
- A local Tag Heuer photo outside the catalog returned five plausible candidates. The UI called them closest catalog matches and did not claim an exact identification. The demo uses no cutoff because the current test evidence does not justify one.
- Invalid file selection showed an error. With the API stopped, the UI showed the offline message and kept the image. Retry succeeded after the API returned. A controlled index with an impossible 1.1 similarity floor exercised the empty-result message; it was kept separate from the demo index.
- A second search replaced an in-flight Tag Heuer search; the newer Casio result remained visible. Keyboard activation of a sample worked. The case-study page had no horizontal overflow at 390px. The Rolex-only sample flow still returned results; uncleared photo URLs stayed blank.
- Screenshots: [live candidate result](P5_POSITIVE.png) · [controlled no-match state](P5_NO_MATCH.png).

Still open: no hosting target has been selected and nothing has been published. Ask the user before a public launch. Broad reference coverage and an independently calibrated confidence threshold remain future work; unknown watches can still receive plausible candidates.

## Dataset and collector detail

| Milestone | State | Evidence needed to finish |
| --- | --- | --- |
| M1. Verify 100 photos and find supply for the next 1,000 | In progress, source supply unconfirmed | 100 checked photos and a documented route to the next 1,000 |
| M2. Reach 1,000 accepted photos | Accepted with P3 | Repeatable imports with duplicate, conflict and rights checks, plus the first independent search test |
| M3. Reach 10,000 and test search | Ready for review with P4 | 10,051 audited photos, source and photo review evidence, and matched search reports |
| M4. Reach 100,000 and verify readiness | Incomplete, bounded expansion path identified with P6 | 10,051 audited catalog photos, 89,949 short. The separate sold-archive pilot accepted 316 photos. Archive supply and the expanded-catalog audit are still open. |

Baseline: [Google Vision pilot](VISION_PILOT_RESULTS.md) saved 55 responses and verified zero new exact references. The [local search pilot](PLAN.md) reports 357 indexed photos for 169 references from five brands. Those counts and the existing audit pools do not form an accepted dataset total. Recount at M1 under the new rules.

Earlier M1 decision: approved the revised M1. The 100-row intake check found seven entries with existing or newly checked exact references. Four other checked records came from outside the sample. Four of those 11 photos are reserved as test candidates, leaving seven catalog candidates across four brands. One test candidate already has a source page in the existing catalog and cannot count as independent with that index. All candidates still need near-copy and single-watch checks before they count toward the final total.

Evidence: `data/manifests/dataset_m1/summary.json`, `sample.csv`, `catalog_candidates.csv`, and `holdout_candidates.csv` in the same folder. Local inputs were checked on `main` at `a627094` with workspace changes. [New labels and original source pages](M1_REVIEWED_LABELS.csv).

Supply: the local retailer intake has 34,371 rows, including 25,985 downloads. None of the 30 sampled retailer rows had recorded permission. The local Commons manifests contain 257 rows before duplicates and label checks, with 70 checked in the sample. Wikimedia's visible Hublot, Longines, Omega and Frédérique Constant categories offer leads. Brand catalogs and WatchBase can help verify published references. A dealer export or other source with documented permission and enough distinct photos for the next 1,000 remains unconfirmed. The WatchID email stays unsent.

Second review: 12 photos in the original sample now have checked reference labels. Six rows were set aside as edited copies, composite images, photos with several watches, or photos without a watch. Across the sample and previously checked records, 11 catalog candidates cover nine references across five brands. Five other photos are reserved for testing, with the earlier independence checks still pending. See `data/manifests/dataset_m1_review2/summary.json`.

SwissWatchExpo has a strong lead for source labels. Its listing for stock 76848 uses 126610 in the title and 126610LN in the manufacturer Model Number field. Any new retailer import should join each photo to that field on its product page. Keep stock number and source URL for review. Skip unrelated gallery images and keep edited copies together. A Gmail draft requests a small labeled sample and permission for private search development, plus terms for a public portfolio demo. The retailer request was left unsent at that stage.

SwissWatchExpo collection plan proposed. The retailer draft is pending and outreach is outside this plan. Of 25,985 downloaded rows, 25,944 have a possible stock number in the image filename. Zero rows have a saved listing path with the tested product-page pattern, a final numeric stock suffix. The stock numbers are clues for recovering the product pages. They are not watch references.

| Collection stage | State | Check |
| --- | --- | --- |
| SWE-1. Prove the product-page reader | Complete for the public listing pilot | 30 public listings checked and photo links saved for 17 listings |
| SWE-2. Save the first verified batch | Accepted | 104 source-checked photos across 30 listings, 27 reference labels, and six brands. The user confirmed reuse permission for these retailer photos. |
| SWE-3. Recover earlier downloads | Accepted with P3 | Recovered 116 older photos across 71 Rolex reference labels in a 181-photo sample. Combined handoff contains 220 reviewed photos. |
| SWE-4. Scale toward 1,000 | Accepted with P3 | 1,046 reviewed photos, 280 reference labels, six brands and a search test with 165 held-out listings |

SWE-1 browser review on November 28, 2026 checked every [pilot URL](SWE_PILOT_URLS.txt) against the product table and gallery. The [listing review](SWE_PILOT_BROWSER_CHECK.csv) records 17 matches, 11 stock mismatches, one page without product fields, and one conflicting reference. Cartier stock 77717 lists `WSTA0028` in Model Number and `W5200003` in its title and gallery captions. Its links were held for review.

The [photo-link manifest](SWE_PILOT_PHOTO_LINKS.csv) contains 106 distinct links for 17 listings, 14 exact references, and six brands. Every link has a stock number that matches the listing. For 105 links, the gallery caption also states the exact reference. The remaining Tudor caption names the watch model, so its link relies on the listing's stock number and product table. Where the gallery linked several sizes, the review kept the largest one. File decoding, visual checks, and duplicate checks across listings remain part of the next dataset review.

The Python reader now flags conflicting reference evidence and excludes ruler shots. The live pilot used browser page data because the shell could not resolve the shop's hostname. The Python reader is covered by local tests and its live HTTP run remains unverified here.

Run from the repository root:

```powershell
python -m src.collection.swisswatchexpo_products research_notes/watch-search/SWE_PILOT_URLS.txt data/manifests/swe_product_pilot.csv
```

SWE-2 reviewed all 106 pilot photos and 68 more photos from 17 related listings checked by the live Python reader. All 174 files opened at 224 pixels or larger on each side. The review kept one frontal framing per listing and checked the three remaining pairs flagged as possible near-copies. Each pair showed different watches. Of the 70 excluded files, 30 were redundant frontal views, 24 lacked a usable dial view or showed paperwork, and 16 came from four listings with uncertain reference codes. Every retained photo has its product URL, image URL, stock number, reference, and file checksum in the batch manifest.

Rebuild or resume the local batch with the command below. Visual decisions apply to the recorded file checksum. A changed file needs a new review. Local outputs are `data/swe_batch2/photos/`, `data/swe_batch2/batch.csv`, and `data/swe_batch2/restart_summary.json` from the restart check. [Supplemental listing and photo links](SWE_BATCH2_SUPPLEMENT_LINKS.csv) · [Photo review decisions](SWE_BATCH2_REVIEW.csv).

```powershell
python -m src.collection.swisswatchexpo_batch research_notes/watch-search/SWE_PILOT_PHOTO_LINKS.csv data/swe_batch2 --extra-links research_notes/watch-search/SWE_BATCH2_SUPPLEMENT_LINKS.csv --reviews research_notes/watch-search/SWE_BATCH2_REVIEW.csv
```

On `main` at `a627094` with workspace changes, 34 collection tests passed for SWE-2. A full restart reused all 174 files, made zero download attempts, and produced the same batch manifest. The user accepted SWE-2 and authorized SWE-3.

SWE-3 sampled 180 stock groups containing 181 older downloads. The reader checked each local file against its saved checksum and matched the stock number and photo link to the original product page for 126 photos. All 126 matches came from the page's preview image. Each preview identified the same product URL and had the same stock number and photo path as the local download, allowing for the site's thumbnail-size suffix. The label comes from the listing's Model Number field.

I reviewed all 126 images. I held nine for incomplete or uncertain reference codes and one for a possible edited copy. The remaining 116 photos cover 71 Rolex reference labels, a 64% yield for this sample. Of the other 55 rows, 46 candidate URLs returned HTTP 410, one page had the wrong stock, seven local files did not pass validation, and one page did not link the old photo. [Photo review decisions](SWE_RECOVERY_REVIEW.csv).

Run from the repository root to reproduce the manifest in `data/swe_recovery/recovery.csv`. Keep rows with `status=source_matched` and `review_status=pass` for the reviewed batch. Add `--cached-only` to repeat the check against already saved pages without contacting the site.

```powershell
python -m src.collection.swisswatchexpo_recovery data/manifests/images.csv data/swe_batch2/batch.csv data/swe_recovery --limit 180 --product-urls research_notes/watch-search/SWE_PILOT_URLS.txt --reviews research_notes/watch-search/SWE_RECOVERY_REVIEW.csv
```

The cached restart reused 180 saved page responses, sent zero requests and produced the same manifest checksum. All 60 collection and identification tests passed on `main` at `a627094` with workspace changes.

The combined photo list is `data/swe_recovery/reviewed_photos.csv`. It includes the 104 SWE-2 photos marked `verified_candidate` and the 116 SWE-3 photos marked `source_matched` with a passing visual review. All 220 local files opened and matched their recorded checksums. Photo links were distinct after removing size suffixes. The three pairs flagged by the visual similarity check already had recorded reviews confirming that they showed different watches. The list covers 146 listings, 97 reference labels and six brands. Each row includes its listing, photo link, local file path from the repository root, and permission status.

The SWE-3 recovery batch is one part of project milestone P3. SWE-4 completes its photo target and search test. The 181-photo SWE-3 sample estimates recovery yield for the old Rolex collection. Recovery yield for other brands remains open.

SWE-4 checked 1,725 stock groups containing 1,729 local downloads. Of these, 1,059 matched to the original listing photo. For the new matches, visual review accepted 826, set aside 91 with a doubtful label or possible repeat, and left 16 pending after the goal was reached. The reviewed list contains 1,046 photos from 972 listings, with 280 source reference labels across six brands. Rolex accounts for 960 photos. The user confirmed reuse permission for the 1,046 retailer photos. The saved CSV records the permission status at the time of the benchmark and remains the input for reproducing that run. [New review decisions](SWE_MILESTONE3_REVIEW.csv).

The recovery outputs are `data/swe_milestone3/recovery.csv` and `data/swe_milestone3/extension/recovery.csv`. Rebuilding from these saved results produced the same file checksum for `data/swe_milestone3/reviewed_photos.csv`.

```powershell
python -m src.collection.swisswatchexpo_review assemble data/swe_milestone3/recovery.csv data/swe_recovery/reviewed_photos.csv data/swe_milestone3/reviewed_photos.csv --extra-recovery data/swe_milestone3/extension/recovery.csv --reviews research_notes/watch-search/SWE_MILESTONE3_REVIEW.csv
python -m src.training.evaluate_swe_search data/swe_milestone3/reviewed_photos.csv data/swe_milestone3/search_results.json
```

The local CLIP search test used 861 gallery photos from 807 listings. The 165 query listings were held out in full. Among 140 queries with a reference in the gallery, 60 ranked first (42.9%) and 101 appeared in the first five results (72.1%). The existing 0.84 similarity cutoff returned candidates for all 25 queries whose reference was absent. This test uses separate listings from the same retailer and mostly Rolex photos. Per-photo file checksums matched the reviewed list, and 16 focused tests passed. The per-query results are in `data/swe_milestone3/search_results.json`.

## P4 progress

**Final audited checkpoint, November 28, 2026.** The private dataset contains **10,051 distinct, usable photos** across 13 brands, including 9,007 from brands other than Rolex. It covers 4,851 listings and 2,358 exact reference labels. The [coverage report](../../data/swe_milestone4/expansion/p4_final_coverage.json) gives per-brand counts. The [final evidence check](../../data/swe_milestone4/expansion/p4_final_evidence.json) verified the source link, file checksum, photo-level visual decision and near-copy screen for all P4 additions. The full dataset starts with the unchanged 1,198-photo P3 accepted manifest. Reuse status is recorded per row: 8,853 additions cite SwissWatchExpo's personal, noncommercial terms; the original rows preserve 1,130 user-confirmed and 68 historically unconfirmed statuses. A later reconciliation verified 7,604 processed leads from 9,068 unique queued stock IDs (1,464 queued IDs unprocessed), for 1.164 accepted additions per processed lead. Some listing photos were held or rejected after source, file, duplicate, label and visual checks. Details are in [P6 source and feasibility notes](P6_SOURCES_AND_FEASIBILITY.md).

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

**Final frozen-query comparison.** Both reports use the exact same 9,855-photo gallery, the same 165 P3 queries, and threshold 0.84. The split excludes all query listings, 11 absent-reference labels and any query-photo copies found by the checksum, URL and near-copy screens. The verifier matched every query record and gallery checksum between methods. There are 140 known-reference queries, of which 138 are Rolex; the other known queries are one Breitling and one Tudor. Both methods rejected 0 of 25 absent-reference queries.

| Scoring method | Exact top 1 | Exact top 5 | Median query time | Median ranking time | Serialized index | Gallery vectors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original maximum pair score | 58/140 (41.4%) | 103/140 (73.6%) | 319 ms | 6.783 ms | 38,860,701 bytes | 40,366,080 bytes |
| Average full and center views | 71/140 (50.7%) | 112/140 (80.0%) | 251 ms | 1.812 ms | 19,892,284 bytes | 20,183,040 bytes |

The per-brand known-query results are Rolex 56/138 top 1 and 101/138 top 5 with the original method, versus 69/138 and 110/138 with averaging. The sole known Breitling and Tudor query ranked correctly in both runs. Other brands have absent-reference queries only, with zero rejections. The query-time measurements are medians from the same machine under active workload and are descriptive; the averaged run followed the original run. The gallery vector and serialized index sizes are direct artifact sizes.

The JSON reports, `.npz` index artifacts, exact gallery and query evidence, and verification output are under `data/swe_milestone4/expansion/p4_final_*`. The DirectML gallery-cache trial used the same CLIP checkpoint as the CPU query encoder; 64 test photos had minimum cosine agreement 0.9999984. Queries were timed on CPU.

Rerun the paired comparison from the repository root, using the saved 10,051-photo snapshot and shared feature cache. The script builds any missing cache entries, saves both reports, then the verifier checks source records, review decisions, checksums, split membership, index sizes and identical inputs:

```powershell
$root = 'data/swe_milestone4/expansion'
& "$root/run_final_benchmark.ps1"
python -m data.swe_milestone4.expansion.verify_p4_evidence "$root/p4_final_snapshot.csv" --benchmark-prefix "$root/p4_final" | Tee-Object "$root/p4_final_evidence.json"
```

Current manifest and review evidence are under `data/swe_milestone4/expansion/`. The new rows record `source_terms_personal_noncommercial`. SwissWatchExpo retains rights and allows personal, noncommercial downloading and copying. The source terms cover these private hobby copies. The 1,130 user-confirmed rows and 68 earlier rows retain their historical permission records. [SwissWatchExpo terms](https://www.swisswatchexpo.com/terms/)

To reproduce a batch after its product pages have been saved, use the batch directory and the accepted manifest from immediately before that batch. The collection command can fetch missing pages when run without `--cached-only`. The photo command reuses local files. The review CSV records decisions against file hashes.

```powershell
$root = 'data/swe_milestone4/expansion'
$batch = "$root/003"
python -m src.collection.swisswatchexpo_products "$batch/urls.txt" "$batch/links.csv" --limit 96 --page-cache "$root/pages" --cached-only
python -m src.collection.swisswatchexpo_batch "$batch/links.csv" $batch --workers 4
python -m src.collection.swisswatchexpo_review assemble "$root/accepted_1512.csv" "$root/accepted.csv" --batch "$batch/batch.csv" --reviews "$batch/review/decisions.csv" --collection-stage P4-multibrand-003 --personal-noncommercial-terms
python -m src.collection.swisswatchexpo_review audit "$root/accepted.csv" "$root/coverage.json"
```

Contact sheets provided the first 833 expansion decisions that passed. The running intake uses a trained image screen for the retailer's studio photos, a reference format check, and the same file and duplicate checks. Contact-sheet audits confirmed usable dial views for all 48 sampled passes in batch `005`, all 48 sampled across batches `006`–`010`, and all 48 sampled medium-file passes across batches `016`–`018`. The image classifier agreed with 154 of 154 proposals at 0.95 on a held-out batch. The intake uses 0.90 with the source gate and a filter for redundant straight-on views. Saved proposals and checksum-bound decisions are in the private batch review directories. The first 618 links in the follow-up queue were matched to medium-size gallery files with the same listing, reference and normalized photo link. The eight test files decoded at 900 × 900 pixels. The photo collector records links that need manual source review in `source_review_pending.csv`.

Resume the follow-up intake from the private expansion directory scripts. The page and photo collectors preserve each completed batch. The reviewer starts from the first unfinished batch in its range and retains its input manifest and visual decisions.

```powershell
$root = 'data/swe_milestone4/expansion'
& "$root/collect_extra_pages.ps1"
& "$root/collect_extra_photos.ps1"
python -m data.swe_milestone4.expansion.apply_photo_screen --start 6 --end 59
```

The frozen benchmark inputs are `data/swe_milestone3/search_results.json` and `data/swe_milestone3/reviewed_photos.csv`. The evaluator keeps the original query photos and drops gallery photos from held-out listings, matching absent references, and possible query copies. The `checkpoint_1260_*.json` reports used the same 1,074 gallery photos and 165 query photos. The original method reached 58 of 140 exact top-1 and 103 of 140 top-5. Averaging reached 71 and 112. Both rejected 0 of 25 absent references. The serialized indexes used 4,222,365 and 2,152,322 bytes. Median CPU query times were 1,596 and 354 ms under different machine loads. Of the 140 known queries, 138 were Rolex. These checkpoint results measure the frozen P3 test on an interim gallery.

Both final runs used the same cache. The cache reused existing CPU vectors and added vectors from a local DirectML export of the same CLIP checkpoint. The export's smallest cosine similarity to the CPU vectors in a 64-photo test was 0.9999984. Timed queries ran on CPU. The trial, cache logs and final benchmark script are in the private expansion directory.

To rerun both methods, point both commands at the same saved manifest snapshot. The runs use the shared gallery feature cache. Reports include photo checksums, per-query scores, per-brand results, and reasons for gallery exclusions.

```powershell
$root = 'data/swe_milestone4/expansion'
$cache = 'data/swe_milestone3/clip-vit-base-patch16-full-and-center'
$snapshot = "$root/accepted_2224.csv"
$report = 'data/swe_milestone3/search_results.json'
$original = 'data/swe_milestone3/reviewed_photos.csv'
python -m src.training.evaluate_swe_search $snapshot "$root/checkpoint_2224_original.json" --cache $cache --frozen-report $report --frozen-manifest $original
python -m src.training.evaluate_swe_search $snapshot "$root/checkpoint_2224_averaged.json" --pool-views --cache $cache --frozen-report $report --frozen-manifest $original
```

The first batch brings the private dataset to **1,130 of 10,000 photos**. It covers 1,056 listings, 286 exact reference labels and six brands. The 84 additions are Rolex. Fifteen came from the P3 review queue and 69 came from a new check of 101 downloads across 100 listing groups. The live check made 99 page requests. All 1,130 files matched their saved checksums, and their file checksums and normalized photo links were distinct. A cached restart made zero requests and rebuilt the reviewed manifest byte for byte on `main` at `a627094` with workspace changes. [Review decisions](SWE_MILESTONE4_REVIEW.csv).

The private-use manifest is `data/swe_milestone4/reviewed_photos.csv`. Reproduce it from the saved pages and review decisions with:

```powershell
python -m src.collection.swisswatchexpo_recovery data/manifests/images.csv data/swe_batch2/batch.csv data/swe_milestone4/recovery_sample --offset 1725 --limit 100 --cached-only --product-urls research_notes/watch-search/SWE_PILOT_URLS.txt
python -m src.collection.swisswatchexpo_review assemble data/swe_milestone3/recovery.csv data/swe_milestone3/reviewed_photos.csv data/swe_milestone4/reviewed_photos.csv --extra-recovery data/swe_milestone3/extension/recovery.csv --extra-recovery data/swe_milestone4/recovery_sample/recovery.csv --reviews research_notes/watch-search/SWE_MILESTONE4_REVIEW.csv --collection-stage P4 --confirm-private-reuse
```

The existing SwissWatchExpo intake has 25,985 downloaded rows from Rolex category pages. The next unchecked group is at offset `1825`. The old Rolex recovery yield describes that intake. The new acquisition priority is direct product galleries for other brands.

Reproduce the comparison on the original P3 gallery and queries with the cached CLIP vectors:

```powershell
$cache = 'data/swe_milestone3/clip-vit-base-patch16-full-and-center'
python -m src.training.evaluate_swe_search data/swe_milestone3/reviewed_photos.csv data/swe_milestone4/baseline.json --cache $cache
python -m src.training.evaluate_swe_search data/swe_milestone3/reviewed_photos.csv data/swe_milestone4/pooled_views.json --cache $cache --pool-views
```

The two reports used the same 861 gallery photos and 165 held-out query photos. The rerun matched P3's predictions and scores. Averaging the two views raised exact top-1 from 60 to 73 of 140 and top-5 from 101 to 110 of 140. At the shared 0.84 cutoff, both methods returned candidates for all 25 absent references. The gallery vectors took 1.76 MB with averaging and 3.53 MB with the baseline. Median local CPU query times were 1.14 and 1.40 seconds respectively in these runs. Latency varied with machine load. The known-reference queries include 138 Rolex photos. This is a comparison on the previously used test, with no independent validation yet. Per-query evidence is in `data/swe_milestone4/baseline.json` and `data/swe_milestone4/pooled_views.json`. All 88 collection, identification, and training tests passed.

### P4 acquisition across brands

The current private dataset is **1,198 of 10,000 photos**, including 154 photos from brands other than Rolex. It covers 1,073 listings, 303 exact reference labels and 13 brands. The first batch under the new priority checked 26 retailer listings and downloaded 133 gallery photos. Duplicate screening and visual review kept 68 from 17 listings. Seven brands are new to the dataset. All 1,198 file checksums matched, and all file checksums and normalized photo links were distinct. The rebuilt manifest matched byte for byte. Each of the 68 additions records unconfirmed reuse status. [Product URLs](SWE_P4_MULTIBRAND_URLS.txt) · [Review decisions](SWE_P4_MULTIBRAND_REVIEW.csv).

The current manifest is `data/swe_milestone4/reviewed_multibrand.csv`. Build it from the saved product links, downloaded photos, and visual decisions:

```powershell
python -m src.collection.swisswatchexpo_products research_notes/watch-search/SWE_P4_MULTIBRAND_URLS.txt data/swe_milestone4/multibrand/links.csv
python -m src.collection.swisswatchexpo_batch data/swe_milestone4/multibrand/links.csv data/swe_milestone4/multibrand
python -m src.collection.swisswatchexpo_review assemble data/swe_milestone4/reviewed_photos.csv data/swe_milestone4/reviewed_multibrand.csv --batch data/swe_milestone4/multibrand/batch.csv --reviews research_notes/watch-search/SWE_P4_MULTIBRAND_REVIEW.csv --collection-stage P4-multibrand
```

At this planning point, the follow-up queue at `data/swe_milestone4/multibrand/next_urls.txt` had 1,278 distinct listing leads across 12 brands. The discovery tool matched the stock number in each catalog card to the one in the product URL and rotated across brands. All 89 collection, identification, and training tests passed after the change. Later P4 runs processed this and two additional queues; the reconciliation above records their total and the unprocessed remainder.

```powershell
python -m src.collection.swisswatchexpo_discover data/swe_milestone4/multibrand/next_urls.txt panerai tag-heuer jaeger-lecoultre patek-philippe audemars-piguet vacheron-constantin hublot longines omega cartier tudor iwc breitling --pages 2 --skip-urls research_notes/watch-search/SWE_P4_MULTIBRAND_URLS.txt --skip-manifest data/swe_milestone4/reviewed_photos.csv
```
