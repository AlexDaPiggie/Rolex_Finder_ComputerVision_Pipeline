"""
Figures in README.md, in the style of a research paper: serif type, thin lines, lettered panels, black and white.

Counts come from the saved models, the worked example from running the fast engine on sample photos, and the scores
from experiments/results/readme_metrics.json. Captions and photo credits are in README.md.

    python src/scripts/make_readme_figures.py            # all figures
    python src/scripts/make_readme_figures.py scoring    # only these

Needs models/siglip_vision.onnx and matplotlib. Writes docs/readme/*.png.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402
from PIL import Image, ImageOps  # noqa: E402

from src.engines.common.siglip_onnx import load_full_image  # noqa: E402
from src.engines.fast.identify import family_probabilities  # noqa: E402
from src.engines.fast.runtime import load_models, photo_views  # noqa: E402
from src.engines.standard.gate_prompts import NOT_WATCH_PROMPTS, WATCH_PROMPTS  # noqa: E402

OUT = ROOT / "docs/readme"
SAMPLES = ROOT / "assets/how_it_works"
GALLERY = ROOT / "assets/gallery/variant_gallery"
METRICS = json.loads((ROOT / "experiments/results/readme_metrics.json").read_text(encoding="utf-8"))
WIDTH = 7.2  # inches
# Red marks only what is boxed, stopped or wrong.
INK, MID, LIGHT, PALE, RED = "#000000", "#808080", "#bdbdbd", "#ececec", "#b2182b"
NAMES = {"gmt_master": "GMT-Master", "airking": "Air-King", "turn_o_graph": "Turn-O-Graph", "yacht_master": "Yacht-Master",
         "sea_dweller": "Sea-Dweller", "sky_dweller": "Sky-Dweller", "land_dweller": "Land-Dweller"}
plt.rcParams.update({
    "font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 9, "axes.linewidth": 0.6,
    "axes.titlesize": 9.5, "axes.labelsize": 9, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5,
    "xtick.direction": "in", "ytick.direction": "in", "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "legend.frameon": False, "hatch.linewidth": 0.5, "lines.linewidth": 0.8,
})


def family_name(key):
    return NAMES.get(key, key.replace("_", " ").title())


def wilson(right, total, z=1.96):
    """95% interval of a share, as (low, high)."""
    p, d = right / total, 1 + z * z / total
    middle, half = (p + z * z / (2 * total)) / d, z / d * np.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return middle - half, middle + half


class Run:
    """The fast engine's intermediate values for one photo."""

    def __init__(self, name):
        self.detector, self.encoder, self.engine = load_models()
        self.photo = load_full_image((SAMPLES / name).read_bytes())
        self.box = self.detector.find(self.photo)
        self.views, self.area = photo_views(self.photo, self.detector)
        embeddings = self.encoder.embed(self.views)
        self.whole = embeddings[0]
        self.probs = self.families(embeddings[-2:])
        query = embeddings[-2:].mean(axis=0)
        self.query = query / np.linalg.norm(query)

    def families(self, embeddings):
        m = self.engine
        return family_probabilities(embeddings, m.weight, m.bias, m.scale)


