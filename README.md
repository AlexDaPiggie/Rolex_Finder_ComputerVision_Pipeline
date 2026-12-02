# [Rolex Finder(Click to see the website)](https://rolexfinder.onrender.com/)
# [Youtube Demo (Click to see)](https://www.youtube.com/watch?v=IgFWka6LJgQ)
An web-appp to identify Rolex watches for raw user upload of images. The pipeline used in this project can detect the specific variant with reference ID of the Rolex model using a combination of Deep Learning + Classical Computer Vision + Zero-Shot Foundation Model.

I built this project because I love for watches, I built a ML pipeline to detect Rolex elegant timepieces; and my friend created a beautiful web interface for it. 

The local **Watch Finder** pilot searches Rolex, Omega, Seiko, Casio and Citizen photos from the same upload interface. See the [multi-brand implementation plan](docs/research/research_notes/watch-search/PLAN.md) for setup, catalog provenance and evaluation.

## Authors
| **Phong Nguyen (Alex)** | **Huy Phan (Hertzy)** |
|---|---|
| **Deep Learning & Backend** | **Web Developing / UI-UX Design** |
| Built the Rolex classification model, web-scraping pipeline, recognition pipeline, backend API, model integration, and Modal deployment setup. | Developing the website from [Figma design](https://www.figma.com/design/JvzpwAEPhSpTFqzpf72Ezh/Rolex_Recog_UI?node-id=0-1&t=oeYxbgn8zixFBz3F-0): Creating interactions, visual effects, UI&UX refinement, and Vercel deployment. |
| GitHub: [@AlexDaPiggie](https://github.com/AlexDaPiggie)<br>LinkedIn: [Hoai Phong Nguyen](https://www.linkedin.com/in/hoai-phong-nguyen-9367a4384/)<br>Portfolio: [Phong Nguyen](https://phongnguyen.vercel.app/) | GitHub: [@hertzy-da-poet](https://github.com/hertzy-da-poet)<br>LinkedIn: [Huy Phan](https://linkedin.com/in/huy-linkedin) |


---

# Primary Features
## Frontend
-   **Intuitive Image Upload:** Supports pasting from the clipboard (Ctrl+V), browsing local files, and drag-and-drop functionality.
-   **AI-Powered Model Prediction:** Displays the most likely Rolex model with the % of confidence.
-   **Variant Candidate Analysis:** Shows a list of the closest known model variants, each with a match score and reference IDs.
-   **Quick Reference Search:** Provides one-click links to Google Images for each reference ID to aid in visual comparison and confirmation.
-   **Detailed Probability Breakdown:** Presents a table with the model's confidence scores across various Rolex families (e.g., Cellini, Daytona, Submariner).
-   **Responsive Design:** Features a clean, two-panel layout that adapts seamlessly to both desktop and mobile devices.
-   **Built-in Tutorial:** An interactive guide on the homepage helps first-time users get started quickly.

## Backend
- **Open-Vocubulary Object Detection**: Locates the watch in user's upload photos using Grounding DINO (Zero-shot object detection model). No mannual cropping needed.
- **Rotation Alignment**: Uses "Canny Edge Detection" to detect the edge of the bracelet, and uses "PCA" to align the watch vertically (12 o'clock facing up).
- **Contour Dial Isolation**: Filters the 78% center (78% of the width & height), scores contour roundess, aspect & fill ratio, and center distance to crop the dial face.
- **2-Stage Classification**:
    - **Stage 1**: Fine-tuned **EfficientNet-B0** classifies watch into 14 Rolex families (models), including Submariner, Daytona, Datejust, GMT-Master,... (See child-folders in ./data)
    - **Stage 2**: Zero-shot CLIP (openai/clip-vit-base-patch16) ranks specific reference variants (dial color, bezel type, material,...)
- **Direct Reference Links**: Generates one-click Google Images queries for the predicted reference IDs (e.g. `116610LN`, `126610LV`).
- **Serverless Cloud API**: Hosted on Modal (NVIDIA L4 GPU) with pre-baked Hugging Face cache layers and auto scale-down to disconnect when not in use (scaledown_window = 1200s).
 

## Architecture Pipeline
![Architecture Pipeline](front_end/public/images/Workflow.drawio.png)

1. **Detect the Watch (`Grounding Dino` model)**: Scans the uploaded image for the watch and crop it out of the background.
2. **Straighten the Angle (`OpenCV + PCA`)**: Rotates the image's direction so that the watch is aligned vertically (12 o'clock facing up).
3. **Zoom into the Dial (`Contour Detection`)**: Detects the watch's dial (a round circle) and crop it out. 
4. **Identify the Rolex family (`EfficientNet-B0`)**: Classifies the watch into 1 of 14 known Rolex models (Submariner, Daytona, Datejust,...)
5. **Match the Exact Variant (`OpenAI CLIP`)**: Compares with the descriptions (e.g. bezel, dial color, material,...)for each family's variant in the catalog. 
6. **Returns the Confidence score & Ids**: Outputs the confidence score of the predictions, and the top-3 specific reference IDs (e.g., `115510LN`) with Google search link for images of that watch. 

---
## How to Run this on Local?
### Prerequisites
- Python 3.11+
- Node.js 18+
- Hugging Face Access Token (`HF_TOKEN`)

### 1. Backend Setup

```bash
# Clone repository
git clone https://github.com/AlexDaPiggie/Rolex_Finder_DeepLearning_Model.git
cd rolex_models_recognition

# Create virtual environment
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate # Linux/macOS

# Install dependencies
pip install -r requirements.txt

# Export Hugging Face token
$env:HF_TOKEN="your_hf_token"     # Windows PowerShell
# export HF_TOKEN="your_hf_token" # Linux/macOS

# Run FastAPI dev server
uvicorn src.api.standard_app:app --host 0.0.0.0 --port 8000 --reload
```

- API Base URL: `http://localhost:8000`
- Swagger Docs: `http://localhost:8000/docs`

### 2. Frontend Setup

```bash
cd front_end
npm install
npm run dev
```

- UI URL: `http://localhost:5173`

### 3. Training & Evaluation (Optional)

#### Prepare Dataset
Organize data inside `data/processed/` with class folders:
```
data/processed/
├── train/
│   ├── submariner/
│   ├── daytona/
│   └── ...
├── val/
└── test/
```

#### Train Model
Fine-tune EfficientNet-B0 on the 14 Rolex families:
```bash
python -m src.training.train --epochs 5 --batch-size 16 --learning-rate 1e-4
```
- Automatically saves the best checkpoint to `models/rolex_classifier_model.pt`.

#### Evaluate Model
Evaluate the trained checkpoint on the test set:
```bash
python -m src.training.evaluate
```

---

## Benchmark

Run `python -m src.training.benchmark --check-leakage` to measure the family classifier on the held-out test split.  The command prints per-class scores, confusion pairs and calibration, and writes a markdown summary to the `docs` folder.

| Metric (14 families, 3,731 test images) | Value |
|---|---|
| Top-1 accuracy | 99.2% |
| Top-3 accuracy | 99.9% |
| Macro F1 | 0.985 |

**Read this carefully:** this is an optimistic upper bound. The test images come from the same retailer as the training images, about 13% of them have a near-duplicate in the training set, and it measures the classifier only (not detection, alignment or variant matching) and not real phone photos.

Each `/predict` response includes `timings_ms` (decode, preprocess, classify, variant_match, total), and `/health` reports `startup_timings_ms` for model loading, so the cold start can be measured. Add `?include_steps=true` to `/predict` to get the preprocessing step images (debug only).

## Land-Dweller (family 15, added after the first release)

The Rolex Land-Dweller (2025) did not exist in the original training data, so the model could not name it.
It is now a 15th family, added without retraining the EfficientNet (the CLIP head is the live family model).

- Photos: 160 shop and hands-on photos from 127 sites, found by web image search, titles required to say Land-Dweller, curated by eye (movements, bracelets, side views and group shots removed, at most 5 per site).
- Training: the same CLIP head, with the Land-Dweller photos repeated 4 times (the other families use 10).
- Result (creator-grouped 5-fold CV, `experiments/scripts/ld_weight.py`): Land-Dweller 98% right family. The photos are mostly shop shots, so real-world recall will be lower.
- Cost: the other 14 families drop from 72.2% to 70.1% on real photos, mainly Datejust photos guessed as Land-Dweller. Retailer test set: 97.0% (was about 97%).
- Variants: 4 (Steel and White Gold, Everose Gold, Platinum, Diamond-Set Bezel) with text prompts only, no trained variant head yet.
- Not covered: the Sky-Dweller and other models still missing from the 15 families.
- `data/processed/class_mapping.json` is git-ignored: add `"land_dweller": 14` there before running the Modal scripts.

## Unknown-watch handling ("not a Rolex I know")

The family model always names the closest Rolex family, so a photo of an Omega would come back as a Rolex guess.
A gate now rejects photos that look like another brand. It is built but **off by default** (`OPEN_SET=on` turns it on).

- Score: CLIP zero-shot on the cropped watch. A softmax between "a photo of a Rolex watch" and 25 other-brand
  prompts (20 brands plus generic ones). Reject when the Rolex probability is below 0.0196.
- Threshold chosen so 5% of real Rolex photos are wrongly rejected (294 real photos, `experiments/results/open_set_gate.json`).
- Test set: 357 non-Rolex photos from 22 brand groups (open-licence and web search, curated by eye).
- Result: 84% of other-brand photos rejected, AUROC 0.97. Brands with no prompt of their own: about 77-80%.
- Weak spot: look-alikes. Tudor 8%, Omega 48%, Seiko 75% (Black Bay, Seamaster and diver styles resemble a Rolex).
- Family confidence alone is almost useless for this (AUROC 0.61), and distance to Rolex training photos is weak (0.79).
- Both numbers use the same photos that set the threshold, so treat them as slightly optimistic.
- The UI shows "Not a Rolex I know", a Google Lens link (opens Lens, no photo is sent by this site) and a
  "Show the closest Rolex anyway" option.

Files: `src/training/open_set_gate.py`, `models/open_set.pt`, `experiments/scripts/open_set.py`, `experiments/scripts/open_set_unseen.py`,
`src/collection/other_brands_web.py`.

## Serverless Cloud Deployment (Modal)

[`deploy/modal_standard.py`](deploy/modal_standard.py) configures serverless GPU execution:

- **Build-Time Model Pre-baking**: Hugging Face models (`grounding-dino-base`, `clip-vit-base-patch16`) are downloaded during container build via `.run_function()`, eliminating cold-start download latency.
- **Auto Scale-Down**: Shuts down GPU after 20 minutes idle (`scaledown_window = 1200s`). `min_containers` defaults to 0; set `ROLEX_MIN_CONTAINERS=1` when deploying to keep one GPU warm (about $0.80/hour on an L4) before showing the site to someone. Up to 3 containers run in parallel so visitors do not queue.

```bash
modal secret create rolex-huggingface HF_TOKEN=your_token
modal deploy deploy/modal_standard.py
```

---

## Repository Structure

```
Rolex_Finder_DeepLearning_Model/
├── data/                       # Scraped dataset & processed class mappings
├── front_end/                  # React + Vite frontend source
├── models/                     # PyTorch model weights (.pt)
├── src/
│   ├── api/
│   │   └── main.py             # FastAPI router, CORS, and inference endpoint
│   ├── collection/             # Web scraping scripts
│   ├── detection/
│   │   └── watch_cropper.py    # Grounding DINO detection, PCA alignment, contour dial extraction
│   ├── identify/
│   │   ├── clip_matcher.py     # Zero-shot CLIP ranking pipeline
│   │   ├── rolex_variants.json # Variant reference IDs and prompt catalog
│   │   ├── summary.py          # Output formatting utilities
│   │   └── variants.py         # Catalog lookup helpers
│   ├── inference/
│   │   ├── device.py           # Device resolver (CUDA / CPU fallback)
│   │   └── warmup.py           # Pre-warm model cache in memory
│   └── training/
│       ├── dataset.py          # PyTorch Dataset and augmentations
│       ├── evaluate.py         # Evaluation and validation metrics
│       └── train.py            # Training loop
├── deploy/                     # Modal apps and the Dockerfile
├── experiments/modal/          # Modal training and feature jobs
├── requirements.txt            # Python dependencies
└── README.md                   # Project documentation
```

---

## What are the Limitations of this Project ?
- **False Positives on images containing no watch**
    - The pipeline relies entirely on Grounding Dino with the prompt `"watch. wristwatch"` to detect whether a watch appears in the image or not. Consequently, if there's an object that looks like a watch/wristwatch, or in shape round, clocks, having bracelets,...; they would be mistaken for a watch. 
    - This problem could be addressed in the future by adding a particular watch classification model or a stricter bounding box.

- **Closed Catalog Constraints**
    - The model can only classify the 14 trained Rolex families in the catalog and could only detect among the variants for each family in [`rolex_variants.json`](assets/rolex_variants.json). Rolex pieces that don't appear in the catalog couldn't be recognized. 
    - This is a trivial problem because the catalog for Rolex families almost cover all common/uncommon Rolex watches found on the Internet. Only rare/vintange/unique off-catalog watches could run into this problem. 

- **Severless cold-start latency (~40s)**
    - Modal platform scales down to 0 CPU instances when idel to elimate hosting costs. When cold start, it takes roughly 40 seconds to spin up the container and load models into GPU memory.
    - Because this project is maintained by one person with insufficient funding, running GPU 24/7 is impossible. The website employs a simple solution for this by implementing a lightweight CPU-based warm-up ping (Loading the Modal platform right at the moment someone opens up the website). 

- **Limited model architecture exploration**
    - The classifier currently only uses fine-tuned EfficientNet-B0 without benchmarking against other modern computer vision architectures. The reason is because training and benchmarking cost a huge amount of time (training EffNet-B0 takes ~5 hours), which would expand the time cost for this project significantly, not to mention that EfficientNet-B0 has already been an outstanding architecture for this project.
    - In the future, it's worth experimenting with ConvNeXt, Swin Transformers, or deeper EfficientNet variants (B4/B7) to compare the accuracy - latency trade-offs.

- **Ambiguity in CLIP**
    - The reason why CLIP is used in the first place is because training EfficientNet-B0 on every single Rolex variant would be an incredibly tedious task, requiring huge amount of data and time training, leaving alone the size of the model and latency for loading it on Modal. Hence, CLIP emerges as the best alternative for this problem. 
    - However, because CLIP embeddings rely entirely on text description, variants with similar description (metals, style, dial,...) could easily be mistaken for one another.


---

## Data Quality Improvements

Short log of what was wrong with the data and what was done.

### Problems found
- **One source only.** All training photos come from one retailer (swisswatchexpo). Clean studio shots. Real phone photos look different.
- **Train and inference did not match.** Training used full photos. The website feeds tight dial crops.
- **Test set leaked.** Split was random per photo. Other photos of the same watch sat in train and test. First check: 13% of test images had a near-duplicate in train.
- **Some wrong labels.** Retailer category pages are not always right (for example a Datejust listed under Oyster Perpetual).
- **Very uneven classes.** Datejust about 6,000 train images. Milgauss about 150.

### What was done
1. **Benchmark first.** `python -m src.training.benchmark --check-leakage` gives top-1, top-3, per-class scores, calibration and a leak check.
2. **Group split.** `src/training/group_split.py`. All photos of one listing go to the same split. Output: `data/grouped`.
3. **Label audit with two independent signals.** `src/training/audit_labels.py`.
   - Signal 1: family named in the image file name.
   - Signal 2: what the current model predicts.
   - Both agree on another family: relabel. Signals conflict with the label and each other: remove. Model sides with the label: keep (families overlap, for example a Datejust on a President bracelet).
   - Result: 74 images relabelled from a first review page (model confident), then 17 relabelled and 10 removed by the audit. About 0.4% of the data.
4. **Removed leaked images.** `src/training/dedupe_splits.py`. 659 val/test images that copy a train image were moved to `data/grouped/_removed/leak`. Hash: 256-bit difference hash, distance 6 or less. (A first 64-bit hash flagged 96% of images. Too coarse, replaced.)
5. **Crop like the website.** `src/training/prepare_crops.py` runs detect, align, dial crop on every training image. Images where no watch is found are dropped, because the website would reject them too. Runs on a Modal GPU (`modal_train.py`).
6. **Class balance.** Loss weights by inverse class frequency (`--balance loss`).
7. **Phone-photo augmentation.** Blur, JPEG compression and glare added to training (`src/training/dataset.py`). No horizontal flips (they break dials and crown side).
8. **Open-licence real photos.** `src/collection/commons.py` collects Wikimedia Commons photos (CC0, public domain, CC BY, CC BY-SA only) with author and licence in `data/commons/manifest.csv`. Meant for a real-world test set, not mixed into training. Yield is small (few photos for rare families) and Commons rate-limits scripts hard.
9. **Preprocessing bugs fixed.** EXIF rotation, wrong dial box height, watch turned upside down by 180 degrees, black corners after rotation.

### Not done, and why
- **More retailer scraping.** Checked a few retailers. Listing pages are rendered by JavaScript, some robots.txt files set slow crawl delays for AI crawlers, and terms of use are unclear. Low gain for the risk. Better source: your own photos and consented user uploads.
- **Offline synthetic copies.** On-the-fly augmentation does the same job without storing more files.

### Still open
- A bigger, hand-checked real-world test set (20-30 photos per family, not from the retailer). It is the number that matters. Started with 73 photos, see Results.
- "Not a Rolex" negative images, to train and test out-of-scope rejection.
- Reference-level labels (for example 116508) to replace CLIP text prompts with photo retrieval.

### Results
Cleaned data: 18,826 train / 2,076 val / 2,006 test images (14 families). Leak rate of the test set: 13% before, 0.3% after (6 images).

Modal GPU run (crop, train 10 epochs with class-balanced loss, benchmark), same test split for both models:

| Model | Top-1 | Top-3 | Macro F1 | Calibration error (lower is better) |
|---|---|---|---|---|
| New model (`models/experimental/candidate.pt`, trained on cleaned, cropped data) | 99.45% | 99.90% | 0.992 | 0.003 |
| Current live model | 99.45% | 99.95% | 0.994 | 0.006 |

What this means:
- **No measurable gain on this test set.** Both score the same. The live model was trained on images that overlap this test set (old random split), so its number is inflated. The new model never saw these images, so its number is the honest one. The new model is better calibrated.
- **This test set is too easy.** Same retailer, same clean photos. It cannot show whether the new model works better on phone photos. The real-world test set (see "Still open") is needed for that.
- The crop step found a watch in all but 1 of 23,000 images, so almost nothing was dropped.
- The live model was not replaced. Compare both on real photos first.

**First real-world check.** 73 open-licence photos (Wikimedia Commons and Flickr via Openverse: wrists, shop windows, events), full pipeline through the live API: 24 of 73 correct (33%). The labels come from titles and categories, so some are wrong, and the set is small. Do not trust the exact number. It does show that the 99% above does not carry over to real photos. Collector: `src/collection/openverse.py` (rate-limited, so growth is slow). Images are private (not in the repo) because some licences forbid redistribution.

Full tables are written by `experiments/modal/modal_train.py` (see its docstring).

---

## Methods (for the project documentation)

Plain summary of how the model is trained, how the data is cleaned, and how images are preprocessed.

### 1. Image preprocessing (runs on every upload)
Code: `src/api/standard_app.py`, `src/detection/watch_cropper.py`.

1. **Decode and fix rotation.** Read EXIF orientation so sideways phone photos stand up.
2. **Find the watch.** Grounding DINO with the prompt `"watch. wristwatch."`. Best box, 12% padding. No box means "No watch found".
3. **Align.** Find the bracelet direction from edge pixels (PCA). Rotate by the shortest turn (never more than 90 degrees, so the watch is not flipped upside down). Fill rotated corners with the border colour.
4. **Dial crop.** Pick the round contour nearest the centre and crop it with 40% padding. If none is found, keep the aligned image.
5. **Classify** the family, then rank the variants (see below).

Tested on 133 real photos, accuracy by preprocessing variant (CLIP head):

| Variant | Accuracy |
|---|---|
| Whole photo | 48% |
| Detector crop only | 62% |
| Crop + align | 59% |
| Crop + align + dial crop (used) | 66% |

Alignment alone did not help. The dial crop helped most. Old bugs fixed: dial box used width instead of height, 180-degree flips, black corners, no EXIF rotation.

### 2. Model training
Code: `src/training/`.

- **Family classifier, version 1:** EfficientNet-B0 fine-tuned on retailer dial crops. `python -m src.training.train`.
- **Class balance:** loss weighted by inverse class frequency (`--balance loss`).
- **Augmentation:** `--real-aug` makes studio photos look real (`src/training/real_aug.py`): white background swapped for wood, skin, cloth, leather or dark textures with a soft shadow; close-up crops; tilt; perspective; colour; glare; blur; JPEG compression. No horizontal flips (they break dials and the crown side).
- **Two views:** train on both full studio photos and dial crops (`--data-root crops originals`), so the model copes with different crops.
- **Family classifier, version 2 (CLIP head):** the site already loads CLIP B/16 for variant matching. Its image embeddings (512 numbers) go into a linear layer trained on about 113,000 augmented samples (`experiments/modal/modal_improve.py` makes the embeddings, `src/training/clip_head.py` trains the head). CLIP was pretrained on varied web photos, so it copes with real photos better than a CNN trained on one retailer. Extra cost at inference: one small matrix multiply.
- **Variants (version 1):** CLIP zero-shot text prompts per family (`assets/rolex_variants.json`). On retailer test photos with the family given: top-1 58%, top-3 86%. Weak: Submariner (top-3 48%), Cellini, GMT-Master.
- **Variants (version 2, live):** a trained head on CLIP embeddings. Labels come for free: retailer file names contain reference numbers (for example `126303`), and each reference belongs to one catalog variant (`src/evaluation/benchmark_variants.py`). About 6,200 labelled train photos, 53 of 95 variants have 5+ photos. Final score = 30% text prompts + 70% head (variants with no photos keep the text score only). Retailer test: top-1 97.8%, top-3 99.6%. On 17 real photos with a reference in the title: top-1 59% (10 of 17) against 35% (6 of 17) for text prompts only. Re-measured on 31 real photos: top-1 48% (15 of 31), top-3 87% (27 of 31), most misses are near-twin variants. Train: `python -m src.training.variant_head` (features from `modal run experiments/modal/modal_improve.py::variants`). Set `VARIANT_MODEL=zero_shot` to turn the head off.
- **Where it runs:** training and feature extraction on Modal L4 GPUs (`experiments/modal/modal_train.py`, `experiments/modal/modal_improve.py`). Heads and comparisons run on a laptop CPU.

### 3. Data quality (details in the section above)
Group split by listing, label audit (file name text plus model), leak removal, cropping like the site, class weights, real-photo augmentation, open-licence real photos for testing.

**Real-photo test set.** 133 photos after removing race cars, non-watch images and duplicates (196 collected). Sources: Wikimedia Commons and Flickr through Openverse. Labels come from titles, so some are wrong. Never train on it. Many are NC or ND licensed, so the photos are private and not in the repo. Some licences are CC BY-NC-ND. Training on them is the owner's decision.

### 4. Results

| Model | Real photos (133) | 95% interval | Retailer test, clean |
|---|---|---|---|
| Live model (EfficientNet, retailer photos only) | 38.3% | 30-47% | 99.45% (inflated, see above) |
| EfficientNet retrained on cleaned data | 51.1% | 43-60% | 99.45% |
| EfficientNet with real-photo augmentation + two views | 54.1% | 46-62% | not yet measured |
| CLIP embeddings + linear head | 66.2% | 58-74% | 97.1% |

**Adding real photos to training (2026-11-16).** The 133 real photos were added to the head's training data (full, crop and dial views, repeated 10 times). Held-out check: 5-fold cross-validation split by photographer (`--cv-weights 0 10`), so no creator is in both train and test:

| Head | Held-out real-photo accuracy | 95% interval |
|---|---|---|
| Retailer + augmentation only | 69.9% | 62-77% |
| Plus real photos in training | 78.9% | 71-85% |

Datejust went from 48% to 67% held out. The retailer test stayed the same (97.0%). The live head is trained on all 133 photos, so it no longer has a clean real-photo test. New photos are needed for the next honest number (the collectors keep running: `src/collection/openverse.py`, `src/collection/commons.py`).

**Second round (2026-11-16): more families, fresh photos.** 140 new photos were curated (282 collected, 142 removed: race cars, pouches, straps, movements, duplicates, wrong labels) and cover all 14 families. Before training on them, the live head was scored on them through the API: **57.1% (80 of 140)**. It was weakest on Sea-Dweller (read as Submariner, 11 of 27 right), Oyster Perpetual (0 of 15) and President (4 of 12, read as Datejust). Then all 273 real photos were used with creator-grouped cross-validation: **65.6% without real photos in training, 71.4% with them** (95% interval 66-77%; weights 2 to 20 all give 70-71%). Per family it helps Sea-Dweller (41% to 70%), GMT-Master (71% to 94%) and Datejust (52% to 67%). It hurts Submariner (82% to 46%, now confused with Sea-Dweller). Oyster Perpetual (13%) and President (33%) stay weak: they look like Datejust, and the photos are vintage or ladies models. Oysterquartz has no real photos. The retailer test went from 97.1% to 96.4%. The head trained on all 273 photos is live. Yacht-Master (6), Turn-O-Graph (5) and Oysterquartz (0) are too small to trust.

**Third round (2026-11-17): 21 more photos, no redeploy.** A second Openverse run (with an API token) found 38 new photos, 21 usable (17 Submariner, 4 Sea-Dweller), so 357 real photos in total. Creator-grouped cross-validation: 65.6% without real photos in training, 72.1% with them (95% interval 67-77%), against 71.4% on 273 photos. Submariner 62%, Sea-Dweller 74% (different photo sets, so not directly comparable with the round before). The gain from 21 photos is under 1 point, below the 5-point rule, so the live head was not retrained. Rare families (Yacht-Master 6, Turn-O-Graph 5, Oysterquartz 0) still need more photos.

**Deployed:** the CLIP head is the live family classifier since 2026-11-16 (rule: clearly better on real photos; the retailer drop of 2.4 points was accepted because the old 99.45% is inflated). Roll back with `FAMILY_MODEL=effnet` and `modal deploy deploy/modal_standard.py`.

Lessons:
- A 99% score on retailer photos says little about real photos. Real photos need a real test set.
- Datejust photos are often called President (similar looking, overlapping labels). Explorer and Air-King are weak. Cellini acts as a catch-all for dark or odd backgrounds.
- Ensembling the CLIP head with the CNN did not beat the head alone.

### 5. Reproduce
```
python -m src.training.group_split
python -m src.training.audit_labels --apply
python -m src.training.dedupe_splits
modal run experiments/modal/modal_improve.py::features      # CLIP features (needs data on the Modal volume, see modal_improve.py)
modal run experiments/modal/modal_improve.py::real          # real photos through detection
python -m src.training.clip_head          # trains the head and writes a report to docs/
python -m src.training.clip_head --cv-weights 0 10 --real-weight 10   # the live head: adds real photos, prints grouped CV
```
The API uses `models/clip_head.pt` when it exists. Set `FAMILY_MODEL=effnet` to use the EfficientNet instead.

**Front end (2026-11-17).** Flat shape system (2px corners, no shadows, no gradients), results as a ranked list (best match large, no scores), an intro with "how it works" and honest accuracy, and a close-call note when two families look alike (for example Submariner and Sea-Dweller). 23 of the 95 variants show an example photo from Wikimedia Commons (CC0, public domain, CC BY, CC BY-SA, credit under each photo). The other variants show no photo. Design research notes: `design-refs/references.md`.

**How it works video.** `docs/research/animation/how_it_works.py` (Manim) makes the silent 30 s explainer on the How it works page. It uses the real result of the Datejust sample photo. Render: `python -m manim -qm docs/research/animation/how_it_works.py HowItWorks`, then encode with ffmpeg to `front_end/public/how-it-works.mp4` (H.264, about 600 KB). The page plays it only while visible and not at all for visitors who prefer reduced motion.
