"""The driver and co-driver behind the glass: dark figures that read by their outline, not by detail.

They go in their own part, `crew`, so a game can hide or recolor them. Each level is built by hand. Everything is placed from
the cabin, and SPEC["cabin"]["crew"] can override it:

    "crew": {"drive": "right", "seats": "driver", "x": .34, "head_z": -.12, "drop": .05, "recline": .10}

drive: side the driver sits on, "left" by default. seats: "both" (default) or "driver". x: distance from the centre line.
head_z: middle of the helmet. drop: gap between helmet and roof. recline: how far the hips sit ahead of the shoulders.
"crew": False leaves the seats empty.
"""
import math

import numpy as np

PART = "crew"
HELMET = (.125, .135, .155)        # half width, half height, half length
# Helmet outline from the chin up: height, width and length as shares of the half sizes, and how far the ring slides forward
SHELL = [(-1, .62, .66, .10), (-.62, .88, .94, .08), (-.12, 1, 1, .02), (.38, .95, .95, -.02), (.78, .66, .68, -.05), (1, .22, .24, -.06)]


def loft(m, sheet, rings, caps=True):
    """Joins closed rings of equal length. sheet is a name or a function of (row, column)."""
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        mid = (np.mean(a, axis=0) + np.mean(b, axis=0))/2
        for k in range(len(a)):
            q = [a[k], a[(k+1) % len(a)], b[(k+1) % len(a)], b[k]]
            m.face(PART, sheet(i, k) if callable(sheet) else sheet, q, np.mean(q, axis=0) - mid, False)
    if caps:
        for r, other in ((rings[0], rings[1]), (rings[-1], rings[-2])):
            m.face(PART, sheet(-1, 0) if callable(sheet) else sheet, r, np.mean(r, axis=0) - np.mean(other, axis=0), False)


def limb(m, sheet, path, n):
    """A bent tube through (point, radius) pairs."""
    pts = [np.array(p, float) for p, _ in path]
    rings = []
    for i, (p, (_, r)) in enumerate(zip(pts, path)):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        u = np.cross(d, (1, 0, 0))
        u /= np.linalg.norm(u)
        v = np.cross(d/np.linalg.norm(d), u)
        rings.append([p + r*(math.cos(2*math.pi*k/n)*u + math.sin(2*math.pi*k/n)*v) for k in range(n)])
    loft(m, sheet, rings)


def helmet(m, centre, pitch, yaw, lv):
    """A rally helmet: dark visor opening, chin bar and a peak, which is what makes the outline read as a driver."""
    n = (10, 6, 4)[lv]
    shell = SHELL if lv == 0 else [SHELL[0], SHELL[2], SHELL[3], SHELL[5]] if lv == 1 else [SHELL[0], SHELL[3], SHELL[5]]
    cp, sp, cy, sy = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)

    def put(x, y, z):                       # pitch tips the face down, yaw turns it to the right
        y, z = y*cp - z*sp, y*sp + z*cp
        return np.array(centre) + (x*cy + z*sy, y, z*cy - x*sy)
    w, h, d = HELMET
    rings = [[put(w*rx*math.sin(a), h*y, d*(rz*math.cos(a) + slide)) for a in ((k + .5)*2*math.pi/n for k in range(n))]
             for y, rx, rz, slide in shell]
    front = {n - 1, 0, n - 2, 1} if lv == 0 else {n - 1, 0} if lv == 1 else set()
    row = 2 if lv == 0 else 1
    loft(m, lambda i, k: "black" if i == row and k in front else "helmet", rings)
    if lv < 2:                              # peak, a thin wedge over the visor
        a = [put(x*w, h*y, d*z) for x, y, z in ((-.86, .50, .55), (.86, .50, .55), (.62, .34, 1.62), (-.62, .34, 1.62))]
        b = [put(x*w, h*y, d*z) for x, y, z in ((-.80, .72, .50), (.80, .72, .50), (.60, .41, 1.60), (-.60, .41, 1.60))]
        loft(m, "helmet", [a, b])


