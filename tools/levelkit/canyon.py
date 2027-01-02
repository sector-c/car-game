"""A road along the rim of a desert canyon: a level plateau, and beside it walls that go down in steps of hard and soft rock."""
import math

import numpy as np

import bridges
from alpine import AROUND, FAR
from levelkit import grid_tris, nearest
from photos import toned
from textures import image, mix, noise, step
from valley import Valley

# One way down from the rim to the river: how far along it you are, and how deep. Short steps are cliffs, long ones are slopes.
STAIR = np.array([(0, 0), (.008, .045), (.045, .085), (.055, .15), (.12, .215), (.128, .26), (.165, .285), (.172, .325), (.21, .35), (.218, .395), (.26, .425), (.275, .56),
                  (.38, .655), (.66, .735), (.67, .78), (.80, .90), (.97, .985), (1, 1)]).T
# The first strip is the open ground of the plateau. Then the beds in the same order as above: depth at which each ends, its colour in the sun, and how much scree and scrub lies on it
BEDS = ((.02, None, 1), (.045, (176, 146, 114), .1), (.085, (150, 122, 92), .8), (.15, (184, 148, 112), .05), (.215, (146, 78, 52), .7), (.26, (168, 92, 60), .1), (.285, (140, 74, 50), .7), (.325, (172, 94, 62), .1),
        (.35, (138, 74, 50), .7), (.395, (166, 88, 58), .1), (.425, (134, 76, 52), .7), (.56, (176, 92, 60), .05), (.735, (128, 108, 80), .9), (.78, (122, 90, 66), .1), (.985, (88, 70, 62), .3), (1.01, (78, 84, 70), 0))
MESA = np.array([(0, 0), (.30, .16), (.62, .50), (.66, .72), (.74, .76), (.77, 1), (1, 1)]).T       # from the foot to the top of a flat-topped hill
EDGE = 18.0                                              # metres from the middle of the road within which the ground stays level


