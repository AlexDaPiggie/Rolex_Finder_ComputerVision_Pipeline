"""Shared look of the Rolex Finder video: cream page, green ink, gold highlights, LaTeX text.

Color meaning: GREEN = pretrained model or right answer, GOLD = trained by me or in focus, RED = wrong,
INK outline only = plain code.
"""
from pathlib import Path

import numpy as np
from manim import *
from PIL import Image

A = Path(__file__).parent / "assets"
BG, PAPER, RULE = "#F6F2E8", "#FFFDF8", "#CFC7B3"
INK, MUTED = "#1E1E1E", "#4A5750"
DEEP, MID = "#0B2F23", "#56756A"
GILT, GILT_INK, GILT_SOFT = "#C9A348", "#7A5C12", "#F1E4BC"
WRONG = "#9D3B30"
config.background_color = BG
GAUGE_X = 6.2


def T(s, size=34, color=INK):
    return Tex(s, font_size=size, color=color)


def B(s, x, y, size=34, color=INK, align=None):
    """Text whose BASELINE sits at y, so labels in a row line up whatever letters they have."""
    t = Tex("x", s, font_size=size, color=color)
    base, body = t[0].get_bottom()[1], t[1]
    body.shift([0, y - base, 0])
    return body.set_x(x) if align is None else body.align_to([x, 0, 0], align)


def dim(m, o):
    """Fade without filling open curves (set_opacity would)."""
    for s in m.family_members_with_points():
        s.set_fill(opacity=s.get_fill_opacity() * o).set_stroke(opacity=s.get_stroke_opacity() * o)
    return m


def cut(name, h):
    """A watch cut out of its photo."""
    im = ImageMobject(str(A / f"{name}_cut.png"))
    im.height = h
    return im


def pic(arr, h, frame=None, width=3):
    """Image from a PIL picture or array."""
    im = ImageMobject(np.asarray(arr))
    im.height = h
    return Group(im, Rectangle(width=im.width, height=im.height, color=frame, stroke_width=width)) if frame else im


def at(im, fx, fy):
    """Point inside an image, in fractions from its top left corner."""
    return im.get_corner(UL) + np.array([fx * im.width, -fy * im.height, 0])


def ring(p, r=0.3, color=GILT, w=5):
    return Circle(r, color=color, stroke_width=w).move_to(p)


def callout(target, elbow, text, size=30, side=RIGHT, color=INK, second=None):
    """Watchmaker's drawing style: dot on the part, thin line, short text."""
    e = np.array([*elbow, 0.0])
    stop = e + side * 0.28
    line = VMobject(color=GILT_INK, stroke_width=2.5).set_points_as_corners([np.array(target), e, stop])
    al = LEFT if side[0] > 0 else RIGHT
    g = VGroup(line, Dot(target, 0.065, color=GILT_INK), B(text, stop[0] + side[0] * 0.12, e[1] - 0.1, size, color, al))
    if second:
        g.add(B(second, stop[0] + side[0] * 0.12, e[1] - 0.52, size - 5, MUTED, al))
    return g


def loupe(name, fx, fy, fr, big, center, frame_from=None):
    """Round magnifier. fr is the source radius as a share of the image width."""
    im = Image.open(A / name).convert("RGB")
    w, h = im.size
    r = fr * w
    c = im.crop((int(fx * w - r), int(fy * h - r), int(fx * w + r), int(fy * h + r))).resize((900, 900), Image.LANCZOS)
    yy, xx = np.mgrid[-1:1:900j, -1:1:900j]
    arr = np.dstack([np.asarray(c), (np.clip((1 - np.hypot(xx, yy)) * 300, 0, 1) * 255).astype(np.uint8)])
    g = Group(pic(arr, 2 * big).move_to([*center, 0]), Circle(big, color=GILT, stroke_width=7).move_to([*center, 0]))
    if frame_from is not None:  # source circle and the two tangent lines
        p, q = at(frame_from, fx, fy), np.array([*center, 0.0])
        rs = fr * frame_from.width
        d = (q - p) / np.linalg.norm(q - p)
        n = np.array([-d[1], d[0], 0])
        g.add(Circle(rs, color=GILT, stroke_width=4).move_to(p))
        g.add(*[Line(p + s * n * rs, q + s * n * big, color=GILT, stroke_width=2) for s in (1, -1)])
        g.submobjects = g.submobjects[2:] + g.submobjects[:2]
    return g


