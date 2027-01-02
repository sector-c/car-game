"""City levels: a road above, at or below street level, with buildings, signs and lamps around it.

The ground is flat and lies at height 0. What the road is follows from its height: above 4.5 m it stands on piers,
below 0 it runs in a cutting, and where its surface is Tunnel it goes under the city.
"""
import math

import numpy as np

import citytex as ct
import countries
import fronts
import spurs
import stores
import textures as tx
import usa_parts
from levelkit import CELL, ROW, Level, nearest, steps
from mesh import Bag, box, strip
import overhead
from route import STEP, labels, smooth, zones

GROUND = -.12           # the yards lie a little under the road, so neither pokes through the other
DECK, PIER_FROM, ROOF = 1.6, 4.5, 5.2       # depth of the bridge deck, lowest road on piers, tunnel height
FINE = 2.5              # grid for building shadows

# Same seven points and six strips as the country roadsides. None stands for a height that follows the road's own.
SIDES = {
    "street": dict(mats=["kerb", "pave", "pave", "pave", "pave", "pave", "pave"], stop=.45),
    "event": dict(mats=["kerb", "parapet", "parapet", "parapet", "pave", "pave", "pave"], stop=.5),      # a street closed for a race: concrete blocks under a catch fence
    "mouth": dict(mats=["kerb", "pave", "pave", "pave", "pave", "pave", "pave"], stop=.45),     # where a spur opens: hidden, the spur brings its own
    "parapet": dict(mats=["kerb", "parapet", "parapet", "parapet", "parapet", "parapet", "parapet"], stop=.5),
    "panel": dict(mats=["kerb", "parapet", "panel", "panel", "parapet", "parapet", "parapet"], stop=.5),
    "railing": dict(mats=["kerb", "parapet", "parapet", "parapet", "parapet", "parapet", "parapet"], stop=.5),
    "fence": dict(mats=["kerb", "parapet", "parapet", "parapet", "parapet", "parapet", "parapet"], stop=.5),
    "twin": dict(mats=["kerb", "parapet", "parapet", "parapet", "deck", "parapet", "parapet"], stop=.5),
    "cutting": dict(mats=["kerb", "tile", "tile", "parapet", "pave", "pave", "pave"], stop=.5),
    "tunnel": dict(mats=["kerb", "tunnel", "tunnel", "tunnel", "tunnel", "tunnel", "tunnel"], stop=.5),
}
TILE = {"kerb": 1.2, "pave": 3.0, "parapet": 4.0, "panel": 3.0, "tile": 2.0, "tunnel": ROOF, "lawn": 4.0, "lot": 24.0, "deck": 3.0}
WALK = ("street", "event")            # sides with a pavement and shops
RAISED = ("parapet", "panel", "railing", "fence", "twin")
TWIN = 9.9               # how far the second carriageway reaches beyond the edge of the first

NIGHT = dict(sky=(8, 10, 24), haze=(34, 31, 42), cloud=(40, 36, 46), clouds=.40, fog=.0014,
             moon=(.060, .070, .105), lamp=(1.0, .86, .62))
TINTS = np.array([(1, 1, 1), (1, .95, .88), (.90, .94, 1), (.84, .84, .86), (1, .90, .80), (.94, 1, .96)])
PAINTS = np.array([(.92, .92, .92), (.10, .11, .13), (.62, .64, .67), (.52, .07, .06), (.08, .17, .40), (.80, .76, .62)])
up = np.array([0, 1.0, 0])