class Canyon(Valley):
    """`canyon` holds bearing (from the middle of the map to the far side), at (metres from the middle to the near rim), width and depth.

    `mesas` are flat-topped hills on the plateau: dict(bearing=, far=, width=, height=), seen from the middle of the map."""

    def _lookup(self, A, P, span, k=0):
        n = len(A)
        u, v = ((P[:, 0]/span + .37*k) % 1)*n, ((P[:, 1]/span + .61*k) % 1)*n
        i, j = u.astype(int) % n, v.astype(int) % n
        u, v = u - np.floor(u), v - np.floor(v)
        a, b = (i + 1) % n, (j + 1) % n
        return (A[j, i]*(1 - u) + A[j, a]*u)*(1 - v) + (A[b, i]*(1 - u) + A[b, a]*u)*v

    def _wild(self, P, d):
        """The land without the road: height of the plateau and of the canyon. d is the distance from the road."""
        q, s = self.spec["canyon"], self.seed + 300
        if not hasattr(self, "_maps"):
            r = self.route
            self.mid = (r.pos.min(0) + r.pos.max(0))[[0, 2]]/2
            self._maps = [noise(512, a, s + k, b) for k, (a, b) in enumerate(((.24, 2.8), (.16, 2.9), (.10, 2.3)))]
        b = math.radians(q["bearing"])
        way = np.array([math.sin(b), -math.cos(b)])
        big, side, small = self._maps
        far = (P - self.mid) @ way
        t = (far - q["at"] + 1100*(self._lookup(big, P, 9000) - .5)*np.clip((d - 120)/900, 0, 1))/q["width"]
        x = 1 - np.abs(2*t - 1)                          # 0 on both rims, 1 at the river
        inside = np.clip(x/.22, 0, 1)
        arms = 1 - np.abs(2*self._lookup(side, P, 9500, 1) - 1)        # side canyons, and between them ridges that end in buttes
        x = x + inside*(1.25*(arms**1.1 - .66) + .15*(self._lookup(small, P, 3000, 2) - .5) + .05*(self._lookup(small, P, 1100, 5) - .5))
        x = np.minimum(x, (d - EDGE - 26*self._lookup(small, P, 420, 3))/1900 + .010*step(d, EDGE, EDGE + 14))
        y = -q["depth"]*np.interp(np.clip(x, 0, 1), *STAIR)
        rise = 26*(self._lookup(big, P, 4100, 4) - .5)*np.clip((d - 200)/900, 0, 1)*np.clip(-x*6, 0, 1)
        hill = self._mesas(P, d)
        return np.where(hill > 0, np.maximum(y + rise, hill), y + rise)

    def _mesas(self, P, d):
        """Height of the flat-topped hills, 0 where there is none."""
        out = np.zeros(len(P))
        for k, m in enumerate(self.spec.get("mesas", [])):
            b = math.radians(m["bearing"])
            q = P - (self.mid + m["far"]*np.array([math.sin(b), -math.cos(b)]))
            away = np.hypot(*q.T)/(m["width"]/2)
            edge = .42*(self._lookup(self._maps[1], P, m["width"]*5, 6 + k) - .5) + .16*(self._lookup(self._maps[2], P, m["width"]*2, 7 + k) - .5)
            up = np.interp(np.clip((1.25 - away + edge)*1.15, 0, 1), *MESA)*np.clip((d - 120)/160, 0, 1)
            out = np.maximum(out, m["height"]*up)
        return out

    def _height(self, P):
        d, i = nearest(P, self.all.pos[:, [0, 2]])
        out, near = self._wild(P, d), d < 60
        if near.any():
            w = step(d[near], 24, 58)
            level = self._asked(P[near]) + self._rolling(P[near], d[near])
            out[near] = np.where(out[near] < -4, np.minimum(out[near], level), level*(1 - w) + out[near]*w)
        return bridges.carve(self, P, out), d, i

    def _mountains(self):
        if hasattr(self, "_far"):
            return self._far
        x = (np.arange(AROUND) - AROUND/2 + .5)*FAR
        X, Z = np.meshgrid(x + self.mid[0], x + self.mid[1])
        P = np.stack([X.ravel(), Z.ravel()], 1)
        F = self._height(P)[0].reshape(X.shape)
        out = np.hypot(X - np.clip(X, self.gx[0], self.gx[-1]), Z - np.clip(Z, self.gz[0], self.gz[-1]))
        self.cliffs = []
        return X, Z, F, out

    def _rim(self, x, z):
        return np.zeros(np.shape(x))

    # ------------------------------------------------------------ plants
    def _plant(self):
        """Nothing tall grows below the rim, only a little scrub on the slopes."""
        super()._plant()
        rng = np.random.default_rng(self.seed + 95)
        keep = [i[2] > -5 or (i[0] == "bush" and rng.random() < .5) for i in self.items]
        self.items = [i for i, good in zip(self.items, keep) if good]
        self.tree_xy = self.tree_xy[self.grid(self.H, self.tree_xy) > -5]
        # the edge itself stays open, so that the road looks out over the canyon
        b = math.radians(self.spec["canyon"]["bearing"])
        way = np.array([math.sin(b), -math.cos(b)])
        def rim(xz):
            return np.min([self.grid(self.H, xz + way*t) for t in (12, 25, 40, 55)], 0) < -20
        xz = np.array([(i[1], i[3]) for i in self.items])
        bare = rim(xz) & (rng.random(len(xz)) < .93)
        self.items = [i for i, off in zip(self.items, bare) if not off or i[0] in ("tuft", "bush")]
        left = np.array([(i[1], i[3]) for i in self.items if i[0] not in ("tuft", "bush")])
        self.tree_xy = left if len(left) else self.tree_xy[:0]

    far_rows = ()                                        # no walls of forest here

    # ------------------------------------------------------------ rock
    def ground_parts(self, Q, T, N):
        """Below the rim the ground takes the colours of its beds."""
        y = Q[T][..., 1].min(1)
        low = (y < -3.5) & ((np.abs(N[T][..., 1]).mean(1) < .80) | (y < -25))
        return [("grass", T[~low], Q[:, [0, 2]]), ("strata", T[low], self._beds(Q))]

    def _beds(self, Q):
        """Where each point lies in the picture of the beds. Hills start in the red beds and carry a pale cap."""
        deep = self.spec["canyon"]["depth"]
        cap = max([m["height"] for m in self.spec.get("mesas", [])], default=0)
        y = np.where(Q[:, 1] > 0, .05 + (cap - Q[:, 1])/max(cap, 1)*.34, np.clip(-Q[:, 1]/deep, .023, .998))
        y = np.where((Q[:, 1] > -4) & (Q[:, 1] < 13), .010, y)
        return np.stack([(Q[:, 0]*.8 + Q[:, 2]*.6)/620, y], 1)*[self.tile["strata"], self.tile["strata"]]

    tile = {**Valley.tile, "strata": 1.0}

    def _light(self, N, shade, P):
        """Sun and sky on the canyon's rock. The shaded side is blue and deep."""
        sun = np.clip(N @ np.array(self.sun), 0, 1)[:, None]*(1 - shade[:, None])
        sky = np.array([.25, .29, .40])*(.65 + .45*np.clip(N[:, 1:2], 0, 1))
        return (sky + np.array([1.02, .92, .78])*sun*1.05)*self.spec.get("canyon_light", .46)

    def meadow(self, P, c):
        low = P[:, 1] < -3.5
        c = super().meadow(P, c)
        if low.any() and not self.night:
            gz, gx = np.gradient(self.H, self.gz[1] - self.gz[0])
            n = np.stack([-self.grid(gx, P[low][:, [0, 2]]), np.ones(low.sum()), -self.grid(gz, P[low][:, [0, 2]])], 1)
            n /= np.linalg.norm(n, axis=1, keepdims=True)
            c, k = c.copy(), np.flatnonzero(low)
            steep = (n[:, 1] < .80) | (P[low][:, 1] < -25)
            k, n = k[steep], n[steep]
            c[k] = self._light(n, self._dark(P[k][:, [0, 2]]), P[k])
        return c

    def _dark(self, P):
        """Shadows that the walls throw on each other, from the far country's heights."""
        if not hasattr(self, "_cast"):
            X, Z, F, _ = self.country()
            n, flat = AROUND, self.sun[[0, 2]]/FAR
            v, u = np.mgrid[:n, :n].astype(float)
            s = np.zeros_like(F)
            for t in np.arange(30, 2200, 30.0):
                j, i = np.clip(np.round(v + flat[1]*t).astype(int), 0, n - 1), np.clip(np.round(u + flat[0]*t).astype(int), 0, n - 1)
                s = np.maximum(s, np.clip((F[j, i] - F - self.sun[1]*t)/14, 0, 1))
            self._cast = s
        return self.far_ground(P, self._cast)

    def mountains(self, g, seed):
        """The canyon and the plateau beyond it, finer near the road."""
        X, Z, F, out = self.country()
        gz, gx = np.gradient(F, FAR)
        N = np.stack([-gx, np.ones_like(F), -gz], -1)
        N /= np.linalg.norm(N, axis=2, keepdims=True)
        total, n = 0, AROUND
        mid = slice(n//2 - 130, n//2 + 130)
        core = np.zeros((n, n), bool)
        core[mid, mid] = True
        for k, q in enumerate((1, 2)):
            pick = slice(0, n, q)
            keep = out[pick, pick] <= 0
            m = keep.shape[0]
            inner = keep.copy()
            for ax in (0, 1):
                for way in (-1, 1):
                    inner &= np.roll(keep, way, ax)
            P = np.stack([X[pick, pick], F[pick, pick] - 5*keep - (2.5*k), Z[pick, pick]], -1).reshape(-1, 3)
            T = grid_tris(m, m)[:, ::-1]
            in_core = core[pick, pick].ravel()[T]
            T = T[~inner.ravel()[T].any(1) & (in_core.all(1) if q == 1 else ~in_core.all(1))]
            up = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])[:, 1].mean()
            T = T if up > 0 else T[:, ::-1]
            use = np.unique(T)
            new = np.full(len(P), -1)
            new[use] = np.arange(len(use))
            P, T, n_ = P[use], new[T], N[pick, pick].reshape(-1, 3)[use]
            C = np.sqrt(np.tile(self.spec["_night"]["moon"], (len(P), 1))) if self.night else self._light(n_, self._dark(P[:, [0, 2]]), P)
            C = np.clip(C, 0, 1)
            g.mesh(f"peaks_{k}", [dict(pos=P, tri=T, uv=self._beds(P), col=C, nrm=np.tile([0, 1.0, 0], (len(P), 1)), material=self._rock)])
            total += len(T)
        return total


