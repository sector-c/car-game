"""Spurs: short roads that leave the racing road and are closed a little way in.

A city feels real when streets, ramps and driveways open off the road you race on, and a rally stage when tracks and
gates lead off into the fields. A spur is such an opening. It has its own surface, kerbs or verges, and a barrier at
`block` metres that the racers cannot pass. Past the barrier the road goes on for show, as far as `length`.

The barrier is either a real one (concrete blocks, a gate arm, a fence, cones, tape, a farm gate, straw bales, logs)
or `forcefield`: a wall of light that stops the racers and lets other traffic through. It is its own collision mesh,
`stopfield_N`, which Godot puts on a layer of its own, so only the cars that should be held back collide with it.

Axes are Godot's, as in route.py. Distances along a spur run from the edge of the racing road, where `at` puts it.
"""
import math
import os

import numpy as np

import countries
from mesh import box, panel, strip
from route import STEP, beside, surface_height

up = np.array([0, 1.0, 0])
DECK, PIER_FROM, GROUND = 1.6, 4.5, -.12

# What each kind of opening is like when nothing else is asked for. Widths and angles follow what we measured:
# side streets meet the road at 55 to 90 degrees and are closed within 8 to 30 m, ramps leave at 10 to 25 degrees
# and run 85 to 175 m before they are closed. See docs/city/junctions.md.
KINDS = {
    # city
    "side_street": dict(width=7.0, angle=90, length=70, block=12, barrier="jersey", corner=6.0, sides="street", surface="Tarmac", lines=True),
    "crossroads": dict(width=8.0, angle=90, length=70, block=12, barrier="jersey", corner=6.0, sides="street", surface="Tarmac", lines=True),
    "driveway": dict(width=4.0, angle=90, length=16, block=5, barrier="boom", corner=1.5, sides="street", surface="Tarmac"),
    "parking": dict(width=6.5, angle=90, length=30, block=8, barrier="boom", corner=3.0, sides="street", surface="Tarmac", booth=True),
    "off_ramp": dict(width=7.5, angle=12, length=160, block=60, barrier="jersey", corner=12.0, sides="deck", surface="Tarmac", rise=-5.0, lines=True, side="left"),
    "on_ramp": dict(width=7.5, angle=168, length=160, block=60, barrier="jersey", corner=12.0, sides="deck", surface="Tarmac", rise=-5.0, lines=True, side="left"),
    # country and rally
    "service_path": dict(width=3.6, angle=75, length=45, block=5, barrier="tape", corner=4.0, sides="verge", surface="Dirt"),
    "farm_gate": dict(width=4.2, angle=90, length=24, block=7, barrier="gate", corner=5.0, sides="verge", surface="Dirt"),
    "track_entrance": dict(width=5.0, angle=70, length=40, block=7, barrier="bales", corner=6.0, sides="verge", surface="Gravel"),
    "spectator_lane": dict(width=3.0, angle=90, length=30, block=4, barrier="tape", corner=3.0, sides="verge", surface="Dirt"),
    # the rest of a paved road that the race leaves or joins, in the mountains
    "highway": dict(width=10.0, angle=22, length=150, block=18, barrier="banners", corner=0.0, sides="verge", surface="Tarmac", lines=True, fence="none"),
}
CITY = ("side_street", "crossroads", "driveway", "parking", "off_ramp", "on_ramp")
BARRIERS = ("jersey", "boom", "fence", "cones", "tape", "gate", "bales", "logs", "banners", "forcefield")
STOP = {"street": .45, "deck": .5, "verge": 1.2}          # how far past the spur's edge its wall stands
GATE_ANGLE = math.radians(50)                             # below this a corner is a gore: a nose between two roads, not a rounded kerb


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x*x*(3 - 2*x)


def left_of(T):
    return np.stack([T[:, 1], -T[:, 0]], 1)


def right_of(T):
    return np.stack([-T[:, 1], T[:, 0]], 1)


def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def settings(spec):
    """Every spur with the defaults of its kind filled in. `side="both"` gives one on each side, as at a crossroads."""
    out = []
    off = {"side": "right"} if countries.of(spec).near > 0 else {}              # ramps leave on the side that traffic drives on
    for q in spec.get("spurs", []):
        base = {**KINDS[q["kind"]], **(off if "side" in KINDS[q["kind"]] else {}), **q, "_asked": set(q)}
        for side in (("left", "right") if base.get("side", "right") == "both" or (q["kind"] == "crossroads" and "side" not in q) else (base.get("side", "right"),)):
            out.append({**base, "side": side})
    return out


