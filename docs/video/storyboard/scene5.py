"""Scene 5: why 99.2% was not true. The shop takes every photo the same way, so test photos had near-identical twins in training."""
import copy

from scene3 import NAME
from scene4 import *

DATA5 = json.loads((A / "scene5.json").read_text())
PAIRS, HEROES, LISTING = DATA5["pairs"], DATA5["heroes"], DATA5["listing"]
# middle of the dial, tip of the hour hand, tip of the minute hand (share of the photo)
HANDS = (((0.470, 0.510), (0.372, 0.440), (0.690, 0.400)), ((0.478, 0.520), (0.340, 0.418), (0.732, 0.392)), ((0.470, 0.497), (0.365, 0.430), (0.665, 0.372)),
         ((0.480, 0.475), (0.375, 0.392), (0.635, 0.372)), ((0.483, 0.520), (0.335, 0.412), (0.765, 0.378)))
N_TRAIN, N_TEST, ROWS = 98, 21, 7
U = 0.58  # one photo in the split
TOP_Y, HEAD_Y = 2.2, 2.5
TRAIN_X, TEST_X = L, -L - 3 * U
FOOT_Y, FOOT = -3.1, 120
ROW_U, ROW_YC = 2.54, 0.75  # the five watches side by side
HUGE = 4.7


def tiles():
    """Photo numbers in a fixed order: training, test, the other 11 twins, more test photos, more training photos."""
    twins = [p[1] for p in PAIRS]
    train = list(dict.fromkeys(twins + HEROES + LISTING[1:]))
    more = DATA5["train"]
    train += more[:N_TRAIN - len(train)]
    test = [PAIRS[0][0], PAIRS[1][0], LISTING[0], *DATA5["test"][:18]]
    return train + test + [p[0] for p in PAIRS[2:]] + DATA5["test"][18:] + more[-65:]


def cutout(a):
    """The photo in page color, with the white around the watch see-through, so photos can pass over each other."""
    n = a.shape[0]
    grey = np.pad(a.min(2), 1, constant_values=255)
    mask = np.zeros((n + 4, n + 4), np.uint8)
    cv2.floodFill(grey, mask, (0, 0), 0, 5, 0, cv2.FLOODFILL_FIXED_RANGE | cv2.FLOODFILL_MASK_ONLY | (255 << 8) | 4)
    solid = cv2.GaussianBlur(255 - mask[2:-2, 2:-2], (0, 0), max(n / 500, 0.4))
    return np.dstack([(a * CREAM).astype(np.uint8), solid])


