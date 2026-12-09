# Multi-brand Watch Finder implementation plan

The [retail brand recognition plan](BRAND_COVERAGE_PLAN.md) replaces the fixed photo quotas with a cross-retailer brand accuracy target. Earlier milestones record the original reference-search work.

## Approved direction and proposed roadmap

On November 29, 2026, the user approved the retailer set and scorecard with a single-candidate result, directed collection from accessible shop pages, and authorized continuing through the agreed scope. Follow the [approved brief](../../docs/SPEC.md). Earlier P-series plans below are historical evidence.

A shopper pastes a watch photo. The local system finds the primary watch, searches the catalog and checks the strongest candidate. It shows one match at the level supported by held-out results, with a source and any cleared supporting photo. If no label clears its threshold, the shopper sees a no-match message. Existing Rolex mode stays available.

| Milestone | Visible result | Depends on | Pass conditions |
| --- | --- | --- | --- |
| WF1 — Confirm sources and benchmark design | Source inventory and reproducible sampling protocol | Approved brief and WF1 authorization | Each retailer has a documented feasible route or a specific blocker and proposed substitute for approval. The protocol covers denominators, split isolation, rights, metrics and CPU measurements. |
| WF2 — Baseline coverage and search | Versioned catalog and CPU calibration report with gaps by retailer and brand | WF1 and usable data routes | Audit provenance and duplicate groups, reproduce the saved baseline where practical, and measure the new baseline on development data. Freeze the final test before tuning. Prioritize additions by measured gaps. |
| WF3 — Return one candidate | Working paste, upload and drop flow on local CPU | WF2 catalog and calibration | The API and UI return zero or one candidate for ordinary uploads, near twins and unknowns. Check supported label fallback, source and photo agreement, invalid input, service failure and the existing Rolex flow. |
| WF4 — Measure release readiness | Held-out retailer scorecard and release decision | WF3 and frozen independent test | Run the full upload path and meet the approved coverage, quality, detection and unknown checks. Record CPU latency, throughput, memory and index size. Verify the cleared demo package if prepared for release. |

### WF1 checks for authorization

- Review SwissWatchExpo, Jomashop and Macy’s first-party access routes. Record the listing identifiers, model and reference fields, image source, terms, credential or approval requirements and permitted uses. Screen alternatives across the same retail segments and catalog sources for Japanese, fashion and specialist watches.
- Specify the active-listing sampling frame, selection rules, ground-truth labels, negative examples and duplicate grouping across sources. Document how to keep inaccessible listings visible and how the upload-to-result scorecard will be reproduced on CPU.
- Cross-check the protocol against the brief and the saved catalog and benchmark. Produce a source-by-source decision with evidence. If a source requires a material decision, identify the exact permission, credential or substitute needed. A feasibility decision can be delivered while data access remains pending.
- Scope WF1 to documentation and public source verification. Collection, external outreach and implementation require their own authorization as applicable.

## Historical P-series plan

### Goal and release criteria

Keep the existing Rolex scan available. Add watch search to the same paste, upload and drag-and-drop flow. Show the brand, model, candidate reference and correctly attributed photo together. A similar-looking catalog entry is a candidate. Reserve any likely-exact verdict for a calibrated system with independent test data.

## Build order

1. **Curate the pilot catalog.** Import Rolex reference photos with traceable attribution. Add a small set of independently identified Omega, Seiko, Casio and Citizen references using local, licensed source photos where available. Store a stable key per reference/configuration, the reference as printed, source records, asset provenance and photographer. Keep different references and configurations distinct. Preserve case, dial or bracelet details when known. Flag weakly labeled records for review before expanding toward 300–500 references.
2. **Build global image retrieval.** Use full and center-cropped views with the existing SigLIP 2 image tower. Compare every indexed reference and aggregate by reference/configuration. Keep any offline fallback separate from the SigLIP vector space and identify its encoder in results. Keep verified photo identity together with each embedding. Extend the index by adding catalog records, without retraining a classifier. Expose an independent multipart `POST /identify` endpoint.
3. **Connect the UI.** Use the same paste box and show the top candidate photos, references and provenance. Preserve an explicit Rolex mode and its existing API contract. Present no-match and search-unavailable states. Use separate wording for approximate matches and verified reference photo labels.
4. **Verify the pilot.** Test cross-brand ranking, configuration and photo provenance, invalid uploads, unknowns and lifecycle compatibility. Run the real image path on available held-out samples. Record the encoder, corpus counts, Recall@1/5 and unknown behavior. Keep image-level smoke checks separate from independent evaluation. Keep catalog assets, result contracts and build commands reproducible.
5. **Expand and calibrate.** Build a photographer/listing-grouped holdout with near twins, rotated wrist shots, screenshots and out-of-catalog watches. Compare SigLIP 2 with an independent encoder and ablate OCR and local matching on the same split. Establish a precision/coverage curve before exposing likely-exact verdicts. Add provider-backed price history through stable reference IDs after recognition is independently measured.