class Canvas:
    """A blank drawing area measured in inches, y upwards."""

    def __init__(self, height):
        self.fig = plt.figure(figsize=(WIDTH, height))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set(xlim=(0, WIDTH), ylim=(0, height))
        self.ax.axis("off")

    def text(self, x, y, text, size=9, **kw):
        self.ax.text(x, y, text, fontsize=size, **{"ha": "center", "va": "center", "linespacing": 1.25, **kw})

    def box(self, x, y, w, h, title="", note="", fill="white", ink=INK, dashed=False, size=9.5):
        """Box centred on (x, y)."""
        self.ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc=fill, ec=ink, lw=0.8, ls=(0, (4, 3)) if dashed else "-"))
        color = "white" if fill == INK else INK
        shift = 0.075 * (note.count("\n") + 1) if note else 0
        self.text(x, y + shift, title, size, color=color, weight="bold")
        if note:
            self.text(x, y - 0.09, note, 8.3, color=color)

    def trapezoid(self, x, y, w, h1, h2, title, note="", fill="white"):
        """Network block: height h1 on the left, h2 on the right."""
        self.ax.add_patch(Polygon([(x - w / 2, y - h1 / 2), (x - w / 2, y + h1 / 2), (x + w / 2, y + h2 / 2), (x + w / 2, y - h2 / 2)],
                                  fc=fill, ec=INK, lw=0.8))
        color = "white" if fill == INK else INK
        self.text(x, y + (0.09 if note else 0), title, 9.5, color=color, weight="bold")
        if note:
            self.text(x, y - 0.11, note, 8, color=color)

    def arrow(self, *points, label="", at=None, ink=INK, dashed=False, **kw):
        """Straight segments through the points, with a head at the last one."""
        for a, b in zip(points[:-2], points[1:-1]):
            self.ax.plot(*zip(a, b), color=ink, lw=0.8, solid_capstyle="projecting", ls=(0, (4, 3)) if dashed else "-")
        self.ax.annotate("", points[-1], points[-2], arrowprops={"arrowstyle": "-|>,head_width=0.16,head_length=0.32", "lw": 0.8, "color": ink,
                                                                  "shrinkA": 0, "shrinkB": 0, "ls": (0, (4, 3)) if dashed else "-"})
        if label:
            self.text(*at, label, 8.3, color=ink, **kw)

    def image(self, picture, x, y, w, h, edge=INK, z=2):
        """Picture centred on (x, y), stretched to w by h."""
        self.ax.imshow(np.asarray(picture.convert("RGB")), extent=(x - w / 2, x + w / 2, y - h / 2, y + h / 2), aspect="auto", zorder=z, interpolation="lanczos")
        self.ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fill=False, ec=edge, lw=0.6, zorder=z))
        self.ax.set(xlim=(0, WIDTH), ylim=(0, self.fig.get_figheight()))

    def matrix(self, x, y, w, h, cells, rows, seed, dark=False):
        """Small grey-level matrix, for illustration of a vector or weight table."""
        values = np.random.default_rng(seed).uniform(0.15 if dark else 0.45, 1, (rows, cells))
        self.ax.imshow(values, cmap="gray", vmin=0, vmax=1, extent=(x - w / 2, x + w / 2, y - h / 2, y + h / 2), aspect="auto", zorder=2, interpolation="nearest")
        self.ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fill=False, ec=INK, lw=0.7, zorder=3))
        self.ax.set(xlim=(0, WIDTH), ylim=(0, self.fig.get_figheight()))


def panel(ax, letter, title=""):
    ax.set_title(f"({letter}) {title}".strip(), loc="center", pad=6)


def plain(ax):
    ax.spines[["top", "right"]].set_visible(False)


def architecture(ctx):
    m = ctx["sample"].engine
    c = Canvas(3.75)
    c.text(2.05, 3.6, "(a) Deployment", 9.5)
    c.box(0.72, 3.02, 1.24, 0.6, "Static site", "React, Render")
    c.box(0.72, 1.85, 1.24, 0.6, "Browser", "photo in, answer out", fill=PALE)
    c.box(0.72, 0.62, 1.24, 0.6, "Retailer sites", "photo files", dashed=True)
    c.arrow((0.72, 2.72), (0.72, 2.15), label="page", at=(0.95, 2.43))
    c.arrow((0.72, 0.92), (0.72, 1.55), label="images", at=(1.0, 1.23))
    c.ax.add_patch(Rectangle((2.42, 0.32), 1.5, 3.0, fill=False, ec=INK, lw=0.8, ls=(0, (4, 3))))
    c.text(3.17, 3.17, "Modal container", 9.5, style="italic")
    c.box(3.17, 2.6, 1.22, 0.56, "FastAPI", "size check, CORS")
    c.box(3.17, 1.72, 1.22, 0.56, "Fast engine", "ONNX + NumPy", fill=INK)
    c.box(3.17, 0.92, 1.22, 0.46, "Model files", "in memory", fill=PALE)
    c.arrow((3.17, 2.32), (3.17, 2.0))
    c.arrow((3.17, 1.15), (3.17, 1.44))
    c.text(3.17, 0.48, "4 CPU cores, 2 GB, no GPU", 8.3)
    c.arrow((1.34, 1.97), (1.95, 1.97), (1.95, 2.68), (2.56, 2.68), label="POST /predict\nphoto, max 15 MB", at=(1.88, 2.92))
    c.arrow((2.56, 2.5), (2.12, 2.5), (2.12, 1.75), (1.34, 1.75), label="JSON", at=(1.75, 1.62))
    # booktabs-style table
    left, right, top = 4.2, 7.1, 3.35
    c.text((left + right) / 2, 3.6, "(b) Model files loaded at start", 9.5)
    size = {p.name: p.stat().st_size / 1e6 for p in (ROOT / "models").iterdir() if p.is_file()}
    rows = [("siglip_vision.onnx", "image encoder"), ("reference_search.npz", f"{len(m.search.name_of):,} photo vectors"),
            ("watch_detector.onnx", "YOLO11n"), ("variant_gallery.npz", f"{sum(len(v) for v, _ in m.gallery.values()):,} photo vectors"),
            ("reference_gallery.npz", "vectors per reference"), ("siglip_head.npz", "family head, variants"), ("colour_check.npz", "bright-dial text vectors")]
    for y, lw in ((top, 1.1), (top - 0.3, 0.6), (top - 0.42 - 0.36 * len(rows), 1.1)):
        c.ax.plot([left, right], [y, y], color=INK, lw=lw)
    for x, name, ha in ((left + 0.03, "File", "left"), (left + 1.3, "Content", "left"), (right - 0.03, "MB", "right")):
        c.text(x, top - 0.15, name, 9, ha=ha, weight="bold")
    for n, (name, content) in enumerate(rows):
        y = top - 0.52 - 0.36 * n
        c.text(left + 0.03, y, name, 8.6, ha="left")
        c.text(left + 1.3, y, content, 8.6, ha="left")
        c.text(right - 0.03, y, f"{size[name]:,.0f}" if size[name] >= 0.5 else "< 1", 8.6, ha="right")
    return c.fig


