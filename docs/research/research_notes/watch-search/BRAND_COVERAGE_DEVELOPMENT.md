# Brand coverage development comparison

December 6, 2026. This comparison uses previously saved, reviewed primary product photos. The fourth retailer was kept entirely held out. The available reviewed SwissWatchExpo batch was already assigned to the provisional final test or gallery, so the comparison uses Jomashop and Macy's.

## Development sample

Started with 24 reviewed listings from the November 29 route pilot. Verified the saved query SHA-256 hashes. Compared normalized listing URLs, SHA-256 and 64-bit perceptual hashes against 7,808 unique local gallery files across both indexes. Excluded one Macy's listing with possible photo overlap at a perceptual hash distance of four bits or less. The same 23 listings went into both runs, one photo per listing. [Audit and rerun scripts](../../../../data/retailer-intake/wf2-frame-2026-11-29/brand-coverage-development-2026-12-06/)

Both runs use the existing CPU detector, CLIP ViT-B/16 encoder and runtime retrieval rule. Each reference takes its highest similarity across the full image and center crop. Scoring counts detector misses and errors as misses. The default API policy file is absent locally, so the measured results are detector-gated candidate ranks before policy thresholds. [Benchmark runner](../../../../src/evaluation/run_retailer_watch_benchmark.py) · [Runtime search](../../../../src/engines/watch_search/local_search.py)

## Results

| Metric | Default, 24 gallery rows | Experimental v2, 7,808 gallery rows |
| --- | ---: | ---: |
| Correct brand at rank one | 1/23 (4.3%) | 6/23 (26.1%) |
| Jomashop correct brand at rank one | 0/12 | 2/12 |
| Macy's correct brand at rank one | 1/11 | 4/11 |
| True brand represented in gallery | 5/23 | 11/23 |
| True brand among top five references | 4/23 | 7/23 |
| Correct brand at rank one on reference-disjoint listings | 0/12 | 3/12 |
| Correct exact reference at rank one, where labeled | 0/12 | 0/12 |
| Watches detected | 23/23 | 23/23 |
| Detector or ranking errors | 0 | 0 |

The experimental gallery fixed five brand misses and kept the one default hit. Twelve of its 17 misses had an absent brand. The other five were Fossil (2) and Seiko (3), both already indexed. Bulova was 2/2, Tissot 1/1 and Michael Kors 1/1. Cartier, Breitling and Patek Philippe had no cases in this development slice. [Paired scores and per-brand counts](../../../../data/retailer-intake/wf2-frame-2026-11-29/brand-coverage-development-2026-12-06/summary.json)

This small route pilot measures direction on the known listings. It has one Invicta miss and zero Longines, DKNY or Guess cases. Collection order therefore relies mostly on the catalog evidence below. [Audited listing manifest](../../../../data/retailer-intake/wf2-frame-2026-11-29/brand-coverage-development-2026-12-06/audited-development.csv)

## Collection priorities

