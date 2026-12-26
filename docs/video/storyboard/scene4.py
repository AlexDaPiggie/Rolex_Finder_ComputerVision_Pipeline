"""Scene 4: the same test on 73 photos by real people. 99.2% becomes 33%."""
from PIL import ImageOps

from kit import *
from melt import morph
from scene2 import CREAM
from scene3 import BODY, CELL, L, PITCH, SMALL, view

ROOT = A.parents[3]
RUNS = json.loads((A / "scene4.json").read_text("utf8"))  # what version one really said about each photo
NAMES = {"datejust": "Datejust", "daytona": "Daytona", "submariner": "Submariner", "gmt_master": "GMT-Master", "explorer": "Explorer", "sea_dweller": "Sea-Dweller",
         "president": "Day-Date", "milgauss": "Milgauss", "airking": "Air-King", "cellini": "Cellini", "yacht_master": "Yacht-Master", "oyster_perpetual": "Oyster Perpetual",
         "turn_o_graph": "Turn-O-Graph", "oysterquartz": "Oysterquartz", "sky_dweller": "Sky-Dweller"}
# photo number, middle of the interesting part, zoom
PLACES = (("033", 0.57, 0.46, 1.05, "wrists"), ("073", 0.5, 0.45, 1.0, "shop windows"), ("011", 0.53, 0.5, 1.15, "terrible lighting"))
CASES = (("092", 0.56, 0.5, 1.15), ("019", 0.53, 0.45, 1.0), ("076", 0.47, 0.45, 1.0))  # one right, two wrong
SKIP = ("010", "025", "059", "061", "088", "104", "117", "121")  # drawn on, two watches, a watermark, or not clearly a Rolex
S, GAP = 0.585, 0.24  # one photo on the wall, space between the three groups
BLOCK = 5 * S
MID = np.array([3.3, -0.95])
GROUP_Y = -0.5
GROUP_X = [6.5 - BLOCK / 2 - (2 - i) * (BLOCK + GAP) for i in range(3)]
BIG, REF = 150, 72
NUM_Y, LABEL_Y, REF_Y, REF_NOTE_Y = -1.05, -1.75, 1.6, 1.12


def shop_tiles():
    """The 125 shop photos of scene 3, in the same order."""
    from scene2 import GALLERY
    match = json.loads((ROOT / "assets/referencePhotoMatches.json").read_text("utf8"))
    files = sorted({GALLERY / p["file"] for v in match.values() for ref in v.values() for p in ref if "swisswatchexpo" in p["credit"] and (GALLERY / p["file"]).exists()})
    out, step = [], 0
    while len(out) < 125:
        a = np.asarray(Image.open(files[step]).convert("RGB").resize((90, 90), Image.LANCZOS))
        step += 3
        if min(a[2:14, 2:14].min(), a[-14:, -14:].min()) > 235:
            out.append((a * CREAM).astype(np.uint8))
    return out


def big_photo(k):
    im = Image.open(ROOT / RUNS[k]["file"])
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((1400, 1400), Image.LANCZOS)
    return np.asarray(im)


def pick():
    """73 photos, 24 right and 49 wrong as in the real test; each one is on the side where version one really put it."""
    must = [p[0] for p in (*PLACES, *CASES)]
    rest = [k for k in RUNS if k not in must and k not in SKIP and RUNS[k]["found"]]
    keys = must + [str(k) for k in np.random.default_rng(7).permutation(rest)]
    good = [k for k in keys if RUNS[k]["true"] == RUNS[k]["guess"]][:24]
    bad = [k for k in keys if RUNS[k]["true"] != RUNS[k]["guess"]][:49]
    assert len(good) == 24 and len(bad) == 49, (len(good), len(bad))
    both = np.array(good + bad)
    return [str(k) for k in np.random.default_rng(4).permutation(both)], set(good)


X, Y, W, H, O, MIX, FX, FY, Z = range(9)


