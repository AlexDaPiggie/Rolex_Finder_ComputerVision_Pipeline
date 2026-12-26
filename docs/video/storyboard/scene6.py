"""Scene 6: cleaning the data. Labels, balance, photos ruined on purpose, the upside-down bug, and 38% becomes 54%."""
from scene3 import NAME, TITLE
from scene5 import *

DATA6 = json.loads((A / "scene6.json").read_text("utf8"))
SHOWN = {"datejust": "Datejust", "president": "Day-Date", "submariner": "Submariner", "daytona": "Daytona", "milgauss": "Milgauss",
         "explorer": "Explorer", "gmt_master": "GMT-Master", "sea_dweller": "Sea-Dweller", "airking": "Air-King", "oyster_perpetual": "Oyster Perpetual"}
HEAD = 2.75  # baseline of the title, the same place all scene long
COL_W, COL_GAP, BASE = 2.1, 0.55, -2.15  # five family blocks, 12.7 wide
GRID = {"datejust": 6, "president": 4, "submariner": 3, "daytona": 2, "milgauss": 1}  # photos per row once every block has the same size
HERO_U = 4.25  # the clean photo and its ruined copy side by side
CLEAN_AT, HERO_AT = np.array([L + HERO_U / 2, -0.1]), np.array([L + HERO_U * 1.5 + 0.35, -0.1])
FLIP_AT, NOTE_X = np.array([L + 2.6, -0.55]), L + 2 * HERO_U + 0.75
WORD_X, WORD_Y = -0.45, 1.33
EXTRA = (0, 1, 2, 3, 4, 5, 6, 8, 9, 13, 14, 19, 21, 23, 24, 26, 29, 33, 72)
RIGHT_1, RIGHT_2 = 51, 72  # of 133: 38.3% and 54.1%
PERCH = -0.1  # the line the watches stand on, or hang from

# half a bat, upright: corners, and how far the line to the next corner bends
BAT_OPEN = ([(0, .36), (.06, .36), (.17, .6), (.21, .3), (.17, .16), (.72, .58), (1.85, .1), (1.28, -.22), (.76, -.36), (.3, -.42), (0, -.78)], (0, .02, -.04, -.05, .1, -.14, .2, .17, .14, -.08))
BAT_SHUT = ([(0, .36), (.06, .36), (.17, .6), (.21, .3), (.23, .16), (.31, .04), (.36, -.16), (.35, -.38), (.29, -.6), (.18, -.77), (0, -.86)], (0, .02, -.04, .03, .0, .02, .01, .01, .01, .02))


def half_bat(corners, bends):
    out = []
    for p, q, b in zip(corners, corners[1:], bends):
        p, q, t = np.array(p), np.array(q), np.linspace(0, 1, 14)[:-1, None]
        side = np.array([q[1] - p[1], p[0] - q[0]]) / max(np.linalg.norm(q - p), 1e-6)
        out.append(p + (q - p) * t + side * b * 4 * t * (1 - t))
    return np.vstack([*out, corners[-1]])


def shop_photo(s):
    p = A / f"s6/{s}.jpg"
    return Image.open(p if p.exists() else A / f"s5/{s}.jpg").convert("RGB")


def watch(s, h, n=640):
    m = ImageMobject(cutout(np.asarray(shop_photo(s).resize((n, n), Image.LANCZOS))))
    m.height = h
    return m


class Ruin:
    """The training photo with some blur, some glare and a new background, in the way real_aug.py does it."""

    def __init__(self, rgb):
        self.rgb = rgb.astype(np.float32)
        n = self.n = rgb.shape[0]
        mask = 1 - cutout(rgb)[..., 3].astype(np.float32) / 255
        self.soft = cv2.GaussianBlur(mask, (0, 0), 1.6)[..., None]
        self.shade = 1 - 0.35 * np.roll(cv2.GaussianBlur(1 - mask, (0, 0), 20), (18, 10), (0, 1))[..., None] * self.soft
        self.bg = {k: np.asarray(Image.open(A / f"s6/bg_{k}.jpg").convert("RGB").resize((n, n)), np.float32) for k in ("wood", "skin", "cloth", "dark")}
        self.yy, self.xx = np.mgrid[0:1:n * 1j, 0:1:n * 1j].astype(np.float32)

    def on(self, k):
        return self.rgb if k is None else self.rgb * (1 - self.soft) + self.bg[k] * self.shade * self.soft

    def __call__(self, blur=0.0, glare=0.0, old=None, new=None, wipe=1.0):
        a = self.on(new)
        if wipe < 1:
            k = np.clip((wipe * 1.12 - 0.06 - self.xx) / 0.04 + 0.5, 0, 1)[..., None]
            a = a * k + self.on(old) * (1 - k)
        if glare > 0:  # the light slides in from the corner
            glow = np.exp(-((self.xx - 0.1 - 0.26 * glare) ** 2 + (self.yy - 0.02 - 0.28 * glare) ** 2) / (2 * 0.17 ** 2))[..., None]
            a = a + (255 - a) * glow * 0.75 * glare
        if blur > 0.05:
            a = cv2.GaussianBlur(a, (0, 0), blur * self.n / 224)
        return a.clip(0, 255).astype(np.uint8)


