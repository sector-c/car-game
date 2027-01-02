"""What passes above a city road: footbridges, and other roads on piers.

Something overhead is what makes a street feel deep inside a city. Each one is a straight deck over the road. It keeps
the road free below, throws its shadow on it, and no building, tree or lamp stands in its way.
"""
import math

import numpy as np

from mesh import box
from route import STEP

GROUND = -.12
up = np.array([0, 1.0, 0])
# width of the deck, angle to the road, how far it reaches to each side, free height above the road
KINDS = {
    "footbridge": dict(wide=2.8, angle=90, reach=None, clear=5.2, deep=.55),
    "viaduct": dict(wide=10.5, angle=90, reach=210, clear=6.0, deep=1.3),
}


def unit(v):
    return v/max(np.linalg.norm(v), 1e-9)


class Over:
    def __init__(self, q, lv):
        q = {**KINDS[q["kind"]], **q}
        self.__dict__.update({k: q[k] for k in ("kind", "at", "wide", "angle", "clear", "deep")})
        r, self.k = lv.route, min(int(q["at"]/STEP), lv.route.n - 1)
        self.c = r.pos[self.k]
        t = math.radians(self.angle)
        self.way = unit((r.forward[self.k]*math.cos(t) + r.right[self.k]*math.sin(t))*[1, 0, 1])
        self.side = np.cross(up, self.way)
        self.reach = q["reach"] or r.width[self.k]/2 + 4.7
        d = np.abs((r.pos - self.c) @ self.side) < self.wide/2 + r.width/2
        d &= np.abs((r.pos - self.c) @ self.way) < self.reach
        self.below = d
        self.y = r.pos[d, 1].max() + self.clear + self.deep          # the top of its deck
        self.top = self.y + 1.0

    def line(self, step):
        return (self.c + self.way*np.arange(-self.reach, self.reach + step/2, step)[:, None])[:, [0, 2]]

    def covers(self, P, pad=0.0):
        """Points on the map under the deck, or closer to it than pad."""
        q = np.asarray(P, float) - self.c[[0, 2]]
        return (np.abs(q @ self.way[[0, 2]]) < self.reach + pad) & (np.abs(q @ self.side[[0, 2]]) < self.wide/2 + pad)

    def check(self, lv):
        free = self.y - self.deep - lv.route.pos[self.below, 1].max()
        walk = self.kind != "footbridge" or all(lv.kind[s][self.k] in ("street", "event") for s in ("left", "right"))
        return bool(free > 4.6 and walk), f"{self.kind} at {self.at:.0f} m leaves {free:.1f} m free above the road, 4.6 needed" + ("" if walk else ", and it needs a pavement on both sides")

    def build(self, bag, lv):
        (self._footbridge if self.kind == "footbridge" else self._viaduct)(bag, lv)

    def _slab(self, bag, lv, mat, along, across, y, half, high, out=None, tone=1.0):
        """A box along the deck, cut into pieces so that it can hold light and shade."""
        cuts = np.linspace(*along, max(2, int((along[1] - along[0])/8) + 1))
        for a, b in zip(cuts, cuts[1:]):
            p = self.c*[1, 0, 1] + self.way*(a + b)/2 + self.side*across + up*y
            col = lv.tint((p + (up*(high + .3) if out is None else out))[None])[0]
            box(bag, mat, p, self.side*half, up*high, self.way*(b - a)/2, col*tone)

    def _viaduct(self, bag, lv):
        """A road on piers: girders under a slab, a wall along each side and a sound wall on part of it."""
        L, w, y = self.reach, self.wide/2, self.y
        self._slab(bag, lv, "parapet", (-L, L), 0, y - .15, w, .15, tone=.9)
        for u in (-.68, 0, .68):
            self._slab(bag, lv, "parapet", (-L, L), u*w, y - .3 - (self.deep - .3)/2, .55, (self.deep - .3)/2, out=-up*1.5, tone=.75)
        for sgn in (-1, 1):
            out = self.side*sgn*.6
            self._slab(bag, lv, "parapet", (-L, L), sgn*(w - .1), y + .35, .14, .80, out=out)
            self._slab(bag, lv, "panel", (-L, L*.3) if sgn < 0 else (-L*.5, L), sgn*(w - .1), y + 1.95, .06, .80, out=out, tone=.62)
            for a in np.arange(-L + 4, L, 4.0):
                p = self.c*[1, 0, 1] + self.way*a + self.side*sgn*(w + .02) + up*(y + .9)
                box(bag, "post", p, self.side*.07, up*1.9, self.way*.07, lv.tint((p + out)[None])[0]*.8)
        # piers wherever there is room beside the roads below
        last = -1e9
        for a in np.arange(-L + 6, L, 3.0):
            p = self.c*[1, 0, 1] + self.way*a
            if a - last < 27 or not self._room(lv, p):
                continue
            last = a
            top = y - self.deep
            col = lv.tint((p + self.side*3 + up*2)[None])[0]
            box(bag, "parapet", p + up*(top - .55), self.side*(w*.86), up*.55, self.way*.85, col*.9)
            box(bag, "parapet", p + up*(top - 1.1 + GROUND)/2, self.side*1.5, up*(top - 1.1 - GROUND)/2, self.way*.75, col)

    def _room(self, lv, p):
        r = lv.route
        d = np.linalg.norm((r.pos - p)[:, [0, 2]], axis=1) - r.width/2
        high = np.where(lv.under | (r.pos[:, 1] > 3), 1.8, 2.2)
        return bool((d > high + 1.2).all() and lv.lawn_free(p[[0, 2]][None], 1.5)[0])

    def _footbridge(self, bag, lv):
        """Two girders with a deck between them, railings, and stairs down to the pavement on both sides."""
        L, w, y, r = self.reach, self.wide/2, self.y, lv.route
        self._slab(bag, lv, "parapet", (-L, L), 0, y - .10, w, .10)
        for sgn in (-1, 1):
            out = self.side*sgn*.5
            self._slab(bag, lv, "girder", (-L, L), sgn*(w - .06), y - self.deep/2 + .05, .09, self.deep/2 + .05, out=out)
            for h in (.35, .65, .95, 1.2):
                self._slab(bag, lv, "post", (-L, L), sgn*(w - .06), y + h, .02, .02, out=out, tone=.9)
            for a in np.linspace(-L, L, int(L)):
                p = self.c*[1, 0, 1] + self.way*a + self.side*sgn*(w - .06) + up*(y + .6)
                box(bag, "post", p, self.side*.03, up*.6, self.way*.03, lv.tint((p + out)[None])[0]*.9)
        for sgn in (-1, 1):
            foot = self.c*[1, 0, 1] + self.way*sgn*(L - .8)
            col = lv.tint((foot + up*3)[None])[0]
            box(bag, "girder", foot + up*(y - self.deep)/2, self.side*.22, up*(y - self.deep)/2, self.way*.22, col)
            # stairs along the pavement, half way they rest on a landing
            f = unit(r.forward[self.k]*[1, 0, 1])*sgn
            steps = int(round((y - .15)/.17))
            for n in range(steps):
                h = y - .17*(n + 1)
                p = foot + f*(w + .15 + .30*n + 1.2*(n >= steps//2)) + up*(h - .06)
                deep = .16 if n != steps//2 else .9
                box(bag, "parapet", p - f*(0 if n != steps//2 else .6), self.way*.72, up*.07, np.cross(self.way, up)*deep, lv.tint((p + up*.5)[None])[0])
            end = w + .15 + .30*steps + 1.2
            for o in (-.74, .74):
                A, B = foot + f*w + self.way*o + up*(y - .15), foot + f*end + self.way*o + up*.1
                for lift, t in ((0, .14), (.95, .03)):
                    d = (B - A)/2
                    n_ = unit(np.cross(self.way, d))
                    box(bag, "girder" if lift == 0 else "post", (A + B)/2 + up*lift, self.way*.03, n_*t, unit(d)*np.linalg.norm(d), col)


def truss(bag, A, B, high, col, deep=.5, mat="post", thick=.06):
    """A lattice beam from A to B, as carries the signs over a wide road."""
    d = B - A
    L = np.linalg.norm(d)
    x = d/L
    z = unit(np.cross(x, up))
    bars = [(A + z*s*deep/2 + up*h, B + z*s*deep/2 + up*h, thick) for s in (-1, 1) for h in (0, high)]
    n = max(2, int(round(L/high)))
    for k in range(n):
        p, q = A + d*k/n, A + d*(k + 1)/n
        if k % 2:
            p, q = q, p
        bars += [(p + z*s*deep/2, q + z*s*deep/2 + up*high, thick/2) for s in (-1, 1)]
        bars.append((A + d*k/n - z*deep/2 + up*high, A + d*(k + 1)/n + z*deep/2 + up*high, thick/2))
    for p, q, t in bars:
        m = (q - p)/2
        a = unit(np.cross(m, z if abs(unit(m) @ z) < .9 else up))
        box(bag, mat, (p + q)/2, m, a*t, unit(np.cross(m, a))*t, col)
