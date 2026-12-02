# Plan: which image model should replace CLIP B/16?

Goal: compare image encoders on the same data and the same crops. Measure accuracy AND CPU speed (cold start target is 10-15 s on a CPU container). Nothing live changes.

## Context (facts already checked, do not re-derive)
- No local GPU. Global Python, no venv. Modal CLI logged in. Volume `rolex-training-data`: `/grouped/{train,val,test}/<family>/*.jpg`, `/grouped_crops/...` (dial crops), `/real/<family>/*.jpg` (517 real test photos), `/variant_labels.json`.
- Copy patterns from `modal_improve.py` (`extract_split`, `eval_real`) and `modal_detector.py`. Read `src/training/clip_head.py` and `benchmarks/exp/detector_swap.py` before writing code.
- Baseline `features_out/train.npz`: for each split image, views orig + dial crop, each clean plus augmented (`n_aug=2` for train, 1 for val/test), augmentation `src.training.real_aug.real_look_pil()`.
- Real photos: filter with `benchmarks/real_exclude.json` (454 left; 294 without Land-Dweller). Folds by creator: `creator_groups(files)`.
- Live head: real photos x10, Land-Dweller x4, views full/crop/dial added to training, test on dial view, wd chosen on retailer val, 60 epochs in CV.

## Known traps
- `data/processed/class_mapping.json` lists 16 families, but `sky_dweller` has no data. An empty class costs about 20 points. Keep only classes with data (15).
- Sanity gate: your CLIP B/16 baseline must give about 79.3% (454) and 69.0% (294 without Land-Dweller) top-1, dial view. If not within about 1.5 points, stop and find out why before going on.
- Never write to `/models` on the volume (other jobs load every `*.pt` there). Use `/enc/`.
- Windows: `export MSYS_NO_PATHCONV=1` for `modal volume`, and `PYTHONUTF8=1` for `modal run`.

## Models
Required:
1. `openai/clip-vit-base-patch16` (224, baseline)
2. `google/siglip2-base-patch16-256`
3. `google/siglip2-base-patch16-384`
4. `facebook/dinov2-base` (CLS token)
5. Upper reference: `google/siglip2-so400m-patch14-384`
Optional if easy: `Marqo/marqo-ecommerce-embeddings-B` (product-specific, via open_clip).
Skip DINOv3 and anything gated (accepting a licence is the user's decision). Use each model's own preprocessing normalisation, plain square resize without centre crop (as `src/inference/clip_embed.py`). L2-normalise embeddings. Record each licence.

## Steps
New file `modal_encoders.py` (app `rolex-encoders`).

1. **Render images once** so every model sees identical pixels: train/val/test augmented copies (same scheme as `extract_split`, seeded), and for real photos the full/crop/aligned/dial views from `crop_watch_stages` (live Grounding DINO path). Save under `/enc/images/` (JPEG quality 95, max side 768 is fine). Keep a manifest with key `split/family/stem`, view, augmented flag.
2. **Embed** all of it with each model on L4. Save `/enc/features/<model>_{train,val,test,real}.npz` with the same arrays as the existing files, plus `keys`. CLIP is re-embedded from these same images (do not reuse the old train.npz for the comparison).
3. **Evaluate** (script `benchmarks/exp/encoder_test.py`; run on Modal CPU or download to `features_out/enc/`, which is gitignored):
   - Family linear head, live settings. Pick weight decay from {0.01, 0.1} on retailer val only.
   - Creator-grouped 5-fold CV, repeated with 3 different training-row shuffles (row order alone moves accuracy about 1 point). Report the mean.
   - Top-1 AND top-3, on all 454 and on the 294 without Land-Dweller. Test views: full, crop, dial, mean(full,crop,dial). The full view matters: if it is good enough, no detector is needed.
   - Retailer test clean and augmented top-1.
   - Paired McNemar against CLIP for dial view and 3-view mean.
   - Per family (294 subset, dial view).
4. **Variant ranking without a family step** (the user's main complaint: right watch shows up 3rd-6th). Using the same embeddings: gallery = retailer train photos (clean, orig + dial) that have a variant in `/variant_labels.json`. Score all variants at once for the 31 photos in `benchmarks/real_variant_labels.json` (match by file name to `/real`; never put them in the gallery). Methods: (a) prototype = mean embedding per variant, (b) kNN weighted vote k=10. Query: dial view, and 3-view mean. Report top-1, top-3 and how many of the 31 have their variant in the gallery at all. Reference number for today's cascade: top-1 15/31, top-3 27/31.
5. **CPU speed** on a Modal CPU container (`cpu=4`, no GPU), per model: image-tower load time, median ms per image (batch 1, 10 runs after warm-up), batch of 3 views, parameters, weight size on disk. Try ONNX export + onnxruntime for the best two models and CLIP; if export fails, report torch numbers and say so.
6. **Write** `benchmarks/encoder_test.json` and `docs/benchmark_encoders.md`: short tables, plain words, short dash `-` only, never long dashes. State that picking the best of several models on the same 454 photos flatters the winner.

## Decision rule (report pass/fail per model)
A model replaces CLIP only if top-1 OR top-3 rises 5+ points on the 294 subset, same view as live or the 3-view mean, and CPU time for 3 views is 2 s or less.

## Constraints
- No commits. No redeploy of `modal_app.py`. Do not touch `front_end/`, `src/identify/rolex_variants.json`, `modal_improve.py`, `src/detection/watch_cropper.py` (uncommitted edits).
- Modal budget: keep estimated cost under $3 (about 3 L4 hours in total including CPU/memory). Test on a few images first. If it would exceed this, drop the optional model, then the so400m, and report.
- Long jobs: run in background and wait for the notification.

## Report back
Numbers only: tables for steps 3-5, pass/fail per model, GPU minutes and estimated cost, files changed, deviations.