class Scene6(Scene5):
    n = 6

    def construct(self):
        self.last_picture()
        self.the_data()
        self.labels()
        self.families()
        self.ruin()
        self.phone()
        self.my_code()
        self.bat()
        self.score()

    def retitle(self, s, *more, color=DEEP, t=0.8):
        new = B(s, L, HEAD, TITLE, color, LEFT)
        self.morph([(self.title, new)], *more, t=t)
        self.title = new

    # ---- the last picture of scene 5
    def last_picture(self):
        ids = tiles()
        self.at = {k: i for i, k in enumerate(ids)}
        self.hero = self.at[HEROES[0]]
        fam = {k: list(v) for k, v in DATA6["families"].items()}
        if HEROES[0] not in fam["submariner"]:
            fam["submariner"][7] = HEROES[0]
        extra = [s for v in fam.values() for s in v if s not in self.at]
        labels = [q[0] for q in DATA6["labels"]]
        for s in dict.fromkeys(extra + labels):
            self.at.setdefault(s, len(self.at))
        shop, real = [], []
        rare = {*fam["milgauss"], *labels}
        for s in self.at:
            n = 500 if s in rare or s == HEROES[0] else 260 if s in fam["daytona"] else 200 if s in fam["submariner"] else 140
            shop.append(cutout(np.asarray(shop_photo(s).resize((n, n), Image.LANCZOS))))
            p = A / f"s6/ruined/{s}.jpg"
            real.append(np.asarray(Image.open(p).convert("RGB")) if p.exists() else None)
        self.n_shop = len(shop)
        test = [np.asarray(Image.open(A / t).convert("RGB")) for t in DATA6["tiles"]] + [np.asarray(Image.open(A / f"s6/real_{i:03d}.jpg").convert("RGB")) for i in EXTRA]
        assert len(test) == 133
        self.w = w = Stage(shop + test, real + [None] * 133)
        self.fam = {k: [self.at[s] for s in v] for k, v in fam.items()}
        self.lab_ids = [self.at[s] for s in labels]
        rng = np.random.default_rng(11)
        train = [int(i) for i in rng.permutation(N_TRAIN)]
        test_ids = [int(i) for i in N_TRAIN + rng.permutation(N_TEST)]
        moved, copies = self.at[LISTING[0]], [self.at[p[0]] for p in PAIRS[:2]]
        self.train, self.test = train + [moved], [i for i in test_ids if i != moved and i not in copies]
        w.s[:, O] = 0
        self.blocks(w.s, self.train, self.test)
        self.heads = VGroup(B("training", TRAIN_X, HEAD_Y, NAME, DEEP, LEFT), B("test", TEST_X, HEAD_Y, NAME, DEEP, LEFT))
        self.num, self.lab = B(r"0.3\%", L, FOOT_Y, FOOT, DEEP, LEFT), B("of the test has a twin in training", L + 3.15, FOOT_Y, BODY, MUTED, LEFT)
        self.add(w.draw(), self.heads, self.num, self.lab)

    # ---- "and after that, I fixed the data"
    def the_data(self):
        w, u = self.w, 12.7 / 14
        g = w.s.copy()
        for n, i in enumerate(self.train[:98]):
            self.put(g, i, L + (n // 7 + 0.5) * u, (3 - n % 7) * u, u)
        g[self.train[98], O] = 0
        g[self.test, X] += 3.5
        g[self.test, O] = 0
        order = np.zeros(len(w.s))
        order[self.train] = np.arange(99) / 98
        self.until(0.45)
        self.go(g, 1.5, FadeOut(self.heads, self.num, self.lab, run_time=0.4), order=order, spread=0.35)
        w.s[self.test, O] = 0
        self.wall_u = u

    # ---- "correcting the labels": four photos that really had the wrong name
    def labels(self):
        w, u, pitch = self.w, 2.95, 3.25
        g = w.s.copy()
        g[:, O] = 0
        for n, i in enumerate(self.lab_ids):
            slot = self.train[7 * (3 * n + 2) + 3]
            w.s[i] = w.s[slot]
            self.put(g, i, L + u / 2 + n * pitch, -0.05, u)
        w.top = list(self.lab_ids)
        self.title = B("Fix the labels", L, HEAD, TITLE, DEEP, LEFT)
        word = lambda f, n, c: B(SHOWN[f], L + n * pitch, -0.05 - u / 2 - 0.6, 40, c, LEFT)
        old = [word(q[1], n, WRONG) for n, q in enumerate(DATA6["labels"])]
        new = [word(q[2], n, DEEP) for n, q in enumerate(DATA6["labels"])]
        self.until(2.45)
        self.go(g, 1.0, Succession(Wait(0.25), FadeIn(self.title, shift=RIGHT * 0.15, run_time=0.45)),
                Succession(Wait(0.55), FadeIn(VGroup(*old), shift=UP * 0.1, run_time=0.4)))
        self.until(4.05)
        self.morph(list(zip(old[:2], new[:2])), t=0.6)
        self.morph(list(zip(old[2:], new[2:])), t=0.6)
        self.names = VGroup(*new)

    # ---- "balanced the families": few photos grow until every family fills the same space
    def families(self):
        w, g = self.w, self.w.s.copy()
        g[:, O] = 0
        x0 = [L + n * (COL_W + COL_GAP) for n in range(5)]
        u = COL_W / 6
        for x, (f, ids) in zip(x0, self.fam.items()):
            for n, i in enumerate(ids):
                self.put(g, i, x + (n % 6 + 0.5) * u, BASE + (n // 6 + 0.5) * u, u)
                if w.s[i, O] < 0.05:  # these come up from below
                    self.put(w.s, i, x + (n % 6 + 0.5) * u, BASE + (n // 6 + 0.5) * u - 1.2, u * 0.6, 0)
        w.top = []
        count = DATA6["counts"]
        names = VGroup(*[B(SHOWN[f], x, BASE - 0.5, BODY, INK, LEFT) for f, x in zip(self.fam, x0)])
        many = [B(f"{count[f]:,} photos".replace(",", "{,}"), x, BASE - 0.98, 30, MUTED, LEFT) for f, x in zip(self.fam, x0)]
        weight = [B("counts " + (f"{v:.1f}" if 1 < v < 3 else f"{v:.0f}") + r"$\times$", x, BASE - 0.98, 30, GILT_INK, LEFT) for f, x in zip(self.fam, x0) for v in [count["datejust"] / count[f]]]
        self.until(5.4)
        self.retitle("Balance the families", self.w.to(g, 0.95, None), FadeOut(self.names, run_time=0.25), Succession(Wait(0.5), FadeIn(names, *many, run_time=0.35)), t=0.95)
        g = w.s.copy()
        order = np.zeros(len(g))
        for k, (x, (f, ids)) in enumerate(zip(x0, self.fam.items())):
            c = GRID[f]
            v = COL_W / c
            for n, i in enumerate(ids):
                self.put(g, i, x + (n % c + 0.5) * v, BASE + (n // c + 0.5) * v, v)
                order[i] = k / 4
        self.until(6.5)
        self.morph(list(zip(many, weight)), self.w.to(g, 1.35, order, 0.25), t=1.1)
        self.names = VGroup(names, *weight)

    # ---- "ruined the clean studio photos on purpose": blur, glare, random backgrounds
    def ruin(self):
        w, h, g = self.w, self.hero, self.w.s.copy()
        self.make = make = Ruin(np.asarray(shop_photo(HEROES[0])))
        w.real[h] = make()
        g[:, O] = 0
        self.put(g, h, *CLEAN_AT, HERO_U)
        g[h, MIX] = 1
        w.top = [h]
        clean = pic(make(), HERO_U).move_to([*CLEAN_AT, 0])
        self.until(8.15)
        self.retitle("Ruin the photos", self.w.to(g, 1.0), FadeOut(self.names, run_time=0.3), t=1.0)
        w.s[:, O] = 0
        w.s[h, O] = 1
        y = CLEAN_AT[1] - HERO_U / 2 - 0.45
        tags = VGroup(B("studio photo", L, y, BODY, MUTED, LEFT), B("training photo", HERO_AT[0] - HERO_U / 2, y, BODY, MUTED, LEFT))
        self.play(FadeIn(tags[0]), run_time=0.3)
        # "on purpose": a copy slides out from under the clean photo
        self.until(10.45)
        self.add(clean)
        g = w.s.copy()
        g[h, [X, Y]] = HERO_AT
        self.play(w.to(g, 1.2), Succession(Wait(0.8), FadeIn(tags[1], run_time=0.4)))
        words = VGroup(*[B(q, NOTE_X, WORD_Y - k, NAME, GILT_INK, LEFT) for q, k in (("blur", 0), ("glare", 0.8), ("random", 1.6), ("backgrounds", 2.15))])

        def treat(t, f, *more, rate=SOFT):
            def go(m, a):
                m.real[h] = make(**f(a))
                m.draw()
            self.play(UpdateFromAlphaFunc(w, go, run_time=t, rate_func=rate), *more)
        soft = 1.5
        self.until(12.95)
        treat(0.8, lambda a: {"blur": soft * a}, FadeIn(words[0], shift=RIGHT * 0.15, run_time=0.4))
        self.until(14.05)
        treat(0.9, lambda a: {"blur": soft, "glare": a}, FadeIn(words[1], shift=RIGHT * 0.15, run_time=0.4))
        self.until(15.15)
        last = None
        for n, k in enumerate(("cloth", "dark", "wood")):
            treat(0.48, lambda a: {"blur": soft, "glare": 1, "old": last, "new": k, "wipe": a}, *([FadeIn(words[2:], shift=RIGHT * 0.15)] if n == 0 else []))
            last = k
        self.words = Group(words, tags, clean)

    # ---- "like what your phone would take": the camera pulls back, the photo is one of many
    def phone(self):
        w, h, u = self.w, self.hero, 0.667
        spot = [int(i) for i in np.random.default_rng(6).permutation(264)]
        cell = 6 * 22 + 4
        j = spot.index(h)
        spot[j], spot[cell] = spot[cell], h
        home = np.array([[((n % 22) - 10.5) * u, (5.5 - n // 22) * u] for n in range(264)])
        c, k0 = home[cell], HERO_U / (u * 0.97)
        fix = (k0 * c - HERO_AT) / (k0 - 1)  # the point that stays still while the camera moves
        rest = [i for i in spot if i != h]

        def go(m, a):
            k = k0 ** (1 - a)
            m.s[spot, :2] = fix + (home - fix) * k
            m.s[spot, 2:4] = u * 0.97 * k
            m.s[spot, MIX] = 1
            m.s[rest, O] = min(1, a / 0.12)
            m.draw()
        self.until(16.75)
        self.play(FadeOut(self.words, self.title), run_time=0.25)
        self.play(UpdateFromAlphaFunc(w, go, run_time=1.95, rate_func=SOFT))
        w.top = []
        self.push(20.5, 1.03)

    # ---- "my own code was sometimes flipping the watches upside down"
    def my_code(self):
        w, g = self.w, self.w.s.copy()
        far = np.hypot(g[:, X] - FLIP_AT[0], g[:, Y] - FLIP_AT[1])
        g[:, O] = 0
        g[:, [W, H]] *= 0.5
        self.flip = Path(DATA6["side"][20][0]).stem
        m = self.big = watch(self.flip, 4.7).rotate(-PI / 2).move_to([*FLIP_AT, 0])
        self.title = B("Turn it upright", L, HEAD, TITLE, DEEP, LEFT)
        self.go(g, 1.1, Succession(Wait(0.45), FadeIn(m, scale=0.85, run_time=0.6)), Succession(Wait(0.6), FadeIn(self.title, shift=RIGHT * 0.15, run_time=0.45)), order=far[:].clip(0, 11) / 11, spread=0.4)
        w.s[:, O] = 0
        w.draw()
        mine = B("my own code", WORD_X, WORD_Y, BODY, MUTED, LEFT)
        line = B(r"\texttt{turn = 90 - angle}", WORD_X, WORD_Y - 0.62, NAME, INK, LEFT)
        self.until(22.3)
        self.play(FadeIn(mine, shift=RIGHT * 0.15, run_time=0.35), LaggedStart(*[FadeIn(q) for q in line], lag_ratio=0.1, run_time=0.8))
        o, r, t = np.array([*FLIP_AT, 0]), 2.72, ValueTracker(0)
        arc = always_redraw(lambda: Arc(r, 0, max(t.get_value(), 0.01) * DEGREES, arc_center=o, color=GILT, stroke_width=4))
        dot = always_redraw(lambda: Dot(o + r * np.array([np.cos(t.get_value() * DEGREES), np.sin(t.get_value() * DEGREES), 0]), 0.09, color=GILT_INK))
        glyph = {d: B(str(d), 0, 0, BIG, GILT_INK, LEFT) for d in range(10)}
        ring_ = B(r"$^\circ$", 0, 0, BIG, GILT_INK, LEFT)
        step = 0.76

        def number():
            s = str(int(round(t.get_value())))
            g = VGroup(*[glyph[int(q)].copy().shift([WORD_X + step * i, -2.05, 0]) for i, q in enumerate(s)])
            return g.add(ring_.copy().shift([WORD_X + step * len(s) + 0.02, -2.05, 0]))
        deg = always_redraw(number)
        self.play(FadeIn(dot, deg), run_time=0.3)
        turn = [0.0]

        def spin(q, _):
            q.rotate((t.get_value() - turn[0]) * DEGREES, about_point=o)
            turn[0] = t.get_value()
        self.add(arc)
        m.add_updater(lambda q: spin(q, 0))
        self.until(23.75)
        self.play(t.animate.set_value(270), run_time=2.0, rate_func=rate_functions.ease_in_out_sine)
        m.clear_updaters()
        for q in (arc, dot, deg):
            q.clear_updaters()
        self.retitle("Turn it upside down", color=WRONG, t=0.7)
        self.code = VGroup(mine, line, arc, dot, deg)

    # ---- "the model had been learning from the point of view of a bat"
    def bat(self):
        h, xs = 2.05, [(n - 3) * 1.8 for n in range(7)]
        line = Line([L, PERCH, 0], [-L, PERCH, 0], color=GILT_INK, stroke_width=3)
        picks = [HEROES[0], HEROES[4], HEROES[2], HEROES[1], None, HEROES[3], self.flip]
        row = [None if s is None else self.big if s == self.flip else watch(s, h).move_to([x, PERCH + h / 2, 0]) for s, x in zip(picks, xs)]
        up = [m for m in row if m is not None and m is not self.big]
        self.until(26.85)
        self.play(FadeOut(self.code, run_time=0.35), self.big.animate.scale(h / 4.7).move_to([xs[6], PERCH - h / 2, 0]), Succession(Wait(0.3), Create(line, run_time=0.8)), run_time=1.1, rate_func=SOFT)
        self.play(LaggedStart(*[FadeIn(m, shift=DOWN * 0.35) for m in up], lag_ratio=0.15), run_time=0.8)

        def swing(ms, end, size=5.0, wait=0.0):
            """Hanging things sway a little and come to rest."""
            now = [0.0]
            T0 = end - self.renderer.time

            def go(_, a):
                s = max(a * T0 - wait, 0)
                v = size * np.sin(2 * PI * s / 1.5) * np.exp(-s / 1.6) * min(1, (1 - a) * 6)
                for m, x in ms:
                    m.rotate((v - now[0]) * DEGREES, about_point=np.array([x, PERCH, 0]))
                now[0] = v
            return UpdateFromAlphaFunc(Dot(radius=0.001).set_opacity(0), go, run_time=T0, rate_func=linear)
        one, two = (row[1], xs[1]), (self.big, xs[6])
        self.until(29.55)
        self.play(Rotate(row[1], -PI, about_point=np.array([xs[1], PERCH, 0])), run_time=0.85, rate_func=rate_functions.ease_in_quad)
        # the bat: hangs with closed wings, opens them on its name
        k = 0.92

        def shape(a):
            half = half_bat(*BAT_SHUT) * (1 - a) + half_bat(*BAT_OPEN) * a
            pts = [np.array([x, y, 0]) for x, y in half] + [np.array([-x, y, 0]) for x, y in half[::-1]]
            m = VMobject(stroke_width=0).set_points_as_corners([*pts, pts[0]]).set_fill(INK, 1)
            eyes = VGroup(*[Dot([s * 0.075, 0.24, 0], 0.026, color=BG) for s in (1, -1)])
            feet = VGroup(*[Line([s * 0.09, -0.6, 0], [s * 0.11, -1.02, 0], color=INK, stroke_width=4) for s in (1, -1)])
            g = VGroup(feet, m, eyes).scale(k, about_point=ORIGIN).rotate(PI, about_point=ORIGIN)
            return g.shift([xs[4], PERCH - 1.02 * k, 0])
        b = shape(0)
        self.play(swing([one, two], 31.35))
        self.play(FadeIn(b, shift=DOWN * 0.3), run_time=0.45)
        self.until(32.35)
        self.play(UpdateFromAlphaFunc(b, lambda m, a: m.become(shape(a))), run_time=0.5, rate_func=rate_functions.ease_out_back)
        self.play(swing([one, two, (b, xs[4])], 34.05, 4))
        # "after applying these fixes": everything stands up again, the bat leaves
        self.retitle("Turn it upright", Rotate(row[1], PI, about_point=np.array([xs[1], PERCH, 0])), Rotate(self.big, -PI, about_point=np.array([xs[6], PERCH, 0])),
                     b.animate.shift(DOWN * 5 + RIGHT * 1.5), t=1.1)
        self.remove(b)
        self.row, self.perch = Group(*up, self.big), line

    # ---- "a larger set of 133 real photos, from 38% to 54%"
    def score(self):
        w, u, top = self.w, 12.7 / 19, 3.4
        ids = np.arange(self.n_shop, self.n_shop + 133)
        order = [int(i) for i in ids[np.random.default_rng(21).permutation(133)]]
        g = w.s.copy()
        delay = np.zeros(len(g))
        for n, i in enumerate(order):
            x, y = L + (n // 7 + 0.5) * u, top - (n % 7 + 0.5) * u
            self.put(w.s, i, x, y - 5.5, u * 0.96, 1)
            self.put(g, i, x, y, u * 0.96)
            delay[i] = (n // 7) / 18
        y = top - 7 * u - 0.14
        foot = -2.95
        num, lab = B("133", L, foot, BIG, DEEP, LEFT), B("real photos", L + 3.3, foot, NAME, MUTED, LEFT)
        self.until(36.35)
        self.go(g, 1.9, FadeOut(self.row, self.perch, self.title, shift=UP * 0.6, run_time=0.6), order=delay, spread=0.45)
        self.until(38.35)
        self.play(FadeIn(num, shift=UP * 0.2), Succession(Wait(0.25), FadeIn(lab, shift=RIGHT * 0.15, run_time=0.4)), run_time=0.65)
        cols = np.array([w.s[i, X] for i in ids])

        def light(k, pale=0.2, bright=1.0):
            g = w.s.copy()
            for n, i in enumerate(order):
                g[i, O] = bright if n < k else pale
            return g
        edge = lambda k: L + k / 7 * u
        bar = Line([L, y, 0], [edge(RIGHT_1), y, 0], color=DEEP, stroke_width=5)
        rest = Line([edge(RIGHT_1), y, 0], [-L, y, 0], color=RULE, stroke_width=5)
        n1, l1 = B(r"38\%", L, foot, BIG, DEEP, LEFT), B("before the fixes", L + 3.3, foot, NAME, MUTED, LEFT)
        n2, l2 = B(r"54\%", L, foot, BIG, DEEP, LEFT), B("after the fixes", L + 3.3, foot, NAME, MUTED, LEFT)
        self.until(41.5)
        self.go(light(RIGHT_1), 1.3, Create(bar, run_time=1.0), Succession(Wait(0.6), FadeIn(rest, run_time=0.5)), order=delay, spread=0.6)
        self.until(43.0)
        self.morph([(num, n1), (lab, l1)], t=0.7)
        self.until(44.35)
        d = np.zeros(len(w.s))
        for n, i in enumerate(order[RIGHT_1:RIGHT_2]):
            d[i] = n / 20
        self.morph([(n1, n2), (l1, l2)], w.to(light(RIGHT_2), 1.4, d, 0.7), bar.animate(run_time=1.4, rate_func=SOFT).put_start_and_end_on([L, y, 0], [edge(RIGHT_2), y, 0]),
                   rest.animate(run_time=1.4, rate_func=SOFT).put_start_and_end_on([edge(RIGHT_2), y, 0], [-L, y, 0]), t=0.8)
        # "but not good enough": the other 61 come back into view
        self.until(48.95)
        wrong = B("61 still wrong", 0, foot, NAME, WRONG, LEFT)
        wrong.align_to([-L, 0, 0], RIGHT)
        self.go(light(RIGHT_2, 1.0, 0.2), 1.1, rest.animate(run_time=0.8).set_color(WRONG), Succession(Wait(0.4), FadeIn(wrong, shift=LEFT * 0.15, run_time=0.45)), order=delay, spread=0.4)
        self.until(51.84)
