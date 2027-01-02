"""Build a low-poly rally car the way Sega Rally 2 did, from a small Python spec.

    pip install bpy numpy pillow
    python3 tools/carkit/build.py tools/carkit/cars/oso_motor_co_jammer_xt.py out/

Coordinates while modeling: metres, X right, Y up, Z forward, ground at Y = 0 and Z = 0
halfway between the axles. The GLB is written in glTF's own convention (Y up, front +Z).
Only the right half is authored. Everything is mirrored except the paint.
"""
import json
import math
import re
from collections import defaultdict
from contextlib import contextmanager, nullcontext

import numpy as np

import crew

SHEETS = ("left", "right", "rear", "front", "top")


def curve(points, t):
    """Monotone cubic through (t, value...) rows. It never overshoots its control points."""
    p = np.array(sorted(points), float)
    x, y = p[:, 0], p[:, 1:]
    if len(p) == 1:
        return y[0].copy()
    t = min(max(t, x[0]), x[-1])
    i = min(max(int(np.searchsorted(x, t)) - 1, 0), len(p) - 2)
    h = np.diff(x)
    d = np.diff(y, axis=0) / h[:, None]
    def slope(k):
        if k == 0:
            return d[0]
        if k == len(p) - 1:
            return d[-1]
        a, b, u, v = d[k-1], d[k], 2*h[k] + h[k-1], h[k] + 2*h[k-1]
        with np.errstate(divide="ignore", invalid="ignore"):
            m = (u + v) / (u/a + v/b)
        return np.where(a*b > 0, m, 0.0)
    s, a, b = (t - x[i]) / h[i], slope(i), slope(i + 1)
    return ((1 + 2*s)*(1-s)**2*y[i] + s*(1-s)**2*h[i]*a + s*s*(3 - 2*s)*y[i+1] + s*s*(s-1)*h[i]*b)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x*x*(3 - 2*x)


LENSES = ("lens", "spot", "tail")      # round pictures in the atlas, mapped flat onto discs


class Lens:
    """Maps a round lamp picture onto a disc."""

    def __init__(self, name, c, u, v, r):
        self.name, self.c, self.u, self.v, self.r = name, c, u, v, r

    def mirrored(self):
        f = np.array((-1, 1, 1))
        return Lens(self.name, self.c*f, self.u*f, self.v*f, self.r)

    def at(self, p):
        d = np.asarray(p) - self.c
        return float(d @ self.u)/self.r, float(d @ self.v)/self.r


NAME = re.compile(r"[a-z][a-z0-9]*$")


def part_of(part):
    """(slot, option) for a face of a detachable part such as "body_part_wing_rally", or None for the car itself."""
    if "_part_" not in part:
        return None
    slot, option = part.split("_part_", 1)[1].split("_")
    return slot, option


def base_of(part):
    """The mesh a part's face belongs to without its part name: body, lamps_head, lamps_brake, interior."""
    return part.split("_part_", 1)[0]