def pipeline(ctx):
    a = ctx["sample"]
    m = a.engine
    c = Canvas(4.55)
    y = 3.72
    c.image(a.photo, 0.46, y, 0.64, 0.79)
    c.text(0.46, y - 0.56, "photo $I$", 9)
    c.arrow((0.8, y), (1.08, y))
    c.trapezoid(1.5, y, 0.82, 0.95, 0.6, "YOLO11n", "crop gate", fill=PALE)
    c.arrow((1.93, y), (2.2, y))
    for n, view in enumerate(a.views):
        c.image(view, 2.52 + 0.14 * n, y + 0.14 - 0.26 * n, 0.58, 0.58, z=2 + n)
    c.text(2.6, y - 0.56, "views, $256{\\times}256$", 9)
    c.arrow((2.98, y), (3.28, y))
    c.trapezoid(3.8, y, 1.02, 1.05, 0.6, "SigLIP2", "ViT-B/16, frozen", fill=INK)
    c.arrow((4.33, y), (4.62, y))
    c.matrix(4.72, y, 0.12, 0.9, 1, 16, 1, True)
    c.matrix(4.9, y, 0.12, 0.9, 1, 16, 2, True)
    c.text(4.82, y - 0.6, "$e_1, e_2 \\in \\mathbb{R}^{768}$", 9)
    c.arrow((5.02, y), (5.38, y))
    c.box(6.08, y, 1.36, 0.62, "Watch check", f"$e_1$ vs {len(m.watch_text)} + {len(m.other_text)} sentences")
    c.arrow((6.08, y + 0.31), (6.08, y + 0.52), ink=RED, label="margin < 0: no watch, stop", at=(6.08, y + 0.63))
    # branches
    fan, top = 2.72, 2.42
    xs = (1.2, 3.55, 5.98)
    c.arrow((6.08, y - 0.31), (6.08, fan), (xs[0], fan), (xs[0], top))
    for x in xs[1:]:
        c.arrow((x, fan), (x, top))
    c.text(4.76, fan + 0.12, "$q = (e_1 + e_2)\\,/\\,\\|e_1 + e_2\\|$", 9)
    c.text(2.3, fan + 0.12, "$e_1, e_2$", 9)
    heads = ((xs[0], "Family head", "$W$", len(m.names), 5, "$p = \\mathrm{mean}_i\\ \\mathrm{softmax}(W e_i + b)$", PALE),
             (xs[1], "Variant ranking", "$V$", len(m.prototype_ids), 9, "$s_v = 50\\,\\mathrm{sim}(q, v) + 6\\,\\ln p_{f(v)}$", "white"),
             (xs[2], "Reference search", "$R$", len(m.search.name_of), 13, "$\\max_{r \\in \\mathrm{photos}}\\ q \\cdot r$ per reference", "white"))
    for n, (x, title, symbol, count, rows, formula, fill) in enumerate(heads):
        c.ax.add_patch(Rectangle((x - 1.02, 0.94), 2.04, 1.48, fc=fill, ec=INK, lw=0.8))
        c.text(x, 2.26, title, 9.5, weight="bold")
        c.matrix(x - 0.12, 1.72, 1.1, 0.12 + 0.045 * rows, 26, rows, 10 + n)
        c.matrix(x + 0.72, 1.72, 0.1, 0.62, 1, 12, 1, True)
        c.text(x - 0.86, 1.72, symbol, 10)
        c.text(x + 0.54, 1.72, "$\\cdot$", 13)
        c.text(x + 0.9, 1.72, "$e$" if n == 0 else "$q$", 9.5)
        c.text(x, 1.26, f"{count:,} $\\times$ 768", 8.6)
        c.text(x, 1.06, formula, 8.8)
    c.arrow((xs[0] + 1.02, 1.72), (xs[1] - 1.02, 1.72), label="$p$", at=(2.38, 1.83))
    c.arrow((xs[1] + 1.02, 1.72), (xs[2] - 1.02, 1.72), label="family", at=(4.765, 1.83))
    family = a.engine.rank(a.query, a.probs)[0]
    outputs = ("16 probabilities", f"family = {family_name(family)}, top 3 variants", f"top 3: {', '.join(r['ref'] for r in m.search.rank(a.query, family)[:3])}")
    for x, text in zip(xs, outputs):
        c.arrow((x, 0.94), (x, 0.68))
        c.text(x, 0.56, text, 8.8)
    for x, fill, text in ((1.35, PALE, "trained for this project"), (3.3, INK, "pretrained, frozen"), (4.95, "white", "stored vectors, no training")):
        c.ax.add_patch(Rectangle((x, 0.12), 0.18, 0.12, fc=fill, ec=INK, lw=0.7))
        c.text(x + 0.25, 0.175, text, 8.6, ha="left")
    return c.fig


