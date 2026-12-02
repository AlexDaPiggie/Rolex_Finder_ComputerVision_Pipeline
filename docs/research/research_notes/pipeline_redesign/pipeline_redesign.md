# Pipeline redesign: retrieve, then re-rank

Date: 2026-11-25. Goal: fix two problems with a free setup (Render for the site, Modal $30/month for GPU).

1. The right watch is often 3rd-6th in the list, and the user has to open links to check.
2. Odd angles and unusual photos fail (no watch found, or a wrong guess).

## 1. Why the current pipeline fails

Current flow: Grounding DINO box -> PCA align -> dial contour crop -> CLIP B/16 embedding -> family head (argmax) -> variant head inside that one family.

| Weak point | Effect | Evidence in this repo |
|---|---|---|
| Hard cascade. Family is picked first (argmax), variants only searched inside it | If the family is wrong (about 28-34% of real photos), the right variant can never appear, at any rank | Family 66-72% on real photos; variant top-3 is 87% only *when the family is right* (`docs/benchmark_variants_real.md`) |
| One fixed preprocessing path | Off-angle dial is an ellipse, so the round-contour dial crop picks the wrong region or nothing. Detector threshold 0.30 drops low-score boxes, which become "No watch" | `watch_cropper.py`: `BOX_THRESHOLD = 0.30`, `DIAL_MIN_ASPECT_RATIO = 0.65`. Align step lowered accuracy (59% vs 62%) |
| Small, old encoder | CLIP B/16 at 224 px (2021). Dial text, bezel numerals, hands get lost at that size | Retailer 97% vs real 66-72%: domain gap, not capacity of the head |
| Linear head = black box | The answer is a score, no evidence. The user must open Google links to check | UX complaint |
| Near-twin variants as separate classes | Batman vs Bruce Wayne, Paul Newman vs steel Daytona split the vote, so the right one drops a rank | Most variant misses are near-twins |

Main point: the ranking problem is mostly structural (cascade plus no evidence), not only model accuracy.

## 2. What others do (research)

