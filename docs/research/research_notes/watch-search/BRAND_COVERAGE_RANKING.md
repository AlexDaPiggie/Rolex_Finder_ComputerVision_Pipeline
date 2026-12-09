# Missing watch brands by retailer

Snapshot checked December 6, 2026. **Cartier, Invicta, Breitling, Patek Philippe and Longines** lead the provisional ranking. Cartier, Breitling and Patek Philippe already have hundreds of indexed photos in the experimental gallery. **Invicta and Longines** are the highest-ranked brands with zero rows in that gallery. DKNY and Guess are the largest additional Macy's gaps with unverified Jomashop counts.

## Coverage baseline

- The default local index, `models/watch_search_index.npz`, has 24 photo rows across Casio (10), Omega (6), Seiko (4), Rolex (2) and Citizen (2). SHA-256 `d5761c83db188286be03cff72880481b1b5d599902af359ebf13998f1a497c68`. The ranking measures missing labels relative to that file. [Default index setting](../../../../src/config.py)
- The local November 29 experimental broader gallery v2 has 7,808 rows across 20 brands. The last gallery column shows rows already indexed there. Rows count photos. Bulova also has a separate raw inventory of 1,416 distinct byte hashes to audit before sourcing more. [Coverage plan](BRAND_COVERAGE_PLAN.md) · [P6 gallery audit](P6_COVERAGE.md)
- SwissWatchExpo returned 2,411 in-stock matches. The 41 brand-specific in-stock routes summed to the same total. Rolex and Omega account for 1,310/2,411 (54.3%). The experimental gallery includes another 1,020/2,411 (42.3%) by brand label, for a combined 96.6% label coverage ceiling on this snapshot. [In-stock catalog](https://www.swisswatchexpo.com/watches/in-stock/1/)

## Provisional ranking

Score is the sum of each observed brand count divided by its retailer's catalog total, divided by three, in percentage points. A question mark marks an unverified count and contributes zero to the score. This puts brands with incomplete evidence lower in the ranking. The table shows the 31 highest scores among the brands checked.

- SwissWatchExpo counts use the in-stock filter. Zero means no in-stock matches or no brand in the reconciled filter list. [In-stock catalog](https://www.swisswatchexpo.com/watches/in-stock/1/)
- Macy's counts come from the 141 brand facets in the Watches department's embedded page data. Their sum matches the department total of 9,919. Pre-Owned Cartier maps to Cartier. Keep GV2 separate from Gevril pending dial-label review. The department includes accessories and smartwatches, so the denominator still needs eligibility screening. [Watches department](https://www.macys.com/shop/jewelry-watches/watches?id=239616)
- Jomashop's Watches page showed 48,960 results. Brand-specific counts come from live pages and recent indexed page snapshots. They may include sold-out and preorder listings, and page snapshots can differ. The Jomashop contribution is a catalog proxy. These scores do not estimate brand accuracy or eligible listing share. [Watches catalog](https://www.jomashop.com/watches.html)

| Rank | Brand | SwissWatchExpo in stock | Jomashop results | Macy's results | Experimental gallery photos | Score |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Cartier | [409](https://www.swisswatchexpo.com/watches/cartier/in-stock/1/) | [1,264](https://www.jomashop.com/cartier.html?department=Watches) | 17 | 988 | 6.57 |
| 2 | Invicta | 0 | [1,156](https://www.jomashop.com/invicta.html) | 934 | 0 | 3.93 |
| 3 | Breitling | [90](https://www.swisswatchexpo.com/watches/breitling/in-stock/1/) | [3,310](https://www.jomashop.com/breitling-watches.html) | 0 | 220 | 3.50 |
| 4 | Patek Philippe | [172](https://www.swisswatchexpo.com/watches/patek-philippe/in-stock/1/) | ? | 0 | 676 | 2.38 |
| 5 | Longines | 0 | [2,567](https://www.jomashop.com/longines-watches.html) | 157 | 0 | 2.28 |
| 6 | DKNY | 0 | ? | 561 | 0 | 1.89 |
| 7 | Guess | 0 | ? | 447 | 0 | 1.50 |
| 8 | Tissot | 0 | [325](https://www.jomashop.com/tissot.html) | 381 | 3 | 1.50 |
| 9 | Fossil | 0 | [233](https://www.jomashop.com/fossilwatches.html) | 300 | 3 | 1.17 |
| 10 | Movado | 0 | [147](https://www.jomashop.com/movado-watches.html) | 313 | 0 | 1.15 |
| 11 | Bulova | 0 | [176](https://www.jomashop.com/bulova-watches.html) | 296 | 3 | 1.11 |
| 12 | Gevril | 0 | ? | 321 | 0 | 1.08 |
| 13 | Raymond Weil | 0 | [1,075](https://www.jomashop.com/raymond-weil-watches.html?p=2) | 101 | 0 | 1.07 |
| 14 | Panerai | [77](https://www.swisswatchexpo.com/watches/panerai/in-stock/1/) | ? | 0 | 671 | 1.06 |
| 15 | Hamilton | 0 | [1,079](https://www.jomashop.com/hamilton.html) | 86 | 0 | 1.02 |
| 16 | Michael Kors | 0 | [155](https://www.jomashop.com/michael-kors.html?department=Watches) | 268 | 3 | 1.01 |
| 17 | Mido | 0 | [734](https://www.jomashop.com/mido-watches.html) | 134 | 0 | 0.95 |
| 18 | GV2 by Gevril | 0 | ? | 281 | 0 | 0.94 |
| 19 | TAG Heuer | [32](https://www.swisswatchexpo.com/watches/tag-heuer/in-stock/1/) | [711](https://www.jomashop.com/tag-heuer-watches.html) | 0 | 707 | 0.93 |
| 20 | Audemars Piguet | [66](https://www.swisswatchexpo.com/watches/audemars-piguet/in-stock/1/) | ? | 0 | 632 | 0.91 |
| 21 | Stuhrling | 0 | [483](https://www.jomashop.com/stuhrling-original-watches.html) | 173 | 0 | 0.91 |
| 22 | Frederique Constant | 0 | [908](https://www.jomashop.com/frederique-constant-watches.html) | 76 | 0 | 0.87 |
| 23 | Tudor | [18](https://www.swisswatchexpo.com/watches/tudor/in-stock/1/) | [845](https://www.jomashop.com/tudor-watches.html?p=8) | 0 | 221 | 0.82 |
| 24 | Oris | 0 | [1,199](https://www.jomashop.com/oriswatches.html?p=2) | 0 | 0 | 0.82 |
| 25 | IWC | [56](https://www.swisswatchexpo.com/watches/iwc/in-stock/1/) | ? | 0 | 712 | 0.77 |
| 26 | Jaeger-LeCoultre | [55](https://www.swisswatchexpo.com/watches/jaeger-lecoultre/in-stock/1/) | ? | 0 | 783 | 0.76 |
| 27 | Peugeot | 0 | ? | 191 | 0 | 0.64 |
| 28 | Timex | 0 | [198](https://www.jomashop.com/timex-watches.html) | 150 | 0 | 0.64 |
| 29 | Coach | 0 | [1](https://www.jomashop.com/coach-watches.html) | 186 | 0 | 0.63 |
| 30 | Vacheron Constantin | [45](https://www.swisswatchexpo.com/watches/vacheron-constantin/in-stock/1/) | ? | 0 | 388 | 0.62 |
| 31 | Anne Klein | 0 | ? | 175 | 0 | 0.59 |

Among SwissWatchExpo brands absent from both indexes, the in-stock order is Zenith (30), Blancpain (15), Breguet (8), Glashütte (7), A. Lange & Söhne (6), Piaget (6), Baume & Mercier (4), Bell & Ross (4) and Bvlgari (1). Together they account for 81/2,411 (3.4%). [In-stock brand catalog](https://www.swisswatchexpo.com/watches/in-stock/1/)

## First development batches

1. Evaluate the existing Cartier, Breitling and Patek Philippe rows on independent listings before collecting for them.
2. Verify Invicta and Longines active listing counts and available image rights. They lead the new-brand shortlist across Jomashop and Macy's. Check DKNY and Guess next, particularly on Macy's. Use the plan's 25-50 distinct references per brand when the development misses justify a batch.
3. Audit existing Bulova assets and measure Tissot, Fossil and Michael Kors with their current three photos per brand. Use Zenith and Blancpain as the first SwissWatchExpo additions if that retailer still falls short.
4. Replace catalog proxies with eligible listing counts. Sample throughout catalog depth, deduplicate by retailer listing ID, exclude accessories, and record availability and primary-image usability. Use the held-out retailer only after the ranking and development work are frozen. [Coverage plan](BRAND_COVERAGE_PLAN.md)
