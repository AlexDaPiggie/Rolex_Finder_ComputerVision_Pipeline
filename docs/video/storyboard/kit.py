"""Shared by the new scenes: fast picture drawing, word cues, cursor and key caps."""
import json

import cv2

from style import *

VOICE = Path(__file__).parent.parent / "voice"
SOFT, OUT = rate_functions.ease_in_out_cubic, rate_functions.ease_out_expo


def draw_image(self, m, frame):
    """Warp only the part of the frame that the picture covers."""
    s = self.pixel_width / self.frame_width
    p = (np.asarray(m.points[:3, :2]) - self.frame_center[:2]) * [s, -s] + [self.pixel_width / 2, self.pixel_height / 2]
    box = np.vstack([p, p[1] + p[2] - p[0]])
    lo = np.maximum(np.floor(box.min(0)).astype(int) - 1, 0)
    hi = np.minimum(np.ceil(box.max(0)).astype(int) + 1, [self.pixel_width, self.pixel_height])
    if (hi - lo < 1).any():
        return
    a = m.get_pixel_array()
    if a[..., 3].min() < 255:  # colors carry their own opacity, so edges blend without a dark line
        a = np.dstack([(a[..., :3] * (a[..., 3:] / 255.0)).astype(np.uint8), a[..., 3]])
    step = a.shape[1] / max(np.linalg.norm(p[1] - p[0]), 1)
    tall = a.shape[0] / max(np.linalg.norm(p[2] - p[0]), 1)
    if max(step, tall) > 1.3:
        a = cv2.resize(a, None, fx=1 / max(step, 1), fy=1 / max(tall, 1), interpolation=cv2.INTER_AREA)
    h, w = a.shape[:2]
    M = cv2.getAffineTransform(np.float32([[0, 0], [w, 0], [0, h]]), np.float32(p - lo))
    out = cv2.warpAffine(a, M, tuple(int(v) for v in hi - lo), flags=cv2.INTER_LINEAR).astype(np.float32)
    k = out[..., 3:] / 255
    roi = frame[lo[1]:hi[1], lo[0]:hi[0]]
    roi[..., :3] = (roi[..., :3] * (1 - k) + out[..., :3] + 0.5).clip(0, 255).astype(np.uint8)


Camera.display_image_mobject = draw_image
_blend = ImageMobject.interpolate_color


def blend(self, a, b, alpha):
    """Skip the slow pixel blend when a picture only moves."""
    p, q = a.pixel_array, b.pixel_array
    if p.shape == q.shape and np.array_equal(p[::41, ::41], q[::41, ::41]):
        self.pixel_array = p
        self.fill_opacity, self.stroke_opacity = a.fill_opacity, a.stroke_opacity
        return
    _blend(self, a, b, alpha)


ImageMobject.interpolate_color = blend


class Told(Scene):
    """A scene that follows the recorded voice."""
    n = 0

    def setup(self):
        self.late = []

    def until(self, t):
        gap = t - self.renderer.time
        if gap < -0.15:
            self.late.append((t, round(-gap, 2)))
        if gap > 0.03:
            self.wait(gap)

    def tear_down(self):
        print(f"SCENE {self.n}: {self.renderer.time:.2f}s, late {self.late}")


def cursor(p):
    m = Polygon(*[np.array([x, -y, 0]) * 0.026 for x, y in ((4, 2), (20, 13), (13, 14), (9.5, 21))], color=PAPER, stroke_width=2).set_fill(INK, 1)
    return m.shift(np.array([*p[:2], 0]) - m.get_corner(UL)).set_z_index(9)


def keycap(s, x, y, w):
    """One key: paper face, thin ink edge, a slightly lower base. key[1] is the part that moves when pressed."""
    base = RoundedRectangle(corner_radius=0.1, width=w, height=0.66, color=DEEP, stroke_width=2).set_fill(DEEP, 1).move_to([x, y - 0.07, 0])
    top = RoundedRectangle(corner_radius=0.1, width=w, height=0.66, color=DEEP, stroke_width=2).set_fill(PAPER, 1).move_to([x, y, 0])
    return VGroup(base, VGroup(top, B(s, x, y - 0.11, 34, DEEP)))


def shortcut(letter, word, x, y):
    """Ctrl + letter, then what it does. x is the left edge."""
    return VGroup(keycap("Ctrl", x + 0.5, y, 1.0), keycap(letter, x + 1.45, y, 0.66), B(word, x + 1.98, y - 0.11, 34, INK, LEFT))


def press(keys):
    return AnimationGroup(*[k[1].animate(rate_func=there_and_back_with_pause).shift(DOWN * 0.07) for k in keys[:2]])