## Validation gates

- The photo and source always come from the same reference/configuration selected by retrieval.
- Distinct references remain distinct, including punctuation with semantic meaning such as `6536/1`.
- Each reported experiment states what was indexed, how query photos were split, and what inference backend was used.
- First release gate is a reproducible pilot and verified upload flow. Broad exact-reference coverage and proven accuracy require additional catalog and benchmark data.

## P4. Reach 10,000 photos and compare search

1. Prioritize brands other than Rolex. Start with retailer brand catalogs that link photos to an exact Model Number on the product page. Rotate through brands as batches are collected. Check the photo's stock number and saved file. Screen for duplicate links, duplicate files and near copies before visual review.
2. Add passing photos to a private reviewed manifest. Reach 10,000 distinct photos across different brands with exact, source-backed labels. Record each source's reuse status and admit private research photos with unconfirmed reuse status. Report photos, listings, exact references, and coverage by brand. Track recovery yield and review effort to estimate the remaining work.
3. Reproduce P3's CLIP baseline on its original gallery and held-out listings. Compare it with averaging the full and cropped views before ranking. Report exact top-1 and top-5, handling of absent references, local search time, and index size. Keep these repeated-test results separate from any future independent accuracy claim.
4. Once an expanded gallery is ready, repeat the comparison while holding out the same query listings and keeping absent reference labels out of the gallery. Screen new gallery photos for copies of the fixed queries. Record the gallery and query counts for each run.

## P5. Ship a portfolio demo

**Handoff for the implementation session.** Build P5 in the existing React and FastAPI app. Start by checking the current Git state and preserve other work in the checkout. P4 is ready for review in the status file. Use its saved reports as evidence for the case study. P5 ends with a verified, release-ready demo and a handoff. Publish only when a deployment target and launch are approved. P6 data collection and P7 price history are outside this milestone.

**User flow.** A visitor pastes a watch photo or selects a clearly labeled sample. The app searches a reviewed demo catalog and shows up to five candidates with the brand, model, full reference, photo attribution, and source. The reference and photo must come from the same catalog record. For a poor match, the app says it could not find a strong match. All returned results are candidates. Keep local search as the default and preserve the existing Rolex-only flow where it can be served with cleared assets.

### P5.1. Build a safe demo package

- Start with `src/identify/watch_catalog.json`, `src/training/watch_index.py`, and the existing test photos. Create a small list of approved demo assets. For every image, record its file or URL, source, creator or credit, and license or other evidence that supports public display. Use cleared photos for samples, result cards, thumbnails, and case-study illustrations.
- Review both frontend files and backend index rows. The `--licensed-only` switch selects the local catalog photos, but the release check must validate every asset on the list. Check the actual Vite build output, because static files in `front_end/public` can ship even when the page never uses them. Keep the large private research gallery, retailer copies without public-display clearance, and their index out of both release packages. Block any accidental reference to an uncleared external image, including through the legacy Rolex results. If a result has no cleared photo, leave the image area empty and keep its text.
- Build the demo index with the existing encoder using only the reviewed catalog. Record its encoder, input list, coverage, and build command. Use the existing ranking method as the first release candidate. Averaged views can be used if the existing query and index code can apply them consistently and a demo check shows a benefit. Keep the P4 research results tied to the P4 gallery and frozen test.

**Done when:** The published-build asset list and candidate image URLs match the approved list. The index loads from a clean demo build and reports its real brand, reference, and image counts.

