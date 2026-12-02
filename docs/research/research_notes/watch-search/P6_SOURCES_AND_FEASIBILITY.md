# P6 source and feasibility report

Checked November 29, 2026. The audited P6-v1 catalog remains at 10,051 photos. Pilot acceptances below are saved in separate manifests under `data/swe_milestone6/`; they have not been merged into P6-v1 or the frozen benchmark.

## P4 yield reconciliation

The three saved follow-up queues contain 9,068 distinct stock IDs: 1,278 in the initial queue, 4,214 in the next queue, and 3,576 in the deeper queue. Their IDs do not overlap. Batch URL manifests and saved page outcomes verify 7,604 unique processed listings; 1,464 queued listings have no processing record. The P4 photo count rose from 1,198 to 10,051, a checksum- and URL-verified increase of 8,853 photos. The verifiable historical yield is therefore **1.164 accepted photos per processed listing** (8,853 / 7,604). The old 6.93 rate divided all accepted additions by only the first 1,278-lead queue and is not a valid processed-lead yield. The corrected reconciliation is `data/swe_milestone6/p4_yield_reconciliation.json`.

## SwissWatchExpo active catalog

The collector examined eight catalog pages for each of 13 non-Rolex brand categories. Eleven categories yielded 1,800 stock IDs after exclusion against P6 and prior leads; Hublot and Longines yielded none. A depth- and brand-stratified sample of 165 listings had no P6 stock-ID or image-URL collisions before download. All 165 pages exposed a nonblank Model Number; 63 (38.2%) matched the strict full-reference format. The pages linked 1,053 photos. Source screening held 672 links before download; the batch contained 381 rows, including three within-batch exact duplicates, leaving 378 unique files.

After P6 duplicate screening, six exact photo matches to P6 and 169 possible near copies stayed out; 203 candidates received full manual review. I accepted 135 photos from 61 listings and rejected 68. The accepted set contains 54 exact reference pairs, 16 absent from P6-v1. Yield was **0.818 accepted photos per processed listing**. Contact-sheet review took 170 seconds (0.84 seconds per candidate). The machine screen proposed 12 images; all 12 passed, but it found only 12 of the 135 manually accepted images (8.9% recall across the full sample). In the stratified 48-image comparison, precision was 12/12 and recall was 12/34. Use it to prioritize human review, not to auto-reject.

The accepted-photo manifest is `data/swe_milestone6/swe_pilot_accepted_photos.csv`; decisions, stratified comparison, source audit and checksums are in `swe_pilot_review/`. These stay private under SwissWatchExpo's personal, noncommercial terms.

## SwissWatchExpo sold archive

