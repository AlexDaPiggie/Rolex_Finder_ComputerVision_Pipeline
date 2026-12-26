"""Draw the YouTube thumbnail: one real Rolex goes through a network and lands on the map of real embeddings.

Writes thumbnail.html, then Chrome takes thumbnail.png (1280x720, drawn at 2x and scaled down).
The watches on the map are photos of scene 7 (cutouts.py). They start from their real CLIP coordinates
(scene7.json) and are pushed apart until each one is visible, so the map is a drawing, not a measurement.
Gold only means "the answer".

    python make.py [check_sheet.png]
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
BOARD = HERE.parent / "storyboard" / "assets"
CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
W, H = 1280, 720
BG, GRID, WIRE, CREAM, GOLD = "#0B2F23", "#6F9A8A", "#A9C4B8", "#F6F2E8", "#E3B84F"
WATCH, WATCH_WIDTH = (270, 372), 500  # middle of the dial on the picture
CROWN = (536, 420)
TITLE = "Can AI name<br>a Rolex?"

# Camera: level, 1.3 above the floor, so vertical lines stay vertical while the floor and walls get true perspective.
FOCAL, EYE, CORNER, YAW = 1000, 1.30, (-0.02, 6.0), np.radians(13)
CENTER = (862, 318)  # vanishing height and middle of the camera on the picture
SIZE = (3.0, 1.62, 2.8)  # room: right, up, toward the viewer
FAMILIES = [6, 4, 4]  # Daytona (with the answer), Submariner, Datejust: the order of SHOWN
SHOWN = "037 041 046 034 035 118 105 109 116 019 015 009 024".split()
BIG, SMALL = 0.37, 0.245  # width of the answer and of the other watches, in room units


def cam(right, up, near):
    """Room point to screen x, y and scale (pixels per unit)."""
    c, s = np.cos(YAW), np.sin(YAW)
    k = FOCAL / (CORNER[1] - right * s - near * c)
    return CENTER[0] + k * (CORNER[0] + right * c - near * s), CENTER[1] - k * (up - EYE), k


def line(a, b, color, width, opacity=1.0):
    return (f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
            f'stroke="{color}" stroke-width="{width:.2f}" opacity="{opacity:.2f}"/>')


def dot(c, r, fill, edge=BG, width=1.5):
    return f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r}" fill="{fill}" stroke="{edge}" stroke-width="{width}"/>'


def grid(point, long, wide, step=0.1):
    """Fine grid on one face; every fifth line is stronger."""
    out = []
    for i in range(int(round(long / step)) + 1):
        main = i % 5 == 0
        out.append(line(point(i * step, 0), point(i * step, wide), GRID, 1.1 if main else 0.6, 0.50 if main else 0.22))
    for i in range(int(round(wide / step)) + 1):
        main = i % 5 == 0
        out.append(line(point(0, i * step), point(long, i * step), GRID, 1.1 if main else 0.6, 0.50 if main else 0.22))
    return out


def room():
    """Floor, back wall and the three axes with ticks. The other two axes run out of the picture."""
    x, y, z = SIZE
    out = ['<g mask="url(#fade)">', *grid(lambda a, b: cam(a, 0, b), x, z), *grid(lambda a, b: cam(a, b, 0), x, 1.6), "</g>"]
    o = cam(0, 0, 0)
    out += [line(o, cam(x, 0, 0), CREAM, 2), line(o, cam(0, y, 0), CREAM, 2)]
    out += ['<g mask="url(#fade)">', line(o, cam(0, 0, z), CREAM, 2), "</g>"]
    for i in range(1, 29):
        t, long = i * 0.1, 2.0 if i % 5 == 0 else 1.0
        out.append(line(cam(t, 0, 0), cam(t, 0.022 * long, 0), CREAM, 1.2))
        if t < 1.55:
            out.append(line(cam(0, t, 0), cam(0.022 * long, t, 0), CREAM, 1.2))
    top = cam(0, y, 0)
    out.append(f'<polygon points="{top[0]:.1f},{top[1] - 11:.1f} {top[0] - 5:.1f},{top[1] + 3:.1f} {top[0] + 5:.1f},{top[1] + 3:.1f}" fill="{CREAM}"/>')
    return out


def spread(p, wide):
    """Push watches apart sideways and up or down, a little at a time. The first one stays where it is."""
    p, home = p.copy(), p.copy()
    family = np.repeat(range(3), FAMILIES)
    for step in range(1500):
        if step < 1000:
            p[1:] += (home[1:] - p[1:]) * 0.01
        for i in range(len(p)):
            for j in range(i):
                gap = (p[i] - p[j])[:2]
                apart = 1 if family[i] == family[j] else 1.45  # leave air between families
                need = apart * (wide[i] + wide[j]) / 2 * np.array([1.0, 1.22])  # watches are taller than wide
                far = np.linalg.norm(gap / need)
                if far < 1:
                    push = gap / max(far, 0.05) * (1 - far) * 0.3
                    p[i, :2] += push * (1 if j == 0 else 0.5)
                    p[j, :2] -= push * (0 if j == 0 else 0.5)
        left = (p[:, 0] < p[0, 0] + 0.05) & (abs(p[:, 1] - p[0, 1]) < 0.30)  # keep the way of the gold line free
        left[0] = False
        p[left, 1] += np.where(p[left, 1] > p[0, 1], 0.01, -0.01)
        p[1:, 0] = p[1:, 0].clip(0.20, 2.08)
        p[1:, 1] = p[1:, 1].clip(0.17, 1.42)
    return p


def watches():
    """Shadows, then watches from far to near. Returns the drawing and where the gold path ends."""
    data = json.loads((BOARD / "scene7.json").read_text())
    photos = {p["tile"]: p["xyz"] for p in data["photos"]}
    every = np.array([*photos.values(), data["hero"]])
    v = (np.array([data["hero"], *(photos[n] for n in SHOWN)]) - every.min(0)) / np.ptp(every, 0)
    spots = np.column_stack([0.42 + 1.60 * (1 - v[:, 0]), 0.28 + 1.05 * v[:, 1], 0.10 + 1.50 * (1 - v[:, 2])])
    # The answer sits level with the crown, and the other Daytonas move up with it.
    lift = EYE - (CROWN[1] - CENTER[1]) / cam(*spots[0])[2] - spots[0, 1]
    spots[:FAMILIES[0], 1] += lift
    wide = np.array([BIG] + [SMALL] * len(SHOWN))
    spots = spread(spots, wide)
    files = ["../storyboard/assets/panda_cut.png"] + [f"watches/{n}.png" for n in SHOWN]
    shadows, items = [], []
    for i in np.argsort(spots[:, 2]):
        spot = spots[i]
        x, y, k = cam(*spot)
        w, h = Image.open(HERE / files[i]).size
        w, h = wide[i] * k, wide[i] * k * h / w
        fx, fy, _ = cam(spot[0], 0, spot[2])
        shadows.append(f'<ellipse cx="{fx:.1f}" cy="{fy:.1f}" rx="{0.45 * w:.1f}" ry="{0.11 * w:.1f}" fill="#03130D" opacity=".55" filter="url(#soft)"/>')
        shadows += [line((fx, y), (fx, fy), CREAM, 0.8, 0.38), dot((fx, fy), 1.6, CREAM, "none", 0)]
        light = 1 if i == 0 else min(1.0, 0.72 + 0.28 * spot[2] / 1.2)  # far watches are darker
        items.append(f'<image href="{files[i]}" x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" '
                     f'style="filter: brightness({light:.2f}) drop-shadow(0 3px 3px rgba(2,14,9,.55))"/>')
    x, y, k = cam(*spots[0])
    return shadows + items, (x - 0.46 * BIG * k, y)


def network(goal):
    """Small network. Line strength is the weight, node fill is how active the node is; the last layer
    has three nodes because the map has three coordinates. All layers share one level center line, so the shape is symmetric."""
    rng = np.random.default_rng(5)
    xs, counts, pitch = (592, 645, 698, 751, 804), (3, 5, 7, 5, 3), 52
    layers = [[(x, CROWN[1] + (i - n // 2) * pitch) for i in range(n)] for x, n in zip(xs, counts)]
    steps = (-1, 1, -1, 1, -1)  # gold zigzag, in dots below the center line; it never uses a center dot
    path = [layer[len(layer) // 2 + k] for layer, k in zip(layers, steps)]
    wires, nodes = [], []
    for a, b in zip([[CROWN], *layers], layers):
        for p in a:
            for q in b:
                w = rng.uniform(0.3, 0.8) if len(a) > 1 else 0.5
                wires.append(line(p, q, WIRE, 0.8 + 0.7 * w, 0.25 + 0.6 * w))
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in [CROWN, *path, goal])
    gold = f'<polyline points="{pts}" fill="none" stroke="{GOLD}" stroke-width="4" stroke-linejoin="round"/>'
    for layer in layers:
        for p in layer:
            on = p in path
            nodes.append(dot(p, 11 if on else 10, BG, GOLD if on else CREAM, 2))
            heat = 1 if on else rng.uniform(0, 0.55)
            nodes.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="{11 if on else 6.5}" fill="{GOLD if on else CREAM}" opacity="{heat:.2f}"/>')
    return [*wires, gold, *nodes, dot(goal, 5, GOLD)]


def page():
    things, goal = watches()
    w, h = Image.open(BOARD / "panda_cut.png").size
    height = WATCH_WIDTH * h / w
    # The dial is not in the middle of the cutout: 46% from the left, 40.7% from the top.
    watch = (f'<image href="../storyboard/assets/panda_cut.png" x="{WATCH[0] - 0.46 * WATCH_WIDTH:.1f}" y="{WATCH[1] - 0.407 * height:.1f}" '
             f'width="{WATCH_WIDTH}" height="{height:.1f}"/>')
    return f"""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Rolex Finder thumbnail</title>
