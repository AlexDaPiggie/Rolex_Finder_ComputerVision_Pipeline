"""Scene 2: the two of us, why Rolex, the hours of looking, and what sits behind the website."""
from kit import *
from scene1 import SITE, print_

ROOT = A.parents[3]
GALLERY = ROOT / "front_end/public/reference_gallery"
CREAM = np.array([int(BG[i:i + 2], 16) for i in (1, 3, 5)]) / 255
# photo, family, reference number (assets/referencePhotoMatches.json)
WATCHES = {
    "airking": ("cd33cdbc23094947", "Air-King", "126900"), "coke": ("4015b0d394134898", "GMT-Master", "16760"),
    "hulk": ("8626d51211634489", "Submariner", "116610LV"), "ice": ("8bf0fd197e77463d", "Daytona", "116506"),
    "champagne": ("f4410cddae2d41fb", "Datejust", "126233"), "deepsea": ("0a4a06b58ea94f43", "Sea-Dweller", "116660"),
    "green": ("0c012543bf61486f", "GMT-Master", "116718LN"), "polar": ("8eb945ac5a9b4986", "Explorer", "16570"),
    "turquoise": ("98f117c547fa478f", "Oyster Perpetual", "124300"), "yacht": ("e1a048efa89e431e", "Yacht-Master", "126622"),
    "panda": ("0f33edd5e82642fc", "Daytona", "116500LN"), "wayne": ("a8ae8a61e1054409", "GMT-Master", "126713GRNR"),
    "daydate": ("5eb4ff10b7cd4703", "Day-Date", "118239"), "smurf": ("543b4d36a4ed4acc", "Submariner", "116619LB"),
    "bubbles": ("b58559af6b7f4229", "Oyster Perpetual", "124300"), "gold": ("922f842f59a24a2d", "Yacht-Master", "16628"),
}


def on_page(key):
    """A shop photo whose white background becomes the page."""
    im = Image.open(GALLERY / f"{WATCHES[key][0]}.jpg").convert("RGB").resize((360, 360), Image.LANCZOS)
    return (np.asarray(im) * CREAM).astype(np.uint8)


def cutout(tile):
    """The watch without the plain background around it."""
    mask = np.zeros((362, 362), np.uint8)
    im = tile.copy()
    for x in (2, 357):
        for y in (2, 180, 357):
            if tile[y, x].min() > 215:
                cv2.floodFill(im, mask, (x, y), 0, (4, 4, 4), (4, 4, 4), cv2.FLOODFILL_MASK_ONLY | (255 << 8))
    return np.dstack([tile, cv2.GaussianBlur(255 - mask[1:-1, 1:-1], (3, 3), 0)])


def column(tiles, h, x):
    """Watches in one long vertical strip, h units each. The first one is centred on the page."""
    m = ImageMobject(np.vstack(tiles))
    m.height = h * len(tiles)
    return m.move_to([x, 0, 0]).align_to([0, h / 2, 0], UP)


def path(*pts):
    return VMobject(color=DEEP, stroke_width=2.5).set_points_as_corners([np.array([*p, 0.0]) for p in pts])


