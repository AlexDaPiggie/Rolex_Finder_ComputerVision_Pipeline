# Plan: small detector vs Grounding DINO (accuracy + cold start)

Question: if Grounding DINO (GDINO) is replaced by a small fast detector, how much end-to-end accuracy is lost on real photos? Ship rule: drop of 1 point or less in creator-grouped CV.

## Context (facts already checked)
- No local GPU. Local Python 3.12, torch 2.12 CPU, modal 1.5.1, transformers 5.12. Use the global env, no venv.
- Git Bash needs `export MSYS_NO_PATHCONV=1` before `modal volume` commands.
- Modal volume `rolex-training-data` has: `/grouped/{train,val,test}/<family>/*.jpg` (retailer), `/grouped_crops`, `/real/<family>/*.jpg` (real test photos), `/other`, `/sky`, `/features`, `/models`.
- Existing pattern to copy: `modal_improve.py` (image build, `eval_real` writes `features/real.npz` with keys files, labels, detected, emb[N,4,512] for views full/crop/aligned/dial, float16).
- CV harness: `src/training/clip_head.py` -> `grouped_cv(xtr, ytr, emb, labels, groups, names, weight)` uses view 3 (dial) for testing; `creator_groups(files)`; real photos filtered by `benchmarks/real_exclude.json`; retailer features in `features_out/train.npz`.
- Detection code: `src/detection/watch_cropper.py`. `crop_watch_stages` = GDINO best box -> `crop_from_box` (12% pad) -> `align_watch_crop` -> `crop_dial_region`.
- The real test photos must NOT be used to train the detector.

## Steps

### 1. Refactor (tiny, no behaviour change)
In `watch_cropper.py` add `stages_from_box(image, box, score, label)` holding everything after box selection in `crop_watch_stages`, and make `crop_watch_stages` call it. Same outputs as before.

### 2. New file `modal_detector.py` (Modal app `rolex-detector`)
Image: like `modal_improve.py` plus `ultralytics`, `onnx`. Bake GDINO + CLIP B/16 weights.

Detector training sources (upload with `modal volume put` to `/det_src/<source>/`):
- `data/otherwatches_all` (357 non-Rolex real photos)
- `data/sky_dweller_web` (493)
- `data/variant_web` (381)
- from the volume: random 3,000 of `/grouped/train` images; for half, apply `src.training.real_aug.real_look_pil()` first (background swap, tilt, close-ups).
- Do NOT use `data/realworld*`, `data/commons`, `data/landdweller_final`, `data/land_dweller_web` (they are in the real test set).

Functions:
- `label_boxes()` (L4): run GDINO (`detect_watch`, threshold 0.30) on every source image (augmented images labelled after augmentation). Write a YOLO dataset to `/data/det_ds/{images,labels}/{train,val}` (90/10 random split, seed 0), one class `watch`, all boxes above threshold. Images with no box kept as background. Save `data.yaml`.
- `train_yolo()` (L4): `YOLO("yolo11n.pt").train(data=..., epochs=60, imgsz=640, batch=64, seed=0)`. Save `best.pt` and ONNX export to `/data/models/watch_yolo11n.{pt,onnx}`. Return val mAP50 / mAP50-95.
- `eval_real_both()` (L4): for every photo in `/real/<family>/*.jpg` (same file list logic as `eval_real`, known families only):
  - GDINO path: `crop_watch_stages` (as live).
  - YOLO path: YOLO best box (conf 0.25) -> `stages_from_box`; no box -> "not detected", views = full image x4 (same as `eval_real`).
  - CLIP-embed 4 views for each path (reuse `src.inference.clip_embed.embed`, same as `eval_real`).
  - Save `/data/features/real_gdino.npz` and `/data/features/real_yolo.npz` in the exact `real.npz` format, plus per-image `score`, `box`, and IoU between the two boxes.
  - Time each detector: model load seconds, and per-image inference ms on GPU.
- Local entrypoints: `label`, `train`, `evalreal`.

### 3. Local comparison script `benchmarks/exp/detector_swap.py`
- Load `features_out/train.npz`, `real_gdino.npz`, `real_yolo.npz` (download with `modal volume get rolex-training-data /features/real_gdino.npz features_out/` etc).
- Same filtering as `clip_head.main` (exclude list, align files across both npz).
- For each path: detection rate; creator-grouped CV accuracy (weights 0 and 10, as `grouped_cv`) on dial view; also crop view and mean(full,crop,dial) probs (write a small variant of `grouped_cv` that takes a view index or averaging). Per-family numbers.
- Paired comparison: count photos right with GDINO but wrong with YOLO and vice versa (McNemar counts).
- Box agreement: median IoU, share with IoU > 0.5.
- CPU latency: load the ONNX with `onnxruntime` (pip install globally if missing), report load time and median ms per image on local CPU (640 px), 20 runs. Also GDINO base on local CPU: load time and median of 5 runs, for contrast.
- Write `benchmarks/detector_swap.json` and `docs/benchmark_detector_swap.md` (short tables, plain words, short dash `-` only, never long dashes).

### 4. Report back
Numbers only: detection rates, CV accuracy both paths (weights 0 and 10, each view), paired counts, IoU, CPU load/inference times, YOLO val mAP, total Modal cost estimate (GPU minutes used). Note any deviation from this plan.

## Constraints
- Do not change live behaviour of the API or redeploy `modal_app.py`.
- Do not commit. Do not touch `front_end/`, `rolex_variants.json`, `modal_improve.py` (they have the user's uncommitted edits).
- Run long Modal jobs in the background and wait for them; keep Modal GPU use under about 2 hours total.
- Ultralytics is AGPL-3.0. Fine for this open-source repo; mention it in the doc.
