"""The road's centre line: corners in, evenly spaced samples out."""
import math

import numpy as np

STEP = 2.0          # metres between samples
EASE = 19.0         # metres before and after the middle of a change of width, in which the road gets there


def smooth(a, metres, loop=False):
    """Triangle-weighted average along the road. On a loop the last sample is the first one again."""
    k = max(1, int(round(metres/STEP)))
    w = np.convolve(np.ones(k), np.ones(k))
    w /= w.sum()
    pad = len(w)//2
    a = np.asarray(a, float)
    if loop:
        a = a[:-1]
        b = np.concatenate([a[len(a) - pad:], a, a[:pad]])
    else:
        b = np.concatenate([np.repeat(a[:1], pad, 0), a, np.repeat(a[-1:], pad, 0)])
    out = np.convolve(b, w, "valid") if b.ndim == 1 else np.stack([np.convolve(c, w, "valid") for c in b.T], 1)
    return np.concatenate([out, out[:1]]) if loop else out


def closed(line):
    """Makes a circuit meet itself: the corners share out what is missing to whole turns, then the straights stretch or shrink.

    Returns the new line and what changed, in degrees and metres."""
    turn = sum({"right": 1, "left": -1}.get(k, 0)*v[1] for k, *v in line if k != "straight")
    missing = 360*round(turn/360) - turn                  # one turn for a ring, none for a figure of eight
    total = sum(v[1] for k, *v in line if k != "straight")
    line = [(k, *v) if k == "straight" else (k, v[0], v[1] + (1 if k == "right" else -1)*missing*v[1]/total) for k, *v in line]
    def walk(lengths):
        """End point, and the direction of every straight."""
        p, h, ways, n = np.zeros(2), 0.0, [], 0
        for k, *v in line:
            if k == "straight":
                way = np.array([math.sin(h), -math.cos(h)])
                p, n = p + way*lengths[n], n + 1
                ways.append(way)
            else:
                sign, a = (1 if k == "right" else -1), math.radians(v[1])
                side = np.array([math.cos(h), math.sin(h)])*sign*v[0]
                h += sign*a
                p = p + side - np.array([math.cos(h), math.sin(h)])*sign*v[0]
        return p, np.array(ways)
    old = np.array([float(v[0]) for k, *v in line if k == "straight"])
    new, give = old.copy(), old.copy()                    # long straights give or take the most
    for _ in range(30):
        end, ways = walk(new)
        if np.linalg.norm(end) < .01:
            break
        A = (ways*give[:, None]).T @ ways
        new = new - give*(ways @ np.linalg.solve(A, end))
        give = np.where(new < 12, 0, give)                # this one can give no more
        new = np.maximum(new, 12)
    it = iter(new)
    return [("straight", next(it)) if seg[0] == "straight" else seg for seg in line], abs(missing), new - old