class Mesh:
    """Faces as author-space points. Each face knows its part, its paint sheet and whether it is mirrored."""

    def __init__(self):
        self.faces = []   # part, sheet, points
        self.hard = []    # edges that stay crisp whatever their angle, as point pairs
        self.openings = []   # window outlines for the painter: sheet, points
        self.current = None      # (slot, option) while a detachable part is being built
        self.catalog = {}        # slot: options, in the order the car file builds them
        self.see_own = True      # whether surface() and under() see the part being built, as a car's own extras expect

    @contextmanager
    def part(self, slot, option="rally"):
        """Everything added inside becomes one detachable option of a slot, such as m.part("wing", "rally").

        It goes in its own GLB node, body_part_wing_rally_lod0, so a trim can leave it off or swap it for another option.
        """
        if not (NAME.match(slot) and NAME.match(option)) or option == "none":
            raise ValueError(f"part {slot!r}, {option!r}: use lower-case letters and digits, and not 'none'")
        if self.current is not None and self.current != (slot, option):
            raise ValueError(f"part {slot}/{option} inside part {self.current[0]}/{self.current[1]}")
        options = self.catalog.setdefault(slot, [])
        if option not in options:
            options.append(option)
        before, self.current = self.current, (slot, option)
        try:
            yield self
        finally:
            self.current = before

    def _sees(self, part, parts):
        """Surface queries see the car itself and the part being built, never other parts, so options don't move each other."""
        if base_of(part) not in parts:
            return False
        own = part_of(part)
        return own is None or (self.see_own and own == self.current)

    def face(self, part, sheet, pts, toward=None, mirror=True):
        if self.current is not None and "_part_" not in part:
            part = f"{part}_part_{self.current[0]}_{self.current[1]}"
        q = []
        for p in pts:     # drop repeated corners, so a collapsed quad becomes a triangle
            p = np.array(p, float)
            if not q or np.linalg.norm(p - q[-1]) > 1e-4:
                q.append(p)
        if len(q) > 1 and np.linalg.norm(q[0] - q[-1]) <= 1e-4:
            q.pop()
        if len(q) < 3:
            return
        n = newell(q)
        if np.linalg.norm(n) < 1e-7:
            return
        if mirror and max(abs(p[0]) for p in q) < 1e-6:
            return        # lies on the mirror plane, so it would be an inner wall
        if toward is not None and np.dot(n, toward) < 0:
            q.reverse()
        self.faces.append((part, sheet, q))
        if mirror:
            other = sheet.mirrored() if isinstance(sheet, Lens) else {"right": "left", "left": "right"}.get(sheet, sheet)
            self.faces.append((part, other, [p * (-1, 1, 1) for p in reversed(q)]))

    def grid(self, part, sheet, rows, toward, mirror=True, skip=lambda i, j: False):
        for i in range(len(rows) - 1):
            for j in range(len(rows[i]) - 1):
                if not skip(i, j):
                    self.face(part, sheet, (rows[i][j], rows[i][j+1], rows[i+1][j+1], rows[i+1][j]), toward, mirror)

    def surface(self, side, a, b, out=0.0, parts=("body",)):
        """Point on the finished skin, moved out by a few millimetres. Place lamps, badges and stems with it.

        front/rear take (x, y), top takes (x, z), right takes (z, y).
        """
        ax, i, j, sign = {"front": (2, 0, 1, 1), "rear": (2, 0, 1, -1), "top": (1, 0, 2, 1), "right": (0, 2, 1, 1)}[side]
        best = None
        for part, _, q in self.faces:
            if not self._sees(part, parts):
                continue
            for k in range(1, len(q) - 1):
                p0, p1, p2 = q[0], q[k], q[k+1]
                d = (p1[i]-p0[i])*(p2[j]-p0[j]) - (p2[i]-p0[i])*(p1[j]-p0[j])
                if abs(d) < 1e-9:
                    continue
                u = ((a-p0[i])*(p2[j]-p0[j]) - (p2[i]-p0[i])*(b-p0[j]))/d
                v = ((p1[i]-p0[i])*(b-p0[j]) - (a-p0[i])*(p1[j]-p0[j]))/d
                if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
                    t = p0[ax] + u*(p1[ax]-p0[ax]) + v*(p2[ax]-p0[ax])
                    if best is None or t*sign > best*sign:
                        best = t
        if best is None:
            raise ValueError(f"No {side} surface at {a}, {b}")
        pt = [0, 0, 0]
        pt[i], pt[j], pt[ax] = a, b, best + sign*out
        return tuple(pt)

    def crease(self, points):
        """Keep the edges along these points hard on both sides of the car."""
        for a, b in zip(points, points[1:]):
            a, b = np.array(a, float), np.array(b, float)
            self.hard += [(a, b), (a*(-1, 1, 1), b*(-1, 1, 1))]

    def patch(self, part, side, outline, out=.008, n=3, sheet=None, mirror=True, rim=True):
        """Shaped lamp, badge or name strip laid on the skin. outline is four corners as for surface().

        It keeps the paint projection of that side, so draw the lens or lettering at the same place in the livery.
        """
        (a, b, c, d) = [np.array(p, float) for p in outline]
        ok = ("body", "glass")
        rows = []
        for i in range(n + 1):
            u = i/n
            rows.append([np.array(self.surface(side, *((a*(1-v) + b*v)*(1-u) + (d*(1-v) + c*v)*u), out, ok)) for v in (0, .5, 1)])
        toward = {"front": (0, 0, 1), "rear": (0, 0, -1), "right": (1, 0, 0), "top": (0, 1, 0)}[side]
        self.grid(part, sheet or side, rows, toward, mirror)
        if rim:
            ring = rows[0] + [row[-1] for row in rows[1:]] + rows[-1][-2::-1] + [row[0] for row in rows[-2:0:-1]]
            mid, back = np.mean(ring, axis=0), np.array(toward, float)*(out + .012)
            for p, q in zip(ring, ring[1:] + ring[:1]):
                self.face(part if part == "body" else "body", "black", [p, q, q - back, p - back], (p + q)/2 - mid, mirror)

    # ----- closed attachments -----
    def solid(self, part, sheet, corners, quads, mirror):
        c = np.mean(corners, axis=0)
        for q in quads:
            pts = [np.array(corners[k], float) for k in q]
            self.face(part, sheet, pts, np.mean(pts, axis=0) - c, mirror)

    def box(self, part, sheet, lo, hi, taper=(1, 1), shift=(0, 0), mirror=True):
        """Box from lo to hi. taper scales the top in X and Z, shift slides the top in X and Z."""
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        cx, cz = (x0 + x1)/2, (z0 + z1)/2
        base = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        pts = [(x, y0, z) for x, z in base] + [
            (cx + (x - cx)*taper[0] + shift[0], y1, cz + (z - cz)*taper[1] + shift[1]) for x, z in base]
        self.solid(part, sheet, pts, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mirror)

    def under(self, x, z, parts=("body",)):
        """Height of the lowest body point above the road at (x, z), or None where there is no body."""
        best = None
        for part, sheet, q in self.faces:
            if not self._sees(part, parts) or sheet == "tyre":
                continue
            for k in range(1, len(q) - 1):
                a, b, c = q[0], q[k], q[k+1]
                d = (b[0]-a[0])*(c[2]-a[2]) - (c[0]-a[0])*(b[2]-a[2])
                if abs(d) < 1e-9:
                    continue
                u = ((x-a[0])*(c[2]-a[2]) - (c[0]-a[0])*(z-a[2]))/d
                v = ((b[0]-a[0])*(z-a[2]) - (x-a[0])*(b[2]-a[2]))/d
                if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
                    y = a[1] + u*(b[1]-a[1]) + v*(c[1]-a[1])
                    best = y if best is None else min(best, y)
        return best

    def mudflaps(self, spec, bottom=.06, reach=.10):
        """A flap behind each wheel, hung from the body. Its top edge follows the floor and the flank and ends inside them.

        bottom is the height off the road. reach is how far the flap may climb the flank to cover the outer part of the tyre.
        Outside another part they become the part mudflaps/rally, so a trim can leave them off.
        """
        with self.part("mudflaps", "rally") if self.current is None else nullcontext():
            self._mudflaps(spec, bottom, reach)

    def _mudflaps(self, spec, bottom, reach):
        half, wide = spec["track"]/2, spec["wheel_width"]/2
        for axle in spec["axles"]:
            z = axle - spec["arch_radius"] - .025          # just behind the wheel opening
            floor = self.under(half - wide, z)
            x0, x1 = half - wide, half + wide
            while x1 > x0 + .05:                           # no wider than the body it hangs from
                y = self.under(x1, z)
                if y is not None and y < floor + reach:
                    break
                x1 -= .005
            xs = [x0 + (x1 - x0)*k/3 for k in range(4)]
            top = [(x, self.under(x, z) + .012, z) for x in xs]
            low = [(x, bottom, z - .015) for x in xs]      # it trails a little
            back = lambda p: (p[0], p[1], p[2] - .018)
            for k in range(3):
                self.face("body", "tyre", [low[k], low[k+1], top[k+1], top[k]], (0, 0, 1))
                self.face("body", "tyre", [back(p) for p in (low[k], low[k+1], top[k+1], top[k])], (0, 0, -1))
            self.face("body", "tyre", [low[0], low[3], back(low[3]), back(low[0])], (0, -1, 0))
            self.face("body", "tyre", [low[0], top[0], back(top[0]), back(low[0])], (-1, 0, 0))
            self.face("body", "tyre", [low[3], top[3], back(top[3]), back(low[3])], (1, 0, 0))

    def disc(self, part, sheet, centre, radius, axis=(0, 0, 1), n=10, depth=0.0, mirror=True):
        """Flat lamp or cap facing axis. depth adds a rim going back from the face."""
        c, a = np.array(centre, float), np.array(axis, float)
        a /= np.linalg.norm(a)
        u = np.cross(a, (0, 1, 0) if abs(a[1]) < .9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        v = np.cross(a, u)
        if sheet in LENSES:
            sheet = Lens(sheet, c, u, v, radius)
        ring = [c + radius*(math.cos(2*math.pi*k/n)*u + math.sin(2*math.pi*k/n)*v) for k in range(n)]
        for k in range(0, n - 2, 2):          # quads fanned from one corner
            self.face(part, sheet, [ring[0], ring[k+1], ring[k+2], ring[(k+3) % n]] if k + 3 < n else [ring[0], ring[k+1], ring[k+2]], a, mirror)
        if depth:
            for k in range(n):
                p, q = ring[k], ring[(k+1) % n]
                self.face(part, "black", [p, q, q - a*depth, p - a*depth], (p + q)/2 - c, mirror)
            if isinstance(sheet, Lens) and sheet.name == "spot":        # stands clear of the car, so the chase camera sees its back
                self.disc(part, "black", c - a*depth, radius, -a, n, 0, mirror)

    def tube(self, part, sheet, a, b, radius, n=6, mirror=True, ends=True):
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a)/np.linalg.norm(b - a)
        u = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        off = [radius*(math.cos(2*math.pi*k/n)*u + math.sin(2*math.pi*k/n)*v) for k in range(n)]
        for k in range(n):
            o, p = off[k], off[(k+1) % n]
            self.face(part, sheet, [a + o, a + p, b + p, b + o], o + p, mirror)
        if ends:
            self.face(part, sheet, [a + o for o in off], -d, mirror)
            self.face(part, sheet, [b + o for o in off], d, mirror)


def newell(p):
    p = np.asarray(p)
    q = np.roll(p, -1, axis=0)
    return np.cross(p, q).sum(axis=0) / 2


