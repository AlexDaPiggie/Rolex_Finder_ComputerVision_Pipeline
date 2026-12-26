"""Scene 10: finding the exact watch. 99 variants become points, the photo is measured against all of them, the family only votes."""
import atexit
import shutil
import tempfile

import scene7
from scene9 import *

TEX, MY_TEX = A.parent / "media/Tex", Path(tempfile.mkdtemp(prefix="tex10_"))


def share_texts():
    """Every text is compiled once. Parts that render side by side work on their own copy, because Manim writes next to the files."""
    TEX.mkdir(parents=True, exist_ok=True)
    for f in TEX.glob("*[!_].svg"):
        shutil.copy(f, MY_TEX)

    def back():
        for f in MY_TEX.glob("*[!_].svg"):
            if not (TEX / f.name).exists():
                shutil.copy(f, TEX)
        shutil.rmtree(MY_TEX, ignore_errors=True)
    atexit.register(back)
    config.tex_dir = str(MY_TEX)


share_texts()
DATA10 = json.loads((A / "scene10.json").read_text("utf8"))
IDS10, FAM10 = DATA10["ids"], np.array(DATA10["family"])
SIM10, SCORE10 = np.array(DATA10["sim"]), np.array(DATA10["score"])
LOOKS10 = 50 * SIM10  # the engine's own scale
N_DOTS = 380
END10 = json.loads((VOICE / "timing/lengths.json").read_text())[10]
# two pictures of the same height side by side
PAIR, PAIR_AT = 4.4, np.array([L + 2.2, -0.35])
MAP_X, MAP_TOP = -0.45, PAIR_AT[1] + PAIR / 2
# the wall of 99
WALL_U, WALL_TOP = 12.7 / 20, 1.95
# the fan: the photo at the left, every variant as far away as it looks different
HERO_FAN, HERO_AT10, FAR = 2.6, np.array([L + 1.3, -0.5]), 27.0
FAN_Y, FAN_U = (1.95, -3.05), 0.47
# the list
ROWS = (("daytona_panda", "Daytona Panda", 1), ("daytona_black_dial", "Daytona Black", 2), ("daytona_steel_bezel", "Daytona Steel", 3),
        ("gmt_regular", "GMT-Master", 9), ("daytona_rainbow", "Daytona Rainbow", 10))
ROW_Y10 = (1.3, 0.35, -0.6, -1.85, -2.8)
RANK_X, THUMB_X, NAME_X, BAR_X10, BAR_K, BAR_T = -2.85, -2.0, -1.4, 1.85, 3.45 / 50, 0.36
GMT = 3
# the doors, one per family
FAMS10 = list(dict.fromkeys(FAM10))
DOOR_P = 12.7 / len(FAMS10)
DOOR_W, DOOR_TOP, DOOR_LOW, BEHIND = 0.74, 1.95, -1.75, 5
# the 31 test photos, and the COMEX pair and row
TEST_U, TEST_TOP, TEST_X10 = 1.2, 2.1, L + 8 * 1.2 + 0.5
DUO, DUO_X, DUO_Y = 4.25, (L + 2.125, 0.15 + 2.125), -0.1
DUO_W = -L - 0.15  # the two dials, once they are open wide
SHOP_U, SHOP_Y = 1.98, 0.35

CAM10 = np.array([
    # t      turn  tilt zoom   x    y    d     px    py
    (30.0, -30, 14, 0.92, 0.0, 0.0, 0.0, 0.0, -0.95),
    (33.9, -30, 14, 0.92, 0.0, 0.0, 0.0, 0.0, -0.95),
    (37.4, -8, 11, 0.98, 0.0, 0.0, 0.0, 0.0, -0.95),
    (38.6, 2, 8, 2.5, 0.0, 0.0, 0.0, 0.0, -0.55),
    (40.3, 8, 8, 2.6, 0.0, 0.0, 0.0, 0.0, -0.55),
    (41.4, 14, 10, 0.98, 0.0, 0.0, 0.0, 0.0, -0.95)])
WORLD = np.array([11.5, 5.7, 9.0])  # page units per unit of the model's space: wider than high, like the page
PLACE10 = (np.array(DATA10["xyz"]) - [0, 0.05, 0]) * WORLD
AVG = IDS10.index("daytona_steel_bezel")
CAM10[3:5, 4:7] = PLACE10[AVG]
scene7.CAMERA, scene7._cam = CAM10, PchipInterpolator(CAM10[:, 0], CAM10[:, 1:])


def panda(half, n=640):
    """The Daytona of the first scenes, closer or further away."""
    im = panda.src
    return np.asarray(im.crop((525 - half, 795 - half, 525 + half, 795 + half)).resize((n, n), Image.BILINEAR))


panda.src = Image.open(A / "panda.jpg").convert("RGB")


def on_page(a):
    """White paper becomes the color of the page."""
    a = a.astype(np.float32)
    edge = np.median(np.concatenate([a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)]), 0)
    return ((a * 255 / np.maximum(edge, 200)).clip(0, 255) * CREAM).astype(np.uint8)


def california():
    p = np.array(DATA10["california"][0], float)
    p[:, 0] *= np.cos(37.2 * DEGREES)
    p -= [p[:, 0].min(), p[:, 1].max()]
    return p * PAIR / np.ptp(p[:, 1]) + [MAP_X, MAP_TOP]


