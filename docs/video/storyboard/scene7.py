"""Scene 7: my own network goes, CLIP stays frozen, one small layer learns the borders. 54% becomes 66%, then 72%."""
from scipy.interpolate import PchipInterpolator

from scene6 import *

DATA7 = json.loads((A / "scene7.json").read_text("utf8"))
FAMS = ("daytona", "submariner", "datejust")
CHAIN_Y = 0.55
BOX_X = [(-2.5 + i) * PITCH for i in range(6)]
WEB_U, SHOP_COLS = 0.89, 5
WEB_TOP = 2.23
# the machine: photo, CLIP, numbers
MACH_Y, PHOTO_U, CLIP_W, CLIP_H = -0.35, 3.3, 2.9, 3.3
CLIP_X, NUM_X, SIDE_X = 0.0, 3.35, 1.85
SPREAD, DEEPNESS = 63, 20  # page units per unit of CLIP's space, on the wall of families and towards the banana
SPACE_U = 0.62
RIGHT_66, SMALL_U = 88, 12.7 / 51
RIGHT_357 = 257
MINE_N, LAYER_N = 4025482, 7182  # trained numbers: EfficientNet-B0 with 14 classes, one layer from 512 numbers to 14 families
SQ = 3.6
EFF_X, NEW_X, GROUND = 0.6, L, -1.6

# the camera of the 3D part: time -> turn, tilt (degrees), zoom, target (x, y, depth), place on the page
CAMERA = np.array([
    # t      turn  tilt zoom   x    y    d     px    py
    (30.0, -38, 16, 0.95, 0.0, 0.0, 0.0, 0.0, -0.95),
    (33.8, -26, 15, 0.95, 0.0, 0.0, 0.0, 0.0, -0.95),
    (37.4, -9, 12, 0.98, 0.0, 0.0, 0.0, 0.0, -0.95),
    (43.0, 9, 11, 1.0, 0.0, 0.0, 0.0, 0.0, -0.95),
    (46.3, 64, 15, 0.45, 0.0, 0.0, 10.0, 1.2, -0.8),
    (48.7, 68, 15, 0.42, 0.0, 0.0, 10.0, 1.2, -0.8),
    (51.8, 6, 9, 0.99, 0.0, 0.0, 0.0, 0.0, -0.95),
    (56.0, -5, 8, 1.03, 0.0, 0.0, 0.0, 0.0, -0.95)])
_cam = PchipInterpolator(CAMERA[:, 0], CAMERA[:, 1:])
DIST = 15.0


def project(p, t):
    """World points (across, up, away) to the page at time t. Gives place, size factor and distance."""
    turn, tilt, zoom, tx, ty, td, px, py = _cam(np.clip(t, CAMERA[0, 0], CAMERA[-1, 0]))
    q = np.atleast_2d(np.asarray(p, float)) - (tx, ty, td)
    a, b = turn * DEGREES, tilt * DEGREES
    x, away = q[:, 0] * np.cos(a) + q[:, 2] * np.sin(a), -q[:, 0] * np.sin(a) + q[:, 2] * np.cos(a)
    y, d = q[:, 1] * np.cos(b) + away * np.sin(b), away * np.cos(b) - q[:, 1] * np.sin(b)
    k = zoom * DIST / np.maximum(DIST + d, 1.0)
    return np.column_stack([px + k * x, py + k * y]), k, d


def world(xyz):
    x, y, z = np.asarray(xyz, float).T
    return np.column_stack([np.atleast_1d(x) * SPREAD, np.atleast_1d(y) * SPREAD, np.atleast_1d(z) * DEEPNESS])


def borders():
    """The point where the three families meet, and the end of each border, from the weights of the trained layer."""
    w, b = np.array(DATA7["plane"]["w"]), np.array(DATA7["plane"]["b"])
    c = np.linalg.solve(np.array([w[0] - w[1], w[0] - w[2]]), -np.array([b[0] - b[1], b[0] - b[2]]))
    ends = []
    for i, j, k in ((0, 1, 2), (0, 2, 1), (1, 2, 0)):
        d = np.array([-(w[i] - w[j])[1], (w[i] - w[j])[0]])
        d /= np.linalg.norm(d)
        if d @ (w[k] - w[i]) > 0:
            d = -d
        ends.append(d)
    return c * SPREAD, np.array(ends)


FLOOR = -2.7


