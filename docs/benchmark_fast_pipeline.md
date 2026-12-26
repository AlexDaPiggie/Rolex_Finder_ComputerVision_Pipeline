# Fast pipeline: SigLIP2 B/16 256, no detector

Held-out accuracy (5-fold cross-validation split by photographer or website, mean of 2 training orders). Photos: 294 without Land/Sky: 294, 454 with Land-Dweller: 454, Sky-Dweller: 471. Sky-Dweller and Land-Dweller photos are mostly shop shots, so they are easier than the rest.

## Family

Sky weight 0 means no Sky-Dweller class. Chosen: sky weight 2, views full+centre.

| Sky weight | Views | Photos | Top-1 % | Top-3 % |
|---|---|---|---|---|
| 0 | full | 294 without Land/Sky | 90.0 | 96.4 |
| 0 | full | 454 with Land-Dweller | 93.3 | 97.7 |
| 0 | full+centre | 294 without Land/Sky | 91.3 | 97.6 |
| 0 | full+centre | 454 with Land-Dweller | 94.2 | 98.5 |
| 1 | full | 294 without Land/Sky | 89.1 | 96.6 |
| 1 | full | 454 with Land-Dweller | 92.3 | 97.8 |
| 1 | full | Sky-Dweller | 99.8 | 100.0 |
| 1 | full+centre | 294 without Land/Sky | 91.0 | 97.1 |
| 1 | full+centre | 454 with Land-Dweller | 93.9 | 97.9 |
| 1 | full+centre | Sky-Dweller | 99.6 | 100.0 |
| 2 | full | 294 without Land/Sky | 90.3 | 96.4 |
| 2 | full | 454 with Land-Dweller | 93.1 | 97.7 |
| 2 | full | Sky-Dweller | 99.8 | 100.0 |
| 2 | full+centre | 294 without Land/Sky | 90.8 | 97.3 |
| 2 | full+centre | 454 with Land-Dweller | 93.8 | 98.0 |
| 2 | full+centre | Sky-Dweller | 99.8 | 99.8 |
| 4 | full | 294 without Land/Sky | 90.3 | 96.4 |
| 4 | full | 454 with Land-Dweller | 93.1 | 97.7 |
| 4 | full | Sky-Dweller | 99.8 | 100.0 |
| 4 | full+centre | 294 without Land/Sky | 91.2 | 97.1 |
| 4 | full+centre | 454 with Land-Dweller | 94.1 | 97.9 |
| 4 | full+centre | Sky-Dweller | 99.8 | 99.8 |

## Per family (chosen settings)

| Family | Photos | Top-1 % |
|---|---|---|
| sky_dweller | 471 | 100 |
| land_dweller | 160 | 99 |
| datejust | 54 | 85 |
| submariner | 45 | 89 |
| daytona | 40 | 98 |
| gmt_master | 31 | 100 |
| sea_dweller | 31 | 90 |
| explorer | 28 | 96 |
| oyster_perpetual | 15 | 100 |
| milgauss | 13 | 85 |
| president | 12 | 75 |
| airking | 7 | 86 |
| cellini | 6 | 100 |
| yacht_master | 6 | 83 |
| turn_o_graph | 5 | 80 |
| oysterquartz | 1 | 100 |

## Variant

All 154 variants with a reference are ranked at once (102 references are a single site photo). 31 hand-labelled real photos; 9 of them can only be found through a single site photo. Family weight 4.0 is used (experiments/scripts/family_from_variant.py). Today's pipeline: top-1 15, top-3 27.

| Family weight | Real top-1 | Real top-3 |
|---|---|---|
| 0.0 | 15 | 20 |
| 0.25 | 15 | 20 |
| 0.5 | 15 | 20 |
| 1.0 | 15 | 20 |
| 2.0 | 15 | 20 |
| 4.0 (chosen) | 15 | 20 |

## Watch check (replaces the detector's 'no watch')

The cut-off keeps 925 of 925 watch photos and rejects 35 of 38 photos labelled non-watch or unclear. The cut-off was checked on these same photos.