class Route:
    """Axes are Godot's: Y up, heading 0 looks along -Z, a right turn raises the heading."""

    def __init__(self, spec):
        kap, marks = [], []
        self.loop, line = bool(spec.get("loop")), spec["line"]
        self.stretched = (0.0, np.zeros(1))
        if self.loop:
            line, *self.stretched = closed(line)
        for seg in line:
            kind, *v = seg
            if kind == "straight":
                n = v[0]/STEP
                k = 0.0
            else:
                radius, angle = v[0], math.radians(v[1])
                n = radius*angle/STEP
                k = (1 if kind == "right" else -1)/radius
            n = max(1, int(round(n)))
            if kind != "straight":
                k = math.copysign(angle/(n*STEP), k)
            marks.append((kind, len(kap)*STEP, (len(kap) + n)*STEP))
            kap += [k]*n
        if self.loop:
            kap += [0.0]*(-len(kap) % 2 + 1)              # an even number of steps, and the first sample again at the end
        raw = np.array(kap)
        self.segments = marks
        # Easing into each corner shortens nothing: smoothing keeps the total angle.
        self.curv = smooth(raw, spec.get("easing", 14), self.loop)
        if self.loop:
            self.curv = self.curv[:-1]
        self.n = len(self.curv) + 1
        self.s = np.arange(self.n)*STEP
        head = math.radians(spec.get("heading", 0)) + np.concatenate([[0], np.cumsum(self.curv*STEP)])
        mid = (head[1:] + head[:-1])/2
        self.heading = head
        self.curv = np.append(self.curv, self.curv[-1])
        x = np.concatenate([[0], np.cumsum(np.sin(mid)*STEP)])
        z = np.concatenate([[0], np.cumsum(-np.cos(mid)*STEP)])
        hs, hy = np.array(spec["heights"], float).T
        if self.loop:                                     # share the last few centimetres out, and come back to the first height
            x, z = x - x[-1]*self.s/self.s[-1], z - z[-1]*self.s/self.s[-1]
            hs, hy = np.append(hs[hs < self.s[-1]], self.s[-1]), np.append(hy[hs < self.s[-1]], hy[0])
        smooth_ = lambda a, metres: smooth(a, metres, self.loop)
        y = smooth_(np.interp(self.s, hs, hy), spec.get("crest", 50))
        rng = np.random.default_rng(spec.get("seed", 1))
        bumps = smooth_(rng.normal(0, 1, self.n), 10)
        self.pos = np.stack([x, y + bumps*spec.get("bumps", .05), z], 1)
        self.length = float(self.s[-1])
        self.grade = np.gradient(self.pos[:, 1], STEP)
        if self.loop:
            self.grade[[0, -1]] = (self.pos[1, 1] - self.pos[-2, 1])/(2*STEP)
        self.right = np.stack([np.cos(head), np.zeros(self.n), np.sin(head)], 1)
        self.forward = np.stack([np.sin(head), np.zeros(self.n), -np.cos(head)], 1)
        width = zones(spec["width"], self.s)
        for q in spec.get("bridges", []):                 # a bridge is as narrow as it says from end to end
            width[np.abs(self.s - q["at"]) <= q["length"]/2 + EASE] = q["width"]
        self.width = smooth_(width, EASE + 1)
        lean = spec.get("camber", .05)
        flat = np.clip(self.curv*2.2, -lean, lean)
        self.camber = smooth_(flat, 16)                   # positive raises the left side
        self.tilt = np.zeros(self.n)                      # how much of that is banking, beyond what any corner has
        if spec.get("bank"):
            at, steep = np.array(spec["bank"], float).T
            steep = np.tan(np.radians(np.interp(self.s, at, steep)))
            self.tilt = smooth_(np.where(np.abs(steep) > np.abs(flat), steep, flat), 16) - self.camber
            self.camber = self.camber + self.tilt

    def at(self, s, offset=0.0):
        """World point at a distance along the road and metres to the right of its centre."""
        s = np.where(np.asarray(s) == self.length, s, np.mod(s, self.length)) if self.loop else np.clip(s, 0, self.length)
        p = np.stack([np.interp(s, self.s, self.pos[:, i]) for i in range(3)], -1)
        h = np.interp(s, self.s, self.heading)
        r = np.stack([np.cos(h), np.zeros_like(h), np.sin(h)], -1)
        off = np.asarray(offset, float)[..., None] if np.ndim(offset) else offset
        p = p + r*off
        p[..., 1] -= np.asarray(offset)*np.interp(s, self.s, self.camber)
        return p

    def corners(self, slowest=200, least=12):
        """Bends tighter than `slowest` metres that turn at least `least` degrees."""
        out, sign, i = [], np.where(abs(self.curv) > 1/slowest, np.sign(self.curv), 0), 0
        while i < self.n:
            j = i
            while j < self.n and sign[j] == sign[i]:
                j += 1
            turn = abs(self.curv[i:j].sum())*STEP
            if sign[i] and math.degrees(turn) >= least:
                k = abs(self.curv[i:j])
                third = max(1, len(k)//3)
                a, b = k[:third].mean(), k[-third:].mean()
                out.append(dict(start=float(self.s[i]), end=float(self.s[min(j, self.n - 1)]), side="right" if sign[i] > 0 else "left",
                                degrees=round(math.degrees(turn)), radius=round(float(1/k.max()), 1),
                                shape="tightens" if b > a*1.35 else "opens" if a > b*1.35 else "even"))
            i = j
        return out


def closest(P, c):
    """The nearest of the points c for each of P. Those of c that are too far from all of P to win are left out first."""
    middle = (P.min(0) + P.max(0))/2
    d = np.hypot(*(c - middle).T)
    near = np.flatnonzero(d <= d.min() + 2*np.hypot(*(P - middle).T).max() + 1e-6)
    return near[((P[:, None] - c[near][None])**2).sum(2).argmin(1)]


def beside(P, route):
    """For points on the map: the nearest sample of a road, metres along it from there, and metres to its right."""
    P = np.asarray(P, float).reshape(-1, 2)
    c = route.pos[:, [0, 2]]
    i = np.concatenate([closest(P[a:a + 2000], c) for a in range(0, len(P), 2000)]) if len(P) else np.zeros(0, int)
    v = P - c[i]
    return i, (v*route.forward[i][:, [0, 2]]).sum(1), (v*route.right[i][:, [0, 2]]).sum(1)


def outside(P, route):
    """Metres from points on the map to the edge of a road, less than 0 on it."""
    i, f, o = beside(P, route)
    return np.where(abs(f) < 1.5, abs(o), np.hypot(f, o)) - route.width[i]/2


def surface_height(P, route):
    """Height of a road's surface at points on the map, carried on past its edges."""
    i, f, o = beside(P, route)
    return route.pos[i, 1] + route.grade[i]*f - route.camber[i]*o


def spaced(P, step, loop=False):
    """Points at even distances, as near to `step` as a whole number of them allows. On a loop that number is even."""
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))])
    n = max(4, int(round(d[-1]/step)))
    n += n % 2 if loop else 0
    t = np.linspace(0, d[-1], n + 1)
    return np.stack([np.interp(t, d, c) for c in P.T], 1)


