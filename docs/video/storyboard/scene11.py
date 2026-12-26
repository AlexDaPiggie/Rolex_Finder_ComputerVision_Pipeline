"""Scene 11: the final test. A watch full of candy, a photo without a watch, the 35 race photos again, and the final score."""
from scene9 import *

HOW = json.loads((ROOT / "front_end/src/data/howItWorks.json").read_text("utf8"))  # what the live site says about these photos
TESTS = json.loads((ROOT / "experiments/results/fast_served.json").read_text())["family"]["real"]
N_ALL, N_FIRST, N_THREE = TESTS["photos"], TESTS["top1"], TESTS["top3"]
SHARE = [round(100 * f["share"]) for f in HOW["busy"]["families"]]  # Daytona, Sky-Dweller, Air-King
SHARE.append(100 - sum(SHARE))
SAYS = {s["text"]: s["score"] for k in ("watch", "other") for s in HOW["watchCheck"]["noWatch"][k]}
SENTENCES = ("a photo of a wristwatch", "a watch worn on a wrist", "a photo of a person", "a document, poster or page of text")
END11 = json.loads((VOICE / "timing/lengths.json").read_text())[11]

LEARY = np.asarray(Image.open(A / "oleary.jpg").convert("RGB"))
JENSEN = np.asarray(Image.open(ROOT / "assets/how_it_works/no_watch.jpg").convert("RGB"))
REFER = np.asarray(Image.open(ROOT / "front_end/public/how/busy-reference.jpg").convert("RGB"))
WATCH_AT, WATCH_R, STONE_R = np.array([183.8, 386.3]), 63.5, 58.5  # the bezel in his photo, in pixels
REF_AT, REF_R = np.array([249.7, 338.2]), 197.0

# the photo column is the same for both people: same left edge, same top, same height
TOP11, TALL = 1.85, 5.2
MID11 = TOP11 - TALL / 2
LOW11 = TOP11 - TALL
WIDE_L, WIDE_J = TALL * 415 / 739, TALL * 0.75
FULL_L = np.array([207.5, 369.5, 415, 739.0])  # window into the photo: middle, width, height
CLOSE = np.array([161, 398, 92, 92.0])
# right of Kevin O'Leary
RX = -2.7
CANDY, FLOOR11 = 0.13, LOW11 + 0.03
DISC_AT, DISC_R = np.array([1.85, 0.2, 0]), 1.62
ROW11, DOT_X, DOT_P, PCT_X = (1.32, 0.17, -0.98, -2.13), 0.12, 0.255, 5.33
PAIR_R = 1.58
TWO = (np.array([RX + PAIR_R + 0.28, 0.02, 0]), np.array([4.05, 0.02, 0]))
SMALL_Y, NAME_Y11 = -2.38, -3.02
RING_N = 40
REEL = ("gmt_gem_set", "submariner_bluesy", "turn_o_graph_16264_white_gold", "sea_dweller_red", "op_celebration", "daytona_black_dial", "land_dweller_everose",
        "milgauss_black_gv", "datejust_wimbledon", "yacht_master_everose_oysterflex", "daytona_rainbow")
# right of Jensen Huang
JX = -2.1
WALL_C, WALL_R = 13, 8
WALL_P = TALL / WALL_R
SAY_Y, BAR_FULL = (1.3, -0.12, -1.54, -2.96), 7.2
# the squares of the final score
SQ_C, SQ_R, SQ_TOP = 42, 7, 1.75
SQ_P = 12.7 / SQ_C


def window(src, v, n=640):
    """Part of a photo: middle, width and height in its own pixels."""
    w, h = (n, max(int(n * v[3] / v[2]), 2)) if v[2] < v[3] else (max(int(n * v[2] / v[3]), 2), n)
    k = w / v[2]
    M = np.float32([[k, 0, w / 2 - v[0] * k], [0, k, h / 2 - v[1] * k]])
    return cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT)


