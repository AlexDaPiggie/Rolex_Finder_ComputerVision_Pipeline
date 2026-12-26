"""One still per layout of the video. Render them with render_stills.py.

Everything on screen is a real photo or a real number from the project, except: which tiles are marked right or wrong
in S04, and the bars of the old classifier in S03.
"""
import json

from PIL import ImageOps

from style import *

RNG = np.random.default_rng(4)
PANDA = json.loads((A / "panda.json").read_text())
TILES = sorted((A / "tiles").glob("*.jpg"))
CARS = json.loads((A / "nowatch.json").read_text())


def faded(path, amount=0.62):
    g = np.asarray(ImageOps.grayscale(Image.open(path)).convert("RGB"), float)
    return (g * (1 - amount) + np.array([246, 242, 232]) * amount).astype(np.uint8)


class S00Street(Scene):
    def construct(self):
        im = ImageMobject(str(A / "street.jpg"))
        im.width = 14.3
        self.add(im.move_to([0, -0.1, 0]))
        c = at(im, 0.572, 0.452)
        self.add(ring(c, 1.75, GILT, 8))
        brand = at(im, 0.62, 0.41)
        self.add(VMobject(color=INK, stroke_width=3).set_points_as_corners([brand, [2.85, 2.75, 0], [3.2, 2.75, 0]]), Dot(brand, 0.07, color=GILT))
        self.add(B("Rolex", 3.35, 2.6, 52, INK, LEFT))
        self.add(B("model?", 3.35, 1.75, 52, WRONG, LEFT), B("reference?", 3.35, 0.95, 52, WRONG, LEFT))


class S01Demo(Scene):
    def construct(self):
        shot = ImageMobject(str(A / "demo.png"))
        shot.width = 14.23
        shot.move_to([0, 0, 0]).align_to([0, 4, 0], UP)
        self.add(shot)
        self.add(RoundedRectangle(corner_radius=0.1, width=3.4, height=0.58, color=GILT, stroke_width=7).move_to(at(shot, 0.443, 0.862)))


class S02Authors(Scene):
    def construct(self):
        self.add(T("Rolex Finder", 72, DEEP).move_to([0, 3.3, 0]))
        shot = photo("demo.png", 3.5, DEEP).move_to([0, 0.55, 0])
        self.add(shot)
        for s, f, n, a, b in ((-1, "phong.jpg", "Phong Nguyen", "the machine learning", "the design in Figma"),
                              (1, "huy.jpg", "Huy Phan", "the website", "built from that design")):
            p = photo(f, 3.5, DEEP).move_to([s * 5.2, 0.55, 0])
            self.add(p, B(n, s * 5.2, -1.85, 42, DEEP), B(a, s * 5.2, -2.5, 30), B(b, s * 5.2, -2.95, 30, MUTED))
        im = shot[0]
        left = Rectangle(width=im.width * 0.31, height=3.5, color=GILT, stroke_width=6).move_to(at(im, 0.155, 0.5))
        right = Rectangle(width=im.width * 0.69, height=3.5, color=DEEP, stroke_width=6).move_to(at(im, 0.655, 0.5))
        self.add(right, left)
        for m, t, c in ((left, "you ask", GILT_INK), (right, "the model answers", DEEP)):
            x = m.get_center()[0]
            self.add(Line([x, -1.2, 0], [x, -1.5, 0], color=c, stroke_width=4), B(t, x, -1.9, 30, c))