def fan():
    """Distance from the photo is real (1 - similarity); the height on the page only keeps the watches apart."""
    r, out = (1 - SIM10) * FAR, np.zeros((len(SIM10), 2))
    done, rng = [], np.random.default_rng(4)
    for i in np.argsort(r):
        ys = np.linspace(FAN_Y[0] - FAN_U / 2, FAN_Y[1] + FAN_U / 2, 60)
        dy = ys - HERO_AT10[1]
        ok = np.abs(dy) < r[i] * 0.86
        q = np.column_stack([HERO_AT10[0] + np.sqrt(np.maximum(r[i] ** 2 - dy ** 2, 0)), ys])[ok]
        q = q[q[:, 0] > HERO_AT10[0] + HERO_FAN / 2 + 0.3]
        if done:
            gap = np.abs(q[:, None] - out[done][None]).max(2).min(1)
            score = np.minimum(gap, FAN_U * 1.05) - 0.012 * np.abs(q[:, 1] - HERO_AT10[1]) + rng.uniform(0, 0.03, len(q))
        else:
            score = -np.abs(q[:, 1] - HERO_AT10[1])
        out[i] = q[score.argmax()]
        done.append(i)
    return out


class Room(Space):
    """Space with straight lines from the photo to every variant."""
    ray, ray_o, hero = None, 1.0, 0

    def under(self, rgb):
        super().under(rgb)
        if self.ray is None or self.ray_o < 0.01:
            return
        lay = rgb.copy()
        a = self.s[self.hero, [X, Y]]
        for i in self.last_near:
            k = self.ray[i]
            if k > 0.01:
                q = self.px(np.array([a, a + (self.s[i, [X, Y]] - a) * k]))
                cv2.line(lay, tuple(map(int, q[0])), tuple(map(int, q[1])), self.tint[i], max(1, round((2.4 if i in self.near else 1.0) * self.u / 90)), cv2.LINE_AA, 4)
        rgb += (lay - rgb) * self.ray_o


