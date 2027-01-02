"""Valleys between great rock walls: cliffs as landmarks, tall trees in groups with clearings, and sharp tree shadows across the road."""
import math

import numpy as np
from PIL import Image

import shadow
import textures as tx
from alpine import AROUND, FAR, SIDES as ALPINE_SIDES, Alpine
from levelkit import CELL, STEP, grid_tris, nearest
from mesh import strip
from photos import load, toned
from textures import image, mix, noise, step

SIDES = {
    **ALPINE_SIDES,
    "runoff": dict(pts=[(0, 0), (.35, .02), (.9, -.02), (3.2, -.05), (6.6, 0), (9.2, .12), (10.8, .5)],
                   mats=["shoulder", "sand", "sand", "sand", "sand", "grass"], slope=.06, stop=8.6),
}
STYLES = ("granite", "layered")
TALL = {"pine": 24.0, "conifer": 11.8}                  # how tall the kinds are at scale 1. All others are about 8.7 m.
KEEP = 9.0                                              # metres beside the road where the shadow pictures take over from the soft shade


class Valley(Alpine):
    sides = SIDES
    tile = {**Alpine.tile, "sand": 3.2}
    far_rows = ((58, 22), (84, 27))
    crown, tree_room = (8.0, 23.0), 4.4

    def _height(self, P):
        H, d, i = super()._height(P)
        for sp in self.spurs:
            if sp.kind == "highway":
                H = sp.carve(P, H, lambda Q: super(Valley, self)._height(Q)[0])
        return H, d, i

    def _density(self, P, e):
        """Groups with clearings between them, thickest 6 to 25 m from the road."""
        if not hasattr(self, "_groups"):
            self._groups = noise(256, .22, self.seed + 91, 1.7)
        at = lambda span, k: self._groups[((P[:, 1]/span + k)*256).astype(int) % 256, ((P[:, 0]/span + k)*256).astype(int) % 256]
        group = step(.7*at(260, .1) + .3*at(90, .6), .44, .60)
        return (.03 + .97*group)*np.where(e < 6, .24, np.where(e < 28, .42, np.where(e < 55, .24, .16)))

    def _plant(self):
        super()._plant()
        rng, out = np.random.default_rng(self.seed + 92), []
        for it in self.items:                            # young trees among the old ones
            kind = it[0].split("_")[0]
            if kind in TALL or kind in ("juniper", "pinyon"):
                big = rng.random()
                size = {"pine": .52 + .74*big**.8, "juniper": .34 + .42*big, "pinyon": .42 + .48*big, "conifer": (.45 + 1.25*big**1.3)*self.spec.get("spruce", 1)}[kind]
                it = (*it[:5], size)
            out.append(it)
        self.items = out + self._slopes(rng)

    def _slopes(self, rng):
        """Trees on the nearest slopes of the far country, where a painted wood would look flat."""
        X, Z, F, out = self.country()
        kinds, share = zip(*self.spec["mix"].items())
        near = np.argwhere((out > 15) & (out < 420))
        P = near[rng.random(len(near)) < self.spec.get("slope_trees", 1.0)*.95]
        at = np.stack([X[P[:, 0], P[:, 1]], Z[P[:, 0], P[:, 1]]], 1) + rng.uniform(-FAR/2, FAR/2, (len(P), 2))
        y, steep = self.far_ground(at), self.far_ground(at, self._lean)
        good = (steep < 1.15) & (y < self.spec["treeline"] + rng.normal(0, 40, len(at))) & (rng.random(len(at)) < 1.5*self.spec.get("woods", .4) + .05)
        for c in self.cliffs:
            good &= c.outside(at) > 4
        pick = rng.choice(len(kinds), len(at), p=np.array(share, float)/sum(share))
        return [(f"{kinds[k]}_card{rng.integers(2)}", q[0], h - .8, q[1], rng.random()*6.28, rng.uniform(.8, 1.25)*(1.5 if kinds[k] == "conifer" else 1))
                for q, h, k, ok in zip(at, y, pick, good) if ok]

    # ------------------------------------------------------------ the far country
    def country(self):
        if not hasattr(self, "_far"):
            self._far = self._mountains()
            gz, gx = np.gradient(self._far[2], FAR)
            self._lean = np.hypot(gx, gz)
        return self._far

    def far_ground(self, P, A=None):
        X, Z, F, _ = self.country()
        A = F if A is None else A
        u, v = np.clip((P[:, 0] - X[0, 0])/FAR, 0, AROUND - 1.001), np.clip((P[:, 1] - Z[0, 0])/FAR, 0, AROUND - 1.001)
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        return (A[j, i]*(1 - u) + A[j, i + 1]*u)*(1 - v) + (A[j + 1, i]*(1 - u) + A[j + 1, i + 1]*u)*v

    def _mountains(self):
        """The heights of an alpine level, with a wooded skirt of fallen rock at the foot of every cliff."""
        if hasattr(self, "_far"):
            return self._far
        X, Z, F, out = super()._mountains()
        self.cliffs = [Cliff(self, c, k) for k, c in enumerate(self.spec.get("cliffs", []))]
        flat = np.stack([X.ravel(), Z.ravel()], 1)
        grow = step(out, 0, 260)
        for c in self.cliffs:
            e = np.maximum(c.outside(flat), 0).reshape(X.shape)
            c.base = float(np.percentile(F[e < 30], 25)) if (e < 30).any() else 0.0
            skirt = c.base + c.skirt*c.tall*(1 - np.clip(e/(c.skirt*c.tall*2.1), 0, 1))**1.25
            F = np.where(grow > 0, np.maximum(F, F*(1 - grow) + skirt*grow), F)
        return X, Z, F, out

    def mountains(self, g, seed):
        return super().mountains(g, seed) + sum(c.build(g, k) for k, c in enumerate(self.cliffs))

    def sight(self, reach=34):
        """Share of the road from which the first cliff stands ahead, not hidden by hills or trees."""
        if not self.spec.get("cliffs"):
            return 0
        self.country()
        c, r = self.cliffs[0], self.route
        i = np.arange(0, r.n, 5)
        eye = r.pos[i] + [0, 1.2, 0]
        top = np.array([c.at[0], c.base + c.tall*.72, c.at[1]])
        way = top - eye
        far = np.hypot(way[:, 0], way[:, 2])
        ahead = (way*r.forward[i]).sum(1)/np.maximum(far, 1) > math.cos(math.radians(reach))
        hidden = np.zeros(len(i), bool)
        for t in np.arange(8, 620, 6.0):
            q = eye + way*(t/far)[:, None]
            g = self.grid(self.H, q[:, [0, 2]])
            inside = (q[:, 0] > self.gx[0]) & (q[:, 0] < self.gx[-1]) & (q[:, 2] > self.gz[0]) & (q[:, 2] < self.gz[-1])
            hidden |= inside & ((g > q[:, 1]) | ((self.grid(self.cover, q[:, [0, 2]]) > .75) & (g + 17 > q[:, 1])))
        return float((ahead & ~hidden).mean())

    # ------------------------------------------------------------ light
    def shade(self, P, leafy=False):
        """Close to the road the tree shadows are drawn sharp, so the soft ones stay out of it."""
        s = super().shade(P, leafy)
        if self.night:
            return s
        P = np.asarray(P, float)
        d, i = nearest(P[:, [0, 2]], self.all.pos[:, [0, 2]])
        return s*(.22 + .78*np.clip((d - self.all.width[i]/2 - 4)/8, 0, 1))

    def casters(self):
        """Every tree near the road as a flat jagged outline that stands square to the sun."""
        rng, flat = np.random.default_rng(self.seed + 93), self.sun[[0, 2]]/np.hypot(self.sun[0], self.sun[2])
        side, out = np.array([-flat[1], 0, flat[0]]), []
        trees = [i for i in self.items if i[0].split("_")[0] not in ("tuft", "bush")]
        d = nearest(np.array([(i[1], i[3]) for i in trees]), self.all.pos[:, [0, 2]])[0]
        for it, far in zip(trees, d):
            if far > 62:
                continue
            kind = it[0].split("_")[0]
            foot, tall = np.array(it[1:4]), TALL.get(kind, 8.7)*it[5]
            out.append(_outline(kind, tall, rng) @ np.array([side, [0, 1, 0]]) + foot)
        return np.concatenate(out) if out else np.zeros((0, 3, 3))

    def shadows(self, g, tris, n, a, b, strength):
        """The shadow picture of one chunk, laid over the road and the first metres of both roadsides."""
        r, i = self.route, self.rows(a, b)
        half = r.width[i].min()/2
        over = 5.0
        shade = shadow.cast(self, tris, a, b, -1 - over/half, 1 + over/half)
        if self.name == "main" and self.tunnels:          # no tree throws a shadow into a tunnel
            shade[self.tube[np.minimum(((a + (np.arange(len(shade)) + .5)/shadow.PER_M)/STEP).round().astype(int), r.n - 1)]] = 0
        self.shaded = getattr(self, "shaded", []) + [float((shade[:, shade.shape[1]//4:-shade.shape[1]//4] > 128).mean())]
        if shade.max() < 20:
            return 0
        im = np.zeros((*shade.shape, 4), "u1")
        im[..., :3] = (9, 12, 20)
        im[..., 3] = shade*strength
        mat = g.material(f"overlay_canopy_{n:02d}", Image.fromarray(im), alpha="BLEND")
        mid, _ = self.road_strip(i, across=4, lift=.024)
        rows, cols = [], []
        for side, sign in (("left", -1), ("right", 1)):
            off, h = self.prof[side]
            P, U = [], []
            for o in (.35, .9, 2.0, 3.4, 4.9):
                o = np.minimum(o, off[i, 5])
                q = self._edge[side][i] + r.right[i]*(sign*o)[:, None]
                q[:, 1] = self._edge[side][i, 1] + np.array([np.interp(x, off[k], h[k]) for x, k in zip(o, i)]) + .05
                P.append(q), U.append(sign*(r.width[i]/2 + o))
            rows.append(P), cols.append(U)
        P = np.stack(rows[0][::-1] + [mid[:, k] for k in range(5)] + rows[1], 1)
        u = np.stack(cols[0][::-1] + [r.width[i]/2*k for k in (-1, -.5, 0, .5, 1)] + cols[1], 1)
        # the picture is a share of the half width that each place has
        u = (u/(r.width[i]/2)[:, None]/(1 + over/half) + 1)/2
        v = np.repeat(((r.s[i] - a)/(b - a))[:, None], P.shape[1], 1)
        T = strip(P)
        cut = (self.cut["left"] | self.cut["right"])[i]
        T = T[~cut[T//P.shape[1]].any(1) | ((T % P.shape[1] >= 5) & (T % P.shape[1] < 10)).all(1)]
        g.mesh(f"overlay_shadow_{n:02d}", [dict(pos=P.reshape(-1, 3), tri=T, uv=np.stack([np.clip(u, .002, .998), np.clip(v, .001, .999)], -1).reshape(-1, 2), material=mat)])
        return len(T)


def _outline(kind, tall, rng):
    """Triangles of a tree's outline, flat, as (across, up)."""
    t, w = [], tall*.011 + .05
    t += [[(-w, 0), (w, 0), (w*.3, tall)], [(-w, 0), (w*.3, tall), (-w*.3, tall)]]
    if kind in TALL:
        foot, reach, n = (.40, tall*.15, 13) if kind == "pine" else (.10, tall*.23, 12)
        for k in range(n):
            f = k/(n - 1)
            y = tall*(foot + (.96 - foot)*f)
            r = reach*(min(1, .55 + 1.6*f) if kind == "pine" else 1)*(1 - f)**.75 + .25
            for s in (-1, 1):
                if rng.random() < .12:
                    continue
                q, lift = r*rng.uniform(.65, 1.15), (.10 if kind == "pine" else -.22)*r
                t.append([(0, y + .07*tall), (0, y - .015*tall), (s*q, y + lift + rng.uniform(-.02, .02)*tall)])
    else:
        for _ in range(26):
            a, q = rng.uniform(0, 6.28), math.sqrt(rng.random())
            c = np.array([math.cos(a)*q*tall*.34, tall*.64 + math.sin(a)*q*tall*.27])
            s, m = tall*rng.uniform(.06, .13), rng.uniform(0, 6.28)
            t.append([c + s*np.array([math.cos(m + k*2.1), math.sin(m + k*2.1)]) for k in range(3)])
    return np.array(t, float)


# ---------------------------------------------------------------- cliffs
class Cliff:
    """One great rock: a sheer face on one side, a wooded back that sinks into the hills, and its light painted in."""

    def __init__(self, lv, c, k):
        self.lv, self.seed = lv, lv.seed*7 + 400 + 31*k + c.get("seed", 0)
        b = math.radians(c["bearing"])
        self.at = np.array([lv.mid[0] + math.sin(b)*c["far"], lv.mid[1] - math.cos(b)*c["far"]])
        self.wide, self.deep, self.tall = c["width"]/2, c.get("depth", c["width"]*.8)/2, c["height"]
        f = math.radians(c.get("face", c["bearing"] + 180))                  # the sheer side looks this way
        self.front = np.array([math.sin(f), -math.cos(f)])
        self.side = np.array([-self.front[1], self.front[0]])
        self.style, self.skirt = c.get("style", lv.spec.get("cliff", "granite")), c.get("skirt", .22)
        self.base = 0.0

    def outside(self, P):
        """Roughly how many metres a place lies outside the foot of the rock."""
        v = P - self.at
        x, y = v @ self.side/self.wide, v @ self.front/self.deep
        q = (np.abs(x)**2.6 + np.abs(y)**2.6)**(1/2.6)
        return (q - 1)*np.hypot(*v.T)/np.maximum(q, .05)

    def shape(self, a, z):
        """Points for the angles a, 0 on the face, and heights z, 0 to 1."""
        ring = lambda span, k: np.append(q := noise(512, span, self.seed + k, 2.2, 4)[0], q[0])
        N = lambda span, k: np.interp(a/(2*math.pi)*512 % 512, np.arange(513), ring(span, k))
        face = np.clip(.5 + .75*np.cos(a), 0, 1)
        plan = (np.abs(np.sin(a))**2.6 + np.abs(np.cos(a))**2.6)**(-1/2.6)
        if self.style == "granite":                       # sheer, hardly any ledge, rounded on top
            steep, soft = 16*face + 1.4*(1 - face), 2.0*face + 1.15*(1 - face)
            r = np.clip(1 - z**steep, 0, 1)**(1/soft)
            slab = np.clip(1.15 - z*(.55 + .9*N(.13, 5)), 0, .10)                      # thinner slabs lean against the foot of the wall
            r = r*(1 + slab*face - .07*face*z)
            rib = .20*(step(N(.20, 3), .25, .75) - .5) + .035*(N(.05, 4) - .5)          # a few broad faces that turn away from each other
        else:                                             # beds of hard rock stand as walls, soft ones as slopes between them
            dip = np.clip(z + (.07*np.sin(a*1.0 + self.seed) + .10*(N(.25, 6) - .5))*np.sin(math.pi*z), 0, 1)        # the beds are not level
            wall = np.interp(dip, [0, .07, .30, .42, .66, .73, .90, .95, 1], [1, .92, .84, .58, .50, .36, .28, .16, 0])
            r = wall*face + (1 - z)**.9*(1 - face)
            rib = .26*(N(.16, 3) - .5) + .08*(N(.05, 4) - .5)
        r = r*(1 + rib)*plan
        x, y = np.sin(a)*r, np.cos(a)*r
        # the top is a plane that leans, with swells: by place, not by angle, so that no creases run to the middle
        bumps = noise(128, .5, self.seed + 1, 2.4)
        at = lambda k: bumps[(y*26 + 64 + k).astype(int) % 128, (x*26 + 64 + k).astype(int) % 128]
        soft_ = (at(0) + at(1) + at(2) + at(-1))/4
        turn = 1 if self.seed % 2 else -1
        h = z*self.tall*(.90 + .13*turn*np.clip(x, -1.2, 1.2) - .24*soft_ + .04*y)
        p = self.at + (x*self.wide)[..., None]*self.side + (y*self.deep)[..., None]*self.front
        return np.stack([p[..., 0], self.base - .06*self.tall + h*1.06, p[..., 1]], -1), face

    def _grid(self, rows, cols):
        # twice as many columns on the face as at the back
        t = np.linspace(-1, 1, cols)
        a = math.pi*np.sign(t)*(.45*np.abs(t) + .55*np.abs(t)**2.4)
        z = 1 - (1 - np.linspace(0, 1, rows))**(1.9 if self.style == "granite" else 1.15)
        return np.meshgrid(a, z)

    def build(self, g, k):
        lv, big = self.lv, self.tall*self.wide > 120000
        w, h = (2560, 1280) if big else (1536, 768)
        a, z = self._grid(h, w)
        P, face = (q.astype("f4") for q in self.shape(a, z))
        g.mesh(f"cliff_{k}", [self._mesh(g.material(f"cliff_{k}", self._picture(P, face, z), rough=1), big)])
        return self.count

    def _mesh(self, mat, big):
        rows, cols = (44, 121) if big else (28, 81)
        a, z = self._grid(rows, cols)
        P, _ = self.shape(a, z)
        T = grid_tris(rows, cols)
        n = np.cross(P.reshape(-1, 3)[T[:, 1]] - P.reshape(-1, 3)[T[:, 0]], P.reshape(-1, 3)[T[:, 2]] - P.reshape(-1, 3)[T[:, 0]])
        mid = P.reshape(-1, 3)[T].mean(1)
        if (n[:, [0, 2]]*(mid[:, [0, 2]] - self.at)).sum() < 0:
            T = T[:, ::-1]
        self.count = len(T)
        V, U = P.reshape(-1, 3), np.stack(np.meshgrid(np.linspace(0, 1, cols), np.linspace(0, 1, rows)), -1).reshape(-1, 2)
        C = np.sqrt(np.tile(self.lv.spec["_night"]["moon"], (len(V), 1))) if self.lv.night else np.ones((len(V), 3))
        return dict(pos=V, tri=T, uv=U, col=C, nrm=np.tile([0, 1.0, 0], (len(V), 1)), material=mat)

    def _picture(self, P, face, z):
        """The rock's own picture: relief too fine for the mesh, water streaks, cracks, trees on the ledges, and the sun on all of it."""
        h, w = z.shape
        p, sun = self.lv.spec["palette"], np.array(self.lv.sun, "f4")
        step_u = np.linalg.norm(np.diff(P, axis=1, append=P[:, :1]), axis=2)
        along = np.cumsum(step_u[h//3]); along = np.broadcast_to(along, (h, w))           # metres round the rock
        high = P[..., 1]
        pick = lambda A, su, sv, k=0: A[(high/sv*A.shape[0] + 97*k).astype(int) % A.shape[0], (along/su*A.shape[1] + 61*k).astype(int) % A.shape[1]]
        n1, n2 = noise(1024, .12, self.seed + 11, 2.4).astype("f4"), noise(1024, .06, self.seed + 12, 1.9).astype("f4")
        ridge = lambda A: 1 - np.abs(2*A - 1)
        if self.style == "granite":
            cut = 34*pick(n1, 1700, 2600) + 6*pick(n2, 900, 1300, 1) + 9*step(ridge(pick(n1, 1500, 3300, 2)), .86, .97) - 8*ridge(pick(n1, 1300, 4200, 3))**16
        else:
            cut = 12*pick(n1, 1800, 260) + 5*pick(n2, 2600, 140, 1) + 9*ridge(pick(n1, 500, 1500, 2))**4
        du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
        N = np.cross(du, dv)
        N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
        out = P - [self.at[0], 0, self.at[1]]
        N *= np.where((N[..., [0, 2]]*out[..., [0, 2]]).sum(2) + .2*N[..., 1]*self.tall < 0, -1, 1)[..., None]
        lu, lv_ = np.maximum(np.linalg.norm(du, axis=2, keepdims=True), .3), np.maximum(np.linalg.norm(dv, axis=2, keepdims=True), .3)
        gv, gu = np.gradient(cut)
        fine = N - np.clip(gu[..., None]/lu, -1.1, 1.1)*du/lu - np.clip(gv[..., None]/lv_, -1.1, 1.1)*dv/lv_
        fine /= np.maximum(np.linalg.norm(fine, axis=2, keepdims=True), 1e-9)
        lit = np.clip(fine @ sun, 0, 1)
        lo, hi = np.array(p["rock"][0], float), np.array(p["rock"][1], float)
        photo = np.asarray(load("rock_face").resize((1024, 1024)), float).mean(2)
        photo = photo/photo.mean()
        tone = .62*pick(n1, 1300, 1700, 4) + .38*pick(n2, 300, 700, 5)
        a = mix(lo*1.12, hi, np.clip(.25 + .85*tone, 0, 1))*(.3 + .25*pick(photo, 190, 190) + .45*pick(photo, 620, 620, 3))[..., None]
        if self.style == "granite":                       # dark and rusty water streaks hang from the rim
            run = step(.6*pick(n2, 1500, 9000, 6) + .4*pick(n1, 2400, 2600, 5), .56, .76)*np.clip(.25 + z, 0, 1)
            a = mix(a, lo*.70, run*.55)
            a = mix(a, a*[1.10, .98, .80], step(pick(n1, 700, 5200, 7), .5, .8)*.7)
        elif self.style == "layered":                     # dark and light beds take turns
            bed = pick(noise(512, .05, self.seed + 15, .8), 24000, 620)
            a = a*(.66 + .68*step(bed, .3, .7))[..., None]
            a = mix(a, a*[1.12, .98, .82], step(pick(n2, 5200, 300, 8), .5, .7)*.6)
        up = np.clip(N[..., 1], 0, 1)
        spots = pick(n2, 120, 120, 9)
        green = step(up + .55*(spots - .5) + .25*(pick(n1, 400, 400, 8) - .5), .46, .60)
        if self.style == "layered":
            green *= step(z, .62, .38)
        kind = "pine" if "pine" in p["leaf"] else "conifer"
        wood = np.array(p["leaf"][kind][0])*(.55 + .9*pick(noise(1024, .02, self.seed + 16, .4), 260, 260)[..., None])
        a = mix(a, wood, green*.95)
        ambient = np.array([.27, .31, .38])*(.75 + .35*up[..., None])
        a = a*(ambient + np.array([1.0, .95, .86])*(.62*lit)[..., None])
        if self.style != "granite":                       # snow on the ledges and in the gullies
            y = high - self.base
            hold = step(up + .35*(spots - .5), .42, .62)*step(high + 160*(pick(n1, 600, 600, 9) - .5), self.lv.spec["snowline"] - 90, self.lv.spec["snowline"] + 60)
            a = mix(a, np.array([222, 230, 242])*np.clip(.30 + .78*lit, 0, 1)[..., None], hold*.96)
        return image(a)


def materials(g, spec, seed, m):
    p = spec["palette"]
    tone = np.array(p["road"].get("Gravel", p["shoulder"]))*.5 + np.array(p["shoulder"])*.5
    near = np.tile(toned("gravel", tone*[1.06, 1.0, .90], 512, 1.5, .6), (2, 2, 1))
    sand = mix(near, toned("sand", tone*[1.06, 1.0, .88], 1024, 1.2, .6), step(noise(1024, .25, seed + 31), .35, .65)*.8)
    m["sand"] = g.material("sand", image(sand*.95))