class S03Chain(Scene):
    def construct(self):
        xs, h, y = [-5.75, -3.15, -0.55, 2.05], 2.3, 1.15
        for x, f in zip(xs, ("v1_photo", "v1_up", "v1_dial")):
            im = photo(f + ".jpg", h, RULE).move_to([x, y, 0])
            self.add(im)
        src = [m for m in self.mobjects][0][0]
        self.add(Rectangle(width=1.4, height=1.4, color=GILT, stroke_width=6).move_to(at(src, 0.417, 0.487)))
        self.add(CurvedArrow([-3.75, 2.45, 0], [-2.55, 2.45, 0], angle=-1.1, color=GILT, stroke_width=5))
        self.add(ring([xs[2], y, 0], 1.12))
        for i, (n, v) in enumerate((("GMT-Master", 1.0), ("Submariner", 0.32), ("Explorer", 0.16), ("Datejust", 0.07))):
            yy = y + 0.85 - i * 0.56
            self.add(B(n, xs[3] - 0.98, yy, 24, INK if i == 0 else MUTED, LEFT),
                     Rectangle(width=2.0 * v, height=0.13, stroke_width=0).set_fill(GILT if i == 0 else RULE, 1).move_to([xs[3] - 0.98 + v, yy - 0.17, 0]))
        for i, t in enumerate(("black and gold bezel", "red and blue bezel", "blue and black bezel")):
            yy = y + 0.6 - i * 0.62
            self.add(B(f"``{t}''", 3.55, yy, 25, INK if i == 0 else MUTED, LEFT))
            if i == 0:
                self.add(Line([3.55, yy - 0.12, 0], [5.95, yy - 0.12, 0], color=GILT, stroke_width=5))
        for x, a, b, c in zip(xs + [4.75], ("find", "rotate", "crop", "family", "variant"),
                              ("Grounding DINO", "OpenCV", "OpenCV", "EfficientNet", "CLIP"), (DEEP, MUTED, MUTED, GILT_INK, DEEP)):
            self.add(B(a, x, -0.65, 40), B(b, x, -1.1, 27, c))
        for a, b in zip(xs, xs[1:] + [4.6]):
            self.add(Arrow([a + 1.17, y, 0], [b - (1.17 if b != 4.6 else 1.1), y, 0], color=GILT_INK, buff=0.0, stroke_width=4, max_tip_length_to_length_ratio=0.5) if b - a > 2.4 else VGroup())
        self.add(Line([-6.9, -1.75, 0], [6.9, -1.75, 0], color=RULE, stroke_width=2))
        self.add(B("99.2\\%", -5.25, -3.05, 104, DEEP), B("right, on my own", -3.4, -2.6, 32, INK, LEFT), B("test photos", -3.4, -3.05, 32, INK, LEFT))
        for x, a, b in ((1.95, "3", "neural networks"), (4.1, "1", "GPU"), (5.95, "40 s", "to wake up")):
            self.add(B(a, x, -2.7, 50), B(b, x, -3.2, 27, MUTED))