def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class City(Level):
    sides, tile, skirt = SIDES, TILE, None
    open_kind, open_reach = "mouth", 0
    lamp_reach = 7.5

    def _roadsides(self):
        self.country, self.closed = countries.of(self.spec), self.spec.get("district") == "grid"
        super()._roadsides()
        r, back = self.route, self.spec.get("setback", 0)
        self.lanes = zones(self.spec.get("lanes", 2), r.s).astype(int)
        self.setback = {k: zones(back.get(k, 0) if isinstance(back, dict) else back, r.s) for k in ("left", "right")}
        # Streets carry both directions unless they have more than two lanes. Decks and tunnels never do.
        flat = np.isin(self.kind["left"], WALK + ("mouth",)) | np.isin(self.kind["right"], WALK + ("mouth",))
        self.two_way = flat & (zones(self.spec["two_way"], r.s) > 0 if "two_way" in self.spec else self.lanes == 2)
        # Where streets cross and signals stand, in countries that put them at the corners: (distance, half the width of the other street)
        self.junctions = sorted({(sp.at, sp.w/2) for sp in self.spurs if sp.sides == "street" and sp.w >= 6}) if self.country.signals == "standing" else []
        self.over = [overhead.Over(q, self) for q in self.spec.get("overheads", [])]

    def _clearance(self):
        for side in self.kind.values():
            side[self.surface == "Tunnel"] = "tunnel"
        self.under = self.surface == "Tunnel"
        super()._clearance()

    # ------------------------------------------------------------ cross-sections
    def _profiles(self):
        r = self.route
        self.prof, self.slope, self.stop = {}, {}, {}
        for side in ("left", "right"):
            pts = np.array([self._section(k, y) for k, y in zip(self.kind[side], self.edge(side)[:, 1])])
            off, h = pts[..., 0], pts[..., 1]
            # Kinds melt into each other over a few metres, but a tunnel mouth stays a clean edge.
            a, b = smooth(off, 4), smooth(h, 4)
            mouth = smooth(self.under.astype(float), 6)
            keep = ((mouth > 0) & (mouth < 1))[:, None]
            off, h = np.where(keep, off, a), np.where(keep, h, b)
            fit = np.minimum(1, (self.room[side] - .7)/np.maximum(off[:, 6] - .7, .1))[:, None]
            off = np.where(off > 1.1, 1.1 + (off - 1.1)*np.clip(fit, .05, 1), off)
            self.prof[side] = (np.maximum.accumulate(off, 1), h)
            self.slope[side] = np.zeros(r.n)
            self.stop[side] = np.full(r.n, .5)

    @staticmethod
    def _section(kind, y):
        foot = -y - .5 if y < PIER_FROM else -DECK              # low ramps stand on solid walls
        face = max(foot, -DECK + .1)
        if kind in ("street", "mouth"):
            return [(0, 0), (.14, .14), (.4, .15), (1.4, .17), (2.8, .17), (4.2, .17), (5.5, .15)]
        if kind == "event":
            return [(0, 0), (.40, .02), (.52, .85), (.76, .85), (.88, .17), (3.5, .17), (5.5, .15)]
        if kind == "panel":
            return [(0, 0), (.5, .02), (.62, 1.0), (.68, 3.5), (.96, 4.4), (1.0, face), (1.01, foot)]
        if kind == "railing":
            return [(0, 0), (.5, .02), (.54, .34), (.58, .36), (.90, .36), (.95, face), (.96, foot)]
        if kind == "twin":                                      # the other direction of the same road, past a low wall
            return [(0, 0), (.5, .02), (.58, .85), (.84, .85), (.92, .01), (TWIN - .35, .01), (TWIN - .25, 1.0)]
        if kind == "cutting":
            top = max(-y + .9, .9)
            return [(0, 0), (.5, .02), (.58, top*.5), (.66, top), (.92, top), (.96, max(-y, 0)), (4.5, max(-y, 0) - .02)]
        if kind == "tunnel":
            return [(0, 0), (.5, .02), (.56, 1.7), (.60, 3.4), (.64, ROOF), (.66, ROOF), (.68, ROOF)]
        return [(0, 0), (.5, .02), (.56, .30), (.66, 1.0), (.90, 1.0), (.95, face), (.96, foot)]

    def side_point(self, side, i, j):
        sign = -1 if side == "left" else 1
        off, h = self.prof[side]
        r, e = self.route, self._edge[side]
        p = e[i] + r.right[i]*(sign*off[i, min(j, 6)])[..., None]
        p[..., 1] = e[i, 1] + h[i, min(j, 6)]
        if j == 7:
            kind = self.kind[side][i]
            p = p + r.right[i]*(sign*np.where(kind == "cutting", 6.0, np.where(kind == "twin", .25, .03)))[..., None]
            p[..., 1] = np.where(kind == "cutting", GROUND - .03, np.where(np.isin(kind, WALK), GROUND - .2, np.where(kind == "twin", e[i, 1] + np.where(e[i, 1] < PIER_FROM, -e[i, 1] - .5, -DECK), p[..., 1])))
        return p

    # ------------------------------------------------------------ ground and buildings
    def _terrain(self):
        r = self.route
        self._edge = {k: self.edge(k) for k in ("left", "right")}
        pad = self.spec.get("margin", 230)
        lo, hi = r.pos.min(0) - pad, r.pos.max(0) + pad
        self.gx, self.gz = np.arange(lo[0], hi[0] + CELL, CELL), np.arange(lo[2], hi[2] + CELL, CELL)
        X, Z = np.meshgrid(self.gx, self.gz)
        P = np.stack([X.ravel(), Z.ravel()], 1)
        d, i = nearest(P, r.pos[:, [0, 2]])
        self.near, self.near_i = d.reshape(X.shape), i.reshape(X.shape)
        self.H = self.shown = np.full(X.shape, GROUND)
        # A banked road dips below the ground on the inside of a bend, so the ground gives way under it
        low = np.minimum(self._edge["left"][:, 1], self._edge["right"][:, 1])
        half = r.width[self.near_i]/2
        self.shown = np.where((self.near < half + 3.2) & (low[self.near_i] < GROUND + .1) & (r.pos[self.near_i, 1] < 1), low[self.near_i] - .5, GROUND)
        # The ground is open over a cutting. Its own pavement and the lid over the tunnel mouth cover the ragged edge.
        self.hole = (self.near < r.width[self.near_i]/2 + 1.6) & (r.pos[self.near_i, 1] < -.05) & ~self.under[self.near_i]
        self._build()

    def _height(self, P):
        d, i = nearest(P, self.route.pos[:, [0, 2]])
        return np.full(len(P), GROUND), d, i

    def _build(self):
        """Rows of buildings along both sides, the nearest row first. Each new one must clear the road and the others."""
        r, spec = self.route, self.spec
        rng = np.random.default_rng(self.seed + 900)
        b = dict(height=22, spread=.42, towers=.06, density=.86, styles=self.country.styles, signs=.30, shops=True)
        b.update(spec.get("buildings", {}))
        fill = zones(b["density"], r.s)
        open_road = r.pos[~self.under][:, [0, 2]], (r.width/2)[~self.under]
        for side, sign in (("left", -1), ("right", 1)):
            on = self.kind[side] == "twin"
            if on.any():
                c = r.pos[on] + r.right[on]*sign*((r.width[on] + TWIN)/2)[:, None]
                open_road = np.concatenate([open_road[0], c[:, [0, 2]]]), np.concatenate([open_road[1], np.full(on.sum(), TWIN/2)])
        if self.spurs:                              # side streets and ramps need their room too
            # a street's buildings stand 5.4 m back from the road, and a side street's 3.6 m from its edge, behind the pavement
            c, rad = spurs.footprint(self, lambda sp: -1.8 if sp.sides == "street" else 1.5)
            open_road = np.concatenate([open_road[0], c]), np.concatenate([open_road[1], rad])
        for o in self.over:                         # and nothing is built under a road that crosses above
            c = o.line(4.0)
            open_road = np.concatenate([open_road[0], c]), np.concatenate([open_road[1], np.full(len(c), o.wide/2 - 1.5)])
        self.houses, self.lots = [], []
        boxes = []                                  # centre, axis along the road, half sizes, for the overlap test
        if self.closed:
            self._blocks(b, rng, open_road, boxes)
        for band, back in enumerate((0, 24, 50, 82, 122, 170) if not self.closed else ()):
            for side, sign in (("left", -1), ("right", 1)):
                s = float(rng.uniform(2, 14))
                while s < r.length:
                    k = int(s/STEP)
                    wide = 16 if band == 0 else 20 if band < 3 else 28
                    w, deep = ct.BAY*round(wide*rng.uniform(.75, 1.5)/ct.BAY), ct.BAY*round(rng.uniform(12, 20)/ct.BAY)
                    m = min(int((s + w/2)/STEP), r.n - 1)
                    street = self.kind[side][m] in WALK
                    gap = (5.5 + self.setback[side][m] if street else 7.5 if self.kind[side][m] == "cutting" else 4.0 + 5*rng.random()) + back + (TWIN if self.kind[side][m] == "twin" else 0)
                    n, f = r.right[m][[0, 2]]*sign, r.forward[m][[0, 2]]
                    c = r.pos[m][[0, 2]] + n*(r.width[m]/2 + gap + deep/2)
                    s += w + (rng.uniform(.6, 2.0) if band == 0 else rng.uniform(2, 14))
                    if rng.random() > fill[m]*(1 if band < 3 else .8):
                        if band < 2:
                            self.lots.append((c, f, n, w/2, deep/2, band))
                        continue
                    half = (w/2, deep/2)
                    if not self._clear(c, f, n, half, open_road, 5.4 if street else 3.2) or any(overlap(c, f, n, half, q) for q in boxes if abs(c - q[0]).max() < 48):
                        continue
                    tall = b["height"]*math.exp(rng.normal(0, b["spread"]))*(1 + .12*band)
                    tower = rng.random() < b["towers"]*(.4 if band == 0 else 1.3)
                    if tower:
                        tall = rng.uniform(75, 135)
                    over = max(r.pos[m, 1], 0)
                    shop = bool(b["shops"]) and band < 2
                    floors = max(2, int(round((tall + over*.5)/ct.FLOOR)))
                    high = floors*ct.FLOOR + (4.0 if shop else 0)
                    style = str(rng.choice(list(self.country.towers))) if tower else str(rng.choice(list(b["styles"])))
                    board = not tower and band < 3 and rng.random() < b["signs"]
                    boxes.append((c, f, n, half))
                    self.houses.append(dict(c=c, f=f, n=n, half=half, high=high, floors=floors, style=style, band=band, shop=shop, board=board, tower=tower,
                                            tint=TINTS[rng.integers(len(TINTS))]*rng.uniform(.86, 1.0), shift=int(rng.integers(8)), at=m*STEP, street=street and band == 0,
                                            pick=rng.integers(0, 1000, 4), shape=self._shape(rng, tower, w, deep, tall)))
        # buildings line the side streets too, facing them, so that each reads as a street and not a gap
        for sp in self.spurs if not self.closed else ():
            if sp.sides != "street" or sp.kind == "driveway":
                continue
            for side, sgn in (("left", -1), ("right", 1)):
                t = sp.clear_t + 2 + float(rng.uniform(0, 3))
                t = max(t, self.setback[sp.side][int(sp.at/STEP)] + 3)           # not in front of the row that stands back
                while t < sp.L - 6:
                    j = int(np.argmin(np.abs(sp.t - t)))
                    f, n = sp.forward[j], sp.rs[j]*sgn
                    w, deep = ct.BAY*round(16*rng.uniform(.75, 1.4)/ct.BAY), ct.BAY*round(rng.uniform(12, 18)/ct.BAY)
                    w = min(w, ct.BAY*max(2, round((sp.L - t)/ct.BAY)))
                    c = sp.centre_at(t) + f*(w/2) + n*(sp.w/2 + 3.6 + deep/2)
                    t += w + rng.uniform(.6, 2.0)
                    half = (w/2, deep/2)
                    if rng.random() > .92 or not self._clear(c, f, n, half, open_road, 5.3) or any(overlap(c, f, n, half, q) for q in boxes if abs(c - q[0]).max() < 48):
                        continue
                    floors = max(2, int(round(b["height"]*math.exp(rng.normal(0, b["spread"]))/ct.FLOOR)))
                    boxes.append((c, f, n, half))
                    self.houses.append(dict(c=c, f=f, n=n, half=half, high=floors*ct.FLOOR + 4.0, floors=floors, style=str(rng.choice(list(b["styles"]))), band=0,
                                            shop=bool(b["shops"]), board=rng.random() < b["signs"], tower=False, tint=TINTS[rng.integers(len(TINTS))]*rng.uniform(.86, 1.0),
                                            shift=int(rng.integers(8)), at=sp.at, street=True, pick=rng.integers(0, 1000, 4), shape=self._shape(rng, False, w, deep, 20)))
            # and one across its end, where it would go on out of sight
            f, n = sp.rs[-1], sp.forward[-1]
            w, deep = ct.BAY*round((sp.w + 10)/ct.BAY), ct.BAY*4
            c = sp.centre_at(sp.L) + n*(sp.w/2 + 2.6 + deep/2)
            half = (w/2, deep/2)
            if self._clear(c, f, n, half, open_road, 5.3) and not any(overlap(c, f, n, half, q) for q in boxes if abs(c - q[0]).max() < 48):
                floors = max(3, int(round(b["height"]/ct.FLOOR)))
                boxes.append((c, f, n, half))
                self.houses.append(dict(c=c, f=f, n=n, half=half, high=floors*ct.FLOOR + 4.0, floors=floors, style=str(rng.choice(list(b["styles"]))), band=0,
                                        shop=bool(b["shops"]), board=False, tower=False, tint=TINTS[rng.integers(len(TINTS))], shift=int(rng.integers(8)),
                                        at=sp.at, street=True, pick=rng.integers(0, 1000, 4), shape="box"))
        # a row across each end closes the view
        end_styles = b["styles"] if isinstance(b["styles"][0], str) else b["styles"][-1][1]
        for k, way in ((0, -1), (r.n - 1, 1)):
            f, n = r.right[k][[0, 2]], r.forward[k][[0, 2]]*way
            for row, back in enumerate((26, 58)):
                for t in np.arange(-3, 4)*26.0 + row*9:
                    c, half = r.pos[k][[0, 2]] + n*(back + 8) + f*t, (ct.BAY*3.5, ct.BAY*2.5)
                    if self._clear(c, f, n, half, open_road, 8) and not any(overlap(c, f, n, half, q) for q in boxes if abs(c - q[0]).max() < 48):
                        floors = max(4, int(b["height"]*math.exp(rng.normal(.15, .35))/ct.FLOOR))
                        boxes.append((c, f, n, half))
                        self.houses.append(dict(c=c, f=f, n=n, half=half, high=floors*ct.FLOOR + 4*(row == 0), floors=floors, style=str(rng.choice(list(end_styles))),
                                                band=row, shop=row == 0, board=rng.random() < .5, tower=False, tint=TINTS[rng.integers(len(TINTS))], shift=int(rng.integers(8)),
                                                at=min(k*STEP, r.length - 1), street=False, pick=rng.integers(0, 1000, 4), shape="box"))
        # Stores follow one another along each side of the road, so that none comes back until all the others have passed
        next_store = {1: 0, -1: len(self.country.stores)//2}
        for q in sorted((q for q in self.houses if q["shop"]), key=lambda q: (q["band"], q["at"])):
            side = 1 if (q["c"] - r.pos[int(q["at"]/STEP)][[0, 2]]) @ r.right[int(q["at"]/STEP)][[0, 2]] > 0 else -1
            q["store"] = next_store[side]
            next_store[side] = (next_store[side] + max(1, round(2*q["half"][0]/ct.BAY))) % len(self.country.stores)
        # Roof heights on a fine grid, for the shadows
        self.fx, self.fz = np.arange(self.gx[0], self.gx[-1], FINE), np.arange(self.gz[0], self.gz[-1], FINE)
        self.tops = np.full((len(self.fz), len(self.fx)), GROUND)
        for q in self.houses:
            reach = math.hypot(*q["half"])
            i0, i1 = np.searchsorted(self.fx, [q["c"][0] - reach, q["c"][0] + reach])
            j0, j1 = np.searchsorted(self.fz, [q["c"][1] - reach, q["c"][1] + reach])
            X, Z = np.meshgrid(self.fx[i0:i1] - q["c"][0], self.fz[j0:j1] - q["c"][1])
            on = (abs(X*q["f"][0] + Z*q["f"][1]) < q["half"][0]) & (abs(X*q["n"][0] + Z*q["n"][1]) < q["half"][1])
            self.tops[j0:j1, i0:i1] = np.where(on, np.maximum(self.tops[j0:j1, i0:i1], q["high"]), self.tops[j0:j1, i0:i1])
        self.solid = self.tops.copy()
        for o in self.over:
            X, Z = np.meshgrid(self.fx, self.fz)
            self.tops = np.where(o.covers(np.stack([X, Z], -1)), np.maximum(self.tops, o.top), self.tops)

    def _blocks(self, b, rng, road, boxes):
        """Closed blocks, as in a city built on a grid: buildings stand wall to wall along every street, and each kind has its
        own width and height. Where one does not fit, a narrower one is tried, and then the same a metre further on."""
        r, lots = self.route, self.country.lots
        pick = lambda v, s: v if not isinstance(v, (list, tuple)) or isinstance(v[0], str) else [q for a, q in v if s >= a][-1]
        spots = np.full((20000, 2), 1e9)                       # the middle of every building, to find the near ones at once
        def fits(c, f, n, half, need):
            near = np.flatnonzero(np.abs(spots[:len(boxes)] - c).max(1) < 60)
            return not any(overlap(c, f, n, half, boxes[q], -.15) for q in near) and self._clear(c, f, n, half, road, need)
        def claim(c, f, n, half):
            spots[len(boxes)] = c
            boxes.append((c, f, n, half))
        def row(place, t, end, s_of, band, need, tight):
            while t < end - 4:
                s = s_of(t)
                style = str(rng.choice(list(pick(b["styles"], s))))
                lo, hi, low, top = lots.get(style, (4, 7, 5, 12))
                bays = int(rng.integers(lo, hi + 1))
                wide = tight(t)
                deep = ct.BAY*int(rng.integers(4, 7) if band else 6 if bays > 4 else 5)
                found = None
                for w in dict.fromkeys(min(wide, ct.BAY*q) for q in (bays, max(2, bays//2), 3, 2)):
                    p, f, n = place(t + w/2)
                    if p is not None and fits(p + n*deep/2, f, n, (w/2, deep/2), need):
                        found = w
                        break
                if found is None:
                    t += 1.0
                    continue
                if band and rng.random() > pick(b["density"], s):
                    t += found
                    continue
                if found < ct.BAY*lo*.7 and top > 12:                 # a sliver between two others is no place for a tower
                    style, low, top = "tenement_tan", 4, 6
                floors = int(rng.integers(low, top + 1))
                shop = bool(pick(b["shops"], s)) and band < 2 and style != "brownstone"
                tower = floors > 20
                c, half = p + n*deep/2, (found/2, deep/2)
                shape = "setback" if style in usa_parts.usa.STEPPED and found > 18 else "step" if floors > 12 and rng.random() < .4 else "box"
                claim(c, f, n, half)
                self.houses.append(dict(c=c, f=f, n=n, half=half, high=floors*ct.FLOOR + 4.0*shop, floors=floors, style=style, band=band, shop=shop,
                                        board=not tower and floors < 16 and band < 3 and rng.random() < b["signs"], tower=tower, tint=TINTS[rng.integers(len(TINTS))]*rng.uniform(.80, 1.0),
                                        shift=int(rng.integers(8)), at=min(s, r.length - 1), street=band == 0, pick=rng.integers(0, 1000, 4), shape=shape,
                                        screens=band == 0 and rng.random() < pick(b.get("screens", 0), s), corner=False))
                t += found + (rng.uniform(1, 9) if band > 1 else .02)
        def beside(side, sign, back):
            def place(s):
                m = min(int(s/STEP), r.n - 1)
                k = self.kind[side][m]
                p = r.at(min(s, r.length), sign*(r.width[m]/2 + 5.5 + self.setback[side][m] + (0 if k in WALK or k == "mouth" else 1.5) + back))
                return p[[0, 2]], r.forward[m][[0, 2]], r.right[m][[0, 2]]*sign
            return place
        bend = lambda s: 9.6 if abs(r.curv[max(0, int(s/STEP) - 6):int(s/STEP) + 7]).max() > 1/80 else 99.0
        for side, sign in (("left", -1), ("right", 1)):
            row(beside(side, sign, 0), 1.0, r.length, lambda s: s, 0, 5.3, bend)
        for sp in self.spurs:
            if sp.sides != "street" or sp.kind == "driveway":
                continue
            for sgn in (-1, 1):
                def place(t):
                    j = int(np.argmin(np.abs(sp.t - t)))
                    return sp.centre_at(t) + sp.rs[j]*sgn*(sp.w/2 + 3.7), sp.forward[j], sp.rs[j]*sgn
                for band, t0, t1 in ((0, sp.clear_t + 1, min(48, sp.L)), (1, min(48, sp.L), sp.L)):
                    row(place, t0, t1, lambda t: sp.at, band, 5.2, lambda t: 99.0)
            f, n = sp.rs[-1], sp.forward[-1]                          # and one across its end
            half = (ct.BAY*round((sp.w + 10)/ct.BAY)/2, ct.BAY*2)
            c = sp.centre_at(sp.L) + n*(2.6 + half[1])
            if fits(c, f, n, half, 1.0):
                style = str(rng.choice(list(pick(b["styles"], sp.at))))
                floors = int(rng.integers(6, 16))
                claim(c, f, n, half)
                self.houses.append(dict(c=c, f=f, n=n, half=half, high=floors*ct.FLOOR, floors=floors, style=style, band=2, shop=False, board=False, tower=False, tint=TINTS[rng.integers(len(TINTS))],
                                        shift=int(rng.integers(8)), at=sp.at, street=False, pick=rng.integers(0, 1000, 4), shape="box"))
        for band, back in enumerate((24, 50, 82, 122), 1):
            for side, sign in (("left", -1), ("right", 1)):
                row(beside(side, sign, back), 1.0, r.length, lambda s: s, band, 5.3, lambda s: 99.0)

    @staticmethod
    def _shape(rng, tower, w, deep, tall):
        """Plain boxes make a dull street, so about half of the larger buildings step back, bend or lose their corners."""
        if min(w, deep) < ct.BAY*4 or tall < 14:
            return "box"
        return str(rng.choice(["box", "step", "round", "cut"], p=[.15, .40, .25, .20] if tower else [.48, .24, .14, .14]))

    @staticmethod
    def _clear(c, f, n, half, road, need):
        t = np.linspace(-1, 1, 9)
        rim = np.concatenate([np.stack([t, np.full(9, k)], 1) for k in (-1, 0, 1)])
        P = c + rim[:, :1]*half[0]*f + rim[:, 1:]*half[1]*n
        d, i = nearest(P, road[0])
        return (d - road[1][i]).min() >= need

    # ------------------------------------------------------------ lamps
    def _lamps(self):
        """Tall lamps along the road, and orange ones inside the tunnels."""
        r, gap = self.route, zones(self.spec.get("lamps", 30), self.route.s)
        self.lamps, s, turn = [], 20.0, 1
        while s < r.length - 8:
            k = int(s/STEP)
            if gap[k] <= 0 or self.under[k]:
                s += STEP
                continue
            if self.covered(r.pos[k], 4 + r.width[k]/2):                     # no lamp reaches up through a bridge
                s += STEP
                continue
            turn = -turn
            side, sign = ("left", -1) if turn < 0 else ("right", 1)
            foot = self._edge[side][k] + r.right[k]*sign*{"street": .75, "event": 1.1}.get(self.kind[side][k], .80)
            foot[1] += {"parapet": 1.0, "panel": 1.0, "railing": .36, "street": .15, "event": .17, "fence": 1.0, "twin": .85}.get(self.kind[side][k], .9 - min(r.pos[k, 1], 0))
            head = foot + up*(8.6 if foot[1] - r.pos[k, 1] < 2 else 6.5) - r.right[k]*sign*2.0
            self.lamps.append((foot, head, r.right[k]*sign, r.forward[k]))
            s += max(10.0, gap[k])
        self.heads = np.array([q[1] for q in self.lamps]).reshape(-1, 3)
        # light from the shops falls on the pavement
        self.spill = np.array([[*(q["c"] - q["n"]*(q["half"][1] + 1.2) + q["f"]*t*q["half"][0]), 2.6] for q in self.houses if q["shop"] and q["band"] == 0
                               for t in (-.5, .5)]).reshape(-1, 3)[:, [0, 2, 1]]
        self.tubes = [(s, sgn) for s in np.arange(4, r.length, 12) if self.under[int(s/STEP)] for sgn in (-1, 1)]
        self.tube_heads = np.array([r.at(s, sgn*(r.width[int(s/STEP)]/2 - .4)) + up*(ROOF - .25) for s, sgn in self.tubes]).reshape(-1, 3)

    def hidden(self, A, B):
        """How high the buildings next door cover a wall, above the ground. In closed blocks most side walls stand against another."""
        if not self.closed:
            return 0.0
        out = unit(np.cross(B - A, up))
        t = np.linspace(.12, .88, 7)[:, None]
        P = np.concatenate([A + (B - A)*t + out*d for d in (1.9, 3.0)])
        i = np.clip(np.round((P[:, 0] - self.fx[0])/FINE).astype(int), 0, len(self.fx) - 1)
        j = np.clip(np.round((P[:, 2] - self.fz[0])/FINE).astype(int), 0, len(self.fz) - 1)
        return max(float(self.solid[j, i].min() - GROUND), 0.0)

    def near_mouth(self, s, reach=10):
        k = int(s/STEP)
        return any(m[max(0, k - int(reach/STEP)):k + int(reach/STEP)].any() for m in self.mouth.values())

    def covered(self, p, pad=0.0):
        """True where a bridge or an elevated road passes above a point."""
        return any(o.covers(np.asarray(p, float)[[0, 2]], pad) for o in self.over)

    def inside(self, P):
        """True for points inside a tunnel."""
        if not self.under.any():
            return np.zeros(len(P), bool)
        d, i = nearest(P[:, [0, 2]], self.route.pos[:, [0, 2]])
        y = P[:, 1] - self.route.pos[i, 1]
        return self.under[i] & (d < self.route.width[i]/2 + 1.2) & (y < ROOF + .1) & (y > -1)

    def glow(self, P):
        n = self.spec["_night"]
        P = np.asarray(P, float)
        out = np.array(n["moon"])*(1 - .45*self.shade(P))[:, None]
        out += np.array([.085, .066, .050])*np.exp(-np.maximum(P[:, 1], 0)/14)[:, None]      # the haze of light that lies over a city
        for heads, color, reach, power in ((self.heads, n["lamp"], self.lamp_reach, 1.5), (self.spill, (.95, .80, .62), 2.6, .50)):
            if not len(heads):
                continue
            for a in range(0, len(P), 20000):
                q = P[a:a + 20000, None] - heads[None]
                d = np.sqrt((q**2).sum(2))
                pool = power/(1 + (d/reach)**2)**1.4*np.clip((reach*4 - d)/(reach*1.5), 0, 1)
                pool *= np.where(q[..., 1] < -11, .15, 1)           # the deck keeps its light off the ground below
                out[a:a + 20000] += np.minimum(pool.sum(1), 1.0)[:, None]*np.array(color)
        out[self.inside(P)] = (.30, .21, .10)
        return np.clip(out, 0, 1)

    # ------------------------------------------------------------ shade
    def shade(self, P, leafy=False):
        P = np.asarray(P, float)
        c = super().shade(P, leafy)
        block = np.zeros(len(P))
        for t in steps(1.5, 100, 2.5, len(P)):
            q = P[:, [0, 2]] + self.sun[[0, 2]]*t[..., None]
            ray = P[:, 1] + .2 + self.sun[1]*t
            i = np.clip(((q[..., 0] - self.fx[0])/FINE + .5).astype(int), 0, len(self.fx) - 1)
            j = np.clip(((q[..., 1] - self.fz[0])/FINE + .5).astype(int), 0, len(self.fz) - 1)
            block = np.maximum(block, np.clip((self.tops[j, i] - ray)/1.5, 0, 1).max(0))
        d, i = nearest(P[:, [0, 2]], self.route.pos[:, [0, 2]])
        below = (d < self.route.width[i]/2 + 1.5) & (self.route.pos[i, 1] - P[:, 1] > DECK - .2)
        block = np.where(below, 1, block)
        return c*(1 - block) if leafy else np.maximum(block, c)

    def tint(self, P, light=(1, 1, 1), dark=(.25, .29, .37), jitter=.04):
        c = super().tint(P, light, dark, jitter)
        if not self.night:
            c[self.inside(P)] = (.42, .31, .18)
        return c

    def open_tint(self, P):
        """Colour of the road where the shadow picture brings the shade."""
        if self.night:
            return self.tint(P)
        c = np.ones((len(P), 3))*(1 + .05*np.sin(P[:, :1]*.37 + P[:, 2:]*.23)*np.sin(P[:, :1]*.11 - P[:, 2:]*.17))
        c[self.inside(P)] = (.42, .31, .18)
        return c

    # ------------------------------------------------------------ trees and parked cars
    def _plant(self):
        r, rng, spec = self.route, self.rng, self.spec
        kinds, share = zip(*spec["mix"].items())
        share = np.array(share, float)/sum(share)
        self.items, trees = [], []
        paints = PAINTS if self.country.paints is None else self.country.paints
        tree = lambda x, y, z: (self.items.append((f"{kinds[rng.choice(len(kinds), p=share)]}_tree{rng.integers(2)}", x, y, z, rng.random()*6.28, rng.uniform(.75, 1.0))), trees.append((x, z)))
        gap = spec.get("tree_gap", 13)
        for side, sign in (("left", -1), ("right", 1)):
            s = 9.0
            while s < r.length - 5:
                k = int(s/STEP)
                back = self.setback[side][k] if self.kind[side][k] in WALK else 0
                for o in [2.9] + list(np.arange(8.6, back - 1.5, 5.6)):
                    if self.kind[side][k] not in WALK or self.room[side][k] <= 4 or rng.random() > self.trees[side][k]:
                        continue
                    row = o > 3
                    p = self._edge[side][k] + r.right[k]*sign*(o + row*rng.uniform(-1.3, 1.3)) + r.forward[k]*row*rng.uniform(-2, 2)
                    if self.covered(p, 3.5) or row and not self.lawn_free(p[[0, 2]][None], 2.5)[0]:
                        continue
                    if o > 14:                          # flat ones at the back, where nobody gets close
                        self.items.append((f"{kinds[rng.choice(len(kinds), p=share)]}_card{rng.integers(2)}", p[0], GROUND, p[2], rng.random()*6.28, rng.uniform(.8, 1.1)))
                        trees.append((p[0], p[2]))
                    else:
                        tree(p[0], GROUND + .1 if row else p[1] + .1, p[2])
                s += min(gap, 9) if back > 6 else gap
        for c, f, n, w, deep, band in self.lots:
            inner = [(u, v) for u in np.arange(-w + 1.6, w - 1, 2.7) for v in (-deep + 3, deep - 3)]
            green = rng.random() < .35
            for u, v in inner:
                p = c + f*u + n*v
                if nearest(p[None], r.pos[~self.under][:, [0, 2]])[0][0] < r.width.max()/2 + 5.5 or self._taken(p):
                    continue
                if green:
                    if rng.random() < .5:
                        tree(p[0], GROUND, p[1])
                elif rng.random() < .6:
                    self.items.append(("car", p[0], GROUND, p[1], math.atan2(n[0], n[1]) + (math.pi if rng.random() < .3 else 0), 1.0, paints[rng.integers(len(paints))]))
        # more cars under the raised road, where there is nothing else to see
        for k in range(0, r.n, 3):
            if r.pos[k, 1] > PIER_FROM + 2 and rng.random() < .45:
                p = r.pos[k] + r.right[k]*rng.choice([-3.2, 3.2])
                self.items.append(("car", p[0], GROUND, p[2], -r.heading[k], 1.0, paints[rng.integers(len(paints))]))
        self.tree_xy = np.array(trees).reshape(-1, 2)

    def _canopy(self):
        if self.country.steps:                      # cars stand along the side streets, past their barriers
            usa_parts.parked(self, self.country.paints)
        super()._canopy()

    def lawn_free(self, P, pad=0.0):
        """Points on the ground with no building, road or side road on them."""
        r = self.route
        j, i = (np.clip(((P[:, a] - g[0])/FINE + .5).astype(int), 0, len(g) - 1) for a, g in ((1, self.fz), (0, self.fx)))
        d, k = nearest(P, r.pos[:, [0, 2]])
        ok = (self.solid[j, i] <= 0) & (d > r.width[k]/2 + 3.4)
        if self.spurs:
            c, rad = spurs.footprint(self, lambda sp: 3.4)
            d, k = nearest(P, c)
            ok &= d > rad[k] + pad
        return ok

    def _taken(self, p):
        return self.tops[min(np.searchsorted(self.fz, p[1]), len(self.fz) - 1), min(np.searchsorted(self.fx, p[0]), len(self.fx) - 1)] > 0

    def far_strips(self):
        return []


def overlap(c, f, n, half, other, gap=.4):
    """Do two rectangles on the ground overlap, or come closer than gap? Axes that separate them settle it."""
    c2, f2, n2, half2 = other
    d = c2 - c
    for ax in (f, n, f2, n2):
        if abs(d @ ax) > half[0]*abs(f @ ax) + half[1]*abs(n @ ax) + half2[0]*abs(f2 @ ax) + half2[1]*abs(n2 @ ax) + gap:
            return False
    return True


# ---------------------------------------------------------------- materials
def expressway(spec, s):
    """Is this part of the road raised or sunk? Then its signs are green, and blue on the streets."""
    return any(labels(spec[k], np.array([float(s)]))[0] not in WALK for k in ("left", "right"))


def city_materials(g, spec, seed, m):
    night, b, land = spec.get("time") == "night", spec.get("buildings", {}), countries.of(spec)
    walls = dict(ribbon=(172, 172, 168), punched=(170, 150, 128), glass=(70, 84, 94), flats=(168, 164, 154), brick=(140, 96, 78), fins=(166, 156, 136),
                 stone=(134, 134, 132), piers=(150, 112, 92), office=(96, 104, 110), slab=(150, 152, 154))
    walls.update(land.walls)
    walls.update(b.get("walls", {}))
    styles = land.styles if "_styles" not in spec else spec["_styles"]       # the grid district says which ones it used
    for k, style in enumerate(styles):
        day, glow, relief, slick = ct.facade(style, seed + 20 + k, walls.get(style), night)
        m["facade_" + style] = g.material("facade_" + style, day, glow=glow, normal=None if night else relief, slick=None if night else slick, rough=1)
    day, glow = stores.fronts(seed + 30, night, land.stores, land.shop_words)
    m["shops"] = g.material("shops", day, glow=glow, rough=.5)
    day, glow = stores.hung(night, land.stores, land.shop_words)
    m["hung"] = g.material("sign_hung", day, glow=glow, rough=.6)
    names = spec.get("signs_names", tuple(q[0] for q in land.billboards))
    for name, im in (("boards", ct.signs(names, land.billboards, land.shop_words["phone"], land.ads)), ("blades", ct.blades(land.blades, land.blade_looks)),
                     ("routes", land.draw_routes([(q[1], q[2], expressway(spec, q[0])) for q in spec.get("route_signs", [])]))):
        m[name] = g.material("sign_" + name, im, glow=ct.washed(im, (1, 1, 1), .8 if name != "routes" else .45) if night else None, rough=.6)
    for name, im in (("kerb", tx.concrete(seed + 33, dict(concrete=(150, 150, 146)))), ("pave", ct.paving(seed + 34)), ("lot", ct.lot(seed + 35)),
                     ("parapet", ct.parapet(seed + 36)), ("tile", ct.tiles(seed + 37)), ("panel", ct.sound_panel(seed + 38)), ("lawn", ct.lawn(seed + 43, spec["palette"].get("grass")))):
        m[name] = g.material(name, im)
    m["marks"] = g.material("overlay_marks", ct.marks(seed + 41, land.marks), alpha="BLEND")
    im = ct.banners(names, land.billboards)
    m["plates"] = g.material("sign_plates", land.draw_plates(), alpha="MASK", cutoff=.5, rough=.5, double=True)
    m["banners"] = g.material("sign_banners", im, glow=ct.washed(im, (1, 1, 1), .25) if night else None, rough=.6)
    if land.steps:
        usa_parts.materials(g, spec, seed, m, names)
    m["grip"] = g.material("overlay_blend_Grip", tx.asphalt(seed, spec["palette"].get("grip", (62, 46, 36))), alpha="BLEND", rough=.92)
    m["mesh"] = g.material("mesh", ct.chain_link(), alpha="MASK", cutoff=.4, double=True)
    m["unit"] = g.material("unit", ct.cooler(seed + 42), rough=.6)
    m["wire"] = g.material("wire", color=(.025, .025, .03, 1))
    m["girder"] = g.material("girder", color=(.035, .11, .10, 1), rough=.6)
    m["red_lamp"] = g.material("sign_red_lamp", color=(.9, .06, .04, 1), rough=.3)
    m["mast"] = g.material("mast", color=(.52, .10, .07, 1))
    m["amber"] = g.material("sign_amber", color=(1, .45, .06, 1), rough=.3)
    im = ct.tunnel(seed + 39)
    m["tunnel"] = g.material("tunnel", im, glow=ct.washed(im, (1, .62, .24), .34), rough=.6)
    m["glow_tunnel"] = g.material("glow_tunnel", color=(1, .66, .26, 1), emissive=(1, .66, .26))
    m["glow_green"] = g.material("glow_green", color=(.10, 1, .55, 1), emissive=(.05, .8, .4))
    return m


def car(plant):
    """A plain parked car. The planting list gives each one its colour."""
    side = np.array([(-2.1, .28), (-2.1, .80), (-1.45, .92), (-.75, 1.40), (.75, 1.42), (1.45, .96), (2.1, .88), (2.1, .28)])
    P = np.array([[x*.84*(1 if y < 1.2 else .84), y, z] for x in (-1, 1) for z, y in side])
    n = len(side)
    T, dark = [], []
    for k in range(n - 1):
        (dark if k in (2, 4) else T).extend([[k, k + 1, k + n], [k + 1, k + n + 1, k + n]])
    for off, turn in ((0, 1), (n, -1)):
        for t in ((0, 1, 7), (1, 6, 7), (1, 2, 6), (2, 5, 6)):
            T.append([v + off for v in t[::turn]])
        for t in ((2, 3, 5), (3, 4, 5)):
            dark.append([v + off for v in t[::turn]])
    for mat, tri, tone in (("car_paint", T, 1.0), ("car_dark", dark, 1.0)):
        tri = np.array(tri)
        Q = P[tri].reshape(-1, 3)                               # flat shaded
        N = np.cross(Q[1::3] - Q[::3], Q[2::3] - Q[::3])
        middle = Q.reshape(-1, 3, 3).mean(1) - [0, .7, 0]
        turn = (N*middle).sum(1) < 0
        q = np.arange(len(Q)).reshape(-1, 3)
        q[turn] = q[turn][:, ::-1]
        N[turn] *= -1
        plant.add(mat, Q, q, np.zeros((len(Q), 2)), np.full((len(Q), 3), tone), np.repeat(unit(N), 3, 0))
    for x in (-.80, .80):
        for z in (-1.3, 1.3):
            a = np.linspace(0, 2*math.pi, 9)[:-1]
            W = np.stack([np.full(8, x*1.03), .31 + .31*np.sin(a), z + .31*np.cos(a)], 1)
            t = np.array([[0, k, k + 1] for k in range(1, 7)])
            plant.add("car_dark", W, t[:, ::-1] if x > 0 else t, np.zeros((8, 2)), np.full((8, 3), .6), np.tile([np.sign(x), 0, 0], (8, 1)))
    return plant


# ---------------------------------------------------------------- meshes
def quad(bag, mat, P, uv, col):
    bag.add(mat, P, [[0, 1, 2], [0, 2, 3]], uv, col)


def house(lv, bag, b):
    """One building: walls in the chosen facade, shops, roof, and the parts that break up its outline."""
    f, n = np.array([b["f"][0], 0, b["f"][1]]), np.array([b["n"][0], 0, b["n"][1]])
    c = np.array([b["c"][0], GROUND, b["c"][1]])
    hw, hd, top, near = b["half"][0], b["half"][1], b["high"], b["band"] < 2
    flip = np.cross(f, up) @ n                         # on one side of the road the axes are mirrored
    def paint(P, out):
        col = lv.tint(P + out*1.6)
        if not lv.night:
            col = col*(.72 + .28*np.clip((P[:, 1:2] - GROUND)/7, 0, 1))
        return col*b["tint"]
    base = 4.0 if b["shop"] else 0.0
    parts = [("box", hw, hd, 0.0, top)]
    if b["shape"] in ("round", "cut"):
        parts = [(b["shape"], hw, hd, 0.0, top)]
    elif b["shape"] == "setback":                              # a tower that steps back twice on its way up
        a, c2 = (base + ct.FLOOR*round((top - base)/ct.FLOOR*t) for t in (.30, .66))
        parts = [("box", hw, hd, 0.0, a), ("box", hw - ct.BAY, hd - ct.BAY*.75, a, c2), ("box", hw - ct.BAY*2, hd - ct.BAY*1.5, c2, top)]
    elif b["shape"] == "step":
        low = base + ct.FLOOR*max(1, round((top - base)/ct.FLOOR*(.18 if b["tower"] else .62)))
        parts = [("box", hw, hd, 0.0, low), ("box", hw - ct.BAY, hd - ct.BAY, low, top)]
    cols, rows = ct.GRID[b["style"]]
    u0 = b["shift"]/cols
    for shape, pw, pd, y0, y1 in parts:
        ring = footprint(shape, pw, pd)
        W = c + f*ring[:, :1] + n*ring[:, 1:]
        if np.cross(W[1] - W[0], up) @ (W[0] + W[1] - W[2] - W[-1]) < 0 if shape != "round" else flip > 0:
            W = W[::-1]
        runs = np.linalg.norm(np.roll(W, -1, 0) - W, axis=1)
        k_u = ct.BAY*max(4, round(runs.sum()/ct.BAY))/runs.sum()/(ct.BAY*cols)     # whole windows all the way round
        levels = [y0] + ([base] if b["shop"] and y0 == 0 else [])
        ny = max(1, int(round((y1 - levels[-1])/(9 if near else 22))))
        levels += list(levels[-1] + (y1 - levels[-1])*np.arange(1, ny + 1)/ny)
        y = np.array(levels)
        # A wall against the next house is not built. Upper parts that step back stand over their own roof, so they are all built
        hidden = np.array([lv.hidden(W[q], W[(q + 1) % len(W)]) if pw == hw and pd == hd else 0.0 for q in range(len(W))])
        for q in range(len(W)):
            A, B = W[q], W[(q + 1) % len(W)]
            out = unit(np.cross(B - A, up))
            if hidden[q] >= y1:
                u0 += runs[q]*k_u
                continue
            nx = max(1, int(round(runs[q]/(8 if near else 16))))
            t = np.linspace(0, 1, nx + 1)
            P = A + (B - A)*t[None, :, None] + up*y[:, None, None]
            C = paint(P.reshape(-1, 3), out).reshape(P.shape)
            u = u0 + t*runs[q]*k_u
            v = -(y - base)/(ct.FLOOR*rows)
            shop = b["shop"] and y0 == 0
            G = slice(max(1 if shop else 0, int(np.searchsorted(y, hidden[q], "right")) - 1), None)
            bag.add("facade_" + b["style"], P[G], strip(P[G]), np.stack(np.broadcast_arrays(u[None], v[G, None]), -1), C[G])
            u0 += runs[q]*k_u
        if b["shop"] and y0 == 0:
            storefronts(bag, b, W, f, n, paint, shape == "box" and lv.country.canopy, lv.country.stores, hidden > base)
        R = W + up*y1
        shade = lv.tint(R + up*.5 - unit(R - R.mean(0))*1.5).mean(0)
        T = np.array([[0, q, q + 1] for q in range(1, len(R) - 1)])
        if np.cross(R[1] - R[0], R[2] - R[0])[1] < 0:
            T = T[:, ::-1]
        bag.add("lot", R, T, R[:, [0, 2]]/24, np.repeat([shade*.9], len(R), 0))
        if b["band"] <= 2:                                                 # the wall around the roof
            for q in range(len(R)):
                A, B = R[q], R[(q + 1) % len(R)]
                x = (B - A)/2
                box(bag, "parapet", (A + B)/2 + up*.35, x, up*.55, unit(np.cross(x, up))*.15, shade*b["tint"])
    roof = c + up*top
    if b["band"] > 2:
        return
    hw, hd = parts[-1][1:3]
    edge = shade*b["tint"]
    k = b["pick"]
    cw, cd = f*flip*-1, n                                      # a right-handed set for the boxes
    at = roof + f*hw*(.1 + .4*(k[0] % 2)) + n*hd*.2
    box(bag, "parapet", at + up*1.9, cw*hw*.32, up*1.9, cd*hd*.38, edge*.95)                       # stairs and lift
    if k[1] % 3 and not lv.country.steps:
        box(bag, "kerb", roof - f*hw*.55 + n*hd*.3 + up*1.5, cw*1.3, up*1.2, cd*1.3, edge*1.05)     # water tank
    clutter(bag, roof, cw, cd, hw, hd, k, edge, b["tower"])
    if near and parts[0][0] == "box":
        hw, hd = parts[0][1:3]
        b = {**b, "floors": int((parts[0][4] - base)/ct.FLOOR)}
        top = parts[0][4] - base
        face = c - n*hd
        if b["style"] in fronts.BALCONIES:                     # the slabs stand out, so the balconies have depth from the side
            for s in range(0 if b["shop"] else 1, b["floors"] + 1):
                y = base + s*ct.FLOOR
                box(bag, "parapet", face + up*(y - .05) - n*.28, cw*(hw + .02), up*.10, cd*.30, paint((face + up*y - n*1.2)[None], -n)[0])
            for s in range(b["floors"]) if b["band"] == 0 else ():
                for t in np.arange(-hw, hw + .1, ct.BAY*2):
                    at = face + f*min(max(t, -hw + .05), hw - .05) + up*(base + (s + .5)*ct.FLOOR) - n*.26
                    box(bag, "parapet", at, cw*.04, up*ct.FLOOR*.5, cd*.28, paint((at - n)[None], -n)[0])
        elif b["style"] == "flats":
            for s in range(1, b["floors"]):
                y = (4.0 if b["shop"] else 0) + s*ct.FLOOR
                col = paint((face + up*y - n*1.2)[None], -n)[0]
                box(bag, "parapet", face + up*(y + .42) - n*.62, cw*hw*.97, up*.52, cd*.60, col)
        elif b["style"] == "fins":
            for t in np.arange(-hw + .2, hw, ct.BAY*2):
                col = paint((face + f*t + up*top*.5 - n)[None], -n)[0]
                box(bag, "parapet", face + f*t + up*(top + (4.0 if b["shop"] else 0))/2 - n*.22, cw*.16, up*(top - (4.0 if b["shop"] else 0))/2, cd*.24, col)
        elif b["style"] in ("ribbon", "punched", "stone", "office"):
            for s in range(0, b["floors"] + 1, 1 if b["style"] == "ribbon" else 2):
                y = base + s*ct.FLOOR
                box(bag, "parapet", face + up*(y + .06) - n*.13, cw*(hw + .12), up*.14, cd*.16, paint((face + up*y - n*1.2)[None], -n)[0])
        if b["shop"] and lv.country.canopy:
            col = paint((face + up*3 - n*2)[None], -n)[0]
            box(bag, "parapet", face + up*3.98 - n*.55, cw*hw, up*.10, cd*.58, col)
    if lv.country.steps:
        usa_parts.dress_house(lv, bag, b, c, f, n, (cw, cd), parts, base, roof, paint, edge)
    if b["board"]:
        board(lv, bag, b, roof, f, n, k)
    if b["street"] and k[3] % 3 < lv.country.blade_share and (b["shop"] or not lv.country.steps):
        for t in range(1 + int(k[1]) % 2):                          # one at either end of the front, or one alone
            i = (int(k[3]) + t*5) % len(lv.country.blades)
            tall = min(2.0 + .35*(int(k[0] + t) % 4), (top - .4)/2)
            u, v, wide = i % ct.BLADES_ACROSS/ct.BLADES_ACROSS, i//ct.BLADES_ACROSS/ct.BLADES_DOWN, tall/4
            at = c - n*(hd + .30 + wide) + f*hw*(.86 if (k[2] + t) % 2 else -.86) + up*((6.0 if b["shop"] else 4.9) + tall)
            lit = paint(at[None], -n)[0]/b["tint"]
            box(bag, "post", at, n*wide*flip, up*tall, f*.09, lit*.5)
            for y in (-.7, .7):
                box(bag, "post", at + up*tall*y + n*(wide + .15), n*.16*flip, up*.04, f*.04, lit*.5)
            for s in (-1, 1):
                x = n*wide*s*flip*-1
                P = np.array([at - x - up*tall, at + x - up*tall, at + x + up*tall, at - x + up*tall]) + unit(np.cross(x, up))*.11
                quad(bag, "blades", P, [[u, v + 1/ct.BLADES_DOWN], [u + 1/ct.BLADES_ACROSS, v + 1/ct.BLADES_DOWN], [u + 1/ct.BLADES_ACROSS, v], [u, v]], np.repeat([lit], 4, 0))


def storefronts(bag, b, W, f, n, paint, canopy, items, hidden):
    """The ground floor: whole stores side by side on every wall, and on the walls toward the road the signs they hang out.

    W holds the corners in order. Walls that bend only a little count as one, so a store can follow a curved front."""
    step_ = np.roll(W, -1, 0) - W
    runs = np.linalg.norm(step_, axis=1)
    way = step_/runs[:, None]
    first = [q for q in range(len(W)) if way[q] @ way[q - 1] < .85]
    order = []
    for g, q in enumerate(first):
        stop = first[g + 1] if g + 1 < len(first) else first[0] + len(W)
        order.append([k % len(W) for k in range(q, stop)])
    order.sort(key=lambda wall: np.cross(way[wall[len(wall)//2]], up) @ n)          # the wall toward the road comes first
    store = b["store"]
    for g, wall in enumerate(order):
        ends = np.concatenate([[0], np.cumsum(runs[wall])])
        bays = max(1, round(ends[-1]/ct.BAY))
        if hidden[wall].all():
            store += bays
            continue
        cut = np.unique(np.round(np.concatenate([ends, np.linspace(0, ends[-1], bays + 1)]), 6))
        at = lambda s: (lambda k: (W[wall[k]] + way[wall[k]]*(s - ends[k]), np.cross(way[wall[k]], up)))(min(max(int(np.searchsorted(ends, s, "right")) - 1, 0), len(wall) - 1))
        for s0, s1 in zip(cut[:-1], cut[1:]):
            if s1 - s0 < .01:
                continue
            bay = int((s0 + s1)/2/ends[-1]*bays)
            k = (store + bay) % len(items)
            (A, _), out = at(s0), at((s0 + s1)/2)[1]
            B = A + way[wall[min(int(np.searchsorted(ends, s0 + 1e-6, "right")) - 1, len(wall) - 1)]]*(s1 - s0)
            u0, u1 = ((k % stores.ACROSS + np.clip(s/ends[-1]*bays - bay, .002, .998))/stores.ACROSS for s in (s0, s1))
            v0, v1 = (k//stores.ACROSS + .002)/stores.DOWN, (k//stores.ACROSS + .998)/stores.DOWN
            P = np.array([A, B, B + up*4, A + up*4])
            quad(bag, "shops", P, [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], paint(P, out))
        signed = b["band"] == 0 and g < (1 if canopy else 3) and np.cross(way[wall[len(wall)//2]], up) @ n < -.3
        for bay in range(bays):
            k, (p, out) = (store + bay) % len(items), at(ends[-1]*(bay + .5)/bays)
            x, wide, col = -np.cross(out, up), ends[-1]/bays, paint((p + up*3 + out)[None], out)[0]/b["tint"]
            if signed:
                hang(bag, items[k], k, p, x, out, wide, canopy, col, -f if b["street"] else None)
            elif items[k].shape != "flat":          # round the corner the same board lies flat on the wall
                half, mid = x*(wide/2 - .10), p + up*3.36 + out*.03
                quad(bag, "hung", np.array([mid - half - up*.5, mid + half - up*.5, mid + half + up*.5, mid - half + up*.5]), art(k, stores.BOARD), np.repeat([col], 4, 0))
        store += bays


def art(k, box):
    """Where one piece of a store's art lies in the picture: the corners from the lower left, against the clock."""
    c, r, (x0, y0, x1, y1) = k % stores.ACROSS, k//stores.ACROSS, box
    u = [(c*stores.CELL_W + t)/(stores.ACROSS*stores.CELL_W) for t in (x0 + 1.5, x1 - 1.5)]
    v = [(r*stores.ART_H + t)/(stores.DOWN*stores.ART_H) for t in (y0 + 1.5, y1 - 1.5)]
    return [[u[0], v[1]], [u[1], v[1]], [u[1], v[0]], [u[0], v[0]]]


def hang(bag, s, k, p, x, out, wide, canopy, col, traffic):
    """One store's signs. p is the foot of its wall, x points to the reader's right and out toward the road.

    traffic points at the cars that come along the street, and is None where there is no pavement to stand a board on."""
    def plate(at, x, y, piece, thick):
        """A box with a piece of the art on its front."""
        face = unit(np.cross(x, y))
        quad(bag, "hung", np.array([at - x - y, at + x - y, at + x + y, at - x + y]) + face*(thick + .01), art(k, piece), np.repeat([col], 4, 0))
        box(bag, "post", at, x, y, face*thick, col*.5)
    half = x*(wide/2 - .12)
    if s.shape == "box":
        plate(p + up*3.26 + out*.16, half, up*.54, stores.BOARD, .14)
    elif s.shape == "tall":                                 # stands on the canopy, where there is one
        plate(p + up*(4.74 if canopy else 3.45) + out*(1.02 if canopy else .18), half, up*.64, stores.BOARD, .09)
    elif s.shape == "awning":
        P = np.array([p - half + up*2.62 + out*1.05, p + half + up*2.62 + out*1.05, p + half + up*3.72 + out*.05, p - half + up*3.72 + out*.05])
        quad(bag, "hung", P, art(k, stores.BOARD), np.repeat([col], 4, 0))
        quad(bag, "post", P[::-1] - up*.02, np.zeros((4, 2)), np.repeat([col*.7], 4, 0))
        for e, turn in ((0, 1), (1, -1)):                    # the sides of the cloth
            T = [P[e], P[3 - e], P[3 - e]*[1, 0, 1] + up*2.62]
            bag.add("post", T, [[0, 1, 2], [0, 2, 1]], np.zeros((3, 2)), np.repeat([col*.8], 3, 0))
    words = s.extra.split()
    side = 1 if k % 2 else -1
    if "disc" in words:                                     # sticks out over the pavement, read from both ways
        at, a = p + x*side*(wide/2 - .2) + out*(1.55 if canopy else .75) + up*(4.5 if canopy else 3.9), np.linspace(0, 2*math.pi, 17)[:-1]
        rim = np.array([np.cos(a), np.sin(a)]).T
        q = art(k, stores.DISC)
        for turn in (-1, 1):
            P = at + x*turn*.05 + (out*-turn)*rim[:, :1]*.46 + up*rim[:, 1:]*.46
            U = np.stack([q[0][0] + (q[1][0] - q[0][0])*(.5 + .46*rim[:, 0]), q[2][1] + (q[0][1] - q[2][1])*(.5 - .46*rim[:, 1])], 1)
            bag.add("hung", P, [[0, t, t + 1] for t in range(1, 15)], U, np.repeat([col], 16, 0))
        box(bag, "post", at - out*.60, x*.03, up*.03, out*.16, col*.5)
    if "stand" in words and traffic is not None:
        at = p - x*side*(wide/2 - .6) + out*1.45 + up*(.50 - GROUND + .03)
        turned = unit(out*.6 + traffic*.8)
        across = np.cross(up, turned)
        plate(at, across*.32, up*.46, stores.STAND, .05)
    if "lantern" in words:
        for t in (-1, 1) if s.shape == "flat" else (side,):
            at, a = p + x*t*(wide/2 - .32) + out*.62 + up*2.35, np.linspace(0, 2*math.pi, 11)
            q = art(k, stores.LANTERN)
            for (y0, r0, v0), (y1, r1, v1) in zip(((-.38, .13, 1), (-.26, .23, .85), (.26, .23, .15)), ((-.26, .23, .85), (.26, .23, .15), (.38, .13, 0))):
                ring = -x*np.cos(a)[:, None] + out*np.sin(a)[:, None]
                P = np.stack([at + ring*r0 + up*y0, at + ring*r1 + up*y1])
                U = np.stack(np.broadcast_arrays(q[0][0] + (q[1][0] - q[0][0])*a[None]/2/math.pi, q[2][1] + (q[0][1] - q[2][1])*np.array([v0, v1])[:, None]), -1)
                bag.add("hung", P, strip(P), U, np.repeat([col], 22, 0))


def footprint(shape, hw, hd):
    """Corners of a building in order, seen from above: along the road, then away from it."""
    if shape == "cut":
        e = min(hw, hd)*.42
        return np.array([(hw - e, -hd), (hw, -hd + e), (hw, hd), (-hw, hd), (-hw, -hd + e), (-hw + e, -hd)])
    if shape == "round":                                        # the side toward the road bulges out
        a = np.linspace(-1, 1, 11)
        bow = min(hd*.7, hw*.5)
        return np.array([(x*hw, -hd + bow*x*x) for x in a] + [(hw, hd), (-hw, hd)])
    return np.array([(hw, -hd), (hw, hd), (-hw, hd), (-hw, -hd)])


def clutter(bag, roof, x, z, hw, hd, k, col, tower):
    """Cooling units, pipes, railings and masts. Rooftops are at eye level from a raised road."""
    rng = np.random.default_rng(int(k[0])*1000 + int(k[1]))
    for row in range(1 + int(k[2]) % 2):
        for t in range(int(rng.integers(2, 6))):
            p = roof + x*(-hw*.8 + t*2.3) - z*hd*(.62 - row*.42)
            if -hw*.8 + t*2.3 > hw*.85:
                break
            box(bag, "unit", p + up*.95, x*.85, up*.75, z*.5, col*1.0)
    y, run = .55, hw*.7
    box(bag, "post", roof + up*y + z*hd*.72, x*run, up*.10, z*.10, col*.8)
    box(bag, "post", roof + up*y + z*hd*.72 - z*.4, x*run, up*.07, z*.07, col*.6)
    if k[3] % 2:                                               # a railing along the front
        for y in (1.25, 1.65):
            box(bag, "post", roof - z*(hd - .1) + up*y, x*hw, up*.03, z*.03, col*.7)
        for t in np.linspace(-1, 1, max(3, int(hw/1.2))):
            box(bag, "post", roof - z*(hd - .1) + x*hw*t + up*1.25, x*.03, up*.42, z*.03, col*.7)
    if tower or k[1] % 4 == 0:
        m = roof + x*hw*.25 + z*hd*.1
        h = 9.0 if tower else 4.5
        box(bag, "mast", m + up*(3.8 + h/2), x*.09, up*h/2, z*.09, col)
        for t in (.35, .6, .85):
            box(bag, "mast", m + up*(3.8 + h*t), x*.7*(1.2 - t), up*.04, z*.04, col)


def board(lv, bag, b, roof, f, n, k):
    """A billboard on the roof, turned a little toward the cars that come along the road."""
    look = unit(-n*.80 - f*.60)
    x = np.cross(up, look)
    w = min(b["half"])*.95
    at = roof - n*b["half"][1]*.15 + up*(1.6 + w*.5)
    col = lv.tint((at + look)[None])[0]
    u, v = int(k[2] % 4)/4, int(k[3] % 4)/4
    P = np.array([at - x*w - up*w*.5, at + x*w - up*w*.5, at + x*w + up*w*.5, at - x*w + up*w*.5])
    quad(bag, "boards", P + look*.22, [[u, v + .25], [u + .25, v + .25], [u + .25, v], [u, v]], np.repeat([col], 4, 0))
    box(bag, "post", at, x*w, up*w*.5, look*.18, col*.5)
    for t in (-.7, 0, .7):
        box(bag, "post", at + x*w*t - up*(w*.5 + .8) - look*.3, x*.09, up*1.1, look*.09, col*.6)


def poles(lv, a, b, bag):
    """Power poles along one side of every street, with their wires sagging from one to the next."""
    if not lv.country.wires:
        return
    r, side, sign = lv.route, "right", 1
    spots = [s for s in np.arange(14.0, r.length - 6, 34) if lv.kind[side][int(s/STEP)] in WALK and not lv.covered(r.pos[int(s/STEP)], 2)]
    foot = {s: lv._edge[side][int(s/STEP)] + r.right[int(s/STEP)]*sign*1.05 + up*.15 for s in spots}
    for s in spots:
        if not a <= s < b:
            continue
        k = int(s/STEP)
        p, x, f = foot[s], r.right[k], r.forward[k]
        col = lv.tint(p[None] + up*3)[0]
        box(bag, "post", p + up*4.9, x*.13, up*4.9, -f*.13, col*.85)
        for y in (9.3, 8.5):
            box(bag, "post", p + up*y, x*.95, up*.05, -f*.05, col*.6)
        box(bag, "unit", p + up*7.2 + x*.42, x*.28, up*.45, -f*.28, col*.9)
        for o in (-.8, .8, -.35):
            box(bag, "post", p + up*9.45 + x*o, x*.04, up*.10, -f*.04, col)
        if s + 34 not in foot or any(lv.covered(foot[s]*(1 - t) + foot[s + 34]*t, 1) for t in np.linspace(0, 1, 9)):
            continue
        q = foot[s + 34]
        for o, y, thick in ((-.85, 9.55, .018), (.85, 9.55, .018), (-.35, 9.55, .018), (.5, 8.55, .018), (.1, 6.6, .04), (.1, 6.3, .03)):
            t = np.linspace(0, 1, 7)
            x2 = r.right[min(int((s + 34)/STEP), r.n - 1)]
            line = (p + x*o)*(1 - t)[:, None] + (q + x2*o)*t[:, None] + up*(y - .55*4*t*(1 - t))[:, None]
            for w in (up*thick, x*thick):
                P = np.stack([line - w, line + w], 1)
                T = strip(P)
                bag.add("wire", P, np.concatenate([T, T[:, ::-1]]), np.zeros((14, 2)), np.ones((14, 3)))


def painted(lv, over, name, near, far, across, alpha=.9):
    """One piece of road paint, read by a driver who comes from `near` and goes to `far`. across points to their right."""
    k, n = lv.country.marks.index(name), len(lv.country.marks)
    P = np.array([near - across, near + across, far - across, far + across])
    over.add("marks", P, [[0, 1, 2], [1, 3, 2]], [[(k + .03)/n, .99], [(k + .97)/n, .99], [(k + .03)/n, .01], [(k + .97)/n, .01]],
             np.hstack([lv.open_tint(P), np.full((4, 1), alpha)]))


def marks(lv, a, b, over):
    """What is painted or cut into the road besides its lines. On a street with two directions each lane has its words and
    arrows turned toward its own drivers."""
    r, land, words = lv.route, lv.country, lv.country.words
    def put(name, s, u, wide, long, alpha=.9, back=False):
        k = min(int(s/STEP), r.n - 2)
        lift = up*(.022 + .05*max(0, 1 - 2*abs(u)/r.width[k]))                  # the road is domed
        p, q, x = r.at(float(s), u) + lift, r.at(float(s + long), u) + lift, r.right[k]*wide/2
        painted(lv, over, name, *((q, p, -x) if back else (p, q, x)), alpha)
    def lanes(s):
        """(offset, oncoming) of each lane."""
        k = min(int(s/STEP), r.n - 1)
        return [(r.width[k]*((q + .5)/lv.lanes[k] - .5), bool(lv.two_way[k]) and (q >= lv.lanes[k]/2) == (land.near < 0)) for q in range(lv.lanes[k])]
    taken = []
    for c in lv.corners:
        s = c["start"] - 62
        while any(abs(s + 2 - q) < half + 14 for q, half in lv.junctions):       # not on a crosswalk, but before it
            s -= 4
        if c["radius"] < 90 and s > 30:
            taken.append(s)
            for u, back in lanes(s) if a <= s < b else ():
                if not back:
                    word, wide, long = words["slow" if c["radius"] >= 50 else "sharp"]
                    put(word, s, u, wide, long)
    for s in lv.spec.get("crossings", []):                  # a diamond warns of a zebra crossing ahead
        taken += [s - 32, s - 3, s + 27]
        for u, back in lanes(s):
            at = s + 27 if back else s - 32
            if a <= at < b:
                if "cross" in words:
                    put(words["cross"][0], at, u, *words["cross"][1:], back=back)
    for s, half in lv.junctions:
        taken += [s - half - 12, s, s + half + 12]
    off, arrow = (0, "left") if land.near < 0 else (-1, "right")             # the lane and the arrow of the way off
    for q in lv.spec.get("route_signs", []):
        for k in (1, 2):
            s = q[0] - 26.0*k
            taken.append(s)
            if a <= s < b:
                row = [u for u, back in lanes(s) if not back]
                for u in row:
                    put(arrow if u == row[off] and len(row) > 1 else "ahead", s, u, 1.5, 5)
    for n, s in enumerate(np.arange(40.0, r.length - 40, 46)):            # arrows on a road of many lanes, and the limit everywhere
        k = int(s/STEP)
        if a <= s < b and not lv.under[k] and min([abs(s - q) for q in taken] + [99]) > 14 and not lv.near_mouth(s):
            row = lanes(s)
            for u, back in row:
                if n % 3 == 2 and "limit" in words:
                    put(words["limit"][0], s, u, *words["limit"][1:], back=back)
                elif len(row) > 2:
                    turns = u == row[off][0] and n % 3
                    put(arrow if turns else "ahead", s, u, 1.5, 5)
                    if turns and "ONLY" in land.marks:
                        put("ONLY", s + 9, u, 2.4, 4.2)
    rng = np.random.default_rng(lv.seed + 77)
    for s in np.arange(10.0, r.length - 10, 21):
        u, jump = rng.uniform(-.8, .8), rng.uniform(0, 12)
        if a <= s + jump < b and lv.kind["right"][int((s + jump)/STEP)] in WALK:
            put("cover", s + jump, u*r.width[int(s/STEP)]/2, .85, .85, .95)
    grip(lv, a, b, over)
    for s in np.arange(math.ceil(a/32)*32, b, 32):
        k = int(s/STEP)
        if k < r.n - 2 and r.pos[k, 1] > PIER_FROM:
            half = r.width[k]/2
            for o, w, tone in ((0, .16, .05), (-.19, .035, .8), (.19, .035, .8)):
                P = np.array([[r.at(float(s) + o + d, x*half) + up*(.022 + .05*(1 - abs(x))) for x in (-1, 0, 1)] for d in (-w, w)])
                over.add("paint", P, strip(P), [[0, 0], [2, 0], [4, 0], [0, .1], [2, .1], [4, .1]], np.hstack([lv.open_tint(P.reshape(-1, 3))*tone, np.full((6, 1), 1)]))


def plate(lv, bag, name, foot, toward, high=2.3, size=.36):
    """A traffic sign on its post. toward points at the drivers who should read it."""
    k, n = lv.country.plates.index(name), len(lv.country.plates)
    toward = unit(toward*[1, 0, 1])
    x, col = np.cross(up, toward), np.maximum(lv.tint(foot[None] + up)[0], .25)
    box(bag, "post", foot + up*(high + size)/2, x*.03, up*(high + size)/2, toward*.03, col*.9)
    c = foot + up*high + toward*.05
    quad(bag, "plates", np.array([c - x*size - up*size, c + x*size - up*size, c + x*size + up*size, c - x*size + up*size]),
         [[k/n, 1], [(k + 1)/n, 1], [(k + 1)/n, 0], [k/n, 0]], np.repeat([col], 4, 0))


def signs(lv, a, b, bag):
    """Speed limits and bend warnings on the side where the country's drivers look for them: their own."""
    r, near, sgn = lv.route, lv.country.keeps, lv.country.near
    spots = [("limit", s) for s in np.arange(30.0, r.length - 30, 180)] + [("bend", c["start"] - 50) for c in lv.corners if c["radius"] < 90 and c["start"] > 70]
    for name, s in spots:
        k = int(s/STEP)
        if a <= s < b and lv.kind[near][k] in WALK and not lv.covered(r.pos[k], 4):
            plate(lv, bag, name, lv._edge[near][k] + r.right[k]*sgn*1.25 + up*.15, -r.forward[k], 2.5 if name == "limit" else 2.4, .34 if name == "limit" else .46)


def grip(lv, a, b, over):
    """Brown anti-skid surface through the slow corners, after a row of bars where the cars brake."""
    r = lv.route
    under = lv.spec.get("grip", 0)
    for c in lv.corners:
        if c["radius"] >= under:
            continue
        s = c["start"] - 22
        spans = [(s - 6.0*k, s - 6.0*k + 1.4 + .4*(3 - k)) for k in range(3, 0, -1)] + [(s, c["end"] + 4)]
        for s0, s1 in spans:
            s0, s1 = max(s0, a, 4), min(s1, b, r.length - 4)
            if s1 - s0 < .3 or lv.under[int((s0 + s1)/2/STEP)]:
                continue
            q = np.linspace(s0, s1, max(2, int((s1 - s0)/STEP) + 1))
            half = np.interp(q, r.s, r.width)/2
            P = np.stack([r.at(q, u*(half - .42)) for u in np.linspace(-1, 1, 5)], 1) + up*(.011 + .05*(1 - np.abs(np.linspace(-1, 1, 5))))[None, :, None]
            U = np.stack([np.linspace(-1, 1, 5)[None]*half[:, None]/3, np.repeat(q[:, None]/3, 5, 1)], -1)
            over.add("grip", P, strip(P), U, np.hstack([lv.open_tint(P.reshape(-1, 3)), np.full((P.size//3, 1), .88)]))


def park(lv, a, b, side, sign, bag):
    """Where the buildings stand back: grass from the pavement to a second pavement along their feet."""
    r, i = lv.route, lv.rows(a, b)
    for k in range(len(i) - 1):
        back = min(lv.setback[side][i[k:k + 2]])
        if back < 2 or not all(q in WALK or q == "mouth" for q in lv.kind[side][i[k:k + 2]]):
            continue
        off = np.append(np.linspace(5.45, back, max(2, int(back/3))), back + 5.6)
        P = lv._edge[side][i[k:k + 2], None] + r.right[i[k:k + 2], None]*sign*off[None, :, None]
        P[..., 1] = np.where(off < 6, .14, GROUND + .05)
        keep = lv.lawn_free(P.reshape(-1, 3)[:, [0, 2]]).reshape(2, -1)
        col = lv.tint(P.reshape(-1, 3) + up*.1).reshape(P.shape)
        for j in range(len(off) - 1):
            if keep[:, j:j + 2].sum() < 3:
                continue
            Q, name = P[:, j:j + 2].reshape(-1, 3), "pave" if j == len(off) - 2 else "lawn"
            bag.add(name, Q, strip(P[:, j:j + 2], sign), Q[:, [0, 2]]/TILE[name], col[:, j:j + 2])


def event(lv, i, side, sign, bag):
    """A catch fence on top of the concrete blocks, its head bent over the road, and banners on the blocks."""
    r, on = lv.route, lv.kind[side][i] == "event"
    for k in np.flatnonzero(on[:-1] & on[1:]):
        seg = i[k:k + 2]
        x, base = r.right[seg]*sign, lv._edge[side][seg]
        e = base + x*.66 + up*.85
        lean = e + up*2.35
        tip = lean + up*.55 - x*.60
        P, col = np.stack([e, lean, tip], 1), lv.tint(e)
        bag.add("mesh", P, strip(P), np.stack([np.repeat(r.s[seg][:, None]/1.6, 3, 1), np.tile([0, -2.35/1.6, -3.15/1.6], (2, 1))], -1), np.repeat(col, 3, 0))
        box(bag, "post", e[0] + up*1.17, r.right[seg[0]]*.045, up*1.17, r.forward[seg[0]]*-.045, col[0]*.7)
        m, a = (lean[0] + tip[0])/2, (tip[0] - lean[0])/2
        box(bag, "post", m, r.forward[seg[0]]*.045, a, unit(np.cross(r.forward[seg[0]], a))*.045, col[0]*.7)
        for y in (.05, 2.35):
            box(bag, "post", e.mean(0) + up*y, r.right[seg[0]]*.025, up*.025, -(e[1] - e[0])/2, col[0]*.7)
        run = int(r.s[seg[0]]/20 + (7 if side == "left" else 0))       # the same name on five blocks in a row, and every third run bare
        if run % 3 == 2:
            continue
        cell = run*5 % 16
        near = base + x*(.41 - .02) + up*.10
        Q = np.array([near[1], near[0], near[0] + x[0]*.10 + up*.68, near[1] + x[1]*.10 + up*.68])
        Q = Q if sign > 0 else Q[[1, 0, 3, 2]]
        u, v = cell % 2/2, cell//2/8
        quad(bag, "banners", Q, [[u + .002, v + .124], [u + .498, v + .124], [u + .498, v + .001], [u + .002, v + .001]], np.repeat(col[:1], 4, 0))


def dress(lv, a, b, bag, roof, over):
    """Everything a city adds to one stretch of road."""
    r, spec = lv.route, lv.spec
    i = lv.rows(a, b)
    half = r.width[i]/2
    for q in lv.houses:
        if a <= q["at"] < b:
            house(lv, bag, q)
    # raised road: the underside and its piers
    high = r.pos[i, 1] >= PIER_FROM - .6
    edge = {s: np.array([lv.side_point(s, np.array([k]), 6)[0] for k in i]) for s in ("left", "right")}
    for k in np.flatnonzero(high[:-1] & high[1:]):
        P = np.stack([edge["right"][k:k + 2], edge["left"][k:k + 2]], 1)
        bag.add("parapet", P, strip(P), np.stack([np.tile([0, 2.5], (2, 1)), np.repeat(r.s[i[k:k + 2]][:, None]/4, 2, 1)], -1), np.full((4, 3), .30 if lv.night else .42))
    for s in np.arange(math.ceil(a/32)*32, b, 32):
        k = int(s/STEP)
        if k < r.n and r.pos[k, 1] > PIER_FROM:
            p, x, f = r.pos[k], r.right[k], r.forward[k]
            y = p[1] - DECK
            col = lv.tint((p - up*3)[None])[0]
            box(bag, "parapet", np.array([p[0], y - .55, p[2]]), x*(r.width[k]/2 + .5), up*.6, -f*.9, col)
            box(bag, "parapet", np.array([p[0], (y - 1.1 + GROUND)/2, p[2]]), x*1.25, up*((y - 1.1 - GROUND)/2), -f*.8, col)
    # twin rails on the open stretches
    for side, sign in (("left", -1), ("right", 1)):
        on = lv.kind[side][i] == "railing"
        for k in np.flatnonzero(on[:-1] & on[1:]):
            e = lv._edge[side][i[k:k + 2]] + r.right[i[k:k + 2]]*sign*.72
            col = lv.tint(e)
            for y in (.66, 1.02):
                for o, w in ((-.07, .07), (.07, -.07)):
                    P = np.stack([e + r.right[i[k:k + 2]]*sign*o + up*(y - .09), e + r.right[i[k:k + 2]]*sign*o + up*(y + .09)], 1)
                    bag.add("rail", P, strip(P, sign if o < 0 else -sign), np.stack([np.repeat(r.s[i[k:k + 2]][:, None]/4, 2, 1), np.tile([1., 0.], (2, 1))], -1), np.repeat(col, 2, 0))
                P = np.stack([e - r.right[i[k:k + 2]]*sign*.07 + up*(y + .09), e + r.right[i[k:k + 2]]*sign*.07 + up*(y + .09)], 1)
                bag.add("rail", P, strip(P, sign), np.full((4, 2), .3), np.repeat(col, 2, 0))
            box(bag, "post", e[0] + up*.62, r.right[i[k]]*.06, up*.44, r.forward[i[k]]*-.06, col[0]*.9)
        # a low pipe fence keeps cars off the pavement
        on = lv.kind[side][i] == "street"
        for k in np.flatnonzero(on[:-1] & on[1:]) if lv.country.fence else ():
            if any(abs(r.s[i[k]] - s) < 7 for s in spec.get("crossings", [])):
                continue
            e = lv._edge[side][i[k:k + 2]] + r.right[i[k:k + 2]]*sign*.42 + up*.15
            d, col = (e[1] - e[0])/2, lv.tint(e)[0]
            for y in (.45, .78):
                box(bag, "post", e.mean(0) + up*y, r.right[i[k]]*.025, up*.025, -d, col*1.1)
            box(bag, "post", e[0] + up*.40, r.right[i[k]]*.03, up*.42, r.forward[i[k]]*-.03, col*1.1)
        event(lv, i, side, sign, bag)
        park(lv, a, b, side, sign, bag)
        # chain link on top of the wall
        on = lv.kind[side][i] == "fence"
        for k in np.flatnonzero(on[:-1] & on[1:]):
            e = lv._edge[side][i[k:k + 2]] + r.right[i[k:k + 2]]*sign*.78 + up
            lean = e + up*2.3
            tip = lean + up*.5 - r.right[i[k:k + 2]]*sign*.35
            P, col = np.stack([e, lean, tip], 1), lv.tint(e)
            bag.add("mesh", P, strip(P), np.stack([np.repeat(r.s[i[k:k + 2]][:, None]/1.6, 3, 1), np.tile([0, -2.3/1.6, -2.9/1.6], (2, 1))], -1), np.repeat(col, 3, 0))
            box(bag, "post", e[0] + up*1.15, r.right[i[k]]*.035, up*1.15, r.forward[i[k]]*-.035, col[0]*.8)
            d = (e[1] - e[0])/2
            box(bag, "post", lean.mean(0), r.right[i[k]]*.025, up*.025, -d, col[0]*.8)
        # the other carriageway: its lines, and a rail on the wall between
        on = lv.kind[side][i] == "twin"
        for k in np.flatnonzero(on[:-1] & on[1:]):
            seg = i[k:k + 2]
            e, x = lv._edge[side][seg], r.right[seg]*sign
            col = lv.tint(e + x*5 + up*.1)
            for off in (1.35, 5.2, TWIN - .8):
                if off == 5.2 and int(round(r.s[seg[0]]/ROW)) % 3:
                    continue
                P = np.stack([e + x*(off - .07), e + x*(off + .07)], 1) + up*.035
                over.add("paint", P, strip(P, sign), [[0, r.s[seg[0]]/2], [.14, r.s[seg[0]]/2], [0, r.s[seg[1]]/2], [.14, r.s[seg[1]]/2]], np.hstack([np.repeat(col, 2, 0), np.full((4, 1), .9)]))
            d = (e[1] - e[0])/2
            box(bag, "post", e.mean(0) + x[0]*.71 + up*1.18, r.right[seg[0]]*.05, up*.05, -d, col[0]*1.1)
            box(bag, "post", e[0] + x[0]*.71 + up*1.0, r.right[seg[0]]*.04, up*.2, r.forward[seg[0]]*-.04, col[0]*.9)
        # reflectors on the walls
        for k in range(0, len(i) - 1, 3):
            top = {"parapet": 1.0, "fence": 1.0, "panel": 1.0}.get(lv.kind[side][i[k]])
            if top:
                e = lv._edge[side][i[k]] + r.right[i[k]]*sign*.60 + up*top*.8
                box(bag, "amber", e, r.right[i[k]]*.05, up*.06, r.forward[i[k]]*-.06, np.maximum(lv.tint(e[None])[0], .3))
    poles(lv, a, b, bag)
    for o in lv.over:
        if a <= o.at < b:
            o.build(bag, lv)
    # tunnels: the ceiling, its lamps, and the mouth
    under = lv.under[i]
    for k in np.flatnonzero(under[:-1] & under[1:]):
        l, q = lv.side_point("left", i[k:k + 2], 6), lv.side_point("right", i[k:k + 2], 6)
        P = np.stack([q + (l - q)*t for t in np.linspace(0, 1, 6)], 1)
        roof.add("tunnel", P, strip(P), np.stack([np.repeat(r.s[i[k:k + 2]][:, None]/ROOF, 6, 1), np.tile([.02, .40]*3, (2, 1))], -1), lv.tint(P.reshape(-1, 3) - up*.3))
    for (s, sgn), p in zip(lv.tubes, lv.tube_heads):
        if a <= s < b:
            k = int(s/STEP)
            box(bag, "glow_tunnel", p + up*.12, r.right[k]*.16, up*.07, -r.forward[k]*.75, (1, 1, 1))
    for k in np.flatnonzero(lv.under[1:] != lv.under[:-1]):
        if a <= k*STEP < b:
            inner = k + 1 if lv.under[k + 1] else k
            out = r.forward[k]*(-1 if lv.under[k + 1] else 1)
            l, q = lv.side_point("left", np.array([inner]), 6)[0], lv.side_point("right", np.array([inner]), 6)[0]
            top = GROUND + 1.1
            P = np.array([l, q, [q[0], top, q[2]], [l[0], top, l[2]]])
            if np.cross(P[1] - P[0], up) @ out < 0:
                P = P[[1, 0, 3, 2]]
            col = np.maximum(lv.tint(P + out*.6), .2)
            quad(bag, "parapet", P, [[0, 1], [3, 1], [3, 0], [0, 0]], col)
            x = (q - l)/2
            mid = np.array([(l[0] + q[0])/2, top - .5, (l[2] + q[2])/2])
            box(bag, "parapet", mid, x, up*.55, unit(np.cross(x, up))*.2, col.mean(0))
            w, deep = r.right[k]*(r.width[k]/2 + 12), -out*14.0
            G = np.array([mid - w, mid + w, mid + w + deep, mid - w + deep])
            G[:, 1] = GROUND + .02
            G = G if np.cross(G[1] - G[0], G[3] - G[0])[1] > 0 else G[::-1]
            quad(bag, "lot", G, G[:, [0, 2]]/24, lv.tint(G + up))
            # and a patch on each side, where the pavement of the cutting stops short of the mouth
            for sgn in (-1, 1):
                x0, x1 = r.right[k]*sgn*(r.width[k]/2 + .9), r.right[k]*sgn*(r.width[k]/2 + 12)
                G = np.array([mid + x0 - deep*.5, mid + x1 - deep*.5, mid + x1, mid + x0])
                G[:, 1] = GROUND + .015
                G = G if np.cross(G[1] - G[0], G[3] - G[0])[1] > 0 else G[::-1]
                quad(bag, "pave", G, G[:, [0, 2]]/3, lv.tint(G + up))
    # overhead signs, crossings and their signals
    for n, (s, *_) in enumerate(spec.get("route_signs", [])):
        if a <= s < b:
            k = int(s/STEP)
            c, x, f, w = r.pos[k], r.right[k], r.forward[k], r.width[k]/2 + .8
            col = lv.tint((c + up*6.4 - f*1.5)[None])[0]
            for sgn in (-1, 1):
                box(bag, "post", c + x*sgn*w + up*3.7, x*.14, up*3.8, -f*.14, col)
            overhead.truss(bag, c - x*w + up*6.0, c + x*w + up*6.0, 1.2, col)
            at, rows = c + up*6.6 - f*.25, len(spec["route_signs"])
            P = np.array([at - x*3.6 - up*.9, at + x*3.6 - up*.9, at + x*3.6 + up*.9, at - x*3.6 + up*.9])
            quad(bag, "routes", P, [[0, (n + 1)/rows], [1, (n + 1)/rows], [1, n/rows], [0, n/rows]], np.repeat([col], 4, 0))
            box(bag, "post", at + f*.06, x*3.6, up*.9, -f*.04, col*.5)
    if lv.country.steps:
        usa_parts.street(lv, a, b, bag)
    for s in spec.get("crossings", []) if lv.country.signals == "lying" else ():
        if a <= s < b:
            k = int(s/STEP)
            for sgn in (-1, 1):
                e = r.at(float(s) + 3*sgn, sgn*(r.width[k]/2 + .9)) + up*.15
                x, f = r.right[k]*sgn, r.forward[k]
                col = lv.tint(e[None])[0]
                box(bag, "post", e + up*3, x*.07, up*3, -f*.07, col)
                box(bag, "post", e + up*5.9 - x*1.7, x*1.7, up*.05, -f*.05, col)
                box(bag, "post", e + up*5.55 - x*3.0, x*.66, up*.24, -f*.14, col*.35)
                for w in (-1, 1):                             # three lamps in a row, green at the driver's left
                    for n, mat in enumerate(("glow_green", "amber", "red_lamp")):
                        at = e + up*5.55 - x*3.0 + r.right[k]*w*-(n - 1)*.40 + f*w*.15
                        box(bag, mat, at, r.right[k]*.13, up*.13, -f*.03, (1, 1, 1) if n == 0 else (.28,)*3)
                        box(bag, "post", at + up*.19 + f*w*.09, r.right[k]*.17, up*.015, -f*.12, col*.3)
                plate(lv, bag, "crossing", e - f*sgn*1.6, -f*sgn)
    signs(lv, a, b, bag)
    return bag


def zebra(lv, a, b, over):
    r = lv.route
    if lv.country.signals == "standing":
        return usa_parts.crosswalks(lv, a, b, over)
    for s in lv.spec.get("crossings", []):
        if a <= s < b:
            half = r.width[int(s/STEP)]/2
            for u in np.arange(-half + .7, half - .4, .95):
                P = np.array([[r.at(t, u - .24), r.at(t, u + .24)] for t in (float(s) - 1.7, float(s) + 1.7)]) + up*.045
                over.add("paint", P, strip(P), [[.1, 0], [.3, 0], [.1, 1.6], [.3, 1.6]], np.hstack([lv.tint(P.reshape(-1, 3)), np.full((4, 1), .9)]))
