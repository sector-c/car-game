"""Turns a route and a few roadside rules into a level: road, roadsides, hills, planting, baked shade and a driving surface."""
import copy
import math
from types import SimpleNamespace

import numpy as np

from route import STEP, Branch, Route, labels, outside, smooth, surface_height, zones
import bridges
import crossing
import spurs
from textures import noise

ROW = 4.0            # metres between visible rows, twice as coarse as the driving surface
CHUNK = 128.0        # metres of road per chunk
CELL = 5.0           # terrain grid

# Roadside cross-sections: (metres from the road edge, height above it). Every kind has the same seven points,
# so one can melt into the next. Then the material of each strip, the slope of the hill beyond, and where the
# car is stopped.
SIDES = {
    "verge": dict(pts=[(0, 0), (.35, .02), (.9, 0), (2, .06), (3.5, .12), (5, .18), (6.5, .22)],
                  mats=["shoulder", "shoulder", "grass", "grass", "grass", "grass"], slope=.05, stop=4.6),
    "bank": dict(pts=[(0, 0), (.35, -.10), (.7, -.02), (1.6, .75), (2.8, 1.7), (4.2, 2.6), (6.5, 3.9)],
                 mats=["gutter", "gutter", "grass", "grass", "grass", "grass"], slope=.46, stop=1.3),
    "rock": dict(pts=[(0, 0), (.35, -.10), (.7, 0), (1.15, 1.9), (1.7, 3.6), (2.6, 4.9), (5, 5.8)],
                 mats=["gutter", "gutter", "rock", "rock", "rock", "grass"], slope=.50, stop=.75),
    "wall": dict(pts=[(0, 0), (.35, -.10), (.7, 0), (.85, 1.3), (1.0, 2.6), (1.4, 2.62), (5, 3.6)],
                 mats=["gutter", "gutter", "wall", "wall", "gutter", "grass"], slope=.40, stop=.7),
    "rail": dict(pts=[(0, 0), (.35, .02), (1.0, 0), (1.7, -.25), (3, -1.2), (4.5, -2.5), (6.5, -4.1)],
                 mats=["shoulder", "shoulder", "grass", "grass", "grass", "grass"], slope=-.52, stop=.55),
    "bridge": bridges.SIDE,
    "tunnel": dict(pts=[(0, 0), (.5, .02), (.56, 1.7), (.60, 3.4), (.64, crossing.ROOF), (.66, crossing.ROOF), (.68, crossing.ROOF)],
                   mats=["gutter", "tunnel", "tunnel", "tunnel", "tunnel", "grass"], slope=.05, stop=.5),
}
STRIPS = ("shoulder", "gutter", "grass", "rock", "wall")
GORE = 1.8           # metres between two roads that part, below which there is no room for a roadside
TILE = {"shoulder": 3.0, "gutter": 1.2, "grass": 4.0, "rock": 7.0, "wall": 4.5, "tunnel": crossing.ROOF}       # metres per repeat


