"""Scene 9: the two-dollar test. Six models, one rule, SigLIP2 wins; then most of the chain is deleted."""
from scene8 import *

ENC = json.loads((ROOT / "experiments/results/encoder_test.json").read_text("utf8"))["models"]
MODELS = (("CLIP", "clip-b16"), ("DINOv2", "dinov2-base"), ("Marqo", "marqo-ecom-b"), ("SigLIP2", "siglip2-b16-256"),
          ("SigLIP2, 384 px", "siglip2-b16-384"), ("SigLIP2, bigger", "siglip2-so400m-384"))
SCORE = [ENC[k]["cv"]["without_ld/mean3"]["top1"] for _, k in MODELS]  # same 294 photos, only a layer trained on top
WHOLE, CROPPED = ({i: ENC[MODELS[i][1]]["cv"][f"without_ld/{v}"]["top1"] for i in (0, 3)} for v in ("full", "dial"))
SECONDS = {i: ENC[MODELS[i][1]]["cpu"]["onnx_ms_3"] / 1000 for i in (3, 5)}
WIN, SLOW = 3, 5
# the chart: name, bar from 0 to 100%, time
BAR_X, BAR_W, BAR_H, ROW_TOP, ROW_STEP, N_PH = -2.75, 7.2, 0.56, 1.8, 0.83, 12
TIME_X, NOTE = 5.3, -3.55
PALE = "#A3B3AA"
PHOTOS = (0, 7, 18, 26, 33, 41, 55, 62, 74, 85, 96, 104)
# the crop: photo left, two bars right
SIDE_P, PHOTO_AT = 4.4, np.array([L + 2.2, -0.35, 0])
CROP_X, CROP_W, CROP_Y, GAIN_X = -1.15, 5.3, (0.62, -1.88), 4.6
WHOLE_VIEW, DIAL_VIEW = np.array([615, 640, 612, 0.0]), np.array([*DIAL8, 178, UP8], float)
# the last picture: a short chain left, what changed on the right
END, END_PITCH, END_Y, FACT_X, FACT_Y = 2.1, 2.85, 0.25, 2.5, (0.87, -0.7, -2.27)
FACT = 64
END_AT = json.loads((VOICE / "timing/lengths.json").read_text())[9]


def row_y(i):
    return ROW_TOP - i * ROW_STEP


def pct(v, d=0):
    return f"{100 * v:.{d}f}" + r"\%"