# ---------------------------------------------------------------- body skin
class Skin:
    """One continuous body surface, laid out as strips between named feature lines."""

    def __init__(self, spec, level):
        self.s, self.level, self.mesh = spec, level, Mesh()
        self.build()

    def stations(self):
        s, lv = self.s, self.level
        # Around each wheel the stations fall on the arch circle, so the arch edge is a row of vertices.
        angles = {0: (0, 20, 42, 66, 90, 114, 138, 160, 180), 1: (0, 28, 60, 90, 120, 152, 180), 2: (0, 45, 90, 135, 180)}[lv]
        z = {}
        for zc in s["axles"]:
            for a in angles:
                z[round(zc + s["arch_radius"]*math.cos(math.radians(a)), 4)] = "arch"
        g = s["cabin"]
        keys = [(g["cowl"], 0), (g["tail"], 0)]
        for a, b in g["windows"]:
            keys += [(a, 0), (b, 0)]
        keys += [(v[0], v[1]) if isinstance(v, (tuple, list)) else (v, 0) for v in s["stations"]]
        self.fixed = set()
        for v, minimum in keys:
            if minimum and lv >= minimum:
                continue
            v = round(v, 4)
            near = [k for k in z if abs(k - v) < .03]
            if near and minimum == 0 and z[near[0]] == "arch" and v not in (s["length"][0], s["length"][1]):
                self.fixed.add(v)
            z[v] = "key"
        for end, key, sign in ((s["length"][1], "nose", 1), (s["length"][0], "rump", -1)):
            z[round(end, 4)] = "end"
            c = s[key].get("corner", .16)
            for k in {0: (1, .45, .13), 1: (1, .3), 2: (.6,)}[lv]:
                z[round(end - sign*c*k, 4)] = "corner"
        return sorted(z)

    def arch(self, z):
        s = self.s
        for zc in s["axles"]:
            d = abs(z - zc)
            if d < s["arch_radius"] - 1e-3:
                return s["wheel_radius"] + math.sqrt(s["arch_radius"]**2 - d*d)
        return None

    def round_corner(self, z):
        """How far the flank pulls in near the ends, a quarter circle seen from above."""
        for end, key in ((self.s["length"][1], "nose"), (self.s["length"][0], "rump")):
            c = self.s[key].get("corner", .16)
            t = 1 - abs(end - z)/c
            if t > 0:
                return c*(1 - math.sqrt(max(0, 1 - min(t, 1)**2)))*self.s[key].get("tuck", .6)
        return 0.0

    def flare(self, z, y):
        s, best = self.s, 0
        for zc in s["axles"]:
            d = math.hypot(z - zc, y - s["wheel_radius"]) - s["arch_radius"]
            best = max(best, 1 - ease(max(d, 0)/s.get("flare_width", .16)))
        return best*s.get("flare", .03)

    def warp(self, z, line, xf, top):
        """Extra Z that rounds the nose, tail and cowl. line is 0 at the sill and 1 at the belt, xf is 1 at the flank and 0 at the centre."""
        s, dz = self.s, 0.0
        for end, key, sign in ((s["length"][1], "nose", 1), (s["length"][0], "rump", -1)):
            c = s[key]
            w = ease(1 - abs(z - end)/c.get("blend", .45))
            if w:
                dz += sign*w*(float(curve(c["rake"], line)[0]) + c["bulge"]*(1 - xf*xf))
        if top:
            g = s["cabin"]
            dz += g.get("cowl_bulge", .1)*(1 - xf*xf)*ease(1 - abs(z - g["cowl"])/.4)
            dz -= g.get("tail_bulge", .04)*(1 - xf*xf)*ease(1 - abs(z - g["tail"])/.25)
        return dz

    def layout(self):
        """One entry per row from sill to belt: line below, line above, blend, height fraction, inside the bumper."""
        lines, lv = self.s["lines"], self.level
        keep = [i for i, l in enumerate(lines) if lv < l.get("until", 9)]
        step = self.s.get("bumper") if lv < 2 else None
        top = next((i for i in keep if step and lines[i]["name"] == step["line"]), None)
        out = []
        for a, b in zip(keep, keep[1:] + [None]):
            if a == top:
                out.append((a, a, 0, a/(len(lines) - 1), True))     # upper lip of the bumper, then the body behind it
            if b is None:
                out.append((a, a, 0, 1.0, False))
                break
            n = lines[a].get("split", 1) if lv == 0 else 1
            out += [(a, b, k/n, (a + k/n*(b - a))/(len(lines) - 1), top is not None and a < top) for k in range(n)]
        return out

    def bumper_out(self, z):
        c = self.s.get("bumper")
        if not c or self.level > 1 or self.arch(z) is not None:
            return 0.0
        edge = self.s["arch_radius"] - 1e-3
        return c["out"] if z > max(self.s["axles"]) + edge or z < min(self.s["axles"]) - edge else 0.0

    def side_row(self, z):
        """Points from sill to belt at one station."""
        s, lines = self.s, self.s["lines"]
        pts = [curve(l["points"], z) for l in lines]
        rows = []
        for a, b, u, t, bump in self.layout():
            p, q = pts[a], pts[b]
            x, y = p*(1-u) + q*u
            if lines[a].get("round") and u:
                r, w = pts[a-1] if a else p, pts[b+1] if b + 1 < len(pts) else q
                x = (.5*((2*p) + (q-r)*u + (2*r - 5*p + 4*q - w)*u*u + (3*p - r - 3*q + w)*u**3))[0]
            rows.append((x, y, t, bump))
        rows = np.array(rows, float)
        arch = self.arch(z)
        if arch is not None:
            y = rows[:, 1].copy()
            top = self.shoulder_index()
            lo, hi = y[0], y[top]
            if arch > hi - .03:
                raise ValueError(f"Arch top {arch:.2f} reaches the shoulder {hi:.2f} at z={z:.2f}. Lower arch_radius or raise the shoulder.")
            new = y.copy()
            new[:top+1] = arch + (y[:top+1] - lo)/(hi - lo)*(hi - arch)
            rows[:, 0], rows[:, 1] = np.interp(new, y, rows[:, 0]), new
        rows[:, 0] += [self.flare(z, y) for y in rows[:, 1]]
        rows[:, 0] -= self.round_corner(z)
        rows[:, 0] += rows[:, 3]*self.bumper_out(z)
        return rows

    def shoulder_index(self):
        names = [l["name"] for l in self.s["lines"]]
        return next(i for i, e in enumerate(self.layout()) if names[e[0]] == "shoulder" and e[2] == 0 and not e[4])

    def build(self):
        s, m, g, lv = self.s, self.mesh, self.s["cabin"], self.level
        Z = self.stations()
        frac = {0: (1, .9, .62, .32, 0), 1: (1, .9, .45, 0), 2: (1, .88, 0)}[lv]
        side, deck = [], []
        for z in Z:
            row = self.side_row(z)
            side.append([np.array((x, y, z + self.warp(z, t, 1, t > .99) + self.push(z, b))) for x, y, t, b in row])
            bx, by = row[-1][0], row[-1][1]
            crown = float(curve(s["crown"], z)[0])
            deck.append([np.array((bx*f, by + crown*(1 - f*f), z + self.warp(z, 1, f, True))) for f in frac])
        self.Z, self.side, self.deck = Z, side, deck
        i0, i1 = Z.index(round(g["tail"], 4)), Z.index(round(g["cowl"], 4))
        m.grid("body", "right", side, (1, .2, 0))
        m.grid("body", "top", deck, (0, 1, 0), skip=lambda i, j: i0 <= i < i1)

        # nose and tail panels share their border with the last station
        for end, i, sheet, toward in (("nose", -1, "front", (0, 0, 1)), ("rump", 0, "rear", (0, 0, -1))):
            rows = []
            n = len(side[i])
            for j in range(n):
                p = side[i][j]
                _, _, _, line, bump = self.layout()[j]
                rows.append([np.array((p[0]*f, p[1] + (deck[i][k][1] - deck[i][0][1])*(j/(n-1)), Z[i] + self.warp(Z[i], line, f, j == n - 1) + self.push(Z[i], bump)))
                             for k, f in enumerate(frac)])
            rows[-1] = deck[i]
            self.panel(rows, sheet, toward, s[end].get("recess", []) if lv == 0 else [])

        self.creases(side, deck, i0, i1)
        self.underside()
        self.greenhouse(i0, i1, frac)
        self.fenders()
        self.arch_lips()

    def push(self, z, bump):
        """The bumper also stands proud along the car, fading in from the wheel."""
        if not bump or not self.bumper_out(z):
            return 0.0
        s = self.s
        end, axle, sign = (s["length"][1], max(s["axles"]), 1) if z > 0 else (s["length"][0], min(s["axles"]), -1)
        near = axle + sign*s["arch_radius"]
        return sign*s["bumper"]["out"]*ease((z - near)/(end - near))

    def creases(self, side, deck, i0, i1):
        """Hard edges the designer chose, plus the ones every car has."""
        m, lines = self.mesh, self.s["lines"]
        for j, (a, _, u, _, bump) in enumerate(self.layout()):
            c = lines[a].get("crease")
            if c and u == 0 and not bump:
                z0, z1 = c if isinstance(c, tuple) else (-99, 99)
                m.crease([row[j] for z, row in zip(self.Z, side) if z0 <= z <= z1])
            if bump and u == 0 and j + 1 < len(self.layout()) and self.layout()[j+1][0] == a:
                for keep in (lambda z: z > 0, lambda z: z < 0):
                    for k in (j, j + 1):
                        m.crease([row[k] for z, row in zip(self.Z, side) if self.bumper_out(z) and keep(z)])
        m.crease([row[0] for row in side])
        for i in (i0, i1):
            m.crease(deck[i])

    def fenders(self):
        """Separate round wings that stand out from the body. Each is a dome over its wheel that plunges into the skin.

        fender: {"x": outer face, "inner": where it ends inside the body, "up": height of the dome above the wheel centre,
        "nose" and "tail": (reach towards the end of the car, reach towards the door)}
        """
        s, m, c = self.s, self.mesh, self.s.get("fender")
        if not c:
            return
        steps, arcs = {0: (12, (0, 14, 34, 56, 76, 90)), 1: (8, (0, 22, 52, 90)), 2: (5, (0, 40, 90))}[self.level]
        R, yc = s["arch_radius"], s["wheel_radius"]
        low = -math.degrees(math.asin(min(1, c.get("drop", .09)/R)))
        for zc in s["axles"]:
            sign = 1 if zc > 0 else -1
            end, door = c["nose" if zc > 0 else "tail"]
            rows, back = [], []
            for k in range(steps + 1):
                a = math.radians(low + (180 - 2*low)*k/steps)         # 0 points at the end of the car, 180 at the door
                ca, sa = math.cos(a), math.sin(a)
                reach = np.array(((end if ca > 0 else door)*ca, c["up"]*sa if sa > 0 else R*sa))
                start = np.array((R*ca, R*sa))
                row = []
                for t in map(math.radians, arcs):
                    q = start + (reach - start)*math.sin(t)
                    row.append(np.array((c["inner"] + (c["x"] - c["inner"])*math.cos(t)**.8, yc + q[1], zc + sign*q[0])))
                rows.append(row)
                back.append(row[0]*(0, 1, 1) + (c["x"] - .14, 0, 0))
            centre = np.array((c["inner"], yc, zc))
            for i in range(steps):
                for j in range(len(arcs) - 1):
                    q = [rows[i][j], rows[i][j+1], rows[i+1][j+1], rows[i+1][j]]
                    out = np.mean(q, axis=0) - centre
                    n = newell(q)
                    n = np.abs(n/(np.linalg.norm(n) or 1))
                    sheet = "right" if n[0] > .5 else "top" if n[1] > n[2] else ("front" if zc > 0 else "rear") if sign*out[2] > 0 else "right"
                    m.face("body", sheet, q, out)
                mid = (rows[i][0] + rows[i+1][0])/2
                m.face("body", "black", [rows[i][0], rows[i+1][0], back[i+1], back[i]], (centre - mid)*(0, 1, 1))
            for row, b in ((rows[0], back[0]), (rows[-1], back[-1])):    # close the two feet
                for j in range(len(arcs) - 1):
                    m.face("body", "black", [b, row[j], row[j+1]], (0, -1, 0))
            m.crease([r[0] for r in rows])

    def arch_lips(self):
        """A crisp raised band around each wheel opening."""
        s, m, c = self.s, self.mesh, self.s.get("arch_lip")
        if not c or self.level > 1:
            return
        R, w, out = s["arch_radius"], c["width"], c["out"]
        steps = 9 if self.level == 0 else 6
        for zc in s["axles"]:
            inner, edge, outer = [], [], []
            for k in range(steps + 1):
                a = math.radians(8 + 164*k/steps)
                at = lambda r: (zc + r*math.cos(a), s["wheel_radius"] + r*math.sin(a))
                p, q = at(R + .006), at(R + w)
                for shrink in range(1, 6):            # a low bonnet leaves less room above the wheel
                    try:
                        m.surface("right", *q)
                        break
                    except ValueError:
                        q = at(R + w*(1 - .17*shrink))
                xi, xo = m.surface("right", *p)[0], m.surface("right", *q)[0]
                inner.append(np.array((xi - .03, p[1], p[0])))
                edge.append(np.array((max(xi, xo) + out, p[1], p[0])))
                outer.append((np.array((max(xi, xo) + out*.75, q[1], q[0])), np.array((xo - .01, q[1] + .006*math.sin(a), q[0] + .006*math.cos(a)))))
            centre = np.array((0, s["wheel_radius"], zc))
            for k in range(steps):
                m.face("body", "right", [edge[k], edge[k+1], outer[k+1][0], outer[k][0]], (1, 0, 0))
                mid = (edge[k] + edge[k+1])/2
                m.face("body", "right", [outer[k][0], outer[k+1][0], outer[k+1][1], outer[k][1]], (mid - centre)*(0, 1, 1))
                m.face("body", "black", [inner[k], inner[k+1], edge[k+1], edge[k]], (centre - mid)*(0, 1, 1))
            m.crease(edge)
            m.crease([o[0] for o in outer])

    def panel(self, rows, sheet, toward, recesses):
        """End panel with optional pockets: (y0, y1, x1, depth) sinks the cells whose centre is inside."""
        m, sign = self.mesh, toward[2]
        depth = {}
        for i in range(len(rows) - 1):
            for j in range(len(rows[i]) - 1):
                c = np.mean([rows[i][j], rows[i][j+1], rows[i+1][j+1], rows[i+1][j]], axis=0)
                depth[i, j] = next((d for y0, y1, x1, d in recesses if y0 < c[1] < y1 and c[0] < x1), 0)
        for (i, j), d in depth.items():
            back = np.array((0, 0, -sign*d))
            q = [rows[i][j], rows[i][j+1], rows[i+1][j+1], rows[i+1][j]]
            m.face("body", sheet, [p + back for p in q], toward)       # paint the grille on it
            if d:
                mid = np.mean(q, axis=0)
                for (di, dj), (a, b) in {(-1, 0): (0, 1), (0, 1): (1, 2), (1, 0): (2, 3), (0, -1): (3, 0)}.items():
                    if j + dj < len(rows[0]) - 1 and not depth.get((i + di, j + dj), 0):
                        m.face("body", "black", [q[a], q[b], q[b] + back, q[a] + back], mid - (q[a] + q[b])/2)

    def underside(self):
        """Black floor and wheel wells. The skin stays closed from every road-level view."""
        s, m, inner = self.s, self.mesh, self.s.get("well_x", .54)
        floor = []
        for z, row in zip(self.Z, self.side):
            sill = float(curve(s["lines"][0]["points"], z)[1])
            a, p = self.arch(z), row[0]
            floor.append((np.array((inner, sill, p[2])), np.array((inner if a else p[0], sill, p[2])), np.array((0, sill, p[2] if a else p[2]))))
            if a is not None:
                floor[-1] = (floor[-1][0], floor[-1][0], floor[-1][2])
        for i in range(len(floor) - 1):
            a, b = floor[i], floor[i+1]
            m.face("body", "black", [a[2], a[0], b[0], b[2]], (0, -1, 0))
            if self.arch(self.Z[i]) is None and self.arch(self.Z[i+1]) is None and not self.spans_wheel(i):
                m.face("body", "black", [a[0], a[1], b[1], b[0]], (0, -1, 0))
        zc = lambda i: min(s["axles"], key=lambda c: abs(c - (self.Z[i] + self.Z[i+1])/2))
        for i in range(len(self.Z) - 1):
            if self.arch(self.Z[i]) is None and self.arch(self.Z[i+1]) is None:
                continue
            p, q = self.side[i][0], self.side[i+1][0]
            pi, qi = p*(0, 1, 1) + (inner, 0, 0), q*(0, 1, 1) + (inner, 0, 0)
            c = np.array(((p[0] + inner)/2, s["wheel_radius"], zc(i)))
            m.face("body", "black", [p, q, qi, pi], c - (p + q)/2)
            m.face("body", "black", [pi, qi, floor[i+1][0], floor[i][0]], (1, 0, 0))

    def spans_wheel(self, i):
        mid = (self.Z[i] + self.Z[i+1])/2
        return any(abs(mid - c) < self.s["arch_radius"] for c in self.s["axles"])

    # ----- cabin -----
    def greenhouse(self, i0, i1, frac):
        s, m, g, lv = self.s, self.mesh, self.s["cabin"], self.level
        pillars = sorted(g["pillars"])                     # (z at the belt, z at the roof), tail to cowl
        def ztop(z):
            return float(np.interp(z, [p[0] for p in pillars], [p[1] for p in pillars]))
        roof = lambda z: curve(g["roof"], z)               # x edge, y edge, crown
        band = g.get("banner", .85)                          # painted strip across the top of the windscreen
        up = {0: (0, .07, .5, band, .93, 1), 1: (0, .07, .5, .92, 1), 2: (0, .07, .92, 1)}[lv]
        tumble = lambda u: g.get("tumble", .02)*4*u*(1-u)
        glass_rows = lambda j: 1 <= j < len(up) - 2
        base = [self.side[i][-1] for i in range(i0, i1 + 1)]
        zs = self.Z[i0:i1+1]
        top = []
        for z in zs:
            zt = ztop(z)
            x, y, _ = roof(zt)
            top.append(np.array((x, y, zt)))
        arcs = g.get("screen_arc", (0, 0))                   # how far the windscreen and the tail window curve out of a flat plane
        def swell(z, u):
            a = arcs[0]*ease(1 - (g["cowl"] - z)/.7)*np.array((0, .5, .85)) + arcs[1]*ease(1 - (z - g["tail"])/.7)*np.array((0, .6, -.8))
            return a*4*u*(1-u)
        def lift(p, q, u, z):
            r = p*(1-u) + q*u
            return r + (tumble(u), 0, 0) + swell(z, u)
        side = [[lift(p, q, u, z) for u in up] for p, q, z in zip(base, top, zs)]
        is_window = lambda i: any(a - 1e-4 <= zs[i] and zs[i+1] <= b + 1e-4 for a, b in g["windows"])
        hole = lambda i, j: is_window(i) and glass_rows(j)
        m.grid("body", "right", side, (1, 0, 0), skip=hole)
        self.window(side, hole, (1, 0, 0), "glass_side")
        for a, b in g["windows"]:
            run = [i for i, z in enumerate(zs) if a - 1e-4 <= z <= b + 1e-4]
            lo, hi = 1, len(up) - 2
            pts = [side[i][lo] for i in run] + [side[run[-1]][j] for j in range(lo + 1, hi)] + [side[i][hi] for i in reversed(run)] + [side[run[0]][j] for j in range(hi - 1, lo, -1)]
            m.openings.append(("right", [(p[2], p[1]) for p in pts]))
        m.crease([row[-1] for row in side])
        m.crease(side[0])
        m.crease(side[-1])

        # roof, one row per side station, sharing the edge
        rows = []
        for p in top:
            c = roof(p[2])[2]
            end = lambda f, zt=p[2]: (g.get("screen_bulge", .06)*(1 - f*f)*ease(1 - abs(zt - top[-1][2])/.35)
                                      - g.get("rear_bulge", .03)*(1 - f*f)*ease(1 - abs(zt - top[0][2])/.35))
            rows.append([np.array((p[0]*f, p[1] + c*(1 - f*f), p[2] + end(f))) for f in frac])
        m.grid("body", "top", rows, (0, 1, 0))

        # Screens use the same heights as the side frames, so both sides of a pillar share their vertices.
        for deck_row, roof_row, toward, sheet, part, top_row, at in (
                (self.deck[i1], rows[-1], (0, .3, 1), "top", "glass_front", len(up) - (3 if lv == 0 else 2), zs[-1]),
                (self.deck[i0], rows[0], (0, .3, -1), "rear", "glass_rear", len(up) - 2, zs[0])):
            screen = [[a*(1-u) + b*u + (tumble(u)*f, 0, 0) + swell(at, u) for u in up] for a, b, f in zip(deck_row, roof_row, frac)]
            hole2 = lambda i, j: i >= 1 and 1 <= j < top_row
            m.grid("body", sheet, screen, toward, skip=hole2)
            self.window(screen, hole2, toward, part)
            pts = [r[1] for r in screen[1:]] + [r[top_row] for r in reversed(screen[1:])]
            pick = (lambda p: (p[2], p[0])) if sheet == "top" else (lambda p: (p[0], p[1]))
            m.openings.append((sheet, [pick(p) for p in pts] + [pick(p*(-1, 1, 1)) for p in reversed(pts)]))
        self.interior(side, rows, zs)

    def window(self, rows, hole, toward, part):
        """Glass goes in its own mesh, set 6 mm behind the frame."""
        n = np.array(toward, float)
        n /= np.linalg.norm(n)
        for i in range(len(rows) - 1):
            for j in range(len(rows[i]) - 1):
                if hole(i, j):
                    q = [p - n*.006 for p in (rows[i][j], rows[i][j+1], rows[i+1][j+1], rows[i+1][j])]
                    self.mesh.face("glass", part, q, toward)

    def interior(self, side, roof, zs):
        """Dark cabin behind the glass, so you never look through the far side of a one-sided skin."""
        s, m, g = self.s, self.mesh, self.s["cabin"]
        belt = [r[0]*(.96, 1, 1) for r in side]
        floor_y = min(b[1] for b in belt) - .34
        low = [max(floor_y, (self.arch(z) or 0) + .03) for z in zs]     # stay above the wheel wells
        for i in range(len(side) - 1):
            wall = [belt[i], belt[i+1], belt[i+1]*(1, 0, 1) + (0, low[i+1], 0), belt[i]*(1, 0, 1) + (0, low[i], 0)]
            m.face("interior", "cabin", wall, (-1, 0, 0))
            m.face("interior", "cabin", [wall[3], wall[2], wall[2]*(0, 1, 1), wall[3]*(0, 1, 1)], (0, 1, 0))
            lid = [roof[i][0]*(.97, .985, 1), roof[i+1][0]*(.97, .985, 1)]
            m.face("interior", "cabin", [lid[0], lid[1], roof[i+1][-1]*(1, .985, 1), roof[i][-1]*(1, .985, 1)], (0, -1, 0))
        for k, toward in ((0, (0, 0, 1)), (-1, (0, 0, -1))):
            b = belt[k]
            m.face("interior", "cabin", [b, b*(0, 1, 1), np.array((0, low[k], b[2])), np.array((b[0], low[k], b[2]))], toward)
        # Pillars seen from inside
        for i in range(len(side) - 1):
            if not any(a - 1e-4 <= zs[i] and zs[i+1] <= b + 1e-4 for a, b in g["windows"]):
                m.face("interior", "black", [side[i][0]*(.97, 1, 1), side[i+1][0]*(.97, 1, 1), side[i+1][-1]*(.97, .985, 1), side[i][-1]*(.97, .985, 1)], (-1, 0, 0))
        seat = g.get("seat_z", belt[-1][2] - 1.15)
        self.seat_nodes(g, seat, floor_y)
        if self.level:
            return
        w, by, front = belt[-1][0], belt[-1][1], belt[-1][2]
        m.box("interior", "trim", (0, by - .22, front - .42), (w*.97, by - .02, front - .05), taper=(1, .7), shift=(0, .05))
        m.box("interior", "trim", (.17, floor_y, seat - .1), (.57, floor_y + .14, seat + .38))
        shoulder = self.seats["seat_driver"][1] + crew.HEIGHT - 2*crew.HELMET[1]      # lower than a helmet, so heads show from behind
        m.box("interior", "trim", (.17, floor_y + .1, seat - .2), (.57, shoulder, seat - .06), taper=(.75, 1), shift=(0, -.1))
        ry = float(curve(g["roof"], top_mid(roof))[1]) - .05
        m.tube("interior", "trim", (w*.9, floor_y, seat - .4), (w*.72, ry, seat - .42), .02, 5, ends=False)
        m.tube("interior", "trim", (w*.72, ry, seat - .42), (0, ry, seat - .42), .02, 5, ends=False)
        m.tube("interior", "trim", (w*.72, ry, seat - .42), (.0, floor_y + .1, seat - .42), .018, 5, ends=False)
        crew.steering_wheel(m, self.seats["seat_driver"])

    def seat_nodes(self, g, seat, floor):
        """Where a seated figure's hips go. It is set from the roof down, so one figure fits a wedge and a van."""
        c = g.get("seats", {})
        z = c.get("z", seat + .18)
        head = z - .08
        top = min(float(curve(g["roof"], head)[1]) - c.get("drop", .05), floor + .98)
        x, side = c.get("x", .33), 1 if c.get("drive", "left") == "right" else -1
        self.seats = {"seat_driver": (side*x, top - crew.HEIGHT, z), "seat_codriver": (-side*x, top - crew.HEIGHT, z)}