class Spur:
    def __init__(self, n, q, lv):
        r = lv.route
        self.n, self.q, self.lv = n, q, lv
        self.kind, self.side = q["kind"], q["side"]
        self.name = q.get("name", f"{self.kind}{n}")
        self.sign = sign = -1 if self.side == "left" else 1
        self.at, self.w, self.L = float(q["at"]), float(q["width"]), float(q["length"])
        self.block, self.barrier, self.sides = float(q["block"]), q["barrier"], q["sides"]
        self.surface = q["surface"]
        self.city = q["sides"] in ("street", "deck")
        k = int(np.clip(round(self.at/STEP), 0, r.n - 1))
        self.k = k
        a = math.radians(q["angle"])
        self.a = a
        sa = max(math.sin(a), .08)
        half = r.width[k]/2
        self.half = half
        O = r.at(self.at, sign*half)
        self.O, self.y0 = O[[0, 2]], float(O[1])
        f, nrm = r.forward[k][[0, 2]], r.right[k][[0, 2]]*sign
        self.f, self.nrm = f, nrm
        d0 = math.cos(a)*f + sa*nrm
        d0 = d0/np.linalg.norm(d0)
        self.reach = (self.w/2)*abs(math.cos(a))/sa              # how far the mouth runs along the road from its middle
        # samples along the centre, 1 m apart, from just inside the road's edge to the end
        m = int(math.ceil(self.reach + .4)) + 1
        t = np.concatenate([np.linspace(-self.reach - .4, 0, m), np.arange(1.0, self.L + .5, 1.0)])
        h0 = math.atan2(d0[0], -d0[1])
        bend = math.radians(q.get("bend", 0))/max(self.L, 1)
        h = h0 + bend*np.clip(t, 0, None)
        c = np.zeros((len(t), 2))
        back = t <= 0
        c[back] = self.O + d0*t[back, None]
        for i in np.flatnonzero(~back):
            mid = (h[i] + h[i - 1])/2
            c[i] = c[i - 1] + np.array([math.sin(mid), -math.cos(mid)])*(t[i] - t[i - 1])
        self.t, self.h, self.c = t, h, c
        self.rs = np.stack([np.cos(h), np.sin(h)], 1)          # the spur's own right
        self.forward = np.stack([np.sin(h), -np.cos(h)], 1)
        self.edges = {"left": c - self.rs*self.w/2, "right": c + self.rs*self.w/2}
        # which of its edges faces down the road, the way the racers go
        self.down = "right" if self.rs[0] @ f > 0 else "left"
        self.rise = float(q.get("rise", 0.0)) if q["sides"] == "deck" or "rise" in q else 0.0
        cot = math.cos(a)/sa
        self.t_meet = {self.down: (self.w/2)*cot, ("left" if self.down == "right" else "right"): -(self.w/2)*cot}
        self._corners()
        self.clear_t = max(abs(v) for v in self.t_meet.values()) + max(self.tl.values()) + 1.5   # where the spur stands free of the road
        if "block" not in q.get("_asked", ()):                  # far enough in to stand clear of the corners
            self.block = min(max(self.block, self.clear_t + 1.5), self.L - 3)

    # ------------------------------------------------------------ shape
    def edge_at(self, side, t):
        e = self.edges[side]
        return np.stack([np.interp(t, self.t, e[:, 0]), np.interp(t, self.t, e[:, 1])], -1)

    def centre_at(self, t):
        return np.stack([np.interp(t, self.t, self.c[:, 0]), np.interp(t, self.t, self.c[:, 1])], -1)

    def _corners(self):
        """Each side of the mouth gets a rounded kerb, or where the spur leaves at a shallow angle, a gore."""
        r, sign = self.lv.route, self.sign
        self.gore, self.tl, self.outline, self.mouth_s, self.fans = {}, {}, {}, {}, {}
        for side in ("left", "right"):
            downstream = side == self.down
            angle = self.a if downstream else math.pi - self.a
            way = 1 if downstream else -1                        # along the road, away from the mouth
            sX = self.at + way*(self.w/2)/max(math.sin(self.a), .08)
            X = r.at(sX, sign*self.half)[[0, 2]]
            tX = self.t_meet[side]
            gore = angle < GATE_ANGLE
            self.gore[side] = gore
            if gore:
                self.tl[side] = 0.0
                tt = self.t[self.t > tX]
                self.outline[side] = (np.concatenate([X[None], self.edge_at(side, tt)]), np.concatenate([[tX], tt]))
                self.mouth_s[side] = sX
                self.fans[side] = None
                continue
            turn = math.pi - angle
            tl = min(float(self.q["corner"])*math.tan(turn/2), .4*self.L, 25.0)
            self.tl[side] = tl
            P1 = r.at(sX + way*tl, sign*self.half)[[0, 2]]
            P2 = self.edge_at(side, tX + tl)
            u = np.linspace(0, 1, 10)[:, None]
            B = (1 - u)**2*P1 + 2*u*(1 - u)*X + u**2*P2
            tt = self.t[self.t > tX + tl + .3]
            tb = np.concatenate([np.full(len(B) - 1, tX), [tX + tl]])
            self.outline[side] = (np.concatenate([B, self.edge_at(side, tt)]), np.concatenate([tb, tt]))
            self.mouth_s[side] = sX + way*tl
            self.fans[side] = (X, B)
        lo, hi = sorted(self.mouth_s.values())
        self.s_lo, self.s_hi = lo, hi

    def mask(self):
        """Samples of the racing road whose roadside gives way to this spur."""
        s = self.lv.route.s
        return (s >= self.s_lo - 1.0) & (s <= self.s_hi + 1.0)

    def out_of_road(self, P):
        """Metres past the racing road's edge, on this spur's side. Below 0 on the road."""
        r = self.lv.route
        i, _, o = beside(P, r)
        return self.sign*o - r.width[i]/2

    def profile(self, t):
        """Height of the spur's own surface along it."""
        t = np.asarray(t, float)
        lv = self.lv
        if self.sides == "verge":
            return None
        start = max(self.t_meet.values()) + 4
        y = self.y0 + self.rise*smoothstep((t - start)/max(self.L - start, 1))
        if self.sides == "street" and abs(self.y0) < .6:
            y = self.y0*(1 - smoothstep(t/20))                  # settles to the street
        return y

    def height(self, P, t=None):
        """Height of the spur's surface at points on the map: the racing road's own near its edge, the spur's beyond."""
        P = np.asarray(P, float).reshape(-1, 2)
        if t is None:
            t = self.t[np.argmin(((P[:, None] - self.c[None])**2).sum(2), 1)]
        e = self.out_of_road(P)
        main = surface_height(P, self.lv.route) + .025
        own = self.profile(t)
        if own is None:
            own = self.lv.ground(P) + .07
        k = np.clip(1 - e/2.5, 0, 1)
        return k*main + (1 - k)*own

    def rows(self, t_max=None):
        """Cross-sections of the surface, 5 points each, cut off where they reach onto the racing road."""
        out, ts = [], []
        for j, t in enumerate(self.t):
            if t_max is not None and t > t_max + .01:
                break
            a, b = self.edges["left"][j], self.edges["right"][j]
            ea, eb = self.out_of_road(np.array([a, b]))
            lim = -.4
            if ea < lim and eb < lim:
                if out:
                    break
                continue
            if ea < lim:
                a = a + (b - a)*(lim - ea)/(eb - ea)
            if eb < lim:
                b = b + (a - b)*(lim - eb)/(ea - eb)
            row = a + (b - a)*np.linspace(0, 1, 5)[:, None]
            out.append(row)
            ts.append(t)
        R = np.array(out)
        T = np.array(ts)
        y = self.height(R.reshape(-1, 2), np.repeat(T, 5)).reshape(len(R), 5)
        y += np.maximum(0, 1 - np.abs(np.linspace(-1, 1, 5)))[None]*.03*(self.sides != "verge")
        return np.dstack([R[..., 0], y, R[..., 1]]), T

    def sides_3d(self, side):
        """The outline of one side in 3D, and which way is outward at each point."""
        Q, tq = self.outline[side]
        y = self.height(Q, tq)
        T = unit(np.gradient(Q, axis=0))
        out = left_of(T) if side == "left" else right_of(T)
        return np.column_stack([Q[:, 0], y, Q[:, 1]]), tq, np.column_stack([out[:, 0], np.zeros(len(out)), out[:, 1]])

    def barrier_line(self):
        """Both ends of the barrier, just past the walls on either side, with the downstream end last."""
        a, b = self.edge_at("left", self.block), self.edge_at("right", self.block)
        x = unit(b - a)
        a, b = a - x*STOP[self.sides]*.9, b + x*STOP[self.sides]*.9
        ya, yb = self.height(np.array([a, b]), np.array([self.block, self.block]))
        A, B = np.array([a[0], ya, a[1]]), np.array([b[0], yb, b[1]])
        return (A, B) if self.down == "right" else (B, A)

    def discs(self, margin):
        """Round areas that cover the spur and its corners, for keeping buildings, trees and lamps off it."""
        keep = self.t >= -.5
        c = self.c[keep]
        rad = np.full(len(c), self.w/2 + margin)
        pts = [c]
        rads = [rad]
        for side in ("left", "right"):
            Q, _ = self.outline[side]
            pts.append(Q)
            rads.append(np.full(len(Q), margin))
            if self.fans[side] is not None:
                X, B = self.fans[side]
                mid = (B + X)/2
                pts.append(mid)
                rads.append(np.full(len(mid), margin*.6))
        return np.concatenate(pts), np.concatenate(rads)

    def summary(self):
        step = 2
        y = self.profile(self.c[:, 0]*0 + self.t)
        if y is None:
            y = self.lv.ground(self.c) + .07
        keep = self.t >= 0
        pts = np.column_stack([self.c[keep, 0], y[keep], self.c[keep, 1]])[::step]
        return dict(name=self.name, kind=self.kind, side=self.side, at=round(self.at, 1), angle=self.q["angle"], width=self.w, length=self.L,
                    block=self.block, barrier=self.barrier, drivable=self.q.get("drivable", False),
                    route=np.round(pts, 2).ravel().tolist())


