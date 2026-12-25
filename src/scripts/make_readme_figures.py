"""
Diagrams and charts in README.md, drawn in the website's colours from saved pipeline runs and test results.

    python src/scripts/make_readme_figures.py

Needs playwright (with Chromium) and an internet connection for the fonts. Writes docs/readme/*.png.
"""
import base64
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/readme"
HOW = ROOT / "front_end/public/how"
WIDTH = 880

DEMO = json.loads((ROOT / "front_end/src/data/howItWorks.json").read_text(encoding="utf-8"))
SERVED = json.loads((ROOT / "experiments/results/fast_served.json").read_text(encoding="utf-8"))
ENCODERS = json.loads((ROOT / "experiments/results/encoder_test.json").read_text(encoding="utf-8"))["models"]

STYLE = """
@import url('https://fonts.googleapis.com/css2?family=Tienne:wght@400;700&family=Inter:wght@400;500;600;700&display=swap');
* { margin: 0; padding: 0; box-sizing: border-box; }
body { width: 880px; font-family: Inter, sans-serif; color: #1E1E1E; background: #F6F2E8; }
.sheet { padding: 28px 32px; }
h1 { font: 400 25px/1.2 Tienne, serif; color: #0B2F23; margin-bottom: 4px; }
.sub { font-size: 14px; color: #4a5750; margin-bottom: 22px; }
img { display: block; }
.box { background: #FFFDF8; border: 1.5px solid #0B2F23; border-radius: 12px; padding: 12px;
  display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
.box b { font-size: 15px; font-weight: 600; }
.box small { font-size: 12.5px; line-height: 1.4; color: #4a5750; margin-top: 4px; }
.model { background: #0B2F23; color: #FFFDF8; }
.model small { color: #c6d3cc; }
.trained { background: #F1E4BC; border-color: #8a6d1c; }
.answer { border-width: 3px; }
.row { display: flex; align-items: stretch; }
.row > .box { flex: 1; min-width: 0; }
.arrow { width: 30px; flex: none; align-self: center; height: 12px; position: relative; }
.arrow::before { content: ''; position: absolute; left: 4px; right: 8px; top: 5.25px; height: 1.5px; background: #0B2F23; }
.arrow::after { content: ''; position: absolute; right: 3px; top: 1px; border-left: 8px solid #0B2F23;
  border-block: 5px solid transparent; }
.turn { display: block; width: 100%; height: 38px; }
.credit { font-size: 11px; color: #6b746e; margin-top: 16px; }
.num { font-variant-numeric: tabular-nums; }
"""


def uri(path: Path) -> str:
    kind = "png" if path.suffix == ".png" else "jpeg"
    return f"data:image/{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


def pic(path, w, h, fit="cover", extra=""):
    return f'<img src="{uri(path)}" style="width:{w}px;height:{h}px;object-fit:{fit};border-radius:6px;{extra}">'


def pct(x):
    return f"{x * 100:.0f}%" if x >= 0.095 else f"{x * 100:.1f}%"


def family_name(key):
    hyphenated = {"gmt_master": "GMT-Master", "airking": "Air-King", "turn_o_graph": "Turn-O-Graph",
                  "yacht_master": "Yacht-Master", "sea_dweller": "Sea-Dweller", "sky_dweller": "Sky-Dweller",
                  "land_dweller": "Land-Dweller"}
    return hyphenated.get(key, key.replace("_", " ").title())


def sheet(title, sub, body, credit=""):
    credit = f'<p class="credit">{credit}</p>' if credit else ""
    return f'<div class="sheet"><h1>{title}</h1><p class="sub">{sub}</p>{body}{credit}</div>'


def turn(start, end):
    """Elbow arrow from the last box of one row down to the first box of the next."""
    return (f'<svg class="turn" viewBox="0 0 816 38"><path d="M{start} 2V18H{end}V29" fill="none" stroke="#0B2F23" '
            f'stroke-width="1.5"/><path d="M{end - 5} 28h10l-5 8z" fill="#0B2F23"/></svg>')