def top_mid(roof):
    return (roof[0][0][2] + roof[-1][0][2])/2


# ---------------------------------------------------------------- wheel
def wheel(radius, width, rim, segments=18):
    """A revolved profile: hub, spokes, sidewall, tread, back. About 6 quads per segment, like the original."""
    m, h = Mesh(), width/2
    prof = [(h - .045, .05), (h - .05, rim - .012), (h - .004, rim), (h - .006, radius - .035), (h - .028, radius), (-h + .02, radius), (-h, rim)]
    pt = lambda x, r, a: np.array((x, r*math.sin(a), r*math.cos(a)))
    step = 2*math.pi/segments
    for k in range(segments):
        a, b = k*step, (k+1)*step
        for i, ((x0, r0), (x1, r1)) in enumerate(zip(prof, prof[1:])):
            mid = (a + b)/2
            out = {0: (1, 0, 0), 1: pt(.6, -1, mid), 2: (1, 0, 0), 3: pt(1, 1, mid), 5: (-1, 0, 0)}.get(i, pt(0, 1, mid))
            m.face("wheel", "wheel" if i < 4 else "tyre", [pt(x0, r0, a), pt(x0, r0, b), pt(x1, r1, b), pt(x1, r1, a)], out, False)
    hub = [pt(prof[0][0], prof[0][1], k*step) for k in range(segments)]
    for k in range(0, segments - 2, 2):
        m.face("wheel", "wheel", [hub[0], hub[k+1], hub[k+2], hub[k+3]] if k + 3 < segments else [hub[0], hub[k+1], hub[k+2]], (1, 0, 0), False)
    m.face("wheel", "tyre", [pt(-h + .03, rim, k*2*math.pi/9) for k in range(9)], (-1, 0, 0), False)
    return m


