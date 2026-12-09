# Unified Watch Identifier Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One CPU retrieval engine that identifies common shop watches across brands from an upload and returns a match, top 3 candidates, or no match.

**Architecture:** Extend `src/engines/watch_search`. Build a private index from reviewed retailer photos (listing-grouped splits), pool both views into one float16 vector per photo, add a "candidates" result state to the frozen-policy path, calibrate thresholds on development photos, then show the three states in the front end. Retailer photos never leave the backend.

**Tech Stack:** Python, FastAPI, numpy, SigLIP2 ONNX (CPU), pytest; React/Vite front end.

**Spec:** `docs/superpowers/specs/2026-12-01-watch-identifier-direction-design.md`

## Global Constraints

- Engines must not import each other; `fast` imports no torch (`tests/test_module_layout.py`).
- Settings only via `src/config.py` `get_settings()`; no `os.getenv` in `src` outside `src/collection` and `src/training`.
- One real path per module, no shims (`tests/test_no_shims.py`).
- Result states: `match`, `candidates` (up to 3), `no_match`, `no_watch`. Exact reference shown only when the reference gate passes.
- Private index: never in `front_end/` or the dist build. API responses carry only brand, model, reference and a `source_url` link. No local paths, no retailer image URLs.
- Evaluation: split by listing, at least 3 retailers in the held-out split, an absent-reference set per brand. Thresholds frozen before the final test.
- Target: at least 90% precision on answered queries (`target_precision` 0.90), coverage reported next to it.
- Use `-` only, never long dashes, in code, docs and commit messages. No Claude attribution in commits.
- Checks: `python -m pytest tests -q`, `python -m pyflakes src deploy`, and for the front end `node front_end/src/api/client.test.js`, `npm run lint`, `npm run build`, `python ../src/scripts/package_watch_demo.py --check-dist dist` (in `front_end`; on `spawn EPERM` add `-- --configLoader native`).

## Review Focus

1. A reference with punctuation (`6536/1`) stays distinct from `65361` and from the same string under another brand. Pinned in Task 1.
2. Query with extreme aspect ratio or tiny size (a screenshot strip) returns a valid state, not a 500. Pinned in Task 4.
3. A watch absent from the catalog must give `no_match` or `candidates`, never `match` with a wrong reference. Pinned in Task 4 and Task 5.
4. Same listing or perceptual-duplicate photo in both index and test split inflates scores. Pinned in Task 3.
5. A private path or retailer CDN URL leaking into a response or the dist build. Pinned in Task 1 and Task 7.

---

### Task 1: Private catalog loader

**Files:**
- Create: `src/engines/watch_search/private_catalog.py`
- Modify: `src/training/watch_index.py` (add `--private-manifest`)
- Test: `tests/engines/watch_search/test_private_catalog.py`

**Interfaces:**
- Produces: `load_private_catalog(manifest: Path, root: Path, split: str = "index") -> list[GalleryPhoto]`. Manifest CSV columns: `brand,model,reference,configuration,local_path,listing_url,retailer,listing_id,split`. Photo dict is `{"source_url": listing_url, "retailer": retailer, "local_path": absolute path}`. Rows whose `split` differs, whose `reference` is empty, or whose file is missing are skipped and counted in the returned list's absence only (the function also returns nothing for them).
- Produces: `build_private_index(manifest: Path, root: Path, encoder_id: str, pooled: bool = True) -> WatchIndex` in `src/training/watch_index.py`.