def crop_gate(ctx):
    r = ctx["busy"]
    w, h = r.photo.size
    fig = plt.figure(figsize=(WIDTH, 2.75))
    grid = fig.add_gridspec(1, 4, width_ratios=[1, 1, 1, 1.75], left=0.01, right=0.985, bottom=0.17, top=0.88, wspace=0.12)
    first, before, after, bars = (fig.add_subplot(g) for g in grid)
    first.imshow(r.photo)
    for (x0, y0, x1, y1), color, style in ((r.box, RED, "-"), (r.area, "white", "--")):
        first.add_patch(Rectangle((x0 * w, y0 * h), (x1 - x0) * w, (y1 - y0) * h, fill=False, ec=color, lw=1.2, ls=style))
    share = (r.box[2] - r.box[0]) * (r.box[3] - r.box[1])
    panel(first, "a", "Detection")
    first.set_xlabel(f"box = {share * 100:.1f}% of photo")
    uncropped = r.encoder.embed(photo_views(r.photo, type("NoBox", (), {"find": lambda self, img: None})())[0])
    for ax, view, letter, title in ((before, r.views[0], "b", "Input, no crop"), (after, r.views[1], "c", "Input, cropped")):
        ax.imshow(view.resize((256, 256)))
        panel(ax, letter, title)
        ax.set_xlabel("$256 \\times 256$")
    for ax in (first, before, after):
        ax.set(xticks=[], yticks=[])
    plain_p, crop_p = r.families(uncropped), r.probs
    order = sorted({*np.argsort(-plain_p)[:4], *np.argsort(-crop_p)[:3]}, key=lambda i: crop_p[i])
    at = np.arange(len(order))
    bars.barh(at - 0.18, plain_p[order], 0.34, fc="white", ec=INK, hatch="////", lw=0.6, label="no crop")
    bars.barh(at + 0.18, crop_p[order], 0.34, fc=INK, ec=INK, lw=0.6, label="cropped")
    bars.set(yticks=at, yticklabels=[family_name(r.engine.names[i]) for i in order], xlabel="Family probability", xlim=(0, 1))
    bars.legend(loc="lower right")
    position = bars.get_position()
    bars.set_position([position.x0 + 0.075, position.y0, position.width - 0.075, position.height])
    plain(bars)
    panel(bars, "d", "Family head output")
    return fig


