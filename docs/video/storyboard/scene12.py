"""Scene 12: where it still fails, what made it better, and the link. The 294 test photos carry the whole scene."""
from scene1 import SITE
from scene9 import *

config.tex_dir = str(Path(__file__).parent / "media/Tex")  # keep the drawn text between renders

DATA12 = json.loads((A / "scene12.json").read_text("utf8"))
SHOWN12 = {**SHOWN, "yacht_master": "Yacht-Master", "cellini": "Cellini", "turn_o_graph": "Turn-O-Graph", "oysterquartz": "Oysterquartz",
           "sky_dweller": "Sky-Dweller", "land_dweller": "Land-Dweller"}
TEST = DATA12["photos"]
N294 = len(TEST)
NUM12 = -1.7
GIANT = 2.0  # how much the last score grows
BAND_C, BAND_U = 42, 12.7 / 42
# the Datejusts: right ones in a block left, the mistakes in rows right
DJ_U, DJ_TOP, DJ_X, DJ_ROW = 0.62, 1.95, -0.5, 0.744
# all families as columns, then the five rare ones as rows
FAM_W, FAM_U, FAM_BASE = 12.7 / 14, 0.212, -2.5
RARE_X, RARE_U, RARE_TOP, RARE_STEP, RARE_SCORE = -2.75, 0.82, 1.55, 0.98, 3.85
# the Tudor and the closest Rolex: two pictures of the same size
PAIR, PAIR_Y, SECOND_X = 4.4, -0.2, -1.5
SURE_X = SECOND_X + PAIR + 0.4
# the last page
SITE_W, SITE_TOP, SITE_X = 7.75, 1.9, -1.4
END12 = json.loads((VOICE / "timing/lengths.json").read_text())[12] + 3.0  # the picture stays a moment after the last word