def plan(lv):
    if not lv.spec.get("spurs"):
        return []
    from split import Highway
    return [(Highway if q["kind"] == "highway" else Spur)(n, q, lv) for n, q in enumerate(settings(lv.spec))]


def mouths(lv):
    """Per side of the racing road, the samples where a spur opens."""
    out = {side: np.zeros(lv.route.n, bool) for side in ("left", "right")}
    for sp in getattr(lv, "spurs", []):
        out[sp.side] |= sp.mask()
    return out


def footprint(lv, margin):
    """Points and radii that things must keep clear of. margin is metres past the spur's edge, or a function of the spur."""
    pts, rad = [np.zeros((0, 2))], [np.zeros(0)]
    for sp in lv.spurs:
        p, q = sp.discs(margin(sp) if callable(margin) else margin)
        pts.append(p)
        rad.append(q)
    return np.concatenate(pts), np.concatenate(rad)


def free(lv, P, margin):
    """True where a point on the map is clear of every spur."""
    P = np.asarray(P, float).reshape(-1, 2)
    ok = np.ones(len(P), bool)
    if not lv.spurs or not len(P):
        return ok
    C, R = footprint(lv, margin)
    for a in range(0, len(P), 2000):
        d = np.sqrt(((P[a:a + 2000, None] - C[None])**2).sum(2)) - R[None]
        ok[a:a + 2000] = d.min(1) > 0
    return ok


def settle(lv):
    """After the ground is made: where the racing road's roadside gives way to a spur, the ground stays where it is."""
    if not lv.spurs or not hasattr(lv, "near_i") or lv.__class__.__name__ == "City":
        return
    X, Z = np.meshgrid(lv.gx, lv.gz)
    P = np.stack([X.ravel(), Z.ravel()], 1)
    i = lv.near_i.ravel()
    side = lv._side_of(P, i)
    road, at = lv.all.road[i], lv.all.at[i]
    hit = np.zeros(len(P), bool)
    for name, s in (("left", -1), ("right", 1)):
        hit |= (road == 0) & (side == s) & lv.mouth[name][at]
    d = lv.near.ravel() - lv.all.width[i]/2
    hit &= (d > 1.0) & (d < 12)                           # the road itself keeps the ground lowered under it
    shown = lv.shown.ravel().copy()
    shown[hit] = lv.H.ravel()[hit]
    lv.shown = shown.reshape(lv.H.shape)


def clear(lv):
    """Takes trees, parked cars and lamps off the spurs."""
    if not lv.spurs:
        return
    margin = 2.6 if lv.__class__.__name__ == "City" else 1.6
    if lv.items:
        P = np.array([[q[1], q[3]] for q in lv.items])
        ok = free(lv, P, margin)
        lv.items = [q for q, k in zip(lv.items, ok) if k]
    if len(getattr(lv, "tree_xy", [])):
        lv.tree_xy = lv.tree_xy[free(lv, lv.tree_xy, margin)]
    if getattr(lv, "lamps", None):
        ok = free(lv, np.array([q[0][[0, 2]] for q in lv.lamps]), .8)
        lv.lamps = [q for q, k in zip(lv.lamps, ok) if k]
        # a lamp on the corner of each side street and car park, so that its mouth is lit at night as well
        for sp in lv.spurs:
            if sp.sides != "street" or sp.kind == "driveway":
                continue
            s = "left" if sp.down == "right" else "right"       # the corner the racers reach first
            P, tq, out = sp.sides_3d(s)
            j = int(np.argmin(np.abs(tq - (sp.clear_t + 4))))
            foot = P[j] + out[j]*.75 + up*.15
            head = foot + up*8.6 - out[j]*2.0
            g = sp.forward[int(np.argmin(np.abs(sp.t - tq[j])))]
            lv.lamps.append((foot, head, out[j], np.array([g[0], 0, g[1]])))
        lv.heads = np.array([q[1] for q in lv.lamps]).reshape(-1, 3)


# ---------------------------------------------------------------- checks
def checks(lv):
    out, r = [], lv.route
    city = lv.__class__.__name__ == "City"
    spans = {"left": [], "right": []}
    for sp in lv.spurs:
        bad = []
        if sp.s_lo < 25 or sp.s_hi > r.length - 25:
            bad.append("too near the start or the end")
        k = np.flatnonzero(sp.mask())
        if city and lv.under[k].any():
            bad.append("in a tunnel")
        if sp.kind in ("side_street", "crossroads", "driveway", "parking") and city and np.abs(r.pos[k, 1]).max() > .45:
            bad.append(f"a street-level spur where the road is {np.abs(r.pos[k, 1]).max():.1f} m off the ground")
        if sp.kind == "highway":
            bad += sp.checks()
        elif not sp.clear_t + .5 < sp.block < sp.L - 2:
            bad.append(f"barrier at {sp.block:.0f} m should be between {sp.clear_t + .5:.0f} and {sp.L - 2:.0f}")
        far = sp.t > sp.clear_t + 4
        if far.any():
            d = sp.out_of_road(sp.c[far])
            # only the racing road near the mouth counts as the road it leaves; elsewhere it must keep well away
            i, _, _ = beside(sp.c[far], r)
            away = np.abs(i*STEP - sp.at) > sp.L + 40
            if (away & (d < sp.w/2 + 6)).any():
                bad.append("runs into another stretch of the road")
        steep = abs(sp.rise)/max(sp.L, 1)
        if steep > .12:
            bad.append(f"climbs {steep*100:.0f}%, limit 12")
        for a, b in spans[sp.side]:
            if sp.s_lo < b + 4 and sp.s_hi > a - 4:
                bad.append("overlaps the mouth of another spur")
        spans[sp.side].append((sp.s_lo, sp.s_hi))
        out.append((not bad, f"spur {sp.name}: {sp.kind} {sp.side} at {sp.at:.0f} m, mouth {sp.s_lo:.0f} to {sp.s_hi:.0f} m, {sp.barrier} at {sp.block:.0f} m"
                    + (", " + ", ".join(bad) if bad else "")))
    if lv.spurs:
        out.append(leaks(lv))
    return out


