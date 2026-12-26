"""Scene 0: scrolling a feed, stopping at a Rolex, not knowing its reference.

python -m manim -r 1280,720 --fps 30 scene0.py Scene0
"""
import cv2

from style import *

W = 14.3
PAGE = 0.889  # where the photo ends and the page begins


def slots(x, y, n=8, w=0.46, gap=0.13):
    """An empty reference number: one short hairline per character."""
    return VGroup(*[Line([x + i * (w + gap), y, 0], [x + i * (w + gap) + w, y, 0], color=DEEP, stroke_width=2.5) for i in range(n)])


class Magnifier(Group):
    """A round glass that really enlarges the photo under it, with a fine steel edge."""

    def __init__(self, photo, r=0.78, zoom=1.75):
        self.photo, self.r, self.zoom = photo, r, zoom
        self.src = np.asarray(Image.open(A / "street.jpg").convert("RGB"))
        n = 240
        yy, xx = np.mgrid[-1:1:240j, -1:1:240j]
        self.alpha = (np.clip((1 - np.hypot(xx, yy)) * 90, 0, 1) * 255).astype(np.uint8)
        self.n, self.xx, self.yy = n, xx.astype(np.float32), yy.astype(np.float32)
        glass = ImageMobject(np.zeros((n, n, 4), np.uint8))
        glass.height = 2 * r
        super().__init__(glass, Circle(r, color=PAPER, stroke_width=3.5), Circle(r + 0.02, color=INK, stroke_width=1.2))

    def place(self, p):
        self.move_to([p[0], p[1], 0])
        k = self.src.shape[1] / self.photo.width
        c = (np.array([p[0], p[1]]) - self.photo.get_corner(UL)[:2]) * [k, -k]
        f = self.r * k / self.zoom
        im = cv2.remap(self.src, (c[0] + self.xx * f).astype(np.float32), (c[1] + self.yy * f).astype(np.float32), cv2.INTER_CUBIC)
        self[0].pixel_array = np.dstack([im, self.alpha])
        self[0].orig_alpha_pixel_array = self.alpha.copy()
        return self


class Scene0(Scene):
    def until(self, t):
        gap = t - self.renderer.time
        if gap > 0.03:
            self.wait(gap)

    def construct(self):
        feed, y = Group(), 0
        for k, n in enumerate(("gold_1", "jub_2", "dj_1", "street")):
            im = ImageMobject(str(A / f"{n}.jpg"))
            im.width = W
            if k:
                y -= (feed[-1].height + im.height) / 2 + 0.22
            feed.add(im.move_to([0, y, 0]))
        self.add(feed)
        # three flicks of a thumb, the last one stops on "seeing this"
        for t, k, rt in ((0.9, 1, 0.75), (1.65, 2, 0.75), (2.4, 3, 1.0)):
            self.until(t)
            self.play(feed.animate.shift(UP * -feed[k].get_center()[1]), run_time=rt, rate_func=rate_functions.ease_out_expo)
        street = feed[3]
        self.remove(feed)
        self.add(street)

        # "beautiful Rolex": the photo settles on the left page
        page = Rectangle(width=8, height=8.4, stroke_width=0).set_fill(BG, 1).move_to([7.2 + 4, 0, 0])
        name = B("Rolex", 1.8, 0.55, 124, DEEP, LEFT)
        self.until(4.4)
        self.play(street.animate.scale(8 / 683 / (W / 1024)).move_to([-4.10, 0, 0]), page.animate.move_to([PAGE + 4, 0, 0]), run_time=1.2, rate_func=rate_functions.ease_in_out_cubic)
        self.play(FadeIn(name), run_time=0.5)

        # "you don't know where to look": a magnifier tries the likely places and finds nothing
        spots = [(-2.95, 0.75), (-2.2, 0.75), (-2.72, 0.15), (-4.0, -0.95)]  # dial text, bezel, small dial, bracelet
        lens = Magnifier(street)
        lens.place(spots[0])
        self.until(6.3)
        self.play(FadeIn(lens), run_time=0.25)
        for p, q in zip(spots, spots[1:]):
            self.play(UpdateFromAlphaFunc(lens, lambda m, k: m.place(np.array(p) + (np.array(q) - p) * k)), run_time=0.4, rate_func=rate_functions.ease_in_out_cubic)
            self.wait(0.1)

        # "its reference ID": eight empty places
        self.until(8.45)
        row = slots(1.8, -1.0)
        label = B("reference number", 1.8, -1.66, 36, MUTED, LEFT)
        self.play(FadeOut(lens), LaggedStart(*[Create(s) for s in row], lag_ratio=0.15), run_time=0.7)
        self.play(FadeIn(label), run_time=0.3)

        # "here's what you could do": the first place waits for an answer
        caret = Line([1.8 + 0.23, -0.88, 0], [1.8 + 0.23, -0.4, 0], color=DEEP, stroke_width=2.5)
        while self.renderer.time < 11.4:
            self.add(caret)
            self.wait(0.45)
            self.remove(caret)
            self.wait(0.35)
        self.until(12.2)