class Level:
    sides, tile = SIDES, TILE
    open_kind, open_reach = "verge", 3                # the roadside beside a spur's mouth, and for how many samples each way
    along = 8.0                                        # metres of road in one picture
    far_rows = ((38, 13), (62, 15), (95, 18))          # painted tree lines: metres from the road, and their height
    crown, tree_room = (1.8, 9.5), 3.4                 # foot and top of the trees that throw shade, and the least room beside the road

    def __init__(self, spec):
        self.spec, self.seed = spec, spec.get("seed", 1)
        self.rng = np.random.default_rng(self.seed)
        self.route = r = Route(spec)
        el, az = math.radians(spec["sun"][0]), math.radians(spec["sun"][1])
        self.sun = np.array([math.cos(el)*math.sin(az), math.sin(el), -math.cos(el)*math.cos(az)])
        self.name, self.roads = "main", [self]
        self.routes = {"main": r}
        crossing.plan(self)
        self.spurs = spurs.plan(self)                     # side roads that open off this road and are closed
        for k, b in enumerate(spec.get("branches", [])):
            self.routes[b["name"]] = Branch(b, self.routes, self.seed + 60 + k)
            self.roads.append(self._view(b))
        for lv in self.roads:
            lv._cuts()
            lv._roadsides()
            lv._clearance()
            lv._profiles()
        self._together()
        self._terrain()
        spurs.settle(self)
        self.night = spec.get("time", "day") == "night"
        for lv in self.roads:
            lv.night = self.night
            lv._lamps()
        self.heads = np.concatenate([lv.heads for lv in self.roads])
        self._plant()
        if spec.get("bridges"):
            bridges.clear(self)
        if self.decks:
            crossing.clear(self)
        if self.spurs:
            spurs.clear(self)
            self.heads = np.concatenate([lv.heads for lv in self.roads])
        self._canopy()
        own = ("route", "name", "spec", "surface", "kind", "trees", "room", "prof", "slope", "stop", "cut", "gap", "fine", "smooth", "lamps", "_edge", "mouth", "spurs")
        for lv in self.roads[1:]:
            lv.__dict__.update({k: v for k, v in self.__dict__.items() if k not in own})
            lv.houses = []

    # ------------------------------------------------------------ several roads
    def _view(self, b):
        """A branch as a level of its own, which shares the ground, the light and the plants with the main one."""
        lv = copy.copy(self)
        lv.route, lv.name, lv.spurs = self.routes[b["name"]], b["name"], []
        lv.spec = {**self.spec, "surface": "Dirt", "left": "verge", "right": "verge", "trees": .5,
                   **{k: [] for k in ("boards", "flags", "bales", "galleries", "villages", "church", "props", "checkpoints")}, **b}
        return lv

    def _cuts(self):
        """Where a roadside gives way to another road: `cut` per sample, and for a branch how wide the gap is that is left to fill."""
        r = self.route
        mine = list(self.routes).index(self.name)
        self.cut, self.gap = {}, {}
        for side, sign in (("left", -1), ("right", 1)):
            self.cut[side], self.gap[side] = np.zeros(r.n, bool), np.full(r.n, np.inf)
            for k, other in enumerate(self.routes.values()):
                if k == mine:
                    continue
                for t in np.arange(-.06 if k < mine else .05, GORE + .01, .11):
                    on = outside(r.pos[:, [0, 2]] + r.right[:, [0, 2]]*(sign*(r.width/2 + t))[:, None], other) < 0
                    self.cut[side] |= on
                    if k < mine:
                        self.gap[side][on & np.isinf(self.gap[side])] = t
        near = self.cut["left"] | self.cut["right"]
        self.mouth = spurs.mouths(self) if self.name == "main" else {k: np.zeros(r.n, bool) for k in ("left", "right")}
        for side in self.cut:                             # a spur opens the roadside as another road would
            self.cut[side] |= self.mouth[side]
            near = near | self.mouth[side]
        self.fine = np.convolve(near, np.ones(9), "same") > 0         # rows stand closer together there

    def _roadsides(self):
        r, spec = self.route, self.spec
        self.surface = labels(spec["surface"], r.s)
        self.smooth = lambda a, metres: smooth(a, metres, r.loop)
        self.kind = {"left": labels(spec["left"], r.s), "right": labels(spec["right"], r.s)}
        if r.loop:                                        # the last sample is the first one again
            self.kind["left"][-1], self.kind["right"][-1] = self.kind["left"][0], self.kind["right"][0]
        for side, cut in self.cut.items():                # flat and open where roads meet
            self.kind[side][np.convolve(cut & ~self.mouth[side], np.ones(2*int(16/STEP) + 1), "same") > 0] = "verge"
            self.kind[side][np.convolve(self.mouth[side], np.ones(2*self.open_reach + 1), "same") > 0] = self.open_kind
        if self.name == "main":
            bridges.sides(self)
            crossing.sides(self)
        self.trees = {k: zones(spec.get("trees", .8) if not isinstance(spec.get("trees"), dict) else spec["trees"][k], r.s) for k in ("left", "right")}

    def _together(self):
        """Every road's samples in one row, for questions about the ground: which road is near, and what does it ask for."""
        rows = []
        for n, lv in enumerate(self.roads):
            r, lv._edge = lv.route, {k: lv.edge(k) for k in ("left", "right")}
            on = np.ones(r.n, bool)
            for other in list(self.routes.values())[:n]:              # a branch speaks up once it has left the other road
                on &= outside(r.pos[:, [0, 2]], other) > -2.5
            if not n:
                on &= ~self.apart                          # the ground under a deck belongs to the road below
            rows.append((lv, on, np.flatnonzero(on), np.arange(0, r.n, 3)))
        both = lambda f: np.concatenate([f(lv)[on] for lv, on, _, _ in rows])
        self.all = SimpleNamespace(
            pos=both(lambda lv: lv.route.pos), right=both(lambda lv: lv.route.right), width=both(lambda lv: lv.route.width), tilt=both(lambda lv: lv.route.tilt),
            road=np.concatenate([np.full(len(i), n) for n, (_, _, i, _) in enumerate(rows)]), at=np.concatenate([i for _, _, i, _ in rows]),
            prof={k: tuple(both(lambda lv: lv.prof[k][j]) for j in (0, 1)) for k in ("left", "right")},
            slope={k: both(lambda lv: lv.slope[k]) for k in ("left", "right")}, trees={k: both(lambda lv: lv.trees[k]) for k in ("left", "right")})
        self.all.n = len(self.all.pos)
        self.all.pick = np.flatnonzero(np.isin(self.all.at % 3, 0))
        for lv in self.roads[1:]:
            lv.all = self.all

    def gores(self, bag, mat="shoulder"):
        """The bare wedge between this road and the one it has just left, up to where both have a roadside again."""
        r = self.route
        for side, sign in (("left", -1), ("right", 1)):
            gap = self.gap[side]
            some = np.isfinite(gap)
            edge = r.pos[:, [0, 2]] + r.right[:, [0, 2]]*(sign*r.width/2)[:, None]
            g = np.where(some, gap + .35, 0)
            P = np.stack([edge, edge + r.right[:, [0, 2]]*(sign*g)[:, None]], 1)
            y = np.repeat(self._edge[side][:, 1:2], 2, 1)
            best = np.full(r.n, np.inf)
            for name, other in self.routes.items():
                if name == self.name:
                    break
                d = outside(P[:, 1], other)
                near = some & (d < best)
                y[near, 1] = surface_height(P[near, 1], other) - .03
                best = np.minimum(best, d)
            on = (some[:-1] & (gap[:-1] > .06)) | (some[1:] & (gap[1:] > .06))
            k = np.flatnonzero(on)
            if not len(k):
                continue
            Q = np.stack([P[..., 0], y, P[..., 1]], -1)
            T = np.concatenate([np.stack([k*2, k*2 + 1, k*2 + 2], 1), np.stack([k*2 + 1, k*2 + 3, k*2 + 2], 1)])
            T = T if sign > 0 else T[:, ::-1]
            keep = np.unique(T)
            new = np.full(r.n*2, -1)
            new[keep] = np.arange(len(keep))
            V = Q.reshape(-1, 3)[keep]
            bag.append((V, new[T])) if isinstance(bag, list) else bag.add(mat, V, new[T], V[:, [0, 2]]/self.tile[mat], self.tint(V))

    def joints(self):
        """Where one road's roadside ends and another's takes over: pairs of (road, side, sample), nearest first."""
        ends = []
        for lv in self.roads:
            for side, cut in lv.cut.items():
                cut = cut & ~lv.mouth[side]                # a spur's mouth is closed by the spur's own walls
                k = np.flatnonzero(cut[1:] != cut[:-1])
                ends += [(lv, side, int(i + 1 if cut[i] else i)) for i in k]             # the last sample that has a roadside
        at = np.array([lv._edge[side][i][[0, 2]] for lv, side, i in ends]).reshape(-1, 2)
        gap = np.hypot(*(at[:, None] - at[None]).transpose(2, 0, 1))
        gap[np.tril_indices(len(ends))] = np.inf
        out = []
        while len(ends) and gap.min() < 9:
            a, b = np.unravel_index(gap.argmin(), gap.shape)
            gap[[a, b]] = gap[:, [a, b]] = np.inf
            out.append((ends[a], ends[b]))
        return out

    def seams(self):
        """The roadside between two such ends: a ladder of points from one cross-section to the other, and the wall across it."""
        out = []
        for pair in self.joints():
            rows, feet = [], []
            for lv, side, i in pair:
                k = np.array([i])
                rows.append(np.stack([lv.side_point(side, k, j)[0] for j in range(8)]))
                sign = -1 if side == "left" else 1
                feet.append(lv._edge[side][i] + lv.route.right[i]*sign*min(lv.stop[side][i], lv.room[side][i]))
            (a, sa, i), (b, sb, j) = pair
            if (a.route.right[i] @ b.route.right[j])*(1 if sa == sb else -1) < 0:
                out.append((None, None, np.array(feet), None))       # face to face: the two roadsides touch already
                continue
            P = np.stack(rows)
            P[:, :, 1] -= .03
            T = grid_tris(2, 8)
            up = np.cross(P.reshape(-1, 3)[T[:, 1]] - P.reshape(-1, 3)[T[:, 0]], P.reshape(-1, 3)[T[:, 2]] - P.reshape(-1, 3)[T[:, 0]])[:, 1]
            T = np.where((up < 0)[:, None], T[:, ::-1], T)
            out.append((P, T, np.array(feet), self.roads[0].sides["verge"]["mats"] + ["grass"]))
        return out

    def clear(self, p, room=.6):
        """True where a thing can stand without being on another road."""
        q = np.asarray(p, float)[[0, 2]][None]
        return all(outside(q, other)[0] > room for name, other in self.routes.items() if name != self.name)

    # ------------------------------------------------------------ cross-sections
    def _clearance(self):
        """How far each side can reach before it gets closer to another stretch of road than to its own."""
        r, far = self.route, 14.0
        centre = [r.pos[~self.apart][:, [0, 2]] if self.name == "main" else r.pos[:, [0, 2]]]
        for name, other in self.routes.items():           # where another road lies apart from this one
            if name != self.name:
                q = other.pos[:, [0, 2]]
                centre.append(q[outside(q, r) > other.width/2])
        centre = np.concatenate(centre)
        self.room = {}
        for side, sign in (("left", -1), ("right", 1)):
            room = np.full(r.n, far)
            for d in np.arange(1.0, far, .5):
                off = r.width/2 + d
                p = r.pos[:, [0, 2]] + r.right[:, [0, 2]]*(sign*off)[:, None]
                near = nearest(p, centre)[0]
                room = np.where((near < off*.985) & (room == far), max(.9, d - .5), room)
            k = int(8/STEP)
            if r.loop:
                room = np.min([np.roll(room[:-1], j) for j in range(-k, k + 1)], 0)
                room = np.append(room, room[0])
            else:
                room = np.array([room[max(0, i - k):i + k + 1].min() for i in range(r.n)])
            self.room[side] = self.smooth(room, 10)

    def _profiles(self):
        """Per sample and side: seven offsets and heights, blended along the road, then squeezed into the room there is."""
        r = self.route
        self.prof, self.slope, self.stop = {}, {}, {}
        for side in ("left", "right"):
            pts = np.array([self.sides[k]["pts"] for k in self.kind[side]])
            off, h = self.smooth(pts[..., 0], 8), self.smooth(pts[..., 1], 8)
            rough = self.smooth(np.array([{"rock": 1.0, "bank": .45, "drop": .05, "street": 0, "bridge": 0}.get(k, .12) for k in self.kind[side]]), 8)
            n = np.stack([self.smooth(self.rng.normal(0, 1, r.n), 5)*1.6 for _ in range(7)], 1)
            off[:, 3:] += (n*rough[:, None]*.20)[:, 3:]
            h[:, 3:] += (np.roll(n, 2, 1)*rough[:, None]*np.array([0, 0, 0, .25, .4, .5, .5]))[:, 3:]
            fit = np.minimum(1, (self.room[side] - .7)/np.maximum(off[:, 6] - .7, .1))[:, None]
            off = np.where(off > .7, .7 + (off - .7)*np.clip(fit, .05, 1), off)
            self.prof[side] = (np.maximum.accumulate(off, 1), h)
            self.slope[side] = self.smooth(np.array([self.sides[k]["slope"] for k in self.kind[side]]), 30)*self.spec.get("hills", 1)
            self.stop[side] = self.smooth(np.array([self.sides[k]["stop"] for k in self.kind[side]]), 8)
        if self.name == "main" and self.tunnels:
            crossing.profiles(self)

    def edge(self, side):
        sign = -1 if side == "left" else 1
        return self.route.at(self.route.s, sign*self.route.width/2)

    def side_point(self, side, i, j):
        """Point j of the cross-section at sample i. j 7 is the skirt that dives under the terrain."""
        sign = -1 if side == "left" else 1
        off, h = self.prof[side]
        r, e = self.route, self._edge[side]
        if j < 7:
            p = e[i] + r.right[i]*(sign*off[i, j])[..., None]
            p[..., 1] = e[i, 1] + h[i, j]
            if j == 6:
                p[..., 1] = self.ground(p[..., [0, 2]])
        else:
            p = e[i] + r.right[i]*(sign*np.minimum(off[i, 6] + CELL*1.3, np.maximum(off[i, 6], self.room[side][i])))[..., None]
            p[..., 1] = self.ground(p[..., [0, 2]]) - .7
        return p

    def roadside(self, side, i, points):
        """The first `points` of the cross-sections at samples i. Where they reach onto another road they go below it."""
        P = np.stack([self.side_point(side, i, j) for j in range(points)], 1)
        k = np.flatnonzero(self.fine[i])
        for name, other in self.routes.items() if len(k) else ():
            if name != self.name:
                q = P[k].reshape(-1, 3)
                on = outside(q[:, [0, 2]], other) < 0
                q[on, 1] = np.minimum(q[on, 1], surface_height(q[on][:, [0, 2]], other) - .15)
                P[k] = q.reshape(len(k), points, 3)
        return P

    # ------------------------------------------------------------ hills
    def _terrain(self):
        r = self.all
        pad = self.spec.get("margin", 170)
        lo, hi = r.pos.min(0) - pad, r.pos.max(0) + pad
        self.gx, self.gz = np.arange(lo[0], hi[0] + CELL, CELL), np.arange(lo[2], hi[2] + CELL, CELL)
        X, Z = np.meshgrid(self.gx, self.gz)
        P = np.stack([X.ravel(), Z.ravel()], 1)
        self._waves = [(noise(128, .5, self.seed + 50 + k, 2.2) - .5, span, height) for k, (span, height) in enumerate(((620, 22), (170, 3.2)))]
        H, self.near, self.near_i = self._height(P)
        self.H = H.reshape(X.shape)
        self.near, self.near_i = self.near.reshape(X.shape), self.near_i.reshape(X.shape)
        # Lower the grid wherever the roadside covers it, so it can never poke through.
        side = self._side_of(P, self.near_i.ravel())
        half = r.width[self.near_i]/2
        reach = np.where(side.reshape(X.shape) < 0, r.prof["left"][0][self.near_i, 6], r.prof["right"][0][self.near_i, 6])
        under = self.near < half + reach - .2
        low = np.minimum(r.prof["left"][1].min(1), r.prof["right"][1].min(1))[self.near_i]
        self.hole = np.zeros_like(under)
        self.shown = np.where(under, r.pos[self.near_i, 1] + np.minimum(low, 0) - 1.6 - np.abs(r.tilt*r.width/2)[self.near_i], self.H)
        if self.tunnels:
            crossing.terrain(self, P)

    def _side_of(self, P, i):
        d = P - self.all.pos[i][:, [0, 2]]
        r = self.all.right[i][:, [0, 2]]
        return np.sign((d*r).sum(1))

    def _height(self, P):
        """Ground height, and the distance to the road and where along it."""
        out = self._asked(P)
        # The exact nearest distance matters beside the road, where samples 6 m apart are too coarse.
        d, i = nearest(P, self.all.pos[:, [0, 2]])
        return bridges.carve(self, P, out + self._rolling(P, d)), d, i

    def _asked(self, P):
        """Every stretch of road asks for its own hillside and the nearest ones win."""
        r = self.all
        pick = r.pick
        c, right = r.pos[pick], r.right[pick][:, [0, 2]]
        out = np.zeros(len(P))
        for a in range(0, len(P), 4000):
            q = P[a:a + 4000]
            v = q[:, None] - c[None][:, :, [0, 2]]
            d = np.sqrt((v**2).sum(2))
            lr = (v*right[None]).sum(2)
            e = d - r.width[pick]/2
            # Beside the road this is plain left or right. Past its ends the two hillsides melt together.
            t = np.clip(lr/np.maximum(d, .5)*.9 + .5, 0, 1)
            ask = 0
            lean = (r.tilt*r.width/2)[pick][None]         # a banked road's outer edge lies higher, its inner one lower
            for side, share, rise in (("left", 1 - t, lean), ("right", t, -lean)):
                off, h = r.prof[side]
                foot, end, sl = off[pick, 6], h[pick, 6], r.slope[side][pick]
                x = np.maximum(e - foot[None], 0)
                inner = np.clip(e/np.maximum(foot[None], .5), 0, 1)*end[None]
                ask = ask + share*(c[None, :, 1] + rise + inner + sl[None]*55*(1 - np.exp(-x/55)))
            w = 1/np.maximum(d, .5)**5
            out[a:a + 4000] = (w*ask).sum(1)/w.sum(1)
        return out

    def _rolling(self, P, d):
        """The waves of the far hills. They fade out toward the road."""
        wave = 0
        for N, span, height in self._waves:
            u, v = (P/span*128).T
            i0, j0 = np.floor(u).astype(int), np.floor(v).astype(int)
            fu, fv = u - i0, v - j0
            at = lambda a, b: N[(j0 + b) % 128, (i0 + a) % 128]
            wave = wave + height*((at(0, 0)*(1 - fu) + at(1, 0)*fu)*(1 - fv) + (at(0, 1)*(1 - fu) + at(1, 1)*fu)*fv)
        return wave*np.clip((d - 9)/45, 0, 1)*self.spec.get("rolling", 1)

    def ground(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        return self._height(P)[0]

    def grid(self, A, P):
        """Bilinear lookup in a terrain-sized grid."""
        u = np.clip((P[..., 0] - self.gx[0])/CELL, 0, len(self.gx) - 1.001)
        v = np.clip((P[..., 1] - self.gz[0])/CELL, 0, len(self.gz) - 1.001)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        return (A[j, i]*(1 - u) + A[j, i + 1]*u)*(1 - v) + (A[j + 1, i]*(1 - u) + A[j + 1, i + 1]*u)*v

    # ------------------------------------------------------------ lamps
    def _lamps(self):
        """Street lamps, one every `lamps` metres, on the side with the most open roadside or else taking turns."""
        r, gap = self.route, zones(self.spec.get("lamps", 36 if self.night else 0), self.route.s)
        self.lamps, s, turn = [], 24.0, 1
        while s < r.length - 8:
            k = int(s/STEP)
            if gap[k] <= 0 or self.name == "main" and self.apart[k]:
                s += STEP
                continue
            open_ = [q for q in ("left", "right") if self.kind[q][k] in ("rail", "verge") and self.room[q][k] > 1.8]
            side = open_[0] if len(open_) == 1 else ("left", "right")[turn > 0]
            turn = -turn
            sign = -1 if side == "left" else 1
            off = {"rock": .5, "wall": .5, "bank": .95}.get(self.kind[side][k], 1.25)
            foot = self._edge[side][k] + r.right[k]*sign*min(off, self.room[side][k])
            head = foot + np.array([0, 4.3, 0]) - r.right[k]*sign*1.1
            if self.clear(foot):
                self.lamps.append((foot, head, r.right[k]*sign, r.forward[k]))
            s += max(8.0, gap[k])
        self.heads = np.array([q[1] for q in self.lamps]).reshape(-1, 3)

    def glow(self, P):
        """Baked night light: faint moonlight, and a warm pool under every lamp."""
        n = self.spec["_night"]
        P = np.asarray(P, float)
        out = np.array(n["moon"])*(1 - .55*self.shade(P))[:, None]
        if len(self.heads):
            for a in range(0, len(P), 20000):
                d = np.sqrt(((P[a:a + 20000, None] - self.heads[None])**2).sum(2))
                pool = (1.5/(1 + (d/7)**2)**1.4*np.clip((30 - d)/12, 0, 1)).sum(1)
                out[a:a + 20000] += np.minimum(pool, 1)[:, None]*np.array(n["lamp"])
        return np.clip(out, 0, 1)

    # ------------------------------------------------------------ planting
    def _plant(self):
        """Bands, nearest first: low plants and bushes, modeled trees, crossed cards. The far strips are built with the terrain."""
        r, rng, spec = self.route, self.rng, self.spec
        kinds, share = zip(*spec["mix"].items())
        share = np.array(share, float)/sum(share)
        items = []           # proto, x, y, z, yaw, scale
        # low plants sit on the roadside strips themselves
        for lv, side in ((lv, side) for lv in self.roads for side in ("left", "right")):
            sign, r = -1 if side == "left" else 1, lv.route
            off, h = lv.prof[side]
            low = spec.get("plants", 1.0)
            for i in range(0, r.n - 1):
                kind = lv.kind[side][i]
                if lv.room[side][i] < 1.5 or lv.cut[side][i] or lv.name == "main" and lv.apart[i]:
                    continue
                first = {"verge": 2.2, "bank": 1.1, "rock": 3.0, "wall": 1.6, "rail": 1.3, "alp": 2.9, "drop": 1.8, "street": 9, "runoff": 9.8, "bridge": bridges.PLANTS}[kind]
                n = rng.poisson(low*{"verge": 3.0, "bank": 6.0, "rock": 2.2, "wall": 2.6, "rail": 4.5, "alp": 4.0, "drop": 3.5, "street": 0, "runoff": 1.0, "bridge": 1.0}[kind])
                for _ in range(n):
                    o = first + (off[i, 6] - first)*rng.random()**1.4
                    if o > off[i, 6]:
                        continue
                    y = lv._edge[side][i, 1] + np.interp(o, off[i], h[i])
                    p = lv._edge[side][i] + r.right[i]*sign*o + r.forward[i]*rng.uniform(0, STEP)
                    tall = o > 2.4 and rng.random() < .45*lv.trees[side][i]
                    items.append(("bush" if tall else "tuft", p[0], y - .05, p[2], rng.random()*6.28, rng.uniform(.7, 1.3)*(1 if tall else 1.0)))
        # trees stand on the terrain
        r = self.all
        cell = 3.6
        gx, gz = np.arange(self.gx[1], self.gx[-2], cell), np.arange(self.gz[1], self.gz[-2], cell)
        X, Z = np.meshgrid(gx, gz)
        P = np.stack([X.ravel(), Z.ravel()], 1) + rng.uniform(-1.6, 1.6, (X.size, 2))
        d, i = nearest(P, r.pos[:, [0, 2]])
        keep = d < 95
        P, d, i = P[keep], d[keep], i[keep]
        side = self._side_of(P, i)
        e = d - r.width[i]/2
        want = np.where(side < 0, r.trees["left"][i], r.trees["right"][i])
        reach = np.where(side < 0, r.prof["left"][0][i, 6], r.prof["right"][0][i, 6])
        chance = want*self._density(P, e)
        ends = ((i < 2) | (i > r.n - 3)) & (not self.route.loop)                       # past the ends, trees close the view
        chance = np.where(ends, np.maximum(chance, .6*(e < 40)), chance)
        ok = (rng.random(len(P)) < chance) & (e > np.where(ends, 5, np.maximum(self.tree_room, reach*.8)))
        P, e = P[ok], e[ok]
        y = self.grid(self.H, P)
        self.tree_xy = P
        pick = rng.choice(len(kinds), len(P), p=share)
        for q, yy, ee, k in zip(P, y, e, pick):
            near = ee < 24
            if ee < 30 and rng.random() < .55:            # bushes hide the foot of the wood
                items.append(("bush", q[0] + rng.uniform(-1.5, 1.5), yy - .2, q[1] + rng.uniform(-1.5, 1.5), rng.random()*6.28, rng.uniform(.9, 1.9)))
            items.append((f"{kinds[k]}_{'tree' if near else 'card'}{rng.integers(2)}", q[0], yy - .25, q[1], rng.random()*6.28, rng.uniform(.75, 1.25)))
        self.items = items

    def _density(self, P, e):
        """How likely a tree is at each place, 0 to 1. e is the distance from the road's edge."""
        clump = .55 + .75*np.sin(P[:, 0]*.071 + 1.3)*np.sin(P[:, 1]*.063 + .4)
        return np.clip(clump + .25, .12, 1)*np.where(e < 26, .95, np.where(e < 50, .60, .34))

    def _canopy(self):
        """Canopy cover on the terrain grid, then the baked sun."""
        C = np.zeros_like(self.H)
        u, v = np.round((self.tree_xy[:, 0] - self.gx[0])/CELL).astype(int), np.round((self.tree_xy[:, 1] - self.gz[0])/CELL).astype(int)
        np.add.at(C, (np.clip(v, 0, C.shape[0] - 1), np.clip(u, 0, C.shape[1] - 1)), 1)
        for ax in (0, 1):
            C = (np.roll(C, 1, ax) + 2*C + np.roll(C, -1, ax))/4
        self.cover = np.clip(C*1.5, 0, 1)

    def shade(self, P, leafy=False):
        """0 in the sun, 1 in shadow. Walks toward the sun through the hills and the crowns standing on them.
        leafy leaves out the hills, which cast no dappled light."""
        P = np.asarray(P, float)
        flat = self.sun[[0, 2]]
        block, crown = np.zeros(len(P)), np.zeros(len(P))
        for t in steps(2.0, 46, 2.5, len(P)):
            q = P[:, [0, 2]] + flat*t[..., None]
            ray = P[:, 1] + .3 + self.sun[1]*t
            g = self.grid(self.H, q)
            block = np.maximum(block, (np.clip((g - ray)/1.5, 0, 1)*(t > 5)).max(0))
            inside = np.clip((ray - g - self.crown[0])/1.2, 0, 1)*np.clip((g + self.crown[1] - ray)/2, 0, 1)
            crown += (self.grid(self.cover, q)*inside*.34).sum(0)
        c = 1 - np.exp(-crown)
        if self.decks or self.tunnels:
            block = np.maximum(block, crossing.shade(self, P))
        return c*(1 - block) if leafy else np.maximum(block, c)

    # ------------------------------------------------------------ meshes
    def rows(self, a, b, pitch=ROW):
        k = int(round(pitch/STEP))
        i = np.arange(int(a/STEP), int(b/STEP) + 1, k)
        last = min(int(round(b/STEP)), self.route.n - 1)
        i = i[i <= last]
        i = np.append(i, last) if i[-1] != last else i
        more = np.arange(i[0], last + 1)
        return np.union1d(i, more[self.fine[more]])

    def chunks(self):
        L, out, a = self.route.length, [], 0.0
        while a < L - 1:
            b = a + CHUNK
            if L - b < CHUNK*.4:
                b = L
            out.append((a, b))
            a = b
        return out

    def tint(self, P, light=(1, 1, 1), dark=(.24, .29, .34), jitter=.06):
        """Vertex colour: sun or bluish shade, with slight blotches so that tiles do not show."""
        if self.tunnels and self.name == "main" and not getattr(self, "_lit", False):       # lamps burn in a tunnel by day too
            self._lit, t = True, crossing.inside(self, P, 6.0)[:, None]
            out = self.tint(P, light, dark, jitter)
            self._lit = False
            return out*(1 - t) + np.array((.60, .43, .25))*t
        if self.night:
            return np.sqrt(self.glow(P))             # stored as a square root, or dark tones would show steps
        s = self.shade(P)[:, None]
        j = 1 + jitter*np.sin(P[:, :1]*.37 + P[:, 2:]*.23)*np.sin(P[:, :1]*.11 - P[:, 2:]*.17)
        return (np.array(light)*(1 - s) + np.array(dark)*s)*j

    def road_strip(self, i, across=4, lift=0.0, lo=-1.0, hi=1.0):
        """Grid of points over the road. lo and hi run from -1, left edge, to 1, right edge."""
        r, u = self.route, np.linspace(lo, hi, across + 1)
        half = r.width[i]/2
        P = np.stack([r.at(r.s[i], k*half) for k in u], 1)
        P[..., 1] += lift + np.maximum(0, 1 - np.abs(u))[None]*.05
        if self.name != "main":                           # slips under the roads it meets
            for name, other in self.routes.items():
                if name == self.name:
                    break
                P[..., 1] -= .09*np.clip(-outside(P.reshape(-1, 3)[:, [0, 2]], other)/.3, 0, 1).reshape(P.shape[:2])
        uv = np.stack([np.broadcast_to((u + 1)/2, P.shape[:2]), np.repeat(r.s[i][:, None]/self.along, len(u), 1)], -1)
        return P, uv

    def terrain_tiles(self, size=32):
        for a in range(0, len(self.gz) - 1, size):
            for b in range(0, len(self.gx) - 1, size):
                z, x = np.arange(a, min(a + size, len(self.gz) - 1) + 1), np.arange(b, min(b + size, len(self.gx) - 1) + 1)
                X, Z = np.meshgrid(self.gx[x], self.gz[z])
                P = np.stack([X, self.shown[np.ix_(z, x)], Z], -1)
                yield P, self.hole[np.ix_(z, x)]

    def far_strips(self):
        """Rows of painted forest across the hillsides, 30 to 110 m out, each following the ground."""
        r, out = self.route, []
        for side, sign in (("left", -1), ("right", 1)):
            for off, tall in self.far_rows:
                n = int(24/STEP)
                i = np.arange(0, r.n, n)
                q = r.pos[i][:, [0, 2]] + r.right[i][:, [0, 2]]*(sign*(off + 5*np.sin(i*.37)))[:, None]
                d = nearest(q, np.concatenate([self.all.pos[:, [0, 2]], self.route.pos[self.apart][:, [0, 2]]]) if self.decks or self.tunnels else self.all.pos[:, [0, 2]])[0]
                y = self.grid(self.H, q)
                for k in range(len(i) - 1):
                    if min(d[k], d[k + 1]) < off*.82 or self.trees[side][i[k]] < .15:
                        continue
                    a, b = q[k], q[k + 1]
                    L = np.linalg.norm(b - a)
                    if L < 3 or L > 60:
                        continue
                    u0 = k*.31 + off
                    w = L/(tall*4)
                    V = np.array([[a[0], y[k] - 2, a[1]], [b[0], y[k + 1] - 2, b[1]], [b[0], y[k + 1] - 2 + tall, b[1]], [a[0], y[k] - 2 + tall, a[1]]])
                    U = np.array([[u0, 1], [u0 + w, 1], [u0 + w, .012], [u0, .012]])       # short of the edge, where the picture would start again
                    if sign > 0:                                # face the road
                        V, U = V[[1, 0, 3, 2]], U[[1, 0, 3, 2]]
                    out.append((V, U, i[k]*STEP, off))
        return out


def steps(a, b, by, many):
    """Distances along a ray toward the sun, as columns. For few points they come all at once, which is much faster."""
    t = np.arange(a, b, by)[:, None]
    return [t] if many < 400 else [q[None] for q in t]


def nearest(P, C, block=3000):
    """Distance and index of the closest of the points C."""
    d, i = np.empty(len(P)), np.empty(len(P), int)
    cc = (C**2).sum(1)
    for a in range(0, len(P), block):
        q = P[a:a + block]
        m = np.maximum((q**2).sum(1)[:, None] + cc[None] - 2*q @ C.T, 0)
        i[a:a + block] = m.argmin(1)
        d[a:a + block] = np.sqrt(m[np.arange(len(q)), i[a:a + block]])
    return d, i


def grid_tris(rows, cols):
    """Two triangles per cell, facing up when rows run forward and columns run right."""
    a = (np.arange(rows - 1)[:, None]*cols + np.arange(cols - 1)[None]).ravel()
    return np.concatenate([np.stack([a, a + 1, a + cols], 1), np.stack([a + 1, a + cols + 1, a + cols], 1)])


def normals(P, T):
    n = np.zeros_like(P, dtype=float)
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for k in range(3):
        np.add.at(n, T[:, k], f)
    return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- plants as meshes
class Plant:
    def __init__(self):
        self.parts = {}

    def add(self, mat, P, T, U, C, N):
        q = self.parts.setdefault(mat, [[], [], [], [], [], 0])
        q[1].append(np.asarray(T) + q[5])
        for k, v in zip((0, 2, 3, 4), (P, U, C, N)):
            q[k].append(np.asarray(v, float))
        q[5] += len(P)

    def card(self, mat, centre, right, up, uv, middle, bottom, top, dark=.34):
        """One leaf card. Normals point away from the middle of the crown, so the crown shades like a ball."""
        c, x, y = map(np.asarray, (centre, right, up))
        P = np.array([c - x - y, c + x - y, c + x + y, c - x + y], float)
        u0, v0, u1, v1 = uv
        N = P - np.asarray(middle)
        N[:, 1] = np.abs(N[:, 1])*.6 + .8*np.linalg.norm(N, axis=1).mean()
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        t = np.clip((P[:, 1] - bottom)/(top - bottom), 0, 1)
        out = np.clip(np.linalg.norm((P - middle)[:, [0, 2]], axis=1)/((top - bottom)*.42), 0, 1)
        s = dark + (1 - dark)*(.62*t + .38*out)
        self.add(mat, P, [[0, 1, 2], [0, 2, 3]], [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], np.repeat(s[:, None], 3, 1), N)

    def trunk(self, mat, top, r0, r1, sides=6, lean=(0, 0), foot=(0, 0, 0), dark=.5):
        a = np.linspace(0, 2*math.pi, sides + 1)
        ring = np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], 1)
        f = np.array(foot, float)
        P = np.concatenate([ring*r0 + f, ring*r1 + f + [lean[0], top, lean[1]]])
        U = np.concatenate([np.stack([a/math.pi, np.full_like(a, top/1.5)], 1), np.stack([a/math.pi, np.zeros_like(a)], 1)])
        m = sides + 1
        T = np.concatenate([[[k, k + m, k + 1], [k + 1, k + m, k + m + 1]] for k in range(sides)])
        self.add(mat, P, T, U, np.full((2*m, 3), dark) + np.r_[np.full(m, .15), np.zeros(m)][:, None], np.concatenate([ring, ring]))

    def prims(self, mats):
        return [dict(pos=np.concatenate(P), tri=np.concatenate(T), uv=np.concatenate(U), col=np.concatenate(C), nrm=np.concatenate(N), material=mats[m])
                for m, (P, T, U, C, N, _) in self.parts.items()]

    @property
    def tris(self):
        return sum(len(np.concatenate(q[1])) for q in self.parts.values())


