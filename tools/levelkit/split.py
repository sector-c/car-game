"""Where the race and a highway part: the highway runs on, and boards across it turn the race onto a loose road that starts on its shoulder.

Measured from a valley course. The highway keeps its width, its lines and its guardrails, and can be seen for 60 to 90 m past the
split. Nothing about it says that it ends. What closes it is a row of printed boards that follows the edge of the racing road straight
across it, about 25 m long, and goes on beside the loose road. The loose road begins outside the highway's own edge line.

A `highway` spur is laid along the racing road's own direction at `at`. So put `at` where the race starts to bend away, or with
`joins`, where it has finished bending in. The bend does the rest: after about 25 m the two roads have parted.
"""
import math

import numpy as np

from mesh import box, panel, strip
from route import STEP, beside, smooth, surface_height
from spurs import Spur, facing_up, smoothstep, unit

up = np.array([0, 1.0, 0])
BOARDS = 1.3                                             # metres from the racing road's edge to the row of boards
RAIL = .9                                                # and from the highway's edge to its guardrail
WEDGE = 8.0                                              # the gravel between the two roads ends where they are this far apart


class Highway(Spur):
    def __init__(self, n, q, lv):
        r = lv.route
        self.n, self.q, self.lv, self.kind, self.side = n, q, lv, q["kind"], q["side"]
        self.name = q.get("name", f"{self.kind}{n}")
        self.sign = -1 if self.side == "left" else 1
        self.joins = bool(q.get("joins"))
        self.from_ = float(q["at"])
        k = int(np.clip(round(self.from_/STEP), 0, r.n - 1))
        self.w = float(q["width"]) if "width" in q["_asked"] else float(r.width[k]) - .1
        self.L, self.barrier, self.sides, self.surface, self.city = float(q["length"]), q["barrier"], q["sides"], q["surface"], False
        way = -1 if self.joins else 1                     # along the racing road, towards the split
        f = r.forward[k][[0, 2]]*way
        start = r.pos[k][[0, 2]]
        # along the highway's middle: straight until it is clear of the race, then with its own bend
        u = np.arange(0, self.L + 90, 1.0)
        e = self._out(start + f*u[:, None], k, way)
        past = np.flatnonzero(e < 0)
        t0 = float(u[past[-1]] + 1 if len(past) else 0)    # where its middle leaves the racing road
        self.parts = len(past) > 0 and t0 < 80
        t = np.concatenate([np.arange(-t0, 0), np.arange(0, self.L + .5, 1.0)])
        h0 = math.atan2(f[0], -f[1])
        calm = 25.0
        h = h0 + math.radians(q.get("bend", 0))*smoothstep((t - calm)/max(self.L - calm, 1))
        c = np.zeros((len(t), 2))
        c[0] = start
        for i in range(1, len(t)):
            mid = (h[i] + h[i - 1])/2
            c[i] = c[i - 1] + np.array([math.sin(mid), -math.cos(mid)])*(t[i] - t[i - 1])
        self.t, self.h, self.c, self.t0 = t, h, c, t0
        self.rs, self.forward = np.stack([np.cos(h), np.sin(h)], 1), np.stack([np.sin(h), -np.cos(h)], 1)
        self.edges = {"left": c - self.rs*self.w/2, "right": c + self.rs*self.w/2}
        # the edge next to the loose road, and the other one
        self.near = "right" if (self.side == "left") == (way > 0) else "left"
        self.far = "left" if self.near == "right" else "right"
        self.down = self.near if way > 0 else self.far
        self.rise = 0.0
        self.t_meet, self.mouth_s, self.cross, self.outline = {}, {}, {}, {}
        self.tl, self.fans, self.gore = {"left": 0.0, "right": 0.0}, {"left": None, "right": None}, {"left": False, "right": False}
        for s in ("left", "right"):
            e = self._out(self.edges[s], k, way)
            j = int(np.flatnonzero(e < 0)[-1]) if (e < 0).any() else 0
            j = min(j, len(t) - 2)
            tx = t[j] + np.clip(-e[j]/max(e[j + 1] - e[j], 1e-6), 0, 1)
            self.t_meet[s] = float(tx)
            i, ahead, _ = beside(self.edge_at(s, tx), r)
            self.cross[s] = float(i[0]*STEP + ahead[0])
            tt = t[t > tx]
            self.outline[s] = np.concatenate([self.edge_at(s, tx)[None], self.edge_at(s, tt)]), np.concatenate([[tx], tt])
            self.gap_e = e if s == self.near else getattr(self, "gap_e", None)
        wide = np.flatnonzero((t > self.t_meet[self.near]) & (self.gap_e > WEDGE))
        self.wedge_t = float(t[wide[0]]) if len(wide) else self.L*.6
        i, ahead, _ = beside(self.edge_at(self.near, self.wedge_t), r)
        self.mouth_s = {self.far: self.cross[self.far], self.near: float(i[0]*STEP + ahead[0])}
        self.s_lo, self.s_hi = sorted(self.mouth_s.values())
        # as the other spurs have it: the place and the angle at which the middle leaves the racing road
        i, ahead, _ = beside(c[int(round(t0))][None], r)
        self.k, self.at = int(i[0]), float(i[0]*STEP + ahead[0])
        self.a = math.acos(float(np.clip(r.forward[self.k][[0, 2]] @ self.forward[int(round(t0))], -1, 1)))
        q["angle"] = round(math.degrees(self.a), 1)
        self.half = r.width[self.k]/2
        self.O, self.y0 = c[int(round(t0))], float(r.pos[self.k, 1])
        # how far along the highway a car can get that slides along the boards
        e = self._out(self.edges[self.near], k, way)
        self.block = float(t[np.flatnonzero(e < BOARDS + .4)[-1]]) + 2.5
        self.clear_t = self.t_meet[self.near] + 1.5
        self.profile_y = None

    def _out(self, P, k, way):
        """Metres past the racing road's edge, asked only of the stretch that the split is on."""
        r = self.lv.route
        idx = np.unique(np.clip(k + way*np.arange(-4, 90), 0, r.n - 1))
        c = r.pos[idx][:, [0, 2]]
        j = idx[((P[:, None] - c[None])**2).sum(2).argmin(1)]
        v = P - r.pos[j][:, [0, 2]]
        o = (v*r.right[j][:, [0, 2]]).sum(1)
        return self.sign*o - r.width[j]/2

    # ------------------------------------------------------------ ground
    def profile(self, t):
        return None

    def grade(self, natural):
        """The highway's own heights: on from the racing road with its slope, then settling to the ground that it crosses, never steep."""
        r = self.lv.route
        on = self.t <= 0
        y = np.where(on, surface_height(self.c, r), 0)
        rise = self.q.get("rise")                         # asked for, or as the ground goes
        g = smooth(natural(self.c), 60) if rise is None else y[on][-1] + rise*smoothstep(self.t/self.L)
        j = int(np.flatnonzero(on)[-1])
        slope = float(np.clip((y[j] - y[max(j - 14, 0)])/min(14, max(j, 1)), -.07, .07))
        for i in range(j + 1, len(y)):
            want = np.clip((g[min(i + 30, len(g) - 1)] - y[i - 1])/45, -.06, .06)
            slope += np.clip(want - slope, -.0024, .0024)
            y[i] = y[i - 1] + slope
        self.profile_y = y

    def carve(self, P, H, natural):
        """Cuts and fills the ground for the highway."""
        if self.profile_y is None:
            self.grade(natural)
        lo, hi = self.c.min(0) - 34, self.c.max(0) + 34
        k = np.flatnonzero(((P > lo) & (P < hi)).all(1))
        if not len(k):
            return H
        H = H.copy()
        for a in range(0, len(k), 4000):
            b = k[a:a + 4000]
            d = np.sqrt(((P[b, None] - self.c[None])**2).sum(2))
            j = d.argmin(1)
            e = self.out_of_road(P[b])
            w = (1 - smoothstep((d.min(1) - self.w/2 - 3)/22))*smoothstep((e - .5)/9)
            H[b] = H[b]*(1 - w) + self.profile_y[j]*w
        return H

    def discs(self, margin):
        c, rad = super().discs(margin)
        return c, rad + 2.6

    # ------------------------------------------------------------ what closes it
    def boards_line(self, step=1.0):
        """The row of boards: beside the racing road, from the highway's far guardrail to past the gravel between the roads."""
        r = self.lv.route
        a, b = self.cross[self.far], self.mouth_s[self.near]
        way = np.sign(b - a)
        s = np.arange(a - way*1.0, b + way*10.0, way*step)
        P = r.at(s, self.sign*(np.interp(s, r.s, r.width)/2 + BOARDS))
        return s, P

    def barrier_line(self):
        s, P = self.boards_line()
        on = np.abs(s - self.cross[self.far]) < abs(self.cross[self.near] - self.cross[self.far]) + 6
        A, B = P[on][0], P[on][-1]
        return (A, B) if self.down == self.near else (B, A)

    def stop_walls(self):
        """One wall along the boards, tied into the racing road's own walls at both ends."""
        lv, r = self.lv, self.lv.route
        s, P = self.boards_line()
        way = np.sign(s[-1] - s[0])
        reach = lambda x: min(lv.stop[self.side][k := int(np.clip(round(x/STEP), 0, r.n - 1))], lv.room[self.side][k])
        ends = [r.at(x, self.sign*(np.interp(x, r.s, r.width)/2 + reach(x))) for x in (s[0] - way*9, s[0] - way*2, s[-1] + way*2, s[-1] + way*9)]
        foot = np.concatenate([ends[:2], P, ends[2:]])
        return [np.stack([foot - up*1.5, foot + up*3.0], 1)]

    def past(self, P, near_t, dist):
        """Places on the highway behind the boards."""
        return (self.out_of_road(P) > BOARDS + 1.2) & (dist < self.w/2) & (near_t > -self.t0)

    def checks(self):
        r, bad = self.lv.route, []
        if not self.parts:
            bad.append(f"the race does not bend away from it within 80 m of {self.from_:.0f} m, so pick another place or side")
        k = np.flatnonzero(self.lv.surface[1:] != self.lv.surface[:-1]) + 1
        if self.parts and not (np.abs(k*STEP - self.at) < 9).any():
            bad.append(f"the surface should change at {self.at:.0f} m")
        return bad

    # ------------------------------------------------------------ what it looks like
    def build(self, road, side, over, lv, tint):
        """Gravel between the roads, painted lines from the racing road on, guardrails, and the boards."""
        self.gravel(side, lv)
        self.paint(over, lv)
        self.rails(side, lv)
        self.boards(side, lv)

    def gravel_rows(self):
        r = self.lv.route
        t = np.arange(self.t_meet[self.near], self.wedge_t + 3, 1.0)
        p = self.edge_at(self.near, t)
        i, ahead, _ = beside(p, r)
        m = r.at(i*STEP + ahead, self.sign*(r.width[i]/2 - .05))[:, [0, 2]]
        R = m[:, None] + (p - m)[:, None]*np.linspace(0, 1, 5)[None, :, None]
        y = self.height(R.reshape(-1, 2), np.repeat(t, 5)).reshape(R.shape[:2]) + .012
        return np.dstack([R[..., 0], y, R[..., 1]])

    def gravel(self, bag, lv):
        G = self.gravel_rows()
        Q = G.reshape(-1, 3)
        bag.add("sand", Q, facing_up(Q, strip(G)), Q[:, [0, 2]]/lv.tile["sand"], lv.tint(Q))

    def paint(self, over, lv):
        r = lv.route
        tone = lambda Q: lv.tint(Q)
        def line(mat, t, u, w):
            c, x = self.centre_at(t), np.stack([np.interp(t, self.t, self.rs[:, k]) for k in (0, 1)], 1)
            W = np.stack([c + x*(u - w), c + x*(u + w)], 1)
            i, _, o = beside(W.reshape(-1, 2), r)
            crown = np.clip(1 - np.abs(o)/(r.width[i]/2), 0, 1)*.05
            y = self.height(W.reshape(-1, 2), np.repeat(t, 2)) + crown + .018
            W = np.dstack([W[..., 0], y.reshape(-1, 2), W[..., 1]])
            Q = W.reshape(-1, 3)
            over.add(mat, Q, facing_up(Q, strip(W)), np.stack([np.tile([0, .14], (len(t), 1)), np.repeat(t[:, None]/2, 2, 1)], -1), np.hstack([tone(Q), np.full((len(Q), 1), .9)]))
        whole = np.arange(-self.t0, self.L - 1, 2.0)
        for u in (-self.w/2 + .3, self.w/2 - .3):
            line("paint", whole, u, .055)
        mid = "paint_yellow" if lv.spec.get("yellow_line") else "paint"
        solid = self.t_meet[self.near] + 12
        for u in (-.11, .11) if mid == "paint_yellow" else (0,):
            line(mid, np.append(whole[whole < solid], solid), u, .05 if u else .07)
        for t in np.arange(solid + 4, self.L - 4, 7.0):
            line(mid, np.array([t, t + 1.5, t + 3]), 0, .06)

    def rails(self, bag, lv):
        """Steel guardrails along both edges, open only where the racing road runs."""
        for s in ("left", "right"):
            t = np.arange(self.t_meet[s] - (2 if s == self.far else 0), self.L - 1, 2.0)
            j = np.searchsorted(self.t, t).clip(0, len(self.t) - 1)
            x = self.rs[j]*(1 if s == "right" else -1)
            foot = self.edge_at(s, t) + x*RAIL
            keep = self.out_of_road(foot) > BOARDS + .3
            t, x, foot = t[keep], x[keep], foot[keep]
            if len(t) < 2:
                continue
            e = np.column_stack([foot[:, 0], self.height(foot, t), foot[:, 1]])
            x = np.column_stack([x[:, 0], 0*t, x[:, 1]])
            ring = [(0, .78), (-.05, .66), (.02, .58), (-.05, .48), (0, .38)]
            P = np.stack([e + x*o + up*y for o, y in ring], 1)
            U = np.stack([np.repeat(t[:, None]/4, 5, 1), np.tile(np.linspace(0, 1, 5), (len(t), 1))], -1)
            bag.add("rail", P, strip(P, 1 if s == "right" else -1), U, np.repeat(lv.tint(e), 5, 0)*.9)
            for p, o, c in zip(e, x, lv.tint(e)):
                box(bag, "post", p + o*.10 + up*.32, o*.06, up*.40, np.cross(up, o)*.06, c*.9)

    def boards(self, bag, lv):
        s, P = self.boards_line(.25)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        n = max(2, int(round(d[-1]/2.4)))
        at = np.linspace(0, d[-1], n + 1)
        E = np.stack([np.interp(at, d, P[:, k]) for k in range(3)], 1)
        E[:, 1] = self.height(E[:, [0, 2]])
        facing = -self.sign*lv.route.right[int(np.clip(round(self.at/STEP), 0, lv.route.n - 1))]                     # towards the racing road
        for k in range(n):
            a, b = E[k], E[k + 1]
            p, x = (a + b)/2, unit(b - a)
            f = np.cross(x, up)
            f = unit(f if f @ facing > 0 else -f)
            long = np.linalg.norm(b - a)/2
            c = np.maximum(lv.tint(p[None])[0], .25)
            box(bag, "post", p + up*.17, x*(long - .03), up*.17, f*.30, np.array((.66, .64, .60))*c)
            box(bag, "post", p + up*.72, x*(long - .02), up*.40, f*.02, np.array((.3, .3, .3))*c)
            for way in (1, -1):
                X, j = np.cross(up, f*way)*(long - .02), (self.n*3 + k) % 8
                m = p + up*.72 + f*way*.035
                Q = np.array([m - X - up*.40, m + X - up*.40, m + X + up*.40, m - X + up*.40])
                bag.add("adverts", Q, [[0, 1, 2], [0, 2, 3]], [[0, (j + 1)/8], [1, (j + 1)/8], [1, j/8], [0, j/8]], np.repeat([c], 4, 0))
            if k % 4 == 1:
                box(bag, "glow_warn", p + up*1.16, x*.05, up*.05, f*.05, (1, 1, 1))
        if self.joins:
            return
        # arrow boards behind the row, square to the cars that come down the highway
        g = self.forward[int(round(self.t0))]
        g = np.array([g[0], 0, g[1]])
        right = np.cross(g, up)
        arrow = "sign_right" if self.side == "left" else "sign_left"
        for u in (-.30, 0, .30):
            foot = self.centre_at(0) + self.rs[int(round(self.t0))]*(u*self.w)
            ahead = np.arange(-self.t0, self.L*.5, .5)
            line = self.centre_at(ahead) + self.rs[int(round(self.t0))]*(u*self.w)
            j = int(np.argmax(self.out_of_road(line) > BOARDS + 1.1))
            foot = line[j]
            q = np.array([foot[0], self.height(foot[None], ahead[j:j + 1])[0], foot[1]])
            c = np.maximum(lv.tint(q[None])[0], .3)
            for side in (-.6, .6):
                box(bag, "post", q + right*side + up*.9, right*.04, up*.9, g*.04, c*.8)
            panel(bag, arrow, q + up*1.72 - g*.06, right*.95, up*.475, c)