def leaks(lv):
    """Floods the racing road and every spur on a fine grid, with the walls and barriers drawn in, and fails if a car
    could get past a barrier or out through the corners."""
    bad = []
    for sp in lv.spurs:
        lo = np.minimum(sp.c.min(0), np.concatenate([sp.outline[s][0] for s in ("left", "right")]).min(0)) - 20
        hi = np.maximum(sp.c.max(0), np.concatenate([sp.outline[s][0] for s in ("left", "right")]).max(0)) + 20
        res = .25
        W, H = int((hi[0] - lo[0])/res) + 1, int((hi[1] - lo[1])/res) + 1
        wall = np.zeros((H, W), bool)
        def draw(A, B):
            n = int(np.linalg.norm(B - A)/res*2) + 2
            p = A + (B - A)*np.linspace(0, 1, n)[:, None]
            j, i = ((p - lo)/res).astype(int).T
            ok = (i >= 0) & (i < H) & (j >= 0) & (j < W)
            for di in (0, 1):
                for dj in (0, 1):
                    wall[np.clip(i[ok] + di, 0, H - 1), np.clip(j[ok] + dj, 0, W - 1)] = True
        for A, B in walls2d(sp, lv, lo, hi):
            draw(A, B)
        # every cell: on the racing road, on the spur before its barrier, or elsewhere
        X, Z = np.meshgrid(lo[0] + np.arange(W)*res, lo[1] + np.arange(H)*res)
        P = np.stack([X.ravel(), Z.ravel()], 1)
        on_road = (sp.out_of_road(P) < -.2).reshape(H, W)
        seed_ = on_road & ~wall
        reach = flood(seed_, wall)
        tq = np.concatenate([np.argmin(((P[a:a + 20000, None] - sp.c[None])**2).sum(2), 1) for a in range(0, len(P), 20000)])
        dist = np.sqrt(((P - sp.c[tq])**2).sum(1))
        past = (sp.past(P, sp.t[tq], dist) if sp.kind == "highway" else (sp.t[tq] > sp.block + 2.0) & (dist < sp.w/2)).reshape(H, W)
        out = (~on_road & reach & ~nearby(sp, P).reshape(H, W))
        if os.environ.get("SPUR_DEBUG") == sp.name:          # a picture of the flood, to find a gap
            from PIL import Image
            im = np.full((H, W, 3), 255, np.uint8)
            im[on_road] = (200, 200, 200)
            im[reach] = (120, 180, 255)
            im[past] = (255, 200, 120)
            im[reach & past] = (255, 0, 0)
            im[wall] = (0, 0, 0)
            Image.fromarray(im[::-1]).save(f"/tmp/flood_{sp.name}.png")
        if (reach & past).any():
            bad.append(f"{sp.name}: a car can get past the barrier")
        elif out.any():
            bad.append(f"{sp.name}: a car can leave the road beside the mouth")
    return (not bad, "walls and barriers close every spur" + ("" if not bad else ", except " + "; ".join(bad)))


def nearby(sp, P):
    """Cells a car may reach: the racing road, the spur up to its barrier, and its corners."""
    tq = np.argmin(((P[:, None] - sp.c[None, ::2])**2).sum(2), 1)*2
    d = np.sqrt(((P - sp.c[tq])**2).sum(1))
    ok = (d < sp.w/2 + STOP[sp.sides] + .6) & (sp.t[tq] < sp.block + 1.5)
    for side in ("left", "right"):
        if sp.fans[side] is not None:
            X, B = sp.fans[side]
            ok |= np.sqrt(((P[:, None] - B[None])**2).sum(2)).min(1) < np.linalg.norm(B[0] - X)*1.2 + 1
            ok |= np.sqrt(((P - X)**2).sum(1)) < np.linalg.norm(B[0] - X)*1.2 + 1
    r, lv = sp.lv.route, sp.lv
    i, _, o = beside(P, r)
    e = sp.sign*o - r.width[i]/2
    side = np.where(o > 0, "right", "left")
    reach = np.where(side == "right", np.minimum(lv.stop["right"][i], lv.room["right"][i]), np.minimum(lv.stop["left"][i], lv.room["left"][i]))
    return ok | (np.abs(o) - r.width[i]/2 < np.maximum(reach, STOP[sp.sides]) + .8)


def flood(seed, wall):
    reach = seed.copy()
    while True:
        grow = reach.copy()
        grow[1:] |= reach[:-1]
        grow[:-1] |= reach[1:]
        grow[:, 1:] |= reach[:, :-1]
        grow[:, :-1] |= reach[:, 1:]
        grow &= ~wall
        if (grow == reach).all():
            return reach
        reach = grow


def walls2d(sp, lv, lo, hi):
    """Every wall in a box on the map, as segments: the racing road's own, and the sides, barriers and ends of the spurs."""
    r = lv.route
    segs = []
    xz = r.pos[:, [0, 2]]
    inside = ((xz > lo - 30) & (xz < hi + 30)).all(1)
    k = np.flatnonzero(inside)
    for side, sign in (("left", -1), ("right", 1)):
        off = np.minimum(lv.stop[side][k], lv.room[side][k])
        foot = lv._edge[side][k] + r.right[k]*(sign*off)[:, None]
        cut = lv.cut[side][k]
        for j in range(len(k) - 1):
            if k[j + 1] == k[j] + 1 and not (cut[j] or cut[j + 1]):
                segs.append((foot[j, [0, 2]], foot[j + 1, [0, 2]]))
    for other in lv.spurs:
        if np.abs(other.c - (lo + hi)/2).min() > np.abs(hi - lo).max() + 200:
            continue
        for W in stop_walls(other):
            F = W[:, 0][:, [0, 2]]
            segs += list(zip(F[:-1], F[1:]))
        if other.kind == "highway":
            continue
        A, B = other.barrier_line()
        segs.append((A[[0, 2]], B[[0, 2]]))
    return segs


