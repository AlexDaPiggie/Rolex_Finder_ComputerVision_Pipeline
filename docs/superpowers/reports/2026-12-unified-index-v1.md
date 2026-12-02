# Unified index v1 - status

Status: step 1 done. Step 2 assessed, blocked on source rights. Steps 3-7 NOT RUN. No new data was collected, no index built, no evaluation done. No precision or coverage numbers exist yet.

Code for the pipeline is done (plan tasks 1-5, 7, 8). This file is the runbook for task 6.

## Step 1: brand ranking and quotas (done)

Source: listing counts per brand from `P6_COVERAGE.md` (catalog `p6-v1`, SwissWatchExpo only, 13 brands). `plan_quotas(counts, 40000)`, minimum 3 per brand, rest shared by listing count.

| Rank | Brand | Listings | Photos now | Quota (40000) | Still to collect |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Rolex | 1,031 | 1,044 | 8,496 | 7,452 |
| 2 | Omega | 539 | 1,216 | 4,443 | 3,227 |
| 3 | Cartier | 529 | 1,276 | 4,360 | 3,084 |
| 4 | Panerai | 459 | 879 | 3,784 | 2,905 |
| 5 | Jaeger LeCoultre | 409 | 970 | 3,372 | 2,402 |
| 6 | Tag Heuer | 405 | 935 | 3,339 | 2,404 |
| 7 | IWC | 389 | 926 | 3,207 | 2,281 |
| 8 | Patek Philippe | 357 | 938 | 2,943 | 2,005 |
| 9 | Audemars Piguet | 321 | 798 | 2,647 | 1,849 |
| 10 | Vacheron Constantin | 209 | 502 | 1,724 | 1,222 |
| 11 | Breitling | 101 | 271 | 835 | 564 |
| 12 | Tudor | 98 | 281 | 810 | 529 |
| 13 | Hublot | 4 | 15 | 35 | 20 |
| | Total | 4,851 | 10,051 | 39,995 | 29,944 |

Notes:
- Quotas follow listing count only, so Rolex gets the largest share. Quotas are about 8 photos per listing, so check each source can supply that many photos per listing.
- These counts come from one retailer. Casio, Seiko, Citizen and other brands from the earlier pilot are not in P6, so they have no quota yet. Add their counts before step 2 if they should be in scope.
- Photos now (10,051) are private research assets, not cleared for the public demo. Step 2 needs 3 retailers with 1,000 or more kept photos each; only SwissWatchExpo exists so far.

## Step 2: collection check (no downloads made)

Scope change (user): entry-level brands (Casio, Seiko, Citizen, Orient, Bulova and similar) are in scope. They have no listing counts yet, so step 1 quotas must be redone once counts exist.

What exists locally (`data/retailer-intake/`):
- SwissWatchExpo: 10,051 photos (P6-v1) plus 451 pilot photos. Luxury brands only. No Casio, Seiko, Citizen, Orient or Bulova.
- Jomashop: 359 discovered listing URLs, 3 gallery images downloaded (Seiko only). Macy's: 320 discovered URLs, 1 image downloaded (Fossil).
- 24 reviewed multi-retailer development rows (Seiko, Bulova, Citizen, Fossil, Michael Kors, Gevril).
- Entry-level supply is therefore effectively zero today. Jomashop and Macy's are the only planned sources for it.

Blocker (from `WF1_PROTOCOL.md`):
- Jomashop terms restrict automated access and copying. No feed credentials or storage/indexing/evaluation grant verified.
- Macy's terms exclude collection of listings, images and automated extraction. Direct requests returned HTTP 403. No grant verified.
- The protocol requires a recorded grant for storage, indexing and evaluation before admission. Bulk downloads from either site would break their stated terms.
- SwissWatchExpo terms allow personal, noncommercial use only. A public deployed index may not qualify. Needs a decision.

Options to get 3 retailers with 1,000 or more photos each:
1. Apply for the Jomashop affiliate feed (Commission Junction) and a Macy's partner export. Slow, but gives rights.
2. Ask for written permission or an export from a smaller dealer (for example European Watch Company, Chrono24 draft already written).
3. Use official manufacturer or authorized-dealer imagery with an explicit grant (Seiko, Casio, Citizen product pages).
4. Run the product as private research only and treat the 3-retailer count as a research gate, not a public deploy. Rights risk stays with you.

Decision (user): route 4, private research scrape. Any source is fine as long as the data is good. Scrape politely (delay, no logins, no public display).

Supply probe (a few single requests, nothing saved):
- seikowatches.com (official, robots.txt has no disallow): HTTP 200. Lineup pages list product pages by reference (e.g. `/us-en/products/5sports/srpl83`, `SRPL83K1`). About 2 clean photos per reference (`..._01_1x1.jpg`, `..._02_1x1.jpg`). Good labels, low photos per reference.
- citizenwatch.com: HTTP 200, large page. Not probed further.
- casio.com and ashford.com: HTTP 403 to plain requests. Need rendering (Firecrawl CLI is installed) or skip.
- Jomashop and Macy's: Jomashop needs rendering, Macy's 403 (see above).
- Reality check: official sites give about 2-5 photos per reference. The 40,000 photo goal needs marketplace-style sources with many photos per listing (Jomashop, eBay, Amazon, dealers).

Policy gate warning: `calibrate_watch_search` only writes `models/watch_search_policy.json` when `source_access_verified` is true, and `validate_result_policy` requires it too. Route 4 has no grants, so the policy will NOT be written and the engine will stay degraded. Needs a code change (explicit research-only override) or grants.

## Runbook

1. (Done, see above.) Brand quotas: put listing counts per brand in a CSV (`brand,listings`), then
   `python -m src.collection.brand_plan counts.csv --total 40000`. Record the table here.
2. Collect photos per brand with `RETAILER_COLLECTION.md`, `src/collection/swisswatchexpo/{discover,batch}.py` and the Jomashop/Macy's intake tools. Run the duplicate and validation tools. Done when 3 or more retailers each have 1000 or more kept photos.
3. Splits: `python -m src.evaluation.split_by_listing reviewed.csv manifest.csv --heldout-retailers A B C`. Heldout retailers: the three with most coverage, not the largest source. Check printed split counts and absent rows.
4. Index: `python -m src.training.watch_index --private-manifest manifest.csv --root . --encoder siglip2-base-patch16-256 --report report.json`. Check the file is under 150 MB (float16, one row per photo).
5. Benchmark then calibrate: `run_retailer_watch_benchmark` on development, then frozen heldout (`--pool-views`, `--detect`), then `calibrate_watch_search --target-precision 0.90 --compare-fast fast.json`. Target: 0.90 precision on answered queries, coverage reported next to it. State a miss plainly.
6. Re-ranker decision: if the unified index is at or above `fast` on Rolex heldout top-1 (`rolex_vs_fast` in the report), retire the Rolex re-ranker from the new path. Otherwise add re-ranking in `src/api/watch_app.py` only.
7. Replace this file with the results.

## Known gaps

- `check_dist` blocks retailer hosts only when given `--blocked-host` or `--private-manifest`. Pass both in release checks.
- Screenshots of the candidates state were not taken.