def pine(rng, v):
    """A tall pine: a bare trunk for the lower half, and above it short boughs in loose tiers. With its flat twin for far away."""
    tall = 24.0
    p = Plant()
    p.trunk("bark", tall*.97, .42, .07, 7, lean=(rng.uniform(-.3, .3), rng.uniform(-.3, .3)), dark=.62)
    for k in range(3):                                # dead stubs below the crown
        a = rng.uniform(0, 6.28)
        y = tall*rng.uniform(.24, .40)
        p.trunk("bark", .1, .05, .02, 3, lean=(math.cos(a)*1.2, math.sin(a)*1.2), foot=(0, y, 0), dark=.45)
    for k in range(12):
        t = k/11
        y = tall*(.42 + .55*t) + rng.uniform(-.3, .3)
        reach = 3.5*min(1, .55 + 1.6*t)*(1 - t)**.62 + .5
        for m in range(4 if k % 3 else 3):
            a = m*2*math.pi/(4 if k % 3 else 3) + k*1.1 + rng.uniform(-.35, .35)
            way, cross = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            far = reach*rng.uniform(.75, 1.15)
            x = (way + [0, -.20 + .35*t, 0])*far/2
            c = np.array([0, y, 0]) + x
            p.card("pine_needles", c, x, cross*far*.44 + [0, rng.uniform(-.12, .30), 0], (0, 0, 1, 1), (0, y - 1.8, 0), tall*.25, tall, .50)
    for a in (v*.8, v*.8 + math.pi/2):                 # fills the gaps between the boughs
        p.card("pine_card", (0, tall/2, 0), np.array([math.cos(a), 0, math.sin(a)])*tall*.19, (0, tall/2, 0), (0, 0, 1, 1), (0, tall*.45, 0), 0, tall, .34)
    c = Plant()
    for a in (v*.8, v*.8 + math.pi/2):
        c.card("pine_card", (0, tall/2, 0), np.array([math.cos(a), 0, math.sin(a)])*tall*.25, (0, tall/2, 0), (1, 0, 0, 1) if v else (0, 0, 1, 1), (0, tall*.45, 0), 0, tall, .40)
    return p, c