# ---------------------------------------------------------------- far box
def far_box(s):
    """20 to 30 polygons, enough for a car a few pixels tall. Colors come from the same paint sheets."""
    m, g = Mesh(), s["cabin"]
    line = {l["name"]: l["points"] for l in s["lines"]}
    z0, z1 = s["length"]
    sill = min(p[2] for p in line["sill"])
    w = max(p[1] for p in line["shoulder"])
    st = []
    for z in (z0, g["tail"], g["cowl"], z1):
        st.append((z, float(curve(line["belt"], z)[1])))
    lo = lambda z: np.array((w, sill, z))
    hi = lambda k: np.array((w*.97, st[k][1], st[k][0]))
    for k in range(3):
        m.face("body", "right", [lo(st[k][0]), lo(st[k+1][0]), hi(k+1), hi(k)], (1, 0, 0))
        if k != 1:
            m.face("body", "top", [hi(k), hi(k+1), hi(k+1)*(-1, 1, 1), hi(k)*(-1, 1, 1)], (0, 1, 0), False)
    for k, sheet, d in ((0, "rear", -1), (3, "front", 1)):
        a, b = lo(st[k][0]), hi(k)
        m.face("body", sheet, [a, b, b*(-1, 1, 1), a*(-1, 1, 1)], (0, 0, d), False)
    p = sorted(g["pillars"])
    tops = [np.array((*curve(g["roof"], z)[:2], z)) for z in (p[0][1], p[-1][1])]
    m.face("body", "right_glass", [hi(1), hi(2), tops[1], tops[0]], (1, 0, 0))
    m.face("body", "top", [tops[0], tops[1], tops[1]*(-1, 1, 1), tops[0]*(-1, 1, 1)], (0, 1, 0), False)
    for a, b, d in ((hi(1), tops[0], -1), (hi(2), tops[1], 1)):
        m.face("body", "trim", [a, b, b*(-1, 1, 1), a*(-1, 1, 1)], (0, .5, d), False)
    for zc in s["axles"]:
        r, x = s["wheel_radius"], w + .005
        m.face("body", "tyre", [(x, 0.02, zc - r*.6), (x, 0.02, zc + r*.6), (x, 1.7*r, zc + r*.7), (x, 1.7*r, zc - r*.7)], (1, 0, 0))
    m.face("body", "black", [lo(z0), lo(z1), lo(z1)*(-1, 1, 1), lo(z0)*(-1, 1, 1)], (0, -1, 0), False)
    return m


