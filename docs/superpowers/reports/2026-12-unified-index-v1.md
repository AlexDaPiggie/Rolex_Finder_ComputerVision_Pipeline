# Unified index v1 - status

Status: NOT RUN. No data was collected, no index built, no evaluation done. No precision or coverage numbers exist yet.

Code for the pipeline is done (plan tasks 1-5, 7, 8). This file is the runbook for task 6.

## Runbook

1. Brand quotas: put listing counts per brand in a CSV (`brand,listings`), then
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