- [ ] **Step 1: Write failing tests** in `test_private_catalog.py`: `test_only_requested_split_is_loaded`, `test_punctuated_reference_keys_stay_distinct` (`6536/1` vs `65361`, and same reference under two brands give 3 distinct `reference_key`s), `test_public_candidate_omits_local_path_and_retailer` (feed a loaded row's `result()` through `local_search.public_candidate`, assert `photo` keys are a subset of `{"source_url"}`).
- [ ] **Step 2: Run** `python -m pytest tests/engines/watch_search/test_private_catalog.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement** `load_private_catalog` with `csv.DictReader`; reuse `GalleryPhoto` from `index.py`.
- [ ] **Step 4: Implement** `build_private_index`: embed `[image, centre_crop(image)]` per photo with the existing `make_encoder`; when `pooled`, store the unit-normalised mean of the two views, one row per photo. Wire `--private-manifest`, `--root`, `--split` flags in `main()`.
- [ ] **Step 5: Run** the new tests plus `python -m pytest tests/engines/watch_search -q`. Expected: PASS.
- [ ] **Step 6: Commit** `git commit -m "feat: private catalog loader and index builder"`.

### Task 2: Compact index storage

**Files:**
- Modify: `src/engines/watch_search/index.py` (`WatchIndex`)
- Test: `tests/engines/watch_search/test_watch_search.py`

**Interfaces:**
- Produces: `WatchIndex(rows, vectors, encoder_id, min_similarity=None, storage_dtype="float32")`. With `"float16"`, `save` writes float16 and `load` restores the dtype; `rank` computes similarities in float32 and gives the same ordering as the float32 index on the test data.

- [ ] **Step 1: Write failing tests**: `test_float16_index_round_trips_and_ranks_like_float32` (500 random 768-dim unit vectors, query = a row, assert same top-5 reference keys and `save/load` keeps `storage_dtype`), `test_float16_file_is_about_half_the_size`.
- [ ] **Step 2: Run** them. Expected: FAIL (unknown argument).
- [ ] **Step 3: Implement** the parameter; keep `unit_vectors` validation on the float32 input, then cast for storage. Old `.npz` files without the key load as float32.
- [ ] **Step 4: Run** `python -m pytest tests/engines/watch_search -q`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: float16 index storage"`.

### Task 3: Brand plan and listing-grouped splits

**Files:**
- Create: `src/collection/brand_plan.py`, `src/evaluation/split_by_listing.py`
- Test: `tests/collection/test_brand_plan.py`, `tests/training/test_split_by_listing.py`

**Interfaces:**
- Produces: `plan_quotas(listing_counts: dict[str, int], total_photos: int, min_per_reference: int = 3) -> dict[str, int]` (brand to photo quota, descending by listing count, quotas sum to at most `total_photos`, every brand with a nonzero count gets at least `min_per_reference`).
- Produces: `assign_splits(rows: list[dict], heldout_retailers: set[str], dev_fraction: float = 0.15, seed: int = 0) -> list[dict]`. Each row needs `listing_id`, `retailer`, `perceptual_hash`, `reference`. Adds `split` in `{"index","development","heldout"}`. All rows of one `listing_id` and all rows sharing a `perceptual_hash` get the same split. Held-out is drawn only from `heldout_retailers`; raises `ValueError` if fewer than 3 retailers are given. Reserves an absent set: one reference per brand with at least 3 references has all its rows moved out of `index` (marked `absent=1`).

- [ ] **Step 1: Write failing tests**: `test_quotas_sum_and_order`, `test_small_brand_gets_minimum`, `test_listing_never_straddles_splits`, `test_perceptual_duplicates_share_split`, `test_heldout_needs_three_retailers`, `test_absent_reference_has_no_index_rows`.
- [ ] **Step 2: Run** them. Expected: FAIL.
- [ ] **Step 3: Implement** both functions (union-find over listing id and perceptual hash to form groups, then a seeded assignment per group). Add a thin `main()` that reads `data/manifests/images.csv` style CSV and writes the manifest columns from Task 1.
- [ ] **Step 4: Run** the tests. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: brand quotas and listing-grouped splits"`.

### Task 4: Candidates state in the result policy

**Files:**
- Modify: `src/engines/watch_search/policy.py`, `src/engines/watch_search/local_search.py`, `src/api/contracts.py`
- Test: `tests/engines/watch_search/test_watch_search.py`, `tests/engines/watch_search/test_local_search_service.py`, `tests/api/test_contracts.py`

**Interfaces:**
- Produces: `decide_result(candidates, policy, *, watch_detected=True)` may return `{"status": "candidates", "candidate": None, "candidates": [dict, ...]}` (at most 3, distinct `reference_key`, fields limited to brand, model, reference). Rule: if no level passes but top similarity is at least `policy["candidate_floor"]`, return `candidates`; if brand passes, behaviour is unchanged (`match` with the passing levels only); otherwise `no_match`.
- Produces: `validate_result_policy` accepts optional `candidate_floor` (finite float in -1..1) and `target_precision` in `[0.5, 1.0]` (no longer fixed at 0.95). Existing per-level checks use the policy's own `target_precision`.
- Produces: `LocalWatchResult.status` adds `"candidates"`; new field `candidates: list[WatchCandidate] = []`. `local_search.search` returns the same keys with photo limited to `source_url`.

- [ ] **Step 1: Write failing tests**: `test_candidates_state_between_floor_and_gates` (similarity 0.55, floor 0.5, gates disabled gives 3 distinct candidates), `test_below_floor_is_no_match`, `test_absent_reference_never_returns_reference_field_when_gate_fails`, `test_policy_accepts_090_target`, `test_search_handles_one_by_four_thousand_image` (`Image.new("RGB",(4000,1))` with stub encoder returns a valid state), `test_contract_accepts_candidates`.
- [ ] **Step 2: Run** them. Expected: FAIL.
- [ ] **Step 3: Implement** the changes. Keep `public_candidate` as the only exit for identity fields.
- [ ] **Step 4: Run** `python -m pytest tests/engines tests/api -q`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: candidates result state and 0.90 policy target"`.

### Task 5: Calibration, per-brand report, Rolex comparison

**Files:**
- Modify: `src/evaluation/calibrate_watch_search.py`, `src/evaluation/run_retailer_watch_benchmark.py`
- Test: `tests/training/test_calibrate_watch_search.py`

**Interfaces:**
- Consumes: `decide_result` states from Task 4.
- Produces: `calibrate(cases, *, target_precision=0.90, ...)` also emits `candidate_floor` (lowest similarity at which the correct reference is inside the top 3 for at least `target_precision` of queries at or above it). `--target-precision` CLI flag, default 0.90. The report adds `per_brand` (queries, match precision, top-3 hit rate, coverage) and `rolex_vs_fast` placeholders filled by the runner when `--compare-fast PATH` gives saved fast-engine candidate output on the same Rolex queries.

- [ ] **Step 1: Write failing tests**: `test_candidate_floor_meets_top3_target`, `test_report_has_per_brand_rows`, `test_absent_queries_never_counted_as_correct_matches`.
- [ ] **Step 2: Run** them. Expected: FAIL.
- [ ] **Step 3: Implement** with the existing Wilson helper; keep the frozen-run hashing flow.
- [ ] **Step 4: Run** `python -m pytest tests/training -q`. Expected: PASS.
- [ ] **Step 5: Commit** `git commit -m "feat: per-brand calibration and candidate floor"`.

### Task 6: Data scale-up and first evaluated index (operational)

**Files:**
- Create: `docs/superpowers/reports/2026-12-unified-index-v1.md` (written by hand from the report JSON)
- Generated, not committed: reviewed manifest, `models/watch_search_index.npz`, policy JSON

This task runs the pipeline end to end on real data. Each step has a count to check.

- [ ] **Step 1: Rank brands** by listing count from the retailer notes (`docs/research/research_notes/watch-search/`) and run `plan_quotas` for 40000 photos. Record the table in the report.
- [ ] **Step 2: Collect** per brand, following `RETAILER_COLLECTION.md` with `src/collection/swisswatchexpo/{discover,batch}.py` and the Jomashop/Macy's intake tools. Run the existing duplicate and validation tools. Done when at least 3 retailers each have 1000 or more kept photos.
- [ ] **Step 3: Build the manifest** with `assign_splits` (held-out retailers: the three with most coverage that are not the largest source). Done when the split counts and absent set are printed and no listing straddles splits.
- [ ] **Step 4: Build the index**: `python -m src.training.watch_index --private-manifest <manifest> --root . --encoder siglip2-base-patch16-256 --report <json>`. Done when the report lists brand and reference counts and the index file is under 150 MB.
- [ ] **Step 5: Run benchmark and calibration** with the Task 5 commands on development, then frozen held-out. Done when the report shows per-brand rows, precision at least 0.90 on answered queries (or the failure stated plainly), and the Rolex comparison.
- [ ] **Step 6: Decide the re-ranker** (spec call 2). If the unified index is at or above `fast` on Rolex held-out top-1, retire it from the new path. Otherwise add a re-ranking step in `src/api/watch_app.py` only (engines may not import each other) and test it with a stub. Record the decision in the report.
- [ ] **Step 7: Commit** the report only: `git commit -m "docs: unified index v1 evaluation"`.

### Task 7: Front end states, disclosure, privacy gate

**Files:**
- Modify: `front_end/src/components/Prediction/WatchMatches.jsx`, `front_end/src/api/client.js`, `front_end/src/pages/Home.jsx`, `src/scripts/package_watch_demo.py`
- Test: `front_end/src/api/client.test.js`, `tests/test_assets_layout.py`

**Interfaces:**
- Consumes: response `{status, provider, candidate, candidates}` from Task 4.
- Produces: `WatchMatches` renders `match` (brand, model, reference where present, source link), `candidates` (up to 3 rows labelled as possible matches), `no_match`, `no_watch`. A footer line states that the index uses retailer listing photos that are not shown or redistributed. `check_dist` fails if the build contains any file named like the index, any retailer CDN host from the manifest, or any `local_path` string.

- [ ] **Step 1: Write failing tests**: client normalises `candidates`; `test_check_dist_rejects_retailer_cdn_host` and `test_check_dist_rejects_private_index_file` (fixture dist dirs).
- [ ] **Step 2: Run** `node front_end/src/api/client.test.js` and `python -m pytest tests/test_assets_layout.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** the component, client handling, disclosure text, and `check_dist` rules. Follow the design rules in the global instructions (no card-grid sameness, specific font pairing already in the app).
- [ ] **Step 4: Run** the full front-end check list from Global Constraints. Expected: PASS. Take a screenshot of each state and fix anything templated.
- [ ] **Step 5: Commit** `git commit -m "feat: candidates state, disclosure, dist privacy gate"`.

### Task 8: CPU deploy and registry

**Files:**
- Create: `deploy/Dockerfile.watch`
- Modify: `src/engines/registry.py`, `AGENTS.md` (engine table)
- Test: `tests/engines/test_registry.py`, `tests/test_repo_paths.py`

**Interfaces:**
- Produces: `watch_search` registry entry with `status="production"`, `deploy="deploy/Dockerfile.watch"`, artifacts `models/watch_search_index.npz`, the result policy JSON, `models/siglip` ONNX file already named by `get_settings().siglip_onnx`. `ARTIFACT_SOURCES` gets the new build command.

- [ ] **Step 1: Write failing test** `test_watch_search_is_listed_with_deploy_file` (deploy file exists, artifact paths match the settings defaults).
- [ ] **Step 2: Run** it. Expected: FAIL.
- [ ] **Step 3: Implement** the Dockerfile (CPU image, `uvicorn src.api.watch_app:app`, index and policy mounted or baked via build arg, never copied into any front-end image) and update registry plus `AGENTS.md` table.
- [ ] **Step 4: Run** `python -m pytest tests -q` and `python -m pyflakes src deploy`. Expected: PASS and clean.
- [ ] **Step 5: Commit** `git commit -m "feat: watch search deploy entry"`.

## Out of scope (own plan later)

Frozen-feature brand/model head on SigLIP embeddings, user contributions, price history.

## Self-review notes

- Spec coverage: goals, result states, listing splits with 3 retailers, absent sets, privacy, CPU hosting, Rolex re-ranker decision, disclosure, later head (out of scope) all map to tasks.
- Deviation from existing code to confirm: the current policy fixes `target_precision` at 0.95 and returns a single candidate. Task 4 relaxes it to the spec's 0.90 and adds `candidates`.
- Task 6 is operational: its checks are counts and reports, not unit tests.