# ---------------------------------------------------------------- paint layout
class Atlas:
    """Five flat projections on one square texture, the way every original livery is laid out.

    left/right: Z across, Y up.  front/rear: X across, Y up.  top: Z across, X up.
    Everything is addressed in metres, so moving a vertex never needs a new unwrap.
    """

    def __init__(self, spec, size=1024):
        z0, z1 = spec["length"]
        pad = .12
        self.size = size
        self.z0, self.z1 = z0 - pad, z1 + pad
        self.h = spec["height"] + .06
        self.w = spec["width"]/2 + .08
        L, H, W = self.z1 - self.z0, self.h, 2*self.w
        # left column: two sides and the top. right column: front and rear at the same density.
        d = self.density = min(size/(L + W + .06), size*.86/(2*H + W + .06))
        a, g = d*L, .02*d
        self.rect = {"left": (0, 0), "right": (0, d*H + g), "top": (0, 2*(d*H + g)),
                     "front": (a + g, 0), "rear": (a + g, d*H + g)}
        y = 2*(d*H + g)
        side = min(size - a - g, size - y)
        self.rect["wheel"] = (a + g, y, side)
        self.cell = int(size/32)
        self.lens = int(size*.115)
        self.swatches = ["black", "trim", "suit", "helmet", "tyre", "glass", "head", "brake", "indicator", "accent", "accent2", "metal", "cabin", "carbon"]
        if size - self.cell < max(2*(d*H + g) + d*W, y + side*.0):
            raise ValueError("Atlas overflow")

    def lens_rect(self, name):
        return (int(self.size*.02) + LENSES.index(name)*(self.lens + 6), self.size - self.cell - self.lens - 6, self.lens)

    def swatch(self, name):
        i = self.swatches.index(name)
        return (i*self.cell, self.size - self.cell, self.cell)

    def px(self, sheet, a, b):
        """Pixel for a point on a sheet: (z, y) for sides, (x, y) for front and rear, (z, x) for top."""
        x, y = self.rect[sheet][:2]
        d = self.density
        if sheet in ("left", "right"):     # seen from outside: the nose is on the right for the right side
            u = (a - self.z0) if sheet == "right" else (self.z1 - a)
            return x + d*u, y + d*(self.h - b)
        if sheet == "top":                 # nose to the right, car's right side at the bottom
            return x + d*(a - self.z0), y + d*(b + self.w)
        u = (a if sheet == "rear" else -a) + self.w    # viewer faces the panel
        return x + d*u, y + d*(self.h - b)

    def uv(self, sheet, p, wheel_radius=.3):
        if isinstance(sheet, Lens):
            x, y, s = self.lens_rect(sheet.name)
            u, v = sheet.at(p)
            return (x + s*(.5 + .49*u))/self.size, 1 - (y + s*(.5 - .49*v))/self.size
        base = sheet
        if sheet in ("left_glass", "right_glass"):
            base = sheet[:-6]
        if base in ("left", "right"):
            q = self.px(base, p[2], p[1])
        elif base in ("front", "rear"):
            q = self.px(base, p[0], p[1])
        elif base == "top":
            q = self.px("top", p[2], p[0])
        elif base == "wheel":
            x, y, s = self.rect["wheel"]
            q = (x + s/2 + p[2]/wheel_radius*s*.48, y + s/2 - p[1]/wheel_radius*s*.48)
        else:
            x, y, s = self.swatch("glass" if base.startswith("glass") else base)
            q = (x + s/2, y + s/2)
        return q[0]/self.size, 1 - q[1]/self.size