class Scene9(Scene8):
    n = 9

    def construct(self):
        self.last_picture()
        self.stop_guessing()
        self.six_models()
        self.same_photos()
        self.rule()
        self.two_dollars()
        self.winner()
        self.points()
        self.bigger()
        self.best_part()
        self.worth_eleven()
        self.worth_one()
        self.messy()
        self.weaker()
        self.delete()
        self.one_network()
        self.cpu()
        self.six_seconds()

    # ---- the last picture of scene 8
    def last_picture(self):
        small = [load(A / DATA6["tiles"][k], 160) for k in PHOTOS]
        self.big = look8(0, 612, (615, 640), 896)
        cells = [self.big[56 * r:56 * r + 56, 56 * c:56 * c + 56] for r in range(16) for c in range(16)]
        w = self.w = Stage(small * 6 + cells, [flat(PALE)] * (6 * N_PH) + [None] * 256)
        self.row = [np.arange(N_PH) + N_PH * i for i in range(6)]
        self.patches = np.arange(256) + 6 * N_PH
        w.s[:, O] = 0
        self.rects, self.links, self.thumbs, self.icons, self.names, self.tools = self.diagram()
        self.title = B("So I had to drop it", L, HEAD, TITLE, DEEP, LEFT)
        self.num, self.lab = B(r"72\%", L, FOOT, BIG, DEEP, LEFT), B("of 357 real photos", L + 3.3, FOOT, NAME, MUTED, LEFT)
        self.add(w.draw(), self.rest_of_chain, self.title, self.num, self.lab)

    # ---- "that was when I stopped guessing": the six boxes of the chain become six lanes
    def stop_guessing(self):
        self.until(1.35)
        self.retitle("Stop guessing", t=0.8)
        self.until(3.1)
        self.play(FadeOut(self.num, self.lab, self.links, self.names, self.tools), LaggedStart(*[FadeOut(m, scale=0.6) for m in (*self.thumbs, *self.icons)], lag_ratio=0.08), run_time=0.6)
        self.tracks = VGroup(*[Rectangle(width=BAR_W, height=BAR_H, color=RULE, stroke_width=2).move_to([BAR_X + BAR_W / 2, row_y(i), 0]) for i in range(6)])
        self.retitle("A proper test", LaggedStart(*[ReplacementTransform(r, t, rate_func=SOFT) for r, t in zip(self.rects, self.tracks)], lag_ratio=0.09, run_time=1.5), t=1.0)

    def six_models(self):
        self.name = VGroup(*[B(s, L, row_y(i) - 0.13, 40, INK, LEFT) for i, (s, _) in enumerate(MODELS)])
        self.until(6.45)
        self.retitle("Six image models", LaggedStart(*[FadeIn(m, shift=RIGHT * 0.2) for m in self.name], lag_ratio=0.22, run_time=1.15), t=0.8)

    # ---- "the same photos": one strip, copied down into every lane
    def same_photos(self):
        w, u = self.w, BAR_W / N_PH
        for ids in self.row:
            for n, i in enumerate(ids):
                box_(w.s, i, BAR_X + (n + 0.5) * u + 5.6, row_y(0), u * 0.96, BAR_H * 0.96, 0)
        g = w.s.copy()
        g[self.row[0], X] -= 5.6
        g[self.row[0], O] = 1
        wait = np.zeros(len(g))
        wait[self.row[0]] = np.linspace(0, 1, N_PH)
        self.play(w.to(g, 0.6, wait, 0.4))
        for ids in self.row[1:]:
            w.s[ids] = w.s[self.row[0]]
        w.top = [int(i) for ids in self.row[::-1] for i in ids]
        g = w.s.copy()
        for k, ids in enumerate(self.row):
            g[ids, Y] = row_y(k)
        self.until(8.2)
        self.note = B("the same 294 real photos for all of them", L, NOTE, BODY, MUTED, LEFT)
        self.retitle("Six models, same photos", w.to(g, 1.0), Succession(Wait(0.5), FadeIn(self.note, run_time=0.4)), t=0.9)
        w.top = []

    def score_row(self, g, k, v):
        """The photos of a lane press together into one bar."""
        u = BAR_W * v / N_PH
        for n, i in enumerate(self.row[k]):
            box_(g, i, BAR_X + (n + 0.5) * u, row_y(k), u * 1.02, BAR_H)
            g[i, MIX] = 1

    def solid(self, k, v, x0=BAR_X, full=BAR_W, y=None):
        """From here on the first photo of the lane is the whole bar."""
        s = self.w.s
        s[self.row[k], O] = 0
        box_(s, self.row[k][0], x0 + full * v / 2, row_y(k) if y is None else y, full * v, BAR_H)
        self.w.draw()

    def value(self, k, color=INK):
        return B(pct(SCORE[k]), BAR_X + BAR_W * SCORE[k] + 0.15, row_y(k) - 0.13, 40, color, LEFT)

    # ---- "it has to beat CLIP by at least 5 points"
    def rule(self):
        w = self.w
        self.until(9.75)
        self.retitle("One rule", t=0.7)
        g = w.s.copy()
        self.score_row(g, 0, SCORE[0])
        self.until(11.2)
        self.vals = {0: self.value(0)}
        self.play(w.to(g, 0.9), self.tracks[0].animate(run_time=0.6).set_stroke(opacity=0), Succession(Wait(0.55), FadeIn(self.vals[0], run_time=0.35)))
        self.solid(0, SCORE[0])
        x0, x1 = BAR_X + BAR_W * SCORE[0], BAR_X + BAR_W * (SCORE[0] + 0.05)
        top, low = row_y(0) - BAR_H / 2, row_y(5) - BAR_H / 2 - 0.36
        self.base = Line([x0, top, 0], [x0, low, 0], color=GILT_INK, stroke_width=3)
        self.goal = Line([x0, top - 0.14, 0], [x0, low, 0], color=GILT_INK, stroke_width=5)
        self.until(12.75)
        self.play(Create(self.base), run_time=0.7, rate_func=SOFT)
        self.until(13.7)
        rule = B("at least 5 points better, or I don't switch", L, NOTE, BODY, GILT_INK, LEFT)
        self.add(self.goal)
        self.plus = B("+5", x1 + 0.12, low, BODY, GILT_INK, LEFT)
        self.morph([(self.note, rule)], self.goal.animate.shift(RIGHT * (x1 - x0)), Succession(Wait(0.45), FadeIn(self.plus, run_time=0.3)), t=0.8)
        self.note = rule

    # ---- "the entire process cost around 2 dollars": every model reads the photos
    def two_dollars(self):
        w = self.w
        ids = np.concatenate(self.row[1:])
        at_ = np.tile(np.arange(N_PH) / (N_PH - 1), 5) * 0.8 + np.repeat(np.arange(5), N_PH) * 0.05
        full = w.s[ids][:, [W, H]].copy()

        def read(m, a):
            k = np.exp(-((a * 1.5 - 0.25 - at_) / 0.1) ** 2)[:, None]
            m.s[np.ix_(ids, [W, H])] = full * (1 - 0.45 * k) if a < 1 else full
            m.draw()
        # the rule is said: the goal slides back into CLIP's line, and the line goes back up
        self.until(15.65)
        self.play(self.goal.animate.move_to([self.base.get_x(), self.goal.get_y(), 0]), FadeOut(self.plus, run_time=0.25), FadeOut(self.note, run_time=0.4), run_time=0.5, rate_func=SOFT)
        self.remove(self.goal)
        self.play(Uncreate(self.base), run_time=0.45, rate_func=SOFT)
        self.until(16.75)
        self.play(UpdateFromAlphaFunc(w, read, run_time=1.35, rate_func=linear))
        self.retitle(r"All of it: about $\$2$", t=0.75)

    # ---- "and the winner was SigLIP2"
    def winner(self):
        w = self.w
        g, wait = w.s.copy(), np.zeros(len(w.s))
        for k in range(1, 6):
            self.score_row(g, k, SCORE[k])
            wait[self.row[k]] = (k - 1) / 4
            self.vals[k] = self.value(k)
        self.until(19.2)
        self.play(w.to(g, 1.3, wait, 0.25), self.tracks[1:].animate(run_time=0.7).set_stroke(opacity=0), Succession(Wait(0.75), LaggedStart(*[FadeIn(self.vals[k]) for k in range(1, 6)], lag_ratio=0.15, run_time=0.55)))
        for k in range(1, 6):
            self.solid(k, SCORE[k])
        self.remove(self.tracks)
        self.until(20.65)
        others = [m for k in (1, 2, 4, 5) for m in (self.name[k], self.vals[k])]
        self.retitle("SigLIP2 wins", self.paint(WIN, DEEP), self.name[WIN].animate.set_color(DEEP), *[m.animate.set_opacity(0.45) for m in others], t=0.8)

    def paint(self, k, color):
        """Color one bar, from left to right."""
        w, bar, new = self.w, self.row[k][0], self.row[k][1]
        w.real[new] = flat(color)
        w.s[new] = w.s[bar]
        x0, full = w.s[bar, X] - w.s[bar, W] / 2, w.s[bar, W]

        def go(m, a):
            m.s[new, W], m.s[new, X] = full * a, x0 + full * a / 2
            m.s[new, O] = 1
            if a >= 1:
                m.real[bar] = m.real[new]
                m.s[new, O] = 0
            m.draw()
        return UpdateFromAlphaFunc(w, go)

    # ---- "it beats CLIP by 24 points"
    def points(self):
        x0, x1 = BAR_X + BAR_W * SCORE[0], BAR_X + BAR_W * SCORE[WIN]
        y = row_y(WIN)
        seg = Rectangle(width=x1 - x0, height=BAR_H, stroke_width=0).set_fill(GILT, 1).move_to([(x0 + x1) / 2, y, 0])
        start = seg.copy().stretch(0.001, 0, about_edge=LEFT)
        txt = B("+24", (x0 + x1) / 2, y - 0.13, 40, INK)
        new = B("24 points better than CLIP", L, NOTE, BODY, GILT_INK, LEFT)
        self.until(23.2)
        self.play(Create(self.base), run_time=0.45, rate_func=SOFT)
        self.play(ReplacementTransform(start, seg, rate_func=SOFT), Succession(Wait(0.35), FadeIn(new, run_time=0.4)), run_time=0.85)
        self.note = new
        self.until(24.6)
        self.play(FadeIn(txt, shift=RIGHT * 0.15), run_time=0.4)
        self.seg = VGroup(seg, txt)

    # ---- "a bigger version scored slightly better, but it needed more than 5 seconds per photo": the viewer waits those seconds
    def bigger(self):
        w = self.w
        self.until(26.9)
        self.play(self.paint(SLOW, DEEP), self.name[SLOW].animate.set_opacity(1).set_color(DEEP), self.vals[SLOW].animate.set_opacity(1), run_time=0.8)
        self.until(28.1)
        self.retitle("Slightly better", t=0.7)
        glyph = {c: B(c, 0, 0, 40, INK, LEFT) for c in "0123456789.s"}
        per = 1.05 / SECONDS[SLOW]

        def clock(k, t, color):
            g, x, y = VGroup(), TIME_X, row_y(k) - 0.13
            for c, step in zip(f"{t:.1f}s", (0.22, 0.13, 0.32, 0)):
                g.add(glyph[c].copy().set_color(color).shift([x, y, 0]))
                x += step
            return g.add(Line([TIME_X, y - 0.16, 0], [TIME_X + max(t * per, 0.01), y - 0.16, 0], color=color, stroke_width=4))
        head = B("per photo", TIME_X, row_y(2) - 0.13, 24, MUTED, LEFT)
        fast, slow = clock(WIN, 0, DEEP), clock(SLOW, 0, DEEP)
        self.until(28.82)
        self.play(FadeIn(head, fast, slow), run_time=0.25)
        T0, new = SECONDS[SLOW], B("Too slow", L, HEAD, TITLE, DEEP, LEFT)

        def run(a, b):
            n = b - a
            return [UpdateFromAlphaFunc(fast, lambda m, q: m.become(clock(WIN, min(a + q * n, SECONDS[WIN]), DEEP)), run_time=n, rate_func=linear),
                    UpdateFromAlphaFunc(slow, lambda m, q: m.become(clock(SLOW, a + q * n, WRONG if a + q * n > 5 else DEEP)), run_time=n, rate_func=linear)]
        self.play(*run(0, 3.45))
        self.morph([(self.title, new)], *run(3.45, 4.25), t=0.8)
        self.title = new
        self.play(*run(4.25, T0))
        self.clocks = VGroup(head, fast, slow)

    # ---- "but that wasn't even the best part": two bars stay
    def best_part(self):
        w = self.w
        g = w.s.copy()
        for k in (1, 2, 4, 5):
            g[self.row[k], O] = 0
        for k, y in zip((0, WIN), CROP_Y):
            box_(g, self.row[k][0], CROP_X + CROP_W * WHOLE[k] / 2, y, CROP_W * WHOLE[k], BAR_H)
        gone = [m for k in (1, 2, 4, 5) for m in (self.name[k], self.vals[k])]
        self.photo = pic(look8(0, 612, (615, 640), 896), SIDE_P).move_to(PHOTO_AT)
        self.under = B("the whole photo", L, PHOTO_AT[1] - SIDE_P / 2 - 0.5, BODY, MUTED, LEFT)
        names = [B(MODELS[k][0], CROP_X, y + 0.47, NAME, INK, LEFT) for k, y in zip((0, WIN), CROP_Y)]
        vals = [B(pct(WHOLE[k], 1), CROP_X, y - 0.72, BODY, MUTED, LEFT) for k, y in zip((0, WIN), CROP_Y)]
        self.until(35.0)
        self.play(FadeOut(*gone, self.clocks, self.seg, self.base, self.note), run_time=0.25)
        head = B("The best part", L, HEAD, TITLE, DEEP, LEFT)
        self.morph([(self.title, head), (self.name[0], names[0]), (self.name[WIN], names[1]), (self.vals[0], vals[0]), (self.vals[WIN], vals[1])],
                   w.to(g, 1.0), Succession(Wait(0.4), FadeIn(self.photo, self.under, shift=RIGHT * 0.3, run_time=0.6)), t=1.0)
        self.title = head
        self.two, self.whole = VGroup(*names), VGroup(*vals)
        # the second row waits
        self.play(self.dim_row(WIN, 0.25), names[1].animate.set_opacity(0.3), vals[1].animate.set_opacity(0.3), run_time=0.35)

    def dim_row(self, k, o):
        g = self.w.s.copy()
        g[self.row[k][0], O] = o
        return self.w.to(g, 0.35)

    def window(self, a, b):
        """The photo travels between the whole picture and the crop: closer and upright at the same time."""
        def go(m, t):
            q = a + (b - a) * t
            q[2] = a[2] * (b[2] / a[2]) ** t  # an even zoom
            if a[2] != b[2]:
                far = (q[2] - a[2]) / (b[2] - a[2])
                q[:2] = a[:2] + (b[:2] - a[:2]) * far
            m.pixel_array = rgba(look8(q[3], q[2], (float(q[0]), float(q[1])), 896))
        return UpdateFromAlphaFunc(self.photo, go)

    def gain(self, k, t_crop, t_plus, text):
        y = CROP_Y[0 if k == 0 else 1]
        x0, x1 = CROP_X + CROP_W * WHOLE[k], CROP_X + CROP_W * CROPPED[k]
        seg = Rectangle(width=x1 - x0, height=BAR_H, stroke_width=0).set_fill(GILT, 1).move_to([(x0 + x1) / 2, y, 0])
        start = seg.copy().stretch(0.001, 0, about_edge=LEFT)
        crop = B("my careful crop", L, PHOTO_AT[1] - SIDE_P / 2 - 0.5, BODY, GILT_INK, LEFT)
        val = B(pct(CROPPED[k], 1), x1, y - 0.72, BODY, GILT_INK, RIGHT)
        self.until(t_crop)
        self.morph([(self.under, crop)], self.window(WHOLE_VIEW, DIAL_VIEW), ReplacementTransform(start, seg), Succession(Wait(0.8), FadeIn(val, run_time=0.4)), t=1.3)
        self.under = crop
        plus = B(text, GAIN_X, y - 0.33, 100, GILT_INK, LEFT)
        self.until(t_plus)
        self.play(FadeIn(plus, shift=RIGHT * 0.2), run_time=0.4)
        return VGroup(seg, val, plus)

    def pull_back(self, t, *more):
        whole = B("the whole photo", L, PHOTO_AT[1] - SIDE_P / 2 - 0.5, BODY, MUTED, LEFT)
        self.morph([(self.under, whole)], self.window(DIAL_VIEW, WHOLE_VIEW), *more, t=t)
        self.under = whole

    # ---- "with CLIP, all of my careful cropping was worth 11 points"
    def worth_eleven(self):
        self.until(37.35)
        self.retitle("What is my crop worth?", t=0.8)
        self.g1 = self.gain(0, 38.55, 40.45, "+11")

    # ---- "with SigLIP2, it was worth only about 1"
    def worth_one(self):
        self.until(41.75)
        g = self.w.s.copy()
        g[self.row[WIN][0], O] = 1
        self.pull_back(0.8, self.w.to(g, 0.8), self.two[1].animate.set_opacity(1).set_color(DEEP), self.whole[1].animate.set_opacity(1))
        self.g2 = self.gain(WIN, 43.3, 44.85, "+1")

    # ---- "the model could simply look at the whole messy photo and understand it"
    def messy(self):
        w = self.w
        self.until(46.4)
        self.retitle("It can use the messy photo", t=0.8)
        self.until(47.6)
        self.pull_back(1.3)
        u = SIDE_P / 16
        at_ = np.zeros(256)
        for n, i in enumerate(self.patches):
            self.put(w.s, i, PHOTO_AT[0] + (n % 16 - 7.5) * u, PHOTO_AT[1] - (n // 16 - 7.5) * u, u)
            at_[n] = (n % 16 + n // 16) / 30
        w.draw()
        self.remove(self.photo)

        def ripple(m, a):
            k = np.exp(-((a * 1.6 - 0.3 - at_) / 0.13) ** 2)[:, None] if 0 < a < 1 else np.zeros((256, 1))
            m.s[np.ix_(self.patches, [W, H])] = u * (1.004 - 0.4 * k)
            m.draw()
        self.play(UpdateFromAlphaFunc(w, ripple, run_time=1.7, rate_func=linear))
        self.add(self.photo)
        w.s[self.patches, O] = 0
        w.draw()

    # ---- "most of my pre-processing was only there to help a weaker model"
    def weaker(self):
        w = self.w
        self.rects, self.links, self.thumbs, self.icons, self.names, self.tools = self.diagram()
        g = w.s.copy()
        g[:, O] = 0
        self.until(51.4)
        self.play(FadeOut(self.g1, self.g2, self.whole, self.two[1], self.under), w.to(g, 0.35), run_time=0.35)
        clip = self.tools[2]
        head = B("Help for a weaker model", L, HEAD, TITLE, DEEP, LEFT)
        self.morph([(self.title, head), (self.two[0], clip)],
                   self.photo.animate.scale_to_fit_height(CELL * 0.97).move_to(self.rects[0]),
                   Succession(Wait(0.4), LaggedStart(*[FadeIn(Group(*m), shift=LEFT * 0.2) for m in
                              ([self.rects[0], self.names[0]], [self.links[0], self.rects[1], self.thumbs[1], self.names[1], self.tools[0]], [self.links[1], self.rects[2], self.thumbs[2], self.names[2]],
                               [self.links[2], self.rects[3], self.thumbs[3], self.names[3]], [self.links[3], self.rects[4], self.icons[0], self.names[4], self.tools[1]], [self.links[4], self.rects[5], self.icons[1], self.names[5]])],
                               lag_ratio=0.12, run_time=0.9)), t=1.0)
        self.title = head
        self.remove(self.photo)
        self.add(self.thumbs[0], self.rects[0])
        # the three steps before it lead to CLIP
        y, x0, x1 = TOOL_Y8 - 0.62, BOX_X[1] - CELL / 2, BOX_X[3] + CELL / 2
        self.brace = VMobject(color=GILT, stroke_width=5).set_points_as_corners([[x0, y + 0.22, 0], [x0, y, 0], [x1, y, 0], [clip.get_center()[0], y, 0], [clip.get_center()[0], TOOL_Y8 - 0.2, 0]])
        self.help = B("three steps, only there to help CLIP", x0, y - 0.62, NAME, GILT_INK, LEFT)
        self.until(54.5)
        self.play(Create(self.brace, run_time=1.2, rate_func=SOFT), Succession(Wait(0.3), FadeIn(self.help, run_time=0.5)), *[self.rects[i].animate(run_time=0.5).set_stroke(GILT, 5) for i in (1, 2, 3)])

    # ---- "so I decided to delete them all": each box closes and the rest moves up
    def delete(self):
        cells = [Group(self.rects[i], self.thumbs[i] if i < 4 else self.icons[i - 4], self.names[i], *([self.tools[{1: 0, 4: 1, 5: 2}[i]]] if i in (1, 4, 5) else [])) for i in range(6)]
        links = list(self.links)
        out = (1, 2, 3, 4)
        self.until(58.45)
        self.retitle("Delete them all", Uncreate(self.brace), FadeOut(self.help, run_time=0.4), *[self.rects[i].animate.set_stroke(DEEP, 2.5) for i in (1, 2, 3)], t=0.85)
        head = B("deleted", L, FOOT, BODY, MUTED, LEFT)
        self.gone = VGroup(head)
        for i, t, word in zip(out, (60.15, 61.05, 62.0, 63.0), ("detector", "rotation", "crop", "old classifier")):
            x = BOX_X[1] - CELL / 2  # where the left edge of the closing box always is
            box, face, words = cells[i][0], cells[i][1], cells[i][2:]
            self.until(t)
            down = B(word, BOX_X[i] - CELL / 2, FOOT, NAME, INK, LEFT)
            strike = Line(down.get_left() + LEFT * 0.08, down.get_right() + RIGHT * 0.08, color=WRONG, stroke_width=4).set_y(FOOT + 0.13)
            self.play(FadeOut(words[1:], run_time=0.2), box.animate(run_time=0.2).set_stroke(WRONG, 5), *([FadeIn(head, run_time=0.2)] if i == 1 else []))
            link = links[i]
            tail = [Group(cells[j], *([links[j]] if j < 5 else [])) for j in range(i + 1, 6)]
            face_goal = face.copy().stretch(0.002, 0).move_to([x, CY, 0])
            cross_over = i == 4  # its way down would run through the label of CLIP
            if cross_over:
                self.play(FadeOut(words[0]), run_time=0.15)
            self.morph([] if cross_over else [(words[0], down)], *([FadeIn(down, shift=DOWN * 0.15, run_time=0.3)] if cross_over else []), Succession(Wait(0.32), Create(strike, run_time=0.26)), box.animate.stretch(0.002, 0, about_edge=LEFT), Transform(face, face_goal), link.animate.stretch(0.002, 0).move_to([x, CY, 0]), *[m.animate.shift(LEFT * PITCH) for m in tail], t=0.58)
            self.gone.add(down, strike)
            self.remove(box, face, link)
        self.first, self.last, self.link = cells[0], cells[5], links[0]

    def layers(self, t, size=END):
        g = VGroup()
        for i in range(9):
            h = size * (0.42 + 0.13 * np.sin(1.3 * i + 0.4) + 0.12 * np.sin(4.2 * t + 0.9 * i))
            x = L + END / 2 + END_PITCH + (i - 4) * size * 0.085
            g.add(Line([x, END_Y - h / 2, 0], [x, END_Y + h / 2, 0], stroke_width=6, color=DEEP))
        return g

    # ---- "three networks now becomes one"
    def one_network(self):
        x = [L + END / 2 + END_PITCH * i for i in range(3)]
        low, tool = END_Y - END / 2 - 0.55, END_Y - END / 2 - 1.12
        name = [B(s, q - END / 2, low, NAME, INK, LEFT) for s, q in zip(("photo", "model", "answer"), x)]
        sig = B("SigLIP2", x[1] - END / 2, tool, BODY, DEEP, LEFT)
        k = END / CELL
        frame = Rectangle(width=END, height=END, color=DEEP, stroke_width=2.5).move_to([x[1], END_Y, 0])
        seed = frame.copy().scale(0.02).move_to([(BOX_X[0] + BOX_X[1]) / 2, CY, 0])
        wires = VGroup(*[Line([x[i] + END / 2, END_Y, 0], [x[i + 1] - END / 2, END_Y, 0], color=DEEP, stroke_width=2.5) for i in (0, 1)])
        half = VGroup(self.link.copy(), self.link.copy())
        self.remove(self.link)
        self.fact = [B("3 networks", FACT_X, FACT_Y[0], FACT, DEEP, LEFT)]
        bars = self.bars = self.layers(0)
        self.until(64.0)
        self.morph([(self.first[2], name[0]), (self.last[2], name[2]), (self.last[3], sig)],
                   self.first[:2].animate.scale(k).move_to([x[0], END_Y, 0]), self.last[0].animate.scale(k).move_to([x[2], END_Y, 0]), self.last[1].animate.scale(k).move_to([x[2], END_Y, 0]),
                   FadeOut(self.gone, run_time=0.35), ReplacementTransform(half, wires), ReplacementTransform(seed, frame), Succession(Wait(0.35), FadeIn(self.fact[0], name[1], run_time=0.5)), t=0.95)
        self.play(FadeIn(bars), run_time=0.3)
        self.swap_fact(0, 65.6, "1 network", "instead of 3", title="One model")

    def swap_fact(self, i, t, new, note, title=None):
        new = B(new, FACT_X, FACT_Y[i], FACT, DEEP, LEFT)
        note = B(note, FACT_X, FACT_Y[i] - 0.52, 30, MUTED, LEFT)
        self.until(t)
        texts = [(self.fact[i], new)]
        if title:
            head = B(title, L, HEAD, TITLE, DEEP, LEFT)
            texts.append((self.title, head))
            self.title = head
        self.morph(texts, Succession(Wait(0.45), FadeIn(note, run_time=0.35)), self.think(0.8), t=0.8)
        self.fact[i] = new

    def think(self, t):
        """The model box keeps working."""
        t0 = self.renderer.time
        return UpdateFromAlphaFunc(self.bars, lambda m, a: m.become(self.layers(t0 - 64 + a * t)), run_time=t, rate_func=linear)

    def busy(self, end):
        t = end - self.renderer.time
        if t > 0.05:
            self.play(self.think(t))

    # ---- "and the GPU becomes a normal CPU"
    def cpu(self):
        self.busy(67.55)
        self.fact.append(B("a GPU", FACT_X, FACT_Y[1], FACT, DEEP, LEFT))
        self.play(FadeIn(self.fact[1], shift=RIGHT * 0.15), self.think(0.4), run_time=0.4)
        self.busy(68.85)
        self.swap_fact(1, 68.85, "a CPU", "instead of a GPU")

    # ---- "40 seconds of waiting eventually becomes 6 seconds": the line is as long as the wait
    def six_seconds(self):
        self.busy(70.6)
        y, per = FACT_Y[2], 3.85 / 40
        glyph = {c: B(c, 0, 0, FACT, DEEP, LEFT) for c in "0123456789"}
        word = B("seconds", 0, 0, FACT, DEEP, LEFT)

        def wait_(v):
            s = str(int(round(v)))
            g = VGroup(*[glyph[c].copy().shift([FACT_X + 0.34 * n, y, 0]) for n, c in enumerate(s)])
            g.add(word.copy().shift([FACT_X + 0.34 * len(s) + 0.2, y, 0]))
            return g.add(Line([FACT_X, y - 0.24, 0], [FACT_X + v * per, y - 0.24, 0], color=GILT, stroke_width=6))
        m = wait_(40)
        self.play(FadeIn(m, shift=RIGHT * 0.15), self.think(0.4), run_time=0.4)
        self.busy(71.9)
        track = Line([FACT_X, y - 0.24, 0], [FACT_X + 40 * per, y - 0.24, 0], color=RULE, stroke_width=6)
        note = B("to wake up, instead of 40", FACT_X, y - 0.72, 30, MUTED, LEFT)
        self.add(track, m)
        self.play(UpdateFromAlphaFunc(m, lambda q, a: q.become(wait_(40 - 34 * SOFT(a))), run_time=1.6, rate_func=linear), self.think(1.6), Succession(Wait(1.1), FadeIn(note, run_time=0.4)))
        self.busy(END_AT)
