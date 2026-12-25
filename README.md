# [Rolex Finder - Rolex Watch Identification by Photo](https://rolexfinder.onrender.com/)

**Identify a Rolex from a photo.** Upload or paste a watch photo to find its model family, likely variant, and reference number, with a matching photo to compare. Rolex Finder covers families such as the Submariner, Daytona, Datejust, and GMT-Master.

[Try the website](https://rolexfinder.onrender.com/) · [How it works](#how-it-works) · [How I got here](#how-i-got-here) · [Run it locally](#run-it-locally)

Rolex Finder is a Python computer vision project for watch identification and visual search. Its CPU-only `fast` engine uses SigLIP2 image embeddings, ONNX Runtime, and a linear classifier to identify the family, then ranks variants by image similarity. The web app serves predictions through a FastAPI backend.

## Authors
| **Phong Nguyen (Alex)** | **Huy Phan (Hertzy)** |
|---|---|
| **Machine Learning & Backend** | **Frontend Development / UI-UX Design** |
| Built the Rolex photo dataset & FastAPI backend, designed & trained machine learning pipeline, refined UI/UX design using coding agents, handled Render & Modal deployment. | Developing the website from [Figma design](https://www.figma.com/design/JvzpwAEPhSpTFqzpf72Ezh/Rolex_Recog_UI?node-id=0-1&t=oeYxbgn8zixFBz3F-0): Creating interactions, visual effects, developing UI&UX layout, testing features going live, and Vercel deployment. |
| GitHub: [@AlexDaPiggie](https://github.com/AlexDaPiggie)<br>LinkedIn: [Hoai Phong Nguyen](https://www.linkedin.com/in/hoai-phong-nguyen-9367a4384/)<br>Portfolio: [Phong Nguyen](https://phongnguyen.vercel.app/) | GitHub: [@hertzy-da-poet](https://github.com/hertzy-da-poet)<br>LinkedIn: [Huy Phan Nguyen](https://linkedin.com/in/huy-linkedin) <br>Portfolio: [Huy Phan](https://hertzy-da-poet.github.io/Hugo-Portfolio/)|

## Watch Finder Demo

![Demo: copy a Rolex photo from Google Images, paste it into Rolex Finder, press Find, then check the matching reference on Google](docs/readme/demo.gif)

[Watch in full quality (MP4)](front_end/public/demo/rolex-demo.mp4)

## Why I built this

I love watches. A lot. And one day, while looking at them, I started wondering: how would I build a model that can search for a watch?

Sure, Google can do reverse image search. But how would *I* do it, on my own? How much data does it actually take to recognise any Rolex I can think of? And what should the pipeline look like so that it takes as little effort as possible? I did not want to collect and train on every single variant. So the trick this whole project is built around is: **train only on the families (Submariner, Daytona, Datejust...), and let a pretrained model fill the gap down to the exact variant.**

Why Rolex? Simply because I'm into them: cool brand, cool history, cool designs.

I designed the website in Figma, Huy built the first version of it from that design and wired in the FastAPI backend, and I have kept refining it since. The machine learning is the part I'm telling you about below.

## Accuracy and Speed

| | Today's pipeline |
|---|---|
| Names the right family on real-world photos | **91%** first guess, **98%** in the top 3 (294 photos) |
| Names the exact variant, out of 99 | **25 of 31** first guess, 27 of 31 in the top 3 |
| Neural networks it runs | SigLIP2 (pretrained, never fine-tuned), plus a 10 MB detector that crops small watches |
| What I trained | one linear layer, about 12,000 numbers |
| Hardware | CPU only |
| Answer time | about 0.5 s warm, about 6 s from a cold start |

Version 1 used three neural networks and a GPU, took about 40 s to wake up, and got **38%** on real photos. [Here is how it went from there to here.](#how-i-got-here)

> The numbers and diagrams here describe the new pipeline (the [`fast` engine](src/engines/fast)). The public website runs on it.

---

# How it works

![The pipeline, step by step](docs/readme/pipeline.png)

The whole idea fits in one sentence: **turn the photo into a list of numbers, then see which Rolex has the most similar numbers.** Everything else is detail. Let's follow one photo through.

## 1 / Prepare the Photo and Crop the Center

Phone photos often store their rotation as a hidden tag, so first the photo is turned upright. Then it is copied into two views: the whole thing, and the centre 70%.

![Two views and a heatmap of what the model reacts to](docs/readme/views.png)

Most people point their camera *at* the watch, so a centre crop is enough. The exception is a small watch in a busy photo, where the model also reacts to rings, cars and furniture. So a tiny detector (YOLO11n, about 50 ms on a CPU) looks for the watch first. If it covers less than a quarter of the photo, the watch is cut out of the full-size photo, and that crop and its centre are identified instead.

| Shop photos shrunk onto busy backgrounds (87) | Without the crop | With the crop |
|---|---|---|
| Right family | 41 | **86** |
| Right reference in the top 3 | 17 | **67** |

Larger watches are left alone, because cropping them didn't help.

The heatmap on the right is my sanity check. I cover one small square of the photo, run the model again, and measure how much its output changed. It reacts most to the dial, not to the green cloth.

## 2 / Turn Photos Into Numbers for Comparison

Both views go through **[SigLIP2](https://huggingface.co/google/siglip2-base-patch16-256)** (base size, 256 px input). It's a vision transformer from Google that was trained on an enormous number of image and text pairs. It chops the image into a 16 × 16 grid of patches and boils the whole thing down to 768 numbers, called an *embedding*.

Think of it as coordinates. Two photos of the same watch land close together. A Submariner and a Sea-Dweller land near each other. A Submariner and a banana land far apart.

I never fine-tune this model. It's frozen, exactly as downloaded. All the Rolex knowledge lives in the cheap layers that sit on top of it.

<details>
<summary><b>How Six Image Models Compared</b></summary>

I didn't want to pick a model because it was trendy, so I ran the same test on six of them: embed the same photos, train the same linear classifier on top, score on the same real photos. I also wrote down the rule *before* running it: a new model has to beat my old one (CLIP) by at least 5 points to be worth switching.

![Comparison of six image models](docs/readme/encoders.png)

- **SigLIP2 base at 256 px** won on value: 24 points better than CLIP, at about the same speed.
- The 384 px version was basically tied and more than twice as slow.
- The big one (so400m) was the most accurate, but 5.6 s per photo on a CPU is too slow for a website.
- **DINOv2** surprised me by gaining only 4 points, so it failed the rule.

The whole experiment cost about $2 of cloud time. Code: [`experiments/scripts/encoder_test.py`](experiments/scripts/encoder_test.py).

One caveat: choosing the winner on the same photos you report flatters the winner a little.
</details>

## 3 / Check Whether the Photo Shows a Watch

People will upload anything. SigLIP2 was trained on images *and* text, so it can score a photo against a plain English sentence. The photo has to be closer to a sentence about a watch than to any sentence about something else.

![The watch check on a watch photo and on a photo of Jensen Huang](docs/readme/watch-check.png)

No second model, no extra training, basically free. In testing it let through all 925 watch photos and caught 35 of 38 non-watch ones. (The cut-off was checked on those same photos, so read that as slightly optimistic.)

## 4 / Identify the Rolex Model Family

This is the only part I trained: a single linear layer that takes the 768 numbers and outputs a probability for each of **16 families**. It runs on both views and the two answers are averaged.

It learned from about 19,000 cleaned retailer photos, plus a few hundred real-world photos that are repeated several times in training so the clean studio shots don't drown them out. Training a layer this small takes minutes, which means adding a new family is cheap. That's how the Land-Dweller (released in 2025, after my first version) got added.

## 5 / Find the Closest Rolex Variants

A family isn't an answer. "Daytona" covers watches that differ by dial colour, bezel and metal, and by a lot of money. Training a classifier on every variant would need hundreds of labelled photos of each, which don't exist for the rare ones.

So instead of *classifying* variants, I *match* them. Each of the 99 variants has a reference vector (the average embedding of its photos) and a small gallery of real photos, about 1,000 in total. Your photo is compared against all 99 at once, and the family guess from step 4 is added as a vote:

![Scoring table for four candidate variants](docs/readme/scoring.png)

Look at the last row. That GMT-Master looks a fair bit like the photo, but the family classifier is almost sure this isn't a GMT-Master, so it gets pushed far down.

The family shown on the website is simply the family of the winning variant. That way the headline and the list below it can never disagree.

<details>
<summary><b>How Match Scores Are Calculated</b></summary>

For each variant *v*:

```
similarity(v) = 0.75 × cos(photo, reference vector of v)
              + 0.25 × mean cos(photo, 3 nearest gallery photos of v)

score(v)      = 50 × similarity(v) + 6 × ln P(family of v)
```

The reference vector is stable but blurry. The nearest gallery photos help variants that are only known from a few pictures. A bigger gallery weight made things worse.

Real data needed some special cases:

- **Sky-Dweller** has no photos sorted by variant, so the family gets one shared reference vector, and written descriptions decide the order inside it.
- **Bright "Stella" dials** have their own gallery photos, which only count when your photo passes a dial-colour check. Otherwise they stole matches from ordinary watches.
- **Submariner COMEX** differs from a normal black Submariner only in tiny print the model can't read. Worse, every retailer photo labelled "COMEX" turned out to be an ordinary Submariner. So it can appear in the list but is never put first.

Code: [`src/engines/fast/identify.py`](src/engines/fast/identify.py).
</details>

## 6 / Show Reference Numbers and Matching Photos

The answer is the top 3 variants, each with its reference numbers and a real photo, picked to look as much like yours as possible. If the top two are too close to call, the site says "closest known matches" instead of pretending to be sure.

This matters more than it sounds. Version 1 gave you a name and a Google Images link and told you to check yourself. Now the proof is right next to your photo.

## Identifying a Daytona in a Busy Photo

Clean photos are easy. Here's Kevin O'Leary holding a very loud watch in a very busy room:

![The pipeline on a photo of Kevin O'Leary holding a Rainbow Daytona](docs/readme/busy-photo.png)

On the whole photo, the family classifier is only 39% sure it's a Daytona. On the cropped watch it's 77% sure, and the variant matching picks out the rainbow bezel.

---

# How I got here

The pipeline above is not what I built first.

## 1 / How the First Version Identified Watches

My first design was the obvious one: find the watch, straighten it, crop the dial, classify it.

![Version 1 pipeline](docs/readme/version-1.png)

**Grounding DINO** (a detector you can prompt with words) found the watch. Classic **OpenCV** code rotated it upright and cut out the dial. An **EfficientNet-B0** that I fine-tuned named the family. **CLIP** picked the variant by comparing the photo with text like "black dial, ceramic bezel".

It worked, and the test score was fantastic: **99.2% accuracy**.

## 2 / Why Accuracy Dropped on Real Photos

Then I tried it on photos from actual people: wrists, shop windows, events. It got 24 out of 73 right. **33%.** On a larger set of 133 real photos, **38%**.

The reasons, once I went looking:

- **Every training photo came from one retailer.** Same white background, same lighting, same angle. The model learned what *that shop's photos* look like.
- **The test set leaked.** I had split the data photo by photo, so different shots of the same watch landed in both training and testing. 13% of test photos had a near-twin in training.
- **Some labels were wrong**, and the classes were lopsided: about 6,000 Datejust photos against about 150 Milgauss.

A test that shares its source with the training data doesn't measure what you think it measures. This was the most useful thing the project taught me.

## 3 / Clean Up the Training and Test Photos

I split by listing instead of by photo, removed the near-duplicates (leak: 13% -> 0.3%), audited labels, balanced the classes, and fixed some embarrassing preprocessing bugs (ignored phone rotation, watches flipped upside down). Then I added augmentation that makes studio shots look like phone photos: blur, glare, JPEG noise, swapped backgrounds.

Real-photo accuracy went from **38% to 54%**. Real progress, still bad. The full log is in [`docs/data_quality_log.md`](docs/data_quality_log.md).

## 4 / Switch to CLIP and Train on Real Photos

The website was already loading CLIP for the variant step, and CLIP was pretrained on every kind of photo imaginable. So: what if I throw away my fine-tuned CNN, keep CLIP frozen, and train one linear layer on top?

**66%** on the same real photos. A model I barely trained crushed the one I spent hours training, because it had already seen the real world.

Then I started adding real photos to the training data, and testing only on photographers the model had never seen:

| On the same 133 real photos | Accuracy |
|---|---|
| EfficientNet, retailer photos only | 38% |
| EfficientNet, cleaned data + augmentation | 54% |
| CLIP + linear layer | 66% |
| CLIP + linear layer, trained with some real photos* | 79% |

<sub>*Measured by cross-validation, where the same setup without real photos scored 70%. As I collected more photos from more families, the score on the bigger, harder set settled around 72%.</sub>

## 5 / Simplify Watch Matching with SigLIP2

72% was a ceiling, and the reasons were built into the design:

1. **One early mistake was final.** If the family was wrong, the right variant could never appear, because I only searched inside that family.
2. **Every preprocessing step could break.** A watch seen at an angle isn't a circle, so the dial crop fails. I measured it: my rotation step actually made accuracy *worse* (62% -> 59%).
3. **It was slow.** Three models on a GPU meant about 40 seconds of staring at a spinner after any quiet period.
4. **It couldn't show its work.**

The first fix I tried was a dead end. I replaced the huge detector with a tiny YOLO model trained on its boxes. It was 270 times faster on CPU, but it was far worse at saying "that's not a watch" (it caught 1 of 38, against 14), so it failed the bar I had set.

The real fix came from the bake-off above. With SigLIP2, the plain uncropped photo scored **89%**, and all that careful dial cropping added only about a point. With CLIP it had been worth eleven. The better model had made most of my pipeline unnecessary.

So I deleted it. No detector, no rotation, no dial crop, no CNN. One model, a CPU, and variants matched against photos instead of descriptions.

Later, one piece came back. Small watches in busy photos were still going wrong, and the tiny YOLO model is good at *where* the watch is, even if it's bad at *whether* there is one. So now it only does the cropping, and SigLIP2 still decides if there's a watch at all.

| | Before | After |
|---|---|---|
| Neural networks | 3 | 1, plus a tiny detector |
| Hardware | GPU | CPU |
| Cold start | about 40 s | about 6 s |
| Right family, real photos | about 70% | 91% |
| Right variant, same 31 real photos | 15 | 25 |

<sub>The two family numbers come from different photo sets, so treat the gap as a rough guide. In the bake-off, on identical photos, it was 68% for CLIP against 92% for SigLIP2.</sub>

---

# Where it still struggles

![Accuracy per family](docs/readme/per-family.png)

- **Lookalikes.** The Datejust is the hardest big family. It comes in endless dials and bezels and borrows the looks of its siblings.
- **Rare watches.** Some families have only a handful of real test photos, so I can't honestly say how good the model is on them.
- **Tiny details.** At 256 px, the model can't read the small print that separates some variants.
- **Other brands.** It checks that there's a watch, not that it's a Rolex. Show it a Tudor and it will confidently name the closest Rolex.
- **Small test sets.** 294 photos for families and 31 for variants, with some labels taken from photo titles. Good enough to compare designs, not good enough to quote to the decimal.

<details>
<summary><b>How I test it</b></summary>

- 5-fold cross-validation on real photos, split by photographer or website, so the model is never tested on someone whose photos it trained on.
- Reference photos that are near-duplicates of a test photo (cosine similarity above 0.95) are hidden for that photo.
- The 294-photo number leaves out Land-Dweller (159 of 160) and Sky-Dweller (470 of 471), because those are mostly shop photos and would inflate it.

Code: [`src/evaluation/fast_served.py`](src/evaluation/fast_served.py). Raw results: [`experiments/results/fast_served.json`](experiments/results/fast_served.json).
</details>

---

# Run it locally

You need Python 3.11+ and Node.js 18+.

```bash
git clone https://github.com/AlexDaPiggie/Rolex_Finder_ComputerVision_Pipeline.git
cd Rolex_Finder_ComputerVision_Pipeline
pip install -r requirements.txt
```

**Backend.** The new `fast` engine needs the SigLIP2 image model exported to ONNX (about 370 MB, too big for git). The export code is in [`experiments/modal/modal_siglip.py`](experiments/modal/modal_siglip.py). Save the file as `models/siglip_vision.onnx`, then:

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

<sub>**Photo credits.** Sample Daytona: Shuntfield, CC BY-SA 4.0. [Jensen Huang at Stanford](https://commons.wikimedia.org/wiki/File:Jensen_huang_stanford_2026-04-30_011.jpg): Anders Eidesvik, CC BY 4.0. Kevin O'Leary: video frame. Variant photos: 1stdibs.com, swisswatchexpo.com, materialgood.com, chrono24.co.uk, Matt C (CC BY 2.0). Diagrams are generated by [`src/scripts/make_readme_figures.py`](src/scripts/make_readme_figures.py).</sub>

<sub>This is a personal project and is not affiliated with Rolex.</sub>
