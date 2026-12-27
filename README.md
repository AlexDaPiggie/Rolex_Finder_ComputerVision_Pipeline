# [Rolex Finder (Click to see the website)](https://rolexfinder.onrender.com/)

Rolex Finder is a Python computer vision project for watch identification and visual search. Its CPU-only `fast` engine uses SigLIP2 image embeddings, ONNX Runtime, and a linear classifier to identify the family, then ranks variants by image similarity. The web app serves predictions through a FastAPI backend.

[Try the website](https://rolexfinder.onrender.com/) · [The story of the current version](#the-story-of-the-current-version) · [How it works](#how-it-works) · [How I got here](#how-i-got-here) · [Run it locally](#run-it-locally)

## Authors
| **Phong Nguyen (Alex)** | **Huy Phan (Hertzy)** |
|---|---|
| **Machine Learning & Backend** | **Frontend Development / UI-UX Design** |
| Built the Rolex photo dataset & FastAPI backend, designed & trained machine learning pipeline, refined UI/UX design using coding agents, handled Render & Modal deployment. | Developing the website from [Figma design](https://www.figma.com/design/JvzpwAEPhSpTFqzpf72Ezh/Rolex_Recog_UI?node-id=0-1&t=oeYxbgn8zixFBz3F-0): Creating interactions, visual effects, developing UI&UX layout, testing features going live, and Vercel deployment. |
| GitHub: [@AlexDaPiggie](https://github.com/AlexDaPiggie)<br>LinkedIn: [Hoai Phong Nguyen](https://www.linkedin.com/in/hoai-phong-nguyen-9367a4384/)<br>Portfolio: [Phong Nguyen](https://phongnguyen.vercel.app/) | GitHub: [@hertzy-da-poet](https://github.com/hertzy-da-poet)<br>LinkedIn: [Huy Phan Nguyen](https://linkedin.com/in/huy-linkedin) <br>Portfolio: [Huy Phan](https://hertzy-da-poet.github.io/Hugo-Portfolio/)|

## Watch Finder Demo

![Demo: copy a Rolex photo from Google Images, paste it into Rolex Finder, press Find, then check the matching reference on Google](docs/readme/demo.gif)

---

# The story of the current version

How I built this project and why it ended up with its current design. [Click to watch on YouTube](https://www.youtube.com/watch?v=t9LQUwplgLk):

<a href="https://www.youtube.com/watch?v=t9LQUwplgLk"><img src="docs/video/thumbnail/thumbnail.png" alt="Video: the story of the current version of Rolex Finder" width="400"></a>

---

# How it works

![System diagram and table of model files](docs/readme/architecture.png)

**Figure 1. System.** (a) Static site calls one API, which runs the [`fast`](src/engines/fast) engine on CPU. (b) Everything it needs sits in memory: no database, no PyTorch. Scales to zero when idle. Deploy file: [`modal_fast.py`](deploy/modal_fast.py).

![Pipeline from photo to family, variants and reference numbers](docs/readme/pipeline.png)

**Figure 2. Pipeline.** One photo, one pass. Each head is one matrix product with the photo's embedding. Matrix patterns are illustrative; all other figures show real output.

## 1 / Crop gate

![Small watch detected and cropped; Daytona probability rises from 39% to 77%](docs/readme/crop-gate.png)

**Figure 3. Crop gate.** (a) Red: detected box. White: crop, box + 8% margin. (b, c) Encoder input without and with the crop. (d) Daytona probability goes from 39% to 77%.

- Crops only if the watch covers under 25% of the photo. Larger: no gain in tests, so skipped.
- Cropped: views are the crop and its centre 70%, and the whole photo is still used for step 3. Not cropped: the whole photo and its centre 70%.
- Code: [`crop.py`](src/engines/fast/crop.py), [`runtime.py`](src/engines/fast/runtime.py)

## 2 / Encoder

![Input, patches, embedding and occlusion map of the sample photo](docs/readme/encoder.png)

**Figure 4. Encoder.** [SigLIP2 base](https://huggingface.co/google/siglip2-base-patch16-256), never fine-tuned. (a, b) Photo squashed to 256 px, nothing cut off. (c) Output vector, length 1. (d) Hide one patch at a time, measure how much the vector changes: the dial matters most.

- Similar watches get similar vectors. Later steps read only these, never pixels.
- Code: [`siglip_onnx.py`](src/engines/common/siglip_onnx.py)

## 3 / Watch check

![Similarity of two photos to 5 watch sentences and 12 other sentences](docs/readme/watch-check.png)

**Figure 5. Watch check.** SigLIP2 also embeds text, so a photo can be compared with sentences. Vertical lines: best score per group. Margin = best watch sentence minus best other sentence; below 0 means no watch.

- Accepts 925 of 925 watch photos, rejects 35 of 38 others. Cut-off checked on these same photos, so slightly optimistic.
- Code: `is_watch` in [`identify.py`](src/engines/fast/identify.py)

## 4-5 / Family head and variant ranking

![Similarity against family log-probability for all variants, and score breakdown of the top ones](docs/readme/scoring.png)

**Figure 6. Variant ranking.** (a) Each dot is one variant; score grows toward the top right. (b) Similar-looking watches of an unlikely family lose most of their score. The sample is a Panda, ranked 2nd by a narrow margin: near-identical variants are the weak spot.

$$s_v = 50\,\mathrm{sim}(q, v) + 6\,\ln p_{f(v)} \qquad \mathrm{sim}(q, v) = 0.75\,(q \cdot \bar{v}) + 0.25\,\mathrm{top3}(q, G_v)$$

- $q$: photo vector. $\bar{v}$: average photo of the variant. $\mathrm{top3}(q, G_v)$: mean similarity to its 3 nearest gallery photos, shifted to the same average level. $p_{f(v)}$: probability of its family.
- Family shown = family of the best variant, so the two never disagree.
- Special cases: bright "Stella" photos count only if the dial passes a color check; 5 rare variants told apart by tiny dial print are never put first.
- Code: [`identify.py`](src/engines/fast/identify.py)

## 6 / Reference search

![Similarity of the sample photo to stored Daytona photos, by reference number](docs/readme/reference-search.png)

**Figure 7. Reference search.** (a) Each dot is one stored photo. A reference scores as its closest photo (diamond); top 3 are returned. First 10 references shown. (b) Same scores for the whole family.

- Dial color: one linear layer on the same vector. Nickname (Hulk, Pepsi...): from the catalog, shown only if the dial color fits.
- Code: [`references.py`](src/engines/fast/references.py)

---

# Model files

![How each model file is built from data](docs/readme/training.png)

**Figure 8. Offline build.** Grey: trained here. Black: pretrained. White: stored vectors.

- New variant = add photos, recompute vectors. New family = refit one linear layer.
- Build command per file: `ARTIFACT_SOURCES` in [`registry.py`](src/engines/registry.py)

---

<a id="how-i-got-here"></a>

# Accuracy

![Accuracy by task and by family with 95% intervals](docs/readme/evaluation.png)

**Figure 9. Accuracy on held-out photos.** Bars and lines through the points: 95% intervals (Wilson). (b) Open circles: under 10 photos, too few to judge.

- **Family:** 5-fold cross-validation, split by photographer or website. Leaves out Land-Dweller (159 of 160) and Sky-Dweller (470 of 471): mostly easy shop photos.
- **Variant:** 31 photos, also used to pick the scoring rule, so slightly optimistic.
- **Reference, dial color:** 50 real-world photos + 87 from a shop never used for training. References compared by digits only.
- Real-world test photos: stored near-copies (cosine above 0.95) are hidden.
- **Limits:** small dial print is unreadable at 256 px. Other brands get the closest Rolex.
- Code: [`fast_served.py`](src/evaluation/fast_served.py), [`reference_accuracy.py`](src/evaluation/reference_accuracy.py). Numbers: [`readme_metrics.json`](experiments/results/readme_metrics.json)

# Speed

![Server time split into detector, SigLIP2 and the rest](docs/readme/latency.png)

**Figure 10. Server time.** Median of 10 warm requests each to the live API. Varies by host machine: another run the same day gave 427 and 535 ms. Upload and cold start not included.

---

# Run it locally

You need Python 3.11+ and Node.js 18+.

```bash
git clone https://github.com/AlexDaPiggie/Rolex_Finder_ComputerVision_Pipeline.git
cd Rolex_Finder_ComputerVision_Pipeline
pip install -r requirements.txt
```

**Backend.** The `fast` engine needs the SigLIP2 image model exported to ONNX (about 370 MB, too big for git). The export code is in [`experiments/modal/modal_siglip.py`](experiments/modal/modal_siglip.py). Save the file as `models/siglip_vision.onnx`, then:

```bash
pip install onnxruntime
uvicorn src.api.fast_app:app --port 8000
```

No export? The older `standard` engine (detector + CLIP) runs straight from a clone and downloads its weights on first start:

```bash
uvicorn src.api.standard_app:app --port 8000
```

**Website**, in a second terminal. Put `VITE_API_URL=http://localhost:8000` in `front_end/.env.development.local`, then:

```bash
cd front_end
npm install
npm run dev
```

It opens at `http://localhost:5173`.

---

<sub>**Photo credits.** Sample Daytona: Shuntfield, CC BY-SA 4.0. [Jensen Huang at Stanford](https://commons.wikimedia.org/wiki/File:Jensen_huang_stanford_2026-04-30_011.jpg): Anders Eidesvik, CC BY 4.0. Kevin O'Leary: video frame. Variant photos: chrono24.co.uk, chrono24.com, 1stdibs.com, swisswatchexpo.com, thekeystone.com. Figures are generated by [`src/scripts/make_readme_figures.py`](src/scripts/make_readme_figures.py).</sub>

<sub>This is a personal project and is not affiliated with Rolex.</sub>