- **Retrieve then re-rank is the standard for fine-grained product ID.** Store-shelf and shopping-cart systems embed a gallery of a few photos per SKU, pull a shortlist by nearest neighbour, then re-rank it. New products are added by adding photos, no retraining ([shelf pipeline, arXiv 1810.01733](https://ar5iv.labs.arxiv.org/html/1810.01733), [catalog-to-real gap, arXiv 2607.09888](https://arxiv.org/pdf/2607.09888), [Visual RAG, arXiv 2504.11838](https://arxiv.org/abs/2504.11838v1)).
- **Chrono24 Watch Scanner** matches the photo against its listing database (press reports: about 15,000 watches) and learns from user interactions. Details are not public ([WatchPro](https://usa.watchpro.com/?p=50467), [WatchGecko](https://www.watchgecko.com/blogs/magazine/the-new-chrono24-watch-scanner)).
- **Embedding shortlist is good, ranking inside it is weaker.** PRISM: SigLIP picks a good top-35 but ranks it poorly; LightGlue keypoint matching on the shortlist lifted top-1 from 38.6% to 42.8% ([arXiv 2509.14985](https://arxiv.org/html/2509.14985v1)). Counter-evidence: on wine labels, keypoint re-ranking gave no gain because similar products share layouts ([arXiv 2609.33359](https://arxiv.org/pdf/2609.33359)). Rolex variants share layouts too, so keypoint re-ranking is a low-priority experiment.
- **VLM re-ranking of a shortlist helps fine-grained ID.** RAR retrieves top-k then lets a multimodal LLM pick ([arXiv 2403.13805](https://ar5iv.labs.arxiv.org/html/2403.13805)); VR-RAG does the same for bird species ([arXiv 2505.05635](https://arxiv.org/html/2505.05635v1)). A geolocalisation study found *pairwise* comparisons work, scoring each candidate alone does not ([arXiv 2603.27251](https://arxiv.org/html/2603.27251v1)).
- **Frozen embeddings + kNN / prototypes beat small trained classifiers** in few-shot fine-grained sets (FungiTastic, [arXiv 2408.13632](https://arxiv.org/pdf/2408.13632)); animal re-ID uses DINOv2 + kNN with a reject threshold ([AnimalCLEF 2025](https://arxiv.org/pdf/2509.12353v1)).
- **Encoder choice must be measured on own data.** DINOv2/v3 strong on shape, weaker on colour (matters for dial colour); SigLIP 2 beats SigLIP at all sizes ([nyris benchmark, arXiv 2603.17186](https://arxiv.org/pdf/2603.17186), [SigLIP 2, arXiv 2502.14786](https://arxiv.org/pdf/2502.14786v1)).
- **Viewpoint augmentation:** synthesising perspective views of a flat label improved one-shot label recognition over 2D augmentation ([arXiv 2404.08820](https://arxiv.org/abs/2404.08820v1)). A dial is close to a flat label, so homography warps are a cheap way to cover odd angles.
- **Detectors:** Grounding DINO is accurate but slow; YOLO-World class models are much faster with some accuracy loss ([Roboflow](https://playground.roboflow.com/models/task/open-vocabulary-object-detection)). No source tested off-angle watches; must measure.
- **Free external fallbacks:** Gemini API free tier accepts images with low rate limits ([rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)). SerpApi free plan: 250 searches/month, includes Google Lens ([pricing](https://serpapi.com/pricing)). Both send the user photo to a third party, so they need a notice and opt-in.
- **Modal:** $30/month free credits, L4 about $0.80/h, T4 about $0.59/h, per-second billing; CPU memory snapshots are GA ([Modal pricing summary](https://dupple.com/learn/modal-pricing)).

## 3. Proposed pipeline

```
upload
  |
  v
[A] Multi-view crops (no single point of failure)
    full image + detector box (low threshold, top-2 boxes) + dial crop when found
    + 2-4 cheap test-time variants (rotate 0/±15 deg, small zoom)
  |
  v
[B] Better encoder, higher resolution
    SigLIP 2 (or DINOv2/v3, chosen by benchmark) at 384 px
  |
  v
[C] Flat retrieval over ALL variants (no family gate)
    gallery: every labelled photo (6,200 retailer + 357 real + variant photos)
    score per variant = mix of kNN vote + prototype similarity + text prompt
    family = sum of its variants' scores (derived, not a gate)
  |
  v
[D] Twin grouping
    near-twin variants merged into one "look group" for ranking, split shown inside the card
  |
  v
[E] Optional re-rank, only when unsure (top-1 margin small)
    VLM sees the photo + gallery photo of each of the top 3-5, picks pairwise or abstains
  |
  v
[F] Result UI with evidence
    each candidate shows its closest gallery photo next to the user's crop
    "Is this it?" yes/no -> feeds the gallery (with consent)
```

### A. Multi-view crops instead of one fragile path
- Never return "No watch" because of one threshold. Lower `BOX_THRESHOLD` to about 0.15, keep the top 2 boxes, and always add the full image as a view. Say "no watch" only if every view scores low against the gallery (open-set score), not if the detector misses.
- Embed each view, fuse by taking the best per-variant score (max) or the mean. The repo already shows avg(full, crop, dial) at 64.7% vs dial 66.2% with the old setup; with retrieval the max-fusion usually helps more on odd photos. Measure both.
- Drop PCA alignment from the default path (it lowered accuracy). Replace with rotation test-time views (0, +15, -15 deg) which cost only extra embeddings.
- For off-angle dials: try ellipse fitting (`cv2.fitEllipse`) and warp the ellipse back to a circle (homography). This "un-tilts" the dial. Keep it as one more view, never the only one.

### B. Encoder upgrade
- Candidates: SigLIP 2 base/384 (image-text, so text prompts still work for variants without photos), DINOv2-B/14 or DINOv3-B (pure visual, often better for instance matching). Also keep CLIP B/16 as baseline.
- Pick by the creator-grouped CV already used in this repo. Rule: switch only if top-3 rises 5+ points.
- Fine-tuning comes later (step 4 in the plan). First run frozen + kNN, it costs one embedding pass.

### C. Flat retrieval (fixes the cascade)
- Search all 99 variants at once. Family becomes the sum of variant scores, so a Submariner vs Sea-Dweller mix-up no longer hides the right variant.
- Score per variant (tune weights on CV):
  - kNN: top-k nearest gallery photos vote for their variant (weighted by similarity).
  - Prototype: cosine to the mean embedding of that variant (stable for variants with few photos).
  - Text: SigLIP 2 prompt score, so the 40+ variants with under 5 photos still get a score.
- Gallery size is tiny (under 10k vectors x 768 floats = about 30 MB), so a plain matrix multiply in numpy/torch is enough. No vector DB.
- Adding a variant = add 5-20 photos, no retraining (Land-Dweller would have been a data drop).
- Reuse the existing linear heads as one more signal if CV shows they still help.

### D. Twin groups
- Build groups from the variant confusion matrix plus catalog knowledge: Batman / Bruce Wayne, Pepsi 16710 / 126710BLRO, Paul Newman / steel-bezel Daytona, Datejust dial families.
- Rank groups, then show the members inside the card ("Batman or Bruce Wayne: same look, bracelet differs"). The UI stops showing three near-identical cards and pushes a real alternative into slot 2.
- Report two metrics: exact variant top-1 and group top-1.

### E. Re-rank only when unsure (keeps cost near zero)
Options, cheapest first:
1. **Learned re-ranker on the shortlist (free, local).** Small MLP on features like kNN score, prototype score, text score, family score, view agreement. Train on CV folds. Milliseconds on CPU.
2. **Gemini free tier (free, external).** Only for low-margin cases. Prompt: user photo + gallery photo of each top-3 candidate, "which one matches, or none". Pairwise or list-wise; never trust free text, only accept an answer from the candidate list. Needs an opt-in notice because the photo leaves the site. Rate-limited, so the site must work without it.
3. **Self-hosted VLM (Qwen3-VL 4B/8B) on Modal.** No privacy issue, but a 8B model on an L4 adds 5-15 s and burns credits. Only if 2 is not acceptable.
4. **Keypoint re-rank (LightGlue).** Low priority: wine-label study saw no gain when layouts are shared.

Measure each on the real-photo set before turning it on.

### F. UX fixes (the main complaint)
- Each candidate card shows the **closest gallery photo** found by retrieval, side by side with the user's crop. The user checks by eye in place, no new tabs. This comes for free from step C.
- Show only top 3 groups by default; "more" expands to 6.
- Close-call note stays, but now driven by group margin.
- **Feedback loop:** "Is this your watch? yes / no, it is [pick]". With consent, store the embedding (not the photo, if privacy matters) and label. This is the Chrono24 learning loop and the cheapest source of real phone photos, which are the data this project lacks most. A free store: Hugging Face dataset repo (private) or Supabase free tier.
- Low confidence: offer "add a second photo" (dial face-on) and fuse both photos' scores. Competitors (WatchScanning) take up to 4 photos for this reason.

## 4. Cost (free budget check)

| Item | Now | Proposed |
|---|---|---|
| Detector | Grounding DINO base on GPU | Same, lower threshold. Later: distil to a small Apache-licensed detector (RF-DETR / RT-DETR) trained on Grounding DINO boxes plus hard angles, so the whole path can run on CPU |
| Encoder | CLIP B/16, 1 view | SigLIP 2 / DINOv2 base, 3-6 views. Base models run in about 20-40 ms per view on an L4 |
| Retrieval | Linear heads | Matrix multiply over under 10k vectors, under 5 ms |
| Re-rank | none | MLP free; Gemini free tier only on unsure cases |
| Budget | $30 covers about 37 L4 hours/month | Same envelope. Per request GPU time stays about 1 s; cold start is the real cost. Options: Modal memory snapshots to cut cold start, and drop to T4 ($0.59/h) since base models fit easily |

A full CPU path (no GPU) becomes possible once Grounding DINO is replaced by a small detector: base encoders on CPU take about 0.3-1 s per view, and Modal CPU is much cheaper than GPU. Render's free instance has too little RAM for torch models, so inference stays on Modal.

## 5. Build order (measure each step on the 357 real photos, creator-grouped CV)

| Step | Change | Expected effect | Effort |
|---|---|---|---|
| 1 | Benchmark harness: end-to-end variant top-1 / top-3 / group top-1 over all variants (not family-given) | Honest baseline for ranking, which is the user-facing number | Small |
| 2 | Flat retrieval with current CLIP embeddings (no new model) | Removes cascade loss; right variant can appear even with wrong family | Small |
| 3 | Gallery photo on each result card + twin groups | Fixes "open links to check" right away | Small (front end + API field) |
| 4 | Multi-view + low detector threshold + rotation views | Fewer "no watch", better odd angles | Medium |
| 5 | Encoder bake-off: CLIP B/16 vs SigLIP 2 vs DINOv2/v3, frozen | Likely largest accuracy jump | Medium (one Modal embedding run per model) |
| 6 | Learned re-ranker on shortlist | Better top-1 at no runtime cost | Small |
| 7 | Feedback button + consented storage | Long-term data flywheel | Medium |
| 8 | Optional: Gemini re-rank for unsure cases, homography dial views, fine-tune encoder with viewpoint warps, distilled small detector | Extra gains, each gated by benchmark | Medium-large |

Rule kept from this repo: ship a change only if it clears 5 points on real photos, or fixes a UX problem with no accuracy loss.

## 6. Risks and open questions
- Real-photo set (357) is small and labels come from titles. Group top-1 is more trustworthy than exact variant top-1.
- Retailer photos dominate the gallery. kNN may favour studio-looking matches; weight real photos higher or keep separate per-source prototypes.
- External re-rank (Gemini, SerpApi) sends user photos to third parties: opt-in only, and the site must work when quotas run out.
- No public watch-specific benchmark exists for any of this; every claim above is a lead until measured here.

## 7. Cold start target: 10-15 s max

As first written (Grounding DINO + a new encoder, both on GPU), the plan would **not** meet this. Today's cold start is about 40 s and the plan adds a model.

Where the 40 s likely goes (estimates, not measured; `/health` reports `startup_timings_ms` to confirm):
- GPU container allocation + pulling a multi-GB image (CUDA torch + baked HF models): about 5-15 s
- `import torch, transformers`: about 4-8 s
- Loading Grounding DINO base (largest), CLIP, and the EfficientNet (loaded by `warmup.py` even though the CLIP head is live): about 5-10 s
- CUDA init + dummy passes: about 3-6 s

Changes to reach 10 s (in order of effect):
1. **Remove Grounding DINO from the request path.** Replace with a small detector (RF-DETR nano / RT-DETR, about 10-30 MB) trained on Grounding DINO boxes from the 23k training images plus hard angles. Or skip detection and rely on multi-view (full image + center crops); measure which.
2. **Stop loading unused models.** EfficientNet is not used when `FAMILY_MODEL=clip_head`. One encoder only.
3. **CPU + ONNX Runtime instead of GPU + torch.** Image shrinks from several GB to a few hundred MB, import under 1 s, no CUDA init. A base encoder on CPU is about 0.2-0.5 s per view, so 3-4 views is about 1-2 s per request. Acceptable trade.
4. **Modal memory snapshots** (`enable_memory_snapshot=True`, models loaded in `@modal.enter(snap=True)`). Stable for CPU; GPU snapshots are still experimental ([Modal docs](https://modal.com/docs/guide/memory-snapshots)). Restoring loaded models from a snapshot skips import and load.
5. **Keep the existing prewarm ping** on page load: the user spends a few seconds choosing a photo, which hides part of the start.

Expected: CPU container + snapshot restore about 3-8 s cold. Needs measuring.

Alternative with no cold start at all: **Hugging Face Spaces free CPU Basic** (2 vCPU, 16 GB RAM, free, sleeps only after 48 h without visits) ([HF docs](https://huggingface.co/docs/hub/en/spaces-overview)). With the CPU/ONNX pipeline, inference could move there and stay warm, with Modal kept for training and embedding runs. Risk: one forum post claims the free CPU tier was cut; the docs still list it, verify before relying on it. Shared hardware, so speed varies.

Keeping a Modal container warm 24/7 does not fit $30: an L4 is about $576/month, and even a small CPU container (0.5 core, 1.5 GiB) is about $26/month.

### Accuracy cost of the cold-start changes

| Change | Accuracy effect | Why |
|---|---|---|
| Stop loading EfficientNet | None | Not used when the CLIP head is live |
| Memory snapshots | None | Same models, restored instead of reloaded |
| ONNX Runtime on CPU (fp32) | None (differences around 1e-5 in embeddings) | Same weights, same maths. Check: cosine between torch and ONNX embeddings above 0.9999 |
| int8 quantisation (optional) | Usually 0-1 point, can be more on fine detail | Only if CPU speed needs it; measure first |
| Replace Grounding DINO with a small detector | **The one real risk.** Estimate 0-3 points lost, possibly a gain on odd angles if trained on hard angles | In this repo the crop is worth +14 points (whole photo 48% vs detector crop 62%). A single-class "watch" detector is an easy task, but it is a guess until measured |
| CPU limits encoder size | No loss against today; it caps the upside | Base models (about 86-100M params) run in 0.2-0.5 s on CPU. Large models (300M+) would take 1.5-3 s per view, too slow |

Worst case for the detector: on photos where it misses, the pipeline falls back to the full image (48% level) for those photos only. Multi-view (full + crop + dial) softens this.

How to guarantee it: run the small detector and Grounding DINO on the same 357 real photos and compare end-to-end top-3. Ship the swap only if the drop is 1 point or less. Otherwise keep Grounding DINO and accept a longer cold start, or load it lazily only when the small detector is unsure.

## 8. Detector swap: measured (2026-11-25)

Grounding DINO (GDINO) vs YOLO11n trained on GDINO boxes. Full tables: `docs/benchmark_detector_swap.md`.

| Real photos (454), creator-grouped CV | GDINO | YOLO11n |
|---|---|---|
| Dial view (today's live pipeline) | 79.3% | 77.1% |
| Mean of full, crop, dial | 81.1% | 80.2% |
| Dial view, without Land-Dweller (294) | 69.0% | 65.6% |
| Mean of three views, without Land-Dweller | 71.4% | 70.1% |
| Non-watch photos rejected (38) | 14 | 1 |
| CPU per image (local PC, 8 threads) | 7.3 s | 27 ms |

- Plain swap fails the 1-point rule. Differences are not statistically significant, but point the wrong way.
- YOLO with three views is about level with today's live pipeline (post-hoc choice, confirm on new photos).
- Crop view is equal (box median IoU 0.98), so the loss is in the dial-crop step.
- Next try: retrain with one box per image plus no-watch images.
- GDINO loads in about 2.3 s on GPU, so removing it saves little on GPU. Its value is making a CPU path possible.