class Branch(Route):
    """A road that peels off another one and flows into another, or back into the same one.

    leave and join are (road, distance) or (road, distance, -1) to run against that road's direction. The way between
    is either `points`, rough places on the map that it rounds off, or a single bend of `radius` that touches both."""

    def __init__(self, spec, roads, seed=1):
        self.loop, self.name, self.stretched = False, spec["name"], (0.0, np.zeros(1))
        ends = [(*spec[k], 1)[:3] for k in ("leave", "join")]
        (ra, sa, wa), (rb, sb, wb) = ends
        A, B = roads[ra], roads[rb]
        if "radius" in spec:
            line, sa, sb = self._bend(A, sa, wa, B, sb, wb, spec["radius"])
        else:
            line = self._rounded(A, sa, wa, B, sb, wb, np.array(spec["points"], float), spec.get("easing", 26))
        self.start, self.end = (ra, float(sa), wa), (rb, float(sb), wb)
        line = spaced(line, STEP)
        self.n = len(line)
        self.s = np.arange(self.n)*STEP
        self.length = float(self.s[-1])
        self._directions(line)
        # as wide as the roads it meets, where it meets them
        wide, i = float(spec.get("width", 7.5)), np.arange(self.n)*STEP
        flare = lambda d: (lambda u: 1 - u*u*(3 - 2*u))(np.clip(d/min(34, self.length*.8), 0, 1))
        self.width = wide + (A.width[int(sa/STEP)] - wide)*flare(i) + (B.width[int(sb/STEP)] - wide)*flare(i[::-1])
        self._heights(A, B, spec, seed)

    def _directions(self, line):
        d = np.gradient(line, axis=0)
        if self.loop:
            d[[0, -1]] = (line[1] - line[-2])/2
        head = np.unwrap(np.arctan2(d[:, 0], -d[:, 1]))
        self.heading = head
        bend = np.gradient(head, STEP)
        if self.loop:
            bend[[0, -1]] = (head[1] - head[0] + head[-1] - head[-2])/(2*STEP)
        self.curv = smooth(bend, 5, self.loop)
        self.right = np.stack([np.cos(head), np.zeros(self.n), np.sin(head)], 1)
        self.forward = np.stack([np.sin(head), np.zeros(self.n), -np.cos(head)], 1)
        self.pos = np.stack([line[:, 0], np.zeros(self.n), line[:, 1]], 1)

    @staticmethod
    def _rounded(A, sa, wa, B, sb, wb, points, easing):
        """The marked points as a smooth line that begins and ends along the roads it meets."""
        pa, pb = A.at(float(sa))[[0, 2]], B.at(float(sb))[[0, 2]]
        ta, tb = (wa*A.forward[int(sa/STEP)][[0, 2]], wb*B.forward[int(sb/STEP)][[0, 2]])
        rough = np.array([pa - ta*80, pa, pa + ta*10, *points, pb - tb*10, pb, pb + tb*80])
        line = smooth(spaced(rough, 1.0), easing*STEP)               # one point per metre here
        i, j = np.hypot(*(line - pa).T).argmin(), np.hypot(*(line - pb).T).argmin()
        line = line[i:j + 1]
        t = np.arange(len(line))
        fade = lambda x: (lambda u: 1 - u*u*(3 - 2*u))(np.clip(x/40, 0, 1))[:, None]
        return line + (pa - line[0])*fade(t) + (pb - line[-1])*fade(t[::-1])

    @staticmethod
    def _bend(A, sa, wa, B, sb, wb, radius):
        """One arc that touches both roads. Its middle is as far from the one as from the other."""
        best = None
        for turn in (1, -1):
            i, j = (np.arange(max(0, int((s - 70)/STEP)), min(r.n, int((s + 70)/STEP))) for r, s in ((A, sa), (B, sb)))
            a, b = (r.pos[k][:, [0, 2]] + r.right[k][:, [0, 2]]*(w*turn*radius) for r, k, w in ((A, i, wa), (B, j, wb)))
            gap = np.hypot(*(a[:, None] - b[None]).transpose(2, 0, 1))
            # several arcs can fit, so the distances given decide
            score = gap + .02*(abs(i[:, None]*STEP - sa) + abs(j[None]*STEP - sb))
            p, q = np.unravel_index(score.argmin(), score.shape)
            if best is None or score[p, q] < best[0]:
                best = (score[p, q], turn, (a[p] + b[q])/2, i[p], j[q])
        _, turn, middle, i, j = best
        pa, pb = A.pos[i][[0, 2]], B.pos[j][[0, 2]]
        u, v = pa - middle, pb - middle
        sweep = (math.atan2(v[1], v[0]) - math.atan2(u[1], u[0]))*turn % (2*math.pi)
        t = np.linspace(0, 1, max(8, int(sweep*radius)))
        a = math.atan2(u[1], u[0]) + turn*sweep*t
        size = np.hypot(*u)*(1 - t) + np.hypot(*v)*t
        return middle + np.stack([np.cos(a), np.sin(a)], 1)*size[:, None], i*STEP, j*STEP

    def _heights(self, A, B, spec, seed):
        """On the roads it meets it lies in their surface. Between them it climbs evenly, or through `heights`."""
        xz, half = self.pos[:, [0, 2]], self.width/2
        y, lean = np.zeros(self.n), np.clip(self.curv*2.2, -spec.get("camber", .05), spec.get("camber", .05))
        hold = np.zeros(self.n)
        knots = []
        for road, k in ((A, np.arange(self.n)), (B, np.arange(self.n)[::-1])):
            near = outside(xz[k], road) < half[k]*(1.1 if self.n > 100 else .75)
            m = max(3, int(near.argmin()) if not near.all() else self.n//2)
            q = k[:m]                                                  # samples that share the other road's surface
            i, _, _ = beside(xz[q], road)
            y[q] = surface_height(xz[q], road)
            slope = road.grade[i][:, None]*road.forward[i][:, [0, 2]] - road.camber[i][:, None]*road.right[i][:, [0, 2]]
            lean[q] = -(slope*self.right[q][:, [0, 2]]).sum(1)
            hold[k] = np.maximum(hold[k], 1 - np.clip((np.arange(self.n) - m + 1)/min(8, self.n/5), 0, 1))
            last, rise = q[-1], (y[q[-1]] - y[q[-3]])/2
            on = k[min(m + 5, self.n//2 - 1)] if m + 5 < self.n//2 else last
            knots.append((last, on, rise))
        (a, a1, ga), (b, b1, gb) = knots
        ks = [(a, y[a])] + ([(a1, y[a] + ga*(a1 - a))] if a1 > a else [])
        ks += [(s/STEP, h) for s, h in spec.get("heights", []) if a1 < s/STEP < b1]
        ks += ([(b1, y[b] + gb*(b - b1))] if b1 < b else []) + [(b, y[b])]
        kx, kh = np.array(ks, float).T
        i = np.arange(self.n)
        free = np.interp(i, kx, kh)
        free[:a], free[b + 1:] = y[:a], y[b + 1:]
        if b - a < 60 and not spec.get("heights"):        # a short one: the gentlest line from slope to slope
            t, L = np.clip((i - a)/max(1, b - a), 0, 1), b - a
            free = y[a]*(1 + 2*t)*(1 - t)**2 + ga*L*t*(1 - t)**2 + y[b]*t*t*(3 - 2*t) + gb*L*t*t*(t - 1)
            free[:a], free[b + 1:] = y[:a], y[b + 1:]
            hold[:] = 1
        bumps = smooth(np.random.default_rng(seed).normal(0, 1, self.n), 9)*spec.get("bumps", .09)
        easy = smooth(free, spec.get("crest", 26)) + bumps
        for q in (np.arange(0, a + 1), np.arange(b, self.n)):
            free[q] = y[q]
        self.pos[:, 1] = easy*(1 - hold) + free*hold
        soft = smooth(lean, 10)
        self.tilt = np.zeros(self.n)
        self.camber = soft*(1 - hold) + (lean if hold.min() < 1 else smooth(lean, 4))*hold
        self.grade = np.gradient(self.pos[:, 1], STEP)


class Lap(Route):
    """A way round made of parts of several roads, a lap on a circuit or a run from start to finish on a stage. `via` names them in driving order, with a - for one driven against its direction."""

    def __init__(self, spec, roads):
        self.loop = loop = roads["main"].loop
        self.name, self.stretched = spec["name"], (0.0, np.zeros(1))
        via = [(n.lstrip("-"), -1 if n.startswith("-") else 1) for n in spec["via"]]
        enter, leave = [None]*len(via), [None]*len(via)
        if not loop:
            if via[0] != ("main", 1) or via[-1] != ("main", 1):
                raise SystemExit(f"FAIL layout {self.name}: on a stage, via begins and ends with main")
            enter[0], leave[-1] = 0.0, roads["main"].length
        for k, (name, way) in enumerate(via if loop else via[:-1]):    # where each part hands over to the next
            m = (k + 1) % len(via)
            other, oway = via[m]
            mine, theirs = (roads[name].end if way > 0 else roads[name].start) if name != "main" else None, \
                (roads[other].start if oway > 0 else roads[other].end) if other != "main" else None
            full = lambda n, w, at_end: (roads[n].length if (w > 0) == at_end else 0.0)
            if theirs and theirs[0] == name:
                leave[k], enter[m] = theirs[1], full(other, oway, False)
            elif mine and mine[0] == other:
                leave[k], enter[m] = full(name, way, True), mine[1]
            else:
                raise SystemExit(f"FAIL layout {self.name}: {name} does not meet {other}")
        parts, self.parts = [], []
        for k, (name, way) in enumerate(via):
            r, a, b = roads[name], int(round(enter[k]/STEP)), int(round(leave[k]/STEP))
            if name == "main" and k == 0 and loop:                              # the lap starts inside this part
                go = int(round(spec.get("start", 0)/STEP))
                home = np.arange(a, go + 1) if a <= go else np.concatenate([np.arange(a, r.n), np.arange(1, go + 1)])
                i, tail = np.arange(go, b + 1), home
                self.parts.append((name, tail))
            else:
                i = np.arange(a, b + way, way)
            self.parts.append((name, i))
            parts.append((name, i))
        if loop:
            parts.append((via[0][0], tail))
        rows = np.concatenate([np.column_stack([roads[n].pos[i][:, [0, 2, 1]], roads[n].width[i]])[1 if k else 0:] for k, (n, i) in enumerate(parts)])
        rows = spaced(rows, STEP, loop)
        self.n = len(rows)
        self.s = np.arange(self.n)*STEP
        self.length = float(self.s[-1])
        Branch._directions(self, rows[:, :2])
        self.pos[:, 1], self.width = smooth(rows[:, 2], 4, loop), smooth(rows[:, 3], 12, loop)
        self.grade = np.gradient(self.pos[:, 1], STEP)
        self.camber = np.zeros(self.n)


def zones(value, s):
    """A number, or [(from, value), ...] as one value per sample."""
    if not isinstance(value, (list, tuple)):
        return np.full(len(s), float(value))
    out = np.zeros(len(s))
    for start, v in value:
        out[s >= start] = v
    return out


def labels(value, s):
    """The name that applies at each sample, from [(from, name), ...]."""
    if isinstance(value, str):
        value = [(0, value)]
    out = np.empty(len(s), object)
    for start, v in value:
        out[s >= start] = v
    return out


CALLS = ((16, "hairpin", 1), (24, "sharp", 2), (38, "medium", 3), (62, "", 4), (110, "easy", 5), (1e9, "slight", 6))


def pace_notes(route):
    """One note per corner, with the distance from the one before. `grade` runs from 1, slowest, to 6."""
    out, last = [], 0.0
    cs = route.corners()
    for i, c in enumerate(cs):
        word, grade = next((w, g) for r, w, g in CALLS if c["radius"] < r)
        if grade == 2 and c["degrees"] > 135:
            word, grade = "hairpin", 1
        text = " ".join(x for x in (word, c["side"]) if x)
        if c["end"] - c["start"] > 90:
            text += " long"
        if c["shape"] != "even":
            text += " " + c["shape"]
        gap = c["start"] - last
        out.append(dict(at=c["start"], call=text, grade=grade, side=c["side"], radius=c["radius"], degrees=c["degrees"],
                        gap=int(round(gap/10)*10), into=gap < 25 and i > 0))
        last = c["end"]
    return out
