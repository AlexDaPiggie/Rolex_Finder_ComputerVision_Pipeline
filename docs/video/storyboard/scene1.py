"""Scene 1: copy a photo, paste it, press Find, read the answer, check it on Google."""
from kit import *
from scene0 import PAGE, slots

SITE = A / "site"
K = (7.111 - PAGE) / 384  # page units for one website pixel in the panel
TOP = 45
REF = "126500LN"


def panel(name):
    im = Image.open(SITE / f"{name}.png").convert("RGB").crop((0, TOP * 3, 384 * 3, int((TOP + 8 / K) * 3)))
    m = ImageMobject(np.asarray(im))
    m.width = 7.111 - PAGE + 0.01
    return m.move_to([(PAGE + 7.111) / 2, 0, 0])


def spot(x, y):
    """A point of the website panel on the page."""
    return np.array([PAGE + x * K, 4 - (y - TOP) * K, 0])


def print_(arr, h):
    """A photo with a slim paper edge, like the site shows it."""
    im = pic(arr, h)
    return Group(Rectangle(width=im.width + 0.24, height=im.height + 0.24, stroke_width=1.2, color=RULE).set_fill(PAPER, 1), im)


class Scene1(Told):
    n = 1

    def construct(self):
        shot = np.asarray(Image.open(A / "panda.jpg").convert("RGB").crop((0, 125, 1049, 1174)))
        # ---- the last picture of scene 0
        street = ImageMobject(str(A / "street.jpg"))
        street.scale_to_fit_height(8).move_to([-4.10, 0, 0])
        full = pic(shot, 8.02).move_to([PAGE - 4.0, -8.25, 0])
        page = Rectangle(width=8, height=8.4, stroke_width=0).set_fill(BG, 1).move_to([PAGE + 4, 0, 0]).set_z_index(1)
        name, row = B("Rolex", 1.8, 0.55, 124, DEEP, LEFT).set_z_index(2), slots(1.8, -1.0).set_z_index(2)
        label = B("reference number", 1.8, -1.66, 36, MUTED, LEFT).set_z_index(2)
        self.add(street, full, page, name, row, label)

        # "you can find a photo": one more flick, then the picture becomes a print
        self.until(0.8)
        self.play(street.animate.shift(UP * 8.25), full.animate.shift(UP * 8.25), run_time=0.75, rate_func=OUT)
        self.remove(street)
        mine = print_(shot, 5.2).move_to([-3.11, 0.75, 0])
        edge = mine[0].copy()
        self.until(1.75)
        full.set_z_index(0.5)
        edge.scale_to_fit_height(8.4).move_to(full)
        self.play(Transform(edge, mine[0]), full.animate.scale_to_fit_height(5.2).move_to(mine), run_time=0.7, rate_func=SOFT)
        self.remove(edge, full)
        self.add(mine)

        # "copy this photo and paste it into Rolex Finder": both shortcuts stay until Find is pressed
        left = mine.get_left()[0]
        cc, vv = shortcut("C", "copy", left, -2.98), shortcut("V", "paste", left + 2.8, -2.98)
        for g in (cc, vv):
            g.scale(0.94, about_point=g.get_left())
        self.play(FadeIn(cc), run_time=0.25)
        self.until(2.95)
        self.play(press(cc), run_time=0.5)
        copy = mine.copy().set_z_index(6)
        empty, photo_, busy = [panel(s).set_z_index(3) for s in ("empty", "photo", "busy")]
        empty.shift(RIGHT * 6.3)
        self.add(copy)
        self.play(empty.animate.shift(LEFT * 6.3), copy.animate.shift([0.16, 0.16, 0]), run_time=0.6, rate_func=SOFT)
        self.play(FadeIn(vv), run_time=0.2)
        self.until(4.35)
        self.play(press(vv), run_time=0.4)
        self.play(copy.animate.scale(208 * K / 5.2).move_to(spot(191.5, 264.8)), run_time=0.8, rate_func=SOFT)
        self.play(FadeIn(photo_), run_time=0.25)
        self.remove(copy, empty)

        # "press the button Find"
        hand = cursor((2.2, -4.3))
        self.until(6.45)
        self.play(hand.animate.shift(spot(200, 500) - hand.get_corner(UL)), run_time=0.95, rate_func=SOFT)
        self.until(7.6)
        self.play(hand.animate.scale(0.82, about_point=hand.get_corner(UL)), run_time=0.1)
        self.add(busy)
        self.remove(photo_)
        self.play(hand.animate.scale(1 / 0.82, about_point=hand.get_corner(UL)), run_time=0.12)

        # "you would see Daytona, Panda dial": the panel leaves, the page has the answer
        self.remove(name, row, label)
        row, label = slots(1.8, -1.35).set_z_index(2), B("reference number", 1.8, -2.01, 36, MUTED, LEFT).set_z_index(2)
        self.add(row, label)
        self.until(9.4)
        self.play(busy.animate.shift(RIGHT * 6.3), FadeOut(hand), FadeOut(cc), FadeOut(vv), mine.animate.set_y(0), run_time=0.7, rate_func=SOFT)
        self.remove(busy)
        fam = B("Daytona", 1.8, 0.95, 112, DEEP, LEFT).set_z_index(2)
        dial = B("Panda dial", 1.8, 0.02, 54, MID, LEFT).set_z_index(2)
        self.until(11.65)
        self.play(FadeIn(fam), run_time=0.4)
        self.until(13.7)
        self.play(FadeIn(dial), run_time=0.4)
        # "126500LN": every empty place gets its character
        digits = VGroup(*[B(c, s.get_center()[0], -1.2, 60, DEEP) for c, s in zip(REF, row)]).set_z_index(2)
        for t, d in zip((15.4, 15.65, 15.95, 16.25, 16.5, 16.8, 17.1, 17.4), digits):
            self.until(t)
            self.play(FadeIn(d, shift=DOWN * 0.12), run_time=0.16)

        # "the closest real photo to compare it with"
        other = print_(np.asarray(Image.open(A.parents[3] / "front_end/public/reference_gallery/2468fa8272654886.jpg").convert("RGB")), 3.3)
        a, b = np.array([-5.05, 0.35, 0]), np.array([-1.2, 0.35, 0])
        other.move_to(b)
        self.until(18.3)
        self.play(Transform(mine[0], other[0].copy().move_to(a)), mine[1].animate.scale(3.3 / 5.2).move_to(a), run_time=0.7, rate_func=SOFT)
        la, lb = B("your photo", a[0] - 1.77, -1.95, 34, INK, LEFT), B("closest match", b[0] - 1.77, -1.95, 34, INK, LEFT)
        credit = B("photo: swisswatchexpo.com", b[0] - 1.77, -2.4, 24, MUTED, LEFT)
        self.play(FadeIn(other, shift=LEFT * 0.4), FadeIn(la), FadeIn(lb), FadeIn(credit), run_time=0.6)
        # the same three parts, joined by a hairline
        links = VGroup()
        for (u, v), (p, q) in (((0.485, 0.205), (0.481, 0.136)), ((0.386, 0.435), (0.342, 0.469)), ((0.483, 0.546), (0.481, 0.634))):
            s, e = at(mine[1], u, v), at(other[1], p, q)
            links.add(VGroup(Circle(0.13, color=GILT, stroke_width=2.5).move_to(s), Line(s + [0.13, 0, 0], e - [0.13, 0, 0], color=GILT, stroke_width=2), Circle(0.13, color=GILT, stroke_width=2.5).move_to(e)))
        self.until(21.0)
        self.play(LaggedStart(*[LaggedStart(*[Create(x) for x in g], lag_ratio=0.5) for g in links], lag_ratio=0.45), run_time=1.6)

        # "in case you don't trust me": the real result page
        site = ImageMobject(np.asarray(Image.open(SITE / "result.png").convert("RGB").crop((0, 0, 3840, 2400))))
        site.width = 14.24
        site.set_z_index(7).align_to([0, 4, 0], UP).shift(DOWN * 8.1)
        self.until(23.45)
        self.play(site.animate.shift(UP * 8.1), run_time=0.9, rate_func=SOFT)
        self.remove(*[m for m in self.mobjects if m is not site])
        web = lambda x, y: np.array([-7.12 + x * site.width / 1280, 4 - y * site.width / 1280, 0])
        hand = cursor(web(860, 700))
        self.until(25.0)
        self.play(FadeIn(hand), run_time=0.2)
        link, z = web(600, 657), 1.9
        goal = np.array([0.3, -1.1, 0])  # where the link rests after the push in
        self.until(26.5)
        self.play(site.animate.scale(z, about_point=link).shift(goal - link), hand.animate.shift(goal - hand.get_corner(UL)), run_time=1.4, rate_func=SOFT)
        self.until(28.35)
        self.play(hand.animate.scale(0.82, about_point=hand.get_corner(UL)), run_time=0.12, rate_func=there_and_back)

        # "check the result out on your own": your photo stays, Google scrolls beside it
        film = cv2.VideoCapture(str(A.parents[3] / "front_end/public/demo/rolex-demo.mp4"))
        frames = []
        film.set(cv2.CAP_PROP_POS_FRAMES, int(32.35 * 30))
        for _ in range(100):
            f = cv2.cvtColor(film.read()[1], cv2.COLOR_BGR2RGBA)
            frames.append(f[76:800, 6:569].copy())
        web_ = ImageMobject(frames[0])
        web_.height = 8.02
        web_.move_to([PAGE + web_.width / 2, 0, 0]).set_z_index(8)
        big = pic(shot, 8.02).move_to([PAGE - 4.0, 0, 0]).set_z_index(8)
        self.play(FadeIn(big), FadeIn(web_), run_time=0.3)
        self.remove(site, hand)
        self.play(UpdateFromAlphaFunc(web_, lambda m, k: setattr(m, "pixel_array", frames[int(k * 99)])), run_time=31.4 - self.renderer.time, rate_func=linear)
        self.wait(0.3)
