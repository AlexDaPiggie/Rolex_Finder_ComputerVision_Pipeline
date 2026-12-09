# Codebase review (2026-12-01)

Rebuilt from plans 1-3 in `docs/superpowers/plans/`. Items 1-13 follow plan 1 numbering of fixes; 14-16 follow plans 2-3.

## Bugs

1. Docs gitignored; README and AGENTS.md cite deleted docs and wrong test path (`front_end/src/api/client.test.js`). Status: fixed in plan 1
2. Standard deploy copies gitignored `data/processed/class_mapping.json`. Status: fixed in plan 1
3. Root `Dockerfile` duplicates `deploy/Dockerfile`. Status: fixed in plan 2
4. Standard `/predict` is `async`, blocks event loop on model work (`src/api/standard_app.py`). Status: fixed in plan 1
5. Standard `/predict` has no upload size cap (expected 413). Status: fixed in plan 1
6. Empty or non-image upload gives 500, expected 400 (`src/api/shared.py`). Status: fixed in plan 1
7. Standard runtime loads EfficientNet even when CLIP head is present. Status: fixed in plan 1
8. Missing family model gives `NoneType` call, no clear error. Status: fixed in plan 1
9. No-watch response hardcodes 15 families, misses new ones (landdweller). Status: fixed in plan 1
10. Env vars (`ORT_THREADS`, `SIGLIP_ONNX`) read at import time, tests set env too late. Status: fixed in plan 3
11. Watch result policy file re-read on every request. Status: fixed in plan 1
12. Failed watch index load retried on every request. Status: fixed in plan 1
13. Variant status rule copied 3 times with drift risk. Status: fixed in plan 1
14. `catalog_photos` raises `KeyError` on unknown variant id in legacy index. Status: fixed in plan 1
15. 34 unused imports and dead variables, no lint gate (`tests/test_lint.py`). Status: fixed in plan 1
16. `class_mapping.json` sorted-by-index idiom copied 7 times (`src/training/names.py`). Status: fixed in plan 3

## Structure problems

1. About 19 compatibility shims under `src` and repo root, two real paths per module (`tests/test_no_shims.py`). Status: fixed in plan 2
2. Modal experiment jobs and generated junk (`.playwright-mcp`, `output_image`) tracked at repo root. Status: fixed in plan 2
3. Shared catalog JSON and gallery photos live in `front_end`, backend reads the front end. Status: fixed in plan 3
4. Settings and `os.getenv` scattered over `src` (`src/config.py`, `tests/test_config.py`). Status: fixed in plan 3
5. Runtime code split between `inference` and `identify` by layer, not by engine. Status: fixed in plan 3
6. CORS and upload handling copied in three apps (`src/api/shared.py`). Status: fixed in plan 3
7. Experimental models mixed with production models, no engine list (`src/engines/registry.py`). Status: fixed in plan 3
8. Benchmark scripts mixed with results under `benchmarks`. Status: fixed in plan 3

## Proposed structure

- `src/config.py`: one `get_settings()`, paths and env.
- `src/engines/{standard,fast,watch_search,common}/`: runtime and logic per engine, no cross imports.
- `src/api/`: thin apps `standard_app.py`, `fast_app.py`, `watch_search_app.py`, plus `shared.py` and `contracts.py`.
- `assets/`: shared catalog JSON and `assets/gallery/`, copied into the front end at build.
- `models/`: production artifacts; `models/experimental/` for the rest.
- `deploy/`: production deploy files only. `experiments/{scripts,results,modal}/`.

## Agent-friendly changes

1. `AGENTS.md` under 60 lines, engine table checked against the registry (`tests/test_repo_paths.py`). Status: fixed in plan 3
2. Path references in README and AGENTS.md verified by test. Status: fixed in plan 1
3. No-shim rule enforced by test. Status: fixed in plan 2
4. Engine import boundaries enforced by test (`tests/test_module_layout.py`). Status: fixed in plan 3
5. This report path-checked by `tests/test_review_doc.py`. Status: fixed in plan 4

## Items removed on purpose

Deleted by plan 2 or 3, kept here for history. Not path-checked.

- `src/api/main.py`, `src/api/fast.py`, `modal_app.py`, `modal_fast.py`: shims.
- `src/inference/rolex_standard_runtime.py`, `src/identify/fast_identify.py`: moved into `src/engines`.
- `docs/workflow_inventory.md`: stale reference.