def figure(m, x, head, hips, recline, lv, pitch=0.0, yaw=0.0):
    """Helmet and torso. Returns the shoulder points, left then right."""
    top, z = head
    w, h, _ = HELMET
    cy = top - h
    helmet(m, (x, cy, z), pitch, yaw, lv)
    n = (10, 6, 4)[lv]
    neck = cy - h*.9
    # height, half width, half depth, distance back from the head
    rows = [(neck + .03, .065, .065, .01), (neck - .025, .12, .075, .02), (neck - .065, .205, .095, .03), (neck - .17, .20, .115, .02), (hips, .165, .12, -recline)]
    if lv:
        rows = [rows[0], rows[2], rows[4]]
    loft(m, "suit", [[np.array((x + a*math.sin(t), y, z - back + b*math.cos(t))) for t in ((k + .5)*2*math.pi/n for k in range(n))] for y, a, b, back in rows])
    return [np.array((x + s*.185, neck - .095, z - .025)) for s in (-1, 1)]


def build(m, g, belt, floor, roof, cowl, seat, lv):
    """g: the cabin spec. belt(z) and roof(z): heights. cowl: foot of the windscreen.

    Returns the shoulder height, so the seats can stop there and leave the helmets clear from behind."""
    c = g.get("crew", True)
    if not c:
        return
    c = c if isinstance(c, dict) else {}
    z, x = c.get("head_z", seat + .10), c.get("x", .33)
    top = min(roof(z) - c.get("drop", .05), floor + .98)
    side = 1 if c.get("drive", "left") == "right" else -1
    lean, hips, arm = c.get("recline", .10), floor + .04, (6, 4)[min(lv, 1)]
    # Driver: looks ahead, hands at ten to two
    shoulders = figure(m, side*x, (top, z), hips, lean, lv)
    if lv < 2:
        r = .165
        hub = np.array((side*x, max(shoulders[0][1] - .10, belt(z) - .02), min(z + .42, cowl - .22)))
        up = np.array((0, math.cos(.42), math.sin(.42)))       # the rim leans away at the top
        rim = lambda a, r=r: hub + (r*math.sin(a), 0, 0) + up*(r*math.cos(a))
        for s, at in zip((-1, 1), shoulders):
            hand = rim(s*1.0) - (0, 0, .012)
            elbow = (at + hand)/2 + (s*.05, -.085, -.02)
            limb(m, "suit", [(at, .058), (elbow, .047), (hand, .036)], arm)
            if lv == 0:
                limb(m, "helmet", [(hand - (0, .028, .005), .034), (hand + (0, .036, .008), .030)], 6)   # gloves
        if lv == 0:
            k = 12
            section = lambda a: [rim(a, r + .014), rim(a) + np.cross((1, 0, 0), up)*.014, rim(a, r - .014), rim(a) - np.cross((1, 0, 0), up)*.014]
            rings = [section(2*math.pi*i/k) for i in range(k + 1)]
            loft(m, "trim", rings, caps=False)
            for a in (math.pi/2, -math.pi/2, math.pi):
                limb(m, "trim", [(hub, .014), (rim(a, r - .008) + (0, 0, .002), .012)], 4)
    if c.get("seats", "both") == "driver":
        return top - 2*HELMET[1]
    # Co-driver: head down over the pace notes
    shoulders = figure(m, -side*x, (top - .02, z - .03), hips, lean, lv, pitch=.32, yaw=side*.10)
    if lv < 2:
        book = np.array((-side*x, shoulders[0][1] - .07, z + .27))
        for s, at in zip((-1, 1), shoulders):
            hand = book + (s*.085, -.01, -.02)
            limb(m, "suit", [(at, .058), ((at + hand)/2 + (s*.06, -.10, -.01), .047), (hand, .036)], arm)
        lo, hi = book - (.10, 0, 0), book + (.10, 0, 0)
        face = [lo + (0, -.05, -.05), hi + (0, -.05, -.05), hi + (0, .07, .07), lo + (0, .07, .07)]
        loft(m, "trim", [face, [p + (0, -.012, .012) for p in face]])
    return top - 2*HELMET[1]