<style>
@font-face {{ font-family: Caslon; font-weight: 500; src: url(fonts/libre-caslon-condensed-500-latin.woff2) format("woff2"); }}
html {{ background: {BG}; }}
body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: {BG}; position: relative; }}
svg {{ position: absolute; inset: 0; }}
h1 {{ position: absolute; left: 586px; top: 30px; margin: 0; color: {CREAM}; font: 500 95px/1.02 Caslon, serif; letter-spacing: -0.012em; }}
</style>
<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="A Rolex goes through a neural network and lands among watches of the same family">
<defs>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="0"><stop offset=".56" stop-color="#000"/><stop offset=".68" stop-color="#fff"/></linearGradient>
<mask id="fade" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="url(#g)"/></mask>
<filter id="soft" x="-50%" y="-100%" width="200%" height="300%"><feGaussianBlur stdDeviation="4 2"/></filter>
</defs>
{"".join(room())}{"".join(things)}{"".join(network(goal))}{watch}</svg>
<h1>{TITLE}</h1></html>"""


if __name__ == "__main__":
    html, png = HERE / "thumbnail.html", HERE / "thumbnail.png"
    html.write_text(page(), encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=2", f"--window-size={W},{H}",
                    "--allow-file-access-from-files", "--virtual-time-budget=4000", f"--screenshot={png}", html.as_uri()],
                   check=True, capture_output=True, timeout=60)
    big = Image.open(png).convert("RGB")
    big.resize((W, H), Image.LANCZOS).save(png)
    if len(sys.argv) > 1:  # check sheet: sizes at which YouTube shows it
        sheet = Image.new("RGB", (980, 230), "#0F0F0F")
        x = 10
        for w in (360, 246, 168, 120):
            sheet.paste(big.resize((w, w * 9 // 16), Image.LANCZOS), (x, 12))
            x += w + 20
        sheet.save(sys.argv[1])