class Scene10(Scene9):
    n = 10

    def construct(self):
        self.last_picture()
        self.this_watch()
        self.a_daytona()
        self.in_california()
        self.my_house()
        self.not_enough()
        self.all_99()
        self.rare()
        self.match()
        self.own_point()
        self.average()
        self.how_close()
        self.the_list()
        self.looks_similar()
        self.not_a_gmt()
        self.down_the_list()
        self.doors()
        self.open_doors()
        self.same_31()
        self.fifteen()
        self.comex()
        self.tiny_text()
        self.shop_photos()
        self.catfished()

    # ---- the last picture of scene 9, and every photo of this scene
    def last_picture(self):
        def variant(i):
            a = load(A / f"s10/{i}.jpg", 260)
            edge = np.concatenate([a[:4].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
            return cutout(a) if (edge.min(1) > 247).mean() > 0.55 else a
        tests, spare = [], {}
        for k, r in RUNS.items():
            if k not in SKIP and "nc" not in r["licence"] and Path(r["file"]).name not in DATA10["files"]:
                spare.setdefault(r["true"], []).append(k)
        for n, t in enumerate(DATA10["tests"]):  # photos that may not be used in a video get a free one of the same family
            tests.append(load(A / f"tiles/{spare[t['family']].pop()}.jpg", 240) if "nc" in t["licence"] else load(A / f"s10/test_{n:02d}.jpg", 240))
        green, gold = flat(DEEP), flat(GILT)
        parts = [([variant(i) for i in IDS10], [green] * 99), ([cutout(load(p, 200)) if n else load(p, 200) for n, p in enumerate(sorted((A / "s10").glob("avg_*.jpg")))], None),
                 ([panda(465)], None), ([green] * N_DOTS, [gold] * N_DOTS), (tests, None),
                 ([on_page(load(A / "s10/comex_real.jpg", 900))], None), ([on_page(load(A / f"s10/comex_{k}.jpg", 500)) for k in range(6)], None)]
        shop, real, spans = [], [], []
        for a, b in parts:
            spans.append(np.arange(len(shop), len(shop) + len(a)))
            shop += a
            real += b or [None] * len(a)
        self.var, self.avg, hero, self.dots, self.test, comex, self.six = spans
        self.hero, self.cmx = int(hero[0]), int(comex[0])
        w = self.w = Room(shop, real)
        near = np.argsort(-SIM10)
        w.hero, w.near, w.last_near = self.hero, {int(i) for i in near[:9]}, [int(i) for i in near[::-1]]
        w.tint = [tuple(int((GILT if i in w.near else "#DDD6C5")[c:c + 2], 16) for c in (1, 3, 5)) for i in range(99)]
        w.s[:, O] = 0
        w.ids = tuple(int(i) for i in (*self.var, *self.avg))
        # scene 9, as it ended
        *_, icons, names, tools = self.diagram()
        x = [L + END / 2 + END_PITCH * i for i in range(3)]
        low, tool = END_Y - END / 2 - 0.55, END_Y - END / 2 - 1.12
        self.boxes = VGroup(*[Rectangle(width=END, height=END, color=DEEP, stroke_width=2.5).move_to([q, END_Y, 0]) for q in x])
        self.wires = VGroup(*[Line([x[i] + END / 2, END_Y, 0], [x[i + 1] - END / 2, END_Y, 0], color=DEEP, stroke_width=2.5) for i in (0, 1)])
        self.old = look8(0, 612, (615, 640), 640)
        self.photo = pic(self.old, END * 0.97).move_to(self.boxes[0])
        self.bars = self.layers(END_AT - 64)
        self.words = VGroup(*[B(s, q - END / 2, low, NAME, INK, LEFT) for s, q in zip(("photo", "model", "answer"), x)], B("SigLIP2", x[1] - END / 2, tool, BODY, DEEP, LEFT))
        per = 3.85 / 40
        facts = VGroup()
        for i, (a, b) in enumerate((("1 network", "instead of 3"), ("a CPU", "instead of a GPU"), ("6 seconds", "to wake up, instead of 40"))):
            facts.add(B(a, FACT_X, FACT_Y[i], FACT, DEEP, LEFT), B(b, FACT_X, FACT_Y[i] - (0.72 if i == 2 else 0.52), 30, MUTED, LEFT))
        y = FACT_Y[2] - 0.24
        facts.add(Line([FACT_X, y, 0], [FACT_X + 40 * per, y, 0], color=RULE, stroke_width=6), Line([FACT_X, y, 0], [FACT_X + 6 * per, y, 0], color=GILT, stroke_width=6))
        self.facts, self.icon = facts, icons[1].scale(END / CELL).move_to(self.boxes[2])
        self.title = B("One model", L, HEAD, TITLE, DEEP, LEFT)
        self.add(w.draw(), self.photo, self.boxes, self.wires, self.bars, self.words, self.facts, self.icon, self.title)

    # ---- "now take a look at this watch": the photo box grows and the picture in it changes
    def this_watch(self):
        c0, new = self.boxes[0].get_center(), panda(465)
        ramp = np.linspace(0, 1, 640)[None, :, None]

        def go(m, a):
            k = np.clip((a * 1.25 - ramp) / 0.25, 0, 1)
            m.pixel_array = rgba((self.old * (1 - k) + new * k).astype(np.uint8))
            m.height = END * 0.97 + (PAIR - END * 0.97) * a
            m.move_to(c0 + (np.array([*PAIR_AT, 0]) - c0) * a)
        self.until(0.1)
        self.retitle("Look at this watch", UpdateFromAlphaFunc(self.photo, go), FadeOut(self.wires, self.bars, self.words, self.facts, self.icon, self.boxes, run_time=0.35), t=1.1)
        self.asks = self.pair("someone asks", "Which watch is it?", 0)
        self.closer_look(465, 432, 3.3, Succession(Wait(1.1), FadeIn(self.asks, shift=RIGHT * 0.15, run_time=0.45)))

    @staticmethod
    def pair(small, big, row, color=INK):
        y = 0.95 - 2.0 * row
        return VGroup(B(small, MAP_X, y, BODY, MUTED, LEFT), B(big, MAP_X, y - 0.8, TITLE, color, LEFT))

    def closer_look(self, a, b, end, *more):
        t = end - self.renderer.time
        self.play(UpdateFromAlphaFunc(self.photo, lambda m, k: setattr(m, "pixel_array", rgba(panda(a + (b - a) * k))), run_time=t, rate_func=rate_functions.ease_in_out_sine), *more)

    # ---- "and I tell them it's a Daytona"
    def a_daytona(self):
        says = self.says = self.pair("I say", "It's a Daytona", 1, DEEP)
        self.closer_look(432, 400, 5.95, Succession(Wait(0.8), FadeIn(says[0], run_time=0.3)), Succession(Wait(1.4), FadeIn(says[1], shift=RIGHT * 0.15, run_time=0.45)))

    # ---- "a bit like telling you that I live in California"
    def in_california(self):
        self.shape = Polygon(*[[*p, 0] for p in california()], color=DEEP, stroke_width=3.5)
        base = PAIR_AT[1] - PAIR / 2 - 0.6
        it = B("It's a Daytona", L, base, NAME, INK, LEFT)
        head = B("A bit like saying", L, HEAD, TITLE, DEEP, LEFT)
        self.until(6.6)
        # first down, then left, so that it does not run over the photo
        self.play(self.says[1].animate.shift([0, base - (0.95 - 2.8), 0]), FadeOut(self.asks, self.says[0]), run_time=0.45, rate_func=SOFT)
        self.morph([(self.title, head), (self.says[1], it)], t=0.85)
        self.title, self.left_cap = head, it
        self.right_cap = B("I live in California", MAP_X, base, NAME, INK, LEFT)
        self.until(8.1)
        self.play(Create(self.shape, run_time=1.6, rate_func=SOFT), Succession(Wait(0.35), FadeIn(self.right_cap, run_time=0.5)))

    # ---- "it's true, but you're not going to find my house": every dot is a home
    def my_house(self):
        w, poly = self.w, california()
        rng, pts = np.random.default_rng(9), []
        path = poly.astype(np.float32)
        while len(pts) < N_DOTS + 9:
            q = np.column_stack([rng.uniform(poly[:, 0].min(), poly[:, 0].max(), 40), rng.uniform(poly[:, 1].min(), poly[:, 1].max(), 40)])
            q = max(q[[cv2.pointPolygonTest(path, tuple(map(float, p)), True) > 0.09 for p in q]], key=lambda p: min([np.hypot(*(p - o)) for o in pts], default=0))
            pts.append(q)
        pts = np.array(pts)[rng.permutation(len(pts))]
        self.nine = [int(i) for i in np.flatnonzero(FAM10 == "daytona")]
        ids = np.array([*self.nine, *self.dots])
        for i, p in zip(ids, pts):
            self.put(w.s, i, *p, 0.02, 0)
        w.s[self.nine, MIX] = 1
        g, order = w.s.copy(), np.zeros(len(w.s))
        g[ids, O] = 1
        g[np.ix_(ids, [W, H])] = 0.075
        order[ids] = (poly[:, 1].max() - pts[:, 1]) / PAIR
        homes = VGroup(B("14 million", 1.75, 0.95, NAME, INK, LEFT), B("homes", 1.75, 0.42, BODY, MUTED, LEFT))
        self.until(10.25)
        self.play(w.to(g, 1.35, order, 0.6), Succession(Wait(0.8), FadeIn(homes, shift=RIGHT * 0.15, run_time=0.45)))
        self.homes = homes
        self.until(11.9)
        self.retitle("You won't find my house", t=0.85)

        # a light looks through the whole state and finds nothing
        def search(m, a):
            k = np.exp(-((a * 1.3 - 0.15 - order[self.dots]) / 0.06) ** 2) if a < 1 else np.zeros(N_DOTS)
            m.s[self.dots, MIX] = k
            m.s[np.ix_(self.dots, [W, H])] = 0.075 * (1 + 0.9 * k[:, None])
            m.draw()
        self.play(UpdateFromAlphaFunc(w, search, run_time=1.45, rate_func=linear))

    # ---- "because it's not specific enough": nine of the dots grow into the nine Daytonas
    def not_enough(self):
        w, g, u = self.w, self.w.s.copy(), PAIR / 3
        g[self.dots, O] = 0
        g[np.ix_(self.dots, [W, H])] = 0.02
        for n, i in enumerate(self.nine):
            self.put(g, i, MAP_X + (n % 3 + 0.5) * u, MAP_TOP - (n // 3 + 0.5) * u, u * 0.96)
            g[i, MIX] = 0
        order = np.zeros(len(g))
        order[self.nine] = np.arange(9) / 8
        w.top = list(self.nine)
        self.until(14.3)
        self.retitle("Not specific enough", w.to(g, 1.35, order, 0.3), FadeOut(self.homes, run_time=0.3), FadeOut(self.shape, run_time=0.8), t=0.85)
        nine = B("9 different Daytonas", MAP_X, PAIR_AT[1] - PAIR / 2 - 0.6, NAME, INK, LEFT)
        self.until(15.75)
        self.morph([(self.right_cap, nine)], t=0.8)
        self.right_cap = nine
        self.closer_look(400, 440, 18.2)

    def wall99(self, g):
        for n, i in enumerate(self.var):
            self.put(g, i, L + (n // 5 + 0.5) * WALL_U, WALL_TOP - (n % 5 + 0.5) * WALL_U, WALL_U * 0.96)
        return g

    # ---- "there are up to 99 variants for Rolex"
    def all_99(self):
        w = self.w
        g = self.wall99(w.s.copy())
        for i in self.var:
            if i not in self.nine:
                w.s[i] = g[i]
                w.s[i, [W, H]], w.s[i, O] = 0.1, 0
        far = np.zeros(len(g))
        c = g[self.nine][:, [X, Y]].mean(0)
        far[self.var] = np.hypot(*(g[self.var][:, [X, Y]] - c).T)
        far /= far.max()
        num, lab = B("99", L, FOOT, BIG, DEEP, LEFT), B("Rolex variants", L + 2.1, FOOT, NAME, MUTED, LEFT)
        self.play(FadeOut(self.photo, run_time=0.35), w.to(g, 1.75, far, 0.5),
                  FadeOut(self.left_cap, self.right_cap, run_time=0.35), Succession(Wait(0.8), FadeIn(num, lab, shift=UP * 0.15, run_time=0.5)))
        self.num, self.lab = num, lab
        self.add(num, lab)
        w.top = []
        self.retitle("Every variant I cover", t=0.8)

    # ---- "some of them are so rare that I could never collect enough photos"
    def rare(self):
        w = self.w
        few = [n for n, c in enumerate(DATA10["count"]) if c <= 1]
        g = w.s.copy()
        g[self.var, O] = 0.14
        g[few, O] = 1
        self.until(22.7)
        one, lab = B(f"{len(few)}", L, FOOT, BIG, DEEP, LEFT), B("of them: one single photo", L + 2.1, FOOT, NAME, MUTED, LEFT)
        self.morph([(self.num, one), (self.lab, lab)], w.to(g, 0.9), t=0.9)
        self.num, self.lab = one, lab
        w.top = few
        g = w.s.copy()
        g[np.ix_(few, [W, H])] = WALL_U * 1.3
        self.until(24.3)
        self.retitle("Too rare to train on", w.to(g, 0.8), t=0.8)
        self.push(27.5, 1.012, (0, WALL_TOP - 2.5 * WALL_U))

    # ---- "so instead of doing that, I match them instead"
    def match(self):
        w = self.w
        self.until(27.6)
        order = np.zeros(len(w.s))
        order[self.var] = np.arange(99) / 98
        self.play(w.to(self.wall99(w.s.copy()), 1.3, order, 0.5), FadeOut(self.num, self.lab, run_time=0.4))
        w.top = []
        at_, size = np.arange(99) // 5 / 19, w.s[self.var][:, [W, H]].copy()

        def wave(m, a):
            k = np.exp(-((a * 1.4 - 0.2 - at_) / 0.07) ** 2)[:, None] if a < 1 else 0
            m.s[np.ix_(self.var, [W, H])] = size * (1 - 0.35 * k)
            m.draw()
        self.play(UpdateFromAlphaFunc(w, wave, run_time=1.4, rate_func=linear))
        self.until(30.35)
        self.retitle("Match them instead", t=0.8)
        self.push(32.1, 1.01, (0, WALL_TOP - 2.5 * WALL_U))

    # ---- "every variant would get its own point in the same space I showed earlier"
    def own_point(self):
        w = self.w
        off = np.array(DATA10["avg"]) - np.array(DATA10["avg"]).mean(0)
        off = off * [9.5, 6.5, 6.0]
        far = np.linalg.norm(off, axis=1, keepdims=True)
        self.around = PLACE10[AVG] + off * np.minimum(1, 0.72 / far)  # none of them may run into the title
        P = np.vstack([PLACE10, self.around])
        o = np.r_[np.ones(99), np.zeros(17)]
        self.size = np.r_[np.full(99, 0.56), np.full(17, 0.3)]
        keep = w.s.copy()
        w.pose(33.9, P, o, self.size)
        goal = w.s.copy()
        w.s = keep
        order = np.zeros(len(keep))
        order[self.var] = np.random.default_rng(6).permutation(99) / 98
        move = w.to(goal, 1.75, order, 0.45)
        inner = move.update_function

        def go(m, a):
            m.floor = SOFT(min(1, a * 1.6))
            inner(m, a)
        move.update_function = go
        self.until(32.15)
        self.retitle("A point for every variant", move, t=0.9)
        w.floor = 1.0
        self.hold(37.45)

    # ---- "and the average of the photos I do have": the camera goes to one of them
    def average(self):
        w = self.w
        o = np.r_[np.full(99, 0.05), np.ones(17)]
        o[AVG] = 0
        w.s[self.avg, O] = 0
        self.said("The average of its photos", 0.8, o=o, floor=0.35)
        self.hold(39.0)
        P, o2 = w.P.copy(), o.copy()
        P[99:] = PLACE10[AVG]
        o2[99:] = 0
        o2[AVG] = 1
        self.play(self.fly(1.0, P=P, order=np.r_[np.zeros(99), np.arange(17) / 16], spread=0.35))
        self.play(self.fly(0.35, o=o2))
        o3 = np.r_[np.ones(99), np.zeros(17)]
        self.play(self.fly(0.8, o=o3, floor=1.0, order=np.ones(116), spread=0.6))  # the zoom out ends before they come back

    # ---- "measure how close your photo is to all 99"
    def how_close(self):
        w = self.w
        spots = fan()
        g = w.s.copy()
        for i, p in enumerate(spots):
            self.put(g, i, *p, FAN_U)
        move = w.to(g, 1.3)
        inner = move.update_function

        def go(m, a):
            m.floor = max(0.0, 1 - 2.5 * a)
            inner(m, a)
        move.update_function = go
        self.put(w.s, self.hero, HERO_AT10[0] - 4, HERO_AT10[1], HERO_FAN, 1)
        g[self.hero] = w.s[self.hero]
        g[self.hero, X] = HERO_AT10[0]
        self.until(41.2)
        self.retitle("How close is your photo?", move, t=0.85)
        w.order, w.floor, w.top = None, 0.0, [self.hero]
        r = 1 - SIM10
        wait = (r - r.min()) / np.ptp(r) * 0.45

        def shoot(m, a):
            m.ray = np.array([SOFT(v) for v in np.clip((a - wait) / 0.55, 0, 1)])
            m.draw()
        self.note = B("the shorter the line, the more alike", L, -3.6, BODY, MUTED, LEFT)
        self.until(43.0)
        self.play(UpdateFromAlphaFunc(w, shoot, run_time=1.7, rate_func=linear), Succession(Wait(0.9), FadeIn(self.note, run_time=0.4)))

    def row_line(self, r, y, v, color=DEEP):
        return Rectangle(width=v * BAR_K, height=BAR_T, stroke_width=0).set_fill(color, 1).move_to([BAR_X10 + v * BAR_K / 2, y, 0])

    # ---- "then the family guess gets a vote": five of them line up as a list
    def the_list(self):
        w = self.w
        g = w.s.copy()
        g[self.var, O] = 0
        self.pick = [IDS10.index(r[0]) for r in ROWS]
        for i, y in zip(self.pick, ROW_Y10):
            self.put(g, i, THUMB_X, y, 0.86)
        move = w.to(g, 1.1)
        inner = move.update_function

        def go(m, a):
            m.ray_o = max(0.0, 1 - 2.5 * a)
            inner(m, a)
        move.update_function = go
        self.rank = [B(str(r[2]), RANK_X, y - 0.13, 40, MUTED, RIGHT) for r, y in zip(ROWS, ROW_Y10)]
        self.who = [B(r[1], NAME_X, y - 0.12, 35, INK, LEFT) for r, y in zip(ROWS, ROW_Y10)]
        looks = [LOOKS10[i] for i in self.pick]
        self.bar = [self.row_line(r, y, v) for r, y, v in zip(ROWS, ROW_Y10, looks)]
        self.val = [B(f"{v:.1f}", BAR_X10 + v * BAR_K + 0.15, y - 0.12, 36, INK, LEFT) for v, y in zip(looks, ROW_Y10)]
        self.head = B("how alike", BAR_X10, 1.98, 30, MUTED, LEFT)
        self.until(45.45)
        self.play(move, FadeOut(self.note, run_time=0.3), Succession(Wait(0.6), LaggedStart(*[FadeIn(VGroup(a, b), shift=RIGHT * 0.15) for a, b in zip(self.rank, self.who)], lag_ratio=0.12, run_time=0.7)))
        w.ray = None
        starts = [b.copy().stretch(0.002, 0, about_edge=LEFT) for b in self.bar]
        self.retitle("The family gets a vote", FadeIn(self.head, run_time=0.3), LaggedStart(*[ReplacementTransform(a, b, rate_func=SOFT) for a, b in zip(starts, self.bar)], lag_ratio=0.12, run_time=0.95),
                     Succession(Wait(0.7), FadeIn(*self.val, run_time=0.3)), t=0.85)

    # ---- "this GMT-Master looks quite similar"
    def looks_similar(self):
        w = self.w
        g = w.s.copy()
        rest = [n for n in range(5) if n != GMT]
        g[[self.pick[n] for n in rest], O] = 0.25
        g[self.pick[GMT], [W, H]] = 1.02
        self.until(49.1)
        self.retitle("This GMT-Master", w.to(g, 0.7), *[m[n].animate.set_opacity(0.25) for n in rest for m in (self.rank, self.who, self.bar, self.val)], t=0.75)
        self.until(50.45)
        # it is more alike than a real Daytona: the row under it comes back
        g = w.s.copy()
        g[self.pick[4], O] = 1
        self.retitle("Looks quite similar", w.to(g, 0.6), *[m[4].animate.set_opacity(1) for m in (self.rank, self.who, self.bar, self.val)], t=0.75)

    # ---- "but the family layer is almost certain it's not a GMT-Master"
    def not_a_gmt(self):
        x, y = L, HERO_AT10[1] - HERO_FAN / 2
        slab = Rectangle(width=HERO_FAN, height=0.12, stroke_width=0).set_fill(GILT, 1).move_to([HERO_AT10[0], y - 0.16, 0])
        self.layer = VGroup(slab, B("my family layer", x, y - 0.66, 30, GILT_INK, LEFT), B(f"GMT-Master: {100 * DATA10['gmt']:.1f}" + r"\%", x, y - 1.12, 30, INK, LEFT))
        self.until(52.4)
        self.play(GrowFromEdge(slab, LEFT, run_time=0.6), Succession(Wait(0.3), FadeIn(self.layer[1], run_time=0.35)))
        self.until(54.0)
        self.retitle("Almost certainly not", FadeIn(self.layer[2], shift=RIGHT * 0.15, run_time=0.45), t=0.8)
        y, v0, v1 = ROW_Y10[GMT], LOOKS10[self.pick[GMT]], SCORE10[self.pick[GMT]]
        self.cut = Rectangle(width=(v0 - v1) * BAR_K, height=BAR_T, stroke_width=0).set_fill(WRONG, 1).move_to([BAR_X10 + (v0 + v1) / 2 * BAR_K, y, 0])
        start = self.cut.copy().stretch(0.002, 0, about_edge=RIGHT)
        minus = B(f"$-{v0 - v1:.1f}$", self.val[GMT].get_left()[0], y - 0.12, 36, WRONG, LEFT)
        self.until(55.5)
        self.morph([(self.val[GMT], minus)], ReplacementTransform(start, self.cut), t=0.8)
        self.val[GMT] = minus

    # ---- "so it gets dropped down the list"
    def down_the_list(self):
        w = self.w
        g = w.s.copy()
        a, b = ROW_Y10[3], ROW_Y10[4]
        for n, y in ((3, b), (4, a)):
            self.put(g, self.pick[n], THUMB_X, y, 0.86)
        for n in (0, 1, 2):
            g[self.pick[n], O] = 1
        v1 = [SCORE10[i] for i in self.pick]
        short = self.row_line(None, b, v1[3])
        vals = [B(f"{v:.1f}", BAR_X10 + v * BAR_K + 0.15, y - 0.12, 36, c, LEFT) for v, y, c in zip(v1, (*ROW_Y10[:3], b, a), (INK, INK, INK, WRONG, INK))]
        ranks = [B("10", RANK_X, b - 0.13, 40, MUTED, RIGHT), B("9", RANK_X, a - 0.13, 40, MUTED, RIGHT)]
        head = B("how alike, plus the vote", BAR_X10, 1.98, 30, MUTED, LEFT)
        self.until(57.0)
        for m in self.val[:3]:
            m.set_opacity(1)
        self.retitle("Down the list", w.to(g, 0.95), self.cut.animate.stretch(0.002, 0, about_edge=LEFT).shift(UP * (b - a)), Transform(self.bar[3], short), self.who[3].animate.shift(UP * (b - a)),
                     self.who[4].animate.shift(UP * (a - b)), self.bar[4].animate.shift(UP * (a - b)), *[m[n].animate.set_opacity(1) for n in range(3) for m in (self.rank, self.who, self.bar)],
                     *[ReplacementTransform(p, q) for p, q in zip(self.val, vals)], *[ReplacementTransform(p, q) for p, q in zip(self.rank[3:], ranks[::1])], ReplacementTransform(self.head, head), t=0.95)
        self.remove(self.cut)
        self.table = Group(*self.rank[:3], *ranks, *self.who, *self.bar, *vals, head, self.layer)

    # ---- the doors
    def leaf(self, n, a):
        """A door, hinged at its left side. a: 0 shut, 1 open."""
        x, t = L + (n + 0.5) * DOOR_P - DOOR_W / 2, a * 80 * DEGREES
        x1, k = x + DOOR_W * np.cos(t), 0.2 * np.sin(t)
        face = Polygon([x, DOOR_TOP, 0], [x1, DOOR_TOP + k, 0], [x1, DOOR_LOW - k, 0], [x, DOOR_LOW, 0], color=DEEP, stroke_width=1.5).set_fill(interpolate_color(ManimColor(DEEP), ManimColor("#56756A"), a), 1)
        mid = (DOOR_TOP + DOOR_LOW) / 2
        knob = Ellipse(width=max(0.1 * np.cos(t), 0.02), height=0.1, stroke_width=0).set_fill(GILT, 1).move_to([x + DOOR_W * 0.84 * np.cos(t), mid, 0])
        return VGroup(face, knob)

    # ---- "the family now is only a vote"
    def doors(self):
        w, u = self.w, (DOOR_TOP - DOOR_LOW) / BEHIND
        g = w.s.copy()
        g[:, O] = 0
        self.behind = []
        for n, f in enumerate(FAMS10):
            mine = [int(i) for i in np.flatnonzero(FAM10 == f)]
            mine = [i for i in self.pick if i in mine] + [i for i in mine if i not in self.pick]
            for q, i in enumerate(mine[:BEHIND]):
                y = DOOR_TOP - (q + 0.5) * u
                self.put(g, i, L + (n + 0.5) * DOOR_P, y, DOOR_W * 0.95)
                if w.s[i, O] < 0.05:
                    w.s[i] = g[i]
                    w.s[i, O] = 0
                    if f != "daytona":
                        g[i, O] = 0
                self.behind.append(i)
        self.frames = VGroup(*[Rectangle(width=DOOR_W, height=DOOR_TOP - DOOR_LOW, color=RULE, stroke_width=2).move_to([L + (n + 0.5) * DOOR_P, (DOOR_TOP + DOOR_LOW) / 2, 0]) for n in range(len(FAMS10))])
        self.dayt10 = FAMS10.index("daytona")
        self.leaves = [self.leaf(n, float(n == self.dayt10)) for n in range(len(FAMS10))]
        self.note = B("one door per family, and only one was open", L, FOOT, NAME, MUTED, LEFT)
        for i in self.pick:
            g[i, O] = 1 if FAM10[i] == "daytona" else 0
        self.until(59.35)
        self.play(FadeOut(self.table, run_time=0.3), w.to(g, 1.0), Succession(Wait(0.25), LaggedStart(*[FadeIn(VGroup(f, q), shift=UP * 0.25) for f, q in zip(self.frames, self.leaves)], lag_ratio=0.05, run_time=0.85)))
        g = w.s.copy()
        g[self.behind, O] = 1
        w.s = g
        w.draw()
        self.retitle("Only a vote", FadeIn(self.note, run_time=0.4), t=0.75)

    # ---- "and is no longer a locked door like before"
    def open_doors(self):
        wait = np.array([abs(n - self.dayt10) for n in range(len(FAMS10))], float)
        wait = wait / wait.max() * 0.5
        now = B("now every family can still win", L, FOOT, NAME, DEEP, LEFT)
        alls = VGroup(*self.leaves)

        def go(m, a):
            for n, q in enumerate(m):
                if n != self.dayt10:
                    q.become(self.leaf(n, float(SOFT(np.clip((a - wait[n]) / 0.5, 0, 1)))))
        self.until(62.2)  # the shut doors stay until they swing open
        self.remove(*self.leaves)
        self.retitle("No longer a locked door", UpdateFromAlphaFunc(alls, go, run_time=1.7, rate_func=linear), t=0.85)
        self.morph([(self.note, now)], t=0.75)
        self.note, self.leaves = now, alls

    # ---- "on the same 31 real photos"
    def same_31(self):
        w, T = self.w, DATA10["tests"]
        # the live model of today gets one more right than the 25 of the voice: the closest call stays grey
        gained = [n for n, t in enumerate(T) if t["after"] and not t["before"]]
        tight = min(gained, key=lambda n: T[n]["margin"])
        self.before = [n for n, t in enumerate(T) if t["before"]]
        self.after = [n for n, t in enumerate(T) if t["after"] and n != tight]
        assert (len(self.before), len(self.after)) == (15, 25)
        line = self.before + [n for n in range(31) if n not in self.before and n in self.after] + [n for n in range(31) if n not in self.before and n not in self.after]
        g, order = w.s.copy(), np.zeros(len(w.s))
        g[self.behind, O] = 0
        for q, n in enumerate(line):
            i = self.test[n]
            x, y = L + (q % 8 + 0.5) * TEST_U, TEST_TOP - (q // 8 + 0.5) * TEST_U
            self.put(w.s, i, x, y - 0.6, TEST_U * 0.7, 0)
            self.put(g, i, x, y, TEST_U * 0.96)
            order[i] = q / 30
        self.until(65.5)
        n31, lab = B("31", TEST_X10, -0.35, BIG, DEEP, LEFT), B("real photos", TEST_X10, -0.95, BODY, MUTED, LEFT)
        self.retitle("The same 31 real photos", FadeOut(self.leaves, self.frames, self.note, run_time=0.35), w.to(g, 1.4, order, 0.55), Succession(Wait(0.7), FadeIn(n31, lab, shift=RIGHT * 0.15, run_time=0.4)), t=0.85)
        self.num, self.lab, self.line = n31, lab, order

    # ---- "the exact variant went from 15 right to 25"
    def fifteen(self):
        w = self.w

        def lit(right):
            g = w.s.copy()
            g[self.test, O] = 0.16
            g[self.test[right], O] = 1
            return g
        self.until(67.9)
        self.retitle("The exact variant", t=0.8)
        self.until(69.45)
        a = B("15", TEST_X10, -0.35, BIG, DEEP, LEFT), B("right", TEST_X10, -0.95, BODY, MUTED, LEFT)
        self.morph([(self.num, a[0]), (self.lab, a[1])], w.to(lit(self.before), 0.75), t=0.75)
        b = B("25", TEST_X10, -0.35, BIG, DEEP, LEFT)
        c = B("right, it was 15", TEST_X10, -0.95, BODY, MUTED, LEFT)
        self.until(70.7)
        self.morph([(a[0], b), (a[1], c)], w.to(lit(self.after), 1.1, self.line, 0.4), t=0.9)
        self.num, self.lab = b, c

    # ---- "one watch did actually get a special treatment, the Submariner COMEX"
    def comex(self):
        w = self.w
        g = w.s.copy()
        g[self.test, O] = 0
        g[self.test, Y] -= 0.8
        self.put(w.s, self.cmx, DUO_X[0], DUO_Y - 0.5, DUO * 0.9, 0)
        self.put(g, self.cmx, DUO_X[0], DUO_Y, DUO)
        self.until(72.45)
        self.retitle("One special case", w.to(g, 1.1), FadeOut(self.num, self.lab, run_time=0.35), t=0.85)
        w.top = [self.cmx]
        rule = self.rule10 = self.pair("special treatment", "never put first", 0)
        g = w.s.copy()
        g[self.cmx, Z], g[self.cmx, FY] = 1.12, 0.53
        self.until(73.85)
        self.play(w.to(g, 2.2, rate=rate_functions.ease_in_out_sine), Succession(Wait(0.6), FadeIn(rule[0], run_time=0.4)), Succession(Wait(1.0), FadeIn(rule[1], shift=RIGHT * 0.15, run_time=0.45)))
        self.tag = [B("Submariner COMEX", DUO_X[0] - DUO / 2, DUO_Y - DUO / 2 - 0.6, NAME, INK, LEFT)]
        self.until(76.3)
        self.play(FadeIn(self.tag[0], shift=RIGHT * 0.15), run_time=0.45)

    # ---- "differs from a normal Submariner by some tiny text on the dial"
    def tiny_text(self):
        w, one = self.w, self.six[2]
        g = w.s.copy()
        self.put(w.s, one, DUO_X[1] + 6, DUO_Y, DUO, 1)
        self.put(g, one, DUO_X[1], DUO_Y, DUO)
        self.put(g, self.cmx, DUO_X[0], DUO_Y, DUO)
        self.tag.append(B("normal Submariner", DUO_X[1] - DUO / 2, DUO_Y - DUO / 2 - 0.6, NAME, INK, LEFT))
        self.until(78.7)
        g[self.cmx, Z], g[self.cmx, FY] = 1, 0.5
        self.play(w.to(g, 1.0), FadeOut(self.rule10, run_time=0.3), Succession(Wait(0.6), FadeIn(self.tag[1], run_time=0.4)))
        g = w.s.copy()
        for i, fy in ((self.cmx, 0.565), (one, 0.61)):
            g[i, [FX, FY]], g[i, Z] = (0.5, fy), 2.6
            g[i, W], g[i, X] = DUO_W, DUO_X[i == one] - DUO / 2 + DUO_W / 2
        self.until(80.75)
        self.retitle("Some tiny text", w.to(g, 1.35), t=0.85)

    # ---- "I checked the shop photos labeled COMEX, and every one of them was a normal Submariner"
    def shop_photos(self):
        w, six = self.w, self.six
        g, order, late = w.s.copy(), np.zeros(len(w.s)), np.zeros(len(w.s))
        g[self.cmx, O] = 0
        x = [L + SHOP_U / 2 + (12.7 - SHOP_U) / 5 * k for k in range(6)]
        for k, i in enumerate(six):
            if k != 2:
                self.put(w.s, i, x[k], SHOP_Y - 1.0, SHOP_U, 0)
                w.s[i, [FX, FY]] = 0.5
            self.put(g, i, x[k], SHOP_Y, SHOP_U)
            g[i, [FX, FY]], g[i, Z] = 0.5, 1
            order[i] = k / 5
            late[i] = 0.35 + 0.13 * k
        base = SHOP_Y - SHOP_U / 2 - 0.55
        tags = [B("COMEX", q - SHOP_U / 2, base, 33, INK, LEFT) for q in x]
        self.until(83.2)
        self.retitle("Labeled COMEX", FadeOut(*self.tag, run_time=0.3), w.to(g, 1.3, late, 0.55), Succession(Wait(0.75), LaggedStart(*[FadeIn(t, shift=RIGHT * 0.1) for t in tags], lag_ratio=0.15, run_time=0.9)), t=0.85)
        # look at the dial of each one, then correct its label
        g = w.s.copy()
        g[np.ix_(six, [FX, FY, Z])] = (0.5, 0.61, 2.7)
        self.until(85.4)
        self.play(w.to(g, 1.25, order, 0.4))
        self.until(86.55)
        for k in range(6):
            new = B("Submariner", x[k] - SHOP_U / 2, base, 33, DEEP, LEFT)
            if k == 0:
                self.retitle("All normal Submariners", t=0.6)
            self.morph([(tags[k], new)], t=0.32)
            tags[k] = new
        self.tags, self.sx = tags, x

    # ---- "so technically, I got catfished by a watch"
    def catfished(self):
        w, six = self.w, self.six
        g = w.s.copy()
        for k, i in enumerate(six):
            self.put(g, i, PAIR_AT[0], PAIR_AT[1], PAIR, 1.0)
            g[i, [FX, FY]], g[i, Z] = 0.5, 1
            if k != 2:
                g[i, O] = 0
        w.top = [int(six[2])]
        (said, a), (was, b) = self.pair("it said", "COMEX", 0), self.pair("it was", "a normal Submariner", 1, DEEP)
        self.until(89.85)
        self.morph([(self.tags[2], b)], w.to(g, 1.1), FadeOut(*[t for n, t in enumerate(self.tags) if n != 2], run_time=0.3), Succession(Wait(0.6), FadeIn(said, a, was, run_time=0.45)), t=1.1)
        self.until(91.05)
        strike = Line(a.get_left() + LEFT * 0.1, a.get_right() + RIGHT * 0.1, color=WRONG, stroke_width=5)
        self.retitle("Catfished by a watch", Create(strike, run_time=0.5), t=0.85)
        self.push(END10, 1.02, PAIR_AT)