class S04RealWorld(Scene):
    def construct(self):
        order = RNG.permutation(len(TILES))[:73]
        right = set(RNG.choice(73, 24, replace=False).tolist())
        s = 0.92
        for k, t in enumerate(order):
            x, y = -6.45 + (k % 12) * s, 3.4 - (k // 12) * s
            if k in right:
                self.add(pic(Image.open(TILES[t]).convert("RGB"), s - 0.1, DEEP, 5).move_to([x, y, 0]))
            else:
                self.add(pic(faded(TILES[t], 0.55), s - 0.1).move_to([x, y, 0]), cross([x + 0.26, y - 0.26, 0], 0.09))
        self.add(B("73 real photos.", -5.4, -3.35, 40, INK, LEFT), B("24 right,", -1.7, -3.35, 40, DEEP, LEFT), B("49 wrong", 0.35, -3.35, 40, WRONG, LEFT))
        self.add(gauge(33, "real photos", color=WRONG, shop=99.2))


class S05aLeak(Scene):
    def construct(self):
        a, b = photo("dj_1.jpg", 3.05, DEEP).move_to([-4.0, 1.3, 0]), photo("dj_2.jpg", 3.05, WRONG).move_to([2.35, 1.3, 0])
        self.add(a, b, B("in training", -4.0, 3.1, 38, DEEP), B("in the test", 2.35, 3.1, 38, WRONG))
        for (p, q), t, y in ((((0.37, 0.33), (0.42, 0.36)), "same crown", 0), (((0.375, 0.87), (0.42, 0.905)), "same bezel", 0), (((0.8, 0.63), (0.1, 0.685)), "same bracelet", 0)):
            u, v = at(a[0], *p), at(b[0], *q)
            self.add(Line(u, v, color=GILT, stroke_width=4), ring(u, 0.17, GILT, 4), ring(v, 0.17, GILT, 4))
            m = T(t, 25, INK).move_to((u + v) / 2).set_x(-0.82)
            self.add(BackgroundRectangle(m, color=BG, fill_opacity=1, buff=0.05), m)
        # 100 test photos as 100 graduations, as wide as the two pictures above
        x0, x1, y = a.get_left()[0] + 0.03, b.get_right()[0] - 0.03, -1.5
        step = (x1 - x0) / 99
        self.add(scale_ticks(100, lambda k: (np.array([x0 + k * step, y, 0]), UP), lambda k: GILT if k < 13 else None, major=1000, short=0.2))
        end = x0 + 12 * step
        self.add(VMobject(color=GILT_INK, stroke_width=3).set_points_as_corners([[x0, y - 0.32, 0], [x0, y - 0.45, 0], [end, y - 0.45, 0], [end, y - 0.32, 0]]))
        big = B("13\\%", x0, -3.05, 96, GILT_INK, LEFT)
        self.add(big, B("of the test photos had a twin in training", big.get_right()[0] + 0.35, -3.05, 38, INK, LEFT))
        self.add(gauge(33, "real photos", color=WRONG, shop=99.2))


class S05bGrouped(Scene):
    def construct(self):
        self.add(B("training", -3.55, 3.2, 40, DEEP), B("test", 2.75, 3.2, 40, WRONG), DashedLine([0.0, 3.5, 0], [0.0, -2.5, 0], color=MUTED, stroke_width=2.5))
        for names, x0, y, h, who in ((("gold_1", "gold_2", "gold_3", "gold_4"), -6.6, 1.55, 1.7, "one Daytona, 4 photos"), (("jub_1", "jub_2", "jub_3"), -6.6, -1.2, 1.7, "one Datejust, 3 photos"),
                                     (("dj_1", "dj_2", "dj_3"), 0.75, 0.25, 1.35, "one Datejust, 3 photos")):
            x, row = x0, Group()
            for n in names:
                im = Image.open(A / f"{n}.jpg").convert("RGB")
                im = ImageOps.fit(im, (int(im.height * (0.86 if h > 1.5 and len(names) == 4 else 0.99 if h > 1.5 else 0.93)), im.height))
                p = pic(im, h)
                p.move_to([x + p.width / 2, y, 0])
                x += p.width + 0.07
                row.add(p)
            box = Rectangle(width=row.width + 0.24, height=h + 0.24, color=GILT, stroke_width=6).move_to(row)
            self.add(row, box, B(who, box.get_left()[0], box.get_bottom()[1] - 0.4, 30, INK, LEFT))
        self.add(B("twins across the split", -6.65, -3.45, 34, INK, LEFT), B("13\\%", -2.1, -3.45, 44, WRONG, LEFT), Arrow([-1.0, -3.3, 0], [-0.1, -3.3, 0], color=INK, buff=0, stroke_width=4),
                 B("0.3\\%", 0.15, -3.45, 60, DEEP, LEFT))
        self.add(gauge(33, "real photos", color=WRONG, shop=99.2))


class S06Clean(Scene):
    def construct(self):
        for i, (x, n) in enumerate(zip((-5.45, -2.65, 0.15, 2.95), ("the shop photo", "new background", "+ glare", "+ blur"))):
            self.add(photo(f"aug_{i}.jpg", 2.6, DEEP if i == 0 else GILT).move_to([x, 2.15, 0]), B(n, x, 0.35, 32, INK))
        self.add(Line([-6.9, -0.15, 0], [4.4, -0.15, 0], color=RULE, stroke_width=2))
        up = cut("sub", 2.1)
        down = up.copy().rotate(PI)
        self.add(down.move_to([-5.9, -1.65, 0]), up.move_to([-3.55, -1.65, 0]), CurvedArrow([-5.15, -0.75, 0], [-4.3, -0.75, 0], angle=-1.2, color=GILT, stroke_width=5))
        self.add(B("my own bug, fixed", -4.7, -3.3, 30, INK))
        self.add(B("training photos per family", -2.1, -0.85, 28, MUTED, LEFT))
        for y, n, v in ((-1.6, "Datejust", 6000), (-2.5, "Milgauss", 150)):
            self.add(B(n, -2.1, y - 0.1, 32, INK, LEFT), Rectangle(width=max(3.6 * v / 6000, 0.06), height=0.42, stroke_width=0).set_fill(DEEP if v > 1000 else GILT, 1).align_to([-0.35, 0, 0], LEFT).set_y(y))
            self.add(B(f"about {v:,}".replace(",", "{,}"), (-0.15 if v < 1000 else -0.2), y - 0.09, 27, INK if v < 1000 else PAPER, LEFT))
        self.add(B("balanced, so rare ones count too", -2.1, -3.3, 30, INK, LEFT))
        self.add(gauge(54, "real photos", past=(38,)))


def camera(theta, phi=22 * DEGREES, dist=11.0, scale=8.2, center=(0.9, 0.3)):
    """Small perspective camera, so real photos can float in space. The video turns theta."""
    def f(p):
        x, y, z = p
        xr, yr = x * np.cos(theta) - y * np.sin(theta), x * np.sin(theta) + y * np.cos(theta)
        d = dist + yr * np.cos(phi) - z * np.sin(phi)
        return np.array([center[0] + scale * xr / d, center[1] + scale * (z * np.cos(phi) + yr * np.sin(phi)) / d, 0]), scale / d
    return f


class S07Space(Scene):
    def construct(self):
        clip = json.loads((A / "clip.json").read_text())
        k = 8.6
        cam = camera(-0.85, dist=16.0, scale=10.4, center=(-1.45, 0.55))
        place = lambda q: (k * q[0], k * q[1], k * q[2])
        fl = -2.3
        for u in np.linspace(-2, 8, 11):
            self.add(Line(cam((u, -3, fl))[0], cam((u, 3, fl))[0], color=RULE, stroke_width=2))
        for u in np.linspace(-3, 3, 7):
            self.add(Line(cam((-2, u, fl))[0], cam((8, u, fl))[0], color=RULE, stroke_width=2))
        col = {"submariner": DEEP, "sea_dweller": "#3C6E8C", "daytona": GILT}
        items = [(place(p["xyz"]), pic(Image.open(A / p["img"]).convert("RGB"), 0.46, col[p["family"]], 4)) for p in json.loads((A / "points.json").read_text())]
        items.append((place(clip["banana"]), cut("banana", 0.8)))
        for p, m in sorted(items, key=lambda t: cam(t[0])[1]):
            q, s = cam(p)
            foot = cam((p[0], p[1], fl))[0]
            self.add(Line(q, foot, color=MUTED, stroke_width=1, stroke_opacity=0.35), Dot(foot, 0.025, color=MUTED), m.scale(s / 0.62).move_to(q))
        # the photo on the left lands here
        q = cam(place(clip["panda"]))[0]
        self.add(CurvedArrow([-5.15, 2.1, 0], q + [-0.3, 0.42, 0], angle=-0.7, color=GILT, stroke_width=5, tip_length=0.2))
        self.add(pic(Image.open(A / "panda.jpg").convert("RGB").crop((60, 330, 990, 1260)), 0.78, GILT, 9).move_to(q))
        c0, b0 = cam((0, 0, 0))[0], cam(place(clip["banana"]))[0]
        self.add(B("not a Rolex", b0[0], b0[1] - 1.05, 30, WRONG))
        me = photo("panda.jpg", 1.75, DEEP).move_to([-6.05, 1.9, 0])
        self.add(me, B("a photo", -6.05, 0.6, 28))
        self.add(Arrow([-6.05, 0.45, 0], [-6.05, -0.05, 0], color=GILT_INK, buff=0, stroke_width=4, max_tip_length_to_length_ratio=0.4))
        nums = VGroup(*[T(f"${v:+.3f}$", 27, INK) for v in clip["numbers"]] + [T("$\\vdots$", 27, INK)]).arrange(DOWN, buff=0.13).move_to([-6.05, -1.45, 0])
        self.add(nums, *[VMobject(color=INK, stroke_width=3).set_points_as_corners([[-6.05 + s * 0.6, -0.15, 0], [-6.05 + s * 0.78, -0.15, 0], [-6.05 + s * 0.78, -2.8, 0], [-6.05 + s * 0.6, -2.8, 0]]) for s in (-1, 1)])
        self.add(B("its position", -6.05, -3.3, 28))
        for x, n, c in ((-2.3, "Submariner", DEEP), (0.1, "Sea-Dweller", "#3C6E8C"), (2.7, "Daytona", GILT)):
            self.add(Square(0.2, color=c, stroke_width=5).move_to([x, 3.6, 0]), B(n, x + 0.25, 3.5, 28, INK, LEFT))
        self.add(gauge(66, "real photos", past=(38, 54)))


class S08Guard(Scene):
    def construct(self):
        self.add(B("I searched for ``Rolex Daytona''. I also got the race.", -6.75, 3.3, 36, INK, LEFT))
        cars = [c for c in CARS if c["siglip_caught"]]
        for x0, name, sp, who, c in ((-6.3, "Grounding DINO", "big and slow", lambda k: cars[k]["gdino_caught"], DEEP), (-0.7, "tiny YOLO", r"270$\times$ faster", lambda k: k == 10, WRONG)):
            for k, car in enumerate(cars):
                x, y = x0 + (k % 7) * 0.78, 2.45 - (k // 7) * 0.56
                f = A / f"nowatch/{car['id']:02d}.jpg"
                if not car["free"]:
                    f = A / f"nowatch/{cars[k - 3]['id']:02d}.jpg"
                self.add(pic(Image.open(f).convert("RGB"), 0.48, c, 6).move_to([x, y, 0]) if who(k) else pic(faded(f, 0.7), 0.48).move_to([x, y, 0]))
            n = sum(who(k) for k in range(len(cars)))
            self.add(B(str(n), x0 - 0.35, -1.5, 100, c, LEFT), B("of 35 stopped", x0 + (1.2 if n > 9 else 0.4), -1.5, 36, INK, LEFT), B(f"{name}, {sp}", x0 - 0.35, -2.1, 29, MUTED, LEFT))
        self.add(Line([-6.7, -2.5, 0], [4.35, -2.5, 0], color=RULE, stroke_width=2))
        self.add(B("faster, but it no longer did the job I needed it for", -6.65, -3.05, 34, INK, LEFT))
        self.add(gauge(72, "real photos", past=(38, 54, 66), note="larger photo set"))


class S09aBakeoff(Scene):
    def construct(self):
        rows = [("CLIP", 68.3, "0.4 s"), ("DINOv2", 72.3, "0.6 s"), ("Marqo", 88.8, "0.4 s"), ("SigLIP2 base", 92.4, "0.4 s"), ("SigLIP2 base, 384 px", 92.6, "1.0 s"), ("SigLIP2 so400m", 94.8, "5.6 s")]
        x0, k = -3.1, 0.072
        self.add(B("right family, first guess", x0, 3.2, 28, MUTED, LEFT), B("time per photo", 5.75, 3.2, 28, MUTED))
        x1, x2 = x0 + 68.3 * k, x0 + 92.4 * k
        self.add(Line([x1, 2.2, 0], [x1, -3.0, 0], color=GILT_INK, stroke_width=2.5), Line([x2, -0.1, 0], [x2, -3.0, 0], color=GILT_INK, stroke_width=2.5))
        for i, (n, v, t) in enumerate(rows):
            y, win = 2.45 - i * 0.92, i == 3
            if win:
                self.add(Rectangle(width=14.3, height=0.84, stroke_width=0).set_fill(GILT_SOFT, 1).move_to([0, y, 0]).set_z_index(-1))
            self.add(B(n, x0 - 0.25, y - 0.1, 33, DEEP if win else INK, RIGHT))
            self.add(Rectangle(width=v * k, height=0.5, stroke_width=0).set_fill(DEEP if win else ("#6F8379" if i else "#8D9C94"), 1).move_to([x0 + v * k / 2, y, 0]))
            self.add(B(f"{v}\\%", x0 + v * k - 0.15, y - 0.1, 31, PAPER, RIGHT), B(t, 5.75, y - 0.1, 34, WRONG if t == "5.6 s" else INK))
        self.add(DoubleArrow([x1, -2.95, 0], [x2, -2.95, 0], color=GILT_INK, buff=0, stroke_width=5, tip_length=0.2), B("+24 points", (x1 + x2) / 2, -3.5, 40, GILT_INK))
        self.add(B("my rule before the test: at least +5", -6.75, -3.5, 31, INK, LEFT))
        self.add(Ellipse(width=1.35, height=0.72, color=WRONG, stroke_width=4).move_to([5.75, -2.15, 0]), B("too slow for a website", 5.35, -3.05, 27, WRONG))


class S09bCrop(Scene):
    def construct(self):
        im = photo("v1_photo.jpg", 6.2, RULE).move_to([-3.75, 0.25, 0])
        self.add(im)
        c, r = at(im[0], 0.417, 0.487), 1.75
        for sx in (1, -1):
            for sy in (1, -1):
                p = c + [sx * r, sy * r, 0]
                self.add(VMobject(color=GILT, stroke_width=8).set_points_as_corners([p - [sx * 0.55, 0, 0], p, p - [0, sy * 0.55, 0]]))
        self.add(B("What is careful cropping worth?", 0.15, 2.95, 40, INK, LEFT))
        for y, n, a, b, d, col in ((1.35, "with CLIP", 57.8, 68.6, "+11", MUTED), (-1.35, "with SigLIP2", 89.3, 90.7, "+1", DEEP)):
            f = lambda v: 0.3 + (v - 50) * 0.088
            self.add(B(n, 0.15, y + 0.5, 34, INK, LEFT), Line([f(50), y, 0], [f(100), y, 0], color=RULE, stroke_width=6), Line([f(a), y, 0], [f(b), y, 0], color=GILT, stroke_width=16))
            self.add(Dot([f(a), y, 0], 0.13, color=MUTED), Dot([f(b), y, 0], 0.13, color=DEEP))
            self.add(B(d, 6.6, y + 0.4, 84, GILT_INK, RIGHT))
            self.add(B(f"whole photo {a}\\%", f(a) + (0.1 if a > 80 else 0), y - 0.55, 26, MUTED, RIGHT if a > 80 else ORIGIN) if a > 80 else B(f"whole photo {a}\\%", f(a) - 0.75, y - 0.55, 26, MUTED, LEFT))
            self.add(B(f"cropped {b}\\%", f(b) + (0.2 if a > 80 else 0.9), y - 0.55, 26, DEEP, LEFT))
        self.add(B("The better model does not need my help.", 0.15, -3.2, 34, DEEP, LEFT))


class S09cDelete(Scene):
    def construct(self):
        for x, f, n in zip((-5.75, -3.45, -1.15, 1.15), ("v1_photo", "v1_up", "v1_dial", None), ("detector", "rotation", "crop", "classifier")):
            if f:
                self.add(pic(faded(A / f"{f}.jpg", 0.45), 1.75, RULE).move_to([x, 2.35, 0]))
            else:
                for i, v in enumerate((1, 0.32, 0.16, 0.07)):
                    self.add(Rectangle(width=1.6 * v, height=0.2, stroke_width=0).set_fill(RULE, 1).align_to([x - 0.8, 0, 0], LEFT).set_y(2.95 - i * 0.4))
            self.add(Line([x - 0.98, 1.4, 0], [x + 0.98, 3.3, 0], color=WRONG, stroke_width=7), B(n, x, 0.95, 32, WRONG))
        y = -0.95
        self.add(photo("v1_photo.jpg", 2.1, DEEP).move_to([-5.6, y, 0]), B("the whole photo", -5.6, y - 1.5, 28))
        self.add(Arrow([-4.4, y, 0], [-3.75, y, 0], color=GILT_INK, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.35))
        self.add(strip(PANDA["gmt"], 4.4, 1.3).move_to([-1.4, y, 0]), B("SigLIP2", -1.4, y + 0.82, 40, DEEP), B("768 numbers", -1.4, y - 1.5, 28))
        self.add(Arrow([0.95, y, 0], [1.6, y, 0], color=GILT_INK, buff=0, stroke_width=6, max_tip_length_to_length_ratio=0.35))
        self.add(cut("gmt_tilt", 1.62).rotate(-58 * DEGREES).move_to([2.95, y, 0]), B("GMT-Master", 2.95, y - 1.5, 28))
        self.add(Line([-6.9, -2.75, 0], [4.4, -2.75, 0], color=RULE, stroke_width=2))
        for x, a, b in ((-5.1, "3 networks", "1"), (-1.4, "GPU", "CPU"), (2.4, "40 s", "6 s")):
            self.add(B(f"{a} $\\rightarrow$ \\textbf{{{b}}}", x, -3.45, 44, INK))
        self.add(gauge(91, "real photos", past=(38, 54, 66, 72), note="294 photos"))


class S10aMatch(Scene):
    def construct(self):
        o = np.array([-3.55, 0.0, 0])
        rad = lambda s: 0.55 + 2.95 * (1 - s) / 0.43  # same rule for every dot and photo
        for s in (0.9, 0.8, 0.7):
            self.add(Circle(rad(s), color=RULE, stroke_width=2.5).move_to(o), VGroup(Rectangle(width=0.42, height=0.3, stroke_width=0).set_fill(BG, 1).move_to([o[0], o[1] - rad(s), 0]), B(f"{round(s * 100)}", o[0], o[1] - rad(s) - 0.1, 26, MUTED)).set_z_index(1))
        pts = PANDA["variants"]
        shown = {"daytona_panda": (95, "panda"), "daytona_black_dial": (205, "daytona_black"), "daytona_steel_bezel": (325, "daytona_steel"), "gmt_regular": (30, "gmt_black")}
        for i, (n, s) in enumerate(pts):
            if n in shown:
                continue
            a = i * 137.5 * DEGREES
            p = o + rad(s) * np.array([np.cos(a), np.sin(a), 0])
            if abs(p[1]) < 3.85:
                self.add(Dot(p, 0.06, color=GILT))
        d = dict(pts)
        for n, (a, f) in shown.items():
            u = np.array([np.cos(a * DEGREES), np.sin(a * DEGREES), 0])
            q = o + rad(d[n]) * u
            far = n == "gmt_regular"
            self.add(Line(o, q, color=WRONG if far else GILT, stroke_width=4))
            self.add(ring(q, 0.46, WRONG if far else GILT, 4).set_fill(BG, 1), cut(f, 0.82).move_to(q))
        self.add(Circle(0.52, color=DEEP, stroke_width=6).set_fill(PAPER, 1).move_to(o), B("your", o[0], 0.05, 25, DEEP), B("photo", o[0], -0.25, 25, DEEP))
        self.add(B("closer = looks more alike", -6.85, -3.75, 27, MUTED, LEFT))
        self.add(B("looks", 4.7, 3.35, 28, MUTED), B("+ family vote", 6.05, 3.35, 28, MUTED))
        rows = (("Daytona Panda", "45.7", "-0.3", "panda"), ("Daytona Black", "44.1", "-0.3", "daytona_black"), ("Daytona Steel", "43.5", "-0.3", "daytona_steel"), ("GMT-Master", "40.3", "-27.7", "gmt_black"))
        for i, (n, a, b, f) in enumerate(rows):
            y = 2.35 - i * 1.5 - (0.35 if i == 3 else 0)
            c = WRONG if i == 3 else INK
            if i == 0:
                self.add(Rectangle(width=6.4, height=1.42, stroke_width=0).set_fill(GILT_SOFT, 1).move_to([3.75, y, 0]))
            self.add(cut(f, 1.3).move_to([1.2, y, 0]), B(n, 1.85, y - 0.1, 30, c, LEFT), B(a, 4.75, y - 0.1, 34, c), B(f"${b}$", 6.1, y - 0.1, 34 if i < 3 else 46, c))
        self.add(Line([0.65, -1.52, 0], [6.9, -1.52, 0], color=WRONG, stroke_width=2.5), B("``almost surely not a GMT-Master''", 6.9, -3.65, 27, WRONG, RIGHT))


class S10bComex(Scene):
    def construct(self):
        w = photo("sub.jpg", 6.7, RULE).move_to([-3.95, 0, 0])
        self.add(w, loupe("sub.jpg", 0.475, 0.625, 0.135, 2.05, (1.75, 1.45), w[0]))
        self.add(B("a real COMEX has", 4.1, 2.52, 32, INK, LEFT), B("its logo right here", 4.1, 2.07, 32, INK, LEFT))
        self.add(DashedVMobject(Rectangle(width=1.45, height=0.42, color=GILT, stroke_width=5).move_to([1.75, 2.62, 0]), num_dashes=28))
        self.add(Line([2.48, 2.62, 0], [3.95, 2.62, 0], color=GILT, stroke_width=4))
        # the shop's own listing line, corrected the way an editor corrects a proof
        x = 0.1
        self.add(B("what the shop wrote", x, -1.55, 27, MUTED, LEFT))
        a = B("Rolex Submariner", x, -2.35, 48, INK, LEFT)
        b = B("COMEX", a.get_right()[0] + 0.25, -2.35, 48, INK, LEFT)
        y = b.get_center()[1]
        self.add(a, b, Line([b.get_left()[0] - 0.12, y - 0.04, 0], [b.get_right()[0] + 0.12, y + 0.06, 0], color=WRONG, stroke_width=7))
        self.add(Line([x, -2.65, 0], [6.9, -2.65, 0], color=RULE, stroke_width=2))
        self.add(B("every one of them was a normal Submariner", x, -3.25, 32, WRONG, LEFT))


class S11aOleary(Scene):
    def construct(self):
        p = photo("oleary.jpg", 7.3, DEEP).move_to([-4.85, 0, 0])
        self.add(p, loupe("oleary.jpg", 0.43, 0.54, 0.2, 1.6, (0.35, 1.95), p[0]))
        self.add(callout([1.5, 2.63, 0], (2.0, 3.1), "rainbow bezel", 32))
        self.add(*[ring([x, y, 0], 0.32, PAPER, 5) for x, y in ((0.02, 2.22), (0.9, 2.26), (0.47, 1.73))])
        self.add(callout([0.79, 1.7, 0], (2.0, 1.3), "three small dials", 32))
        x = -1.75
        self.add(B("family layer alone", x, -0.55, 28, MUTED, LEFT), Rectangle(width=6.2, height=0.42, stroke_width=0).set_fill(RULE, 1).align_to([x, 0, 0], LEFT).set_y(-1.0),
                 Rectangle(width=6.2 * 0.39, height=0.42, stroke_width=0).set_fill(GILT, 1).align_to([x, 0, 0], LEFT).set_y(-1.0), B("Daytona, 39\\% sure", x + 2.6, -1.1, 28, INK, LEFT))
        self.add(B("plus the 99 variants", x, -1.95, 28, MUTED, LEFT), tick([x + 0.25, -2.6, 0], 0.27), B("Daytona Rainbow", x + 0.75, -2.8, 62, DEEP, LEFT))
        self.add(gauge(91, "real photos", past=(38, 54, 66, 72), note="294 photos"))


class S11bJensen(Scene):
    def construct(self):
        p = photo("jensen.jpg", 6.2, DEEP).move_to([-4.5, 0.4, 0])
        self.add(p, B("Photo: Anders Eidesvik, CC BY 4.0", -4.5, -3.1, 22, MUTED))
        self.add(B("Which sentence fits this photo best?", -1.9, 3.15, 36, INK, LEFT))
        for i, (s, v, w) in enumerate((("a photo of a person", 0.118, 0), ("a document, poster or page of text", 0.054, 0), ("a watch worn on a wrist", 0.044, 1), ("a drawing or a logo", 0.039, 0), ("a photo of a wristwatch", 0.038, 1), ("a close-up photo of a watch dial", 0.026, 1))):
            y = 2.45 - i * 0.72
            c = DEEP if i == 0 else (GILT if w else RULE)
            self.add(B(f"``{s}''", -1.9, y, 29, INK if i == 0 or w else MUTED, LEFT), Rectangle(width=6.1 * v / 0.118, height=0.17, stroke_width=0).set_fill(c, 1).align_to([-1.9, 0, 0], LEFT).set_y(y - 0.22))
        self.add(B("No watch here.", -1.9, -2.75, 60, DEEP, LEFT), B("It stops all 35 race photos too.", -1.9, -3.4, 31, INK, LEFT))
        self.add(gauge(91, "real photos", past=(38, 54, 66, 72)))


class S12aFails(Scene):
    def construct(self):
        for x in (-2.35, 2.35):
            self.add(Line([x, 3.5, 0], [x, -3.5, 0], color=RULE, stroke_width=2))
        # lookalikes
        x = -4.7
        self.add(B("Lookalikes", x, 3.1, 42, DEEP), *[p.move_to([x + dx, 1.55, 0]) for dx, p in ((-1.07, pic(ImageOps.fit(Image.open(A / "dj_gold.jpg").convert("RGB"), (570, 640), centering=(0.5, 0.5)), 2.25, DEEP)), (1.07, pic(ImageOps.fit(Image.open(A / "president.jpg").convert("RGB"), (570, 640), centering=(0.55, 0.42)), 2.25, WRONG)))],
                 B("a Datejust", x - 1.07, 0.02, 28, DEEP), B("it said President", x + 1.07, 0.02, 26, WRONG))
        for k in range(54):
            self.add(Square(0.27, stroke_width=0).set_fill(WRONG if k >= 44 else DEEP, 1).move_to([x - 1.44 + (k % 9) * 0.36, -0.65 - (k // 9) * 0.36, 0]))
        self.add(B("Datejust: 10 of 54 wrong", x, -3.25, 32))
        # rare families
        self.add(B("Rare families", 0, 3.1, 42, DEEP), B("real photos I can test on", 0, 2.45, 27, MUTED))
        for i, (n, v) in enumerate((("Datejust", 54), ("Submariner", 45), ("Air-King", 7), ("Yacht-Master", 6), ("Cellini", 6), ("Turn-O-Graph", 5), ("Oysterquartz", 1))):
            y = 1.75 - i * 0.64
            self.add(B(n, 0.05, y - 0.09, 28, INK, RIGHT), Rectangle(width=max(1.45 * v / 54, 0.04), height=0.28, stroke_width=0).set_fill(DEEP if v > 10 else WRONG, 1).align_to([0.2, 0, 0], LEFT).set_y(y),
                     B(str(v), 0.32 + 1.45 * v / 54, y - 0.09, 28, INK if v > 10 else WRONG, LEFT))
        self.add(B("too few to be sure", 0, -3.25, 32))
        # other brands
        x = 4.7
        self.add(B("Other brands", x, 3.1, 42, DEEP), cut("tudor", 4.3).move_to([x - 1.0, 0.3, 0]))
        self.add(callout([x - 0.85, 1.35, 0], (x + 0.45, 1.75), "a Tudor", 32))
        self.add(B("it says", x + 0.35, 0.1, 27, MUTED, LEFT), B("Submariner", x + 0.35, -0.42, 33, WRONG, LEFT), B("80\\% sure", x + 0.35, -0.9, 30, WRONG, LEFT))
        self.add(B("always the closest Rolex", x, -3.25, 32))


class S12bClose(Scene):
    def construct(self):
        s = 1.02
        order = np.random.default_rng(9).permutation(len(TILES))
        k = 0
        for r in range(8):
            for c in range(14):
                x, y = -6.63 + c * s, 3.57 - r * s
                if 2 <= r <= 5 and 1 <= c <= 12:
                    continue
                self.add(pic(Image.open(TILES[order[k % len(order)]]).convert("RGB"), s - 0.06).move_to([x, y, 0]))
                k += 1
        self.add(B("rolexfinder.onrender.com", 0, 0.45, 74, DEEP), Line([-4.35, 0.12, 0], [4.35, 0.12, 0], color=GILT, stroke_width=6))
        self.add(B("Which watch fools it?", 0, -0.6, 44, INK), B("code: github.com/AlexDaPiggie", 0, -1.3, 30, MUTED))