# ---------------------------------------------------------------- whole car
KEEP = ("black", "tyre", "metal", "glass", "trim", "cabin", "head", "brake", "indicator")     # sheets carbon never covers


def assemble(spec, trim=None):
    """Return {node: Mesh}. Level 0 to 2 come from one spec, level 3 is a box.

    trim is a resolved trim from trims(): it picks one option per slot, or "none", and may raise the body by "ride"
    and turn the parts named in "carbon" to carbon. Without a trim every option of every slot is kept, each in its own node.
    """
    import parts as kit
    out, catalog = {}, {}
    pick = trim["parts"] if trim else None
    carbon = set(trim.get("carbon", ())) if trim else set()
    for lv in range(3):
        skin = Skin(spec, lv).mesh
        if spec.get("extras"):
            spec["extras"](skin, lv)
        kit.generic(skin, spec, lv)
        for slot, options in skin.catalog.items():
            have = catalog.setdefault(slot, [])
            have += [o for o in options if o not in have]
        if lv == 0:
            out["openings"] = skin.openings
        parts = defaultdict(Mesh)
        for f in skin.faces:
            own = part_of(f[0])
            if own and pick is not None and pick.get(own[0]) != own[1]:
                continue
            if own and own[0] in carbon and isinstance(f[1], str) and f[1] not in KEEP:
                f = (f[0], "carbon", f[2])
            parts[f[0]].faces.append(f)
        for part, m in parts.items():
            m.hard = skin.hard if base_of(part) == "body" else []
            out[f"{part}_lod{lv}"] = m
    out["body_lod3"] = far_box(spec)
    ride = trim.get("ride", 0) if trim else 0
    if ride:
        lift = np.array((0, ride, 0))
        for name, m in out.items():
            if name in ("openings",):
                continue
            m.faces = [(a, b, [p + lift for p in q]) for a, b, q in m.faces]
            m.hard = [(a + lift, b + lift) for a, b in m.hard]
    for lv, seg in enumerate((18, 14, 10)):
        out[f"wheel_lod{lv}"] = wheel(spec["wheel_radius"], spec["wheel_width"], spec["rim_radius"], seg)
    out["catalog"] = catalog
    return out


def panel(spec, name):
    """The outline of a painted panel on the top sheet, as (z, x) points: hood, roof or boot. SPEC["panels"] can give its own."""
    own = spec.get("panels", {}).get(name)
    if own:
        return [tuple(p) for p in own]
    g, w = spec["cabin"], spec["width"]/2*.80
    z0, z1 = spec["length"]
    if name == "hood":
        a, b = g["cowl"] + .02, z1 + .12
        return [(a, -w), (b, -w*.92), (b, w*.92), (a, w)]
    if name == "boot":
        a, b = z0 - .12, g["tail"] - .02
        return [(a, -w*.92), (b, -w), (b, w), (a, w*.92)]
    if name == "hatch":                  # the tailgate of a hatchback or a van, on the rear sheet as (x, y)
        y0 = float(curve(next(l["points"] for l in spec["lines"] if l["name"] == "lower"), z0)[1]) + .04
        return [(-w*.95, y0), (w*.95, y0), (w*.95, spec["height"] + .05), (-w*.95, spec["height"] + .05)]
    if name == "roof":
        ends = sorted(p[1] for p in g["pillars"])
        zs = np.linspace(ends[0], ends[-1], 8)
        edge = [float(curve(g["roof"], z)[0])*.94 for z in zs]
        return [(z, -x) for z, x in zip(zs, edge)] + [(z, x) for z, x in zip(zs[::-1], edge[::-1])]
    raise ValueError(f"no panel {name!r}: use hood, roof or boot")