def prototypes(mix, seed):
    """Two variants per kind: a modeled tree for beside the road, and a crossed card for behind it."""
    rng = np.random.default_rng(seed)
    out = {}
    for kind in mix:
        for v in range(2):
            p = Plant()
            if kind == "pine":
                out[f"pine_tree{v}"], out[f"pine_card{v}"] = pine(rng, v)
                continue
            if kind == "conifer":
                tall = rng.uniform(10.5, 13)
                p.trunk("bark", tall*.93, .24, .05)
                lo = tall*.16
                for k in range(9):
                    t = k/8
                    y, reach = lo + (tall*.90 - lo)*t, 2.7*(1 - t)**.8 + .45
                    for m in range(4):
                        a = m*math.pi/2 + k*.9 + rng.uniform(-.2, .2)
                        out_, cross = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
                        x = (out_ + [0, -.38, 0])*reach/2
                        c = np.array([0, y, 0]) + x
                        p.card("needles", c, x, cross*reach*.42 + [0, .10, 0], (0, 0, 1, 1), (0, y - 1.5, 0), 0, tall, .52)
                for a in (0, math.pi/2):
                    p.card("conifer_card", (0, tall*.52, 0), np.array([math.cos(a), 0, math.sin(a)])*tall*.19, (0, tall*.50, 0), (0, 0, 1, 1), (0, tall*.45, 0), 0, tall, .30)
            else:
                tall = rng.uniform(7.5, 9.5)
                mid = np.array([0, tall*.64, 0])
                p.trunk("bark", tall*.50, .22, .13, lean=(.2, -.1))
                for m in range(3):
                    a = m*2.1 + rng.random()
                    p.trunk("bark", tall*.33, .10, .03, 4, (math.cos(a)*1.5, math.sin(a)*1.5), (.1, tall*.38, 0), .4)
                for k in range(26):
                    a, h = k*2.4 + rng.uniform(-.3, .3), rng.uniform(-1, 1)
                    w = math.sqrt(1 - h*h*.85)
                    c = mid + [math.cos(a)*w*tall*.27, h*tall*.24, math.sin(a)*w*tall*.27]
                    f = rng.uniform(0, math.pi)
                    size = tall*rng.uniform(.15, .21)
                    tilt = rng.uniform(-.5, .5)
                    p.card(f"{kind}_leaf", c, np.array([math.cos(f), tilt*.5, math.sin(f)])*size, np.array([-math.sin(f)*tilt, 1, math.cos(f)*tilt])*size,
                           (0, 0, 1, 1) if k % 2 else (1, 0, 0, 1), mid - [0, tall*.1, 0], tall*.3, tall*.98, .30)
            out[f"{kind}_tree{v}"] = p
            c = Plant()
            tall, half = (rng.uniform(10.5, 13), .25) if kind == "conifer" else (rng.uniform(8, 9.5), .47)
            turn = rng.random()
            for a in (turn, turn + math.pi/2):
                flip = (1, 0, 0, 1) if v else (0, 0, 1, 1)
                c.card(f"{kind}_card", (0, tall/2, 0), np.array([math.cos(a), 0, math.sin(a)])*tall*half, (0, tall/2, 0), flip, (0, tall*.45, 0), 0, tall, .36)
            out[f"{kind}_card{v}"] = c
    b = Plant()
    for k in range(4):
        a = k*math.pi/4
        x = np.array([math.cos(a), 0, math.sin(a)])
        b.card("bush", x[[2, 1, 0]]*[.25, 0, -.25] + [0, .62, 0], x*1.15, (0, .72, 0), (0, 0, 1, 1), (0, .3, 0), -.1, 1.35, .38)
    out["bush"] = b
    g = Plant()
    for k in range(3):
        a = k*math.pi/3
        g.card("tuft", (0, .27, 0), np.array([math.cos(a), 0, math.sin(a)])*.62, (0, .31, 0), (0, 0, 1, 1), (0, -.3, 0), -.05, .55, .45)
    out["tuft"] = g
    return out