- **Invicta first.** It has zero rows in both indexes. It stays ahead of the other new-brand candidates even using the lower Jomashop snapshot of 278 listings, versus 1,185 on another indexed page. Macy's recorded 934 in the original snapshot. [Jomashop first page](https://www.jomashop.com/invicta.html) · [Jomashop page 12](https://www.jomashop.com/invicta.html?p=12) · [Macy's Invicta](https://www.macys.com/shop/brands/invicta?id=396929)
- **Longines is provisionally second.** It also has zero rows in both indexes. Jomashop indexed 2,571 results, close to the ranking's 2,567, and Macy's recorded 157. Under the ranking's original denominators and Macy's counts, Longines needs about 2,025 eligible Jomashop listings to stay ahead of DKNY if DKNY has 31. Treat that as a sensitivity check using catalog proxies. [Jomashop Longines](https://www.jomashop.com/longines-watches.html) · [Macy's Longines](https://www.macys.com/shop/brands/longines?id=57435)
- **Check DKNY before locking the second batch.** Macy's counts put it ahead of Longines there, 561 versus 157. Guess follows at 447. Jomashop indexed 31 DKNY and 17 Guess listings. All four brands have priced listings on both stores, but eligible in-stock totals remain unverified. [Coverage ranking](BRAND_COVERAGE_RANKING.md) · [Jomashop DKNY](https://www.jomashop.com/dkny-watches.html) · [Jomashop Guess](https://www.jomashop.com/guess-watches.html) · [Macy's DKNY](https://www.macys.com/shop/jewelry-watches/watches/Brand/DKNY?id=239616) · [Macy's Guess](https://www.macys.com/shop/brands/guess/guess-watches?id=57371)

Start with 25-50 distinct Invicta references from a source that grants image use. Confirm eligible counts for Longines and DKNY, then measure the gain from adding each batch against separate development photos. The public Jomashop and Macy's site terms do not supply a benchmark photo grant. This run used existing local images and did not download new product photos. [Collection plan](BRAND_COVERAGE_PLAN.md) · [Jomashop terms](https://help.jomashop.com/hc/en-us/articles/11923120092571-Terms-Conditions) · [Macy's terms](https://www.macys.com/customer-service/articles/legal-notice)

## Eligibility follow-up

An eligible spot check required a wristwatch listing, a primary product photo and an active purchase control. Four Macy's product pages passed, two per brand. Its matched watch-category pages displayed 500+ DKNY and 164 Longines listings. The spot check confirms availability for those four listings only. [DKNY category](https://www.macys.com/shop/jewelry-watches/watches/Brand/DKNY?id=239616) · [Longines category](https://www.macys.com/shop/jewelry-watches/watches/Brand/Longines?id=239616) · [DKNY 26135810](https://www.macys.com/shop/product/dkny-womens-blue-dial-crystal-dial-markers-crystal-bezel-stainless-steel-bracelet-watch-30mm?ID=26135810) · [DKNY 22106438](https://www.macys.com/shop/product/dkny-womens-uptown-two-tone-stainless-steel-bracelet-watch-36mm?ID=22106438) · [Longines 5428355](https://www.macys.com/shop/product/longines-mens-swiss-automatic-hydroconquest-stainless-steel-bracelet-watch-44mm?ID=5428355) · [Longines 4618794](https://www.macys.com/shop/product/longines-womens-swiss-dolcevita-stainless-steel-bracelet-watch-21x32mm?ID=4618794)

Jomashop indexed purchase controls and images for Longines L37424966 and DKNY DK1L078M0015. Its deeper Longines pages contain out-of-stock listings in the same roughly 2,570-result total. The live DKNY category returned a JavaScript gate. This evidence leaves the eligible cross-store ordering unresolved. The earlier threshold of about 2,025 eligible Longines listings is conditional on the original retailer totals and Macy's facet counts. Keep DKNY and Longines in contention for the second batch. [Longines product](https://www.jomashop.com/longines-watch-l37424966.html) · [DKNY product](https://www.jomashop.com/dkny-fashion-silver-tone-dial-ladies-watch-dk1l078m0015.html) · [Longines page 20](https://www.jomashop.com/longines-watches.html?p=20) · [Longines page 40](https://www.jomashop.com/longines-watches.html?p=40) · [DKNY category](https://www.jomashop.com/dkny-watches.html)

## Invicta starter intake

Staged four publisher-served photos, one per known reference. The local manifest records URLs, credit, license, dimensions and hashes. The photos are separate from both benchmark indexes. The fourth retailer stayed entirely held out. [Local intake manifest](../../../../data/retailer-intake/brand-coverage-invicta-2026-12-06/manifest.csv)

| Reference | Photo | Credit and license |
| --- | --- | --- |
| 8926 | Clean dial view | Stefan Bellini, CC0 1.0. [Commons source](https://commons.wikimedia.org/wiki/File:Invicta_Mens_Automatic_Pro_Diver_Watch_8926.jpg) |
| 8926C | Single watch with dial visible | Bill Bradford, CC BY 2.0. [Flickr source](https://www.flickr.com/photos/mrbill/2419156535/) |
| 23678 | Angled view with readable dial | puuikibeach, CC BY 2.0. [Flickr source](https://www.flickr.com/photos/puuikibeach/47633619001/) |
| 0987 | Watch in branded box, useful as a diagnostic view | Gagecorp, CC BY-SA 3.0. [Commons source](https://commons.wikimedia.org/wiki/File:Invicta_watch_with_display_box.JPG) |

The starter intake fills four of the target 25-50 distinct references. Three are Pro Diver variants, and one is a Corduba shown in its box. A larger batch still needs independently shot, reference-labeled photos with reuse grants and broader model coverage.