def pipeline():
    views = (f'<div style="display:flex;gap:8px;margin-bottom:10px">{pic(HOW / "whole.jpg", 62, 62)}'
             f'{pic(HOW / "centre.jpg", 62, 62)}</div>')
    top = f"""<div class="row">
      <div class="box">{pic(HOW / "photo.jpg", 100, 124)}<b style="margin-top:10px">1. Your photo</b>
        <small>Turned upright, long side capped at 768 px</small></div><div class="arrow"></div>
      <div class="box">{views}<b>2. Two views</b><small>Whole photo + the centre 70%. A small watch is found and cropped first</small></div>
      <div class="arrow"></div>
      <div class="box model"><div style="font:400 30px Tienne,serif;margin-bottom:10px">SigLIP2</div><b>3. Image model</b>
        <small>Pretrained, frozen. Turns each view into 768 numbers</small></div><div class="arrow"></div>
      <div class="box"><div style="font:400 28px Tienne,serif;margin-bottom:10px">watch?</div><b>4. Watch check</b>
        <small>Closer to "a watch" sentences than to anything else? If not, stop</small></div></div>"""
    bottom = f"""<div class="row">
      <div class="box trained"><div style="font:400 28px Tienne,serif;margin-bottom:10px">16</div>
        <b>5. Family classifier</b><small>The only trained layer: how likely is each of 16 families?</small></div>
      <div class="arrow"></div>
      <div class="box"><div style="display:flex;gap:6px;margin-bottom:10px">{''.join(
        pic(HOW / f"variant-{n}.jpg", 46, 46) for n in range(3))}</div>
        <b>6. Variant matching</b><small>Compare with stored photos of 99 variants, add the family's vote</small></div>
      <div class="arrow"></div>
      <div class="box answer">{pic(HOW / "match.jpg", 96, 96)}<b style="margin-top:10px">7. Daytona Panda</b>
        <small>Ref. 126500LN, with a real photo to compare by eye</small></div></div>"""
    return sheet("How a photo becomes an answer", "One pass through today's pipeline, on a CPU.",
                 top + turn(725, 126) + bottom,
                 f"Sample photo: {DEMO['photoCredit']}. Variant photos: 1stdibs.com, swisswatchexpo.com.")


def attention():
    cells = int(len(DEMO["attention"]) ** 0.5)
    heat = "".join(f'<div style="background:rgba(232,176,32,{v ** 0.6 * 0.92:.3f})"></div>' for v in DEMO["attention"])
    side = 240
    grid = (f'<div style="position:relative;width:{side}px;height:{side}px">'
            f'{pic(HOW / "whole.jpg", side, side, extra="filter:grayscale(1) brightness(.5)")}'
            f'<div style="position:absolute;inset:0;display:grid;grid-template-columns:repeat({cells},1fr);'
            f'mix-blend-mode:screen">{heat}</div></div>')

    def panel(image, title, note):
        return (f'<div style="width:{side}px">{image}<b style="display:block;font-size:15px;margin-top:10px">{title}</b>'
                f'<p style="font-size:12.5px;color:#4a5750;margin-top:3px;line-height:1.4">{note}</p></div>')

    body = ('<div style="display:flex;justify-content:space-between">'
            + panel(pic(HOW / "whole.jpg", side, side), "Whole photo", "Squashed to a square, so no part of the watch is cut off.")
            + panel(pic(HOW / "centre.jpg", side, side), "Centre 70%", "A cheap zoom. A watch under a quarter of the photo is cropped instead.")
            + panel(grid, "What the model reacts to", "Brighter = hiding that patch changes the 768 numbers more.")
            + "</div>")
    return sheet("Two views of every photo", "The heatmap is measured: cover one patch at a time, re-run the model.",
                 body, f"Sample photo: {DEMO['photoCredit']}.")


def watch_check():
    def side(key, image, verdict, colour):
        check = DEMO["watchCheck"][key]
        rows = ""
        for group, label, bar in (("watch", "Watch sentences", "#0B2F23"), ("other", "Everything else", "#A8862F")):
            rows += f'<p style="font-size:12px;font-weight:600;color:#4a5750;margin:8px 0 4px">{label}</p>'
            for s in check[group][:2]:
                rows += (f'<div style="font-size:12.5px;margin-bottom:5px">"{s["text"]}"'
                         f'<div style="display:flex;align-items:center;gap:6px;margin-top:2px">'
                         f'<div style="height:8px;width:{s["score"] * 1200:.0f}px;background:{bar};border-radius:0 4px 4px 0"></div>'
                         f'<span class="num" style="font-size:11.5px;color:#4a5750">{s["score"]:.3f}</span></div></div>')
        return (f'<div class="box" style="align-items:stretch;justify-content:flex-start;text-align:left;padding:14px">'
                f'<div style="display:flex;gap:14px">{image}<div style="flex:1">{rows}</div></div>'
                f'<b style="margin-top:10px;color:{colour};text-align:center">{verdict}</b></div>')

    body = ('<div class="row" style="gap:16px">'
            + side("sample", pic(HOW / "photo.jpg", 130, 170), "Watch. Carry on.", "#0B2F23")
            + side("noWatch", pic(HOW / "no-watch.jpg", 130, 170), "No watch. Jensen, where is it?", "#8a3b1c")
            + "</div>")
    return sheet("Step zero: is there even a watch?",
                 "The same model reads text too, so it can score a photo against plain sentences. No extra network.", body,
                 f"Left: {DEMO['photoCredit']}. Right: Jensen Huang at Stanford, Anders Eidesvik, CC BY 4.0.")