class Scene12(Scene9):
    n = 12

    def construct(self):
        self.big_number()
        self.fooled()
        self.datejust()
        self.rare()
        self.tudor()
        self.closest()
        self.not_more()
        self.testing()
        self.removing()
        self.website()
        self.links()
        self.try_it()
        self.thanks()

    # ---- the last picture of scene 11: 91%, one square per test photo
    def big_number(self):
        right = [i for i, p in enumerate(TEST) if p["true"] == p["guess"]]
        wrong = [i for i, p in enumerate(TEST) if p["true"] != p["guess"]]
        self.seq = right + wrong  # right ones first, so the green part of the band is one piece
        self.n_right = len(right)
        photos = [np.asarray(Image.open(A / f"s12/{i:03d}.jpg").convert("RGB")) for i in range(N294)]
        t = DATA12["tudor"]["tudor"]
        self.order = t["order"]
        walls = [np.asarray(Image.open(ROOT / f"assets/gallery/variants/{v}.jpg").convert("RGB").resize((s, s), Image.LANCZOS)) for v, s in zip(self.order, [800] + [150] * 98)]
        ok = set(right)
        self.w = w = Stage(photos + [flat(DEEP)] * N294 + walls, [flat(DEEP) if i in ok else flat(RULE) for i in range(N294)] + [flat(RULE)] * N294 + [None] * 99)
        self.sq = np.arange(N294) + N294
        self.var = np.arange(99) + 2 * N294
        w.s[:, O] = 0
        self.band(w.s, self.sq, 1.6)
        w.s[self.sq, MIX] = np.arange(N294) >= self.n_right
        w.s[self.sq, O] = 1
        self.num, self.lab = B(r"91\%", L, -2.95, BIG, DEEP, LEFT), B("of 294 real photos", L + 3.3, -2.95, NAME, MUTED, LEFT)
        self.add(w.draw(), self.num, self.lab)
        # "I don't want to end on a big number": it takes over the page
        g = w.s.copy()
        self.band(g, self.sq, 3.4)
        g[self.sq, O] = 1
        wait = np.repeat(np.arange(BAND_C), 7)[:N294] / BAND_C
        self.until(1.6)
        big = B(r"91\%", L, NUM12, BIG * GIANT, DEEP, LEFT)
        lab = B("of 294 real photos", L, NUM12 - 0.95, NAME, MUTED, LEFT)
        full = np.zeros(len(g))
        full[self.sq] = wait
        self.play(w.to(g, 1.5, full, 0.3), Transform(self.num, big, run_time=1.4, rate_func=SOFT), Transform(self.lab, lab, run_time=1.4, rate_func=SOFT))
        self.remove(self.num, self.lab)
        self.num, self.lab = big, lab
        self.add(big, lab)

    def band(self, g, ids, top, u=BAND_U, rows=7, x0=L):
        for n, i in enumerate(ids):
            box_(g, i, x0 + (n // rows + 0.5) * u, top - (n % rows + 0.5) * u, u * 0.93, u * 0.93, g[i, O])

    def score(self, count):
        """The band shows this many right photos."""
        g = self.w.s.copy()
        g[self.sq, MIX] = np.arange(N294) >= count
        return g

    # ---- "the big number was what fooled me in the previous versions"
    def fooled(self):
        w = self.w
        wait = np.zeros(len(w.s))
        wait[self.sq] = np.arange(N294) / N294
        num, lab = B(r"99.2\%", L, NUM12, BIG * GIANT, DEEP, LEFT), B("version one, on my own test photos", L, NUM12 - 0.95, NAME, MUTED, LEFT)
        self.until(4.5)
        self.morph([(self.num, num), (self.lab, lab)], w.to(self.score(292), 0.9, wait, 0.4), t=0.9)
        n2, l2 = B(r"33\%", L, NUM12, BIG * GIANT, WRONG, LEFT), B("version one, on real photos", L, NUM12 - 0.95, NAME, MUTED, LEFT)
        self.until(6.15)
        self.morph([(num, n2), (lab, l2)], w.to(self.score(97), 1.0, 1 - wait, 0.4), t=1.0)
        self.num, self.lab = n2, l2

    # ---- "our current one still mixes up Datejust with their own relatives"
    def datejust(self):
        w = self.w
        dj = [i for i in self.seq if TEST[i]["true"] == "datejust"]
        good, bad = [i for i in dj if TEST[i]["guess"] == "datejust"], [i for i in dj if TEST[i]["guess"] != "datejust"]
        # the squares turn back into today's photos
        self.until(8.55)
        g = self.score(self.n_right)
        self.band(g, self.sq, 1.6)  # room for the title
        self.title = B("Where it still fails", L, HEAD, TITLE, DEEP, LEFT)
        self.play(FadeOut(self.num, self.lab, run_time=0.35), w.to(g, 0.6), Succession(Wait(0.3), FadeIn(self.title, shift=RIGHT * 0.15, run_time=0.4)))
        w.s[:N294] = w.s[N294:2 * N294][np.argsort(self.seq)]
        w.s[:N294, O] = 1
        w.s[self.sq, O] = 0
        g = w.s.copy()
        g[:N294, MIX] = 0
        self.play(w.to(g, 0.5))
        g = w.s.copy()
        g[:N294, O] = 0
        for n, i in enumerate(dj):
            box_(g, i, L + (n // 6 + 0.5) * DJ_U, DJ_TOP - (n % 6 + 0.5) * DJ_U, DJ_U * 0.95, DJ_U * 0.95)
        foot = DJ_TOP - 6 * DJ_U - 0.62
        w.top = [int(i) for i in dj]
        all54 = B("54 Datejusts", L, foot, NAME, INK, LEFT)
        self.play(w.to(g, 0.95), Succession(Wait(0.55), FadeIn(all54, run_time=0.35)))
        # the mistakes walk over to the family they were taken for
        fams = sorted({TEST[i]["guess"] for i in bad}, key=lambda f: -sum(TEST[i]["guess"] == f for i in bad))
        g = w.s.copy()
        names, wait = VGroup(), np.zeros(len(w.s))
        for r, f in enumerate(fams):
            y = DJ_TOP - DJ_ROW / 2 - r * DJ_ROW
            names.add(B(SHOWN12[f], DJ_X, y - 0.13, NAME, WRONG, LEFT))
            for n, i in enumerate([i for i in bad if TEST[i]["guess"] == f]):
                box_(g, i, DJ_X + 3.5 + n * DJ_ROW, y, 0.71, 0.71)
                wait[i] = (r + 0.3 * n) / (len(fams) + 0.6)
        w.top = [int(i) for i in bad]
        left, right_ = B(f"{len(good)} of 54 Datejusts right", L, foot, NAME, INK, LEFT), B(f"{len(bad)} taken for a relative", DJ_X, foot, NAME, WRONG, LEFT)
        self.until(11.3)
        self.retitle("Datejust, or a relative?", w.to(g, 1.7, wait, 0.45), Succession(Wait(0.35), LaggedStart(*[FadeIn(m, shift=RIGHT * 0.15) for m in names], lag_ratio=0.3, run_time=1.1)), t=0.9)
        self.until(13.0)
        self.morph([(all54, left)], FadeIn(right_, run_time=0.5), t=0.6)
        self.words = VGroup(left, right_, names)

    # ---- "for some rare families, I only have a handful of test photos"
    def rare(self):
        w = self.w
        fams = {}
        for i in self.seq:
            fams.setdefault(TEST[i]["true"], []).append(i)
        fams = sorted(fams.items(), key=lambda q: -len(q[1]))
        few = fams[-5:]
        g, nums = w.s.copy(), VGroup()
        g[:N294, MIX] = 0
        wait = np.zeros(len(g))
        for c, (_, ids) in enumerate(fams):
            for n, i in enumerate(ids):
                box_(g, i, L + c * FAM_W + (n % 4 + 0.5) * FAM_U, FAM_BASE + (n // 4 + 0.5) * FAM_U, FAM_U * 0.94, FAM_U * 0.94)
                if w.s[i, O] < 0.01:  # photos that were away grow from the ground
                    w.s[i] = g[i]
                    w.s[i, [Y, H, O]] = FAM_BASE, 0.01, 0
                wait[i] = c / 13
            nums.add(B(str(len(ids)), L + c * FAM_W, FAM_BASE + int(np.ceil(len(ids) / 4)) * FAM_U + 0.14, BODY, INK if c < 9 else GILT_INK, LEFT))
        w.top = []
        note = B("test photos in each of the 14 families", L, FAM_BASE - 0.62, BODY, MUTED, LEFT)
        self.until(13.95)
        self.play(FadeOut(self.words), run_time=0.2)
        self.retitle("The rare families", w.to(g, 1.1, wait, 0.35), Succession(Wait(0.45), LaggedStart(*[FadeIn(m, shift=UP * 0.12) for m in nums], lag_ratio=0.06, run_time=0.6)), FadeIn(note, run_time=0.5), t=0.9)
        # the five smallest come forward
        g = w.s.copy()
        g[:N294, O] = 0
        rows, scores = VGroup(), VGroup()
        keep = []
        wait = np.zeros(len(g))
        for r, (f, ids) in enumerate(few):
            y = RARE_TOP - r * RARE_STEP
            rows.add(B(SHOWN12[f], L, y - 0.13, NAME, INK, LEFT))
            for n, i in enumerate(ids):
                box_(g, i, RARE_X + (n + 0.5) * (RARE_U + 0.05), y, RARE_U, RARE_U)
                wait[i] = r / 4
                keep.append(int(i))
            scores.add(B(f"{sum(TEST[i]['guess'] == f for i in ids)} of {len(ids)} right", RARE_SCORE, y - 0.13, NAME, INK, LEFT))
        w.top = keep
        self.until(16.3)
        self.retitle("Only a handful of photos", w.to(g, 1.3, wait, 0.3), FadeOut(note, nums[:9], run_time=0.3),
                     *[ReplacementTransform(nums[9 + r], rows[r], rate_func=SOFT, run_time=1.1) for r in range(5)], t=0.9)
        self.until(18.0)
        self.play(LaggedStart(*[FadeIn(m, shift=RIGHT * 0.15) for m in scores], lag_ratio=0.2), run_time=0.8)
        # "I honestly cannot tell you how good it is"
        marks = [B("?", RARE_SCORE, RARE_TOP - r * RARE_STEP - 0.13, NAME, GILT_INK, LEFT) for r in range(5)]
        self.until(19.65)
        new = B("So I can't say how good it is", L, HEAD, TITLE, DEEP, LEFT)
        self.morph([(self.title, new), *[(s, m) for s, m in zip(scores, marks)]], t=0.9)
        self.title = new
        self.words = VGroup(rows, *marks)

    # ---- "if you show it another brand, like a Tudor for example"
    def tudor(self):
        w = self.w
        g = w.s.copy()
        g[:N294, O] = 0
        g[:N294, [W, H]] *= 0.6
        self.until(21.85)
        self.play(FadeOut(self.words, run_time=0.3), w.to(g, 0.45))
        w.top = []
        im = Image.open(A / "tudor.jpg").convert("RGB")
        s = im.width
        im = im.crop((0, 255, s, 255 + s))
        self.tud = pic(im, PAIR).move_to([L + PAIR / 2 - 6.5, PAIR_Y, 0])
        foot = self.foot = PAIR_Y - PAIR / 2 - 0.6
        name = B("a Tudor", L, foot, NAME, INK, LEFT)
        self.retitle("Another brand", self.tud.animate(run_time=1.1, rate_func=OUT).shift(RIGHT * 6.5), t=0.8)
        self.until(25.1)
        self.play(FadeIn(name, shift=RIGHT * 0.15), run_time=0.4)
        # "it will not say: I don't know"
        self.want = B("what it should say", SECOND_X, 0.55, BODY, MUTED, LEFT)
        self.idk = B("I don't know", SECOND_X, -0.5, 110, DEEP, LEFT)
        self.until(26.55)
        self.play(FadeIn(self.want, run_time=0.3), Write(self.idk, run_time=0.9))
        self.strike = Line(self.idk.get_left() + LEFT * 0.12, self.idk.get_right() + RIGHT * 0.12, color=WRONG, stroke_width=6).set_y(-0.2)
        self.play(Create(self.strike), run_time=0.4, rate_func=SOFT)
        self.tname = name

    # ---- "it would just simply give you the closest Rolex it could find"
    def closest(self):
        w = self.w
        cols, u = 11, PAIR / 9
        spot = np.random.default_rng(5).permutation(99)
        for k, i in enumerate(self.var):
            c, r = spot[k] % cols, spot[k] // cols
            box_(w.s, i, SECOND_X + (c + 0.5) * u, PAIR_Y + PAIR / 2 - (r + 0.5) * u, u * 0.94, u * 0.94, 0)
        g, wait = w.s.copy(), np.zeros(len(w.s))
        g[self.var, O] = 1
        wait[self.var] = (spot % cols + spot // cols) / 18
        all99 = B("all 99 Rolexes it knows", SECOND_X, self.foot, NAME, INK, LEFT)
        self.until(28.45)
        self.play(FadeOut(self.want, self.idk, self.strike), run_time=0.25)
        self.retitle("It picks the closest Rolex", w.to(g, 0.8, wait, 0.4), FadeIn(all99, run_time=0.5), t=0.8)
        # the least alike go first
        g, wait = w.s.copy(), np.zeros(len(w.s))
        g[self.var[1:], O] = 0
        g[self.var[1:], W] = g[self.var[1:], H] = u * 0.3
        wait[self.var] = 1 - np.arange(99) / 98
        self.play(w.to(g, 1.45, wait, 0.75))
        t = DATA12["tudor"]["tudor"]
        g = w.s.copy()
        box_(g, self.var[0], SECOND_X + PAIR / 2, PAIR_Y, PAIR, PAIR)
        said = B(f"it says {SHOWN12[t['family']]}", SECOND_X, self.foot, NAME, WRONG, LEFT)
        self.morph([(all99, said)], w.to(g, 0.8), t=0.8)
        sure = VGroup(B(f"{100 * t['sure']:.0f}" + r"\%", SURE_X, PAIR_Y + 0.0, BIG * 0.8, WRONG, LEFT), B("sure of it", SURE_X, PAIR_Y - 0.6, NAME, MUTED, LEFT))
        self.until(32.0)
        self.play(FadeIn(sure, shift=RIGHT * 0.15), run_time=0.45)
        self.words = VGroup(said, sure, self.tname)

    # ---- "the biggest improvements didn't come from adding more complicated features"
    def not_more(self):
        w = self.w
        self.rects, self.links_, self.thumbs, self.icons, self.names, self.tools = self.diagram()
        cells = self.cells = [Group(self.rects[i], self.thumbs[i] if i < 4 else self.icons[i - 4], self.names[i], *([self.tools[{1: 0, 4: 1, 5: 2}[i]]] if i in (1, 4, 5) else [])) for i in range(6)]
        g = w.s.copy()
        g[:, O] = 0
        self.until(33.35)
        self.play(FadeOut(self.words, run_time=0.3), w.to(g, 0.4), self.tud.animate.scale_to_fit_height(CELL * 0.97).move_to(self.rects[0]), run_time=0.6, rate_func=SOFT)
        self.retitle("What I take away from this", FadeIn(cells[0], run_time=0.5), LaggedStart(*[FadeIn(Group(self.links_[i - 1], cells[i]), shift=LEFT * 0.2) for i in range(1, 6)], lag_ratio=0.25, run_time=1.3), t=0.9)
        self.remove(self.tud)
        chain = Group(*cells, self.links_)
        # more and more boxes push the chain together
        k = 0.62
        pitch, size = PITCH * k, CELL * k
        extra = VGroup()
        for n in range(3):
            c = np.array([L + size / 2 + (6 + n) * pitch, CY, 0])
            extra.add(VGroup(Line(c - RIGHT * (pitch - size / 2), c - RIGHT * size / 2, color=GILT, stroke_width=2.5), Rectangle(width=size, height=size, color=GILT, stroke_width=4).move_to(c),
                             Line(c - RIGHT * 0.22, c + RIGHT * 0.22, color=GILT_INK, stroke_width=5), Line(c - UP * 0.22, c + UP * 0.22, color=GILT_INK, stroke_width=5)))
        corner = np.array([L, CY, 0])
        self.until(37.35)
        self.retitle("Not from adding more", chain.animate.scale(k, about_point=corner), t=0.8)
        for n, m in enumerate(extra):
            self.until(38.3 + 0.42 * n)
            self.play(FadeIn(m, shift=LEFT * 0.5), run_time=0.36, rate_func=OUT)
        # they fall off again
        self.until(39.75)
        self.play(LaggedStart(*[m.animate(rate_func=rate_functions.ease_in_cubic).shift(DOWN * 6.5).rotate(a) for m, a in zip(reversed(extra), (-0.5, 0.35, -0.25))], lag_ratio=0.18),
                  Succession(Wait(0.35), chain.animate(run_time=0.6, rate_func=SOFT).scale(1 / k, about_point=corner)), run_time=0.95)
        self.remove(extra)

    # ---- "it just came from the rigorous testing"
    def testing(self):
        w = self.w
        u, top = 12.7 / 49, -1.62
        w.s[:N294] = 0
        w.s[:N294, Z] = 1
        w.s[:N294, [FX, FY]] = 0.5
        mix = np.random.default_rng(8).permutation(N294)
        for n, i in enumerate(mix):
            box_(w.s, i, L + (n // 6 + 0.5) * u, top - 2.6 - (n % 6 + 0.5) * u, u * 0.94, u * 0.94, 1)
        g, wait = w.s.copy(), np.zeros(len(w.s))
        g[:N294, Y] += 2.6
        wait[mix] = np.arange(N294) / N294
        self.retitle("From testing on real photos", w.to(g, 0.9, wait, 0.4), t=0.8)
        g = w.s.copy()
        g[:N294, MIX] = 1
        self.until(42.0)
        self.play(w.to(g, 1.35, wait, 0.75))

    # ---- "and remove the parts that are not needed"
    def removing(self):
        w, cells, links = self.w, self.cells, self.links_
        self.until(43.45)
        head = B("And from removing parts", L, HEAD, TITLE, DEEP, LEFT)
        x = BOX_X[1] - CELL / 2
        for n, i in enumerate((1, 2, 3, 4)):
            c, link = cells[i], links[i]
            tail = [Group(cells[j], *([links[j]] if j < 5 else [])) for j in range(i + 1, 6)]
            box, face, words = c[0], c[1], c[2:]
            goal = face.copy().stretch(0.002, 0).move_to([x, CY, 0])
            moves = [FadeOut(words, run_time=0.15), box.animate.stretch(0.002, 0, about_edge=LEFT), Transform(face, goal), link.animate.stretch(0.002, 0).move_to([x, CY, 0]), *[m.animate.shift(LEFT * PITCH) for m in tail]]
            if n == 0:
                self.morph([(self.title, head)], *moves, t=0.6)
                self.title = head
            else:
                self.play(*moves, run_time=0.42, rate_func=SOFT)
            self.remove(box, face, *words, link)
        # what is left: photo, model, answer
        first, last, link = cells[0], cells[5], links[0]
        low = NAME_Y
        frame = Rectangle(width=CELL, height=CELL, color=DEEP, stroke_width=2.5).move_to([BOX_X[1], CY, 0])
        seed = frame.copy().scale(0.02).move_to(link)
        wires = VGroup(*[Line([BOX_X[i] + CELL / 2, CY, 0], [BOX_X[i + 1] - CELL / 2, CY, 0], color=DEEP, stroke_width=2.5) for i in (0, 1)])
        half = VGroup(link.copy(), link.copy())
        self.remove(link)
        answer, model = B("answer", BOX_X[2] - CELL / 2, low, NAME, INK, LEFT), B("model", BOX_X[1] - CELL / 2, low, NAME, INK, LEFT)
        sig = B("SigLIP2", BOX_X[1] - CELL / 2, TOOL_Y8, 30, DEEP, LEFT)
        bars = self.layers(0).scale(CELL / END).move_to(frame)
        self.morph([(last[2], answer), (last[3], sig)], last[:2].animate.shift(RIGHT * PITCH), ReplacementTransform(half, wires), ReplacementTransform(seed, frame), Succession(Wait(0.35), FadeIn(bars, model, run_time=0.4)), t=0.8)
        self.short = Group(first, last[:2], wires, answer, model, sig, bars)
        self.frame12 = frame

    # ---- "so the website is rolexfinder.onrender.com": the model box opens into the site
    def website(self):
        w = self.w
        page = lambda n: np.asarray(Image.open(SITE / f"{n}.png").convert("RGB").resize((1920, 1200), Image.LANCZOS))
        h = SITE_W * 0.625
        c = np.array([SITE_X + SITE_W / 2, SITE_TOP - h / 2, 0])
        self.pages = {n: pic(page(n), h).move_to(c) for n in ("empty", "busy", "result")}
        outline = Rectangle(width=SITE_W, height=h, color=RULE, stroke_width=2).move_to(c)
        site = self.pages["empty"]
        k = CELL / h
        small = site.copy().scale(k).stretch_to_fit_width(CELL).move_to(self.frame12)
        g = w.s.copy()
        g[:, O] = 0
        self.until(46.6)
        url = B("rolexfinder.onrender.com", L, HEAD, TITLE, DEEP, LEFT)
        self.add(small, self.frame12)
        self.play(FadeOut(self.short, run_time=0.35), w.to(g, 0.45), FadeIn(small, run_time=0.3), Transform(small, site, rate_func=SOFT), Transform(self.frame12, outline, rate_func=SOFT), FadeOut(self.title, run_time=0.4), run_time=1.1)
        self.remove(small)
        self.add(site, self.frame12)
        self.until(47.95)
        self.play(LaggedStart(*[FadeIn(q, shift=UP * 0.12) for q in url[:11]], lag_ratio=0.2), run_time=0.75)
        self.until(48.95)
        self.play(LaggedStart(*[FadeIn(q, shift=UP * 0.12) for q in url[11:]], lag_ratio=0.2), run_time=1.1)
        self.remove(*url)
        self.add(url)
        self.url = url

    # ---- "the links are below and the code is on GitHub"
    def links(self):
        x = L + 0.32
        a = VGroup(Line([x, 1.35, 0], [x, 0.55, 0]), Line([x - 0.26, 0.82, 0], [x, 0.55, 0]), Line([x + 0.26, 0.82, 0], [x, 0.55, 0])).set_stroke(GILT, 6)
        words = B("links below", L + 0.85, 0.82, NAME, INK, LEFT)
        self.until(50.95)
        self.play(FadeIn(a, shift=DOWN * 0.3), FadeIn(words), run_time=0.5, rate_func=OUT)
        self.play(a.animate(rate_func=there_and_back).shift(DOWN * 0.16), run_time=0.6)
        code = VGroup(B("the code", L, -0.45, BODY, MUTED, LEFT), B("on GitHub", L, -1.05, NAME, INK, LEFT))
        self.until(52.15)
        self.play(FadeIn(code, shift=RIGHT * 0.15), run_time=0.45)
        self.left = VGroup(a, words, code)

    # ---- "so try it out for free"
    def try_it(self):
        k = SITE_W / 1280
        hole = np.array([SITE_X + 191.5 * k, SITE_TOP - 264.8 * k, 0])
        shot = pic(Image.open(A / "panda.jpg").convert("RGB").crop((0, 125, 1049, 1174)), 1.9).move_to([L + 0.95, -5.2, 0])
        hand = cursor((0, 0)).move_to(shot.get_center() + np.array([0.35, -0.35, 0]))
        free = B("free to try", L, -2.15, NAME, GILT_INK, LEFT)
        self.until(53.0)
        self.add(shot, hand)
        self.play(Group(shot, hand).animate.shift(UP * 3.4 + RIGHT * 2.6), run_time=0.65, rate_func=OUT)
        goal = shot.copy().scale_to_fit_height(208 * k).move_to(hole)
        self.play(Transform(shot, goal), hand.animate.move_to(hole + np.array([0.3, -0.3, 0])), run_time=0.6, rate_func=SOFT)
        self.play(FadeIn(self.pages["busy"]), FadeOut(hand), FadeIn(free), run_time=0.25)
        self.remove(shot)
        self.add(self.frame12)
        self.until(55.05)
        self.play(FadeIn(self.pages["result"]), run_time=0.35)
        self.add(self.frame12)
        self.remove(self.pages["empty"], self.pages["busy"])
        self.left.add(free)

    # ---- "and thank you for watching"
    def thanks(self):
        new = B("Thank you for watching", L, HEAD, TITLE, DEEP, LEFT)
        self.until(55.95)
        self.play(self.url.animate.scale(0.5).move_to([L, 0.6, 0], LEFT), FadeOut(self.left[:2], run_time=0.25), Succession(Wait(0.3), LaggedStart(*[FadeIn(q, shift=UP * 0.12) for q in new], lag_ratio=0.1, run_time=0.7)), run_time=1.0, rate_func=SOFT)
        self.until(END12)
