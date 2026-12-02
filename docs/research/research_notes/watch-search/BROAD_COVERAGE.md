# Broad-coverage Watch Finder

**Archived plan.** The WatchID approach below was considered before the labeling pilot. See [current milestone status](STATUS.md) for the independent dataset plan. WatchID access and labeling are no longer part of that plan.

## Target

Use WatchID to reach its advertised catalog of over 100,000 references across 500+ brands. Independently measure exact-reference accuracy across brands, especially Hublot, Omega, Longines and Frédérique Constant. The provider's catalog size is a coverage claim, and the product will show unverified results as candidates.

## Implementation order

1. Keep the current local search and Rolex scan available. Add a separate WatchID mode that explains where the photo goes before the user selects it.
2. Use WatchID's documented JSON scan endpoint. Keep the key on the server. Re-encode the photo to remove metadata, give it an unguessable short-lived HTTPS link, and remove the image after the request. Deploy the in-memory relay with one shared service instance and one worker, or replace it with temporary object storage before scaling to multiple workers.
3. Preserve the exact reference string. Attach an image only to the result row that supplied it. Use the brand and collection from the detected result for the candidate it identifies. Show the collection when a separate model name is unavailable. Leave other candidate fields unknown when the provider supplies no matching metadata.
4. Compare the strongest provider result with the independent local gallery where it has coverage. Mark agreement as supporting evidence. Keep the exact-reference verdict disabled until evaluation supports it. On ambiguous results suggest a dial, caseback or paperwork photo as applicable.
5. Evaluate against independently labeled photos. Create a validation split to choose operating thresholds and a frozen test split to measure them. Group photos by photographer, listing or watch instance. Cover clean catalog photos, wrist shots, vintage near twins, out-of-catalog watches and non-watch images. Report exact top-1, Recall@3, abstention coverage, accepted precision and results by brand. Report confidence intervals and sample sizes. Treat provider similarity as a ranking score until calibrated. Target at least 95% precision on accepted exact-reference results, with coverage reported alongside it.
6. Add OCR and part-level comparison after recording the API baseline. Compare improvements on the same frozen protocol. Use only evidence visible in the query or trusted reference metadata. Before public release confirm the provider permits display of result photos and agree on pricing, data retention and usage limits.

## Local activation

The backend enables WatchID when both `WATCHID_API_KEY` and `WATCHID_PUBLIC_ORIGIN` are present. The origin must expose the same running API instance over HTTPS and must forward `/provider-image/*`. Run one worker with this relay. Each link expires after 90 seconds and is revoked when the provider call returns. Set `WATCHID_SCAN_URL` only if the provider instructs you to use its alternate documented endpoint.

For a private trial, expose only the relay route to the provider and keep the paid scan endpoint private. For public rollout, add authenticated usage quotas before enabling provider calls for anonymous visitors. Exclude relay tokens from proxy and application access logs.

Use the existing project startup instructions in [PLAN.md](PLAN.md). The frontend asks `/identify/capabilities` whether broad search is available. The app does not send a photo to WatchID in local or Rolex mode. Start with authorized test images and check the provider agreement before opening the service publicly.

## Evaluation

Run `python -m src.training.evaluate_broad_watch_search <cases.json>` on recorded responses. Each case contains an `id`, expected `brand` and `reference` or nulls for no match, a `split` of `validation` or `test`, a `group` for photographer/listing/watch instance, and the raw provider `response`. Use `--min-similarity` and `--min-margin` to evaluate a proposed decision rule. The CLI never calls the provider. Run the thresholds on validation first and publish the test metrics separately.

Start with roughly 200 photos across the two splits. Include a balanced slice from each named brand, a long-tail brand slice, and visually similar reference pairs. Publish the exact per-slice counts. Treat 200 as a first comparison set, with more queries required to narrow confidence intervals for each brand.

## Building the whole engine independently

| Requirement | Planning assumption at 100,000 references |
| --- | --- |
| Reference database | PostgreSQL with brand, model, reference, configuration, aliases, source records and photo rights. Store original reference punctuation. |
| Photo corpus | Begin with 3–8 verified images per reference, or 300,000–800,000 usable distinct images. Cover multiple dial, case and bracelet views where available. |
| Storage | Around 75–200 GB for those images at 250 KB each, plus originals, backups and dataset versions. |
| Search index | Around 0.9–2.5 GB of raw 768-dimensional float32 embeddings with one vector per image. Double that for two views, before search-index overhead. Use a smaller exact-search baseline and move to an approximate vector index when measured latency calls for it. |
| Indexing compute | At an assumed 20–100 views/s, one embedding pass is roughly 1–11 accelerator-hours. Two views per photo double that. Measure the actual hardware and pipeline before budgeting. A pretrained encoder and retrieval baseline need no from-scratch training. |
| Data work | Licensing, resolving close or mislabeled references, duplicate detection, photo audits, and a photographer-grouped benchmark. These determine the schedule far more than the vector database does. |

For scale, reviewing every image for 15 seconds would take roughly 1,250–3,330 hours. A vetted feed, automatic duplicate detection and human review of a stratified sample can reduce that workload. The licensed data cost needs a provider quote.

As an engineering judgment, an independent 1,000–5,000-reference system is around 8/10 feasible with usable data. At the 100,000-reference target, with access to a licensed reference-photo feed, feasibility is around 6–7/10 for a small team. With manual collection as a solo portfolio project, it is around 2–3/10 in the near term. These are feasibility ratings, not accuracy probabilities. WatchBase is a possible metadata source, but its feed does not include images. WatchID handles breadth while this project can own evaluation, the results interface, and the verification logic.

Sources: [WatchID API](https://api.watchid.app/docs), [WatchID coverage](https://www.watchid.app/business), [WatchBase Datafeed](https://datafeed.watchbase.com/), [Faiss index sizes](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes).
