"""Scene 8: stuck at 72%. The chain breaks at one wrong step, and the tiny detector is fast but lets the race cars in."""
from scene3 import rgba
from scene7 import *

DATA8 = json.loads((A / "scene8.json").read_text("utf8"))
LETTER = cv2.cvtColor(cv2.imread(str(A / "s8/letter.jpg")), cv2.COLOR_BGR2RGB)
DIAL8, UP8 = (962, 576), -14  # middle of the dial in the photo, and the turn that makes it upright
CY, FOOT = 0.95, -2.6  # the chain, and the baseline of the score under it
# two panels of the same size: the slow detector left, the tiny one right
PAN_W, PAN_H, PAN_TOP = 5.4, 4.5, 2.15
PAN_L, PAN_R = L, -L - PAN_W
FAST_COLS, FAST_ROWS = 18, 15  # 270: 7271 ms against 26.7 ms on the same CPU
CAR_W, CAR_H, CARS_TOP = 12.7 / 7, 1.1, 2.15
GATE = -0.85
HERO_CAR = 9
DAYTONAS = ("032", "046", "053", "034", "042", "037", "055", "035", "041", "039")
NAME_Y, TOOL_Y8 = CY - CELL / 2 - 0.57, CY - CELL / 2 - 1.13


def look8(turn, half, c=DIAL8, n=520):
    M = cv2.getRotationMatrix2D(c, -turn, n / 2 / half)
    M[:, 2] += n / 2 - np.array(c)
    return cv2.warpAffine(LETTER, M, (n, n), flags=cv2.INTER_AREA if half > n else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def box_(g, i, x, y, w, h, o=1.0):
    g[i, [X, Y, W, H, O]] = x, y, w, h, o


class Scene8(Scene7):
    n = 8

    def construct(self):
        self.last_picture()
        self.stuck()
        self.the_chain()
        self.wrong_family()
        self.back()
        self.bad_crop()
        self.easy_fix()
        self.race()
        self.proud()
        self.no_watch()
        self.cars()
        self.search()
        self.two_gates()
        self.wrong_job()
        self.drop()

    # ---- the last picture of scene 7, and every photo of this scene
    def last_picture(self):
        squares = [flat(RULE)] * 357
        variants = []
        for f, names in DATA8["variants"].items():
            for v in names:
                a = load(A / f"s8/{v}.jpg", 260)
                variants.append(a if v == "sea_dweller_double_red" else cutout(a))
        small = [load(A / t, 60) for t in DATA6["tiles"]] + [load(A / f"s6/real_{i:03d}.jpg", 60) for i in EXTRA]
        order = np.concatenate([np.random.default_rng(k).permutation(133) for k in (4, 5, 6)])[:270]
        tiny = [small[i] for i in order]
        cars = [np.asarray(Image.open(A / f"s8/car_{i:02d}.jpg")) for i in range(35)]
        cars_s = [np.asarray(Image.fromarray(c).resize((330, 200), Image.LANCZOS)) for c in cars]
        cars_s[HERO_CAR] = cars[HERO_CAR]
        dayt = [load(A / f"tiles/{k}.jpg", 240) for k in DAYTONAS]
        parts = [squares, variants, tiny, cars_s, cars_s, dayt]
        at_, spans = 0, []
        for p in parts:
            spans.append(np.arange(at_, at_ + len(p)))
            at_ += len(p)
        self.sq, var, self.tiny, self.cars_l, self.cars_r, self.dayt = spans
        self.subs, self.seas = var[:8], var[8:]
        green = flat(DEEP)
        w = self.w = Stage([a for p in parts for a in p], [green] * 357 + [None] * (at_ - 357))
        w.s[:, O] = 0
        u = self.u = SMALL_U
        for n, i in enumerate(self.sq):
            self.put(w.s, i, L + (n // 7 + 0.5) * u, 1.35 - (n % 7 + 0.5) * u, u * 0.9)
            w.s[i, MIX] = 1.0 if n < RIGHT_357 else 0.0
        self.title = B("A bigger, harder test", L, HEAD, TITLE, DEEP, LEFT)
        self.num, self.lab = B(r"72\%", L, FOOT, BIG, DEEP, LEFT), B("of 357 real photos", L + 3.3, FOOT, NAME, MUTED, LEFT)
        self.add(w.draw(), self.title, self.num, self.lab)

    # ---- "and there it got stuck": the green pushes against the grey twice and falls back
    def stuck(self):
        w = self.w
        n = np.arange(357)
        self.until(0.35)

        def go(m, a):
            t = a * 1.95
            reach = 60 * np.sin(PI * np.clip(t / 0.85, 0, 1)) ** 2 + 35 * np.sin(PI * np.clip((t - 0.9) / 0.75, 0, 1)) ** 2
            m.s[self.sq, MIX] = np.clip((RIGHT_357 + reach - n) / 5, 0, 1) if reach > 0.3 else (n < RIGHT_357)
            m.draw()
        self.retitle(r"Stuck at 72\%", UpdateFromAlphaFunc(w, go, run_time=1.95, rate_func=linear), t=0.9)

    # ---- the diagram as it is now: my network is gone, CLIP and my small layer name the family
    def diagram(self):
        size = CELL
        rects = VGroup(*[Rectangle(width=size, height=size, color=DEEP, stroke_width=2.5).move_to([x, CY, 0]) for x in BOX_X])
        links = VGroup(*[Line([BOX_X[i] + size / 2, CY, 0], [BOX_X[i + 1] - size / 2, CY, 0], color=DEEP, stroke_width=2.5) for i in range(5)])
        shots = (look8(0, 612, (615, 640)), look8(0, 265), look8(UP8, 265), look8(UP8, 178))
        thumbs = Group(*[pic(a, size * 0.97).move_to([x, CY, 0]) for a, x in zip(shots, BOX_X)])
        k = size / 0.76 * 0.92
        rows = lambda ws, gap, sw: VGroup(*[Line([0, -gap * i * k, 0], [v * k, -gap * i * k, 0], color=c, stroke_width=sw) for i, (v, c) in enumerate(ws)])
        fam = rows(((0.1, RULE), (0.1, RULE), (0.5, GILT), (0.1, RULE), (0.1, RULE)), 0.13, 5).move_to([BOX_X[4], CY, 0])
        var = rows(((0.46, RULE), (0.5, DEEP), (0.4, RULE)), 0.15, 4).move_to([BOX_X[5], CY, 0])
        names = VGroup(*[B(s, x - size / 2, NAME_Y, 44, INK, LEFT) for s, x in zip(("photo", "find", "rotate", "crop", "family", "variant"), BOX_X)])
        tools = VGroup(B("Grounding DINO", BOX_X[1] - size / 2, TOOL_Y8, 30, DEEP, LEFT), B("my layer", BOX_X[4] - size / 2, TOOL_Y8, 30, GILT_INK, LEFT), B("CLIP", BOX_X[5] - size / 2, TOOL_Y8, 30, DEEP, LEFT))
        return rects, links, thumbs, VGroup(fam, var), names, tools

    # ---- "because the problem now was the chain itself"
    def the_chain(self):
        w = self.w
        self.rects, self.links, self.thumbs, self.icons, self.names, self.tools = self.diagram()
        g, wait = w.s.copy(), np.zeros(len(w.s))
        for n, i in enumerate(self.sq):  # each sixth of the block becomes one step
            k = min(n // 60, 5)
            c, r = (n - 60 * k) % 8, (n - 60 * k) // 8
            self.put(g, i, BOX_X[k] + (c - 3.5) * CELL / 8, CY - (r - 3.5) * CELL / 8, CELL / 8 * 0.9)
            wait[i] = k / 5
        self.until(2.5)
        self.retitle("The chain itself", w.to(g, 1.15, wait, 0.35), t=0.9)
        g = w.s.copy()
        g[self.sq, O] = 0
        cells = [VGroup(r) for r in self.rects]
        self.play(w.to(g, 0.6), *[FadeIn(m, run_time=0.45) for m in (*cells, *self.thumbs, *self.icons)], LaggedStart(*[Create(q) for q in self.links], lag_ratio=0.15, run_time=0.7), FadeIn(self.names, run_time=0.5))
        self.play(LaggedStart(*[FadeIn(t, shift=DOWN * 0.1) for t in self.tools], lag_ratio=0.2), run_time=0.45)

    @property
    def rest_of_chain(self):
        return Group(self.rects, self.links, self.thumbs, self.icons, self.names, self.tools)

    # ---- "if the family guess was wrong, the correct variant was never even considered"
    def wrong_family(self):
        w = self.w
        side, py = 3.3, -0.75
        self.shot = pic(look8(UP8, 178), side).move_to([L + side / 2, py, 0])
        x0, u = -0.95, 7.3 / 8
        ys = (0.62, -2.05)
        for ids in (self.subs, self.seas):
            for n, i in enumerate(ids):
                self.put(w.s, i, BOX_X[5] + (n % 3 - 1) * 0.3, CY + (n // 3 - 1) * 0.3, 0.25, 0)
        g = w.s.copy()
        for ids, y in zip((self.subs, self.seas), ys):
            for n, i in enumerate(ids):
                self.put(g, i, x0 + (n + 0.5) * u, y, u * 0.96)
        start = np.array([L + side, py, 0])
        fork = -1.95
        wires = VGroup(*[VMobject(color=DEEP, stroke_width=2.5).set_points_as_corners([start, [fork, py, 0], [fork, y, 0], [x0 - 0.12, y, 0]]) for y in ys])
        rows = VGroup(*[B(s, x0, y + 0.68, NAME, DEEP, LEFT) for s, y in zip(("Submariner", "Sea-Dweller"), ys)])
        self.until(5.2)
        thumb = self.thumbs[3]
        self.saved = self.rest_of_chain.copy()
        others = Group(*[m for m in (*self.rects, *self.links, *self.thumbs[:3], *self.icons, *self.names, *self.tools)])
        self.retitle("A wrong family guess", FadeOut(others, self.num, self.lab, run_time=0.35), Transform(thumb, self.shot), w.to(g, 1.1, np.ones(len(g)), 0.25),
                     Succession(Wait(0.7), AnimationGroup(FadeIn(rows, run_time=0.4), Create(wires, run_time=0.5))), t=0.95)
        self.shot = thumb
        # the guess takes the wrong road
        red = wires[0].copy().set_stroke(WRONG, 6)
        self.until(6.7)
        g = w.s.copy()
        g[self.seas, O] = 0.16
        self.play(Create(red, run_time=0.6), w.to(g, 0.8, np.ones(len(g)), 0.45), Succession(Wait(0.35), AnimationGroup(rows[0].animate(run_time=0.35).set_color(WRONG), rows[1].animate(run_time=0.35).set_opacity(0.3), wires[1].animate(run_time=0.35).set_stroke(opacity=0.2))))
        # it searches there, one variant after the other
        self.until(7.75)

        def scan(m, a):
            p = a * 9.5 - 0.75
            for n, i in enumerate(self.subs):
                k = float(np.exp(-((n - p) / 0.75) ** 2))
                m.s[i, O] = 0.5 + 0.5 * k if 0 < a < 1 else 1.0
                m.s[i, [W, H]] = u * (0.96 + 0.14 * k)
            m.draw()
        self.play(UpdateFromAlphaFunc(w, scan, run_time=1.35, rate_func=linear))
        # the right one waits in the other row
        g = w.s.copy()
        right = int(self.seas[0])
        w.top = [right]
        self.put(g, right, x0 + 0.62, ys[1] - 0.17, 1.24)
        for n, i in enumerate(self.seas[1:]):
            g[i, X] += 0.42
        g[self.subs, O] = 0.45
        never = B("the right one, never considered", x0, ys[1] - 1.4, BODY, WRONG, LEFT)
        self.until(9.25)
        self.play(w.to(g, 0.6), FadeIn(never, shift=RIGHT * 0.15, run_time=0.45))
        self.row_stuff = VGroup(rows, wires, red, never)

    # ---- back to the chain
    def back(self):
        w = self.w
        g = w.s.copy()
        for n, i in enumerate((*self.subs, *self.seas)):
            self.put(g, i, BOX_X[5] + (n % 3 - 1) * 0.3, CY + (n // 3 - 2) * 0.25, 0.2, 0)
        self.rects, self.links, self.thumbs, self.icons, self.names, self.tools = self.saved
        self.until(11.55)
        self.retitle("A bad crop", FadeOut(self.row_stuff, run_time=0.3), w.to(g, 0.8), Transform(self.shot, self.thumbs[3].copy()),
                     Succession(Wait(0.45), FadeIn(self.rects, self.links, *self.thumbs[:3], self.icons, self.names, self.tools, self.num, self.lab, run_time=0.45)), t=0.9)
        self.remove(self.shot)
        self.add(self.thumbs[3])
        w.top = []

    # ---- "if the crop failed, everything after it failed as well"
    def bad_crop(self):
        rects, links, crop = self.rects, self.links, self.thumbs[3]
        a, b = np.array(DIAL8, float), np.array((520.0, 420.0))

        def slip(m, t):
            m.pixel_array = rgba(look8(UP8 * (1 - t), 178, tuple(float(v) for v in a + (b - a) * t)))
        self.until(13.05)
        self.play(UpdateFromAlphaFunc(crop, slip, run_time=0.8, rate_func=SOFT), Succession(Wait(0.45), AnimationGroup(rects[3].animate(run_time=0.35).set_stroke(WRONG, 6), self.names[3].animate(run_time=0.35).set_color(WRONG))))
        self.good = [q.copy() for q in self.icons]
        k = CELL / 0.76 * 0.92
        for t, i, icon, widths in ((14.3, 4, 0, (0.22, 0.17, 0.2, 0.24, 0.19)), (15.25, 5, 1, (0.2, 0.24, 0.17))):
            red = links[i - 1].copy().set_stroke(WRONG, 6)
            bad = VGroup(*[Line(q.get_left(), q.get_left() + RIGHT * v * k, color=WRONG, stroke_width=q.get_stroke_width()).set_opacity(0.55) for q, v in zip(self.icons[icon], widths)])
            self.until(t)
            self.play(Create(red), run_time=0.25, rate_func=linear)
            self.play(rects[i].animate.set_stroke(WRONG, 6), self.names[i].animate.set_color(WRONG), Transform(self.icons[icon], bad), run_time=0.4)
            links[i - 1].set_stroke(WRONG, 6)
            self.remove(red)
        self.slip = slip

    # ---- "I tried the easy fix first, and replaced the heavy detector with a tiny YOLO model"
    def easy_fix(self):
        self.until(17.0)
        heal = [self.rects[i].animate.set_stroke(DEEP, 2.5) for i in (3, 4, 5)] + [self.names[i].animate.set_color(INK) for i in (3, 4, 5)] + [self.links[i].animate.set_stroke(DEEP, 2.5) for i in (3, 4)]
        self.retitle("The easy fix", UpdateFromAlphaFunc(self.thumbs[3], lambda m, t: self.slip(m, 1 - t)), *heal, *[Transform(q, g) for q, g in zip(self.icons, self.good)], t=0.85)
        # the heavy box sinks out of the chain
        x = BOX_X[1]
        heavy = self.heavy = Group(self.rects[1], self.thumbs[1])
        tool = self.tools[0]
        self.until(18.95)
        self.play(self.rects[1].animate.set_stroke(DEEP, 9), run_time=0.3)
        big = 1.25
        side = CELL * big
        low = np.array([x + (side - CELL) / 2, -2.4, 0])
        self.play(FadeOut(self.num, self.lab, run_time=0.3), self.rects[1].animate.scale(big).move_to(low), self.thumbs[1].animate.scale(big).move_to(low),
                  tool.animate.scale(NAME / 30).move_to([low[0] + side / 2 + 0.3, low[1], 0], LEFT), run_time=0.85, rate_func=SOFT)
        # the tiny one takes its place
        s = CELL * 0.42
        self.mini = Group(Rectangle(width=s, height=s, color=GILT, stroke_width=5), pic(look8(0, 265), s * 0.97))
        self.mini.move_to([x, CY + 3.6, 0])
        self.mini_tool = B("tiny YOLO", x - CELL / 2, TOOL_Y8, 30, GILT_INK, LEFT)
        self.stubs = VGroup(Line([x - CELL / 2, CY, 0], [x - s / 2, CY, 0], color=DEEP, stroke_width=2.5), Line([x + s / 2, CY, 0], [x + CELL / 2, CY, 0], color=DEEP, stroke_width=2.5))
        self.mini.move_to([x, CY - 0.9, 0]).scale(0.3)
        self.until(20.95)
        self.play(self.mini.animate(rate_func=rate_functions.ease_out_back).scale(1 / 0.3).move_to([x, CY, 0]), Create(self.stubs), FadeIn(self.mini_tool, shift=RIGHT * 0.15), run_time=0.7)

    # ---- "270 times faster": one photo against 270
    def race(self):
        w = self.w
        cy = PAN_TOP - PAN_H / 2
        # the photo cut to the shape of the panel
        h, k = LETTER.shape[:2]
        tall = int(k * PAN_H / PAN_W)
        one = pic(cv2.resize(LETTER[60:60 + tall], (972, 810), interpolation=cv2.INTER_AREA), PAN_H).move_to([PAN_L + PAN_W / 2, cy, 0])
        veil = Rectangle(width=PAN_W, height=PAN_H + 0.02, stroke_width=0).set_fill(BG, 0.82).move_to(one)
        cw, ch = PAN_W / FAST_COLS, PAN_H / FAST_ROWS
        for n, i in enumerate(self.tiny):
            self.put(w.s, i, PAN_R + (n % FAST_COLS + 0.5) * cw, PAN_TOP - (n // FAST_COLS + 0.5) * ch, cw * 0.5, 0)
            w.s[i, H] = ch * 0.5
        big_mini = Rectangle(width=PAN_W, height=PAN_H, color=GILT, stroke_width=2.5).move_to([PAN_R + PAN_W / 2, cy, 0])
        y1, y2 = PAN_TOP - PAN_H - 0.62, PAN_TOP - PAN_H - 1.15
        dino, yolo = B("Grounding DINO", PAN_L, y1, NAME, DEEP, LEFT), B("tiny YOLO", PAN_R, y1, NAME, GILT_INK, LEFT)
        left = B("1 photo in 7 seconds", PAN_L, y2, BODY, MUTED, LEFT)
        gone = Group(self.rects[0], *self.rects[2:], self.links, self.stubs, self.thumbs[0], *self.thumbs[2:], self.icons, self.names, *self.tools[1:])
        self.keep_chain = self.rest_of_chain.copy()
        self.until(22.1)
        frame = self.rects[1]
        thumb = self.thumbs[1]
        self.play(FadeOut(gone, self.tools[0], self.mini_tool), run_time=0.3)
        # the heavy box opens: the same photo, from the close view back to all of it
        a, b = np.array([DIAL8[0] - 265, DIAL8[1] - 265, 530, 530.0]), np.array([0, 60, k, tall])
        p0, q0 = frame.get_center(), frame.width

        def opened(m, t):
            x_, y_, w_, h_ = a + (b - a) * t
            M = np.float32([[972 / w_, 0, -x_ * 972 / w_], [0, 810 / h_, -y_ * 810 / h_]])
            m.pixel_array = rgba(cv2.warpAffine(LETTER, M, (972, 810), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE))
            m.stretch_to_fit_width(q0 + (PAN_W - q0) * t).stretch_to_fit_height(q0 + (PAN_H - q0) * t).move_to(p0 + (np.array([PAN_L + PAN_W / 2, cy, 0]) - p0) * t)
        self.remove(thumb)
        opened(one, 0)
        self.add(one, frame)
        self.play(UpdateFromAlphaFunc(one, opened), frame.animate.stretch_to_fit_width(PAN_W).stretch_to_fit_height(PAN_H).move_to([PAN_L + PAN_W / 2, cy, 0]).set_stroke(DEEP, 2.5),
                  Transform(self.mini[0], big_mini), self.mini[1].animate.scale(0.05).move_to(big_mini.get_corner(UL)), run_time=0.75, rate_func=SOFT)
        self.remove(self.mini[1])
        self.add(veil, frame)
        T0 = 25.6 - self.renderer.time
        nums = [B(f"{v} photo{'s' * (v > 1)} in 7 seconds", PAN_R, y2, BODY, MUTED, LEFT) for v in (1, 9, 24, 45, 68, 91, 113, 136, 158, 181, 203, 226, 248, 262, 270)]
        shown = [1, 9, 24, 45, 68, 91, 113, 136, 158, 181, 203, 226, 248, 262, 270]
        live = [0]
        full = np.array([cw * 0.94, ch * 0.94])
        for m in nums[1:]:
            m.shift(RIGHT * 30)
        carrier = VGroup(*nums)
        self.add(carrier)

        def go(m, a):
            done = a * 278
            for n, i in enumerate(self.tiny):
                k = np.clip((done - n) / 8, 0, 1)
                m.s[i, O] = k
                m.s[i, [W, H]] = full * (0.55 + 0.45 * k)
            m.draw()
            x = PAN_W * (1 - a)
            veil.stretch_to_fit_width(max(x, 0.001)).move_to([PAN_L + PAN_W - x / 2, cy, 0])

        def count(m, a):
            j = max(q for q, v in enumerate(shown) if v <= max(a * 278, 1))
            nums[live[0]].shift(RIGHT * 30)
            nums[j].shift(LEFT * 30)
            live[0] = j
        self.play(UpdateFromAlphaFunc(w, go, run_time=T0, rate_func=linear), UpdateFromAlphaFunc(carrier, count, run_time=T0, rate_func=linear), FadeIn(left, dino, yolo, run_time=0.4))
        self.remove(veil, carrier)
        self.add(nums[-1])
        self.pan = dict(one=one, frame=frame, mini=self.mini[0], dino=dino, yolo=yolo, left=left, right=nums[-1])

    # ---- "I was pretty proud of it"
    def proud(self):
        w = self.w
        self.retitle(r"270 times faster", t=0.8)
        full = w.s[self.tiny][:, [W, H]].copy()
        at_ = np.array([(n % FAST_COLS + n // FAST_COLS) / (FAST_COLS + FAST_ROWS) for n in range(270)])
        self.until(26.8)

        def shine(m, a):
            k = np.exp(-((a * 1.5 - 0.25 - at_) / 0.12) ** 2)
            m.s[self.tiny, W], m.s[self.tiny, H] = full[:, 0] * (1 - 0.35 * k), full[:, 1] * (1 - 0.35 * k)
            if a >= 1:
                m.s[np.ix_(self.tiny, [W, H])] = full
            m.draw()
        self.play(UpdateFromAlphaFunc(w, shine, run_time=1.35, rate_func=linear))

    # ---- "until I showed it 35 photos with no watch in them"
    def wall35(self, g, ids, x0=L, top=CARS_TOP, cw=CAR_W, ch=CAR_H, o=1.0):
        for n, i in enumerate(ids):
            box_(g, i, x0 + (n % 7 + 0.5) * cw, top - (n // 7 + 0.5) * ch, cw * 0.975, ch * 0.96, o)
        return g

    def no_watch(self):
        w, p = self.w, self.pan
        # the 270 fly together into 35 photos
        g, wait = w.s.copy(), np.zeros(len(w.s))
        self.wall35(g, self.cars_l)
        for n, i in enumerate(self.cars_l):
            r, c = n // 7, n % 7
            box_(w.s, i, PAN_R + (c + 0.5) * PAN_W / 7, PAN_TOP - (r + 0.5) * PAN_H / 5, PAN_W / 7, PAN_H / 5, 0)
            wait[i] = (6 - c) / 6
        for n, i in enumerate(self.tiny):
            r, c = min(n // FAST_COLS // 3, 4), min(n % FAST_COLS * 7 // FAST_COLS, 6)
            to = g[self.cars_l[r * 7 + c]]
            box_(g, i, to[X], to[Y], 0.3, 0.2, 0)
            wait[i] = (6 - c) / 6
        w.top = [int(i) for i in self.cars_l]
        self.until(28.75)
        self.retitle("35 photos without a watch", w.to(g, 1.3, wait, 0.35), FadeOut(p["one"], p["frame"], p["mini"], p["dino"], p["yolo"], p["left"], p["right"], run_time=0.4), t=1.0)
        self.credit = B(r"\mbox{photos: Jeremy Stoutamyer, Mike Maravilla and others, CC BY 2.0 and CC BY-SA}", L, -3.72, SMALL, MUTED, LEFT)
        self.play(FadeIn(self.credit), run_time=0.3)

    # ---- "mostly race cars"
    def cars(self):
        w = self.w
        hero = int(self.cars_l[HERO_CAR])
        w.top = [int(i) for i in self.cars_l if i != hero] + [hero]
        self.push(32.25, 1.012, (0, -0.6))
        self.base = w.s.copy()
        g = w.s.copy()
        g[self.cars_l, O] = 0.22
        box_(g, hero, 0, -0.6, 8.5, 8.5 * 460 / 760)
        self.retitle("Mostly race cars", w.to(g, 0.8), t=0.8)
        g = w.s.copy()
        g[hero, [W, H]] *= 1.03
        self.play(w.to(g, 34.2 - self.renderer.time, rate=rate_functions.ease_in_out_sine))

    # ---- "because searching for Rolex Daytona also gives you the race"
    def search(self):
        w = self.w
        cw, ch, top = 12.7 / 9, 0.86, 2.0
        g, wait = w.s.copy(), np.zeros(len(w.s))
        x1 = L + 2 * cw + 0.3
        k = (12.7 - 2 * cw - 0.3) / 7
        self.wall35(g, self.cars_l, x1, top, k, ch)
        for n, i in enumerate(self.dayt):
            x, y = L + (n % 2 + 0.5) * cw, top - (n // 2 + 0.5) * ch
            box_(w.s, i, x - 3.4, y, cw * 0.975, ch * 0.96, 1)
            box_(g, i, x, y, cw * 0.975, ch * 0.96, 1)
        query = B("rolex daytona", L + 0.85, HEAD, TITLE, INK, LEFT)
        lens = VGroup(Circle(0.2, color=MUTED, stroke_width=5), Line([0.145, -0.145, 0], [0.34, -0.34, 0], color=MUTED, stroke_width=6)).move_to([L + 0.3, HEAD + 0.2, 0])
        rule = Line([L, HEAD - 0.32, 0], [-L, HEAD - 0.32, 0], color=RULE, stroke_width=3)
        self.morph([(self.title, query)], w.to(g, 0.95), FadeIn(lens), Create(rule), t=0.95)
        self.title = query
        y = top - 5 * ch - 0.62
        watch, race = B("the watch", L, y, NAME, DEEP, LEFT), B("the race", x1, y, NAME, DEEP, LEFT)
        self.until(35.45)
        self.play(FadeIn(watch, shift=UP * 0.12), run_time=0.35)
        self.until(36.4)
        g = w.s.copy()
        g[self.dayt, O] = 0.25
        self.play(FadeIn(race, shift=UP * 0.12), watch.animate.set_opacity(0.35), w.to(g, 0.45), run_time=0.45)
        self.push(37.75, 1.008, (0, 0))
        self.search_bits = VGroup(lens, rule, watch, race)

    # ---- "the slow detector stopped 14, the tiny one stopped 1"
    def two_gates(self):
        w = self.w
        cw, ch, top = PAN_W / 7, 0.5, 1.95
        w.s[self.cars_r] = w.s[self.cars_l]
        w.top = []
        g = w.s.copy()
        self.wall35(g, self.cars_l, PAN_L, top, cw, ch)
        self.wall35(g, self.cars_r, PAN_R, top, cw, ch)
        g[self.dayt, X] -= 3.4
        g[self.dayt, O] = 0
        gates = VGroup(Line([PAN_L, GATE, 0], [PAN_L + PAN_W, GATE, 0], color=DEEP, stroke_width=6), Line([PAN_R, GATE, 0], [PAN_R + PAN_W, GATE, 0], color=GILT, stroke_width=6))
        who = VGroup(B("Grounding DINO", PAN_L, -3.4, NAME, DEEP, LEFT), B("tiny YOLO", PAN_R, -3.4, NAME, GILT_INK, LEFT))
        new = B("How many did it stop?", L, HEAD, TITLE, DEEP, LEFT)
        self.morph([(self.title, new)], w.to(g, 0.95), FadeOut(self.search_bits, self.credit, run_time=0.3), Succession(Wait(0.5), AnimationGroup(Create(gates, run_time=0.45), FadeIn(who, run_time=0.45))), t=0.95)
        self.title = new
        U, V = PAN_W / 5, PAN_W / 5 * 460 / 760
        word = "of 35 stopped"
        for t, ids, key, x0, n_text, color in ((39.0, self.cars_l, "slow", PAN_L, "14", DEEP), (40.95, self.cars_r, "tiny", PAN_R, "1", DEEP)):
            stop = [int(i) for i, c in zip(ids, DATA8["cars"]) if c[key]]
            fall = [int(i) for i in ids if i not in stop]
            g, wait = w.s.copy(), np.zeros(len(w.s))
            for i in fall:
                g[i, Y] = GATE - 1.5 - 0.35 * (w.s[i, Y] - GATE)
                g[i, O] = 0
                wait[i] = np.clip((w.s[i, Y] - GATE) / 3, 0, 1)
            for n, i in enumerate(stop[::-1]):
                box_(g, i, x0 + (n % 5 + 0.5) * U, GATE + 0.06 + (n // 5 + 0.5) * V, U * 0.975, V * 0.96)
                wait[i] = 0.9
            self.until(t)
            num, lab = B(n_text, x0, -2.55, BIG, color, LEFT), B(word, 0, -2.55, NAME, MUTED, LEFT)
            lab.shift(RIGHT * (num.get_right()[0] + 0.3 - lab.get_left()[0]))
            self.play(w.to(g, 1.15, wait, 0.4), Succession(Wait(0.7 if key == "slow" else 0.65), FadeIn(num, lab, shift=UP * 0.15, run_time=0.4)))
            if key == "tiny":
                self.one, self.one_lab = num, lab
            else:
                self.many = VGroup(num, lab)
        self.gates, self.who = gates, who

    # ---- "so it was much faster, but it has stopped doing the job I needed it for"
    def wrong_job(self):
        w = self.w
        self.until(43.1)
        fast = B(r"270$\times$ faster", 0, -3.4, NAME, MUTED, LEFT)
        fast.shift(RIGHT * (self.who[1].get_right()[0] + 0.35 - fast.get_left()[0]))
        self.retitle("Much faster", FadeIn(fast, shift=RIGHT * 0.15), t=0.7)
        self.until(44.7)
        # the 34 it let in fall through once more, straight past the gate
        cw, ch = PAN_W / 7, 0.5
        out = [int(i) for i, c in zip(self.cars_r, DATA8["cars"]) if not c["tiny"]]
        rng = np.random.default_rng(6)
        lane = {i: (2 + n % 5, n // 5) for n, i in enumerate(out)}
        for i in out:
            c, r = lane[i]
            box_(w.s, i, PAN_R + (c + 0.5) * cw, 2.0, cw * 0.95, ch * 0.92, 0)
        lag = {i: 0.55 * lane[i][1] / 6 + 0.1 * rng.uniform() for i in out}

        def rain(m, a):
            for i in out:
                k = np.clip((a - lag[i]) / 0.35, 0, 1)
                y = 1.95 - 2.95 * k ** 1.6
                m.s[i, Y] = y
                m.s[i, O] = np.clip(k * 7, 0, 1) * np.clip((y - GATE + 0.1) / 0.35, 0, 1)
            m.draw()
        w.top = [int(i) for i, c in zip(self.cars_r, DATA8["cars"]) if c["tiny"]]
        self.retitle("Not doing its job", UpdateFromAlphaFunc(w, rain, run_time=1.7, rate_func=linear),
                     self.one.animate.set_color(WRONG), t=0.8)
        self.fast = fast

    # ---- "and thereby I had to drop it"
    def drop(self):
        w = self.w
        x = BOX_X[1]
        self.rects, self.links, self.thumbs, self.icons, self.names, self.tools = self.keep_chain
        self.rects[1].become(Rectangle(width=CELL, height=CELL, color=DEEP, stroke_width=2.5).move_to([x, CY, 0]))
        self.thumbs.submobjects[1] = pic(look8(0, 265), CELL * 0.97).move_to([x, CY, 0])
        dino = B("Grounding DINO", x - CELL / 2, TOOL_Y8, 30, DEEP, LEFT)
        s = CELL * 0.42
        mini = Group(Rectangle(width=s, height=s, color=GILT, stroke_width=5).move_to([x, CY, 0]), pic(look8(0, 265), s * 0.97).move_to([x, CY, 0]))
        yolo = B("tiny YOLO", x - CELL / 2, TOOL_Y8, 30, GILT_INK, LEFT)
        g = w.s.copy()
        for ids, to in ((self.cars_l, x), (self.cars_r, x)):
            g[ids, X], g[ids, Y] = to, CY
            g[ids, W] = g[ids, H] = 0.15
            g[ids, O] = 0
        chain = Group(self.rects[0], *self.rects[2:], self.links, self.stubs, self.thumbs[0], *self.thumbs[2:], self.icons, self.names, *self.tools[1:])
        flat_box = Rectangle(width=PAN_W, height=0.03, color=GILT, stroke_width=5).move_to(self.gates[1])
        self.remove(self.gates)
        self.add(self.gates[0], flat_box)
        self.until(46.5)
        self.play(FadeOut(self.gates[0], self.who, self.many, self.one, self.one_lab, self.fast), run_time=0.22)
        self.play(w.to(g, 0.6), ReplacementTransform(flat_box, mini[0], run_time=0.6, rate_func=SOFT), Succession(Wait(0.3), FadeIn(chain, mini[1], yolo, self.num, self.lab, run_time=0.35)))
        self.until(47.45)
        self.retitle("So I had to drop it", t=0.7)
        self.play(mini.animate.shift(UP * 0.12), run_time=0.12)
        self.play(mini.animate(rate_func=rate_functions.ease_in_quad).shift(DOWN * 6 + RIGHT * 0.5).rotate(-60 * DEGREES), FadeOut(self.stubs, yolo), run_time=0.55)
        self.remove(mini, yolo)
        back = Group(self.rects[1], self.thumbs[1])
        back.shift(UP * 4.2)
        self.play(back.animate(rate_func=OUT).shift(DOWN * 4.2), Succession(Wait(0.15), FadeIn(dino, run_time=0.3)), run_time=0.5)
        self.until(49.74)
