# Retail watch brand recognition plan

Replace the 100,000-photo target and 40,000-photo quota with a release target: correctly name the brand on **more than 90% of eligible retail watch listings** using one product photo per listing. No watch detected, no match, wrong brand, and service errors all count as misses. A correct brand earns credit even when the model or reference is unknown. Track detection and exact-reference accuracy separately.

## What we already have

- The P6 audit records 10,051 accepted SwissWatchExpo photos across 4,851 listings and 13 brands. That gives us a luxury baseline. Its historical photo target is a collection milestone. [P6 catalog audit](P6_COVERAGE.md)
- The local Bulova, Citizen, and Seiko manifests contain 1,416, 1,180, and 727 distinct nonempty SHA-256 values per brand across all manifest versions. These are byte-level counts before visual deduplication and label review. Keep the freshest usable record in each duplicate group. [Entry-level manifests](../../../../data/entry_level/)
- Local watch search already checks for a watch, embeds the full image and center crop, ranks catalog entries, and applies thresholds at brand, model, and reference levels. The recorded WatchID evaluator currently scores exact brand/reference pairs. Add brand-only scoring and reuse the existing runtime for the comparison. [Local search](../../../../src/engines/watch_search/local_search.py) · [Policy](../../../../src/engines/watch_search/policy.py) · [Recorded-results evaluator](../../../../src/evaluation/evaluate_broad_watch_search.py)
- Pretrained image-text models can score labels without local training examples. That makes zero-shot classification worth benchmarking alongside text recognition and retrieval. Retail watch accuracy needs its own measurement. [OpenAI CLIP](https://openai.com/index/clip/) · [SigLIP 2](https://arxiv.org/abs/2502.14786)

## 1. Measure what stores actually sell

The [December 6 brand gap ranking](BRAND_COVERAGE_RANKING.md) records the first catalog counts and compares them with the local runtime and experimental indexes.

Start with SwissWatchExpo for used luxury, Jomashop for a broader selection, Macy's for department-store and fashion watches, and a fourth broad retailer held out entirely from development. Add a Russian-watch specialist as a stress test and keep its results visible alongside the general retail score. Record the date, store, listing ID, brand and reference where available. Sample active wristwatch listings from each store's catalog across categories and page depth. Use brand fields or product titles for labels and manually check ambiguous entries and a random sample. Document missing images or unavailable listings to make sampling bias visible. Publish per-store brand shares, cumulative share of the most common brands, and which brands are represented in the gallery. [SwissWatchExpo catalog](https://www.swisswatchexpo.com/search/) · [Jomashop watch brands](https://www.jomashop.com/brands/watches)

WatchShop is a candidate for the fourth store. Confirm catalog access and permitted photo use for each source before committing it to the benchmark. If access is blocked, pick a store with a comparable mix and record the substitution before freezing the test. Prefer structured brand fields. Product titles can also mention the movement maker or a collaboration partner. [Macy's watch catalog](https://www.macys.com/shop/jewelry-watches/watches?id=239616) · [WatchShop catalog](https://www.watchshop.com/watches?dcp=2) · [Existing source routes](RETAILER_COLLECTION.md)

## 2. Freeze a benchmark

- Start with roughly 300 development listings and 1,200 final-test listings across four stores. These are pilot budgets. Keep the fourth store entirely out of tuning and gallery intake. Decide the source weights before testing. Use equal retailer weights by default. Add real traffic weights once available.
- Score the primary product image as the main benchmark. Keep side views, obscured dials, screenshots, non-watch products and unfamiliar brands as diagnostic slices. Record per-store scores and per-brand counts so a strong luxury score cannot hide weak Japanese, fashion or entry-level performance. Use the specialist slice to check Russian brands such as Vostok and Raketa when present.
- Keep duplicate and near-duplicate photos and listing groups together across gallery, development and test, including syndicated photos shared by stores. Allow independently photographed examples of the same reference in the main benchmark. Add a reference-disjoint slice to measure generalization to new models. Give the recognizer image pixels only. Keep titles, filenames, listing metadata and URLs for labeling and audit.
- For release, require more than 90% correct brands overall, at least 90% on each core retailer including the unseen store, and an overall 95% confidence interval with its lower bound above 90%. Estimate uncertainty with store-stratified resampling of independent listing groups. Report answered precision and answer rate too. For example, 90% precision on 80% of listings gives 72% correct brands overall. Grow the final sample if the interval is inconclusive.

## 3. Compare approaches before collecting in bulk

| Approach | What it tests |
| --- | --- |
| Existing local SigLIP retrieval | How far the current gallery and policy get on independent listings |
| Dial text recognition with brand aliases | How often readable dial text identifies a brand, including supported script and spelling variants |
| Zero-shot image-text scoring and a small classifier on frozen embeddings | Whether pretrained visual features identify brands when text is hard to read |
| Combined text and visual scores | Whether calibrated agreement improves correct answers and helps reject ambiguous queries |
| WatchID, if available | How an external provider performs on the same benchmark and denominator |

Run comparisons on development data, then calibrate thresholds there. Inspect wrong-brand and no-answer cases and tag missing brands, weak views, unreadable dials, lookalike watches and detector misses. Score the full upload path for the frozen final run. If a listing URL is supplied, extracting its brand metadata is a separate product path with its own score.

## 4. Collect according to measured misses

First deduplicate and index the usable existing photos. Then source missing brands and capture styles that account for the most development misses. Try batches of 25-50 distinct references per priority brand, with one clean dial view per reference and a second view only where useful. Prefer verified manufacturer or retailer labels over hand labeling each angle. Add more examples for recurring brand confusions, and fix detection, crop or text failures directly when those dominate.

Compare the same methods and development split at nested gallery sizes, such as 1,000, 3,000 and 10,000 distinct photos where available. Record the gain per batch, distinct references per brand, and cost. Stop expanding once the system clears the gates. If the curve flattens below target, inspect the remaining misses before funding more data or fine-tuning. If a final test drives a new training decision, use a fresh final holdout for the next release claim.