class Space(Stage):
    """A stage that can also show its photos as points in space, with a floor, shadows and the borders of the small layer."""
    ids, P, t = (), None, 0.0
    floor, wall, solid = 0.0, 0.0, 1.0  # how much of the floor and of the borders is there
    order = None

    def pose(self, t, P, o, size):
        q, k, d = project(P, t)
        self.t, self.P = t, P
        r = np.array(self.ids)
        self.s[r, X], self.s[r, Y] = q.T
        self.s[r, W] = self.s[r, H] = size * k
        self.s[r, O] = o
        self.order = [int(i) for i in r[np.argsort(-d)]]

    def px(self, q):
        return np.round((np.column_stack([q[:, 0] - self.x0, self.y0 - q[:, 1]]) * self.u) * 16).astype(np.int32)

    def under(self, rgb):
        if self.floor < 0.01:
            return
        lay = rgb.copy()
        col = tuple(int(RULE[i:i + 2], 16) for i in (1, 3, 5))
        width = max(1, round(1.6 * self.u / 90))

        def line(a, b):
            n = 24
            pts = np.array(a) + np.linspace(0, 1, n)[:, None] * (np.array(b) - np.array(a))
            q, k, d = project(pts, self.t)
            q = self.px(q[d > -DIST + 3])
            cv2.polylines(lay, [q.reshape(-1, 1, 2)], False, col, width, cv2.LINE_AA, 4)
        for x in np.arange(-6, 6.1, 1.5):
            line((x, FLOOR, -4.5), (x, FLOOR, 21))
        for z in np.arange(-4.5, 21.1, 1.5):
            line((-6, FLOOR, z), (6, FLOOR, z))
        rgb += (lay - rgb) * 0.75 * self.floor
        lay = rgb.copy()
        foot = self.P.copy()
        foot[:, 1] = FLOOR
        q, k, _ = project(foot, self.t)
        o = self.s[np.array(self.ids), O]
        for p, kk, oo in zip(self.px(q), k, o):
            if oo > 0.02:
                cv2.ellipse(lay, tuple(int(v) for v in p), (int(0.2 * kk * self.u * 16), int(0.055 * kk * self.u * 16)), 0, 0, 360, tuple(CREAM * 255 * (1 - 0.12 * oo)), -1, cv2.LINE_AA, 4)
        rgb += (lay - rgb) * self.floor

    def over(self, rgb):
        """The borders: gold lines, each with a see-through plane so the turn of the camera shows that they cut the space."""
        if self.wall < 0.004 or self.solid < 0.01:
            return
        gold = tuple(int(GILT[i:i + 2], 16) for i in (1, 3, 5))
        c, ends = borders()
        top = int((self.y0 - 2.3) * self.u)  # nothing runs through the title
        for z0, z1, o in ((-2.6, 3.0, 0.16), (0, 0, 1.0)):
            lay = rgb.copy()
            for d in ends:
                e = c + d * 9 * self.wall
                if z0 == z1:
                    q = project([(*c, 0), (*e, 0)], self.t)[0]
                    cv2.polylines(lay, [self.px(q).reshape(-1, 1, 2)], False, gold, max(2, round(5 * self.u / 90)), cv2.LINE_AA, 4)
                else:
                    q = project([(*c, z0), (*e, z0), (*e, z1), (*c, z1)], self.t)[0]
                    cv2.fillPoly(lay, [self.px(q).reshape(-1, 1, 2)], gold, cv2.LINE_AA, 4)
            rgb[top:] += (lay[top:] - rgb[top:]) * o * self.solid

    def draw(self):
        rgb = np.empty((self.size[1], self.size[0], 3), np.float32)
        rgb[:] = CREAM * 255
        a = np.zeros((*rgb.shape[:2], 1), np.float32)
        self.under(rgb)
        last = list(self.top) if self.order is None else self.order
        skip = set(last)
        for i in [i for i in range(len(self.s)) if i not in skip] + last:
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
        self.over(rgb)
        self.pixel_array = np.dstack([(rgb + 0.5).clip(0, 255).astype(np.uint8), np.full(rgb.shape[:2], 255, np.uint8)])
        return self


def load(p, n):
    return np.asarray(Image.open(p).convert("RGB").resize((n, n), Image.LANCZOS))


def flat(c, n=8):
    return np.full((n, n, 3), [int(c[i:i + 2], 16) for i in (1, 3, 5)], np.uint8)