def encoder(ctx):
    a = ctx["sample"]
    fig, axes = plt.subplots(1, 4, figsize=(WIDTH, 2.3), gridspec_kw={"left": 0.01, "right": 0.99, "bottom": 0.14, "top": 0.87, "wspace": 0.22})
    square = a.views[0].resize((256, 256), Image.BICUBIC)
    axes[0].imshow(a.photo)
    axes[1].imshow(square)
    for k in range(0, 257, 16):
        axes[1].axhline(k - 0.5, color="white", lw=0.4)
        axes[1].axvline(k - 0.5, color="white", lw=0.4)
    limit = np.abs(a.whole).max() * 0.45
    axes[2].imshow(a.whole.reshape(24, 32), cmap="gray", vmin=-limit, vmax=limit, aspect="auto")
    axes[2].set_box_aspect(1)
    axes[3].imshow(ImageOps.grayscale(square), cmap="gray")
    heat = np.array(METRICS["attention"])
    cells = int(len(heat) ** 0.5)
    axes[3].imshow(heat.reshape(cells, cells), cmap="inferno", alpha=0.55, extent=(-0.5, 255.5, 255.5, -0.5), interpolation="bilinear")
    names = (("Input", f"{a.photo.width} $\\times$ {a.photo.height}"), ("Patches", "$16 \\times 16$ patches of 16 px"),
             ("Embedding $e_1$", "768 values, as $24 \\times 32$"), ("Occlusion sensitivity", "bright = matters more"))
    for ax, letter, (title, note) in zip(axes, "abcd", names):
        ax.set(xticks=[], yticks=[])
        ax.set_xlabel(note)
        panel(ax, letter, title)
    for n in range(3):
        x0, x1 = axes[n].get_position().x1, axes[n + 1].get_position().x0
        middle = (x0 + x1) / 2
        axes[n].annotate("", (middle + 0.014, 0.505), (middle - 0.014, 0.505), xycoords="figure fraction", textcoords="figure fraction",
                         arrowprops={"arrowstyle": "-|>", "lw": 0.8, "color": INK, "shrinkA": 0, "shrinkB": 0}) if n != 2 else None
    return fig


def watch_check(ctx):
    a, b = ctx["sample"], ctx["none"]
    m = a.engine
    fig = plt.figure(figsize=(WIDTH, 3.55))
    for run, y, letter, title in ((a, 0.53, "a", "Watch"), (b, 0.03, "b", "No watch")):
        ax = fig.add_axes([0.01, y, 0.17, 0.4])
        ax.imshow(run.photo)
        ax.set(xticks=[], yticks=[])
        panel(ax, letter, title)
    ax = fig.add_axes([0.49, 0.13, 0.49, 0.8])
    rows = []
    for vectors, texts in ((m.watch_text, WATCH_PROMPTS), (m.other_text, NOT_WATCH_PROMPTS)):
        group = [(t, float(v @ a.whole), float(v @ b.whole)) for t, v in zip(texts, vectors)]
        rows.append(sorted(group, key=lambda g: -g[1]))
    y, ticks = 0, []
    for group in rows:
        start = y
        for text, sa, sb in group:
            ax.plot([sa, sb], [y, y], color=LIGHT, lw=0.7, zorder=1)
            ax.plot(sa, y, "o", color=INK, ms=4.6, zorder=3)
            ax.plot(sb, y, "o", mfc="white", mec=INK, mew=0.9, ms=4.6, zorder=3)
            ticks.append((y, text))
            y -= 1
        for k, color in ((1, INK), (2, MID)):
            best = max(g[k] for g in group)
            ax.plot([best, best], [start + 0.45, y + 0.55], color=color, lw=0.8, ls="--" if k == 2 else "-", zorder=0)
        y -= 0.8
    split = (ticks[len(rows[0]) - 1][0] + ticks[len(rows[0])][0]) / 2
    ax.axhline(split, color=INK, lw=0.5)
    ax.set(yticks=[t[0] for t in ticks], yticklabels=[t[1] for t in ticks], xlabel="Cosine similarity", ylim=(y + 1.1, 0.7))
    ax.tick_params(axis="y", length=0)
    marks = [plt.Line2D([], [], marker="o", ls="-", lw=0.8, color=INK, ms=4.6), plt.Line2D([], [], marker="o", ls="--", lw=0.8, color=MID, mfc="white", mec=INK, ms=4.6)]
    ax.legend(marks, ["photo (a)", "photo (b)"], loc="lower right", bbox_to_anchor=(0.94, 0.0))
    margins = [max(g[k] for g in rows[0]) - max(g[k] for g in rows[1]) for k in (1, 2)]
    panel(ax, "c", f"Margins: (a) $+${margins[0]:.3f}, pass;  (b) $-${-margins[1]:.3f}, stop")
    return fig