class Scene2(Told):
    n = 2

    def construct(self):
        self.authors()
        self.why()
        self.price()
        self.hours()
        self.teach()
        self.behind()

    def authors(self):
        film = cv2.VideoCapture(str(ROOT / "docs/video/storyboard/previews/scene01.mp4"))
        film.set(cv2.CAP_PROP_POS_FRAMES, film.get(cv2.CAP_PROP_FRAME_COUNT) - 3)
        last = pic(cv2.cvtColor(film.read()[1], cv2.COLOR_BGR2RGB), 8.02).set_z_index(5)
        self.rolex, self.finder = B("Rolex", -6.35, 1.0, 124, DEEP, LEFT), B("Finder", -6.35, -0.45, 124, DEEP, LEFT)
        self.add(self.rolex, self.finder, last)
        self.until(0.25)
        self.play(last.animate.shift(UP * 8.2), run_time=0.85, rate_func=SOFT)
        self.remove(last)
        # the two author cards of the website, hanging from the top edge
        self.cards = Group()
        for t, key, x in ((2.55, "phong", -1.2), (4.7, "huy", 3.0)):
            card = pic(Image.open(SITE / f"author_{key}.png").convert("RGB"), 1)
            card.width = 3.75
            card.move_to([x + 1.875, 0, 0]).align_to([0, 4.02, 0], UP).shift(UP * 8.2)
            self.until(t)
            self.play(card.animate.shift(DOWN * 8.2), run_time=0.8, rate_func=OUT)
            self.cards.add(card)

    def scroll(self, m, v):
        m.add_updater(lambda o, dt: o.shift(UP * v * dt))

    def why(self):
        # "why did we choose Rolex": the title turns into the question, watches take the place of the portraits
        k = list(WATCHES)
        img = {n: on_page(n) for n in k}
        self.img = img
        order = (k[2:8], k[8:14], k[14:] + k[:4], k[5:11], k[10:16])
        cols = [column([img[n] for n in o * 2], 2.84, x) for o, x in zip(order, (0.05, 2.92, 5.79, -5.69, -2.82))]
        for i, c in enumerate(cols):
            c.align_to([0, -4.1, 0], UP)
        self.until(6.6)
        self.play(*[c.animate.shift(UP * 8.2) for c in self.cards], FadeOut(self.finder), run_time=0.6, rate_func=rate_functions.ease_in_cubic)
        self.remove(*self.cards)
        why = B("Why", -6.35, 1.0, 124, DEEP, LEFT)
        mark = B("?", self.rolex.get_right()[0] + 0.1, -0.45, 124, DEEP, LEFT)
        for c, extra in zip(cols[:3], (0, -0.9, -0.4)):
            c.shift(UP * extra)
        self.add(*cols[:3])
        self.play(self.rolex.animate.shift(DOWN * 1.45), *[c.animate.shift(UP * 9.4) for c in cols[:3]], run_time=1.0, rate_func=OUT)
        for c, v in zip(cols, (0.8, 1.05, 0.65, 0.95, 0.75)):
            self.scroll(c, v)
        self.play(FadeIn(why), FadeIn(mark), run_time=0.35)
        # "because I love this brand": watches everywhere
        self.until(11.3)
        self.play(FadeOut(why), FadeOut(mark), FadeOut(self.rolex), run_time=0.35)
        rise = [c.copy().clear_updaters() for c in cols[3:]]
        self.add(*rise)
        self.play(*[c.animate.shift(UP * (9.3 - d)) for c, d in zip(rise, (0, 0.7))], run_time=1.0, rate_func=OUT)
        for c, v in zip(rise, (0.95, 0.75)):
            self.scroll(c, v)
        self.wall = cols[:3] + rise

    def price(self):
        # "but my bank account doesn't allow me to buy one"
        self.until(14.0)
        for c in self.wall:
            c.clear_updaters()
        watch = cut("panda", 7.4).move_to([-3.1, -8.2, 0])
        self.add(watch)
        self.play(*[c.animate.set_y(4.2 + c.height / 2) for c in self.wall], watch.animate.set_y(0), run_time=0.8, rate_func=SOFT)
        self.remove(*self.wall)
        name, cost = B("Daytona", 0.9, 0.95, 112, DEEP, LEFT), B(r"\char36 33,500", 0.9, -0.25, 72, INK, LEFT)
        buy = keycap("Buy", 1.75, -1.45, 1.7)
        hand = cursor((4.6, -3.6))
        self.play(FadeIn(name), FadeIn(cost), FadeIn(buy), run_time=0.3)
        self.play(FadeIn(hand, run_time=0.1), hand.animate.shift(np.array([2.1, -1.5, 0]) - hand.get_corner(UL)), run_time=0.5, rate_func=SOFT)
        self.play(buy[1].animate(rate_func=there_and_back).shift(DOWN * 0.07), run_time=0.2)
        no = B("Card declined.", 0.9, -2.55, 46, WRONG, LEFT)
        self.play(FadeIn(no), run_time=0.15)
        self.until(16.3)
        self.play(watch.animate.shift(LEFT * 6.5), run_time=0.6, rate_func=rate_functions.ease_in_cubic)
        self.remove(watch)
        self.play(*[FadeOut(m) for m in (name, cost, buy, hand, no)], run_time=0.3)

    def hours(self):
        # "I spent hours looking at these watches and their reference IDs"
        k = ["ice", "coke", "champagne", "deepsea", "green", "polar", "turquoise", "yacht", "airking", "smurf", "wayne", "daydate", "panda", "bubbles", "gold", "hulk"]
        run = k * 2 + ["airking", "coke", "champagne", "polar", "smurf", "daydate"]
        shot = np.asarray(Image.open(A / "panda.jpg").convert("RGB").crop((0, 125, 1049, 1174)).resize((360, 360), Image.LANCZOS))
        self.tiles = [self.img[n] for n in run] + [shot, self.img["ice"], self.img["coke"]]
        H = self.H = 5.0
        col = self.col = column(self.tiles, H, -3.5)
        top = col.get_y()
        self.at_ = lambda p: col.set_y(top + p * H)
        self.at_(0.6)
        label = B("reference number", 0.9, -1.36, 36, MUTED, LEFT)
        cards = {n: VGroup(B(WATCHES[n][1], 0.9, 0.55, 66, DEEP, LEFT), B(WATCHES[n][2], 0.9, -0.72, 72, INK, LEFT)) for n in set(run)}
        credit = B("photos: swisswatchexpo.com", 0.9, -3.4, 24, MUTED, LEFT)
        self.add(col)
        self.play(UpdateFromAlphaFunc(col, lambda m, a: self.at_(2 - 1.4 * (1 - a))), run_time=0.7, rate_func=OUT)
        away = np.array([30, 0, 0])
        for n in cards:
            if n != run[2]:
                cards[n].shift(away)
        shown, self.live = VGroup(*cards.values()), run[2]
        self.play(FadeIn(shown), FadeIn(label), FadeIn(credit), run_time=0.25)
        self.stop = 31  # the hulk

        def step(m, a):
            p = 2 + (self.stop - 2) * a
            self.at_(p)
            n = run[int(p + 0.5)]
            if n != self.live:
                cards[self.live].shift(away)
                cards[n].shift(-away)
                self.live = n
        self.until(18.1)
        self.play(UpdateFromAlphaFunc(Group(col, shown), step), run_time=5.2, rate_func=rate_functions.ease_in_out_sine)
        self.words = VGroup(shown, label, credit)

    def teach(self):
        # "why don't I teach the computer to do all of this for me": the same watches now go into the website
        s = 7.6 / 1280
        x0, y0 = -0.75, 2.4
        page = lambda n: np.asarray(Image.open(SITE / f"{n}.png").convert("RGB").resize((1920, 1200), Image.LANCZOS))
        site, done = [pic(page(n), 4.75, RULE, 1.5).move_to([x0 + 3.8, y0 - 2.375, 0]) for n in ("empty", "result")]
        hole = np.array([x0 + 191.5 * s, y0 - 264.8 * s, 0])
        self.until(24.55)
        site.shift(RIGHT * 8.5)
        self.play(FadeOut(self.words, run_time=0.35), site.animate.shift(LEFT * 8.5), run_time=0.8, rate_func=OUT)
        fly = []
        for i in range(self.stop, self.stop + 7 + 1):
            if i < len(self.tiles) - 2:
                fly.append(pic(self.tiles[i] if i == self.stop + 7 else cutout(self.tiles[i]), self.H))
        card = Rectangle(width=208 * s, height=208 * s, stroke_width=0).set_fill(BG, 1).move_to([20, 0, 0])
        n, start = len(fly), self.col.get_x()
        ease = rate_functions.ease_in_out_cubic
        for m in fly:
            m.move_to([20, 0, 0])

        def feed(_, a):
            t = a * (n + 0.9)
            self.at_(self.stop + min(sum(ease(np.clip(t - i - 0.35, 0, 1)) for i in range(n - 1)), n - 1))
            for i, m in enumerate(fly):
                q = np.clip(t - i, 0, 1.4) / 1.4
                if q <= 0:
                    continue
                if i + 1 < n and t - i - 1 >= 1.4:  # the next one has landed
                    m.move_to([20, 0, 0])
                    continue
                if q >= 1:
                    card.move_to(hole)
                e = ease(min(q, 1))
                m.height = self.H + (208 * s - self.H) * e
                m.move_to(np.array([start, 0, 0]) * (1 - e) + hole * e + UP * 0.9 * np.sin(np.pi * e))
        self.until(25.4)
        self.play(UpdateFromAlphaFunc(Group(self.col, card, *fly), feed), run_time=2.1, rate_func=linear)
        self.play(FadeIn(done), run_time=0.3)
        self.remove(site, card, *fly)
        # "this video": the website comes forward
        self.until(28.3)
        self.play(done.animate.scale(14.3 / 7.6).move_to([0, 4 - 14.3 * 2.5 / 8, 0]), self.col.animate.shift(LEFT * 7), run_time=1.1, rate_func=SOFT)
        self.remove(self.col)
        self.site = done

    def behind(self):
        # "the architecture behind Rolex Finder": the page lifts and the drawing is behind it
        shot = np.asarray(Image.open(A / "panda.jpg").convert("RGB").crop((0, 125, 1049, 1174)))
        emb = json.loads((A / "panda.json").read_text())["embedding"]
        photo_ = print_(shot, 2.7).move_to([-5.0, 0, 0])
        a = path((-3.53, 0), (-2.5, 0))
        code = strip(emb, 3.7, 1.5).move_to([-0.65, 0, 0])
        cover = Rectangle(width=3.68, height=1.48, stroke_width=0).set_fill(PAPER, 1).move_to(code)
        name, sub = B("SigLIP2", -2.5, 1.0, 46, DEEP, LEFT), B("768 numbers", -2.5, -1.2, 32, MUTED, LEFT)
        up, down = path((1.2, 0), (1.9, 0), (1.9, 1.1), (2.6, 1.1)), path((1.2, 0), (1.9, 0), (1.9, -1.1), (2.6, -1.1))
        fam = VGroup(B("Daytona", 2.85, 0.94, 60, DEEP, LEFT), B("family", 2.85, 0.42, 32, MUTED, LEFT))
        var = VGroup(B("Panda dial", 2.85, -1.26, 60, DEEP, LEFT), B("variant, one of 99", 2.85, -1.78, 32, MUTED, LEFT))
        self.site.set_z_index(5)
        self.until(30.75)
        self.add(photo_, a, code, cover, name, sub, up, down)
        self.play(self.site.animate.shift(UP * 9.1), run_time=1.0, rate_func=SOFT)
        self.remove(self.site)
        dot = Dot(a.get_start(), 0.09, color=GILT)
        self.add(dot)
        self.play(MoveAlongPath(dot, a), run_time=0.3)
        self.remove(dot)
        self.play(cover.animate.stretch(0.001, 0, about_edge=RIGHT), run_time=0.45, rate_func=linear)
        self.remove(cover)
        d1, d2 = Dot(up.get_start(), 0.09, color=GILT), Dot(up.get_start(), 0.09, color=GILT)
        self.play(MoveAlongPath(d1, up), MoveAlongPath(d2, down), run_time=0.4)
        self.remove(d1, d2)
        self.play(FadeIn(fam), FadeIn(var), run_time=0.3)

        # "this is not the first version I built"
        now = Group(photo_, a, code, name, sub, up, down, fam, var)
        self.until(34.3)
        self.play(now.animate.scale(0.62).move_to([0, 1.75, 0]).align_to([-6.35, 0, 0], LEFT), run_time=0.9, rate_func=SOFT)
        today = B("today", 3.62, 1.62, 46, DEEP, LEFT)
        self.play(FadeIn(today), run_time=0.3)
        # "the first one": the same photo, a much longer way
        y = -1.7
        old = print_(shot, 1.67).move_to([0, y, 0]).align_to([-6.35, 0, 0], LEFT)
        chain, x = VGroup(), old.get_right()[0]
        for _ in range(5):
            chain.add(path((x, y), (x + 0.45, y)), Rectangle(width=1.1, height=1.1, color=DEEP, stroke_width=2.5).move_to([x + 1.0, y, 0]))
            x += 1.55
        first = B("the first one", 3.62, y - 0.13, 46, DEEP, LEFT)
        self.until(35.95)
        self.play(FadeIn(old), LaggedStart(*[Create(c) for c in chain], lag_ratio=0.35), run_time=1.0)
        self.play(FadeIn(first), run_time=0.3)
        # "took me a while": today's answer arrives at once, the old chain is still working
        fast = VMobject().set_points_as_corners([a.get_start(), up.get_start(), *[up.point_from_proportion(p) for p in (0.28, 0.72, 1)]])
        slow = Line([old.get_right()[0], y, 0], [x, y, 0])
        d1, d2 = Dot(fast.get_start(), 0.09, color=GILT), Dot(slow.get_start(), 0.09, color=GILT)
        self.until(37.5)
        self.add(d1, d2)

        def race(_, k):
            t = k * 2.7
            d1.move_to(fast.point_from_proportion(min(t / 0.6, 1)))
            d2.move_to(slow.point_from_proportion(k))
        self.play(UpdateFromAlphaFunc(Group(d1, d2), race), run_time=2.7, rate_func=linear)
        # back to the photo alone, where the first version starts
        self.play(FadeOut(now), FadeOut(today), FadeOut(first), FadeOut(d1), FadeOut(d2), LaggedStart(*[Uncreate(c) for c in reversed(chain)], lag_ratio=0.2), run_time=0.5)
        self.play(old.animate.scale(2.7 / 1.67).move_to([-5.0, 0, 0]), run_time=0.5, rate_func=SOFT)
        self.wait(0.3)
