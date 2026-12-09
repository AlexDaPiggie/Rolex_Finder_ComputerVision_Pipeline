# Workspace guide

Preserve existing user changes. Verify the request path each change affects. One real path per module: no shims, no re-export files (`tests/test_no_shims.py`).

## Chat
- Be extremely concise. Sacrifice grammars for the sake of concision.

## Engines

Source of truth: `src/engines/registry.py`. `tests/test_repo_paths.py` fails if this table drifts from it.

| Engine | Status | App | Deploy | Artifacts |
|---|---|---|---|---|
| `standard` | production | src/api/standard_app.py | deploy/modal_standard.py, deploy/Dockerfile | models/rolex_classifier_model.pt, models/clip_head.pt, models/variant_head.pt, models/open_set.pt, assets/rolex_variants.json |
| `fast` | production | src/api/fast_app.py | deploy/modal_fast.py | models/siglip_head.npz, models/variant_gallery.npz, models/reference_gallery.npz, models/colour_check.npz, assets/rolex_variants.json, assets/referencePhotoMatches.json |
| `watch_search` | production | src/api/watch_search_app.py | deploy/Dockerfile.watch_search | models/watch_search_index.npz, models/watch_search_policy.json, models/siglip_vision.onnx |

Each engine lives in `src/engines/<name>/`; shared code is in `src/engines/common/`. Engines must not import each other (`tests/test_module_layout.py`); `fast` imports no torch.

## Layout

- Settings and paths: `src/config.py` (`get_settings()`). No `os.getenv` elsewhere in `src`, except `src/collection` and `src/training`.
- Watch scan UI and workflow: `front_end/src/watch-search`.
- Wire contracts: `src/api/contracts.py`. CORS and upload limits: `src/api/shared.py`. Frontend API code: `front_end/src/api`. Keep external fields compatible.
- Shared data and photos: `assets/` (catalog JSON, `assets/gallery/`). The backend never reads `front_end/`; `python src/scripts/package_watch_demo.py --sync` copies assets into it.
- Training: `src/training`, inputs in `assets/training`. Evaluation: `src/evaluation`, fixtures in `assets/evaluation`. SwissWatchExpo: `src/collection/swisswatchexpo`.
- Exploratory scripts: `experiments/scripts`; their output: `experiments/results`; Modal jobs: `experiments/modal`. Unfinished models: `models/experimental` (git-ignored).

## Artifacts

Models, indexes and galleries are generated or externally sourced. Do not assume they exist or regenerate them casually. Commands that make them are in `ARTIFACT_SOURCES` in the registry. Model loading and some tests download large weights. Modal needs external infrastructure; the standard deploy needs the Hugging Face secret. WatchID needs credentials and a public HTTPS origin.

## Checks

- Backend: `python -m pytest tests -q` (focused: `tests/api`, `tests/engines`). `python -m pyflakes src deploy` must be clean.
- Front end: `node front_end/src/api/client.test.js`, then in `front_end` `npm run lint`, `npm run build`, then `python ../src/scripts/package_watch_demo.py --check-dist dist`. On Windows `spawn EPERM`, use `npm run build -- --configLoader native`.