def scoring(ctx):
    a = ctx["sample"]
    m = a.engine
    similarity = m.similarities(a.query)
    log_p = np.log(a.probs[m.prototype_family] + 1e-6)
    score = m.sim_scale * similarity + m.family_weight * log_p
    order = np.argsort(-score)
    family = m.prototype_family == m.prototype_family[order[0]]
    other = max(np.flatnonzero(~family), key=lambda n: similarity[n])
    fig = plt.figure(figsize=(WIDTH, 3.3))
    ax = fig.add_axes([0.075, 0.135, 0.44, 0.78])
    low, high = similarity.min() - 0.02, similarity.max() + 0.02
    line = np.array([low, high])
    for level in range(-60, 50, 15):
        ax.plot(line, (level - m.sim_scale * line) / m.family_weight, color=LIGHT, lw=0.6, zorder=0)
        spot = (level + 0.3 - m.sim_scale * (low + 0.012)) / m.family_weight
        if log_p.min() - 0.3 < spot < 0.3:
            ax.text(low + 0.004, spot, f"${level}$", fontsize=8, color=MID, ha="left", va="center", bbox={"fc": "white", "ec": "none", "pad": 0.8})
    ax.plot(similarity[~family], log_p[~family], "o", mfc="white", mec=INK, mew=0.6, ms=3.6, label="other families")
    ax.plot(similarity[family], log_p[family], "o", color=INK, ms=3.8, label=family_name(m.names[m.prototype_family[order[0]]]))
    ax.plot(similarity[order[0]], log_p[order[0]], "o", mfc="none", mec=RED, mew=1.1, ms=9, label="winner")
    ax.set(xlim=(low, high), ylim=(log_p.min() - 0.6, 0.8), xlabel="Similarity to variant, sim$(q, v)$", ylabel="ln $p$(family)")
    ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.06), handletextpad=0.3, frameon=True, edgecolor="none", framealpha=0.9)
    panel(ax, "a", f"All {len(score)} variants, with lines of equal score")
    bars = fig.add_axes([0.765, 0.135, 0.22, 0.78])
    shown = [*order[:4], other]
    at = -np.arange(len(shown), dtype=float)
    bars.barh(at, score[shown], 0.42, color=INK, label="score")
    bars.barh(at, -m.family_weight * log_p[shown], 0.42, left=score[shown], fc="white", ec=INK, hatch="/////", lw=0.6, label="family penalty")
    bars.set(yticks=[], xlabel="Score", xlim=(0, 57), ylim=(at[-1] - 0.95, 0.6))
    bars.legend(loc="lower center", ncol=2, columnspacing=0.8, handlelength=1.1, handletextpad=0.4, borderaxespad=0.1)
    plain(bars)
    for n, y in zip(shown, at):
        bars.text(m.sim_scale * similarity[n] + 1, y, f"{score[n]:.1f}", fontsize=8.6, va="center")
        vectors, photos = m.gallery[m.prototype_ids[n]]
        picture = Image.open(GALLERY / photos[int((vectors @ a.query).argmax())]["file"]).convert("RGB")
        middle = bars.transData.transform((0, y))[1] / fig.bbox.height
        thumb = fig.add_axes([0.692, middle - 0.058, 0.064, 0.116])
        thumb.imshow(ImageOps.fit(picture, (220, 183)), aspect="auto")
        thumb.set(xticks=[], yticks=[])
        name = m.variants[m.prototype_ids[n]]["display_name"].removeprefix("Rolex ").removeprefix("Cosmograph ")
        words, half = name.split(), ""
        while words and len(half) + len(words[0]) < 15:
            half += words.pop(0) + " "
        fig.text(0.685, middle, half.strip() + ("\n" + " ".join(words) if words else ""), fontsize=8.6, ha="right", va="center")
    fig.text(0.79, 0.939, "(b) Top 4, and best of another family", fontsize=9.5, ha="center")
    return fig