def scoring():
    head = ('<tr style="font-size:12px;color:#4a5750;text-align:left"><th></th><th>Variant</th>'
            '<th>Looks alike<br>(50 × similarity)</th><th>Family vote<br>(6 × ln probability)</th><th>Score</th></tr>')
    rows = ""
    for n, r in enumerate(DEMO["variantRows"]):
        back = "#F1E4BC" if n == 0 else "#FFFDF8"
        rows += (f'<tr style="background:{back}"><td style="padding:7px 10px">{pic(HOW / r["image"], 54, 54)}</td>'
                 f'<td style="font-weight:600">{r["name"]}</td>'
                 f'<td class="num">{r["looks"]:.1f}<span style="color:#6b746e"> ({r["similarity"]:.3f})</span></td>'
                 f'<td class="num" style="color:{"#8a3b1c" if r["penalty"] < -5 else "#1E1E1E"}">{r["penalty"]:.1f}'
                 f'<span style="color:#6b746e"> ({pct(r["familyGuess"])})</span></td>'
                 f'<td class="num" style="font-weight:700;font-size:17px">{r["score"]:.1f}</td></tr>')
    table = ('<table style="width:100%;border-collapse:separate;border-spacing:0 6px;font-size:14px">'
             f'{head}{rows}</table>')
    return sheet("Ranking the variants", "Looks do most of the work. The family classifier vetoes lookalikes from other families.",
                 table, "Variant photos: 1stdibs.com, swisswatchexpo.com, materialgood.com.")


def busy():
    b = DEMO["busy"]

    def bar(name, share, image=None, best=False):
        thumb = pic(HOW / image, 46, 46) if image else ""
        return (f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:9px">{thumb}<div style="flex:1">'
                f'<div style="display:flex;justify-content:space-between;font-size:14px;font-weight:{600 if best else 400}">'
                f'<span>{name}</span><span class="num">{pct(share)}</span></div>'
                f'<div style="height:9px;width:{share * 100:.0f}%;background:{"#0B2F23" if best else "#C9A348"};'
                f'border-radius:0 4px 4px 0;margin-top:3px"></div></div></div>')

    def label(text):
        return f'<p style="font-size:12px;font-weight:600;color:#4a5750;margin-bottom:9px">{text}</p>'

    families = "".join(bar(family_name(f["id"]), f["share"], best=n == 0) for n, f in enumerate(b["families"]))
    variants = "".join(bar(c["name"], c["share"], c["image"], n == 0) for n, c in enumerate(b["candidates"]))
    body = (f'<div style="display:flex;gap:30px">{pic(HOW / "busy.jpg", 225, 400)}<div style="flex:1">'
            f'{label("Family classifier, on the cropped watch")}{families}<div style="height:16px"></div>'
            f'{label("Variant matching: Rainbow bezel, found")}{variants}'
            f'<div class="box answer" style="margin-top:14px;flex-direction:row;gap:14px;justify-content:flex-start;text-align:left">'
            f'{pic(HOW / "busy-reference.jpg", 62, 62)}<div><b>Daytona Rainbow, ref. {b["reference"]}</b><br>'
            f'<small>The reference photo shown next to yours</small></div></div></div></div>')
    return sheet("A harder one: Kevin O'Leary and a busy room",
                 "Small watch, odd angle, a giant clock face behind it. The detector crops it out first.", body,
                 "Photo: video frame of Kevin O'Leary. Variant photos: chrono24.co.uk, Matt C (CC BY 2.0), swisswatchexpo.com.")


def version_one():
    def step(title, tool, note, cls=""):
        return f'<div class="box {cls}"><b>{title}</b><small style="font-weight:600">{tool}</small><small>{note}</small></div>'

    arrow = '<div class="arrow"></div>'
    top = ('<div class="row">' + step("1. Find the watch", "Grounding DINO", 'Text-prompted detector: "watch. wristwatch."', "model")
           + arrow + step("2. Straighten it", "OpenCV + PCA", "Rotate until the bracelet is vertical")
           + arrow + step("3. Crop the dial", "OpenCV contours", "Keep the roundest shape near the centre") + "</div>")
    bottom = ('<div class="row">' + step("4. Name the family", "EfficientNet-B0", "Fine-tuned by me on 14 families", "trained")
              + arrow + step("5. Pick the variant", "CLIP, zero-shot", "Compare with a text description of each variant", "model")
              + arrow + step("6. Answer", "Top 3 reference numbers", "With Google Images links to check them", "answer") + "</div>")
    return sheet("Version 1: six steps in a chain", "Three neural networks and a GPU. Each step trusts the one before it.",
                 top + turn(690, 126) + bottom)