def strip(values, w, h, color=DEEP):
    """An embedding as a barcode: every line is one real number."""
    v = np.array(values)
    v = np.clip(v / 0.09, -1, 1)
    base, gold, bg = (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) for c in (color, GILT, PAPER))
    row = np.array([bg + (base - bg) * x if x > 0 else bg + (gold - bg) * -x for x in v]).astype(np.uint8)
    im = ImageMobject(np.repeat(np.repeat(row[None], 60, 0), 4, 1))
    im.set_resampling_algorithm(RESAMPLING_ALGORITHMS["nearest"])
    im.stretch_to_fit_width(w).stretch_to_fit_height(h)
    return Group(im, Rectangle(width=w, height=h, color=DEEP, stroke_width=2.5))


def photo(name, h=2.0, frame=RULE, w=None):
    im = ImageMobject(str(A / name))
    im.height = h
    if w and im.width > w:
        im.width = w
    return Group(im, Rectangle(width=im.width, height=im.height, color=frame, stroke_width=3))


def scale_ticks(n, place, lit, major=10, short=0.11, long=0.2, off=RULE):
    """A row of fine graduations, like the minute track of a dial. place(k) gives (position, direction); lit(k) a color or None."""
    g = VGroup()
    for k in range(n):
        p, d = place(k)
        half = long if k % major == 0 else short
        c = lit(k)
        g.add(Line(p - d * half, p + d * half, color=c or off, stroke_width=4.5 if c else 3))
    return g


def gauge(value, label, past=(), color=DEEP, shop=None, note=None):
    """The score scale. It stays on the right edge in every scene and keeps the old marks in gold."""
    y = lambda v: -2.7 + 5.4 * v / 100
    g = VGroup(scale_ticks(51, lambda k: (np.array([GAUGE_X, y(2 * k), 0]), RIGHT), lambda k: color if 2 * k <= value else None, major=5))
    for v in past:
        g.add(Line([GAUGE_X - 0.2, y(v), 0], [GAUGE_X + 0.32, y(v), 0], color=BG, stroke_width=11),
              Line([GAUGE_X - 0.2, y(v), 0], [GAUGE_X + 0.32, y(v), 0], color=GILT, stroke_width=6),
              T(f"{v:g}", 26, GILT_INK).next_to([GAUGE_X + 0.32, y(v), 0], RIGHT, buff=0.1))
    if shop:
        g.add(Line([GAUGE_X - 0.32, y(shop), 0], [GAUGE_X + 0.2, y(shop), 0], color=MUTED, stroke_width=4.5),
              T("shop", 26, MUTED).next_to([GAUGE_X - 0.32, y(shop), 0], LEFT, buff=0.12))
    hand = Polygon([GAUGE_X - 0.28, y(value), 0], [GAUGE_X - 0.52, y(value) + 0.12, 0], [GAUGE_X - 0.52, y(value) - 0.12, 0], color=color, stroke_width=0).set_fill(color, 1)
    num = T(f"{value:g}\\%", 50, color).next_to(hand, LEFT, buff=0.12)
    out = VGroup(g, hand, num, T(label, 26, MUTED).move_to([GAUGE_X - 0.1, 3.25, 0]))
    if note:
        out.add(T(note, 26, MUTED).move_to([GAUGE_X - 0.15, -3.2, 0]))
    return out


def cross(c, s=0.2, color=WRONG):
    return VGroup(Line([-s, -s, 0], [s, s, 0]), Line([-s, s, 0], [s, -s, 0])).set_stroke(color, 6).move_to(c)


def tick(c, s=0.2, color=DEEP):
    return VMobject().set_points_as_corners([[-s, 0, 0], [-0.3 * s, -0.7 * s, 0], [s, 0.8 * s, 0]]).set_stroke(color, 6).move_to(c)
