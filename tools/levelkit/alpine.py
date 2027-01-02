"""Levels in high mountains: open meadows, drops with stone parapets, a gallery against avalanches, villages, and peaks all round."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

import bridges
import lodges
import textures as tx
from levelkit import CELL, SIDES as COUNTRY, TILE, Level, grid_tris, nearest, normals
from mesh import box, panel, strip
from photos import toned
from route import STEP
from textures import image, mix, noise, step

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "signkit"))
from fonts import face          # noqa: E402

SIDES = {
    **COUNTRY,
    "alp": dict(pts=[(0, 0), (.35, .02), (.9, .02), (2, .10), (3.5, .30), (5, .55), (6.5, .85)],
                mats=["shoulder", "shoulder", "grass", "grass", "grass", "grass"], slope=.12, stop=2.0),
    "drop": dict(pts=[(0, 0), (.35, .02), (.62, .0), (.68, .62), (1.08, .64), (1.16, -.5), (5.0, -4.2)],
                 mats=["shoulder", "shoulder", "wall", "wall", "wall", "grass"], slope=-.62, stop=.55),
    "street": dict(pts=[(0, 0), (.02, .13), (.30, .14), (1.3, .15), (2.6, .16), (2.9, .10), (6.5, .22)],
                   mats=["gutter", "gutter", "pave", "pave", "grass", "grass"], slope=.03, stop=2.5),
}
FAR = 20.0              # metres between the heights of the far mountains
AROUND = 512            # and how many there are each way
up = np.array([0, 1.0, 0])

# Boards beside the road. All names are invented: car makers from carkit/makers.md, and the valley's own shops.
BOARDS = (("MURMEL RING", "slab", (178, 32, 34), (250, 246, 236)), ("SILBERAU", "deco", (24, 30, 44), (214, 218, 224)),
          ("SOKOMBI", "round", (244, 190, 40), (40, 32, 30)), ("Alpkäserei Hölzli", "script_bold", (250, 244, 224), (150, 44, 30)),
          ("BRAMONTI", "autobahn", (20, 92, 62), (250, 250, 244)), ("PFIFF Limonade", "candy", (48, 148, 196), (255, 252, 236)),
          ("SEILBAHN GRATWIES", "autobahn_narrow", (236, 236, 230), (30, 62, 130)), ("MOTOGI", "upright", (238, 238, 234), (206, 36, 40)))


class Alpine(Level):
    sides, tile = SIDES, {**TILE, "pave": 2.4, "cliff": 14.0, "grass": 40.0}
    along = 32.0                                       # metres of loose road in one picture

    # ------------------------------------------------------------ ground
    def _rim(self, x, z):
        """How high the country stands at the edge of the map, by compass bearing."""
        b = np.degrees(np.arctan2(x - self.mid[0], -(z - self.mid[1]))) % 360
        at, h = np.array(sorted(self.spec["rim"]), float).T
        return np.interp(b, np.r_[at[-1] - 360, at, at[0] + 360], np.r_[h[-1], h, h[0]])

    def _height(self, P):
        """Beside the road the roadsides decide. Between its stretches the ground is a skin stretched from one to the next."""
        d, i = nearest(P, self.all.pos[:, [0, 2]])
        if not hasattr(self, "skin"):
            self._stretch()
        out, near = self.grid(self.skin, P), d < 50
        if near.any():
            out[near] = self._asked(P[near])
        return bridges.carve(self, P, out + self._rolling(P, d)), d, i

    def _stretch(self):
        r = self.route
        self.mid = (r.pos.min(0) + r.pos.max(0))[[0, 2]]/2
        X, Z = np.meshgrid(self.gx, self.gz)
        P = np.stack([X.ravel(), Z.ravel()], 1)
        pin = nearest(P, self.all.pos[:, [0, 2]])[0] < 50 + CELL*1.5
        H = np.zeros(len(P))
        H[pin] = self._asked(P[pin])
        H, pin = H.reshape(X.shape), pin.reshape(X.shape)
        edge = np.zeros_like(pin)
        edge[[0, -1]] = edge[:, [0, -1]] = True
        H = np.where(edge & ~pin, self._rim(X, Z), H)
        pin |= edge
        guess = None
        for k in (16, 8, 4, 2, 1):                        # coarse to fine, so that heights travel far in few rounds
            h, p = H[::k, ::k], pin[::k, ::k]
            if guess is None:
                g = np.where(p, h, h[p].mean())
            else:
                v, u = np.mgrid[:h.shape[0], :h.shape[1]]/2
                a, b = np.minimum(v.astype(int), guess.shape[0] - 1), np.minimum(u.astype(int), guess.shape[1] - 1)
                a1, b1 = np.minimum(a + 1, guess.shape[0] - 1), np.minimum(b + 1, guess.shape[1] - 1)
                fv, fu = v - v.astype(int), u - u.astype(int)
                g = np.where(p, h, (guess[a, b]*(1 - fu) + guess[a, b1]*fu)*(1 - fv) + (guess[a1, b]*(1 - fu) + guess[a1, b1]*fu)*fv)
            for _ in range(160 if k > 1 else 60):
                q = np.pad(g, 1, mode="edge")
                g = np.where(p, h, (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:])/4)
            guess = g
        self.skin = guess

    def _terrain(self):
        super()._terrain()
        self._houses()

    def _mountains(self):
        """Heights of the country beyond the map, and where its snow, rock and woods are."""
        n, seed = AROUND, self.seed + 300
        x = (np.arange(n) - n/2 + .5)*FAR
        X, Z = np.meshgrid(x + self.mid[0], x + self.mid[1])
        ridge = lambda scale, k: 1 - np.abs(2*noise(n, scale, seed + k, 2.3) - 1)
        rough = .80*ridge(.22, 1)**1.2 + .15*ridge(.08, 2)**1.3 + .04*ridge(.03, 3) + .01*noise(n, .012, seed + 4, 1.0)
        F = self._rim(X, Z) + 260*(noise(n, .25, seed + 5) - .45)
        tops = np.zeros_like(F)
        for bearing, far, height, width in self.spec["peaks"]:
            b = math.radians(bearing)
            px, pz = self.mid[0] + math.sin(b)*far, self.mid[1] - math.cos(b)*far
            warp = 1 + .55*(noise(n, .12, seed + int(bearing) + 9) - .5)
            t = np.clip(1 - np.hypot(X - px, Z - pz)*warp/width, 0, 1)
            tops += (height*(.55*t**1.15 + .75*t**.8*rough*(1 - .35*t)))**4
        F = F + tops**.25
        lo, hi = (self.gx[0], self.gz[0]), (self.gx[-1], self.gz[-1])
        qx, qz = np.clip(X, lo[0], hi[0]), np.clip(Z, lo[1], hi[1])
        out = np.hypot(X - qx, Z - qz)
        # a last ring of hills, so that no flat horizon shows
        F = F + step(np.hypot(X - self.mid[0], Z - self.mid[1]), 3500, 4700)*(300 + 420*rough)
        for lean in (1.8, 1.3):                              # rock falls off what is too steep, which wears needles down to peaks
            for _ in range(70):
                low = np.minimum.reduce([np.roll(F, way, ax) for ax in (0, 1) for way in (-1, 1)])
                F = np.minimum(F, low + FAR*lean*(.72 + .7*rough))
        t = step(out, 0, 420)
        F = self.grid(self.H, np.stack([qx, qz], -1))*(1 - t) + F*t
        return X, Z, F, out

    def mountains(self, g, seed):
        """The far country as one mesh with one picture, in which snow, rock and woods follow height and steepness."""
        X, Z, F, out = self._mountains()
        n, p, big = AROUND, self.spec["palette"], 4096
        pic = lambda a: np.asarray(Image.fromarray(a.astype("f4")).resize((big, big), Image.BICUBIC))
        broad = lambda scale, k, beta: pic(noise(big//4, scale, seed + k, beta))                       # big blotches, drawn small and enlarged
        small = lambda scale, k, beta: np.tile(noise(big//2, scale*2, seed + k, beta), (2, 2))         # little ones, repeated once
        ribs = lambda scale, k: 1 - np.abs(2*small(scale, k, 1.9) - 1)                                 # sharp crests between gullies
        k, sun, fine = self.spec, np.array(self.sun), small(.006, 1, 1.0)
        H = pic(F)
        gz, gx = np.gradient(H, FAR*n/big)
        steep = np.hypot(gx, gz)
        H2 = H + 150*(broad(.05, 2, 1.6) - .5)
        bare = step(steep + .5*(fine - .5) + .5*(broad(.03, 9, 1.4) - .5) + .9*step(H2, k["treeline"] - 60, k["treeline"] + 420), 1.15, 1.5)
        # relief too fine for the mesh is painted: ribs and ledges catch the sun as if they were there
        cut = ribs(.05, 10)**2*60 + ribs(.016, 11)**2*9 + ribs(.006, 12)*4 + 4*fine
        dz, dx = np.gradient(H + cut*(.12 + .88*bare), FAR*n/big)
        lit = np.clip((-dx*sun[0] + sun[1] - dz*sun[2])/np.sqrt(1 + dx**2 + dz**2)/max(.2, sun[1]), .16, 1.3)
        tone = (.52 + .50*broad(.07, 8, 1.6) + .35*(ribs(.012, 11) - .5))*(.86 + .22*step(np.sin(H*.075 + 7*broad(.1, 3, 1.5)), -.3, .5))
        rock = mix(np.array(p["rock"][0]), np.array(p["rock"][1]), np.clip(tone, 0, 1))
        grass = mix(np.array(p["grass"][0])*.80, np.array(p["grass"][1])*.86, np.clip(.6*broad(.06, 4, 1.4) + .4*fine, 0, 1))
        wood = np.array(p["leaf"]["conifer"][0])*(.45 + .75*small(.003, 5, .3)[..., None])
        a = mix(grass, wood, step(broad(.05, 6, 1.5) + .22*step(H2, k["treeline"], k["treeline"] - 250), .52 - k.get("forested", 0), .60 - k.get("forested", 0))*(H2 < k["treeline"]))
        a = mix(a, np.array(p["earth"])*.55 + np.array(p["rock"][0])*.45, step(H2, k["treeline"] + 60, k["treeline"] + 330)*.6)
        a = mix(a, rock, bare)
        # snow lies on what is gentle enough to hold it, and fills the gullies further up
        hold = steep + .022*(cut - 32) + 1.3*(broad(.045, 7, 1.4) - .5)
        snow = step(H2, k["snowline"] - 80, k["snowline"] + 160)*(1 - step(hold, 1.42, 1.64))
        # shadows that the mountains throw on each other, on a coarser grid
        shade, flat = np.zeros_like(F), sun[[0, 2]]/FAR
        v, u = np.mgrid[:n, :n].astype(float)
        for t in np.arange(40, 2600, 40.0):
            j, i = np.clip(np.round(v + flat[1]*t).astype(int), 0, n - 1), np.clip(np.round(u + flat[0]*t).astype(int), 0, n - 1)
            shade = np.maximum(shade, np.clip((F[j, i] - F - sun[1]*t)/25, 0, 1))
        s = pic(shade)[..., None]
        soft = .30 + .34*lit[..., None]                                    # light from the sky alone still shows the ribs
        full = .12 + .74*lit[..., None]
        light = full*(1 - s) + soft*np.array([.66, .76, .92])*s
        a = mix(a*light*(1 - .46*bare[..., None]), np.array([226, 233, 244])*np.clip(.16 + .84*light, 0, 1), np.clip(snow, 0, 1)*.96)
        mat = g.material("peaks", image(a), rough=1)
        # the mesh: every second height, without the part that the near ground covers
        q = slice(0, n, 2)
        keep = out[q, q] <= 0
        m = keep.shape[0]
        P = np.stack([X[q, q], F[q, q] - 5*keep, Z[q, q]], -1)
        inner = keep.copy()
        for ax in (0, 1):
            for way in (-1, 1):
                inner &= np.roll(keep, way, ax)
        T = grid_tris(m, m)[:, ::-1]
        T = T[~inner.ravel()[T].any(1)]
        Q = P.reshape(-1, 3)
        N = normals(Q, T)
        if N[:, 1].mean() < 0:
            T, N = T[:, ::-1], -N
        lo = X[0, 0] - FAR/2, Z[0, 0] - FAR/2
        U = (Q[:, [0, 2]] - lo)/(FAR*n)
        C = np.sqrt(np.tile(self.spec["_night"]["moon"], (len(Q), 1))) if self.night else np.ones((len(Q), 3))
        g.mesh("peaks", [dict(pos=Q, tri=T, uv=U, col=C, nrm=N, material=mat)])
        return len(T)

    def ground_parts(self, Q, T, N):
        """Splits the near ground by steepness: meadow, and bare rock where no grass would hold."""
        f = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])
        flat = np.abs(f[:, 1])/np.maximum(np.linalg.norm(f, axis=1), 1e-9)
        c = Q[T].mean(1)
        bare = flat < .66 + .05*np.sin(c[:, 0]*.13)*np.sin(c[:, 2]*.11)
        flat_uv = Q[:, [0, 2]]
        side = np.where((np.abs(N[:, 0]) > np.abs(N[:, 2]))[:, None], Q[:, [2, 1]], Q[:, [0, 1]])        # on a cliff the picture runs up the wall
        return [("grass", T[~bare], flat_uv), ("cliff", T[bare], side)]

    def meadow(self, P, c):
        """Broad patches of lighter and darker grass, so that open ground does not look like a carpet."""
        if self.night:
            return c
        if not hasattr(self, "_patch"):
            self._patch = noise(256, .25, self.seed + 77, 1.6)
        at = lambda span, k: self._patch[((P[:, 2]/span + k)*256).astype(int) % 256, ((P[:, 0]/span + k)*256).astype(int) % 256][:, None]
        t, w = at(700, .1), at(230, .6)
        return c*(.66 + .30*t + .16*w)*mix(np.array([1.0, 1.0, 1.0]), np.array([1.12, 1.0, .72]), np.clip(w[:, 0]*1.5 - .5, 0, 1))

    # ------------------------------------------------------------ light
    def under_roof(self, P):
        """1 inside a gallery, fading out over its last metres."""
        out = np.zeros(len(P))
        if not self.spec.get("galleries"):
            return out
        d, i = nearest(P[:, [0, 2]], self.route.pos[:, [0, 2]])
        s = i*STEP
        for a, b, _ in self.spec["galleries"]:
            inside = np.clip(np.minimum(s - a, b - s)/6 + .5, 0, 1)
            low = P[:, 1] < self.route.pos[i, 1] + 4.8
            out = np.maximum(out, inside*(d < self.route.width[i]/2 + 1.3)*low)
        return out

    def shade(self, P, leafy=False):
        P = np.asarray(P, float)
        s, u = super().shade(P, leafy), self.under_roof(P)
        return s*(1 - u) if leafy else np.maximum(s, u*.5)

    # ------------------------------------------------------------ houses
    def _houses(self):
        """Where houses stand, before the trees are planted: rows along the villages, and huts out on the alp."""
        r, rng = self.route, np.random.default_rng(self.seed + 900)
        centre, self.houses = self.all.pos[:, [0, 2]], []
        def place(s, off, turn, size, kind):
            p = r.at(float(s), float(off))
            q = p[[0, 2]]
            half = max(size[0], size[1])/2
            k = int((s % r.length)/STEP)
            if nearest(q[None], centre)[0][0] < r.width[k]/2 + half + 2.9:
                return False
            if any(np.hypot(*(h["at"][[0, 2]] - q)) < half + max(h["size"][:2])/2 + 2.5 for h in self.houses):
                return False
            yaw = r.heading[k] + turn
            x, f = np.array([math.cos(yaw), 0, math.sin(yaw)]), np.array([math.sin(yaw), 0, -math.cos(yaw)])
            corners = np.array([p + x*a*size[0]/2 + f*b*size[1]/2 for a in (-1, 1) for b in (-1, 1)])
            y = self.ground(corners[:, [0, 2]])
            if np.ptp(y) > 3.2:
                return False
            p[1] = y.max() - .15
            self.houses.append(dict(at=p, x=x, f=f, size=size, kind=kind, low=y.min() - 1, seed=int(rng.integers(1e9))))
            return True
        for s, off in self.spec.get("church", []):
            place(s, off, 0, (8.5, 15, 7.5), "church")
        for kind in ("lodge", "cabin"):                   # (distance, metres right of the road's middle), with the front to the road
            for s, off in self.spec.get(kind + "s", []):
                if not place(s, off, (1 if off < 0 else -1)*math.pi/2, lodges.SIZES[kind], kind):
                    print(f"FAIL no room for the {kind} at {s} m: move it, or find flatter ground")
        for a, b, side in self.spec.get("villages", []):
            for sign in {"left": (-1,), "right": (1,), "both": (-1, 1)}[side]:
                for row, gap in ((11.5, 17), (30, 21), (50, 26)):
                    s = a + rng.uniform(2, 9)
                    while s < b:
                        size = (rng.uniform(8.5, 11.5), rng.uniform(8.5, 12), rng.uniform(5.0, 6.6))
                        k = int((s % r.length)/STEP)
                        place(s, sign*(r.width[k]/2 + row + rng.uniform(0, 3)), (-sign)*math.pi/2 + rng.normal(0, .07), size, "chalet")
                        s += gap + rng.uniform(-2, 5)
        tries = 0
        while sum(h["kind"] == "hut" for h in self.houses) < self.spec.get("huts", 0) and tries < 2000:
            tries += 1
            s, off = rng.uniform(0, r.length), rng.choice((-1, 1))*rng.uniform(16, 120)
            k = int(s/STEP)
            if self.kind["left" if off < 0 else "right"][k] in ("alp", "verge", "drop", "rail"):
                place(s, off, rng.uniform(0, 6.28), (rng.uniform(5.5, 8), rng.uniform(6, 9), rng.uniform(3.2, 4.2)), "hut")

    def _plant(self):
        super()._plant()
        r, rng = self.route, np.random.default_rng(self.seed + 70)
        kinds, share, self.garden = *zip(*self.spec["mix"].items()), []
        # woods out of reach of the roadside planting, as flat trees
        cell, woods = 7.0, self.spec.get("woods", .4)
        X, Z = np.meshgrid(np.arange(self.gx[2], self.gx[-3], cell), np.arange(self.gz[2], self.gz[-3], cell))
        P = np.stack([X.ravel(), Z.ravel()], 1) + rng.uniform(-3, 3, (X.size, 2))
        d = nearest(P, self.all.pos[:, [0, 2]])[0]
        y = self.grid(self.H, P)
        patch = noise(256, .16, self.seed + 71, 1.8)
        want = patch[(P[:, 1]/900*256).astype(int) % 256, (P[:, 0]/900*256).astype(int) % 256]
        line = self.spec["treeline"] - 330                 # the last trees stand well below the far treeline's upper edge
        ok = (d > 92) & (want > 1 - woods) & (y < self.spec.get("lasttrees", line)) & (rng.random(len(P)) < .8)
        P, y = P[ok], y[ok]
        pick = rng.choice(len(kinds), len(P), p=np.array(share, float)/sum(share))
        for q, yy, k in zip(P, y, pick):
            self.items.append((f"{kinds[k]}_card{rng.integers(2)}", q[0], yy - .3, q[1], rng.random()*6.28, rng.uniform(.9, 1.5)))
        self.tree_xy = np.concatenate([self.tree_xy, P])
        for h in self.houses:                             # bushes in front of the houses
            for k in range(0 if h["kind"] == "hut" else 7):
                q = h["at"] + h["x"]*(rng.uniform(-.6, .6)*h["size"][0]) + h["f"]*(h["size"][1]/2 + rng.uniform(.9, 2.4))
                self.garden.append(("bush", q[0], self.ground(q[[0, 2]])[0] - .1, q[2], rng.random()*6.28, rng.uniform(.45, .8)))
        # no trees on ground as steep as a wall
        gz, gx = np.gradient(self.H, CELL)
        steep = np.hypot(gx, gz)
        xz = np.array([(i[1], i[3]) for i in self.items])
        hold = self.grid(steep, xz) < 1.0
        self.items = [i for i, good in zip(self.items, hold) if good or i[0] in ("tuft", "bush")]
        self.tree_xy = self.tree_xy[self.grid(steep, self.tree_xy) < 1.0]
        # turf: many small tufts close together instead of few big ones
        if self.spec.get("event"):
            few = [i for i in self.items if i[0] != "tuft"]
            for n, x, y, z, yaw, size in (i for i in self.items if i[0] == "tuft"):
                few.append((n, x, y, z, yaw, size*.52))
                q = np.array([x, z]) + rng.uniform(-.9, .9, 2)
                few.append((n, q[0], self.ground(q)[0] - .03, q[1], rng.random()*6.28, size*rng.uniform(.32, .6)))
            self.items = few
        # nothing grows through a house or a gallery
        if self.houses:
            at, size = np.array([h["at"][[0, 2]] for h in self.houses]), np.array([max(h["size"][:2]) for h in self.houses])
            xz = np.array([(i[1], i[3]) for i in self.items])
            d, j = nearest(xz, at)
            room = np.array([.55 if i[0] in ("tuft", "bush") else .95 for i in self.items])
            clear = d > size[j]*room
            self.items = [i for i, good in zip(self.items, clear) if good]
            d, j = nearest(self.tree_xy, at)
            self.tree_xy = self.tree_xy[d > size[j]*.95]
            self.items += self.garden
        for a, b, side in self.spec.get("galleries", []):
            xz = np.array([(i[1], i[3]) for i in self.items])
            d, i = nearest(xz, r.pos[:, [0, 2]])
            inside = (i*STEP > a - 2) & (i*STEP < b + 2) & (d < 15) & (self._side_of(xz, i) == (-1 if side == "left" else 1))
            self.items = [i for i, bad in zip(self.items, inside) if not bad]

    # ------------------------------------------------------------ things beside the road
    def dress(self, a, b, bag, town, roof, seed):
        r = self.route
        self._fences(a, b, bag)
        self._kerbs(a, b, bag)
        self._boulders(a, b, bag)
        self._boards(a, b, bag)
        for g0, g1, side in self.spec.get("galleries", []):
            self._gallery(max(a, g0), min(b, g1), g0, g1, side, bag, roof)
        at = np.array([h["at"][[0, 2]] for h in self.houses]).reshape(-1, 2)
        if len(at):
            k = nearest(at, r.pos[:, [0, 2]])[1]*STEP
            for h, s in zip(self.houses, k):
                if a <= s < b:
                    {"church": church, "cabin": lodges.cabin, "lodge": lodges.lodge}.get(h["kind"], chalet)(self, town, h)
        for s, off in self.spec.get("bales", []):
            if a <= s < b:
                for n in range(3):
                    p = r.at(s + n*7.0, off + (n % 2)*5)
                    p[1] = self.ground(p[[0, 2]])[0]
                    bale(self, town, p, n*1.3)
        for s in self.spec.get("flags", []):
            if a <= s < b:
                for side, sign in (("left", -1), ("right", 1)):
                    k = int(s/STEP)
                    flag(self, town, self._edge[side][k] + r.right[k]*sign*2.2, r.forward[k], int(s/9) + sign)

    def _fences(self, a, b, bag):
        """Rough wooden fences along the meadows."""
        r, i = self.route, self.rows(a, b)
        for side, sign in (("left", -1), ("right", 1)):
            kind, free = self.kind[side][i], (self.room[side][i] > 3) & ~self.cut[side][i]
            on = (kind == "alp") & free
            if self.spec.get("event"):
                turn = r.curv[i]*sign
                out = free & np.isin(kind, ("alp", "verge", "bank")) & (turn < -1/95)                # nets where cars slide to
                taped = free & np.isin(kind, ("alp", "verge", "bank", "drop")) & np.array([self.surface[k].rstrip("2") not in tx.HARD for k in i]) & ~out
                self._ribbon(i, side, sign, bag, "net", out, 1.02, .05)
                self._ribbon(i, side, sign, bag, "tape", taped, .26, .68)
                on &= ~(out | taped)
            for k in np.flatnonzero(on[:-1] & on[1:]):
                off, h = self.prof[side]
                ends = [self._edge[side][q] + r.right[q]*sign*2.45 + up*np.interp(2.45, off[q], h[q]) for q in i[k:k + 2]]
                way = ends[1] - ends[0]
                col = self.tint(ends[0][None])[0]
                n = np.cross(way/np.linalg.norm(way), up)
                for q in (0, .5):
                    box(bag, "timber", ends[0] + way*q + up*.45, n*.055, up*.62, way/np.linalg.norm(way)*.055, col*.9)
                for y in (.40, .82):
                    box(bag, "timber", (ends[0] + ends[1])/2 + up*y + n*.07, way/2, up*.055, n*.025, col)

    def _ribbon(self, i, side, sign, bag, mat, on, tall, foot):
        """What the organisers put up for the day: printed tape, or netting, from stake to stake."""
        r, (off, h) = self.route, self.prof[side]
        for k in np.flatnonzero(on[:-1] & on[1:]):
            o = [{"bank": 1.35, "drop": 1.5}.get(self.kind[side][q], 1.75) for q in i[k:k + 2]]
            e = np.array([self._edge[side][q] + r.right[q]*sign*x + up*np.interp(x, off[q], h[q]) for q, x in zip(i[k:k + 2], o)])
            n = 4
            t = np.linspace(0, 1, n + 1)
            line = e[0] + (e[1] - e[0])*t[:, None]
            sag = .07*np.sin(np.pi*t) + .025*np.sin(t*9 + k*1.7)*(t > 0)*(t < 1)
            lean = r.right[i[k]]*(.05*np.sin(t*7 + k))[:, None]
            P = np.stack([line + up*(foot - sag*(mat == "tape"))[:, None], line + lean*(mat == "net") + up*(foot + tall - sag)[:, None]], 1)
            long = np.linalg.norm(e[1] - e[0])
            s = r.s[i[k]] + long*t
            size = 6.0 if mat == "tape" else 1.0
            U = np.stack([np.repeat(-s[:, None]/size*sign, 2, 1), np.tile([1.0, 0.0], (n + 1, 1))], -1)
            bag.add(mat, P, strip(P, sign), U, np.repeat(self.tint(line + up), 2, 0))
            box(bag, "timber" if mat == "net" else "stake", e[0] + up*(foot + tall)*.5, r.right[i[k]]*.022, up*((foot + tall)*.5 + .06), r.forward[i[k]]*.022, self.tint(e[:1])[0]*.95)

    def _boulders(self, a, b, bag):
        """Rocks lying in the open meadows: a few big ones, more small ones, half sunk."""
        r, rng = self.route, np.random.default_rng(self.seed + 500 + int(a) + 7919*list(self.routes).index(self.name))
        for _ in range(rng.poisson(self.spec.get("boulders", 0)*(b - a)/100)):
            s, o = rng.uniform(a, b), rng.choice((-1, 1))*rng.uniform(7, 70)
            k, side = min(int(s/STEP), r.n - 1), "left" if o < 0 else "right"
            if self.kind[side][k] not in ("alp", "verge", "bank", "drop"):
                continue
            p = r.at(s, o)
            size = .35 + 1.5*rng.random()**3
            if nearest(p[None, [0, 2]], self.all.pos[:, [0, 2]])[0][0] < r.width[k]/2 + size + 3:
                continue
            p[1] = self.ground(p[None, [0, 2]])[0]
            la, lo = np.meshgrid(np.linspace(-.25, 1, 5)*math.pi/2, np.linspace(0, 2*math.pi, 9))
            d = np.stack([np.cos(la)*np.cos(lo), np.sin(la), np.cos(la)*np.sin(lo)], -1)
            w = rng.normal(0, 1, (4, 3))
            d = d*(1 + .13*np.sin(d@w[0]*2.2) + .11*np.sin(d@w[1]*3.1 + 1) + .07*np.sin(d@w[2]*5.3))[..., None]
            P = p + d*size*np.array([1.25, .8, 1.0])
            Q = P.reshape(-1, 3)
            T = strip(P)
            N = normals(Q, T)
            if (N*(Q - p)).sum() < 0:
                T, N = T[:, ::-1], -N
            sun = np.clip(N@np.array(self.sun), 0, 1)[:, None]
            dark = self.shade(Q + up*.5)[:, None]
            C = (.34 + .78*sun*(1 - dark))*np.array([1, 1, 1]) + (1 - sun)*np.array([0, .02, .05])
            if self.night:
                C = self.tint(Q)
            bag.add("boulder", P, T, np.stack([lo*size/4, la*size/2.5], -1), C*(.6 + .4*np.clip(d[..., 1:2].reshape(-1, 1)*3, 0, 1)), N)

    def _kerbs(self, a, b, bag):
        """Red and white kerbs on the inside of tarmac corners, and on the way out of the quick ones."""
        r = self.route
        for c in self.corners:
            if c["radius"] > 130 or c["degrees"] < 28:
                continue
            inner, L = (1 if c["side"] == "right" else -1), c["end"] - c["start"]
            for sign, s0, s1 in ((inner, c["start"] + L*.18, c["end"] - L*.12), (-inner, c["end"] - L*.15, c["end"] + 16)):
                s = np.arange(round(s0/STEP), round(s1/STEP) + 1)
                s = s[(s*STEP >= a) & (s*STEP <= b) & (s < r.n)]
                if len(s) and self.cut["left" if sign < 0 else "right"][s].any():
                    continue
                if len(s) < 2 or not all(self.surface[k].startswith("Tarmac") for k in s):
                    continue
                half = r.width[s]/2
                P = np.stack([r.at(r.s[s], sign*(half + o)) + up*y for o, y in ((-.62, .012), (-.30, .055), (.22, .075), (.34, .0))], 1)
                U = np.stack([np.repeat(r.s[s][:, None]/4, 4, 1), np.tile([0, .33, .9, 1.0], (len(s), 1))], -1)
                bag.add("kerb", P, strip(P, sign), U, self.tint(P.reshape(-1, 3)))

    def _boards(self, a, b, bag):
        """Advertising on the outside of the corners, where the cars coming in look at it."""
        r, n = self.route, 0
        spots = [(c["start"] + (c["end"] - c["start"])*.45 + k*4.3, "left" if c["side"] == "right" else "right") for c in self.corners
                 if 62 < c["radius"] < 150 and c["degrees"] > 38 for k in range(3)]
        spots += [(s, side) for s, side in self.spec.get("boards", [])]
        for n, (s, side) in enumerate(spots):
            s = s % r.length
            k, sign = int(s/STEP), -1 if side == "left" else 1
            if not a <= s < b or self.kind[side][k] not in ("alp", "verge", "rail", "bank", "drop", "street") or self.room[side][k] < 3.4 or self.cut[side][k]:
                continue
            if any(g0 - 6 < s < g1 + 6 for g0, g1, _ in self.spec.get("galleries", [])):
                continue
            off, h = self.prof[side]
            o = {"rail": 1.25, "drop": 1.4, "bank": 1.7, "street": 2.7}.get(self.kind[side][k], 2.9)
            e = self._edge[side][k] + r.right[k]*sign*o + up*max(0, np.interp(o, off[k], h[k]))
            back = -(r.forward[k]*.35 + r.right[k]*sign*.94)
            x = np.cross(up, back)
            x /= np.linalg.norm(x)
            col = self.tint(e[None] + up)[0]
            j = (n//3 + n) % len(BOARDS)
            foot = .15 if self.kind[side][k] not in ("drop", "rail") else .25
            P = np.array([e + up*(foot + y) + x*w + back/np.linalg.norm(back)*.05 for w, y in ((-2.05, 0), (2.05, 0), (2.05, 1.02), (-2.05, 1.02))])
            bag.add("adverts", P, [[0, 1, 2], [0, 2, 3]], [[0, (j + 1)/8], [1, (j + 1)/8], [1, j/8], [0, j/8]], np.repeat([col], 4, 0))
            for w in (-1.7, 0, 1.7):
                box(bag, "timber", e + x*w - back*.06 + up*(foot*.5 + .25), x*.05, up*(.85 + foot*.5), back*.05, col*.8)
            box(bag, "timber", e - back*.03 + up*(foot + .51), x*2.05, up*.51, back*.02, col*.6)

    def _gallery(self, a, b, g0, g1, side, bag, roof):
        """A concrete roof against falling snow: wall on the hill side, pillars on the other."""
        if b - a < STEP:
            return
        r, hill = self.route, -1 if side == "left" else 1
        i = np.arange(int(round(a/STEP)), int(round(b/STEP)) + 1)
        half = r.width[i]/2
        line = lambda o, y: r.pos[i] + r.right[i]*(hill*(half + o))[:, None] + up*y
        dark = np.array([.34, .37, .42])
        flat = lambda v: np.sqrt(np.array(v)*self.spec["_night"]["moon"]) if self.night else v
        def sheet(mat, rows, cols, size, into=roof):
            P = np.stack(rows, 1)
            across = np.concatenate([np.zeros((len(i), 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
            U = np.stack([np.repeat(r.s[i][:, None], P.shape[1], 1)/size, across/size], -1)
            C = np.repeat(np.array(cols, float)[None], len(i), 0)
            if self.night:                                # the lamps below light the ceiling
                C = self.tint(P.reshape(-1, 3)).reshape(P.shape)*np.maximum(C, .6)
            into.add(mat, P, strip(P, hill), U, C)
        # inner wall above the stone one, ceiling, outer beam, top
        sheet("slab", [line(.95, 2.3), line(1.0, 5.5)], [dark*1.0, dark*.7], 5)
        sheet("slab", [line(1.0, 5.5), line(-half.mean(), 5.25), line(-2*half.mean() - 1.35, 5.0)], [dark*.7, dark*.8, dark*1.3], 5)
        rim = -2*half.mean() - 1.35
        sheet("slab", [line(rim, 4.55), line(rim, 5.0)], [dark*1.3, dark*1.3], 5)
        sheet("slab", [line(rim - .35, 5.65), line(rim - .35, 4.55), line(rim, 4.55)], [(.95, .95, .95), (.9, .9, .9), dark], 5)
        sheet("turf", [line(9.5, 8.6), line(4.0, 7.2), line(-1, 6.2), line(rim - .35, 5.65)], [(.9, .9, .9)]*4, 4)
        # end faces, so the roof has a thickness
        for s, way in ((g0, -1), (g1, 1)):
            if a <= s <= b:
                k = int(round(s/STEP))
                w = r.width[k]/2
                at = lambda o, y: r.pos[k] + r.right[k]*hill*(w + o) + up*y + r.forward[k]*way*.02
                P = np.array([at(rim, 4.55), at(1.0, 5.05), at(1.0, 6.9), at(rim - .35, 5.65), at(1, -.2), at(2.4, -.2), at(2.4, 7.1), at(1.0, 6.9)])
                T = np.array([[0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7]])
                P, T = np.concatenate([P, P]), np.concatenate([T, T[:, ::-1] + 8])
                roof.add("slab", P, T, (P - P[0])[:, [0, 1]]/5, np.tile(flat((.95, .95, .95)), (16, 1)))
        for s in np.arange(math.ceil((a - g0)/6)*6 + g0, b - .01 if b < g1 else b + .01, 6.0):
            k = min(int(round(s/STEP)), r.n - 1)
            p = r.pos[k] - r.right[k]*hill*(r.width[k]/2 + .88)
            box(roof, "slab", p + up*2.45, r.right[k]*.24, up*2.35, r.forward[k]*.34, self.tint((p + up*2.4)[None])[0] if self.night else (.72, .74, .78))

    def cableway(self, bag):
        """Two ropes on pylons with a few cabins, over everything else."""
        r = self.route
        for w in self.spec.get("cableways", []):
            ends = [r.at(float(s), float(off))[[0, 2]] for s, off in (w["start"], w["end"])]
            L = np.linalg.norm(ends[1] - ends[0])
            way = (ends[1] - ends[0])/L
            f, x = np.array([way[0], 0, way[1]]), np.array([-way[1], 0, way[0]])
            n = max(2, int(round(L/w.get("gap", 210))))
            t = np.linspace(0, L, n + 1)
            q = ends[0] + way*t[:, None]
            centre = self.all.pos[:, [0, 2]]
            for k in range(1, n):                         # no pylon on the road
                for shift in range(0, 60, 6):
                    if nearest(q[k][None], centre)[0][0] > 11:
                        break
                    q[k] = ends[0] + way*(t[k] + shift)
            y = self.ground(q) + np.where((np.arange(n + 1) == 0) | (np.arange(n + 1) == n), 7, 23)
            tops = np.column_stack([q[:, 0], y, q[:, 1]])
            for k, top in enumerate(tops):
                tall = top[1] - self.ground(q[k])[0] + 1
                c = top - up*tall/2
                box(bag, "steel", c, x*.38, up*tall/2, f*.38, self._plain(.9))
                box(bag, "steel", top, x*3.0, up*.22, f*.30, self._plain(.9))
                if k in (0, n):                           # a station at each end
                    box(bag, "slab", top - up*4.6, x*4.6, up*3.4, f*6.5, self._plain(.95))
                    box(bag, "sheet", top - up*.2, x*5.0, up*.35, f*7.2, self._plain(.9))
            cabins = w.get("cabins", 6)
            for side in (-1, 1):
                for k in range(n):
                    a, b = tops[k] + x*side*2.7, tops[k + 1] + x*side*2.7
                    u = np.linspace(0, 1, 9)
                    sag = np.linalg.norm(b - a)*.03
                    rope = a + (b - a)*u[:, None] - up*(sag*4*u*(1 - u))[:, None]
                    for m in range(8):
                        e = rope[m + 1] - rope[m]
                        box(bag, "rope", (rope[m] + rope[m + 1])/2, e/2, up*.045, x*.045, self._plain(.5))
                    for c in range(cabins):
                        s = (c + .3 + .25*side)/cabins*n
                        if k <= s < k + 1 and .1 < s - k < .9:
                            v = s - k
                            p = a + (b - a)*v - up*(sag*4*v*(1 - v))
                            box(bag, "steel", p - up*1.2, x*.05, up*1.2, f*.05, self._plain(.8))
                            box(bag, "cabin", p - up*3.3, x*.95, up*1.05, f*1.15, self._plain(1.0))

    def _plain(self, v):
        return np.sqrt(np.array(self.spec["_night"]["moon"])*v) if self.night else np.full(3, v)


# ---------------------------------------------------------------- houses
def quad(bag, mat, c, x, y, col, size=None, uv=None):
    """A flat picture from its centre and two half axes, seen from the side of y cross x. size tiles it by metres."""
    P = np.array([c - x - y, c + x - y, c + x + y, c - x + y])
    w, h = 2*np.linalg.norm(x), 2*np.linalg.norm(y)
    U = uv if uv is not None else [[0, h/size], [w/size, h/size], [w/size, 0], [0, 0]]
    bag.add(mat, P, [[2, 1, 0], [3, 2, 0]], U, np.repeat([col], 4, 0) if np.ndim(col) == 1 else col)


def gable(bag, mat, c, x, rise, col, size):
    P = np.array([c - x, c + x, c + up*rise])
    w = 2*np.linalg.norm(x)
    bag.add(mat, P, [[2, 1, 0]], [[0, rise/size], [w/size, rise/size], [w/size/2, 0]], np.repeat([col], 3, 0))


def chalet(lv, bag, h):
    """Plaster below, boards above, a wide shingled roof, shutters and a balcony with flowers."""
    rng = np.random.default_rng(h["seed"])
    p, x, f, (w, d, tall) = h["at"], h["x"], h["f"], h["size"]
    hut, hw, hd = h["kind"] == "hut", w/2, d/2
    stone = .9 if hut else rng.uniform(2.3, 2.7)
    light = lv.tint((p + up*2)[None])[0]
    tone = light*rng.uniform(.78, 1.05)*np.array([1, rng.uniform(.92, 1), rng.uniform(.86, 1)])
    white = light*np.array([1, rng.uniform(.95, 1), rng.uniform(.86, 1)])
    low = p[1] - h["low"]
    wood = "boards" if rng.random() < .8 or hut else "plaster"
    for n, e, half, deep in ((f, x, hw, hd), (-f, -x, hw, hd), (x, -f, hd, hw), (-x, f, hd, hw)):
        face_ = p + n*deep
        quad(bag, "wall" if hut else "plaster", face_ + up*(stone - low)/2, e*half, up*(stone + low)/2, white*.95, 3.0)
        quad(bag, wood, face_ + up*(stone + tall)/2, e*half, up*(tall - stone)/2, tone, 2.6)
    rise = hw*rng.uniform(.44, .56)
    for n, e in ((f, x), (-f, -x)):
        gable(bag, wood, p + n*hd + up*tall, e*hw, rise, tone, 2.6)
    # roof: two slabs with an overhang, thick enough to see
    over, front = (.7 if hut else 1.25), (.7 if hut else 1.5)
    for s in (-1, 1):
        down = np.array(x*s*hw - up*rise)
        down /= np.linalg.norm(down)
        L = math.hypot(hw, rise) + over
        top = p + up*(tall + rise + .16)
        c, half_y = top + down*L/2, -down*L/2
        ex = f*s*(hd + front)
        quad(bag, "shakes", c, -ex, half_y, light*.95, 3.0)
        quad(bag, "boards", c - up*.24, ex, half_y, light*.42, 2.6)
        eave = top + down*L - up*.12
        quad(bag, "timber", eave, -ex, up*.13, light*.8, uv=[[0, 1], [6, 1], [6, 0], [0, 0]])
        for q in (-1, 1):                                 # the board along the gable
            e = q*f*(hd + front)
            P = np.array([top + e, top + down*L + e, top + down*L + e - up*.30, top + e - up*.30])
            T = [[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]]
            bag.add("timber", P, T, [[0, 0], [5, 0], [5, .5], [0, .5]], np.repeat([light*.9], 4, 0), np.repeat([q*f], 4, 0))
    if hut:
        quad(bag, "door", p + f*(hd + .03) + up*(.05 + .95), x*.55, up*1.0, light, uv=[[0, 1], [1, 1], [1, 0], [0, 0]])
        return
    def window(at, e, n, size=.62, style=0):
        u0 = (style % 4)/4
        quad(bag, "pane", at + n*.05, e*size*1.75, up*size*1.08, light, uv=[[u0, 1], [u0 + .25, 1], [u0 + .25, 0], [u0, 0]])
    style = int(rng.integers(4))
    for n, e, half, deep in ((f, x, hw, hd), (-f, -x, hw, hd), (x, -f, hd, hw), (-x, f, hd, hw)):
        count = max(2, int(2*half/3.0))
        for k in range(count):
            o = (k + .5)/count*2*half - half
            at = p + n*deep + e*o
            if n is f and k == count//2:
                quad(bag, "door", at + n*.04 + up*1.05, e*.55, up*1.05, light, uv=[[0, 1], [1, 1], [1, 0], [0, 0]])
            else:
                window(at + up*1.45, e, n, style=style)
            window(at + up*(stone + 1.45), e, n, style=style)
    if tall + rise > 7:
        window(p + f*hd + up*(tall + rise*.30), x, f, .5, style)
    if rng.random() < .75:                                # balcony across the front
        y, out = stone + .12, .95
        c = p + f*(hd + out/2)
        box(bag, "timber", c + up*y, x*(hw - .3), up*.07, f*out/2, light*.8)
        quad(bag, "boards", p + f*(hd + out) + up*(y + .55), x*(hw - .3), up*.42, tone*.9, 2.6)
        quad(bag, "boards", p + f*(hd + out - .03) + up*(y + .55), -x*(hw - .3), up*.42, tone*.6, 2.6)
        quad(bag, "flowers", p + f*(hd + out + .10) + up*(y + .98), x*(hw - .4), up*.24, light, uv=[[0, 1], [(w - .8)/2.4, 1], [(w - .8)/2.4, 0], [0, 0]])
    k = p + x*hw*.45 - f*hd*.3 + up*(tall + rise*.75)
    box(bag, "plaster", k + up*.3, x*.32, up*.95, f*.32, white*.85)
    box(bag, "timber", k + up*1.3, x*.44, up*.06, f*.44, light*.5)


def church(lv, bag, h):
    """A small white church with a pointed tower."""
    p, x, f, (w, d, tall) = h["at"], h["x"], h["f"], h["size"]
    light, low = lv.tint((p + up*5)[None])[0], p[1] - h["low"]
    hw, hd, rise = w/2, d/2, w*.62
    for n, e, half, deep in ((f, x, hw, hd), (-f, -x, hw, hd), (x, -f, hd, hw), (-x, f, hd, hw)):
        quad(bag, "plaster", p + n*deep + up*(tall - low)/2, e*half, up*(tall + low)/2, light, 3.0)
        if half == hd:
            for o in (-.55, 0, .55):
                quad(bag, "pane", p + n*(deep + .05) + e*o*half + up*tall*.55, e*.55, up*1.3, light, uv=[[.06, .9], [.19, .9], [.19, .1], [.06, .1]])
    for n, e in ((f, x), (-f, -x)):
        gable(bag, "plaster", p + n*hd + up*tall, e*hw, rise, light, 3.0)
    for s in (-1, 1):
        down = x*s*hw - up*rise
        down /= np.linalg.norm(down)
        L = math.hypot(hw, rise) + .5
        quad(bag, "shakes", p + up*(tall + rise + .1) + down*L/2, -f*s*(hd + .4), -down*L/2, light, 3.0)
    t = p + f*(hd + 1.9)
    box(bag, "plaster", t + up*(8.5 - low/2), x*2.1, up*(8.5 + low/2), f*2.1, light)
    for n, e in ((f, x), (-f, -x), (x, -f), (-x, f)):
        quad(bag, "clock", t + n*2.16 + up*14.6, e*1.15, up*1.15, light, uv=[[0, 1], [1, 1], [1, 0], [0, 0]])
        P = np.array([t + n*2.5 - e*2.5 + up*17, t + n*2.5 + e*2.5 + up*17, t + up*28])
        bag.add("shakes", P, [[2, 1, 0]], [[0, 4], [1.7, 4], [.85, 0]], np.repeat([light*.9], 3, 0))
    box(bag, "gold", t + up*28.7, x*.05, up*.8, f*.05, light)
    box(bag, "gold", t + up*28.9, x*.34, up*.05, f*.05, light)


def bale(lv, bag, p, turn):
    """A round hay bale lying in the meadow."""
    a = np.linspace(0, 2*math.pi, 15)
    x, f = np.array([math.cos(turn), 0, math.sin(turn)]), np.array([-math.sin(turn), 0, math.cos(turn)])
    ring = np.stack([x*math.cos(t)*.75 + up*(math.sin(t)*.75 + .68) for t in a])
    c = lv.tint((p + up)[None])[0]*np.array([1, .9, .55])
    P = np.stack([p + ring - f*.65, p + ring + f*.65], 1)
    bag.add("hay", P, np.concatenate([strip(P), strip(P, -1)]), np.stack([np.repeat(a[:, None], 2, 1), np.tile([0, 1.0], (15, 1))], -1), np.tile(c, (30, 1)))
    for s in (-1, 1):
        q = p + ring + f*.65*s
        T = [[0, k, k + 1] for k in range(1, 13)]
        bag.add("hay", q, T if s < 0 else np.array(T)[:, ::-1], np.stack([np.cos(a), np.sin(a)], 1), np.tile(c*.85, (15, 1)))


def flag(lv, bag, p, f, n):
    """A pole with a tall banner."""
    c = lv.tint((p + up*3)[None])[0]
    box(bag, "steel", p + up*3.3, np.array([.04, 0, 0]), up*3.3, np.array([0, 0, .04]), c)
    k = n % 4
    P = np.array([p + up*3.0, p + f*.95 + up*2.9, p + f*.95 + up*6.3, p + up*6.5])
    for way in (1, -1):                                   # readable from both sides
        a, b = (k/4, (k + 1)/4)[::way]
        bag.add("banner", P, [[0, 1, 2], [0, 2, 3]] if way > 0 else [[2, 1, 0], [3, 2, 0]], [[a, 1], [b, 1], [b, 0], [a, 0]], np.repeat([c], 4, 0), np.repeat([np.cross(f, up)*way], 4, 0))


# ---------------------------------------------------------------- pictures
def materials(g, spec, seed, m):
    """What an alpine level needs on top of a country one."""
    p = spec["palette"]
    night, brand = spec.get("time") == "night", spec.get("brand", "MURMEL RING")
    photo = lambda name, tone, keep=.5, contrast=1.05: image(toned(name, tone, 1024, contrast, keep))
    m["cliff"] = g.material("cliff", photo("cliff", (np.array(p["rock"][0]) + np.array(p["rock"][1]))*.47, .15, 1.15))
    m["turf"] = g.material("turf", tx.grass(seed + 3, p), double=True)
    m["grass"] = g.material("grass", tx.hillside(seed + 3, p))
    m["tape"] = g.material("tape", tape(brand), rough=.5, double=True)
    m["net"] = g.material("net", net(), alpha="MASK", cutoff=.4, rough=.6, double=True)
    m["boulder"] = g.material("boulder", photo("cliff", (np.array(p["rock"][0])*.4 + np.array(p["rock"][1])*.9), .4, 1.2))
    m["pave"] = g.material("pave", photo("paving", (104, 101, 95), .4))
    m["boards"] = g.material("boards", photo("boards", p.get("boards", (122, 78, 48)), .6, 1.1), rough=.85)
    m["timber"] = g.material("timber", photo("boards", np.array(p.get("boards", (122, 78, 48)))*.85 + 18, .3), rough=.9)
    m["shakes"] = g.material("shakes", photo("shakes", (84, 82, 82), .6, 1.0), rough=.9)
    m["plaster"] = g.material("plaster", photo("plaster", (168, 161, 145), .3, 1.0), rough=.9)
    m["slab"] = g.material("slab", photo("concrete", np.array(p["concrete"])*.86, .4, 1.15), rough=.9, double=True)
    m["steel"] = g.material("steel", color=(.36, .38, .40, 1), rough=.5)
    m["stake"] = g.material("stake", color=(.62, .62, .60, 1), rough=.6)
    m["rope"] = g.material("rope", color=(.05, .05, .06, 1), rough=.6)
    m["sheet"] = g.material("sheet", color=(.16, .17, .19, 1), rough=.5)
    m["gold"] = g.material("gold", color=(.75, .52, .14, 1), rough=.35)
    m["hay"] = g.material("hay", photo("grass", (176, 148, 88), .1, 1.1), rough=1)
    m["cabin"] = g.material("cabin", cabin(), rough=.3)
    m["kerb"] = g.material("kerb", kerb(seed + 20), rough=.8)
    m["adverts"] = g.material("adverts", adverts(brand), rough=.6)
    window, glow = panes(seed + 21, night)
    m["pane"] = g.material("pane", window, glow=glow, rough=.35)
    m["door"] = g.material("door", door(p), rough=.8)
    m["flowers"] = g.material("flowers", flowers(seed + 22), alpha="MASK", cutoff=.4, double=True)
    m["clock"] = g.material("clock", clock(), rough=.5)
    m["banner"] = g.material("banner", banner(brand), rough=.8)


def kerb(seed, n=512):
    a = np.zeros((n//2, n, 3)) + np.array([222, 220, 212])
    a[:, :n//2] = (176, 30, 28)
    worn = step(noise(n, .2, seed, 1.2)[:n//2], .45, .8)[..., None]
    return image(a*(1 - .45*worn)*(.82 + .25*noise(n, .03, seed + 1, .8)[:n//2, :, None]))


def adverts(brand, w=1024, h=256):
    im = Image.new("RGB", (w, h*len(BOARDS)))
    d = ImageDraw.Draw(im)
    for k, (text, role, back, ink) in enumerate(BOARDS):
        text = text if k else brand
        d.rectangle([0, k*h, w, (k + 1)*h], fill=back)
        d.rectangle([10, k*h + 10, w - 11, (k + 1)*h - 11], outline=ink, width=6)
        size = 170
        while d.textbbox((0, 0), text, font=face(role, size))[2] > w*.88:
            size -= 4
        box_ = d.textbbox((0, 0), text, font=face(role, size))
        d.text(((w - box_[0] - box_[2])/2, k*h + (h - box_[1] - box_[3])/2), text, font=face(role, size), fill=ink)
    return im


def tape(brand, w=2048, h=96):
    """Barrier tape: white, red edges, and the circuit's own name over and over."""
    im = Image.new("RGB", (w, h), (232, 232, 228))
    d = ImageDraw.Draw(im)
    for k, (text, ink) in enumerate(((brand, (178, 32, 34)), ("MOTOGI", (40, 42, 48)), (brand, (178, 32, 34)), ("BRAMONTI", (20, 92, 62)))):
        f = face("autobahn", 52)
        x = d.textbbox((0, 0), text, font=f)
        d.text((w*(k + .5)/4 - (x[0] + x[2])/2, h/2 - (x[1] + x[3])/2), text, font=f, fill=ink)
        d.rectangle([w*k//4, 0, w*k//4 + 54, h], fill=(198, 40, 36))
    return im


def net(n=256):
    """Orange plastic netting, one metre square, slots between its strands."""
    a = np.zeros((n, n, 4)) + np.array([226, 92, 40, 0])
    y, x = np.mgrid[:n, :n]
    hold = ((y % 32) < 13) | ((x + 16*((y//32) % 2)) % 32 < 9)
    a[..., 3] = 255*hold
    a[..., :3] *= (.86 + .14*noise(n, .1, 5))[..., None]
    return image(a)


def panes(seed, night, n=512):
    """Four windows with shutters side by side, and which panes are lit."""
    rng = np.random.default_rng(seed)
    im, lit = Image.new("RGB", (4*n, n)), Image.new("RGB", (4*n, n))
    d, e = ImageDraw.Draw(im), ImageDraw.Draw(lit)
    for k, c in enumerate(((44, 84, 58), (150, 42, 34), (52, 78, 112), (120, 78, 44))):
        x = k*n
        d.rectangle([x, 0, x + n, n], fill=c)
        for s in (0, 1):                                  # slatted shutters
            x0 = x + (0 if s == 0 else int(n*.73))
            for y in range(20, n - 20, 22):
                d.rectangle([x0 + 18, y, x0 + int(n*.27) - 18, y + 9], fill=tuple(int(v*.62) for v in c))
        a, b = x + int(n*.27), x + int(n*.73)
        d.rectangle([a, 0, b, n], fill=(226, 220, 206))
        for i in range(2):
            for j in range(2):
                q = [a + 18 + i*(b - a - 18)//2, 18 + j*(n - 18)//2]
                q += [a + (i + 1)*(b - a - 18)//2, (j + 1)*(n - 18)//2]
                for y in range(q[1], q[3]):               # a strip of sky in the glass, and curtains
                    t = (y - q[1])/(q[3] - q[1])
                    d.line([q[0], y, q[2], y], fill=(int(46 + 52*(1 - t)), int(58 + 62*(1 - t)), int(70 + 72*(1 - t))))
                d.polygon([(q[0] if i == 0 else q[2], q[1]), (q[0] + (q[2] - q[0])*(.45 if i == 0 else .55), q[1]), (q[0] if i == 0 else q[2], q[3])], fill=(196, 190, 178))
                if night and rng.random() < .85:
                    e.rectangle(q, fill=(236, 170, 84) if k != 2 else (30, 24, 14))
    return im, lit


def door(p, n=256):
    im = image(toned("boards", np.array(p.get("boards", (122, 78, 48)))*.8, n, 1.1, .5)).resize((n, 2*n))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, n - 1, 2*n - 1], outline=(228, 222, 206), width=20)
    d.rectangle([64, 70, n - 64, 210], fill=(62, 76, 88), outline=(70, 44, 28), width=8)
    d.ellipse([n - 60, n - 8, n - 44, n + 8], fill=(190, 160, 90))
    return im


def flowers(seed, w=1024, h=256):
    c = tx.Card(w*2, h*2, seed)
    for x in np.arange(0, 2*w, 64):
        c.blob(x, 330, 80, 130, 90, 14, (22, 52, 20), (84, 126, 48))
    for x in np.arange(20, 2*w, 46):
        col = [(206, 28, 40), (226, 60, 90), (240, 236, 232)][int(c.rng.integers(3))]
        c.blob(x, 230 + c.rng.uniform(-60, 90), 46, 50, 26, 12, np.array(col)*.7, col)
    return c.done()


def clock(n=256):
    im = Image.new("RGB", (n, n), (226, 218, 200))
    d = ImageDraw.Draw(im)
    d.ellipse([10, 10, n - 10, n - 10], fill=(24, 40, 78), outline=(206, 166, 70), width=8)
    for k in range(12):
        a = k*math.pi/6
        d.line([n/2 + math.sin(a)*88, n/2 - math.cos(a)*88, n/2 + math.sin(a)*106, n/2 - math.cos(a)*106], fill=(220, 184, 90), width=9)
    d.line([n/2, n/2, n/2 + 46, n/2 - 34], fill=(232, 200, 110), width=11)
    d.line([n/2, n/2, n/2 - 14, n/2 - 92], fill=(232, 200, 110), width=7)
    return im


def banner(brand, n=256):
    im = Image.new("RGB", (4*n, 4*n), (250, 246, 236))
    d = ImageDraw.Draw(im)
    for k, (a, b) in enumerate((((178, 32, 34), (250, 246, 236)), ((28, 66, 128), (250, 246, 236)), ((250, 246, 236), (178, 32, 34)), ((240, 184, 40), (30, 34, 44)))):
        x = k*n
        d.rectangle([x, 0, x + n, 4*n], fill=a)
        d.polygon([(x + 30, 3*n + 120), (x + n/2, 3*n - 40), (x + n - 30, 3*n + 120)], fill=b)          # a peak
        t = Image.new("L", (4*n - 300, n), 0)
        ImageDraw.Draw(t).text(((4*n - 300)/2, n/2), brand, font=face("tall", 150), fill=255, anchor="mm")
        t = t.rotate(90, expand=True)
        im.paste(b, (x, 10), t)
    return im


def cabin(n=256):
    im = Image.new("RGB", (n, n), (186, 34, 32))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 40, n, 140], fill=(40, 52, 62))
    for x in (0, n//2 - 6, n - 12):
        d.rectangle([x, 40, x + 12, 140], fill=(186, 34, 32))
    d.rectangle([0, 180, n, 196], fill=(244, 240, 230))
    return im