# ---------------------------------------------------------------- meshes
def stop_walls(sp):
    """The walls along both sides and across the end, as foot and top rows."""
    if sp.kind == "highway":
        return sp.stop_walls()
    lv, r = sp.lv, sp.lv.route
    out = []
    for side in ("left", "right"):
        P, tq, out_dir = sp.sides_3d(side)
        foot = P + out_dir*STOP[sp.sides]
        downstream = side == sp.down
        way = 1 if downstream else -1
        s_end = sp.mouth_s[side]
        # join the racing road's own wall, a little way along it, so no gap is left
        ks = [int(np.clip(round((s_end + way*d)/STEP), 0, r.n - 1)) for d in (8.0, 1.0)]
        reach = [min(lv.stop[sp.side][k], lv.room[sp.side][k]) for k in ks]
        tie = r.at(s_end + way*8.0, sp.sign*(sp.half + reach[0]))
        tie2 = r.at(s_end + way*1.0, sp.sign*(sp.half + reach[1]))
        foot = np.concatenate([tie[None], tie2[None], foot])
        out.append(np.stack([foot - up*1.5, foot + up*3.0], 1))
    a, b = sp.edge_at("left", sp.L), sp.edge_at("right", sp.L)
    x = unit(b - a)
    a, b = a - x*STOP[sp.sides], b + x*STOP[sp.sides]
    y = sp.height(np.array([a, b]), np.array([sp.L, sp.L]))
    F = np.array([[a[0], y[0], a[1]], [b[0], y[1], b[1]]])
    out.append(np.stack([F - up*1.5, F + up*3.0], 1))
    return out


def two_sided(W):
    T = strip(W)
    return np.concatenate([T, T[:, ::-1]])


def facing_up(P, T):
    """Turns triangles so that they face up."""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    n = np.cross(b - a, c - a)
    return np.where((n[:, 1] < 0)[:, None], T[:, ::-1], T)


def facing(P, T, want):
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    n = np.cross(b - a, c - a)
    return np.where(((n*want[T[:, 0]]).sum(1) < 0)[:, None], T[:, ::-1], T)


def build(lv, g, mats, tint_road, Bag):
    """Writes every spur into the level: its surface, sides, barrier, lines, and what the car drives on and bumps into."""
    tris = 0
    for sp in lv.spurs:
        road, side, over, field = Bag(), Bag(), Bag(), Bag()
        surf = sp.surface.rstrip("2")
        R, T = sp.rows()
        Q = R.reshape(-1, 3)
        across = np.linspace(-sp.w/2, sp.w/2, 5)
        U = np.stack([np.broadcast_to(across[None]/3, R.shape[:2]), np.repeat(T[:, None]/3, 5, 1)], -1)
        tri = facing_up(Q, strip(R))
        worn = (.85 if lv.night else .70) if sp.kind == "highway" else 1          # as dark as the racing road with its wear on top
        road.add("road_" + surf, Q, tri, U.reshape(-1, 2), tint_road(Q)*worn)
        g.mesh(f"drive_{sp.surface}_spur_{sp.n}", [dict(pos=Q, tri=tri, material=0)])
        for s in ("left", "right"):
            if sp.fans[s] is None:
                if sp.kind != "highway":
                    gore(sp, s, road, over, lv, tint_road)
                continue
            X, B = sp.fans[s]
            pts = np.concatenate([X[None], B])
            y = sp.height(pts)
            P = np.column_stack([pts[:, 0], y + .004, pts[:, 1]])
            t = np.array([[0, j, j + 1] for j in range(1, len(B))])
            t = facing_up(P, t)
            road.add("road_" + surf, P, t, P[:, [0, 2]]/3, tint_road(P))
            g.mesh(f"drive_{sp.surface}_spur_{sp.n}_{s}", [dict(pos=P, tri=t, material=0)])
        sides(sp, side, lv)
        if sp.kind == "highway":
            sp.build(road, side, over, lv, tint_road)
            G = sp.gravel_rows()
            g.mesh(f"drive_Gravel_spur_{sp.n}_wedge", [dict(pos=G.reshape(-1, 3), tri=facing_up(G.reshape(-1, 3), strip(G)), material=0)])
            for k, W in enumerate(stop_walls(sp)):
                g.mesh(f"stop_spur_{sp.n}_{k}", [dict(pos=W.reshape(-1, 3), tri=two_sided(W), material=0)])
            tris += road.write(g, f"road_spur_{sp.n}", mats) + side.write(g, f"side_spur_{sp.n}", mats) + over.write(g, f"overlay_spur_{sp.n}", mats)
            continue
        if sp.q.get("lines") and surf in ("Tarmac", "Wet"):
            lines(sp, over, lv)
        barrier(sp, side, field, lv)
        dress(sp, side, lv)
        fences(sp, side, lv)
        for k, W in enumerate(stop_walls(sp)):
            g.mesh(f"stop_spur_{sp.n}_{k}", [dict(pos=W.reshape(-1, 3), tri=two_sided(W), material=0)])
        A, B = sp.barrier_line()
        W = np.stack([np.array([A, B]) - up*1.5, np.array([A, B]) + up*3.2], 1)
        g.mesh(f"{'stopfield' if sp.barrier == 'forcefield' else 'stop_spur'}_{sp.n}_barrier", [dict(pos=W.reshape(-1, 3), tri=two_sided(W), material=0)])
        tris += road.write(g, f"road_spur_{sp.n}", mats) + side.write(g, f"side_spur_{sp.n}", mats) + over.write(g, f"overlay_spur_{sp.n}", mats)
        tris += field.write(g, f"field_{sp.n}", mats)
    return tris