def encoders():
    rows = [("CLIP B/16 (what I had)", "clip-b16"), ("DINOv2 base", "dinov2-base"), ("Marqo e-commerce B", "marqo-ecom-b"),
            ("SigLIP2 base, 256 px", "siglip2-b16-256"), ("SigLIP2 base, 384 px", "siglip2-b16-384"),
            ("SigLIP2 so400m, 384 px", "siglip2-so400m-384")]
    body = ('<div style="display:flex;font-size:12px;font-weight:600;color:#4a5750;margin-bottom:8px">'
            '<span style="width:200px">Image model</span><span style="flex:1">Right family, first guess</span>'
            '<span style="width:130px;text-align:right">CPU time, 3 views</span></div>')
    for name, key in rows:
        model = ENCODERS[key]
        top1 = model["cv"]["without_ld/mean3"]["top1"]
        millis = model["cpu"].get("onnx_ms_3") or model["cpu"]["torch_ms_3"]  # DINOv2 and Marqo were not exported
        cpu = f"{millis / 1000:.1f} s"
        chosen = key == "siglip2-b16-256"
        body += (f'<div style="display:flex;align-items:center;height:38px;font-size:14px;'
                 f'font-weight:{700 if chosen else 400};background:{"#F1E4BC" if chosen else "transparent"};border-radius:6px">'
                 f'<span style="width:200px;padding-left:8px">{name}</span><span style="flex:1;display:flex;align-items:center;gap:8px">'
                 f'<span style="width:{top1 * 420:.0f}px;height:18px;background:{"#0B2F23" if chosen else "#8d9c94"};'
                 f'border-radius:0 4px 4px 0"></span><span class="num">{top1 * 100:.1f}%</span></span>'
                 f'<span class="num" style="width:130px;text-align:right;padding-right:8px">{cpu}</span></div>')
    return sheet("The bake-off: six image models, same photos, same crops",
                 "294 real photos (3 views each), split by photographer. Only a linear classifier is trained on top of each model.", body)


def per_family():
    items = sorted(SERVED["per_family"].items(), key=lambda kv: (-kv[1]["top1"] / kv[1]["photos"], -kv[1]["photos"]))
    body = ""
    for key, s in items:
        share = s["top1"] / s["photos"]
        small = s["photos"] < 10
        colour = "#c4cbc6" if small else ("#A8862F" if share < 0.9 else "#0B2F23")
        body += (f'<div style="display:flex;align-items:center;height:27px;font-size:13.5px">'
                 f'<span style="width:150px">{family_name(key)}</span>'
                 f'<span style="width:500px"><span style="display:block;width:{share * 500:.0f}px;height:15px;'
                 f'background:{colour};border-radius:0 4px 4px 0"></span></span>'
                 f'<span class="num" style="width:56px;font-weight:600;text-align:right">{share * 100:.0f}%</span>'
                 f'<span class="num" style="flex:1;text-align:right;color:#6b746e">{s["top1"]} of {s["photos"]}</span></div>')

    def key(colour, text):
        return (f'<span style="display:inline-flex;align-items:center;gap:6px;margin-right:20px">'
                f'<i style="width:12px;height:12px;border-radius:3px;background:{colour}"></i>{text}</span>')

    legend = ('<p style="font-size:12.5px;color:#4a5750;margin-top:14px">' + key("#0B2F23", "90% or better")
              + key("#A8862F", "below 90%") + key("#c4cbc6", "under 10 photos, don't trust it") + "</p>")
    return sheet("Where it is strong, where it is weak", "First-guess accuracy per family on real photos the model never trained on.",
                 body + legend)


def demo_placeholder():
    body = ('<div style="height:380px;border:1.5px dashed #0B2F23;border-radius:12px;background:#FFFDF8;display:flex;'
            'flex-direction:column;align-items:center;justify-content:center;gap:8px">'
            '<span style="font:400 30px Tienne,serif;color:#0B2F23">Demo video goes here</span>'
            '<span style="font-size:14px;color:#4a5750">A new recording is on the way.</span></div>')
    return f'<div class="sheet">{body}</div>'


FIGURES = {"demo-placeholder": demo_placeholder, "pipeline": pipeline, "views": attention, "watch-check": watch_check, "scoring": scoring, "busy-photo": busy,
           "version-1": version_one, "encoders": encoders, "per-family": per_family}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": 100}, device_scale_factor=2)
        for name, draw in FIGURES.items():
            page.set_content(f"<style>{STYLE}</style>{draw()}", wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            page.screenshot(path=OUT / f"{name}.png", full_page=True)
            print(name)
        browser.close()


if __name__ == "__main__":
    main()