class Wall(ImageMobject):
    """Many photos in one picture. Each row of s: place, size, opacity, shop (0) or real (1), and which part of the photo shows."""
    x0, x1, y0, y1 = -3.4, 7.1, 1.6, -3.3

    def __init__(self, shop, real):
        self.shop, self.real = shop, real
        self.s = np.zeros((len(shop), 9))
        self.s[:, [O, Z]] = 1
        self.s[:, [FX, FY]] = 0.5
        self.top = []  # drawn last
        self.u = config.pixel_width / config.frame_width
        self.size = (int(round((self.x1 - self.x0) * self.u)), int(round((self.y0 - self.y1) * self.u)))
        super().__init__(np.zeros((self.size[1], self.size[0], 4), np.uint8))
        self.width = self.x1 - self.x0
        self.move_to([(self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2, 0])

    def stamp(self, rgb, a, src, r):
        w, h, u = r[W] * self.u, r[H] * self.u, self.u
        if w < 1.5 or h < 1.5 or r[O] < 0.004:
            return
        n, m = src.shape[:2]
        cw = min(m, n * w / h) / r[Z]
        ch = cw * h / w
        cx, cy = np.clip(r[FX] * m, cw / 2, m - cw / 2) - cw / 2, np.clip(r[FY] * n, ch / 2, n - ch / 2) - ch / 2
        k = cw / w
        if k > 1.2:
            src = cv2.resize(src, (max(int(m / k), 2), max(int(n / k), 2)), interpolation=cv2.INTER_AREA)
            fx, fy = src.shape[1] / m, src.shape[0] / n
        else:
            fx = fy = 1
        px, py = (r[X] - self.x0) * u - w / 2, (self.y0 - r[Y]) * u - h / 2
        lo = np.maximum(np.floor([px, py]).astype(int), 0)
        hi = np.minimum(np.ceil([px + w, py + h]).astype(int), self.size)
        if (hi - lo < 1).any():
            return
        sx, sy = w / (cw * fx), h / (ch * fy)
        M = np.float32([[sx, 0, px - lo[0] - cx * fx * sx + sx / 2 - 0.5], [0, sy, py - lo[1] - cy * fy * sy + sy / 2 - 0.5]])
        im = cv2.warpAffine(src, M, tuple(int(v) for v in hi - lo), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        ex = np.clip(np.minimum(np.arange(lo[0], hi[0]) + 1 - px, px + w - np.arange(lo[0], hi[0])), 0, 1)
        ey = np.clip(np.minimum(np.arange(lo[1], hi[1]) + 1 - py, py + h - np.arange(lo[1], hi[1])), 0, 1)
        k = (ey[:, None] * ex[None] * r[O])[..., None].astype(np.float32)
        box = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        rgb[box] = rgb[box] * (1 - k) + im * k
        a[box] = a[box] * (1 - k) + k

    def draw(self):
        rgb = np.zeros((self.size[1], self.size[0], 3), np.float32)
        a = np.zeros((self.size[1], self.size[0], 1), np.float32)
        for i in [i for i in range(len(self.s)) if i not in self.top] + self.top:
            r = self.s[i]
            real = self.real[i] if i < len(self.real) else None
            if r[MIX] < 0.999 or real is None:
                self.stamp(rgb, a, self.shop[i], r)
            if r[MIX] > 0.001 and real is not None:
                q = r.copy()
                q[O] *= r[MIX]
                self.stamp(rgb, a, real, q)
        self.pixel_array = np.dstack([(rgb / np.maximum(a, 1e-4)).clip(0, 255), a * 255]).astype(np.uint8)
        return self

    def to(self, goal, t, order=None, spread=0.0, rate=SOFT):
        """Move to a new arrangement. order (0 to 1 per photo) and spread decide who starts first."""
        state, wait = {}, np.zeros(len(self.s)) if order is None else np.asarray(order) * spread

        def go(m, a):
            if "s" not in state:
                state["s"] = m.s.copy()
            u = np.clip((a - wait) / (1 - spread), 0, 1)
            m.s = state["s"] + (goal - state["s"]) * np.array([rate(v) for v in u])[:, None]
            m.draw()
        return UpdateFromAlphaFunc(self, go, run_time=t, rate_func=linear)


class Scene4(Told):
    n = 4

    def construct(self):
        self.start()
        self.swap()
        self.places()
        self.grade()
        self.percent()
        self.doubt()
        self.cases()

    def morph(self, texts, *more, t=0.7):
        morph(self, texts, *more, t=t)

    def label(self, s, y=LABEL_Y, color=MUTED):
        return B(s, L, y, BODY, color, LEFT)

    def drift(self, end, k=1.02, about=None):
        """A slow push on the photos while the voice goes on."""
        t = end - self.renderer.time
        if t < 0.1:
            return
        g = self.wall.s.copy()
        c = MID if about is None else about
        g[:, [X, Y]] = c + (g[:, [X, Y]] - c) * k
        g[:, [W, H]] *= k
        self.play(self.wall.to(g, t, rate=rate_functions.ease_in_out_sine))

    def closer(self, end, ids, k=1.06):
        """The frames stay, the photos inside come closer."""
        g = self.wall.s.copy()
        g[ids, Z] *= k
        self.play(self.wall.to(g, end - self.renderer.time, rate=rate_functions.ease_in_out_sine))

    # ---- the last picture of scene 3
    def chain(self):
        k, out = 0.76, Group()
        x = [L + k / 2 + i * PITCH * k / CELL for i in range(6)]
        for i, (p, q) in enumerate(zip(x, x[1:])):
            out.add(Line([p + k / 2, 3.2, 0], [q - k / 2, 3.2, 0], color=DEEP, stroke_width=2.5))
        for p, a in zip(x, (view(0, 340, (595, 341)), view(0, 340, (595, 341)), view(32, 320), view(32, 212))):
            out.add(pic(a, k * 0.97).move_to([p, 3.2, 0]))
        for p, name in zip(x, ("photo", "find", "rotate", "crop", "family", "variant")):
            out.add(Square(k, color=DEEP, stroke_width=2.5).move_to([p, 3.2, 0]), B(name, p - k / 2, 3.2 - k / 2 - 0.27, 24, INK, LEFT))
        one = VGroup(*[Line([0, -0.13 * i, 0], [w, -0.13 * i, 0], color=c, stroke_width=5) for i, (w, c) in enumerate(((0.1, RULE), (0.1, RULE), (0.5, GILT), (0.1, RULE), (0.1, RULE)))])
        two = VGroup(*[Line([0, -0.15 * i, 0], [w, -0.15 * i, 0], color=c, stroke_width=4) for i, (w, c) in enumerate(((0.46, RULE), (0.5, DEEP), (0.4, RULE)))])
        return out.add(one.move_to([x[4], 3.2, 0]), two.move_to([x[5], 3.2, 0]))

    def start(self):
        self.keys, self.good = pick()
        real = [np.asarray(Image.open(A / f"tiles/{k}.jpg").convert("RGB")) for k in self.keys]
        for k, *_ in (*PLACES, *CASES):
            real[self.keys.index(k)] = big_photo(k)
        w = self.wall = Wall(shop_tiles(), real)
        u = 6.4 * 1.03 ** 2 / 14
        for i in range(125):
            w.s[i, [X, Y, W, H]] = MID[0] + (i % 14 - 6.5) * u, MID[1] - (i // 14 - 4) * u, u, u
        self.num = B(r"99.2\%", L, -0.55, BIG, DEEP, LEFT)
        self.lab = B("about 1 miss in 125", L, -1.35, BODY, WRONG, LEFT)
        self.box = Square(u, color=WRONG, stroke_width=3).move_to([*w.s[80, [X, Y]], 0])
        self.credit = B("photos: swisswatchexpo.com", 0.1, -3.65, SMALL, MUTED, LEFT)
        self.add(self.chain(), w.draw(), self.num, self.lab, self.box, self.credit)

    def grid(self):
        g = self.wall.s.copy()
        for i in range(73):
            r, c = divmod(i, 11)
            g[i] = MID[0] + (c - 5) * S, MID[1] - (r - 3) * S, S * 0.96, S * 0.96, 1, 1, 0.5, 0.5, 1
        return g

    def swap(self):
        # "but when I tried this on": the old score steps back, the shop photos turn into real ones
        ref, note = B(r"99.2\%", L, REF_Y, REF, MUTED, LEFT), self.label("on shop photos", REF_NOTE_Y)
        self.until(0.3)
        self.morph([(self.num, ref), (self.lab, note)], FadeOut(self.box, self.credit, run_time=0.3), t=0.8)
        self.ref, self.ref_note = ref, note
        g = self.grid()
        g[73:, [W, H, O]] = 0
        order = np.array([(i % 14 + i // 14) / 21 for i in range(125)])
        self.num, self.lab = B("73", L, NUM_Y, BIG, DEEP, LEFT), self.label("photos by real people")
        self.until(1.3)
        self.play(self.wall.to(g, 1.6, order, 0.5),
                  Succession(Wait(0.85), FadeIn(self.num, shift=UP * 0.25, run_time=0.6)))
        self.wall.s = self.wall.s[:73]
        self.until(3.5)
        self.play(FadeIn(self.lab, shift=RIGHT * 0.15), run_time=0.35)
        self.drift(5.8, 1.012)

    def places(self):
        # "on wrists, behind shop windows, and terrible lighting": one photo of each comes forward
        w, back = self.wall, self.grid()
        ids = [self.keys.index(p[0]) for p in PLACES]
        gap, high = 0.14, 7 * S
        wide = (11 * S - 2 * gap) / 3
        words = VGroup()
        for j, (t, i, (_, fx, fy, z, word)) in enumerate(zip((5.85, 6.85, 7.95), ids, PLACES)):
            g = w.s.copy()
            rest = [q for q in range(73) if q not in ids[:j + 1]]
            g[rest, O] = (0.3, 0.16, 0)[j]
            x = MID[0] - 5.5 * S + wide / 2 + j * (wide + gap)
            g[i] = x, MID[1], wide, high, 1, 1, fx, fy, z
            w.top = ids[:j + 1]
            words.add(B(word, x - wide / 2, MID[1] - high / 2 - 0.42, 28, INK, LEFT))
            self.until(t)
            self.play(w.to(g, 0.75), Succession(Wait(0.4), FadeIn(words[-1], shift=UP * 0.12, run_time=0.35)))
        self.credits = self.credit_line([p[0] for p in PLACES], MID[0] - 5.5 * S)
        self.play(FadeIn(self.credits), run_time=0.2)
        self.closer(9.35, ids)
        self.play(w.to(back, 0.8), FadeOut(words, self.credits, run_time=0.3))
        w.top = []

    def credit_line(self, keys, x):
        who = ", ".join(dict.fromkeys(RUNS[k]["who"].split(" (")[0] for k in keys))
        return B(f"photos: {who} (CC)", x, -3.8, SMALL - 2, MUTED, LEFT)

    def grade(self):
        # "out of those 73 photos": the wrong ones go pale, row by row
        w, ok = self.wall, [k in self.good for k in self.keys]
        g = w.s.copy()
        g[[not v for v in ok], O] = 0.22
        self.until(10.3)
        self.play(w.to(g, 2.6, np.arange(73) / 72, 0.86))
        # "it got only 24": the right ones gather in one block, the wrong ones fill two
        good, bad = [i for i in range(73) if ok[i]], [i for i in range(73) if not ok[i]]
        lead = [self.keys.index(c[0]) for c in CASES]
        blocks = [good, [lead[1]] + [i for i in bad if i not in lead][:24], [lead[2]] + [i for i in bad if i not in lead][24:]]
        g = w.s.copy()
        for b, ids in enumerate(blocks):
            ids.sort()
            for n, i in enumerate(ids):
                g[i, [X, Y]] = GROUP_X[b] + (n % 5 - 2) * S, GROUP_Y - (n // 5 - 2) * S
                g[i, O] = 0.5 if b else 1
        self.blocks, self.lead = blocks, lead
        num, lab = B("24", L, NUM_Y, BIG, DEEP, LEFT), self.label("of 73 right")
        self.until(13.15)
        self.morph([(self.num, num), (self.lab, lab)], w.to(g, 1.05, np.arange(73) / 72, 0.25), t=0.8)
        self.num, self.lab = num, lab
        y = GROUP_Y - BLOCK / 2 - 0.12
        self.lines = VGroup(*[Line([x - BLOCK / 2, y, 0], [x + BLOCK / 2, y, 0], color=c, stroke_width=3) for x, c in zip(GROUP_X, (DEEP, WRONG, WRONG))])
        self.join = Line(self.lines[1].get_end(), self.lines[2].get_start(), color=WRONG, stroke_width=3)
        self.sides = VGroup(*[B(s, GROUP_X[i] - BLOCK / 2, y - 0.42, BODY, c, LEFT) for i, s, c in ((0, "right", DEEP), (1, "wrong", WRONG))])
        self.play(*[Create(m) for m in (*self.lines, self.join)], FadeIn(self.sides, shift=DOWN * 0.1), run_time=0.5)

    def percent(self):
        # "roughly 33%"
        num, lab = B(r"33\%", L, NUM_Y, BIG, DEEP, LEFT), self.label("on real photos")
        self.until(15.95)
        self.morph([(self.num, num), (self.lab, lab)], t=0.8)
        self.num, self.lab = num, lab
        self.closer(19.25, range(73), 1.12)

    def doubt(self):
        # "almost perfect on my test set": for a moment every photo is a shop photo again, and right
        w = self.wall
        now, g = w.s.copy(), w.s.copy()
        g[:, MIX], g[:, O], g[:, Z] = 0, 1, 1
        order = np.array([(w.s[i, X] - w.s[:, X].min()) for i in range(73)])
        order /= order.max()
        shop = B(r"99.2\%", L, REF_Y, REF, DEEP, LEFT)
        self.play(w.to(g, 1.1, order, 0.5), Transform(self.ref, shop), self.ref_note.animate.set_color(DEEP), self.num.animate.set_opacity(0.25), self.lab.animate.set_opacity(0.25),
                  self.lines.animate.set_color(DEEP), self.join.animate.set_color(DEEP), FadeOut(self.sides, run_time=0.4), run_time=1.1)
        # "turned out to be wrong"
        self.closer(22.3, range(73), 1.1)
        self.play(w.to(now, 0.9, order, 0.5), self.ref.animate.set_color(MUTED), self.ref_note.animate.set_color(MUTED), self.num.animate.set_opacity(1), self.lab.animate.set_opacity(1),
                  *[m.animate.set_color(c) for m, c in zip((*self.lines, self.join), (DEEP, WRONG, WRONG, WRONG))], run_time=0.9)

    def cases(self):
        # "two times out of three": each third becomes one photo and what the model said about it
        w, g = self.wall, self.wall.s.copy()
        for b, (ids, i, (k, fx, fy, z)) in enumerate(zip(self.blocks, self.lead, CASES)):
            for q in ids:
                g[q, [X, Y]] = GROUP_X[b] + (g[q, X] - GROUP_X[b]) * 0.7, GROUP_Y + (g[q, Y] - GROUP_Y) * 0.7
                g[q, O] = 0
            g[i] = GROUP_X[b], GROUP_Y, BLOCK, BLOCK, 1, 1, fx, fy, z
        w.top = self.lead
        self.until(23.35)
        self.play(w.to(g, 0.85), Uncreate(self.join, run_time=0.4))
        facts = VGroup()
        for b, (k, *_) in enumerate(CASES):
            r, x, y = RUNS[k], GROUP_X[b] - BLOCK / 2, self.lines[0].get_y()
            c = DEEP if r["true"] == r["guess"] else WRONG
            facts.add(VGroup(B(NAMES[r["true"]], x, y - 0.42, 32, INK, LEFT), B(f"it said {NAMES[r['guess']]}", x, y - 0.84, 32, c, LEFT),
                             B(f"{100 * r['sure']:.0f}\\% sure", x, y - 1.2, 24, MUTED, LEFT)))
        for f, t in zip(facts, (24.25, 24.6, 24.95)):
            self.until(t)
            self.play(FadeIn(f, shift=DOWN * 0.1), run_time=0.3)
        self.play(FadeIn(self.credit_line([c[0] for c in CASES], GROUP_X[0] - BLOCK / 2)), run_time=0.2)
        self.closer(27.3, self.lead, 1.05)
        # "which is pretty bad"
        self.play(self.num.animate.set_color(WRONG), run_time=0.5)
        self.closer(28.72, self.lead, 1.02)