def reference_search(ctx):
    a = ctx["sample"]
    s = a.engine.search
    family = a.engine.rank(a.query, a.probs)[0]
    rows = np.flatnonzero(s.family_of == family)
    similarity = s.vectors[rows] @ a.query
    ranked = s.rank(a.query, family)[:10]
    fig = plt.figure(figsize=(WIDTH, 3.0))
    ax = fig.add_axes([0.1, 0.15, 0.55, 0.76])
    jitter = np.random.default_rng(0)
    counts = []
    for n, item in enumerate(ranked):
        number = "".join(ch for ch in item["ref"] if ch.isdigit())
        own = np.sort(similarity[s.numbers[s.number_of[rows]] == number])[::-1]
        counts.append(len(own))
        ax.plot(own[1:], -n + jitter.uniform(-0.17, 0.17, len(own) - 1), "o", color=MID, ms=2.2, alpha=0.4, mew=0)
        ax.plot(own[0], -n, "D", color=INK if n < 3 else "white", mec=INK, mew=0.7, ms=4.6)
    ax.axhline(-2.5, color=INK, lw=0.6, ls="--")
    ax.text(0.605, -2.38, "returned", fontsize=8.5, style="italic", va="bottom")
    ax.set(yticks=-np.arange(len(ranked)), yticklabels=[f"{r['ref']}" for r in ranked], xlim=(0.6, 0.97), xlabel="Similarity $q \\cdot r$")
    ax.tick_params(axis="y", length=0)
    panel(ax, "a", f"{family_name(family)} photos by reference number")
    second = fig.add_axes([0.75, 0.15, 0.235, 0.76])
    second.hist([similarity], bins=36, color=LIGHT, ec=INK, lw=0.4)
    best = float(similarity.max())
    second.set_ylim(0, second.get_ylim()[1] * 1.22)
    second.axvline(best, color=RED, lw=1)
    second.annotate(f"nearest\n{best:.3f}", (best, second.get_ylim()[1] * 0.96), xytext=(-4, 0), textcoords="offset points", ha="right", va="top", fontsize=8.5, color=RED)
    second.set(xlabel="Similarity $q \\cdot r$", ylabel="Photos")
    plain(second)
    panel(second, "b", f"All {len(rows):,} {family_name(family)} photos")
    return fig


def training(ctx):
    m = ctx["sample"].engine
    gallery = sum(len(v) for v, _ in m.gallery.values())
    single, total = len(m.single_photo), len(m.prototype_ids)
    c = Canvas(3.95)
    for x, title in ((1.05, "Data"), (2.9, "Encoder"), (4.65, "Step"), (6.45, "Model file")):
        c.text(x, 3.8, title, 9.5, style="italic")
    c.ax.plot([0.08, 7.12], [3.66, 3.66], color=INK, lw=0.6)
    ys = (3.27, 2.55, 1.83, 1.11, 0.39)
    data = (("18,826 retailer photos", "+ 925 web photos"), (f"Photos of {total - single} variants", "sorted, retailers"),
            (f"{gallery:,} credited photos", f"{total} variants, checked by eye"), (f"{len(m.search.name_of):,} listing photos", "reference number in title"),
            ("Watch photos", "boxes by Grounding DINO"))
    steps = (("Linear layer", f"{len(m.names)} families", PALE), ("Mean per variant", f"other {single}: gallery average", "white"),
             ("Store vectors", "also shown as matches", "white"), ("Store vectors", f"+ linear layer, {len(m.search.color_names)} dial colors", PALE),
             ("Fine-tune YOLO11n", "export to ONNX", PALE))
    files = ("siglip_head.npz", "siglip_head.npz", "variant_gallery.npz", "reference_search.npz", "watch_detector.onnx")
    c.ax.add_patch(Rectangle((2.52, ys[3] - 0.27), 0.76, ys[0] - ys[3] + 0.54, fc=INK, ec=INK))
    c.text(2.9, (ys[0] + ys[3]) / 2, "SigLIP2\n(frozen)", 9.5, color="white", weight="bold")
    for n, y in enumerate(ys):
        c.box(1.05, y, 1.9, 0.54, *data[n])
        if n < 4:
            c.arrow((2.0, y), (2.52, y))
            c.arrow((3.28, y), (3.72, y))
        else:
            c.arrow((2.0, y), (3.72, y))
        title, note, fill = steps[n]
        c.box(4.65, y, 1.86, 0.54, title, note, fill=fill)
        c.arrow((5.58, y), (5.86, y))
        c.text(5.92, y, files[n], 9, ha="left")
    return c.fig