### P5.2. Wire the upload and result flow

- Reuse `front_end/src/pages/Home.jsx`, `UploadBox`, `front_end/src/components/Prediction/WatchMatches.jsx`, and `src/api/watch_search.py`. Try the current flow before changing it. Keep paste, upload, drag and drop, and sample selection on the same path. Keep full reference strings such as `126610LN` and `6536/1`.
- Use the existing multipart `POST /identify` and `GET /health`. Set `VITE_WATCH_API_URL`, `WATCH_ORIGINS`, and `WATCH_INDEX` for the demo environment. Keep the external WatchID mode disabled in the demo. Show clear messages for an invalid photo, a slow or offline service, and a search with no strong match. Test a second search submitted before the first one finishes. The older result must not replace the newer one.
- Keep the current candidate wording. P4's cutoff returned candidates for all 25 absent references. Do not treat that cutoff as a confidence guarantee. Exercise the empty-result state with a controlled test response. If real unknown inputs still return candidates, document the behavior. Any new cutoff must be checked on separate validation photos before it is used.

**Done when:** A visitor can get real results from the demo backend, understand an error, and retry. Each candidate's label and photo agree. The Rolex-only controls and results still work where enabled.

### P5.3. Write the case study

- Explain what one upload does, how the source-backed dataset was built, and why photos from the same listing were kept together when testing. State the demo catalog coverage separately from the private research dataset.
- Report P4's **10,051 photos, 2,358 exact references, and 13 brands**. On the same 140 known-reference queries, exact first-result accuracy rose from **41.4% to 50.7%**. The exact reference appeared in the first five results **73.6%** and **80.0%** of the time, respectively. Note that **138 of the 140** known queries were Rolex and that both methods rejected **0 of 25** absent-reference queries. Link to the saved evidence or include a compact public-safe results table.
- Include one example that works and one that explains a limitation, using cleared images or text. Add instructions for running the demo locally and configuring the frontend and backend.

**Done when:** A reader can tell what each number measures, what the demo can search, and where the evidence is limited.

### P5.4. Verify and hand off

- Run the relevant collection, search, and API tests with `python -m pytest`. Run `npm --prefix front_end run lint` and `npm --prefix front_end run build`. Record commands, results, and existing failures separately from changes introduced in P5.
- Start the real API and frontend. Test an indexed Rolex, a supported other brand, an out-of-catalog watch, invalid input, the offline state, and a retry. Verify paste and upload, then check desktop and phone widths with keyboard navigation. For the out-of-catalog photo, record what the real search returns and verify the wording does not claim an exact identification.
- Save the demo index coverage, asset check, smoke-test results, and screenshots or a short recording. Provide the preview address if one is available. Capture the exact version tested. If a planned check is blocked, say which check, why, and what is needed to finish it.

**Ready for review when:** The package passes the asset check, the upload works with the real backend, and the case study matches the saved evidence. Update `STATUS.md` with the state and evidence. The user's acceptance and any public launch are separate decisions.

## P6. Scale the audited catalog to 100,000 photos

Start from the frozen 10,051-photo P6-v1 catalog. The sold-archive pilot accepted 316 photos from 180 processed listings and found 37 new reference pairs. Those photos are still in a standalone batch. The audited catalog needs 14,949 more photos to reach the 25,000 checkpoint and 89,949 more to reach the original P6 target.

### P6.1. Measure how much new inventory is available

- Build a stock-ID inventory from SwissWatchExpo sold archive cards. Sample across page ages and brands, then check adjacent pages for repeats. Deduplicate against P6-v1, both pilots, and each other. Record pages attempted, inaccessible pages, card counts, unique stock IDs, and how many are genuinely new. Keep archive asset IDs separate from listing stock IDs.
- Process a fresh batch of 100–200 unique leads across those groups. Report yield by group and count every processed lead, including missing labels and failed checks. Use the corrected P4 yield (8,853 photos / 7,604 processed leads) as a historical comparison. Use measured archive yield and deduplicated inventory for forecasts. Show a conservative case alongside the observed rate.
- Check additional sources in parallel for archive depth, full references, stable listing IDs, linked photos, and reuse evidence. If a promising source needs permission or an export, prepare the request for review. Record what each source can credibly add.