def gore(sp, s, road, over, lv, tint_road):
    """The wedge between the racing road and a spur that leaves it at a shallow angle, with hatching painted on it."""
    r = lv.route
    Q, tq, _ = sp.sides_3d(s)
    rows = []
    for p in Q:
        i, f, _ = beside(p[[0, 2]][None], r)
        m = r.at(float(i[0]*STEP + f[0]), sp.sign*(sp.half + .02))
        if np.linalg.norm(m[[0, 2]] - p[[0, 2]]) > 9:
            break
        rows.append([m, p])
    if len(rows) < 3:
        return
    P = np.array(rows)
    P[..., 1] += .006
    t = facing_up(P.reshape(-1, 3), strip(P))
    road.add("road_" + sp.surface.rstrip("2"), P.reshape(-1, 3), t, P.reshape(-1, 3)[:, [0, 2]]/3, tint_road(P.reshape(-1, 3)))
    # hatching: short white bars across the wedge
    for j in range(2, len(P) - 1, 3):
        a, b = P[j, 0], P[j, 1]
        x = unit(b - a)
        f = np.cross(up, x)*.22
        bar = np.array([[a + x*.3 - f, a + x*.3 + f], [b - x*.3 - f, b - x*.3 + f]]) + up*.012
        over.add("paint", bar, facing_up(bar.reshape(-1, 3), strip(bar)), [[0, 0], [.14, 0], [0, 1], [.14, 1]],
                 np.hstack([tint_road(bar.reshape(-1, 3)), np.full((4, 1), .9)]))


def sides(sp, bag, lv):
    """Kerbs and pavements, parapets, or a plain verge along both sides of the spur."""
    for s in ("left", "right"):
        P, tq, out = sp.sides_3d(s)
        if sp.sides == "street":
            prof = [(0, 0), (0, .15), (.25, .15), (3.0, .17), (3.02, None)]
            mats = ["kerb", "kerb", "pave", "pave"]
        elif sp.sides == "deck":
            prof = [(0, 0), (.45, .02), (.5, .35), (.6, 1.0), (.85, 1.0), (.9, None)]
            mats = ["parapet"]*5
        else:
            prof = [(0, .02), (.6, -.02), (1.8, -.05)]
            mats = ["shoulder", "grass"]
        rows = []
        for o, hgt in prof:
            p = P + out*o
            if hgt is None:
                low = np.where(P[:, 1] < PIER_FROM, GROUND - .2, P[:, 1] - DECK) if sp.sides == "deck" else np.full(len(P), GROUND - .2)
                p[:, 1] = low
            elif sp.sides == "verge":
                p[:, 1] = lv.ground(p[:, [0, 2]]) + .05 + hgt if o > 0 else P[:, 1] + hgt
            else:
                p[:, 1] = P[:, 1] + hgt
            rows.append(p)
        G = np.stack(rows, 1)                                   # along, across
        along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        acr = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1)
        T = strip(G)
        want = np.repeat(out + up*.5, G.shape[1], 0)
        Gq = G.reshape(-1, 3)
        T = facing(Gq, T, want)
        tint = lv.tint(Gq)
        for j, name in enumerate(mats):
            k = np.arange(len(P) - 1)
            t = np.concatenate([np.stack([k*len(prof) + j, k*len(prof) + j + 1, (k + 1)*len(prof) + j], 1),
                                np.stack([k*len(prof) + j + 1, (k + 1)*len(prof) + j + 1, (k + 1)*len(prof) + j], 1)])
            t = facing(Gq, t, want)
            size = lv.tile.get(name, 3.0)
            U = np.stack([np.repeat(along[:, None], len(prof), 1)/size, -acr/size], -1).reshape(-1, 2)
            keep = np.unique(t)
            new = np.full(len(Gq), -1)
            new[keep] = np.arange(len(keep))
            bag.add(name, Gq[keep], new[t], U[keep], tint[keep])
    if sp.sides == "deck":
        deck_under(sp, bag, lv)