def tiles16(a, b, turn):
    """The 16 x 16 patches the model reads. turn (0 to 1 per patch) flips each of them from photo a to photo b."""
    h, w = a.shape[:2]
    b = b if b.shape == a.shape else cv2.resize(b, (w, h), interpolation=cv2.INTER_AREA)
    x, y = (np.arange(w) + 0.5) / w * 16, (np.arange(h) + 0.5) / h * 16
    k = turn[np.ix_(y.astype(int), x.astype(int))]
    s = np.maximum(np.abs(1 - 2 * k), 1e-3).astype(np.float32)
    dx = (x % 1 - 0.5)[None] / s
    mx = ((np.floor(x)[None] + 0.5 + dx) / 16 * w - 0.5).astype(np.float32)
    my = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, 1)
    pa, pb = (cv2.remap(q, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for q in (a, b))
    out = np.where((k < 0.5)[..., None], pa, pb)
    out[np.abs(dx) > 0.5] = CREAM * 255
    return out.astype(np.uint8)


DIAG = np.add.outer(np.arange(16), np.arange(16)) / 30


def disc(src, at_, r, n=560):
    """The round head of a watch, cut out along its bezel."""
    a = window(src, np.array([*at_, 2 * r, 2 * r]), n)
    yy, xx = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
    m = ImageMobject(np.dstack([a, (np.clip((1 - np.hypot(xx, yy)) * n / 2, 0, 1) * 255).astype(np.uint8)]))
    m.height = 2 * PAIR_R
    return m


def stones(n):
    """Colors of the bezel in his photo, clockwise from the top, a little richer so they read as candy."""
    out = []
    for k in range(n):
        a = TAU * k / n
        p = WATCH_AT + STONE_R * np.array([np.sin(a), -np.cos(a)])
        c = LEARY[int(p[1]) - 2:int(p[1]) + 3, int(p[0]) - 2:int(p[0]) + 3].reshape(-1, 3).astype(np.float32)
        hsv = cv2.cvtColor(np.median(c, 0).astype(np.uint8)[None, None], cv2.COLOR_RGB2HSV)[0, 0].astype(float)
        hsv[1], hsv[2] = np.clip(hsv[1] * 1.15, 165, 225), np.clip(hsv[2] * 1.15, 135, 225)
        out.append("#%02x%02x%02x" % tuple(int(v) for v in cv2.cvtColor(hsv.astype(np.uint8)[None, None], cv2.COLOR_HSV2RGB)[0, 0]))
    return out


def around(c, r, n):
    a = TAU * np.arange(n) / n
    return np.asarray(c)[None] + r * np.column_stack([np.sin(a), np.cos(a), 0 * a])


def pour(start, seconds, fps=60, sub=3):
    """100 candies leave the bezel, fall and pile up. Returns their places per frame and when each one leaves."""
    rng = np.random.default_rng(3)
    n, r = len(start), CANDY
    leave = rng.permutation(n) / n * 0.85
    p, v = start[:, :2].copy(), np.column_stack([rng.uniform(-1.5, 1.5, n), rng.uniform(0.3, 2.2, n)])
    out, dt = [], 1 / fps / sub
    for f in range(int(seconds * fps) + 1):
        out.append(p.copy())
        for q in range(sub):
            on = (f / fps + q * dt) >= leave
            old = p.copy()
            v[on, 1] -= 15 * dt
            p[on] += v[on] * dt
            for _ in range(5):
                d = p[:, None] - p[None]
                l = np.hypot(*d.transpose(2, 0, 1)) + np.eye(n) * 9
                low = (p[:, 1] < DISC_AT[1] - DISC_R) & on
                push = np.clip(2 * r - l, 0, None) * np.outer(low, low)
                p += (d / l[..., None] * push[..., None]).sum(1) * 0.42
                p[:, 0] = np.clip(p[:, 0], RX + r, 6.35 - r)
                p[on, 1] = np.maximum(p[on, 1], FLOOR11 + r)
            v[on] = (p[on] - old[on]) / dt
            v = np.clip(v, [-1.6, -9], [1.6, 2.5])
            rest = p[:, 1] < FLOOR11 + 6 * r
            v[rest] *= 0.88
    return np.array(out), leave


class Scene11(Scene9):
    n = 11

    def construct(self):
        self.last_picture()
        self.difficult()
        self.kevin()
        self.holding()
        self.skittles()
        self.family_vote()
        self.matching()
        self.together()
        self.jensen()
        self.every_watch()
        self.none_of_them()
        self.sentences()
        self.no_watch()
        self.all_35()
        self.only_one()
        self.overall()
        self.top_three()

    def show(self, m, a, cx, cy, w, h):
        m.pixel_array = rgba(a)
        return m.stretch_to_fit_width(w).stretch_to_fit_height(h).move_to([cx, cy, 0])

    # ---- the last picture of scene 10
    def last_picture(self):
        tiles = [load(A / t, 150) for t in DATA6["tiles"]][:WALL_C * WALL_R]
        cars = [np.asarray(Image.open(A / f"s8/car_{i:02d}.jpg").resize((330, 200), Image.LANCZOS)) for i in range(35)]
        jh, jw = JENSEN.shape[0] // 7, JENSEN.shape[1] // 5
        parts = [JENSEN[r * jh:(r + 1) * jh, c * jw:(c + 1) * jw] for r in range(7) for c in range(5)]
        color = [flat(DEEP)] * N_FIRST + [flat(GILT)] * (N_THREE - N_FIRST) + [flat(RULE)] * (N_ALL - N_THREE)
        w = self.w = Stage(tiles + parts + cars + [flat(RULE)] * N_ALL, [None] * len(tiles) + cars + [None] * 35 + color)
        k = np.cumsum([0, len(tiles), 35, 35, N_ALL])
        self.wall, self.left35, self.right35, self.sq = (np.arange(a, b) for a, b in zip(k, k[1:]))
        w.s[:, O] = 0
        self.comex = (load(A / "s10/comex_2.jpg", 640) * CREAM).astype(np.uint8)
        self.square = 4.4 * 1.02
        self.photo = self.show(ImageMobject(rgba(self.comex)), self.comex, L + 2.2, -0.35, self.square, self.square)
        x = -0.45
        a = B("COMEX", x, 0.15, TITLE, INK, LEFT)
        self.old = VGroup(B("it said", x, 0.95, BODY, MUTED, LEFT), a, B("it was", x, -1.05, BODY, MUTED, LEFT), B("a normal Submariner", x, -1.85, TITLE, DEEP, LEFT),
                          Line(a.get_left() + LEFT * 0.1, a.get_right() + RIGHT * 0.1, color=WRONG, stroke_width=5))
        self.title = B("Catfished by a watch", L, HEAD, TITLE, DEEP, LEFT)
        self.add(w.draw(), self.photo, self.old, self.title)

    def patch_turn(self, a, b, box0, box1, t, wide=0.45):
        """The photo changes patch by patch, from the top left corner, while its frame takes the new shape."""
        def go(m, q):
            k = np.clip((q - DIAG * (1 - wide)) / wide, 0, 1)
            box = box0 + (box1 - box0) * SOFT(q)
            self.show(m, tiles16(a, b, k * k * (3 - 2 * k) if 0 < q < 1 else np.full((16, 16), float(q >= 1))), *box)
        return UpdateFromAlphaFunc(self.photo, go, run_time=t, rate_func=linear)

    # ---- "so, let's give it something difficult": a close view that says nothing yet
    def difficult(self):
        self.until(0.2)
        box0 = np.array([L + 2.2, -0.35, self.square, self.square])
        self.box = np.array([L + TALL / 2, MID11, TALL, TALL])
        self.retitle("Something difficult", FadeOut(self.old, run_time=0.35), self.patch_turn(self.comex, window(LEARY, CLOSE), box0, self.box, 1.5), t=0.95)
        self.look(CLOSE, CLOSE * [1, 1, 0.94, 0.94], self.box, 2.95 - self.renderer.time, rate_functions.ease_in_out_sine)

    def look(self, a, b, box1, t, rate=SOFT):
        box0 = self.box
        if t < 0.05:
            return

        def go(m, q):
            v = a + (b - a) * q
            v[2:] = a[2:] * (b[2:] / a[2:]) ** q  # an even zoom
            if abs(b[2] - a[2]) > 1:
                v[:2] = a[:2] + (b[:2] - a[:2]) * (v[2] - a[2]) / (b[2] - a[2])
            self.show(m, window(LEARY, v, 720), *(box0 + (box1 - box0) * q))
        self.play(UpdateFromAlphaFunc(self.photo, go), run_time=t, rate_func=rate)
        self.box = box1

    # ---- "on the screen is Kevin O'Leary": back to the whole photo
    def kevin(self):
        self.look(CLOSE * [1, 1, 0.94, 0.94], FULL_L, np.array([L + WIDE_L / 2, MID11, WIDE_L, TALL]), 1.35)

    def in_photo(self):
        """Where the watch is on the page while the whole photo shows, and its radius there."""
        k = TALL / 739
        return np.array([L + WATCH_AT[0] * k, TOP11 - WATCH_AT[1] * k, 0]), WATCH_R * k

    # ---- "who is holding a watch": the head of the watch comes out of the photo
    def holding(self):
        p, r = self.in_photo()
        self.disc = disc(LEARY, WATCH_AT, WATCH_R).scale_to_fit_height(2 * r).move_to(p)
        self.until(5.75)
        self.add(self.disc)
        self.play(self.disc.animate(path_arc=-0.5).scale_to_fit_height(2 * DISC_R).move_to(DISC_AT), run_time=1.1, rate_func=SOFT)

    # ---- "that looks like somebody dropped it into a bag of Skittles"
    def skittles(self):
        start = around(DISC_AT, DISC_R * STONE_R / WATCH_R, 100)
        path, leave = pour(start, 2.6)
        self.colors = stones(100)
        self.candy = VGroup(*[Dot(q, CANDY, color=c).set_opacity(0) for q, c in zip(start, self.colors)])
        self.floor = Line([RX, FLOOR11 - 0.02, 0], [6.35, FLOOR11 - 0.02, 0], color=RULE, stroke_width=3)
        self.until(7.5)
        self.add(self.candy)
        self.play(Create(self.floor), run_time=0.4)
        self.until(7.95)
        base = self.disc.copy()

        def go(m, a):
            t = a * 2.6
            f = min(int(round(t * 60)), len(path) - 1)
            for k, d in enumerate(m):
                on = np.clip((t - leave[k] + 0.12) / 0.12, 0, 1)
                d.move_to([*path[f][k], 0]).set_opacity(on)
        shake = UpdateFromAlphaFunc(self.disc, lambda m, a: m.move_to(base.get_center() + RIGHT * 0.05 * np.sin(a * 60) * (1 - a) * (0 < a < 1)), run_time=1.1, rate_func=linear)
        new = B("A bag of Skittles", L, HEAD, TITLE, DEEP, LEFT)
        self.play(UpdateFromAlphaFunc(self.candy, lambda m, a: go(m, a * 1.05 / 2.6)), shake, run_time=1.05, rate_func=linear)
        self.morph([(self.title, new)], UpdateFromAlphaFunc(self.candy, lambda m, a: go(m, (1.05 + 1.55 * a) / 2.6), run_time=1.55, rate_func=linear), t=0.85)
        self.title = new

    def row_dots(self, k):
        """Places of the dots of one family: two lines, one dot for each percent."""
        n = SHARE[k]
        return [np.array([DOT_X + (i // 2) * DOT_P, ROW11[k] + (0.5 - i % 2) * DOT_P, 0]) for i in range(n)]

    # ---- "the family layer is only 39% sure that it's a Daytona"
    def family_vote(self):
        p, r = self.in_photo()
        spots = [q for k in range(4) for q in self.row_dots(k)]
        # the candies nearest to a row take it, from left to right
        order = np.argsort([d.get_center()[0] for d in self.candy])
        rank = np.argsort([q[0] + 0.001 * n for n, q in enumerate(spots)])
        goal = {int(c): spots[int(s)] for c, s in zip(order, rank)}
        self.which = {int(c): int(s) for c, s in zip(order, rank)}
        names = ("Daytona", "Sky-Dweller", "Air-King", "13 others")
        self.fam = VGroup(*[B(s, RX, y - 0.14, NAME, INK, LEFT) for s, y in zip(names, ROW11)])
        self.until(10.68)
        moves = [d.animate(path_arc=0.35).move_to(goal[k]).scale(0.112 / CANDY) for k, d in enumerate(self.candy)]
        self.retitle("How sure is my layer?", self.disc.animate.scale_to_fit_height(2 * r).move_to(p), FadeOut(self.floor, run_time=0.3),
                     LaggedStart(*[moves[k] for k in order], lag_ratio=0.006, run_time=1.25, rate_func=SOFT),
                     Succession(Wait(0.55), LaggedStart(*[FadeIn(m, shift=RIGHT * 0.15) for m in self.fam], lag_ratio=0.15, run_time=0.65)), t=0.85)
        self.remove(self.disc)
        self.pct = VGroup(*[B(rf"{v}\%", PCT_X, y - 0.14, NAME, c, LEFT) for v, y, c in zip(SHARE, ROW11, (GILT_INK, MUTED, MUTED, MUTED))])
        self.note = B("one dot is one percent", RX, LOW11 + 0.03, BODY, MUTED, LEFT)
        mine = [d for k, d in enumerate(self.candy) if self.which[k] < SHARE[0]]
        rest = [d for k, d in enumerate(self.candy) if self.which[k] >= SHARE[0]]
        self.mine, self.rest = VGroup(*sorted(mine, key=lambda d: (round(d.get_x(), 2), -d.get_y()))), VGroup(*sorted(rest, key=lambda d: (-round(d.get_y(), 2), d.get_x())))
        self.kept = [d.get_fill_color() for d in self.rest]
        self.until(12.1)
        self.retitle(rf"Only {SHARE[0]}\% sure", LaggedStart(*[d.animate.set_color(GILT) for d in self.mine], lag_ratio=0.03, run_time=0.9), self.rest.animate.set_color(PALE),
                     self.fam[0].animate.set_color(GILT_INK), FadeIn(self.note), Succession(Wait(0.3), LaggedStart(*[FadeIn(m, shift=RIGHT * 0.12) for m in self.pct], lag_ratio=0.15, run_time=0.55)), t=0.85)
        self.until(13.7)
        self.play(LaggedStart(*[d.animate(rate_func=there_and_back).scale(1.35) for d in self.mine], lag_ratio=0.03), run_time=1.0)

    # ---- "but the matching model, however, recognizes the rainbow bezel"
    def matching(self):
        p, r = self.in_photo()
        left, right = TWO
        lx, rx = left[0] - PAIR_R, right[0] - PAIR_R
        self.add(self.disc)
        # the 61 other dots become a ring of 40 stones, in the colors of his bezel
        ring_at = around(left, PAIR_R + 0.2, RING_N)
        used, spare = self.rest[:RING_N], self.rest[RING_N:]
        hue = stones(RING_N)
        fam = B("Daytona", lx, NAME_Y11, NAME, GILT_INK, LEFT)
        pc = B(rf"{SHARE[0]}\%", 0, NAME_Y11, NAME, GILT_INK, LEFT)
        pc.shift(RIGHT * (fam.get_right()[0] + 0.25 - pc.get_left()[0]))
        said = B("my family layer", lx, SMALL_Y, BODY, MUTED, LEFT)
        line = [d.animate.move_to([lx + 0.05 + n * (2 * PAIR_R - 0.1) / (SHARE[0] - 1), LOW11 - 0.02, 0]).scale(0.036 / 0.112) for n, d in enumerate(self.mine)]
        self.until(15.55)
        head = B("Now the matching", L, HEAD, TITLE, DEEP, LEFT)
        self.morph([(self.title, head), (self.fam[0], fam), (self.pct[0], pc)],
                   self.disc.animate(path_arc=-0.4).scale_to_fit_height(2 * PAIR_R).move_to(left), FadeOut(self.fam[1:], self.pct[1:], self.note, spare, run_time=0.3),
                   *[d.animate(path_arc=0.5).move_to(q).set_color(c).scale(0.1 / 0.112) for d, q, c in zip(used, ring_at, hue)], *line, Succession(Wait(0.6), FadeIn(said, run_time=0.4)), t=1.05)
        self.title = head
        self.ring = used
        # the variants roll past, and the reel stops at the one that fits
        same = B(r"matching, \mbox{99 variants}", rx, SMALL_Y, BODY, MUTED, LEFT)
        self.reel(right, 16.7, 18.2, FadeIn(same, run_time=0.4))
        copy_ = self.ring.copy()
        self.until(18.25)
        x0 = [d.get_center() - left for d in copy_]

        def over(m, a):
            """The ring turns over like a coin on its way: his camera filmed him mirrored."""
            c = left + (right - left) * a
            for d, q in zip(m, x0):
                d.move_to(c + np.array([q[0] * np.cos(PI * a), q[1], 0]))
        rain = B("Rainbow", rx, NAME_Y11, NAME, DEEP, LEFT)
        self.retitle("The rainbow bezel", UpdateFromAlphaFunc(copy_, over, run_time=1.05, rate_func=SOFT), Succession(Wait(0.65), FadeIn(rain, shift=RIGHT * 0.15, run_time=0.4)), t=0.85)
        self.ring2 = copy_
        self.under = (said, same, fam, pc, rain)

    def reel(self, at_, t0, t1, *more):
        n, r = 420, PAIR_R
        faces = [window(np.asarray(Image.open(A / f"s10/{v}.jpg").convert("RGB")), np.array([130, 130, 250, 250.0]), n) for v in REEL[:-1]]
        faces.append(window(REFER, np.array([*REF_AT, 2 * REF_R, 2 * REF_R]), n))
        strip_ = np.vstack([(f * CREAM).astype(np.uint8) if k < len(faces) - 1 else f for k, f in enumerate(faces)])
        yy, xx = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
        mask = np.clip((1 - np.hypot(xx, yy)) * n / 2, 0, 1)
        m = self.found = ImageMobject(np.dstack([strip_[:n], (mask * 0).astype(np.uint8)]))
        m.height = 2 * r
        m.move_to(at_)
        self.add(m)
        self.until(t0 - 0.1)

        def go(q, a):
            y = int(round((len(faces) - 1) * n * (1 - (1 - a) ** 2.2)))
            q.pixel_array = np.dstack([strip_[y:y + n], (mask * 255 * np.clip(a / 0.12, 0, 1)).astype(np.uint8)])
        self.play(UpdateFromAlphaFunc(m, go, run_time=t1 - self.renderer.time, rate_func=linear), *more)
        self.remove(m)
        self.found = disc(REFER, REF_AT, REF_R).move_to(at_)
        self.add(self.found)

    # ---- "and together, they get it right"
    def together(self):
        said, same, fam, pc, rain = self.under
        pull = LEFT * (TWO[1][0] - TWO[0][0] - 2 * (PAIR_R + 0.2) - 0.5)
        both = B("Daytona Rainbow", TWO[0][0] - PAIR_R, NAME_Y11 + 0.1, TITLE, DEEP, LEFT)
        new = B("Together", L, HEAD, TITLE, DEEP, LEFT)
        self.until(19.6)
        self.morph([(VGroup(*fam, *rain), both), (self.title, new)], FadeOut(said, same, pc, self.mine, run_time=0.3), Group(self.found, self.ring2).animate.shift(pull), t=1.0)
        self.title = new
        ok = tick([both.get_right()[0] + 0.62, NAME_Y11 + 0.34, 0], 0.27)
        self.until(20.95)
        self.play(Create(ok), run_time=0.35)
        self.duo = Group(self.disc, self.found, self.ring, self.ring2, both, ok)

    # ---- "and this is Jensen Huang"
    def jensen(self):
        self.until(22.4)
        full = window(LEARY, FULL_L, 720)
        box1 = np.array([L + WIDE_J / 2, MID11, WIDE_J, TALL])
        self.jen = cv2.resize(JENSEN, (720, 960), interpolation=cv2.INTER_AREA)
        self.credit = B(r"\mbox{photo: Anders Eidesvik, CC BY 4.0}", L, -3.72, SMALL, MUTED, LEFT)
        self.retitle("Jensen Huang", FadeOut(self.duo, run_time=0.35), self.patch_turn(full, self.jen, self.box, box1, 1.3), Succession(Wait(0.8), FadeIn(self.credit, run_time=0.4)), t=0.85)
        self.box = box1

    # ---- "who could buy every watch in this video easily"
    def every_watch(self):
        w = self.w
        order = np.zeros(len(w.s))
        for n, i in enumerate(self.wall):
            c, r = n % WALL_C, n // WALL_C
            self.put(w.s, i, JX + (c + 0.5) * WALL_P, TOP11 - (r + 0.5) * WALL_P, WALL_P * 0.3, 0)
            order[i] = (c / WALL_C + r / WALL_R) / 2
        g = w.s.copy()
        g[self.wall, O] = 1
        g[np.ix_(self.wall, [W, H])] = WALL_P * 0.965
        self.until(24.1)
        self.retitle("Every watch in this video", w.to(g, 1.7, order, 0.65), t=0.9)

    # ---- "but he chose to wear none of them": they drop off the page
    def none_of_them(self):
        w = self.w
        g, order = w.s.copy(), np.zeros(len(w.s))
        rng = np.random.default_rng(8)
        for n, i in enumerate(self.wall):
            r = n // WALL_C
            g[i, Y] -= 7.5
            order[i] = 0.75 * (WALL_R - 1 - r) / WALL_R + 0.25 * rng.uniform()
        self.until(26.75)
        self.retitle("He wears none of them", w.to(g, 1.45, order, 0.6, rate=rate_functions.ease_in_quad), t=0.85)
        w.s[self.wall, O] = 0
        w.draw()

    # ---- "the model compares every photo with simple sentences first"
    def sentences(self):
        self.say = VGroup(*[B(s, JX, y, NAME, INK, LEFT) for s, y in zip(SENTENCES, SAY_Y)])
        top = max(SAYS[s] for s in SENTENCES)
        self.fit = VGroup(*[Rectangle(width=BAR_FULL * SAYS[s] / top, height=0.2, stroke_width=0).set_fill(PALE, 1).move_to([JX + BAR_FULL * SAYS[s] / top / 2, y - 0.33, 0]) for s, y in zip(SENTENCES, SAY_Y)])
        seeds = VGroup(*[f.copy().stretch(0.002, 0, about_edge=LEFT) for f in self.fit])
        self.until(28.8)
        self.retitle("Which sentence fits?", LaggedStart(*[FadeIn(m, shift=RIGHT * 0.25) for m in self.say], lag_ratio=0.2, run_time=1.2), t=0.8)
        full = self.jen

        def read(m, a):  # the photo is read patch by patch while the bars grow
            k = np.exp(-((a * 1.6 - 0.3 - DIAG) / 0.13) ** 2) * 0.22 if 0 < a < 1 else np.zeros((16, 16))
            self.show(m, tiles16(full, full, k), *self.box)
        self.until(30.0)
        self.play(UpdateFromAlphaFunc(self.photo, read, rate_func=linear), LaggedStart(*[ReplacementTransform(a, b, rate_func=SOFT) for a, b in zip(seeds, self.fit)], lag_ratio=0.12), run_time=1.6)
        # the best one goes to the top
        rank = sorted(range(4), key=lambda i: -SAYS[SENTENCES[i]])
        self.until(31.75)
        moves = [VGroup(self.say[i], self.fit[i]).animate(path_arc=0.25 if SAY_Y[n] > SAY_Y[i] else 0).shift(UP * (SAY_Y[n] - SAY_Y[i])) for n, i in enumerate(rank) if n != i]
        self.play(*moves, run_time=0.8, rate_func=SOFT)
        self.rank = rank

    # ---- "and right here it says correctly that there's no watch inside the photo"
    def no_watch(self):
        best = self.rank[0]
        self.until(33.1)
        self.play(self.fit[best].animate.set_fill(DEEP), self.say[best].animate.set_color(DEEP), *[self.say[i].animate.set_opacity(0.55) for i in self.rank[1:]], run_time=0.5)
        self.until(34.3)
        lines = [Line(self.say[i].get_left() + LEFT * 0.08, self.say[i].get_right() + RIGHT * 0.08, color=WRONG, stroke_width=4).set_y(self.say[i].get_bottom()[1] + 0.2) for i in self.rank if "watch" in SENTENCES[i]]
        ok = tick([self.say[best].get_right()[0] + 0.55, SAY_Y[0] + 0.17, 0], 0.22)
        self.retitle("No watch here", Succession(Wait(0.3), Create(ok, run_time=0.35)), t=0.8)
        self.until(35.5)
        self.play(LaggedStart(*[Create(q) for q in lines], lag_ratio=0.4), run_time=0.8)
        self.lines = VGroup(ok, *lines)

    # ---- "it also stops all 35 of those photos now": the photo itself falls apart into the 35
    def all_35(self):
        w = self.w
        cw, ch, top = PAN_W / 7, 0.5, 1.95
        u, v = WIDE_J / 5, TALL / 7
        for n, i in enumerate(self.left35):
            box_(w.s, i, L + (n % 5 + 0.5) * u, TOP11 - (n // 5 + 0.5) * v, u, v)
        g = w.s.copy()
        self.wall35(g, self.left35, PAN_L, top, cw, ch)
        g[self.left35, MIX] = 1
        self.wall35(w.s, self.right35, PAN_R, top + 3.4, cw, ch, 0)
        self.wall35(g, self.right35, PAN_R, top, cw, ch)
        order = np.zeros(len(w.s))
        order[self.left35] = np.arange(35) / 34
        self.gates = VGroup(Line([PAN_L, GATE, 0], [PAN_L + PAN_W, GATE, 0], color=DEEP, stroke_width=6), Line([PAN_R, GATE, 0], [PAN_R + PAN_W, GATE, 0], color=GILT, stroke_width=6))
        self.who = VGroup(B("SigLIP2, today", PAN_L, -3.4, NAME, DEEP, LEFT), B("tiny YOLO", PAN_R, -3.4, NAME, GILT_INK, LEFT))
        self.until(37.6)
        w.draw()
        self.remove(self.photo)
        self.retitle("The 35 photos without a watch", FadeOut(self.say, self.fit, self.lines, self.credit, run_time=0.3), w.to(g, 1.3, order, 0.35), Succession(Wait(0.7), AnimationGroup(Create(self.gates, run_time=0.45), FadeIn(self.who, run_time=0.45))), t=0.9)
        # they land on the gate and stay there
        g = w.s.copy()
        order = np.zeros(len(w.s))
        for n, i in enumerate(self.left35):
            g[i, Y] = GATE + 0.06 + (4 - n // 7 + 0.5) * ch
            order[i] = (4 - n // 7) / 4
        self.until(39.1)
        self.count = self.counter(PAN_L, 35, DEEP)
        self.play(w.to(g, 0.8, order, 0.35, rate=rate_functions.ease_out_bounce), *self.count, run_time=0.8)

    def counter(self, x0, n, color):
        num, lab = B(str(n), x0, -2.55, BIG, color, LEFT), B("of 35 stopped", 0, -2.55, NAME, MUTED, LEFT)
        lab.shift(RIGHT * (num.get_right()[0] + 0.3 - lab.get_left()[0]))
        self.nums = getattr(self, "nums", []) + [num, lab]
        return [FadeIn(num, lab, shift=UP * 0.15)]

    # ---- "where the tiny YOLO stopped only one"
    def only_one(self):
        w = self.w
        stop = [int(i) for i, c in zip(self.right35, DATA8["cars"]) if c["tiny"]]
        g, order = w.s.copy(), np.zeros(len(w.s))
        for i in self.right35:
            i = int(i)
            if i in stop:
                box_(g, i, PAN_R + PAN_W / 10, GATE + 0.06 + PAN_W / 10 * 460 / 760, PAN_W / 5 * 0.975, PAN_W / 5 * 460 / 760 * 0.96)
                order[i] = 0.9
            else:
                g[i, Y] = GATE - 1.5 - 0.35 * (w.s[i, Y] - GATE)
                g[i, O] = 0
                order[i] = np.clip((w.s[i, Y] - GATE) / 3, 0, 1)
        self.until(41.75)
        self.play(w.to(g, 1.2, order, 0.4))
        self.until(43.0)
        self.play(*self.counter(PAN_R, 1, WRONG), run_time=0.4)

    # ---- "so overall, it gets the right family on 91% of real photos"
    def overall(self):
        w = self.w
        g, order = w.s.copy(), np.zeros(len(w.s))
        cars = [*self.left35, *stop_ids(self.right35)]
        for n, i in enumerate(self.sq):  # each photo that was stopped breaks into some of the 294 squares
            c = w.s[int(self.left35[n * 35 // N_ALL])]
            self.put(w.s, i, c[X], c[Y], 0.12, 0)
            self.put(g, i, L + (n // SQ_R + 0.5) * SQ_P, SQ_TOP - (n % SQ_R + 0.5) * SQ_P, SQ_P * 0.88)
            order[i] = n / N_ALL
        for i in cars:
            g[i, O] = 0
            g[i, [W, H]] = 0.2
        self.until(44.3)
        self.retitle("So, overall", FadeOut(self.gates, self.who, *self.nums, run_time=0.3), w.to(g, 1.25, order, 0.35), t=0.8)
        self.glyph = {c: B(c, 0, 0, BIG, DEEP, LEFT) for c in "0123456789"}
        self.sign = B(r"\%", 0, 0, BIG, DEEP, LEFT)
        self.step = B("00", 0, 0, BIG, DEEP, LEFT)[1].get_left()[0]
        self.num = self.number(0)
        self.lab_x = self.number(91).get_right()[0] + 0.3
        self.lab = VGroup(B("first guess", self.lab_x, FOOT + 0.5, NAME, INK, LEFT), B(f"on {N_ALL} real photos", self.lab_x, FOOT, BODY, MUTED, LEFT))
        self.until(46.05)
        self.sweep(0, N_FIRST, 1.75, 0, 100 * N_FIRST / N_ALL, self.num, 0, FadeIn(self.lab, run_time=0.45), title="The right family")

    def number(self, v, x=0.0):
        g, q = VGroup(), L + x
        for c in str(int(round(v))):
            m = self.glyph[c].copy().shift([q, FOOT, 0])
            g.add(m)
            q += self.step
        return g.add(self.sign.copy().shift([q + 0.05, FOOT, 0]))

    def sweep(self, a, b, t, v0, v1, num, x, *more, title=None):
        w, n = self.w, np.arange(N_ALL)

        def go(m, q):
            edge = a + (b - a) * q
            now = np.clip((edge - n) / 5, 0, 1) if q < 1 else (n < b).astype(float)
            m.s[self.sq, MIX] = np.maximum(np.where(n < a, 1.0, 0.0), now) * (n < b)
            m.draw()
        self.add(num)
        moves = [UpdateFromAlphaFunc(w, go, run_time=t, rate_func=SOFT), UpdateFromAlphaFunc(num, lambda m, q: m.become(self.number(v0 + (v1 - v0) * q, x)), run_time=t, rate_func=SOFT), *more]
        self.retitle(title, *moves, t=0.8) if title else self.play(*moves)

    # ---- "and 98% of the time it is in the top 3"
    def top_three(self):
        x = 6.65
        num, at_ = self.number(100 * N_FIRST / N_ALL, x), self.lab_x + x
        lab = VGroup(B("in the top 3", at_, FOOT + 0.5, NAME, GILT_INK, LEFT), B("first three guesses", at_, FOOT, BODY, MUTED, LEFT))
        self.until(49.1)
        self.play(FadeIn(num, shift=RIGHT * 0.4), run_time=0.45)
        self.until(49.6)
        self.sweep(N_FIRST, N_THREE, 1.0, 100 * N_FIRST / N_ALL, 100 * N_THREE / N_ALL, num, x, FadeIn(lab, run_time=0.45))
        self.until(END11)


def stop_ids(ids):
    return [int(i) for i, c in zip(ids, DATA8["cars"]) if c["tiny"]]