The [official recently sold archive](https://www.swisswatchexpo.com/watches/all/1105/) exposes 1,273 pages, with 60 cards on each of the three sampled pages (1105, 1200, 1272). These samples contained 180 distinct stock IDs, all new against P6-v1 and the active pilot. The archive cards' stock numbers were verified against all 180 product pages. The product-page asset/media ID differed from the stable stock number on all 180 pages, so the adapter stores both rather than treating them as interchangeable.

Of the 180 processed pages, 87 (48.3%) provided a full-format Model Number and gallery links, 88 had incomplete or conflicting references, and five lacked a Model Number. The 87 eligible pages supplied 629 unique gallery URLs. Download and exact dedup left 622 unique files; seven rows duplicated another photo within this archive batch. Against P6, 70 more photos were held as possible near copies. Manual review of the remaining 552 candidates accepted 316 and rejected 236. Accepted photos cover 86 listings and 66 exact brand/reference pairs, 37 of them new to P6-v1. Yield was **1.756 accepted photos per processed archive lead**, or 3.632 per full-reference listing. Contact-sheet review took 237 seconds (0.43 seconds per candidate). The machine screen proposed 40; 37 passed and three failed (92.5% precision), while it found only 37 of 316 manual acceptances (11.7% recall). It cannot be used as an automatic rejection gate.

`data/swe_milestone6/swe_archive_pilot/accepted_photos.csv` records the separate pilot acceptances. Card, page, photo, duplicate, and full manual-decision evidence is alongside it. SwissWatchExpo's [terms](https://www.swisswatchexpo.com/terms/) permit personal, noncommercial use of site images; this pilot stays private. The archive page count times 60 gives 76,380 **card appearances**, an upper bound, not a verified count of unique eligible listings. Only 180 IDs from three pages have been checked. The archive appears large enough for a measured next tranche, but distinct inventory across all pages has not been established.

The two SwissWatchExpo pilots together have 451 manually accepted photos and 53 distinct net-new brand/reference pairs versus P6-v1. Cross-route SHA-256 and pHash (distance <=4) checks found no exact or near-copy pairs among those accepted photos. Three exact brand/reference pairs appear in both pilot route sets, but were already present in P6-v1. The cross-route reconciliation is `data/swe_milestone6/pilot_cross_route_dedup.json`.

## Held Breitling records

The two held records remain out of every accepted manifest. On the same stock IDs, SwissWatchExpo's saved product pages and a fresh check show only Model Number `UB2010` for [stock 85524](https://www.swisswatchexpo.com/watches/breitling-superocean-heritage-ii-42-steel-rose-gold-mens-watch-ub2010-unworn-85524/) and `UB2030` for [stock 85528](https://www.swisswatchexpo.com/watches/breitling-superocean-heritage-b20-steel-rose-gold-mens-watch-ub2030-unworn-85528/). Page titles and fields repeat those shortened codes. Neither page exposes the full suffix required for a reference label. No suffix was inferred, and no photo was accepted. See `data/swe_milestone6/held_breitling_reference_audit.csv` and the original source evidence in `data/swe_milestone6/supply/`.

## Other sources and rights

- **Chrono24:** Public dealer listings expose stable listing codes, a distinct manufacturer reference field, and listing-linked seller photos. The FAQ's 500,000-listing comparison corpus is only a scale signal, not a count of exportable unique listings. Its legal notice requires owner consent for database storage and reproduction. No listing or photo was collected. An unsent outreach draft asking for a 100–200-listing licensed feed is in `data/swe_milestone6/alternative_source_screen.md`.
- **Sotheby's, Phillips, and Christie's:** Stable auction lot IDs and lot-linked images are visible, and some lot descriptions include full references. No unique eligible inventory count was measured. Their terms require written permission for reuse or prohibit archiving; no records or photos were collected.
- **Wikimedia Commons:** Existing individually licensed photos include 10 exact-reference records across six model labels after excluding one composite image. These are not seller inventory listings and do not provide a scalable dealer/auction feed, so they are reserved only for a future, separate search test. The reserve contains 10 photos in six conservative gallery/capture groups. No P6-known exact label was available from this pool; six exact labels absent from P6 are represented. SHA-256 and 256-bit pHash comparisons found no exact or pHash<=4 match to P6. The existing frozen benchmark was not changed. Manifest and contact sheet: `data/swe_milestone6/alternate_capture_test_reserve.csv` and `alternate_capture_test_contact_sheet.jpg`.

No alternate dealer or auction source passed the written photo-rights gate. The Chrono24 draft remains unsent, and no images from those sources were downloaded.

## Measured path and recommendation

Current P6-v1 has 10,051 photos. The checkpoint at 25,000 needs 14,949 net-new photos; the 100,000 target needs 89,949. The projections below use the archive pilot only, which produced the stronger observed rate. They assume that the full archive has unique, P6-new listing stock IDs at the sampled rate, the same full-reference rate, and the same manual acceptance fraction. None of those assumptions has been established beyond three pages.

| Scenario | Additional photos | Archive leads at 1.756 photos/lead | Approx. 60-card pages | Candidate images reviewed at 316/552 accept rate | Contact-sheet review at 0.43 s/image |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reach 25,000 | 14,949 | 8,516 | 142 | 26,114 | 3.1 hours |
| Reach 100,000 | 89,949 | 51,237 | 854 | 157,126 | 18.7 hours |

There are 1,273 reported archive pages, or at most 76,380 card appearances at the sampled 60 cards per page. The 25,000 path would require about 11% of these appearances; the 100,000 path about 67%. This makes 25,000 a plausible, measured next checkpoint if a deeper inventory scan confirms enough new unique listings. It does not yet prove 100,000 is feasible: at the observed yield that target requires roughly 51,200 unique eligible leads and much of the archive's theoretical ceiling.

**Recommendation: GO for a bounded next archive tranche toward 25,000; NO-GO for a bulk catalog merge or claiming the 25,000 target is secured yet.** First scan enough archive pages to verify at least 8,516 new stock IDs and process a further 100–200 listing batch across page age bands. At the observed rate, that tranche should add about 176–352 accepted photos and take about 2–4 minutes of contact-sheet review, excluding discovery, page verification, downloads, duplicate adjudication, and rework. Reconcile stock IDs and rights before each increment. If the full inventory scan cannot establish 8,516 unique, full-reference-capable leads, 25,000 is a no-go under this source alone.

These review-hour estimates extrapolate timed image decisions only. They exclude listing discovery, full-reference verification, gallery downloads, duplicate adjudication, tool failures, and breaks. The accepted pilot images remain separate from P6-v1 until a catalog-level audit is performed.

## Reproduction

Run from the repository root. The saved pilot manifests remain the evidence of the executed batches; rerunning the network collectors is not needed to read the results.

```powershell
python -m src.collection.swisswatchexpo_discover data/swe_milestone6/swe_deep_catalog_leads.txt panerai tag-heuer jaeger-lecoultre patek-philippe audemars-piguet vacheron-constantin hublot longines omega cartier tudor iwc breitling --pages 8 --skip-manifest data/swe_milestone6/catalog_p6_v1.csv
python -m src.collection.swisswatchexpo_products data/swe_milestone6/swe_pilot_urls.txt data/swe_milestone6/swe_pilot_links.csv --page-cache data/swe_milestone6/swe_pilot_pages
python -m src.collection.swisswatchexpo_batch data/swe_milestone6/swe_pilot_links_eligible.csv data/swe_milestone6/swe_pilot_batch --screen-source
python -m src.collection.swisswatchexpo_review sheets data/swe_milestone6/swe_pilot_batch/batch.csv data/swe_milestone6/swe_pilot_review/candidates.csv --candidates-only
python data/swe_milestone6/discover_swe_archive.py data/swe_milestone6/swe_archive_leads.csv 1105 1200 1272 --limit 180
python data/swe_milestone6/collect_swe_archive_pages.py
python data/swe_milestone6/download_swe_archive_photos.py
python data/swe_milestone6/review_swe_archive.py
python data/swe_milestone6/reserve_alternate_capture_test.py
python data/swe_milestone6/validate_source_pilots.py
```