**Done when** the report gives a go/no-go for 25,000, with enough evidence to estimate how many new, usable photos each source can supply. If supply falls short, specify the shortfall and the source dependency. Theoretical page capacity alone does not establish supply.

### P6.2. Verify exact labels and measure review effort

- Follow one listing from archive card to product page to photo. Require a matched stock ID and a full manufacturer reference from the listing or another record explicitly tied to that stock ID. Save the raw label, normalized reference, evidence location, and decision. For Breitling stocks 85524 and 85528, check any same-stock paperwork or dealer record for the suffix. Keep the photos held if the evidence still gives only `UB2010` or `UB2030`.
- Check image links, file checksums, and exact duplicates against the catalog and current batch. Hold possible near copies for review. Use the image screen to prioritize review. The pilot screen found only 37 of 316 manually accepted photos, so do not use its output to reject photos automatically. Compare any revised screen against manual decisions across brands, angles, and score bands before using it to make acceptance or rejection decisions.
- Time discovery, page checks, downloads, visual review, duplicate decisions, and rework. Record dropped and held items by reason. Report minutes per processed listing and per accepted photo. Keep contact-sheet review time visible within the end-to-end total.

#### P6.2 closeout

1. **Correct the visual decision for stock 63626.** Change the decision for photo SHA-256 `039df3226d204f4cc566f696d19546086e10446a99e756f99f2dfb7ee73581f7` in `p6_2/review/manual_decisions.csv` to reject, with caseback and no usable dial as the reason. Keep the file as evidence. Rebuild the decisions and accepted manifest from saved intake, rerun the verifier, and confirm that the hash is absent from the accepted manifest. Expect 567 accepted photos if this is the only change. Reconcile the counts, confirm a second rebuild gives the same checksum, and verify all eight protected checksums.
2. **Run a fresh timed pilot.** Target 30–50 previously unprocessed sold-archive listings across the existing brand and archive-age groups, using the same approved source route and corrected label rules. Save the selection before reviewing the photos. Start the clock at discovery and record both elapsed time and hands-on review time, identifying whether review was human or assistant-led. For each stage, log discovery, product-page and full-reference checks, photo downloads and validation, duplicate screening and adjudication, contact-sheet preparation, first-pass visual decisions, and rework. For duplicate decisions, compare any flagged pair side by side or record a hold. Record zero with an explanation for work that does not occur. Record interruptions, retries, and overlapping stages so the total reflects actual wall time.
3. **Reconcile the evidence and update the forecast.** Save the timed batch separately under `data/swe_milestone6/p6_2/`. For each accepted photo, preserve the archive stock ID, matched product page, full reference, gallery URL, file checksum, and review decision. Verify the new batch against the protected catalog and the standalone pilots. Report the timed batch's processed listings, accepted photos, and holds. Use all processed listings when calculating yield and report elapsed and hands-on minutes per listing and per accepted photo. Update the 25,000-photo forecast with the measured rate and state the limits of the small sample. Record the corrected manifest and timing results in the P6.2 report and status.

**Done when** the caseback is excluded, both manifests can be verified from saved inputs, every accepted photo has traceable exact-label and visual evidence, and the forecast uses a complete measured run. The cached 32-photo replay remains a comparison. If fresh source access is blocked, record the failure and keep the timing check open. Catalog merging and the 25,000-photo expansion decision belong to P6.3.

**Execution handoff.** Run the two commands below from the repository root after correcting the manual decision. They use the saved pilot intake and preserve the original raw evidence. Compare the accepted manifest checksum before and after a second run.

```powershell
python -B -m data.swe_milestone6.p6_2.rebuild_p6_2
python -B -m data.swe_milestone6.p6_2.verify_p6_2
```

For the timed pilot, aim for 40 listings, with about 10 from each of the four archive age bands. Use the observed brand mix where inventory allows and record the actual mix. Exclude previously processed stock IDs before selection. Save the new run in `data/swe_milestone6/p6_2/timed_closeout/` with its own selection, decisions, accepted manifest, and timing log.