def evaluation(ctx):
    s, r = METRICS["served"], METRICS["references"]
    color = r["dial_color"].values()
    tasks = [("Family\n(16)", s["family"]["real"]), (f"Variant\n({s['variant']['variants']})", s["variant"]), ("Reference\nnumber", r["engine"]["all"]),
             ("Dial color\n(13)", {"photos": sum(v["photos"] for v in color), "top1": sum(v["right"] for v in color)})]
    fig = plt.figure(figsize=(WIDTH, 3.15))
    ax = fig.add_axes([0.065, 0.215, 0.42, 0.705])
    for n, (_, v) in enumerate(tasks):
        for field, shift, style in (("top1", -0.18, {"fc": INK}), ("top3", 0.18, {"fc": "white", "hatch": "////"})):
            if field not in v:
                continue
            shift = 0 if "top3" not in v else shift
            share = v[field] / v["photos"]
            low, high = wilson(v[field], v["photos"])
            ax.bar(n + shift, share, 0.34, ec=INK, lw=0.6, label={"top1": "top-1", "top3": "top-3"}[field] if n == 0 else None, **style)
            ax.errorbar(n + shift, share, [[share - low], [high - share]], color=MID if field == "top1" else INK, lw=0.9, capsize=2.5)
            ax.text(n + shift, high + 0.015, f"{share * 100:.0f}", fontsize=8.5, ha="center")
    ax.set(xticks=range(len(tasks)), xticklabels=[f"{t}\n$n$ = {v['photos']}" for t, v in tasks], ylim=(0, 1.2), yticks=np.arange(0, 1.01, 0.25), ylabel="Accuracy")
    ax.tick_params(axis="x", length=0, labelsize=8.3)
    ax.legend(loc="upper right", ncol=2, columnspacing=1, borderaxespad=0)
    plain(ax)
    panel(ax, "a", "By task")
    second = fig.add_axes([0.67, 0.215, 0.315, 0.705])
    items = sorted(s["per_family"].items(), key=lambda kv: (kv[1]["top1"] / kv[1]["photos"], kv[1]["photos"]))
    for n, (_, v) in enumerate(items):
        share = v["top1"] / v["photos"]
        low, high = wilson(v["top1"], v["photos"])
        second.plot([low, high], [n, n], color=INK, lw=0.8)
        second.plot(share, n, "o", color=INK if v["photos"] >= 10 else "white", mec=INK, mew=0.8, ms=4.4)
    second.set(yticks=range(len(items)), yticklabels=[f"{family_name(k)} ({v['photos']})" for k, v in items], xlim=(0.15, 1.03), xlabel="Top-1 accuracy")
    second.tick_params(axis="y", length=0)
    plain(second)
    panel(second, "b", "By family ($n$)")
    return fig


def latency(ctx):
    fig = plt.figure(figsize=(WIDTH, 1.45))
    ax = fig.add_axes([0.19, 0.31, 0.78, 0.49])
    for n, name in enumerate(("small_watch", "large_watch")):
        v, left = METRICS["server_ms"][name], 0
        for label, value, style in (("detector", v["find_watch"], {"fc": "white", "hatch": "////"}), ("SigLIP2", v["embed"], {"fc": INK}),
                                    ("decode, ranking, search", v["decode"] + v["identify"], {"fc": LIGHT})):
            ax.barh(n, value, 0.5, left=left, ec=INK, lw=0.6, label=label if n == 0 else None, **style)
            left += value
        ax.text(left + 8, n, f"{v['total']:.0f} ms", va="center", fontsize=9)
    ax.set(yticks=(0, 1), yticklabels=("small watch (3 views)", "large watch (2 views)"), xlabel="Server time (ms)", ylim=(-0.5, 1.5), xlim=(0, 1.13 * max(v["total"] for v in METRICS["server_ms"].values())))
    ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=3)
    plain(ax)
    return fig


FIGURES = {"architecture": architecture, "pipeline": pipeline, "crop-gate": crop_gate, "encoder": encoder,
           "watch-check": watch_check, "scoring": scoring, "reference-search": reference_search, "training": training,
           "evaluation": evaluation, "latency": latency}


def main():
    ctx = {"sample": Run("sample_daytona.jpg"), "busy": Run("busy_background.png"), "none": Run("no_watch.jpg")}
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or FIGURES:
        fig = FIGURES[name](ctx)
        fig.savefig(OUT / f"{name}.png", dpi=250, facecolor="white")
        plt.close(fig)
        print(name)


if __name__ == "__main__":
    main()
