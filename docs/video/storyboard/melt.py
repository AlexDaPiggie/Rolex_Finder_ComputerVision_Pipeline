"""Clean text morphs: shared letters slide to their new place, other letters melt into each other."""
from manim.animation.animation import prepare_animation

from kit import *

N = 160  # points on each outline


def outlines(m):
    """Every closed outline of a letter as N evenly spaced points, solid parts first, all turning the same way."""
    out = []
    for sub in m.get_subpaths():
        q = np.asarray(sub).reshape(-1, 4, 3)
        t = np.linspace(0, 1, 13)[:-1, None, None]
        p = (1 - t) ** 3 * q[:, 0] + 3 * (1 - t) ** 2 * t * q[:, 1] + 3 * (1 - t) * t ** 2 * q[:, 2] + t ** 3 * q[:, 3]
        p = p.transpose(1, 0, 2).reshape(-1, 3)[:, :2]
        p = np.vstack([p, p[:1]])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        at_ = np.linspace(0, s[-1], N, endpoint=False)
        r = np.column_stack([np.interp(at_, s, p[:, k]) for k in (0, 1)])
        x, y = r.T
        area = 0.5 * (x @ np.roll(y, -1) - y @ np.roll(x, -1))
        out.append((r if area > 0 else r[::-1], abs(area)))
    out.sort(key=lambda o: -o[1])
    solid, holes = [], []
    for r, _ in out:
        inside = any(cv2.pointPolygonTest(big.astype(np.float32), tuple(map(float, r[0])), False) > 0 for big in solid)
        (holes if inside else solid).append(r)
    return solid, holes


def line_up(p, q):
    """Start the second outline where the points travel the least."""
    a, b = p - p.mean(0), q - q.mean(0)
    k = min(range(0, N, 2), key=lambda i: ((a - np.roll(b, -i, 0)) ** 2).sum())
    return np.roll(q, -k, 0)


class Melt(Animation):
    """One letter becomes another as a solid shape; parts that only one of them has grow from or shrink to a point."""

    def __init__(self, a, b, **kw):
        self.a, self.b, self.sets = a, b, []
        for hole, (ps, qs) in enumerate(zip(outlines(a), outlines(b))):
            for i in range(max(len(ps), len(qs))):
                p = ps[i] if i < len(ps) else None
                q = qs[i] if i < len(qs) else None
                if p is None:
                    p = np.repeat(self.spot(q, b, a)[None], N, 0)
                elif q is None:
                    q = np.repeat(self.spot(p, a, b)[None], N, 0)
                else:
                    q = line_up(p, q)
                self.sets.append((p, q, hole))
        super().__init__(VMobject(stroke_width=0), **kw)

    @staticmethod
    def spot(p, own, other):
        return p.mean(0) - own.get_center()[:2] + other.get_center()[:2]

    def interpolate_mobject(self, alpha):
        t = self.rate_func(alpha)
        m = self.mobject
        m.clear_points()
        for p, q, hole in self.sets:
            r = p * (1 - t) + q * t
            r = np.column_stack([np.vstack([r, r[:1]]), np.zeros(N + 1)])
            r = r[::-1] if hole else r
            s, e = r[:-1], r[1:]
            m.append_points(np.stack([s, s + (e - s) / 3, s + (e - s) * 2 / 3, e], 1).reshape(-1, 3))
        m.set_fill(interpolate_color(self.a.get_fill_color(), self.b.get_fill_color(), t),
                   self.a.get_fill_opacity() * (1 - t) + self.b.get_fill_opacity() * t)


class Pop(Animation):
    """A letter without a partner: grows in during the second half, or shrinks away during the first."""

    def __init__(self, m, leave=False, **kw):
        self.leave, self.full, self.o = leave, m.copy(), m.get_fill_opacity()
        super().__init__(m.copy(), **kw)

    def interpolate_mobject(self, alpha):
        k = 1 - np.clip(alpha / 0.45, 0, 1) if self.leave else np.clip((alpha - 0.5) / 0.5, 0, 1)
        k = SOFT(k)
        self.mobject.become(self.full.copy().scale(0.6 + 0.4 * k)).set_fill(opacity=self.o * k)


def alike(a, b):
    """Same letter, whatever its size and place."""
    p, q = a.points, b.points
    if len(p) != len(q) or not len(p):
        return False
    n = lambda m: (m - m.mean(0)) / max(np.ptp(m[:, 1]), np.ptp(m[:, 0]), 1e-6)
    return float(np.abs(n(p) - n(q)).max()) < 0.02


def pairs(a, b):
    """Longest run of shared letters in reading order, then the letters between them side by side."""
    n, m = len(a), len(b)
    same = [[alike(x, y) for y in b] for x in a]
    best = np.zeros((n + 1, m + 1), int)
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            best[i, j] = best[i + 1, j + 1] + 1 if same[i][j] else max(best[i + 1, j], best[i, j + 1])
    keep, change, gone, new, i, j, i0, j0 = [], [], [], [], 0, 0, 0, 0

    def gap(i1, j1):
        k = min(i1 - i0, j1 - j0)
        change.extend((a[i0 + q], b[j0 + q]) for q in range(k))
        gone.extend(a[i0 + k:i1])
        new.extend(b[j0 + k:j1])
    while i < n and j < m:
        if same[i][j] and best[i, j] == best[i + 1, j + 1] + 1:
            gap(i, j)
            keep.append((a[i], b[j]))
            i, j = i + 1, j + 1
            i0, j0 = i, j
        elif best[i + 1, j] >= best[i, j + 1]:
            i += 1
        else:
            j += 1
    gap(n, m)
    return keep, change, gone, new


def morph(scene, texts, *more, t=0.7, rate=SOFT):
    """Play text changes together with other animations. texts is a list of (old, new)."""
    moves, bits = [], []
    for old, new in texts:
        keep, change, gone, fresh = pairs(list(old), list(new))
        scene.remove(old, *old)
        for g, h in keep:
            moves.append(Transform(g.copy(), h, run_time=t, rate_func=rate))
        for g, h in change:
            moves.append(Melt(g, h, run_time=t, rate_func=rate))
        for g in gone:
            moves.append(Pop(g, True, run_time=t, rate_func=linear))
        for h in fresh:
            moves.append(Pop(h, run_time=t, rate_func=linear))
    extra = []
    for x in more:
        x = prepare_animation(x)
        if x.run_time == 1.0:
            x.run_time, x.rate_func = t, rate
        extra.append(x)
    known = {id(m) for m in scene.mobjects}
    ours = {id(m) for a in moves for m in a.mobject.get_family()}
    scene.play(*moves, *extra)
    scene.mobjects = [m for m in scene.mobjects if id(m) in known or not any(id(q) in ours for q in m.get_family())]
    for _, new in texts:
        scene.add(new)
