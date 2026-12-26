"""Scene 3: version one, step by step, on one real photo. Then its cost, its slow start and its 99.2%."""
from kit import *
from melt import morph
from scene1 import print_
from scene2 import CREAM, GALLERY, path

DATA = json.loads((A / "scene3.json").read_text())
SRC = cv2.cvtColor(cv2.imread(str(A / "daytona_black.jpg")), cv2.COLOR_BGR2RGB)
DIAL = (557, 362)  # middle of the dial in the photo
CELL, PITCH = 1.62, 2.217  # the diagram at full width; it only ever scales from this
L = -6.35
# the text column: always the same places, five sizes, and a color that says what kind of tool it is
X, TITLE_Y, TOOL_Y, NOTE_Y, RULE_Y, ROW_Y = -0.45, 1.33, 0.52, 0.0, -0.45, -1.08
TITLE, NAME, BODY, SMALL = 72, 44, 34, 22
READY, MINE, CODE = DEEP, GILT_INK, MUTED
TOP, SIDE = 1.85, 5.2  # top edge and size of the working picture


def view(turn, half, c=DIAL, n=700):
    """Square window on the photo, half pixels wide to each side, with the watch turned by some degrees."""
    M = cv2.getRotationMatrix2D(c, -turn, n / 2 / half)
    M[:, 2] += n / 2 - np.array(c)
    return cv2.warpAffine(SRC, M, (n, n), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


def rgba(a):
    return np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])


