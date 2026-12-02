# Google Cloud Vision labeling pilot

The pilot saved all 55 responses. The cases included 28 catalog gaps and 27 proposed controls. Nine controls have source-reviewed labels.

| Web Detection result | Catalog gaps (28) | Proposed controls (27) |
| --- | ---: | ---: |
| Visually similar images | 28 | 27 |
| At least one page returned | 16 | 20 |
| At least one page reported with a full image match | 10 | 13 |
| New exact references accepted through the pilot | 0 | — |

The returned full image matches included unrelated retail pages, copies of the original Wikimedia entry, and articles without the complete reference. No returned page reviewed for the gaps both tied the photo to a complete reference and met the pilot's manufacturer or original dealer evidence rule. There were zero WatchID responses, so the report records the paired accuracy comparison as untested.

Examples:

- The MoonSwatch photo is a display of 11 watches. It should be excluded from automatic single-reference labeling. [Original photo and description](https://commons.wikimedia.org/wiki/File:MoonSwatchParisLouvre.jpg)
- Google found the original Casio photo, which identifies the watch as MTD-1060 and also mentions 5071. Returned page titles included the conflicting MTD-1069. Keep MTD-1060 as a model lead and verify the full reference before accepting it. [Original Casio photo](https://commons.wikimedia.org/wiki/File:Casio._5071_MTD_1060._Face.jpg)
- Google returned no matching pages for either Seiko SUR450P1 photo. The filenames identify a promising candidate, and Seiko lists the model. This is a separate metadata lead. [Seiko product page](https://www.seikowatches.com/sg-en/products/discovermore/sur450)

The first four calls used public image URLs, and the resumed batch used local images re-encoded for the request. This pilot measures the practical output of the run. It cannot compare those two input methods because the same cases were not processed both ways.

Use manufacturer and licensed dealer metadata as the main label source for a larger dataset. Keep Google Web Detection as supporting evidence when it finds the original source. See [current milestone status](STATUS.md) for the next step.