class Stage(Wall):
    x0, x1, y0, y1 = -64 / 9, 64 / 9, 4.0, -4.0
    small = {}  # photos already shrunk to a size

    def stamp(self, rgb, a, src, r):
        """Like Wall.stamp for square photos, but a fourth channel in src is its opacity."""
        if src.shape[2] == 3:
            return super().stamp(rgb, a, src, r)
        u, n = self.u, src.shape[0]
        w, h = r[W] * u, r[H] * u
        if w < 1.5 or h < 1.5 or r[O] < 0.004:
            return
        if n > 1.2 * w:
            key = id(src), max(int(round(w)), 2)
            if key not in self.small:
                if len(self.small) > 1500:
                    self.small.clear()
                self.small[key] = cv2.resize(src, (key[1],) * 2, interpolation=cv2.INTER_AREA)
            src = self.small[key]
            n = src.shape[0]
        px, py = (r[X] - self.x0) * u - w / 2, (self.y0 - r[Y]) * u - h / 2
        lo = np.maximum(np.floor([px, py]).astype(int), 0)
        hi = np.minimum(np.ceil([px + w, py + h]).astype(int), self.size)
        if (hi - lo < 1).any():
            return
        sx, sy = w / n, h / n
        M = np.float32([[sx, 0, px - lo[0] + sx / 2 - 0.5], [0, sy, py - lo[1] + sy / 2 - 0.5]])
        im = cv2.warpAffine(src, M, tuple(int(v) for v in hi - lo), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        ex = np.clip(np.minimum(np.arange(lo[0], hi[0]) + 1 - px, px + w - np.arange(lo[0], hi[0])), 0, 1)
        ey = np.clip(np.minimum(np.arange(lo[1], hi[1]) + 1 - py, py + h - np.arange(lo[1], hi[1])), 0, 1)
        k = (ey[:, None] * ex[None] * r[O] / 255)[..., None].astype(np.float32) * im[..., 3:]
        box = rgb[lo[1]:hi[1], lo[0]:hi[0]]
        box += (im[..., :3] - box) * k

    def draw(self):
        """Paint straight on the page color. The stage fills the frame and lies under everything else."""
        rgb = np.empty((self.size[1], self.size[0], 3), np.float32)
        rgb[:] = CREAM * 255
        a = np.zeros((*rgb.shape[:2], 1), np.float32)
        top = set(self.top)
        for i in [i for i in range(len(self.s)) if i not in top] + self.top:
            r = self.s[i]
            if r[O] < 0.004:
                continue
            real = self.real[i]
            if r[MIX] < 0.999 or real is None:
                self.stamp(rgb, a, self.shop[i], r)
            if r[MIX] > 0.001 and real is not None:
                q = r.copy()
                q[O] *= r[MIX]
                self.stamp(rgb, a, real, q)
        self.pixel_array = np.dstack([(rgb + 0.5).astype(np.uint8), np.full(rgb.shape[:2], 255, np.uint8)])
        return self

    def __deepcopy__(self, memo):
        """Copies share the photos."""
        memo[id(self.shop)], memo[id(self.real)] = self.shop, self.real
        new = self.__class__.__new__(self.__class__)
        memo[id(self)] = new
        for k, v in self.__dict__.items():
            setattr(new, k, copy.deepcopy(v, memo))
        return new


def show(self, m, frame):
    if isinstance(m, Stage) and m.pixel_array.shape[:2] == frame.shape[:2]:
        frame[..., :3] = m.pixel_array[..., :3]
    else:
        draw_image(self, m, frame)


Camera.display_image_mobject = show


class Scene5(Scene4):
    n = 5

    def construct(self):
        self.open()
        self.split()
        self.usual()
        self.same_way()
        self.twins()
        self.thirteen()
        self.remember()
        self.one_shop()
        self.rebuild()

    def go(self, g, t, *more, order=None, spread=0.0):
        self.play(self.w.to(g, t, order, spread), *more)

    def push(self, end, k=1.015, about=(0, 0)):
        """A slow push while the voice goes on."""
        t = end - self.renderer.time
        if t < 0.1:
            return
        g = self.w.s.copy()
        c = np.array(about)
        g[:, [X, Y]] = c + (g[:, [X, Y]] - c) * k
        g[:, [W, H]] *= k
        self.play(self.w.to(g, t, rate=rate_functions.ease_in_out_sine))

    @staticmethod
    def put(g, i, x, y, u, o=1.0):
        g[i, [X, Y]], g[i, [W, H]], g[i, O] = (x, y), u, o

    def blocks(self, g, train=None, test=None, o=1.0):
        """Training on the left, test on the right, same photo size, so the widths tell the shares."""
        for ids, x0 in ((self.train if train is None else train, TRAIN_X), (self.test if test is None else test, TEST_X)):
            for n, i in enumerate(ids):
                self.put(g, i, x0 + (n // ROWS + 0.5) * U, TOP_Y - (n % ROWS + 0.5) * U, U, o)
        return g

    # ---- "so, what could have gone wrong, though?"
    def open(self):
        ids = tiles()
        assert len(ids) == len(set(ids)) == 264
        self.at = {k: i for i, k in enumerate(ids)}
        large = {*HEROES, *PAIRS[0]}
        mid = {k for p in PAIRS for k in p}
        raw = []
        for k in ids:
            im = Image.open(A / f"s5/{k}.jpg")
            n = 500 if k in large else 260 if k in mid else 140
            raw.append(np.asarray(im.resize((n, n), Image.LANCZOS)))
        big = [big_photo(c[0]) for c in CASES]
        self.raw = raw
        w = self.w = Stage([cutout(a) for a in raw] + big, raw + [None] * 3)
        rng = np.random.default_rng(11)
        self.train = [int(i) for i in rng.permutation(N_TRAIN)]
        self.test = [int(i) for i in N_TRAIN + rng.permutation(N_TEST)]
        self.first = [int(i) for i in rng.permutation(N_TRAIN + N_TEST)]
        w.s[:, O] = 0
        for b, (_, fx, fy, z) in enumerate(CASES):
            w.s[264 + b] = GROUP_X[b], GROUP_Y, BLOCK, BLOCK, 1, 0, fx, fy, z * 1.05 * 1.02
        for n, i in enumerate(self.first[:75]):
            self.put(w.s, i, GROUP_X[n // 25] + (n % 5 - 2) * 0.12, GROUP_Y - (n % 25 // 5 - 2) * 0.12, 0.12, 0)
        w.top = [264, 265, 266]
        y = GROUP_Y - BLOCK / 2 - 0.12
        lines = VGroup(*[Line([x - BLOCK / 2, y, 0], [x + BLOCK / 2, y, 0], color=c, stroke_width=3) for x, c in zip(GROUP_X, (DEEP, WRONG, WRONG))])
        facts = VGroup()
        for b, (k, *_) in enumerate(CASES):
            r, x = RUNS[k], GROUP_X[b] - BLOCK / 2
            facts.add(B(NAMES[r["true"]], x, y - 0.42, 32, INK, LEFT), B(f"it said {NAMES[r['guess']]}", x, y - 0.84, 32, DEEP if r["true"] == r["guess"] else WRONG, LEFT),
                      B(f"{100 * r['sure']:.0f}\\% sure", x, y - 1.2, 24, MUTED, LEFT))
        chain, credit = self.chain(), self.credit_line([c[0] for c in CASES], GROUP_X[0] - BLOCK / 2)
        ref, note = B(r"99.2\%", L, REF_Y, REF, MUTED, LEFT), self.label("on shop photos", REF_NOTE_Y)
        num, lab = B(r"33\%", L, NUM_Y, BIG, WRONG, LEFT), self.label("on real photos")
        self.add(w.draw(), chain, lines, facts, credit, ref, note, num, lab)
        # the 99.2% comes back into focus, and each photo breaks into shop photos
        g = w.s.copy()
        for n, i in enumerate(self.first[:75]):
            self.put(g, i, 6.35 - (2.5 - n // 25) * 2.76 + (n % 5 - 2) * 0.53, GROUP_Y - (n % 25 // 5 - 2) * 0.53, 0.53)
        g[264:, O] = 0
        g[264:, [W, H]] *= 0.75
        num2, lab2 = B(r"99.2\%", L, NUM_Y, BIG, DEEP, LEFT), self.label("on shop photos")
        self.until(0.45)
        self.remove(note)
        self.play(FadeOut(facts, lines, credit, run_time=0.35), FadeOut(num, lab, shift=DOWN * 0.3, run_time=0.35), Succession(Wait(0.2), AnimationGroup(ReplacementTransform(ref, num2), ReplacementTransform(note, lab2), run_time=0.9)),
                  w.to(g, 1.3, np.r_[[(i % 25) / 24 for i in range(264)], 0, 0, 0], 0.35))
        w.s[264:, O], w.top = 0, []
        self.num, self.lab, self.chained = num2, lab2, chain

    def split(self):
        # "I took all my photos": everything else leaves, the photos take the page
        w, g, u = self.w, self.w.s.copy(), 0.74
        cell = lambda n: ((n % 17 - 8) * u, (3 - n // 17) * u)
        for n, i in enumerate(self.first):
            if n >= 75:
                self.put(w.s, i, *cell(n), 0.05, 0)
            self.put(g, i, *cell(n), u)
        self.until(3.6)
        self.go(g, 1.5, self.chained.animate(run_time=0.8, rate_func=SOFT).shift(UP * 2), FadeOut(self.num, self.lab, shift=LEFT * 0.4, run_time=0.5), order=np.arange(267) % 17 / 16, spread=0.35)
        self.remove(self.chained)
        # "shuffled them"
        self.until(6.1)
        for seed, t in ((2, 0.62), (3, 0.62)):
            g = w.s.copy()
            for n, i in enumerate(np.random.default_rng(seed).permutation(self.first)):
                self.put(g, i, *cell(n), u)
            self.go(g, t)
        # "most of them into a training set", "the rest into a test set"
        self.heads = VGroup(B("training", TRAIN_X, HEAD_Y, NAME, DEEP, LEFT), B("test", TEST_X, HEAD_Y, NAME, DEEP, LEFT))
        end, g = self.blocks(w.s.copy()), w.s.copy()
        g[self.train] = end[self.train]
        for i in self.test:
            g[i, X], g[i, O] = 5.4 + (g[i, X] - 5.4) * 0.35, 0.45
        order = np.zeros(267)
        order[self.train] = [n / (N_TRAIN - 1) for n in range(N_TRAIN)]
        self.until(7.5)
        self.go(g, 2.0, Succession(Wait(1.2), FadeIn(self.heads[0], shift=RIGHT * 0.15, run_time=0.5)), order=order, spread=0.45)
        order[self.test] = [n / (N_TEST - 1) for n in range(N_TEST)]
        self.until(10.45)
        self.go(end, 1.8, Succession(Wait(1.3), FadeIn(self.heads[1], shift=RIGHT * 0.15, run_time=0.5)), order=order, spread=0.45)

    def usual(self):
        # "this process sounds pretty reasonable": the photos teach the model, the model takes the test
        w, y = self.w, TOP_Y - 3.5 * U
        box = Square(1.15, color=GILT_INK, stroke_width=3).move_to([(TRAIN_X + 14 * U + TEST_X) / 2, y, 0])
        bars = VGroup(*[Line([0, -0.18 * i, 0], [v, -0.18 * i, 0], color=c, stroke_width=6) for i, (v, c) in enumerate(((0.14, RULE), (0.14, RULE), (0.68, GILT), (0.14, RULE), (0.14, RULE)))]).move_to(box)
        name = B("model", box.get_left()[0], box.get_bottom()[1] - 0.36, 28, GILT_INK, LEFT)
        a = Line([TRAIN_X + 14 * U + 0.1, y, 0], box.get_left(), color=DEEP, stroke_width=2.5)
        b = Line(box.get_right(), [TEST_X - 0.1, y, 0], color=DEEP, stroke_width=2.5)
        self.until(13.2)
        self.sweep(self.train, 1.3, Succession(Wait(0.7), Create(a, run_time=0.5)))
        self.play(Create(box), FadeIn(name), LaggedStart(*[Create(m) for m in bars], lag_ratio=0.15), run_time=0.7)
        score = B(r"99.2\%", TEST_X, TOP_Y - 7 * U - 0.62, NAME, DEEP, LEFT)
        self.until(15.5)
        self.play(Create(b), run_time=0.4)
        self.sweep(self.test, 1.0, Succession(Wait(0.6), FadeIn(score, shift=UP * 0.12, run_time=0.4)))
        self.machine = VGroup(box, bars, name, a, b, score)
        # "just like all the other machine learning processes"
        flow = [Dot([p.get_start()[0], y, 0], 0.07, color=DEEP) for p in (a, a, a)]
        self.until(17.25)
        self.play(LaggedStart(*[Succession(FadeIn(d, run_time=0.05), d.animate(run_time=0.55).move_to(a.get_end()), d.animate(run_time=0.01).move_to(b.get_start()), d.animate(run_time=0.55).move_to(b.get_end()), FadeOut(d, run_time=0.05)) for d in flow], lag_ratio=0.35))

    def sweep(self, ids, t, *more):
        """A pale band runs over the photos: they are being read."""
        x = self.w.s[ids, X]
        at_ = (x - x.min()) / np.ptp(x)
        keep = self.w.s[ids, O].copy()

        def go(m, a):
            m.s[ids, O] = keep * (1 - 0.7 * np.exp(-((a * 1.5 - 0.25 - at_) / 0.13) ** 2))
            if a >= 1:
                m.s[ids, O] = keep
            m.draw()
        self.play(UpdateFromAlphaFunc(self.w, go, run_time=t, rate_func=linear), *more)

    def same_way(self):
        # "this shop takes every photo the same way": five different watches come forward
        w, g = self.w, self.w.s.copy()
        g[:, O] = 0
        self.five = [self.at[k] for k in HEROES]
        self.hub = [((n - 2) * ROW_U, ROW_YC) for n in range(5)]
        for i, (x, y), (c, _, _) in zip(self.five, self.hub, HANDS):
            self.put(g, i, x + (0.5 - c[0]) * ROW_U, y - (0.5 - c[1]) * ROW_U, ROW_U)
        w.top = self.five
        self.until(19.7)
        self.go(g, 1.2, FadeOut(self.machine, self.heads, run_time=0.4))
        self.heads.set_opacity(1)
        credit = B("photos: swisswatchexpo.com", L, -3.65, SMALL, MUTED, LEFT)
        self.play(FadeIn(credit), run_time=0.3)
        self.credit = credit
        for i in self.five:  # each one steps up as it is counted
            g = w.s.copy()
            up = w.s.copy()
            up[i, [W, H]] *= 1.07
            self.play(w.to(up, 0.2))
            self.play(w.to(g, 0.2))
        # one line through every dial, then the light, then the hands
        y, xs = -1.62, (L, L + 2 * ROW_U, L + 4 * ROW_U - 0.35)
        words = VGroup(*[B(s, x, y, NAME, c, LEFT) for s, x, c in zip(("same angle", "same light", "same time"), xs, (DEEP, DEEP, GILT_INK))])
        level = Line([L, ROW_YC, 0], [-L, ROW_YC, 0], color=GILT_INK, stroke_width=2)
        plumb = VGroup(*[Line([x, ROW_YC + 1.27, 0], [x, ROW_YC - 1.27, 0], color=GILT_INK, stroke_width=2) for x, _ in self.hub])
        self.until(24.35)
        self.play(Create(level), LaggedStart(*[Create(m) for m in plumb], lag_ratio=0.12), Succession(Wait(0.15), FadeIn(words[0], shift=UP * 0.12, run_time=0.35)), run_time=0.8)
        self.until(25.4)
        self.sweep(self.five, 0.95, FadeOut(level, plumb, run_time=0.4), FadeIn(words[1], shift=UP * 0.12, run_time=0.35))
        self.hands = VGroup()
        for (x, y0), (c, h, m) in zip(self.hub, HANDS):
            o = np.array([x, y0, 0])
            tip = lambda p: o + np.array([p[0] - c[0], c[1] - p[1], 0]) * ROW_U
            self.hands.add(VGroup(Line(o, tip(h), color=GILT, stroke_width=7), Line(o, tip(m), color=GILT, stroke_width=7), Dot(o, 0.06, color=GILT)))
        self.until(26.5)
        self.play(LaggedStart(*[AnimationGroup(Create(h[0]), Create(h[1]), FadeIn(h[2])) for h in self.hands], lag_ratio=0.15), Succession(Wait(0.5), FadeIn(words[2], shift=UP * 0.12, run_time=0.35)), run_time=1.2)
        self.words = words

    def twins(self):
        # "so when I shuffle them": the five lie on top of each other, only one is left, and it turns out to be two
        w, g = self.w, self.w.s.copy()
        a, b = self.at[PAIRS[0][1]], self.at[PAIRS[0][0]]
        mid = np.array([0.0, 0.0])
        goal = VGroup()
        for i, (c, _, _), h in zip(self.five, HANDS, self.hands):
            self.put(g, i, mid[0] + (0.5 - c[0]) * HUGE, mid[1] - (0.5 - c[1]) * HUGE, HUGE, 0.45)
            g[i, MIX] = 0
            goal.add(h.copy().scale(HUGE / ROW_U, about_point=h[2].get_center()).shift(np.array([*mid, 0]) - h[2].get_center()))
        w.top = [a] + [i for i in self.five if i != a]
        for n, i in enumerate(w.top):
            g[i, O] = 1 / (n + 1)
        self.until(28.75)
        self.go(g, 1.15, Transform(self.hands, goal), FadeOut(self.words, run_time=0.4))
        g = w.s.copy()
        g[[i for i in self.five if i != a], O] = 0
        self.until(30.6)
        self.go(g, 0.7, FadeOut(self.hands, run_time=0.5))
        side = 3.35
        w.s[b] = w.s[a]
        w.top = [b, a]
        g = w.s.copy()
        g[a, [X, Y]], g[b, [X, Y]] = (-side, -0.35), (side, -0.35)
        half = w.s.copy()
        half[a] = g[a]
        h1, h2 = B("training", -side - 1.45, HEAD_Y, NAME, DEEP, LEFT), B("test", side - 1.45, HEAD_Y, NAME, DEEP, LEFT)
        self.until(32.5)
        self.go(half, 1.2, Succession(Wait(0.8), FadeIn(h1, shift=RIGHT * 0.15, run_time=0.4)))
        self.until(35.3)
        self.go(g, 1.2, Succession(Wait(0.8), FadeIn(h2, shift=RIGHT * 0.15, run_time=0.4)))
        self.pair_heads, self.pair = VGroup(h1, h2), (a, b)

    def thirteen(self):
        # "around 13% of my test photos had a twin like that"
        w = self.w
        a, b = self.pair
        self.t13 = [self.at[p[0]] for p in PAIRS]
        self.m13 = [self.at[p[1]] for p in PAIRS]
        others = [i for i in range(N_TRAIN, 199) if i not in self.t13 and i != self.at[LISTING[0]]]
        assert len(others) == 87
        order = np.random.default_rng(8).permutation(self.t13 + others)
        u, x0, y0 = 0.6, -L - 6.0, 3.15
        g = w.s.copy()
        g[a, X], g[a, O] = -9.5, 0
        for n, i in enumerate(order):
            x, y = x0 + (n % 10 + 0.5) * u, y0 - (n // 10 + 0.5) * u
            if i != b:
                self.put(w.s, i, x, y, 0.05, 0)
            self.put(g, i, x, y, u)
        w.top = [b]
        delay = np.zeros(267)
        delay[order] = np.arange(100) / 99
        delay[b] = 0
        self.until(38.2)
        self.go(g, 1.2, FadeOut(self.pair_heads, run_time=0.4), order=delay, spread=0.4)
        num, lab = B(r"13\%", L, NUM_Y, BIG, GILT_INK, LEFT), VGroup(self.label("of my test photos"), self.label("had a twin in training", LABEL_Y - 0.5))
        g = w.s.copy()
        g[others, O] = 0.16
        self.go(g, 1.5, Succession(Wait(0.1), FadeIn(num, shift=UP * 0.25, run_time=0.6)), order=delay, spread=0.7)
        self.play(FadeIn(lab, shift=RIGHT * 0.15), run_time=0.4)
        g = w.s.copy()
        g[self.t13, W] *= 1.12
        g[self.t13, H] *= 1.12
        self.until(41.9)
        self.go(g, 0.7)
        self.num, self.lab, self.others = num, lab, others

    def remember(self):
        # "those": the 13 line up over their twins
        w, u = self.w, 12.7 / 13
        g = w.s.copy()
        g[self.others, O] = 0
        ys = (1.0, -1.0)
        for n, (t, m) in enumerate(zip(self.t13, self.m13)):
            x = L + (n + 0.5) * u
            self.put(w.s, m, x, ys[1] - 0.5, u, 0)
            self.put(g, t, x, ys[0], u)
            self.put(g, m, x, ys[1], u)
        w.top = self.m13 + self.t13
        up = B("test photo", L, ys[0] + 0.72, BODY, MUTED, LEFT)
        low = B("its twin in training", L, ys[1] - 0.95, BODY, MUTED, LEFT)
        self.until(43.8)
        delay = np.zeros(267)
        delay[self.t13] = delay[self.m13] = np.arange(13) / 12
        self.go(g, 1.5, FadeOut(self.num, self.lab, run_time=0.4), Succession(Wait(0.9), FadeIn(up, low, run_time=0.4)), order=delay, spread=0.4)
        # "remembering a photo it had already seen": each one lands on its twin
        g = w.s.copy()
        g[self.t13, Y] = g[self.m13, Y] = 0
        self.until(47.3)
        said = B("the model remembers the photo", L, -1.2, NAME, DEEP, LEFT)
        self.go(g, 1.7, FadeOut(up, run_time=0.4), order=delay, spread=0.5)
        self.morph([(low, said)], t=0.8)
        # "without actually learning much about the watch itself"
        g = w.s.copy()
        g[self.t13, O] = 0
        for i in self.m13:
            im = self.raw[i]
            w.real[i] = cutout(im)
            w.real[i][..., :] = cv2.GaussianBlur(w.real[i], (0, 0), im.shape[0] / 14)
        g[self.m13, MIX] = 1
        w.s[self.t13, O] = 0
        self.until(50.7)
        not_ = B("not the watch", L, -1.2 - 0.62, NAME, WRONG, LEFT)
        self.go(g, 1.3, Succession(Wait(0.5), FadeIn(not_, shift=RIGHT * 0.15, run_time=0.4)), order=delay, spread=0.4)
        self.said = VGroup(said, not_)
        self.push(54.35, 1.025)

    def one_shop(self):
        # "every training photo came from the same shop": the row grows into a full wall
        w, g, u = self.w, self.w.s.copy(), 0.667
        spot = np.random.default_rng(6).permutation(264)
        for r in range(12):
            for c in range(22):
                i = spot[r * 22 + c]
                g[i, [X, Y]], g[i, [W, H]], g[i, O], g[i, MIX] = ((c - 10.5) * u, (5.5 - r) * u), u, 1, 0
                if w.s[i, O] < 0.05:
                    w.s[i, [X, Y]], w.s[i, [W, H]], w.s[i, MIX] = g[i, [X, Y]], 0.05, 0
        far = np.hypot(g[:, X], g[:, Y])
        w.top = []
        self.until(54.4)
        self.go(g, 1.9, FadeOut(self.said, self.credit, run_time=0.4), order=far / far.max(), spread=0.5)
        for i in self.m13:
            w.real[i] = self.raw[i]
        self.push(57.9, 1.02)
        # "with the same white background"
        g = w.s.copy()
        g[:264, MIX] = 1
        g[:264, [W, H]] *= 0.96
        self.go(g, 1.1, order=(g[:, X] - g[:, X].min()) / np.ptp(g[:, X]), spread=0.5)
        # "so that test only told me"
        self.until(60.3)
        k, c = 0.44, np.array([3.05, 0.1])
        g = w.s.copy()
        g[:264, [X, Y]] = c + g[:264, [X, Y]] * k
        g[:264, [W, H]] *= k
        num, lab = B(r"99.2\%", L, NUM_Y, BIG, DEEP, LEFT), self.label("on shop photos")
        self.go(g, 1.2, Succession(Wait(0.7), FadeIn(num, lab, shift=UP * 0.2, run_time=0.5)))
        one = self.label("on photos from one shop", color=WRONG)
        self.push(63.7, 1.02, c)
        self.morph([(lab, one)], t=0.8)
        self.num, self.lab = num, one

    def rebuild(self):
        w = self.w
        g = self.blocks(w.s.copy())
        g[:, MIX] = 0
        g[199:264, O] = g[119:199, O] = 0
        num, lab = B(r"13\%", L, FOOT_Y, FOOT, GILT_INK, LEFT), B("of the test has a twin in training", L + 3.15, FOOT_Y, BODY, MUTED, LEFT)
        self.until(66.2)
        order = np.zeros(267)
        order[self.train + self.test] = np.arange(119) / 118
        self.morph([(self.num, num), (self.lab, lab)], self.w.to(g, 1.4, order, 0.4), Succession(Wait(0.9), FadeIn(self.heads, run_time=0.4)), t=1.0)
        # "matching listings on the same side"
        moved, mates = self.at[LISTING[0]], [self.at[k] for k in LISTING[1:]]
        copies = [self.at[p[0]] for p in PAIRS[:2]]
        orig = [self.at[p[1]] for p in PAIRS[:2]]
        pale, lit = 0.16, 1.75

        def focus(g, ids):
            g[:119, O] = pale
            for i in ids:
                g[i, O] = 1
                g[i, [W, H]] = U * lit
            return g
        w.top = [*mates, moved]
        self.until(69.0)
        self.go(focus(w.s.copy(), [*mates, moved]), 0.7)
        g = w.s.copy()
        x, y = TRAIN_X + 7 * U, TOP_Y - 3.5 * U
        for n, i in enumerate([*mates, moved]):
            g[i, [X, Y]] = x + (n - 1) * 1.05, y
        self.until(70.1)
        self.go(g, 1.1)
        # "threw out the test photos that looked almost the same"
        train = [i for i in self.train] + [moved]
        test = [i for i in self.test if i != moved]
        g = self.blocks(w.s.copy(), train, self.test)
        g[moved] = self.blocks(w.s.copy(), train, test)[moved]
        w.top = orig + copies
        self.until(72.05)
        self.go(focus(g, orig + copies), 0.8)
        g = w.s.copy()
        for i in copies:
            g[i, Y] -= 3.2
            g[i, O] = 0
            g[i, [W, H]] = U
        self.until(73.9)
        self.go(g, 1.1, order=np.isin(np.arange(267), copies[1:]) * 1.0, spread=0.25)
        test = [i for i in test if i not in copies]
        g = self.blocks(w.s.copy(), train, test)
        self.until(75.5)
        self.go(g, 0.9)
        # "dropped from 13% to 0.3"
        self.until(77.0)
        self.sweep(train + test, 2.4)  # the check runs again over both sides
        small = B(r"0.3\%", L, FOOT_Y, FOOT, DEEP, LEFT)
        self.until(79.7)
        self.morph([(num, small)], t=0.9)
        self.until(81.68)