class Scene3(Told):
    n = 3

    def construct(self):
        self.guess()
        self.find()
        self.straighten()
        self.family()
        self.variant()
        self.cost()
        self.score()

    def morph(self, texts, *more, t=0.7):
        morph(self, texts, *more, t=t)

    def tag(self, i, word, title=None):
        """The first word of the title drops under its box in the diagram."""
        side = self.rects[i].width
        t = B(word, self.cell(i)[0] - side / 2, self.cell(i)[1] - side / 2 - 0.27, 24, INK, LEFT)
        self.tags.add(t)
        if title is None:
            return FadeIn(t)
        src = title[:len(t)] if len(title) >= len(t) else title
        return ReplacementTransform(src.copy(), t)

    # ---- the diagram: one photo cell and five steps
    def cell(self, i):
        return self.rects[i].get_center()

    def fill(self, i, big, arr):
        """A small copy of the working picture lands in its box."""
        m = pic(arr, big.height).move_to(big)
        m.set_z_index(3)
        side = self.rects[i].width * 0.97
        self.add(m)
        self.thumbs.add(m)
        return m.animate(rate_func=SOFT).scale_to_fit_height(side).move_to(self.cell(i))

    def guess(self):
        shot = np.asarray(Image.open(A / "panda.jpg").convert("RGB").crop((0, 125, 1049, 1174)))
        old = print_(shot, 2.7).move_to([-5.0, 0, 0])
        self.add(old)
        size, pitch = 0.95, 1.3
        xs = [-2.45 + i * pitch for i in range(5)]
        line = path((-3.53, 0), (3.6, 0)).set_z_index(-1)
        ask = B("which Rolex?", 3.85, -0.11, 44, DEEP, LEFT)
        self.until(0.95)
        self.play(Create(line), run_time=1.4, rate_func=SOFT)
        self.play(FadeIn(ask), run_time=0.35)
        # "you would probably come up with": one closed box, then the steps inside it
        one = Rectangle(width=size, height=size, color=DEEP, stroke_width=2.5).set_fill(BG, 1).move_to([xs[2], 0, 0])
        self.until(4.0)
        self.play(FadeIn(one, scale=0.8), run_time=0.35)
        self.rects = VGroup(*[one.copy().set_z_index(k) for k in (0, 0, 1, 0, 0)])
        self.until(4.7)
        self.remove(one)
        self.add(self.rects)
        self.play(*[self.rects[i].animate.move_to([xs[1 if i < 2 else i if i == 2 else 3], 0, 0]) for i in range(5)], run_time=0.55, rate_func=OUT)
        self.until(5.35)
        self.play(*[r.animate.move_to([x, 0, 0]) for r, x in zip(self.rects, xs)], run_time=0.6, rate_func=OUT)
        # the diagram moves to the top edge, the photo to work on comes in
        self.until(6.95)
        k = 0.8
        first = Rectangle(width=size * k, height=size * k, color=DEEP, stroke_width=2.5).move_to([L + size * k / 2, 3.2, 0])
        goal = [first.get_x() + pitch * k * (i + 1) for i in range(5)]
        links = VGroup(*[Line([first.get_x() + pitch * k * i + size * k / 2, 3.2, 0], [first.get_x() + pitch * k * (i + 1) - size * k / 2, 3.2, 0], color=DEEP, stroke_width=2.5) for i in range(5)])
        full = ImageMobject(SRC)
        full.width = SIDE
        full.move_to([L + SIDE / 2, -9, 0])
        self.add(full)
        self.title = B("Find the watch", X, TITLE_Y, TITLE, DEEP, LEFT)
        parts = VGroup(*[Line(line.point_from_proportion(i / 5), line.point_from_proportion((i + 1) / 5), color=DEEP, stroke_width=2.5) for i in range(5)]).set_z_index(-1)
        self.remove(line)
        self.morph([(ask, self.title)], ReplacementTransform(parts, links), old.animate.shift(UP * 7), *[r.animate.scale(k).move_to([x, 3.2, 0]) for r, x in zip(self.rects, goal)],
                   full.animate.set_y(TOP - full.height / 2), t=0.95)
        self.remove(old)
        self.full, self.thumbs, self.links = full, Group(), links
        self.rects = VGroup(first, *self.rects)
        self.tags = VGroup()
        self.play(FadeIn(first), self.tag(0, "photo"), run_time=0.25)
        self.credit = B("photo: section215, CC BY 2.0", L, full.get_bottom()[1] - 0.37, SMALL, MUTED, LEFT)
        self.play(self.fill(0, full, view(0, 340, (595, 341))), FadeIn(self.credit), run_time=0.5)

    def find(self):
        # "a detector named Grounding DINO, to find the watch"
        self.note = B("a ready-made detector", X, NOTE_Y, BODY, MUTED, LEFT)
        self.tool = B("Grounding DINO", X, TOOL_Y, NAME, READY, LEFT)
        self.until(8.7)
        self.play(FadeIn(self.note, shift=RIGHT * 0.15), run_time=0.3)
        self.until(9.75)
        self.play(LaggedStart(*[FadeIn(g, shift=UP * 0.12) for g in self.tool], lag_ratio=0.12), run_time=0.7)
        f, (x0, y0, x1, y1) = self.full, DATA["box"]
        a, b = at(f, x0, y0), at(f, x1, y1)
        edge = Rectangle(width=f.width, height=f.height, color=GILT, stroke_width=3).move_to(f)
        goal = Rectangle(width=b[0] - a[0], height=a[1] - b[1] - 0.04, color=GILT, stroke_width=3).move_to((a + b) / 2)
        veil = VGroup(*[Rectangle(width=max(w, 0.001), height=f.height, stroke_width=0).set_fill(BG, 0.72).move_to([x + w / 2, f.get_y(), 0])
                        for x, w in ((f.get_left()[0], a[0] - f.get_left()[0]), (b[0], f.get_right()[0] - b[0]))])
        self.until(11.5)
        self.play(FadeIn(edge), run_time=0.2)
        self.play(Transform(edge, goal), FadeIn(veil), run_time=0.9, rate_func=SOFT)
        self.until(12.95)
        self.play(self.fill(1, f, view(0, 340, (595, 341))), self.tag(1, "find", self.title), run_time=0.7)
        self.edge, self.veil = edge, veil

    def straighten(self):
        # "then some code rotated it upright": the photo itself turns
        big = self.big = pic(view(0, 341.5, (595, 341)), self.full.height)
        big.move_to([at(self.full, 595 / 1024, 0.5)[0], self.full.get_y(), 0])
        self.until(14.1)
        self.add(big)
        self.remove(self.edge, self.veil, self.full)
        title, tool = B("Rotate it upright", X, TITLE_Y, TITLE, DEEP, LEFT), B("OpenCV", X, TOOL_Y, NAME, CODE, LEFT)
        note = B("plain code, no neural network", X, NOTE_Y, BODY, MUTED, LEFT)
        self.morph([(self.title, title), (self.tool, tool), (self.note, note)], big.animate.scale(SIDE / big.height).move_to([L + SIDE / 2, TOP - SIDE / 2, 0]),
                   self.credit.animate.set_y(-3.65), t=0.85)
        self.title, self.tool, self.note = title, tool, note
        mid = lambda t, a, b: a + (b - a) * t
        plumb = Line([big.get_x(), big.get_top()[1], 0], [big.get_x(), big.get_bottom()[1], 0], color=GILT, stroke_width=2.5)

        def turn(m, t):
            m.pixel_array = rgba(view(32 * t, mid(t, 341.5, 320), (mid(t, 595, DIAL[0]), mid(t, 341, DIAL[1]))))
        self.until(15.6)
        self.play(FadeIn(plumb), run_time=0.15)
        self.play(UpdateFromAlphaFunc(big, turn), run_time=1.1, rate_func=SOFT)
        self.play(self.fill(2, big, view(32, 320)), self.tag(2, "rotate", self.title), FadeOut(plumb), run_time=0.45)
        # "and cropped the dial"
        title = B("Crop the dial", X, TITLE_Y, TITLE, DEEP, LEFT)

        def zoom(m, t):
            m.pixel_array = rgba(view(32, mid(t, 320, 212)))
        self.until(17.3)
        self.morph([(self.title, title)], UpdateFromAlphaFunc(big, zoom), t=0.85)
        self.title = title
        self.play(self.fill(3, big, view(32, 212)), self.tag(3, "crop", title), run_time=0.5)

    def look(self, a, b, end):
        """The working picture slowly moves closer or further until the given time."""
        def go(m, t):
            m.pixel_array = rgba(view(32, a + (b - a) * t))
        self.play(UpdateFromAlphaFunc(self.big, go), run_time=end - self.renderer.time, rate_func=rate_functions.ease_in_out_sine)

    def family(self):
        # "a neural network named EfficientNet, that I trained, to name the family"
        self.until(19.15)
        title = B("Name the family", X, TITLE_Y, TITLE, DEEP, LEFT)
        self.morph([(self.title, title)])
        self.title = title
        self.look(212, 197, 20.75)
        tool, note = B("EfficientNet", X, TOOL_Y, NAME, MINE, LEFT), B("a small neural network", X, NOTE_Y, BODY, MUTED, LEFT)
        self.morph([(self.tool, tool), (self.note, note)])
        self.tool, self.note = tool, note
        self.look(197, 178, 23.75)
        note = B("trained by me", X, NOTE_Y, BODY, MINE, LEFT)
        self.morph([(self.note, note)], t=0.6)
        self.note = note
        self.rule = Line([X, RULE_Y, 0], [6.35, RULE_Y, 0], color=RULE, stroke_width=2)
        keys = (("datejust", "Datejust"), ("submariner", "Submariner"), ("daytona", "Daytona"), ("gmt_master", "GMT-Master"), ("explorer", "Explorer"))
        prob = dict(DATA["family"])
        rows, bars = VGroup(), VGroup()
        for i, (k, n) in enumerate(keys):
            y = ROW_Y - i * 0.55
            rows.add(B(n, X, y, BODY, MUTED, LEFT))
            bars.add(Rectangle(width=max(4.15 * prob[k], 0.03), height=0.2, stroke_width=0).set_fill(GILT if prob[k] > 0.5 else RULE, 1).move_to([2.2, y + 0.11, 0], LEFT).align_to([2.2, 0, 0], LEFT))
        self.until(24.6)
        self.play(Create(self.rule, run_time=0.5), LaggedStart(*[FadeIn(r, shift=RIGHT * 0.15) for r in rows], lag_ratio=0.2), run_time=0.9)
        self.until(26.05)
        self.play(rows[1].animate.set_color(DEEP), run_time=0.25)
        self.until(27.05)
        self.play(rows[1].animate.set_color(MUTED), rows[2].animate.set_color(DEEP), run_time=0.25)
        self.play(*[GrowFromEdge(b, LEFT) for b in bars], run_time=0.55, rate_func=OUT)
        self.rows, self.bars = rows, bars

    def variant(self):
        # "and then CLIP": the winning family moves up, its bars go into the diagram, the title changes with them
        icon = VGroup(*[Line([0, -0.13 * i, 0], [w, -0.13 * i, 0], color=c, stroke_width=5) for i, (w, c) in enumerate(((0.1, RULE), (0.1, RULE), (0.5, GILT), (0.1, RULE), (0.1, RULE)))])
        icon.move_to(self.cell(4)).set_z_index(3)
        self.until(28.1)
        self.play(ReplacementTransform(self.bars, icon), self.tag(4, "family", self.title[-6:]), run_time=0.55, rate_func=SOFT)
        self.icons = VGroup(icon)
        title, tool = B("Pick the variant", X, TITLE_Y, TITLE, DEEP, LEFT), B("CLIP", X, TOOL_Y, NAME, READY, LEFT)
        note, head = B("a ready-made model", X, NOTE_Y, BODY, MUTED, LEFT), B("Daytona", X, ROW_Y, BODY, DEEP, LEFT)
        rest = VGroup(*[r for i, r in enumerate(self.rows) if i != 2])
        self.morph([(self.title, title), (self.tool, tool), (self.note, note), (self.rows[2], head)], FadeOut(rest, run_time=0.3), t=0.75)
        self.title, self.tool, self.note = title, tool, note
        self.look(178, 230, 31.85)
        big = self.big
        rim = Rectangle(width=big.width, height=big.height, color=DEEP, stroke_width=5).move_to(big)
        self.until(31.9)
        note = B("reads both images and text", X, NOTE_Y, BODY, MUTED, LEFT)
        self.morph([(self.note, note)], Create(rim))
        self.note = note
        lines = VGroup(*[VGroup(B(a, X, y, BODY, MUTED, LEFT), B(b, 1.75, y, BODY, MUTED, LEFT)) for (a, b), y in zip(
            (("white dial", "ceramic bezel"), ("black dial", "ceramic bezel"), ("black dial", "steel bezel")), (ROW_Y - 0.75, ROW_Y - 1.45, ROW_Y - 2.15))])
        self.until(32.7)
        self.play(FadeOut(rim), LaggedStart(*[AnimationGroup(*[FadeIn(w, shift=DOWN * 0.3) for w in r]) for r in lines], lag_ratio=0.3), run_time=0.8)
        # "it picks from descriptions": it reads them one after the other
        for t, i in ((34.1, 0), (34.85, 2), (35.6, 1)):
            self.until(t)
            self.play(*[r.animate.set_color(DEEP if j == i else MUTED).set_opacity(1 if j == i else 0.55) for j, r in enumerate(lines)], run_time=0.3)
        # "black dial, ceramic bezel": the words and the parts they talk about
        base = view(32, 230).astype(np.float32)
        yy, xx = np.mgrid[:700, :700]
        d = np.hypot(xx - 350, yy - 350) * 460 / 700  # distance from the middle, in photo pixels
        soft = lambda r: np.clip((r - d) / 3 + 0.5, 0, 1)
        dial, bezel = soft(178), soft(229) - soft(181)
        paper = CREAM * 255

        def light(before, after):
            def go(m, t):
                k = (0.2 + 0.8 * (before + (after - before) * t))[..., None]
                m.pixel_array = rgba((base * k + paper * (1 - k)).astype(np.uint8))
            return UpdateFromAlphaFunc(big, go, run_time=0.45)
        whole, marks = np.ones_like(d), VGroup()
        for t, word, was, now in ((36.7, lines[1][0], whole, dial), (37.4, lines[1][1], dial, bezel)):
            w = Line(word.get_corner(DL) + DOWN * 0.1, word.get_corner(DR) + DOWN * 0.1, color=GILT, stroke_width=3)
            self.until(t)
            self.play(Create(w, run_time=0.45), light(was, now))
            marks.add(w)
        icon = VGroup(*[Line([0, -0.15 * i, 0], [w, -0.15 * i, 0], color=c, stroke_width=4) for i, (w, c) in enumerate(((0.46, RULE), (0.5, DEEP), (0.4, RULE)))])
        icon.move_to(self.cell(5)).set_z_index(3)
        self.until(38.5)
        self.play(FadeOut(lines, scale=0.13, target_position=icon), FadeIn(icon, scale=3), FadeOut(marks, run_time=0.2), FadeOut(head, self.rule, run_time=0.3), self.tag(5, "variant", self.title[-7:]), run_time=0.7, rate_func=SOFT)
        self.icons.add(icon)

    def cost(self):
        # "that is three neural networks on a GPU"
        self.until(39.25)
        chain = self.chain = Group(self.links, self.rects, self.thumbs, self.icons, self.tags)
        k, y, net_y = CELL / self.rects[0].width, -2.55, -0.82
        x = [(-2.5 + i) * PITCH - CELL / 2 for i in range(6)]
        clip, one = B("CLIP", x[5], net_y, BODY - 4, READY, LEFT), B("Version one", L, y, NAME + 8, DEEP, LEFT)
        mid = self.rects.get_center()
        self.play(FadeOut(self.note, self.big, self.credit), run_time=0.25)
        self.morph([(self.title, one), (self.tool, clip)], chain.animate.scale(k, about_point=mid).shift(np.array([0, 1.0, 0]) - mid), t=0.85)
        nets = VGroup(clip)
        for t, i, s, c in ((40.6, 1, "Grounding DINO", READY), (40.9, 4, "EfficientNet", MINE)):
            n = B(s, x[i], net_y, BODY - 4, c, LEFT)
            self.until(t)
            self.play(FadeIn(n, shift=DOWN * 0.15), self.rects[i].animate.set_stroke(c, 6), *([self.rects[5].animate.set_stroke(READY, 6)] if i == 4 else []), run_time=0.3)
            nets.add(n)
        jobs = self.tags
        facts = VGroup(B("3 neural networks", L, y, NAME + 8, DEEP, LEFT), B("1 GPU", 0, y, NAME + 8, DEEP, LEFT))
        gap = 0.95  # the same space between the three facts
        facts[1].shift(RIGHT * (facts[0].get_right()[0] + gap - facts[1].get_left()[0]))
        self.until(41.25)
        self.morph([(one, facts[0])], t=0.65)
        self.until(42.7)
        self.play(FadeIn(facts[1], shift=UP * 0.15), run_time=0.3)
        # "if nobody had used the site for a while": it falls asleep, then wakes box by box
        shades = VGroup(*[Rectangle(width=CELL + 0.1, height=CELL + 0.1, stroke_width=0).set_fill(BG, 0).move_to(self.cell(i)).set_z_index(4) for i in range(1, 6)])
        self.add(shades)
        self.until(44.0)
        self.play(shades.animate.set_fill(BG, 0.82), nets.animate.set_opacity(0.3), jobs[1:].animate.set_opacity(0.3), run_time=1.1)
        clock = [B(f"{k} s", facts[1].get_right()[0] + gap, y, NAME + 8, WRONG, LEFT) for k in range(41)]
        for c in clock[1:]:
            c.shift(RIGHT * 30)
        nums, state = VGroup(*clock), [0]
        self.until(46.4)
        self.play(FadeIn(clock[0]), run_time=0.15)
        self.add(nums)

        def tick_(_, a):
            k = int(round(40 * a))
            clock[state[0]].shift(RIGHT * 30)
            clock[k].shift(LEFT * 30)
            state[0] = k
            for i, r in enumerate(shades):
                r.set_fill(BG, 0.82 * (1 - np.clip(a * 5.2 - i, 0, 1)))
        self.play(UpdateFromAlphaFunc(Group(nums, shades), tick_), run_time=1.15, rate_func=linear)
        wake = B("to wake up", clock[40].get_right()[0] + 0.22, y, NAME + 8, DEEP, LEFT)
        self.play(FadeIn(wake), nets.animate.set_opacity(1), jobs[1:].animate.set_opacity(1), run_time=0.3)
        self.remove(shades)
        self.rest, self.fact = VGroup(nets, facts[1], nums, wake), facts[0]

    def score(self):
        # "but the test came back with 99.2% accuracy": 124 of every 125 test photos
        self.until(49.0)
        label = B("right, on my own test photos", L, -1.35, BODY, MUTED, LEFT)
        self.play(FadeOut(self.rest), self.rects.animate.set_stroke(DEEP, 2.5), run_time=0.25)
        small, mid = 0.76 / CELL, self.rects.get_center()
        to = np.array([L + self.rects.width * small / 2, 3.2, 0])
        self.morph([(self.fact, label)], self.chain.animate.scale(small, about_point=mid).shift(to - mid), t=0.8)
        cols, rows, n, miss = 14, 9, 90, 80
        match = json.loads((A.parents[3] / "assets/referencePhotoMatches.json").read_text("utf8"))
        files = sorted({GALLERY / p["file"] for v in match.values() for ref in v.values() for p in ref if "swisswatchexpo" in p["credit"] and (GALLERY / p["file"]).exists()})
        tiles, step = [], 0
        while len(tiles) < 125:
            im = Image.open(files[step]).convert("RGB").resize((n, n), Image.LANCZOS)
            step += 3
            a = np.asarray(im)
            if min(a[2:14, 2:14].min(), a[-14:, -14:].min()) > 235:  # plain white shop photos only
                tiles.append((a * CREAM).astype(np.uint8))
        wall = np.zeros((rows * n, cols * n, 4), np.uint8)
        cell = lambda i: (i // cols * n, i % cols * n)
        for i, a in enumerate(tiles):
            r, c = cell(i)
            wall[r:r + n, c:c + n, :3] = a
        show = ImageMobject(wall)
        show.width = 6.4
        show.move_to([3.3, -0.95, 0])

        def reveal(m, a):
            arr = wall.copy()
            for i in range(125):
                r, c = cell(i)
                arr[r:r + n, c:c + n, 3] = int(255 * np.clip(a * 135 - i, 0, 10) / 10)
            m.pixel_array = arr
        num = [B(rf"{v:.1f}\%", L, -0.55, 150, DEEP, LEFT) for v in (0, 12.4, 27.9, 41.3, 55.8, 68.2, 79.1, 88.4, 94.6, 98.4, 99.2)]
        for m in num[1:]:
            m.shift(RIGHT * 30)
        digits, live = VGroup(*num), [0]
        self.until(50.1)
        self.add(show)
        self.play(FadeIn(num[0]), run_time=0.1)
        self.add(digits)

        def count(_, a):
            reveal(show, a)
            k = min(int(a * 10.999), 10)
            num[live[0]].shift(RIGHT * 30)
            num[k].shift(LEFT * 30)
            live[0] = k
        self.play(UpdateFromAlphaFunc(Group(show, digits), count), run_time=1.35, rate_func=OUT)
        credit = B("photos: swisswatchexpo.com", show.get_left()[0], -3.65, SMALL, MUTED, LEFT)
        self.play(FadeIn(credit), run_time=0.3)
        self.play(show.animate.scale(1.03), run_time=55.6 - self.renderer.time, rate_func=rate_functions.ease_in_out_sine)
        # "yeah, that was pretty easy": the single miss
        r, c = cell(miss)
        u = show.width / cols
        box = Square(u, color=WRONG, stroke_width=3).move_to(show.get_corner(UL) + np.array([(c / n + 0.5) * u, -(r / n + 0.5) * u, 0]))
        one = B("about 1 miss in 125", L, -1.35, BODY, WRONG, LEFT)
        self.until(55.6)
        self.morph([(label, one)], Create(box))
        self.play(Group(show, box).animate.scale(1.03), run_time=58.45 - self.renderer.time, rate_func=rate_functions.ease_in_out_sine)