def materials(g, spec, seed, m):
    """One tall picture of all the beds, from the rim at the top to the river."""
    w, h = 1024, 2048
    p = spec["palette"]
    y = (np.arange(h) + .5)/h
    grain = noise(w, .03, seed + 41, 1.5, h)
    wave = .006*(noise(w, .3, seed + 42, 2.2, h) - .5)
    ends = np.array([b[0] for b in BEDS])
    k = np.searchsorted(ends, np.clip(y[:, None] + wave + .002*(grain - .5), 0, 1))
    a = np.array([np.array(p["grass"]).mean(0)*1.35 if b[1] is None else b[1] for b in BEDS], float)[k]
    scree = np.array([b[2] for b in BEDS])[k]
    thin = np.interp(np.arange(h), np.arange(h), noise(8, .01, seed + 43, .6, h)[:, 0])[:, None]                     # single beds, dark and light
    a = a*(.74 + .46*thin*(1 - .7*scree) + .22*scree)[..., None]
    rock = np.tile(toned("rock_face", (1, 1, 1), 512, 1.25, .25), (4, 2, 1))
    a = a*(.35 + .65*rock)
    runs = noise(w, .05, seed + 44, 1.4, h//32).repeat(32, 0)                                                        # scree runs down
    a = a*(1 + .22*(runs - .5)*scree)[..., None]
    cracks = step(1 - np.abs(2*noise(w, .03, seed + 45, 1.2, 32).repeat(h//32, 0) - 1), .86, .98)
    a = a*(1 - .38*cracks*(1 - scree))[..., None]
    scrub = step(noise(w, .006, seed + 46, .2, h), .80, .90)*scree
    a = mix(a, np.array(p["leaf"]["bush"][0])*1.1, scrub*.75)
    return g.material("strata", image(a), rough=1)