def meshes_of(meshes):
    """The geometry nodes of assemble()'s result, without its notes."""
    return {k: m for k, m in meshes.items() if k not in ("openings", "catalog")}


# ---------------------------------------------------------------- trims
TRIM_KEYS = ("base", "paint", "carbon", "rims", "ride", "vinyl", "vinyl_color")
CARBON = ("hood", "roof", "boot")             # painted panels of the skin; any slot name also works, for its part


def panel_sheet(spec, name):
    """The sheet a panel is painted on, and the outline there. A hatchback's or a van's boot is its tailgate, on the rear sheet."""
    if name == "boot" and spec["cabin"]["tail"] - spec["length"][0] <= .40 and "boot" not in spec.get("panels", {}):
        return "rear", panel(spec, "hatch")
    return "top", panel(spec, name)
# What every car offers beside its own parts. A preset may name an option a car lacks; it then goes without.
PRESETS = {
    "rally": {},
    "stock": {"paint": "plain", "rims": "road", "ride": .025},
    "street": {"base": "stock", "ride": 0, "front": "lip", "skirts": "sport", "wing": "lip", "rims": "split", "vinyl": "hockey"},
    "sport": {"base": "stock", "ride": 0, "front": "canards", "skirts": "sport", "rear": "fins", "wing": "low", "hood": "vents",
              "mirrors": "sport", "exhaust": "twin", "carbon": ["hood"], "rims": "mesh", "vinyl": "stripes"},
    "track": {"base": "stock", "ride": 0, "front": "canards", "skirts": "wide", "rear": "fins", "wing": "high", "hood": "louvres",
              "mirrors": "sport", "exhaust": "sport", "cage": "full", "carbon": ["hood", "roof", "wing", "mirrors"], "rims": "dish", "vinyl": "split"},
    "attack": {"base": "stock", "ride": 0, "front": "canards", "skirts": "wide", "rear": "fins", "wing": "twin", "hood": "scoop",
               "mirrors": "sport", "exhaust": "twin", "cage": "full", "carbon": ["hood", "boot", "wing"], "rims": "fan", "vinyl": "sash"},
}


class TrimError(ValueError):
    pass


def trims(spec, catalog):
    """Every trim of a car, resolved: {name: {"parts": {slot: option or "none"}, "paint", "carbon", "rims", "ride"}}.

    rally is the car as its file builds it: each slot's rally option, else its stock option, with the livery.
    stock is the road car: each slot's stock option or nothing, plain paint, road rims and 2.5 cm more ride height.
    SPEC["trims"] adds trims or changes these, key by key: {"stock": {"hood": "scoop"}, "gravel": {"base": "rally", "wing": "none"}}.
    """
    import paint as painter
    own = spec.get("trims", {})
    names = list(PRESETS) + [n for n in own if n not in PRESETS]
    done = {}

    def resolve(name, seen=()):
        if name in done:
            return done[name]
        if name in seen:
            raise TrimError(f"trim {name}: its base leads back to itself")
        if name not in PRESETS and name not in own:
            raise TrimError(f"no trim {name!r}: the car has {', '.join(names)}")
        raw = {**PRESETS.get(name, {}), **own.get(name, {})}
        if not NAME.match(name):
            raise TrimError(f"trim {name!r}: use lower-case letters and digits")
        base = raw.get("base")
        if base:
            t = resolve(base, seen + (name,))
            t = {**t, "parts": dict(t["parts"]), "carbon": list(t["carbon"])}
        elif name == "stock":
            t = {"parts": {s: ("stock" if "stock" in o else "none") for s, o in catalog.items()}, "paint": "livery", "carbon": [], "rims": "car", "ride": 0,
                 "vinyl": "none", "vinyl_color": None}
        else:
            t = {"parts": {s: next((x for x in ("rally", "stock") if x in o), "none") for s, o in catalog.items()},
                 "paint": "livery", "carbon": [], "rims": "car", "ride": 0, "vinyl": "none", "vinyl_color": None}
        strict = name in own           # the car's own trims must name real options, presets take what the car has
        for key, value in raw.items():
            if key == "base":
                continue
            if key in TRIM_KEYS:
                t[key] = list(value) if key == "carbon" else value
                continue
            if key not in catalog:
                if strict and key in own.get(name, {}):
                    raise TrimError(f"trim {name}: the car has no slot {key!r}. Slots: {', '.join(catalog)}")
                continue
            if value != "none" and value not in catalog[key]:
                if strict and key in own.get(name, {}):
                    raise TrimError(f"trim {name}: slot {key} has no option {value!r}. Options: {', '.join(catalog[key])}, none")
                value = t["parts"].get(key, "none")
            t["parts"][key] = value
        for panel in t["carbon"]:
            if panel not in CARBON and panel not in catalog:
                raise TrimError(f"trim {name}: carbon {panel!r} is neither a panel ({', '.join(CARBON)}) nor a slot")
        if t["rims"] != "car" and t["rims"] not in painter.RIMS:
            raise TrimError(f"trim {name}: no rims {t['rims']!r}. Rims: car, {', '.join(painter.RIMS)}")
        if t["vinyl"] != "none" and t["vinyl"] not in painter.VINYLS:
            raise TrimError(f"trim {name}: no vinyl {t['vinyl']!r}. Vinyls: none, {', '.join(painter.VINYLS)}")
        if t["paint"] not in ("livery", "plain"):
            t["paint"] = tuple(int(v) for v in t["paint"])
        done[name] = t
        return t

    return {n: resolve(n) for n in names}


def anchors(spec):
    x = spec["track"]/2
    r = spec["wheel_radius"]
    f, b = max(spec["axles"]), min(spec["axles"])
    return {"wheel_fr": (x, r, f), "wheel_fl": (-x, r, f), "wheel_rr": (x, r, b), "wheel_rl": (-x, r, b)}


def seats(spec, ride=0.0):
    """Hip points for the driver and co-driver, which the game fills at runtime. ride raises them with the body."""
    return {k: (x, y + ride, z) for k, (x, y, z) in Skin(spec, 0).seats.items()}


def report(spec, meshes, ride=0.0):
    tri = lambda m: sum(len(f[2]) - 2 for f in m.faces)
    rows = {k: {"polygons": len(m.faces), "triangles": tri(m)} for k, m in sorted(meshes_of(meshes).items())}
    return {
        "name": spec["name"], **{k: spec[k] for k in ("maker", "model_key", "display_name", "asset_stem") if k in spec}, "length": round(spec["length"][1] - spec["length"][0], 3), "width": spec["width"], "height": spec["height"],
        "wheelbase": round(max(spec["axles"]) - min(spec["axles"]), 3), "track": spec["track"],
        "physics_track": spec.get("physics_track", round(spec["track"] + .2, 3)), "wheel_radius": spec["wheel_radius"],
        "anchors": {k: [round(v, 4) for v in p] for k, p in anchors(spec).items()},
        "seats": {k: [round(v, 4) for v in p] for k, p in seats(spec, ride).items()},
        "coordinates": "metres, X right, Y up, Z forward, ground at 0",
        "lod_screen_size": [.09, .018, .0054, .0027], "meshes": rows}


def save_report(spec, meshes, path, ride=0.0):
    with open(path, "w") as f:
        json.dump(report(spec, meshes, ride), f, indent=1)