Record each stage's start and finish, active review time, item count, and any interruption. On a retry, retain both timing records and identify the successful attempt. Use the batch start and finish for total elapsed time and sum only active review intervals for hands-on time. If no photos pass, report zero yield and leave minutes per accepted photo undefined. Before marking P6.2 ready for review, confirm the caseback hash is absent, both manifests verify offline, the protected checksums match, and the new forecast cites the timed run.

### P6.3. Expand and audit the catalog in batches

- After a positive 25,000 feasibility decision, append verified batches to a new versioned catalog. Recheck both standalone pilots against the combined manifest before counting their photos. Audit missing files, checksums, exact duplicates, unresolved near copies, source records, and reference keys. Keep prior snapshots available for reproducibility.
- At 25,000, report audited counts by source and brand, distinct listings and exact references, and actual cost and effort. Reassess inventory and yield using the merged batches before scaling toward 100,000. Record the remaining gap if supply runs short.

**Done when** the new catalog version contains 100,000 distinct, usable, source-backed photos and passes its audit. The 25,000 checkpoint is an intermediate delivery.

### P6.4. Measure and reduce false matches on unknown watches

- Preserve the frozen P6-v2 benchmark and reproduce its baseline. Both methods returned candidates for all 25 absent-reference queries. The separate Commons reserve is an initial unknown-watch check. Add known-reference queries and more absent references from different sellers or capture setups.
- Freeze listing- or capture-group splits before tuning. Remove exact and possible near-copy overlap across gallery, calibration, and test data. Compare similarity thresholds and the margin between the top two distinct references using the calibration split. Evaluate the selected rule once on the untouched test split. Report absent-reference rejection, the fraction of known watches still receiving results, and exact top-1 and top-5 accuracy. Report counts and denominators by source where sample sizes permit.

**Done when** the expanded catalog has a reproducible held-out benchmark and the report shows the trade-off between rejecting unknown watches and keeping results for known watches. Set any launch threshold through a separate decision based on that evidence.

P7 price history and public deployment are outside this plan.

## Run the pilot locally

From the repository root, build the gallery with the cached OpenAI CLIP checkpoint, then start the backend:

```powershell
python -m src.training.watch_index --encoder clip-vit-base-patch16 --licensed-only --min-similarity 0.84
python -m uvicorn src.api.watch_search:app --host 127.0.0.1 --port 8000
```

In a second terminal run `npm --prefix front_end run dev` and open the Vite URL. Select **All supported brands** and paste a photo or choose the Casio sample. **Rolex only** uses the existing Rolex API. For a frontend build served outside Vite, set `VITE_WATCH_API_URL` to the new API origin and allow that frontend origin via the backend's space-separated `WATCH_ORIGINS` variable.

The generated index stores its encoder identity. For SigLIP 2, set `SIGLIP_ONNX` to the compatible existing image tower and rebuild with `--encoder siglip2-base-patch16-256`. For a local experiment that also searches the legacy Rolex photo inventory, omit `--licensed-only` and keep that index separate if you need to compare it to the licensed pilot. `WATCH_INDEX` lets the API choose either index.

Run `python -m src.training.evaluate_watch_search` to inspect the pilot queries. Query provenance and license details are in `benchmarks/watch_search_queries.json`.

## Pilot observations

The locally tested CLIP gallery combines the open-license seed with the existing Rolex gallery. It contains 169 distinct references and 357 photo files across five brands. The independent Citizen NY0040-09EE photo ranked first. An unindexed Omega Flightmaster and a station clock both produced plausible-looking scores above the initial 0.70 threshold.

| Development query | Top cosine similarity | At 0.70 | At 0.84 |
| --- | ---: | --- | --- |
| Citizen NY0040-09EE from a different photographer | 0.8704 | Correct reference first | Correct reference first |
| Omega Flightmaster outside the catalog | 0.8268 | Wrong shortlist | No confident match |
| Station clock | 0.7938 | Wrong shortlist | No confident match |

The provisional 0.84 threshold was selected after looking at these three cases. The table describes those cases only, and 0.84 has not been independently validated. A broader held-out set is needed to estimate how many real watches this floor would reject. Exact-reference confidence, OCR, local reranking and wider brand coverage are subsequent milestones.