class Scene7(Scene6):
    n = 7

    def construct(self):
        self.last_picture()
        self.already()
        self.internet()
        self.one_shop()
        self.throw_away()
        self.keep()
        self.small_layer()
        self.numbers()
        self.position()
        self.alike()
        self.sides()
        self.banana()
        self.learn_borders()
        self.sixty_six()
        self.barely()
        self.real_photos()
        self.harder()

    # ---- the last picture of scene 6
    def last_picture(self):
        photos = [load(A / t, 200) for t in DATA6["tiles"]] + [load(A / f"s6/real_{i:03d}.jpg", 200) for i in EXTRA]
        self.wall = [int(i) for i in np.random.default_rng(21).permutation(133)]  # scene 6 shuffles the same way
        where = {Path(t).stem: i for i, t in enumerate(DATA6["tiles"])}
        hero = view(0, 340, (595, 341), 560)
        self.hero = 133
        web = [load(p, 160) for p in sorted((A / "s7").glob("web_*.jpg")) if p.stem[4:] not in ("018", "027", "043")]  # not photos: a screenshot, a drawing, a map
        web = [web[i] for i in np.random.default_rng(3).permutation(len(web))]
        ids = [k for k in tiles() if k in set(DATA5["train"])][:133]
        shop = [cutout(np.asarray(shop_photo(k).resize((160, 160), Image.LANCZOS))) for k in ids]
        c = hero.shape[0] // 14
        patches = [hero[r * c:(r + 1) * c, q * c:(q + 1) * c] for r in range(14) for q in range(14)]
        ban = np.asarray(Image.open(A / "banana_cut.png").convert("RGBA"))
        side = max(ban.shape[:2])
        box = np.zeros((side, side, 4), np.uint8)
        y0, x0 = (side - ban.shape[0]) // 2, (side - ban.shape[1]) // 2
        box[y0:y0 + ban.shape[0], x0:x0 + ban.shape[1]] = ban
        box = cv2.resize(box, (400, 400), interpolation=cv2.INTER_AREA)
        squares = [flat(RULE)] * (357 - 133)
        parts = [photos, [hero], web, shop, patches, [box], squares]
        at_, spans = 0, []
        for p in parts:
            spans.append(np.arange(at_, at_ + len(p)))
            at_ += len(p)
        self.real_ids, _, self.web, self.shop, self.patches, self.ban, self.squares = spans
        self.ban = int(self.ban[0])
        self.w = w = Space([a for p in parts for a in p], [None] * at_)
        w.s[:, O] = 0
        u = self.u = 12.7 / 19
        for n, i in enumerate(self.wall):
            self.put(w.s, i, L + (n // 7 + 0.5) * u, 3.4 - (n % 7 + 0.5) * u, u * 0.96, 0.2 if n < RIGHT_2 else 1.0)
        self.delay = np.zeros(at_)
        for n, i in enumerate(self.wall):
            self.delay[i] = (n // 7) / 18
        # the points in space: 71 of these photos, then the photo that goes through CLIP, then the banana
        w.ids = tuple([where[p["tile"]] for p in DATA7["photos"]] + [self.hero, self.ban])
        self.place = world([p["xyz"] for p in DATA7["photos"]] + [DATA7["hero"], DATA7["banana"]])
        self.kind = np.array([p["family"] for p in DATA7["photos"]] + ["hero", "banana"])
        y = self.bar_y = 3.4 - 7 * u - 0.14
        self.edge = lambda k: L + k / 7 * u
        self.bars = VGroup(Line([L, y, 0], [self.edge(RIGHT_2), y, 0], color=DEEP, stroke_width=5), Line([self.edge(RIGHT_2), y, 0], [-L, y, 0], color=WRONG, stroke_width=5))
        self.num, self.lab = B(r"54\%", L, -2.95, BIG, DEEP, LEFT), B("after the fixes", L + 3.3, -2.95, NAME, MUTED, LEFT)
        self.wrong = B("61 still wrong", 0, -2.95, NAME, WRONG, LEFT).align_to([-L, 0, 0], RIGHT)
        self.add(w.draw(), self.bars, self.num, self.lab, self.wrong)

    # ---- the diagram of version one, as scene 3 left it
    def diagram(self):
        size = CELL
        rects = VGroup(*[Rectangle(width=size, height=size, color=DEEP, stroke_width=2.5).move_to([x, CHAIN_Y, 0]) for x in BOX_X])
        links = VGroup(*[Line([BOX_X[i] + size / 2, CHAIN_Y, 0], [BOX_X[i + 1] - size / 2, CHAIN_Y, 0], color=DEEP, stroke_width=2.5) for i in range(5)])
        shots = (view(0, 340, (595, 341)), view(0, 340, (595, 341)), view(32, 320), view(32, 212))
        thumbs = Group(*[pic(a, size * 0.97).move_to([x, CHAIN_Y, 0]) for a, x in zip(shots, BOX_X)])
        k = size / 0.76
        fam = VGroup(*[Line([0, -0.13 * i * k, 0], [w * k, -0.13 * i * k, 0], color=c, stroke_width=5) for i, (w, c) in enumerate(((0.1, RULE), (0.1, RULE), (0.5, GILT), (0.1, RULE), (0.1, RULE)))])
        var = VGroup(*[Line([0, -0.15 * i * k, 0], [w * k, -0.15 * i * k, 0], color=c, stroke_width=4) for i, (w, c) in enumerate(((0.46, RULE), (0.5, DEEP), (0.4, RULE)))])
        fam.move_to([BOX_X[4], CHAIN_Y, 0]), var.move_to([BOX_X[5], CHAIN_Y, 0])
        icons = VGroup(fam, var).scale(0.92)
        names = VGroup(*[B(s, x - size / 2, CHAIN_Y - size / 2 - 0.57, 44, INK, LEFT) for s, x in zip(("photo", "find", "rotate", "crop", "family", "variant"), BOX_X)])
        return rects, links, thumbs, icons, names

    # ---- "then I noticed that the website was already loading CLIP"
    def already(self):
        w = self.w
        self.rects, self.links, self.thumbs, self.icons, self.names = self.diagram()
        g, k = w.s.copy(), CELL / 12.7
        for i in self.wall:  # the whole wall becomes the photo cell
            g[i, X], g[i, Y] = BOX_X[0] + (g[i, X]) * k, CHAIN_Y + (g[i, Y] - 1.06) * k * 2.6
            g[i, [W, H]] *= k * 1.6
        fifty = B(r"54\%", BOX_X[4] - CELL / 2, CHAIN_Y - CELL / 2 - 1.75, NAME, GILT_INK, LEFT)
        self.eff = B("EfficientNet", BOX_X[4] - CELL / 2, CHAIN_Y - CELL / 2 - 1.13, 30, GILT_INK, LEFT)
        self.until(0.25)
        self.morph([(self.num, fifty)], w.to(g, 1.25), FadeOut(self.bars, self.lab, self.wrong, run_time=0.35),
                   Succession(Wait(0.45), LaggedStart(*[Create(r) for r in self.rects], lag_ratio=0.12, run_time=0.85)),
                   Succession(Wait(0.6), LaggedStart(*[Create(q) for q in self.links], lag_ratio=0.15, run_time=0.7)), t=1.2)
        self.fifty = fifty
        w.s[:, O] = 0
        self.add(self.thumbs[0])
        w.draw()
        self.play(LaggedStart(*[FadeIn(m, shift=RIGHT * 0.12) for m in (*self.thumbs[1:], *self.icons)], lag_ratio=0.12), FadeIn(self.names, self.eff), run_time=0.7)
        self.until(2.3)
        self.title = B("CLIP was already there", L, HEAD, TITLE, DEEP, LEFT)
        self.clip = B("CLIP", BOX_X[5] - CELL / 2, CHAIN_Y - CELL / 2 - 1.13, 30, DEEP, LEFT)
        self.play(FadeIn(self.title, shift=RIGHT * 0.15), run_time=0.45)
        self.until(3.0)
        self.play(self.rects[5].animate.set_stroke(DEEP, 7), FadeIn(self.clip, shift=DOWN * 0.12), run_time=0.45)

    @property
    def chain(self):
        return Group(self.rects, self.links, self.thumbs, self.icons, self.names, self.eff, self.fifty, self.clip)

    # ---- "which had learned from photos all over the internet": they pour out of the box
    def web_wall(self, g, dx=0.0):
        for n in range(16 * 7):
            x = -64 / 9 + (n % 16 + 0.5) * WEB_U + dx
            self.put(g, self.web[n], x, WEB_TOP - (n // 16 + 0.5) * WEB_U, WEB_U * 0.97)
        return g

    def internet(self):
        w = self.w
        box = np.array([BOX_X[5], CHAIN_Y])
        for i in self.web[:112]:
            self.put(w.s, i, *(box + np.random.default_rng(int(i)).uniform(-0.6, 0.6, 2)), 0.12, 0)
        g = self.web_wall(w.s.copy())
        far = np.hypot(g[:, X] - box[0], g[:, Y] - box[1]).clip(0, 13) / 13
        self.until(4.15)
        self.shown = [m for m in self.chain]
        self.retitle("All over the internet", w.to(g, 1.9, far, 0.45), FadeOut(self.chain, run_time=0.5), t=0.9)
        self.push(7.75, 1.012, (0, -0.8))

    # ---- "and not just from one shop"
    def one_shop(self):
        w = self.w
        g = self.web_wall(w.s.copy(), (SHOP_COLS + 0.55) * WEB_U)
        for n in range(SHOP_COLS * 7):
            i = self.shop[n]
            x, y = -64 / 9 + (n % SHOP_COLS + 0.5) * WEB_U, WEB_TOP - (n // SHOP_COLS + 0.5) * WEB_U
            self.put(w.s, i, x - 5.2, y, WEB_U, 1)
            self.put(g, i, x, y, WEB_U)
        x = -64 / 9 + (SHOP_COLS + 0.55) * WEB_U
        new = B("All over the internet", x, HEAD, TITLE, DEEP, LEFT)
        one = B("One shop", L, HEAD, TITLE, GILT_INK, LEFT)
        self.play(w.to(g, 1.05), self.title.animate(run_time=1.05, rate_func=SOFT).move_to(new), Succession(Wait(0.7), FadeIn(one, run_time=0.35)))
        self.one = one

    # ---- "what if I threw away the network I trained"
    def throw_away(self):
        w = self.w
        g = w.s.copy()
        for ids, x in ((self.web[:112], BOX_X[5]), (self.shop[:35], BOX_X[4])):
            c = g[ids][:, [X, Y]].mean(0)
            g[ids, X], g[ids, Y] = x + (g[ids, X] - c[0]) * 0.1, CHAIN_Y + (g[ids, Y] - c[1]) * 0.2
            g[ids, W] = g[ids, H] = 0.1
            g[ids, O] = 0.0
        self.until(9.75)
        title = B("Throw away my network", L, HEAD, TITLE, DEEP, LEFT)
        self.play(FadeOut(self.title, self.one, run_time=0.3), w.to(g, 1.1), Succession(Wait(0.45), FadeIn(self.chain, run_time=0.65)))
        w.s[:, O] = 0
        w.draw()
        self.title = title
        self.until(11.45)
        self.play(FadeIn(title, shift=RIGHT * 0.15), run_time=0.4)
        out = VGroup(self.rects[4], self.icons[0], self.names[4], self.eff, self.fifty)
        self.until(12.1)
        self.play(out.animate.shift(UP * 0.35).rotate(4 * DEGREES), run_time=0.35, rate_func=SOFT)
        self.play(out.animate.shift(DOWN * 8 + RIGHT * 0.8).rotate(-50 * DEGREES), run_time=0.85, rate_func=rate_functions.ease_in_quad)
        self.remove(out)

    # ---- "kept CLIP frozen": the box grows into the machine of the next minute
    def bars_at(self, t, calm=0.0):
        """Twelve layers of CLIP, moving until they are frozen."""
        g = VGroup()
        for i in range(12):
            h = 1.55 + 0.5 * np.sin(1.3 * i + 0.4) + (1 - calm) * 0.5 * np.sin(9 * t + 1.9 * i)
            x = CLIP_X - CLIP_W / 2 + 0.36 + i * (CLIP_W - 0.72) / 11
            g.add(Line([x, MACH_Y - h / 2, 0], [x, MACH_Y + h / 2, 0], stroke_width=7, color=interpolate_color(ManimColor(DEEP), ManimColor("#9FB3AA"), calm)))
        return g

    def keep(self):
        self.big = pic(view(0, 340, (595, 341)), PHOTO_U).move_to([L + PHOTO_U / 2, MACH_Y, 0])
        frame = Rectangle(width=CLIP_W, height=CLIP_H, color=DEEP, stroke_width=5).set_fill(BG, 1).move_to([CLIP_X, MACH_Y, 0])
        wire = Line([L + PHOTO_U, MACH_Y, 0], [CLIP_X - CLIP_W / 2, MACH_Y, 0], color=DEEP, stroke_width=2.5)
        name = B("CLIP", CLIP_X - CLIP_W / 2, MACH_Y - CLIP_H / 2 - 0.62, NAME, DEEP, LEFT)
        gone = Group(self.rects[1:4], self.links[1:], self.thumbs[1:], self.icons[1], self.names)
        self.rects[5].set_fill(BG, 1)
        cells = Group(self.rects[0], self.thumbs[0])
        self.until(13.5)
        layers = self.bars_at(14.3).set_z_index(2)
        self.retitle("Keep CLIP, frozen", FadeOut(gone, run_time=0.35), ReplacementTransform(self.rects[5], frame), ReplacementTransform(self.links[0], wire), FadeOut(self.rects[0], run_time=0.3),
                     Transform(self.thumbs[0], self.big), ReplacementTransform(self.clip, name), Succession(Wait(0.5), FadeIn(layers, run_time=0.35)), t=0.85)
        self.remove(cells, self.thumbs[0])
        self.add(self.big)
        t0 = self.renderer.time
        self.play(UpdateFromAlphaFunc(layers, lambda m, a: m.become(self.bars_at(t0 + a * 0.75, SOFT(np.clip(a * 1.6 - 0.6, 0, 1)))).set_z_index(2)), run_time=0.75, rate_func=linear)
        self.frame, self.wire, self.name, self.layers = frame, wire, name, layers

    # ---- "and only trained a small layer on top"
    def small_layer(self):
        y = MACH_Y + CLIP_H / 2 + 0.17
        self.slab = Rectangle(width=CLIP_W, height=0.2, stroke_width=0).set_fill(GILT, 1).move_to([CLIP_X, y, 0])
        self.side = VGroup(B("trained by me", SIDE_X, y - 0.12, NAME, GILT_INK, LEFT), B("does not change", SIDE_X, MACH_Y - 0.12, NAME, MUTED, LEFT))
        self.until(15.2)
        self.play(FadeIn(self.side[1], shift=RIGHT * 0.15), run_time=0.35)
        self.until(15.75)
        self.retitle("Train one small layer", t=0.8)
        self.slab.shift(UP * 0.9).set_opacity(0)
        self.play(self.slab.animate.shift(DOWN * 0.9).set_opacity(1), run_time=0.6, rate_func=rate_functions.ease_out_bounce)
        self.play(FadeIn(self.side[0], shift=RIGHT * 0.15), run_time=0.35)

    # ---- "CLIP technically turns a photo into a long list of numbers, vectors, called an embedding"
    def numbers(self):
        w = self.w
        self.until(19.0)
        self.retitle("Why that can work", FadeOut(self.side, run_time=0.35), self.slab.animate.set_opacity(0.3), t=0.75)
        c = PHOTO_U / 14
        for n, i in enumerate(self.patches):
            self.put(w.s, i, L + (n % 14 + 0.5) * c, MACH_Y + PHOTO_U / 2 - (n // 14 + 0.5) * c, c, 1)
        self.until(19.85)
        self.play(self.wave(1.0))
        self.until(20.9)
        # the photo comes apart into 14 x 14 pieces, which is how CLIP reads it
        g = w.s.copy()
        for n, i in enumerate(self.patches):
            g[i, X] += (n % 14 - 6.5) * 0.035
            g[i, Y] -= (n // 14 - 6.5) * 0.035
        w.draw()
        self.remove(self.big)
        self.play(w.to(g, 0.7))
        g = w.s.copy()
        order = np.zeros(len(g))
        for n, i in enumerate(self.patches):
            g[i, X] = CLIP_X - 0.6
            g[i, Y] = MACH_Y + (g[i, Y] - MACH_Y) * 0.35
            order[i] = 1 - (n % 14) / 13 * 0.8 - np.random.default_rng(n).uniform(0, 0.2)
        ghost = self.big
        dim_ = ImageMobject(ghost.pixel_array).set_opacity(0.25)
        dim_.height = PHOTO_U
        dim_.move_to(ghost)
        self.until(21.95)
        self.play(w.to(g, 1.6, order, 0.6), Succession(Wait(0.7), self.wave(1.2)))
        w.s[self.patches, O] = 0
        w.draw()
        # the numbers come out: a column longer than the page
        vals = DATA7["numbers"]
        self.pitch = pitch = 0.5
        col = VGroup(*[Tex(f"${v:+.3f}$", font_size=36, color=INK) for v in vals[:46]])
        for i, q in enumerate(col):
            q.move_to([NUM_X, 0, 0]).align_to([NUM_X + 0.55, 0, 0], RIGHT).set_y(-4.3 - i * pitch)
        wire = Line([CLIP_X + CLIP_W / 2, MACH_Y, 0], [NUM_X - 0.95, MACH_Y, 0], color=DEEP, stroke_width=2.5)
        count = B("512 numbers", NUM_X + 1.0, MACH_Y - 0.1, BODY, MUTED, LEFT)
        self.play(Create(wire), run_time=0.2)
        self.add(col)
        self.retitle("A long list of numbers", col.animate(run_time=1.9, rate_func=rate_functions.ease_out_cubic).shift(UP * 14.3), Succession(Wait(0.9), FadeIn(count, shift=RIGHT * 0.15, run_time=0.4)), t=0.8)
        self.col, self.count, self.out = col, count, wire
        # "vectors", "embedding": the list keeps creeping while its name changes
        creep = lambda t: col.animate(run_time=max(t, 0.05), rate_func=linear).shift(UP * 0.16 * max(t, 0.05))
        self.play(creep(26.55 - self.renderer.time))
        self.retitle("A vector", creep(0.7), t=0.7)
        self.play(creep(28.3 - self.renderer.time))
        self.retitle("An embedding", creep(0.8), t=0.8)
        self.play(creep(30.0 - self.renderer.time))

    def wave(self, t):
        """A pulse runs through the frozen layers from left to right."""
        pale, dark = ManimColor("#9FB3AA"), ManimColor(DEEP)

        def go(m, a):
            for i, q in enumerate(m):
                q.set_color(interpolate_color(pale, dark, float(np.exp(-((a * 1.5 - 0.25 - i / 11) / 0.14) ** 2))))
        return UpdateFromAlphaFunc(self.layers, go, run_time=t, rate_func=linear)

    # ---- the 3D part: every play covers its time, because the camera never stops
    def fly(self, t, *more, P=None, o=None, floor=None, wall=None, size=None, order=None, spread=0.0):
        w, T0 = self.w, self.renderer.time
        P0, o0, f0, w0, s0 = w.P.copy(), w.s[list(w.ids), O].copy(), w.floor, w.wall, self.size.copy()
        P1, o1 = P0 if P is None else P, o0 if o is None else o
        f1, w1, s1 = f0 if floor is None else floor, w0 if wall is None else wall, s0 if size is None else size
        wait = np.zeros(len(P0)) if order is None else np.asarray(order) * spread

        def go(m, a):
            k = np.array([SOFT(v) for v in np.clip((a - wait) / (1 - spread), 0, 1)])
            e = SOFT(a)
            m.floor, m.wall = f0 + (f1 - f0) * e, w0 + (w1 - w0) * e
            self.size = s0 + (s1 - s0) * k
            m.pose(T0 + a * t, P0 + (P1 - P0) * k[:, None], o0 + (o1 - o0) * k, self.size)
            m.draw()
        return UpdateFromAlphaFunc(w, go, run_time=t, rate_func=linear)

    def hold(self, end):
        t = end - self.renderer.time
        if t > 0.03:
            self.play(self.fly(t))

    def said(self, s, t, *more, color=DEEP, **kw):
        """A new title while the camera moves on."""
        self.retitle(s, self.fly(t, **kw), *more, color=color, t=min(0.8, t))

    # ---- "you can think of it as a position in space": the list shrinks to one point
    def position(self):
        w = self.w
        n = len(w.ids)
        w.s[:, O] = 0
        self.size = np.full(n, SPACE_U)
        self.size[-2] = 0.02
        rng = np.random.default_rng(5)
        start = self.place.copy()
        far = rng.normal(size=(n - 2, 3))
        far /= np.linalg.norm(far, axis=1, keepdims=True)
        start[:-2] = far * [13, 9, 6]
        w.pose(self.renderer.time, start, np.zeros(n), self.size)
        seen = [q for q in self.col if abs(q.get_y()) < 4.2]
        self.remove(self.col)
        self.add(*seen)
        self.play(self.fly(0.6, floor=0.6), FadeOut(self.frame, self.layers, self.name, self.slab, self.wire, self.out, self.count, run_time=0.45))
        q = project(self.place[-2:-1], 31.9)[0][0]
        dot = Dot([*q, 0], 0.09, color=DEEP)
        self.said("A position in space", 1.35, LaggedStart(*[m.animate(rate_func=rate_functions.ease_in_cubic).scale(0.05).move_to(dot) for m in seen], lag_ratio=0.03, run_time=1.25),
                  Succession(Wait(0.95), FadeIn(dot, run_time=0.3)), floor=1.0)
        self.remove(*seen, dot)
        o, size = np.zeros(n), self.size.copy()
        o[-2], size[-2] = 1, SPACE_U * 1.7
        w.s[self.hero, O] = 1
        self.play(self.fly(0.7, o=o, size=size))
        self.hold(33.85)

    # ---- "photos that look alike land close together"
    def alike(self):
        n = len(self.kind)
        o = np.ones(n)
        o[-1] = 0
        order = np.random.default_rng(8).permutation(n) / n
        self.w.s[list(self.w.ids[:-2]), O] = 0
        size = np.full(n, SPACE_U)
        self.said("Look alike, land close", 2.7, P=self.place, o=o, size=size, order=order, spread=0.5)

    # ---- "the Daytonas on this side, the Submariners on that side"
    def only(self, *fams, rest=0.14):
        o = np.array([1.0 if k in fams or (k == "hero" and "daytona" in fams) else rest for k in self.kind])
        o[-1] = 0
        return o

    def sides(self):
        self.lab_d = B("Daytona", 3.5, -2.2, NAME, DEEP, LEFT)
        self.lab_s = B("Submariner", -3.6, -2.2, NAME, DEEP, RIGHT)
        self.hold(37.35)
        self.play(self.fly(0.7, o=self.only("daytona")), FadeIn(self.lab_d, shift=LEFT * 0.15, run_time=0.45))
        self.hold(40.35)
        self.play(self.fly(0.7, o=self.only("submariner")), FadeIn(self.lab_s, shift=RIGHT * 0.15, run_time=0.45), self.lab_d.animate(run_time=0.5).set_opacity(0.35))
        self.hold(42.55)
        self.play(self.fly(0.6, o=self.only(*FAMS)), FadeOut(self.lab_d, self.lab_s, run_time=0.4))

    # ---- "something like a banana ends up very, very far": the camera walks round and finds it
    def banana(self):
        o, size = np.ones(len(self.kind)), self.size.copy()
        size[-1] = self.size[-1] = 2.6
        self.play(self.fly(0.9, o=o, size=size))
        self.said("Very, very far away", 2.0)
        self.hold(48.75)

    # ---- "my small layer only has to learn where to draw the borders"
    def learn_borders(self):
        o = np.ones(len(self.kind))
        o[-1] = 0
        self.said("The hard work is done", 1.1)
        self.play(self.fly(1.2, o=o))
        self.hold(51.6)
        slab = Rectangle(width=CLIP_W, height=0.2, stroke_width=0).set_fill(GILT, 1).move_to([L + CLIP_W / 2, 2.12, 0])
        self.said("My small layer", 0.9, Succession(Wait(0.2), GrowFromEdge(slab, LEFT, run_time=0.6)), color=GILT_INK)
        self.hold(53.6)
        c = project([(*borders()[0], 0)], 54.3)[0][0]
        self.said("It draws the borders", 0.8, slab.animate(rate_func=rate_functions.ease_in_cubic, run_time=0.75).stretch_to_fit_width(0.1).stretch_to_fit_height(0.1).move_to([*c, 0]), color=GILT_INK)
        self.remove(slab)
        names = VGroup(self.lab_s.set_opacity(1), self.lab_d.set_opacity(1), B("Datejust", 2.15, 1.75, NAME, DEEP, LEFT))
        self.play(self.fly(1.05, wall=1.0), FadeIn(names, run_time=0.6))
        self.hold(55.95)
        self.three = names

    # ---- "it scored 66%, against 54 for the network I had trained myself"
    def sixty_six(self):
        w, u = self.w, self.u
        g = w.s.copy()
        for n, i in enumerate(self.wall):
            x, y = L + (n // 7 + 0.5) * u, 3.4 - (n % 7 + 0.5) * u
            if w.s[i, O] < 0.05:
                self.put(w.s, i, x, y - 6, u * 0.96, 0)
            self.put(g, i, x, y, u * 0.96)
        g[self.hero, O] = 0
        w.order = None
        move = w.to(g, 1.25, self.delay, 0.3)
        inner = move.update_function

        def go(m, a):
            m.solid = m.floor = max(0.0, 1 - a * 2.5)
            inner(m, a)
        move.update_function = go
        self.play(move, FadeOut(self.title, self.three, run_time=0.35))
        w.floor = w.wall = 0.0

        def light(k):
            g = w.s.copy()
            for n, i in enumerate(self.wall):
                g[i, O] = 1.0 if n < k else 0.2
            return g
        y, foot = self.bar_y, -2.95
        num, lab = B(r"66\%", L, foot, BIG, DEEP, LEFT), B("CLIP and my small layer", L + 3.3, foot, NAME, MUTED, LEFT)
        bar = Line([L, y, 0], [self.edge(RIGHT_66), y, 0], color=DEEP, stroke_width=5)
        rest = Line([self.edge(RIGHT_66), y, 0], [-L, y, 0], color=RULE, stroke_width=5)
        self.play(w.to(light(RIGHT_66), 1.0, self.delay, 0.6), Create(bar, run_time=0.9), Succession(Wait(0.6), FadeIn(rest, run_time=0.4)), FadeIn(num, shift=UP * 0.2, run_time=0.5), Succession(Wait(0.3), FadeIn(lab, shift=RIGHT * 0.15, run_time=0.4)))
        old = Line([L, y - 0.17, 0], [self.edge(RIGHT_2), y - 0.17, 0], color=GILT, stroke_width=5)
        n54 = B(r"54\%", self.edge(RIGHT_2) + 0.15, y - 0.45, BODY, GILT_INK, LEFT)
        l54 = B("the network I trained myself", n54.get_right()[0] + 0.2, y - 0.45, BODY, GILT_INK, LEFT)
        self.until(59.2)
        self.play(Create(old, run_time=0.8), Succession(Wait(0.45), FadeIn(n54, run_time=0.35)))
        self.until(60.9)
        self.play(FadeIn(l54, shift=RIGHT * 0.15), run_time=0.4)
        self.num, self.lab, self.bars, self.n54, self.l54 = num, lab, VGroup(bar, rest, old), n54, l54

    # ---- "a model I had barely trained beat the one I had put all my effort into"
    def barely(self):
        w = self.w
        small = SQ * np.sqrt(LAYER_N / MINE_N)
        g = w.s.copy()
        g[:, O] = 0
        bottom = GROUND
        tiny = Square(small, stroke_width=0).set_fill(GILT, 1).move_to([NEW_X + small / 2, bottom + small / 2, 0])
        num = B(r"66\%", NEW_X, bottom - 0.95, TITLE, DEEP, LEFT)
        lab = B("7,000 numbers trained", NEW_X, bottom - 1.5, BODY, MUTED, LEFT)
        n54 = B(r"54\%", EFF_X, bottom - 0.95, TITLE, DEEP, LEFT)
        l54 = B("4,000,000 numbers trained", EFF_X, bottom - 1.5, BODY, MUTED, LEFT)
        self.title = B("Barely trained", L, HEAD, TITLE, DEEP, LEFT)
        self.until(63.35)
        self.morph([(self.num, num), (self.lab, lab)], w.to(g, 0.5), FadeOut(self.n54, self.l54, run_time=0.3), ReplacementTransform(self.bars, tiny), t=0.95)
        self.play(FadeIn(self.title, shift=RIGHT * 0.15), run_time=0.4)
        full = Square(SQ, stroke_width=0).set_fill(GILT, 1).move_to([EFF_X + SQ / 2, bottom + SQ / 2, 0])
        seed = tiny.copy().move_to([EFF_X + small / 2, bottom + small / 2, 0])
        self.until(65.9)
        self.play(FadeIn(seed, n54, l54), run_time=0.3)
        self.play(Transform(seed, full), run_time=1.9, rate_func=rate_functions.ease_in_out_sine)
        self.until(68.6)
        self.retitle("Against all my effort", t=0.8)
        # "because it had already seen the real world": CLIP's photos rise under the small layer
        u, picks = SQ / 5, self.web[-25:]
        g = w.s.copy()
        for n, i in enumerate(picks):
            x, y = NEW_X + (n % 5 + 0.5) * u, bottom + (4 - n // 5 + 0.5) * u
            self.put(w.s, i, x, bottom - 4.2 - (n // 5) * u, u * 0.97, 1)
            self.put(g, i, x, y, u * 0.97)
        # the photos are hidden below the ground line until they pass it
        shade = Rectangle(width=SQ + 0.4, height=4.4, stroke_width=0).set_fill(BG, 1).move_to([NEW_X + SQ / 2, bottom - 2.2, 0])
        for n, i in enumerate(picks):
            w.s[i, Y] = g[i, Y] - SQ - 0.02
        self.until(70.75)
        self.add(shade, num, lab)
        up = tiny.animate(run_time=1.5, rate_func=SOFT).shift(UP * SQ)
        self.retitle("It had seen the real world", w.to(g, 1.5), up, t=0.85)
        self.remove(shade)
        self.seen, self.sq = picks, Group(seed, tiny, n54, l54, lab)
        self.num = num

    # ---- "then I added some real photos to the training"
    def real_photos(self):
        w, u = self.w, self.u
        g = w.s.copy()
        g[self.seen, O] = 0
        ids = [int(i) for i in self.shop[:133]]
        n_all = len(ids)
        delay = np.zeros(len(g))
        rng = np.random.default_rng(12)
        spots = [int(q) for q in rng.permutation(n_all)[:22]]
        for n, i in enumerate(ids):
            x, y = L + (n // 7 + 0.5) * u, 2.2 - (n % 7 + 0.5) * u
            self.put(w.s, i, x, y - 7, u, 1)
            self.put(g, i, x, y, u)
            delay[i] = n // 7 / 18
        num = B(r"66\%", L, -3.3, TITLE, DEEP, LEFT)
        self.until(74.35)
        self.retitle("Add some real photos", w.to(g, 1.1, delay, 0.3), FadeOut(self.sq, run_time=0.3), ReplacementTransform(self.num, num), t=0.8)
        self.num = num
        g, order = w.s.copy(), np.zeros(len(g))
        new = self.wall[:22]
        w.top = [int(i) for i in new]
        for k, (q, i) in enumerate(zip(spots, new)):
            self.put(w.s, i, 7.8 + rng.uniform(0, 1), g[ids[q], Y] + rng.uniform(-1, 1), u, 1)
            self.put(g, i, g[ids[q], X], g[ids[q], Y], u * 0.96)
            g[ids[q], O] = 0
            order[i] = order[ids[q]] = k / 21
        self.play(w.to(g, 1.45, order, 0.55))

    # ---- "on a bigger, harder test, the score settled at around 72"
    def harder(self):
        w, u = self.w, SMALL_U
        top = 1.35
        g = w.s.copy()
        g[self.shop, O] = 0
        g[self.shop, Y] -= 1.5
        order = np.zeros(len(g))
        cells = [int(i) for i in self.wall] + [int(i) for i in self.squares]
        spot = lambda n: (L + (n // 7 + 0.5) * u, top - (n % 7 + 0.5) * u)
        for n, i in enumerate(cells):
            if w.s[i, O] < 0.05:
                self.put(w.s, i, spot(n)[0], spot(n)[1] - 0.5, u * 0.5, 0)
            self.put(g, i, *spot(n), u * 0.9)
            order[i] = n / 356
        self.until(77.5)
        foot = -2.6
        n1, l1 = B("357", L, foot, BIG, DEEP, LEFT), B("real photos", L + 3.3, foot, NAME, MUTED, LEFT)
        self.retitle("A bigger, harder test", w.to(g, 1.9, order, 0.6), FadeOut(self.num, run_time=0.3), Succession(Wait(1.1), FadeIn(n1, l1, shift=UP * 0.15, run_time=0.5)), t=0.9)
        green, grey = flat(DEEP), flat(RULE)
        for n, i in enumerate(cells):
            w.real[i] = green if n < RIGHT_357 else grey
        g = w.s.copy()
        g[cells, MIX] = 1
        self.until(80.0)
        self.play(w.to(g, 1.3, order, 0.6))
        self.until(81.2)
        self.morph([(n1, B(r"72\%", L, foot, BIG, DEEP, LEFT)), (l1, B("of 357 real photos", L + 3.3, foot, NAME, MUTED, LEFT))], t=0.8)
        self.until(83.54)
