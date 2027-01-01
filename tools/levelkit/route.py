"""The road's centre line: corners in, evenly spaced samples out."""
import math

import numpy as np

STEP = 2.0          # metres between samples


def smooth(a, metres):
    """Triangle-weighted average along the road."""
    k = max(1, int(round(metres/STEP)))
    w = np.convolve(np.ones(k), np.ones(k))
    w /= w.sum()
    pad = len(w)//2
    a = np.asarray(a, float)
    b = np.concatenate([np.repeat(a[:1], pad, 0), a, np.repeat(a[-1:], pad, 0)])
    if b.ndim == 1:
        return np.convolve(b, w, "valid")
    return np.stack([np.convolve(c, w, "valid") for c in b.T], 1)


class Route:
    """Axes are Godot's: Y up, heading 0 looks along -Z, a right turn raises the heading."""

    def __init__(self, spec):
        kap, marks = [], []
        for seg in spec["line"]:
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
        raw = np.array(kap)
        self.segments = marks
        # Easing into each corner shortens nothing: smoothing keeps the total angle.
        self.curv = smooth(raw, spec.get("easing", 14))
        self.n = len(raw) + 1
        self.s = np.arange(self.n)*STEP
        head = math.radians(spec.get("heading", 0)) + np.concatenate([[0], np.cumsum(self.curv*STEP)])
        mid = (head[1:] + head[:-1])/2
        self.heading = head
        self.curv = np.append(self.curv, self.curv[-1])
        x = np.concatenate([[0], np.cumsum(np.sin(mid)*STEP)])
        z = np.concatenate([[0], np.cumsum(-np.cos(mid)*STEP)])
        hs, hy = np.array(spec["heights"], float).T
        y = smooth(np.interp(self.s, hs, hy), spec.get("crest", 50))
        rng = np.random.default_rng(spec.get("seed", 1))
        bumps = smooth(rng.normal(0, 1, self.n), 10)
        self.pos = np.stack([x, y + bumps*spec.get("bumps", .05), z], 1)
        self.length = float(self.s[-1])
        self.grade = np.gradient(self.pos[:, 1], STEP)
        self.right = np.stack([np.cos(head), np.zeros(self.n), np.sin(head)], 1)
        self.forward = np.stack([np.sin(head), np.zeros(self.n), -np.cos(head)], 1)
        self.width = smooth(zones(spec["width"], self.s), 20)
        lean = spec.get("camber", .05)
        self.camber = smooth(np.clip(self.curv*2.2, -lean, lean), 16)        # positive raises the left side

    def at(self, s, offset=0.0):
        """World point at a distance along the road and metres to the right of its centre."""
        s = np.clip(s, 0, self.length)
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
