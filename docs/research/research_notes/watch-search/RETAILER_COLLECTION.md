# Retailer image-link collection

Use the extractor to turn saved or approved Jomashop and Macy’s product inputs into a listing and image-link manifest. Keep private inputs and results outside the public demo package. Check the [WF1 protocol](WF1_PROTOCOL.md) for each source’s access and reuse status.

## Saved product page or approved export

```powershell
python -m src.collection.retailer_product_extract --retailer macys --html product.html --page-url 'https://www.macys.com/shop/product/watch?ID=781685' --output data/retailer-intake/macys.csv
python -m src.collection.retailer_product_extract --retailer jomashop --export approved-products.csv --output data/retailer-intake/jomashop.jsonl --format jsonl
```

Exports can be CSV, JSON or JSONL. Prefer explicit listing and variant IDs, source URL, seller, brand, model, manufacturer reference, retailer SKU and image URLs. A source-stated label still needs review before admission to the verified gallery or benchmark.

For an approved direct access route, the CLI also accepts `--url` or `--url-list` with `--fetch` and a configurable delay. It retrieves product pages and records linked image URLs. It does not traverse category pages or download image files.

In the November 29 live pilot, direct Jomashop requests returned an HTML shell and the Macy’s test request returned HTTP 403. JavaScript rendering recovered the product details and product image URLs for both. The pilot saved the rendered responses and downloaded only images tied to the sampled references, with URL, checksum and outcome in the local manifests. Raw files are under `data/retailer-intake/live-2026-11-29/`.

## SwissWatchExpo

Use the existing collector. This example replays saved pages without network access and writes a companion report of the listing outcomes.

```powershell
python -m src.collection.swisswatchexpo_products data/swe_milestone6/swe_pilot_urls.txt data/retailer-intake/swe-photo-links.csv --limit 8 --page-cache data/swe_milestone6/swe_pilot_pages --cached-only
```

## WF3 calibration and release policy

Use the exact runtime index and the same frozen listing frame for both runs. Keep `--pool-views` off: the local API compares the full and center-crop query views to each indexed photo and keeps the maximum similarity. Include `--detect` in both runs so the held-out scorecard measures the upload path.

```powershell
python -m src.training.watch_index --encoder clip-vit-base-patch16 --licensed-only --output models/watch_search_index.npz --report data/retailer-intake/watch-search-index-report.json --threads 4
python -m src.training.run_retailer_watch_benchmark --manifest data/retailer-intake/wf2-frame-2026-11-29/provisional-audited-split-v4.csv --report data/retailer-intake/wf2-frame-2026-11-29/provisional-audited-readiness-v4.json --index models/watch_search_index.npz --output data/retailer-intake/wf2-frame-2026-11-29/development.json --split development --detect
python -m src.training.run_retailer_watch_benchmark --manifest data/retailer-intake/wf2-frame-2026-11-29/provisional-audited-split-v4.csv --report data/retailer-intake/wf2-frame-2026-11-29/provisional-audited-readiness-v4.json --index models/watch_search_index.npz --output data/retailer-intake/wf2-frame-2026-11-29/heldout.json --split heldout --detect
python -m src.training.calibrate_watch_search --development data/retailer-intake/wf2-frame-2026-11-29/development.json --heldout data/retailer-intake/wf2-frame-2026-11-29/heldout.json --index models/watch_search_index.npz --source-access-report data/retailer-intake/wf2-frame-2026-11-29/source-access-approved.json --policy-output models/watch_result_policy.json --report-output data/retailer-intake/wf2-frame-2026-11-29/release-scorecard.json
```

The calibrator checks each run's checksum sidecar, split, shared frame and index, frozen-frame readiness, absence labels against the exact index, detector coverage, catalog coverage over every sampled active listing, scorecard targets and source rights. The source-access report must document local-storage, indexing and evaluation permission for all three retailers. The command always saves the scorecard. It writes `models/watch_result_policy.json` only when every quality and rights gate passes; configure `WATCH_RESULT_POLICY` to that file only after then. `--require-wilson-lower-bound` applies the stricter 95% Wilson precision bound during development calibration.

The November 29 frame v4 is provisional and not ready: Jomashop and Macy's have fewer than 30 model-scorable final groups, and the frame's readiness report is false. The command will refuse to create a runtime policy until a ready frame and source-specific use grants are available.

After a passing scorecard is produced, set `WATCH_INDEX=models/watch_search_index.npz` and `WATCH_RESULT_POLICY=models/watch_result_policy.json` before starting the API. Without the policy, local search fails closed and does not show an uncalibrated candidate.