def deck_under(sp, bag, lv):
    """A ramp above the ground: its underside, and piers or a solid wall under it."""
    R, T = sp.rows()
    keep = T > sp.clear_t
    R = R[keep]
    if len(R) < 2:
        return
    B = R[:, [0, -1]].copy()
    B[..., 1] -= DECK
    high = B[:, 0, 1] > GROUND + .8
    if high.sum() >= 2:
        Bq = B[high]
        t = strip(Bq)
        t = facing(Bq.reshape(-1, 3), t, np.repeat([[0, -1.0, 0]], Bq.size//3, 0))
        bag.add("parapet", Bq.reshape(-1, 3), t, Bq.reshape(-1, 3)[:, [0, 2]]/4, np.full((Bq.size//3, 3), .30 if lv.night else .42))
    for j in range(0, len(R), 16):
        c = R[j, 2]
        if c[1] > PIER_FROM:
            r2 = sp.rs[np.argmin(np.abs(sp.t - T[keep][j]))]
            x = np.array([r2[0], 0, r2[1]])
            f = np.cross(x, up)
            y = c[1] - DECK
            col = lv.tint((c - up*3)[None])[0]
            box(bag, "parapet", np.array([c[0], (y - .3 + GROUND)/2, c[2]]), x*1.0, up*((y - .3 - GROUND)/2), f*.7, col)


def lines(sp, over, lv):
    """A stop line where the spur meets the road, and a broken line down its middle."""
    t0 = sp.clear_t
    tint = lv.open_tint if hasattr(lv, "open_tint") else lv.tint
    def bar(ta, tb, u0, u1, mat="paint"):
        P = []
        for t in (ta, tb):
            c, x = sp.centre_at(t), sp.rs[np.argmin(np.abs(sp.t - t))]
            P.append([c + x*u0, c + x*u1])
        P = np.array(P)
        y = sp.height(P.reshape(-1, 2), np.repeat([ta, tb], 2)) + .018
        P3 = np.dstack([P[..., 0], y.reshape(2, 2), P[..., 1]])
        t = facing_up(P3.reshape(-1, 3), strip(P3))
        over.add(mat, P3.reshape(-1, 3), t, [[0, ta/2], [.14, ta/2], [0, tb/2], [.14, tb/2]],
                 np.hstack([tint(P3.reshape(-1, 3)), np.full((4, 1), .9)]))
    if sp.kind in ("off_ramp", "on_ramp"):
        for u in (-sp.w/2 + .35, sp.w/2 - .35):
            for t in np.arange(t0, sp.L - 2, 2.0):
                bar(t, t + 2, u - .07, u + .07)
        return
    land = lv.country if sp.city else None
    if sp.city and lv.closed and sp.sides == "street" and sp.w >= 6:      # signals, and one direction only: a crossing and a stop line behind it
        for u in np.arange(-sp.w/2 + .7, sp.w/2 - .4, 1.05):
            bar(t0 - 3.3, t0 - .7, u - .24, u + .24)
        bar(t0 + .5, t0 + .95, -sp.w/2 + .3, sp.w/2 - .3)
        return
    if sp.city and sp.w >= 6:                                  # where traffic keeps left, those who come out stand on the spur's own right
        bar(t0, t0 + .45, *((.1, sp.w/2 - .3) if land.near < 0 else (-sp.w/2 + .3, -.1)))
        from city import painted, up as high
        x = sp.rs[np.argmin(np.abs(sp.t - t0))]
        x = np.array([x[0], 0, x[1]])
        p, q = (sp.centre_at(t) for t in (t0 + 6.0, t0 + 1.2))
        p, q = (np.array([c[0], sp.height(c[None], np.array([t]))[0] + .022, c[1]]) - x*land.near*sp.w/4 for c, t in ((p, t0 + 6.0), (q, t0 + 1.2)))
        word, wide, long = land.words["stop"]
        painted(lv, over, word, p, p + (q - p)/np.linalg.norm(q - p)*long, -x*wide/2)
    else:
        bar(t0, t0 + .45, -sp.w/2 + .3, sp.w/2 - .3)
    if sp.w >= 6:
        for t in np.arange(t0 + 3, sp.L - 2, 6.0):
            bar(t, t + 3, -.07, .07)


def barrier(sp, bag, field, lv):
    """What closes the spur: a real barrier, or a wall of light."""
    A, B = sp.barrier_line()
    span = np.linalg.norm(B - A)
    x = (B - A)/span
    f = np.cross(x, up)
    f = f/np.linalg.norm(f)
    g2 = sp.forward[np.argmin(np.abs(sp.t - sp.block))]
    toward = -np.array([g2[0], 0, g2[1]])                 # faces the racing road
    if f @ toward < 0:
        f = -f
    col = lambda p: np.maximum(lv.tint(np.atleast_2d(p))[0], .25)
    kind = sp.barrier
    along = lambda step: [A + x*u for u in np.arange(step/2, span, step)]
    if kind == "forcefield":
        tall = 3.2
        n = max(2, int(span/.5) + 1)
        u = np.linspace(0, span, n)
        foot = A[None] + x[None]*u[:, None]
        P = np.stack([foot + up*.02, foot + up*tall], 1)
        Pq = P.reshape(-1, 3)
        U = np.stack([np.repeat(u[:, None], 2, 1), np.tile([0.0, 1.0], (n, 1))], -1).reshape(-1, 2)
        T = strip(P)
        field.add("field", Pq, np.concatenate([T, T[:, ::-1]]), U, np.ones((len(Pq), 3)))
        # a glowing line on the ground in front of it, and a post at each end that it seems to come from
        G = np.stack([foot + f*.05 + up*.03, foot + f*.9 + up*.03], 1)
        Gq = G.reshape(-1, 3)
        field.add("field", Gq, facing_up(Gq, strip(G)), np.stack([np.repeat(u[:, None], 2, 1), np.tile([0.0, .04], (n, 1))], -1).reshape(-1, 2), np.ones((len(Gq), 3)))
        for end in (A, B):
            box(bag, "post", end + up*1.7, x*.16, up*1.7, f*.16, col(end)*.5)
            box(field, "field", end + up*3.45, x*.2, up*.05, f*.2, (1, 1, 1))
        return
    if kind == "jersey":
        for k, p in enumerate(along(1.25)):
            c = (1, .16, .12) if k % 2 == 0 else (.95, .95, .92)
            box(bag, "post", p + up*.42, x*.58, up*.42, f*.28, np.array(c)*col(p))
            box(bag, "post", p + up*.9, x*.56, up*.06, f*.16, np.array(c)*col(p))
            if k % 2 == 1:
                box(bag, "glow_warn", p + up*1.02, x*.07, up*.07, f*.07, (1, 1, 1))
        sign_post(sp, bag, A + x*min(1.0, span/4) - f*.3, f, x, lv, "no_entry")
        return
    if kind == "boom":
        post = A - x*.1
        box(bag, "post", post + up*.55, x*.18, up*.55, f*.18, (.85, .85, .85)*col(post))
        arm = np.array([post + x*.2 + up*1.0, B + up*1.0])
        mid, half = arm.mean(0), (arm[1] - arm[0])/2
        box(bag, "stripes", mid, half, up*.06, f*.05, col(mid))
        box(bag, "glow_warn", arm[1] - x*.2 + up*.1, x*.06, up*.05, f*.06, (1, 1, 1))
        if sp.q.get("booth"):
            c = A - x*1.6 + f*.5
            box(bag, "parapet", c + up*1.25, x*.9, up*1.25, f*1.2, col(c))
            box(bag, "glow_warn", c + up*2.2 + f*1.22, x*.5, up*.08, f*.02, (1, 1, 1))
        return
    if kind == "fence":
        for p in along(2.2):
            box(bag, "stripes", p + up*.15, x*1.05, up*.15, f*.18, col(p))
            box(bag, "post", p + up*1.0 - x*1.05, x*.03, up*1.0, f*.03, col(p)*.9)
            panel(bag, "mesh" if lv.__class__.__name__ == "City" else "rail", p + up*1.1, x*1.05, up*.8, col(p))
        sign_post(sp, bag, A + x*.6 - f*.2, f, x, lv, "no_entry")
        return
    if kind == "cones":
        for k, p in enumerate(along(1.1)):
            for j, (w, y) in enumerate(((.2, .05), (.14, .25), (.09, .45), (.05, .62))):
                c = (1, .42, .06) if j != 2 else (.95, .95, .95)
                box(bag, "post", p + up*y, x*w, up*.1, f*w, np.array(c)*col(p))
        tape(bag, A, B, up*.62, col)
        return
    if kind == "tape":
        for p in [A + x*u for u in np.linspace(0, span, max(2, int(span/2.2) + 2))]:
            box(bag, "post", p + up*.5, x*.03, up*.5, f*.03, np.array((.85, .82, .75))*col(p))
        for h in (.55, .95):
            tape(bag, A, B, up*h, col)
        return
    if kind == "gate":
        wood = np.array((.62, .50, .36))
        for p in (A, B):
            box(bag, "post", p + up*.7, x*.1, up*.75, f*.1, wood*col(p))
        for h in (.35, .6, .85, 1.1):
            m = (A + B)/2 + up*h
            box(bag, "post", m, x*(span/2 - .1), up*.045, f*.03, wood*col(m))
        # a brace from low at the hinge to high at the latch
        a, b = A + x*.15 + up*.35, B - x*.15 + up*1.1
        m, d = (a + b)/2, (b - a)/2
        box(bag, "post", m, d, np.cross(f, unit(d))*.045, f*.03, wood*col(m))
        return
    if kind == "banners":                                  # printed boards on a row of stone blocks
        n = max(2, int(round(span/2.4)))
        for k in range(n):
            p = A + x*(k + .5)*span/n
            c = col(p)
            box(bag, "parapet" if "city" in str(type(lv)).lower() else "post", p + up*.17, x*(span/n/2 - .03), up*.17, f*.30, np.array((.66, .64, .60))*c)
            box(bag, "post", p + up*.72 - f*.02, x*(span/n/2 - .02), up*.40, f*.015, np.array((.3, .3, .3))*c)
            for way in (1, -1):
                X, j = np.cross(up, f*way)*(span/n/2 - .02), (sp.n*3 + k) % 8
                m = p + up*.72 + f*way*.03
                P = np.array([m - X - up*.40, m + X - up*.40, m + X + up*.40, m - X + up*.40])
                bag.add("adverts", P, [[0, 1, 2], [0, 2, 3]], [[0, (j + 1)/8], [1, (j + 1)/8], [1, j/8], [0, j/8]], np.repeat([c], 4, 0))
        return
    if kind in ("bales", "logs"):
        tone = np.array((.86, .74, .42)) if kind == "bales" else np.array((.42, .32, .22))
        for k, p in enumerate(along(1.2)):
            box(bag, "post", p + up*.24, x*.58, up*.24, f*.35, tone*col(p)*(1 - .08*(k % 2)))
            if k % 2 == 0:
                box(bag, "post", p + up*.72 + x*.3, x*.55, up*.24, f*.33, tone*col(p)*.95)
        return
    raise SystemExit(f"FAIL spur {sp.name}: no barrier called {kind!r}")


def tape(bag, A, B, lift, col):
    a, b = A + lift, B + lift
    m, d = (a + b)/2, (b - a)/2
    box(bag, "stripes", m, d, up*.04, np.cross(up, unit(d))*.006, col(m))


def sign_post(sp, bag, at, f, x, lv, face):
    c = np.maximum(lv.tint(at[None])[0], .25)
    box(bag, "post", at + up*1.1, x*.04, up*1.1, f*.04, c*.9)
    panel(bag, face, at + up*2.0 + f*.06, x*.38, up*.38, c, both="post")


def dress(sp, bag, lv):
    """What stands near an opening: a crash cushion and warning board at a gore, a stop sign where a side street comes out."""
    if sp.city and sp.sides == "street" and sp.w >= 6 and sp.q.get("lines") and not lv.closed:
        from city import plate
        t = sp.clear_t + .6
        c, j = sp.centre_at(t), int(np.argmin(np.abs(sp.t - t)))
        c = c - sp.rs[j]*lv.country.near*(sp.w/2 + 1.0)
        plate(lv, bag, "stop", np.array([c[0], sp.y0 + .15, c[1]]), np.array([sp.forward[j][0], 0, sp.forward[j][1]]), 2.3, .44)
    for s in ("left", "right"):
        if sp.gore.get(s):
            P, _, out = sp.sides_3d(s)
            X, o = P[0], out[0]
            g = sp.forward[np.argmin(np.abs(sp.t - sp.t_meet[s]))]
            g = np.array([g[0], 0, g[1]])
            into = -g                                          # faces the cars coming to it
            side_x = np.cross(up, into)
            c = X + g*1.6 + o*.9
            col = np.maximum(lv.tint(c[None])[0], .3)
            for k in range(4):                                 # a cushion of striped drums at the nose
                box(bag, "stripes", c + g*(k*.75) + up*.45, side_x*.35, up*.45, into*.35, col)
            box(bag, "glow_warn", c + up*1.0, side_x*.12, up*.06, into*.12, (1, 1, 1))
            b = c + g*4.5
            box(bag, "post", b + up*.8, side_x*.04, up*.8, into*.04, col*.9)
            panel(bag, "sign_left" if s == "right" else "sign_right", b + up*1.6 + into*.05, side_x*.7, up*.3, col)


FENCE = {"gate": "rail", "bales": "rail", "logs": "rail"}            # what lines a country spur, by its barrier; tape for the rest


def fences(sp, bag, lv):
    """A country spur is fenced along both sides, from the end of its corners to the barrier, and the fence runs on
    along the field's edge past each end of the barrier. Without it the barrier stands alone in open grass and looks
    as if a car could drive round it."""
    if sp.sides != "verge":
        return
    kind = sp.q.get("fence", FENCE.get(sp.barrier, "tape"))
    if kind == "none":
        return
    A, B = sp.barrier_line()
    ends = {"left": A, "right": B} if sp.down == "right" else {"left": B, "right": A}
    for s in ("left", "right"):
        P, tq, out = sp.sides_3d(s)
        start = sp.t_meet[s] + sp.tl[s] + .5
        keep = (tq >= start) & (tq < sp.block - .3)
        line = [p + o*STOP["verge"]*.9 for p, o in zip(P[keep], out[keep])] + [ends[s]]
        # and on along the edge of the field, away from the spur
        j = int(np.argmin(np.abs(sp.t - sp.block)))
        away = np.array([sp.rs[j][0], 0, sp.rs[j][1]])*(1 if s == "right" else -1)
        line += [ends[s] + away*d for d in np.arange(2.5, 12.6, 2.5)]
        Q = np.array(line)
        Q = Q[np.concatenate([[True], np.linalg.norm(np.diff(Q, axis=0), axis=1) > .4])]
        Q[:, 1] = lv.ground(Q[:, [0, 2]])
        posts(Q, bag, lv, kind)


def posts(Q, bag, lv, kind):
    """Posts along a line, about 2.4 m apart, with rails or tape between them."""
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q[:, [0, 2]], axis=0), axis=1))])
    at = np.linspace(0, d[-1], max(2, int(round(d[-1]/2.4)) + 1))
    P = np.stack([np.interp(at, d, Q[:, k]) for k in range(3)], 1)
    P[:, 1] = lv.ground(P[:, [0, 2]])
    col = np.maximum(lv.tint(P + up), .25)
    wood, stake = np.array((.60, .48, .34)), np.array((.85, .82, .75))
    for p, c in zip(P, col):
        if kind == "rail":
            box(bag, "post", p + up*.6, np.array([.07, 0, 0]), up*.65, np.array([0, 0, .07]), wood*c)
        else:
            box(bag, "post", p + up*.5, np.array([.025, 0, 0]), up*.5, np.array([0, 0, .025]), stake*c)
    for a, b, c in zip(P[:-1], P[1:], col):
        m, half = (a + b)/2, (b - a)/2
        side_ = np.cross(up, unit(half))
        if kind == "rail":
            for h in (.55, 1.0):
                box(bag, "post", m + up*h, half, up*.05, side_*.025, wood*c)
        else:
            for h in (.55, .95):
                box(bag, "stripes", m + up*h, half, up*.04, side_*.006, c)
