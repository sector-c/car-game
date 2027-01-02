"""The things that stand in an American street: fire escapes, cornices, water tanks, scaffold roofs, bright boards, signals on
mast arms, crosswalks, street names, hydrants, and cars along the side streets. The tables and pictures are in usa.py.
"""
import math

import numpy as np

import ads
import usa
from mesh import box, strip
from route import STEP

BAY, FLOOR, GROUND = 3.2, 3.4, -.12
CURB = ("street", "event")
IRON, WOOD, RUST = np.array((.10, .10, .11)), np.array((.46, .34, .24)), np.array((.34, .17, .12))
SIGNAL = np.array((.98, .70, .10))
up = np.array([0, 1.0, 0])


def unit(v):
    return v/max(np.linalg.norm(v), 1e-9)


def block(bag, mat, c, x, y, z, col):
    """A box whose axes may be given in any order: one is turned around where the faces would point inward."""
    box(bag, mat, c, x if np.cross(x, y) @ z > 0 else -x, y, z, col)


def sheet(bag, mat, c, x, y, cell, col):
    """A picture on a flat board. x points to the reader's right; cell is (u0, v0, u1, v1) with v0 at the top."""
    u0, v0, u1, v1 = cell
    bag.add(mat, np.array([c - x - y, c + x - y, c + x + y, c - x + y]), [[0, 1, 2], [0, 2, 3]], [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], np.repeat([col], 4, 0))


def materials(g, spec, seed, m, names):
    import citytex as ct
    night = spec.get("time") == "night"
    im = ct.signs(names, usa.BILLBOARDS, usa.phone, ads.ADS)
    m["screens"] = g.material("sign_screens", im, glow=ct.washed(im, (1, 1, 1), (.34 if night else .26)), rough=.5)
    im = usa.street_names(spec.get("street_names", usa.STREETS))
    m["streets"] = g.material("sign_streets", im, glow=ct.washed(im, (1, 1, 1), .35) if night else None, rough=.6)


# ---------------------------------------------------------------- on the buildings
def free(lv, c, f, n, a, b):
    """True where no tree stands in a rectangle on the pavement."""
    if not len(lv.tree_xy):
        return True
    d = lv.tree_xy - c[[0, 2]]
    return not ((abs(d @ f[[0, 2]]) < a) & (abs(d @ n[[0, 2]]) < b)).any()


def dress_house(lv, bag, b, c, f, n, axes, parts, base, roof, paint, edge):
    """What a building carries on its walls and its roof. c is the middle of its ground floor, and -n points to the street."""
    x, z = axes
    _, hw, hd, _, top = parts[0]
    k, style, near = b["pick"], b["style"], b["band"] < 2
    face = c - n*hd
    light = lambda p: paint(np.atleast_2d(p), -n)[0]/b["tint"]
    if style in usa.CORNICES and b["band"] < 3:
        tone = np.array([(.30, .36, .31), (.36, .26, .20), (.74, .70, .60), (.50, .47, .42)][k[0] % 4])*1.25 if style not in ("limestone", "loft") else np.array((.86, .82, .72))
        col = light(face + up*top - n)*tone
        block(bag, "parapet", face + up*(top + .42) - n*.46, x*(hw + .04), up*.20, n*.52, col*1.1)
        block(bag, "parapet", face + up*(top - .10) - n*.20, x*(hw + .02), up*.34, n*.24, col*.85)
        if b["band"] == 0:
            for t in np.arange(-hw + .5, hw, 1.35):
                block(bag, "parapet", face + f*t + up*(top + .02) - n*.44, x*.13, up*.24, n*.34, col*.75)
    if not b["tower"] and b["band"] < 4 and k[1] % 5 < 3 and b["floors"] >= 5 and min(hw, hd) > 3.1:
        tank(bag, roof - f*hw*.35 + n*hd*.25, x, n, 1.45 + .12*(k[2] % 5), edge)
    if b["band"] == 0 and style in usa.ESCAPES and k[2] % 5 < 3:
        escape(bag, face, f, n, hw, base, int((top - base)/FLOOR), k, light)
    if not b["street"]:
        return
    if b.get("screens"):
        return screens(lv, bag, face, f, n, hw, base, top, k, b.get("store", int(k[0])))
    if not b["shop"] and style != "brownstone":                   # a stone foot along the pavement
        block(bag, "parapet", face + up*.50 - n*.07, x*hw, up*.50, n*.09, light(face - n + up)*np.array((.66, .63, .57)))
    if b["shop"]:
        if k[0] % 9 == 0 and hw > 4 and free(lv, face - n*2, f, n, hw + 1, 2.2):
            shed(bag, face, f, n, hw, light)
    elif style == "brownstone":
        stoop(bag, face, f, n, hw, k, light)
    elif hw > 5 and free(lv, face - n*2.4, f, n, 2.4, 2.8):
        awning(bag, face, f, n, k, light)


def tank(bag, at, x, n, r, col):
    """A wooden water tank on steel legs, as they stand on most older roofs."""
    a = np.linspace(0, 2*math.pi, 13)
    ring = np.cos(a)[:, None]*x + np.sin(a)[:, None]*np.cross(x, up)
    foot, tall = at + up*2.5, r*2.1
    P = np.stack([foot + ring*r, foot + ring*r + up*tall])
    shade = np.clip(.72 + .34*(ring @ -n), .4, 1.1)
    bag.add("post", P, strip(P), np.stack(np.broadcast_arrays(a[None]*2, np.array([0, 1.])[:, None]), -1), np.tile((WOOD*col)[None]*shade[:, None], (2, 1)))
    lid = np.concatenate([[foot + up*(tall + r*.75)], foot + ring*(r + .14) + up*tall])
    bag.add("post", lid, [[0, j + 1, j] for j in range(1, 13)], np.zeros((14, 2)), np.concatenate([[WOOD*.8*col], (WOOD*.7*col)[None]*shade[:, None]]))
    for s, t in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        block(bag, "post", at + (x*s + n*t)*r*.66 + up*1.2, x*.06, up*1.3, n*.06, IRON*col*1.6)
    for h in (.6, 1.3, 1.9):
        block(bag, "post", foot + up*tall*h/2.1, x*(r + .02), up*.03, n*(r*.35), IRON*col)
    block(bag, "post", at + up*2.42, x*r, up*.07, n*r, IRON*col*1.5)


def escape(bag, face, f, n, hw, base, floors, k, light):
    """Iron landings at every storey, with stairs between them and a ladder that ends above the pavement."""
    half, deep = 1.45, .50
    u = -hw + BAY*(.5 + int(k[3]) % max(1, round(2*hw/BAY)))
    u = float(np.clip(u, -hw + half + .1, hw - half - .1))
    tone = IRON*1.5 if k[1] % 3 else RUST
    first = 0 if base else 1
    for s in range(first, floors):
        p = face + f*u + up*(base + s*FLOOR + .42) - n*(deep + .03)
        col = light(p - n)*tone
        block(bag, "post", p, f*half, up*.035, n*deep, col)
        for h, w in ((.95, .03), (.50, .02)):
            block(bag, "post", p + up*h - n*deep, f*half, up*w, n*.02, col)
            for e in (-1, 1):
                block(bag, "post", p + up*h + f*half*e, f*.02, up*w, n*deep, col)
        for t in np.linspace(-1, 1, 4):
            block(bag, "post", p + up*.48 - n*deep + f*half*t, f*.018, up*.48, n*.018, col)
        if s < floors - 1:
            way = 1 if s % 2 else -1
            d = f*way*half*.72 + up*FLOOR/2
            for e in (-.02, -.40):                                   # two thin stringers and a few steps
                block(bag, "post", p + up*FLOOR/2 - n*e - n*.34, d, unit(np.cross(d, n))*.05, n*.014, col)
            for t in np.linspace(-.8, .8, 5):
                block(bag, "post", p + up*FLOOR/2 + d*t - n*.13, f*.11, up*.012, n*.19, col*.9)
    p = face + f*(u + half*.7) - n*.9 + up*(base + first*FLOOR - .8)
    for e in (-.18, .18):
        block(bag, "post", p + f*e, f*.02, up*1.2, n*.02, light(p - n)*tone)
    for h in np.arange(-1.1, 1.2, .38):
        block(bag, "post", p + up*h, f*.18, up*.015, n*.015, light(p - n)*tone)


def shed(bag, face, f, n, hw, light):
    """The plywood roof over the pavement that stands wherever a front is being repaired."""
    col = light(face - n*3 + up*2)
    green = np.array((.16, .34, .26))
    block(bag, "post", face + up*3.35 - n*1.85, f*hw, up*.08, n*1.80, col*WOOD)
    block(bag, "post", face + up*3.90 - n*3.62, f*hw, up*.52, n*.05, col*green)
    for e in (-1, 1):
        block(bag, "post", face + up*3.90 - n*1.85 + f*(hw - .05)*e, f*.05, up*.52, n*1.78, col*green)
    spots = np.linspace(-hw + .3, hw - .3, max(2, round(2*hw/2.6) + 1))
    for t in spots:
        block(bag, "post", face + f*t + up*1.75 - n*3.45, f*.05, up*1.62, n*.05, col*np.array((.62, .62, .60)))
    for s, e in zip(spots[:-1:2], spots[1::2]):                     # cross braces
        for a, b in ((.5, 3.1), (3.1, .5)):
            d = (f*(e - s) + up*(b - a))/2
            block(bag, "post", face + f*(s + e)/2 + up*1.8 - n*3.45, d, unit(np.cross(d, n))*.025, n*.025, col*.55)


def stoop(bag, face, f, n, hw, k, light):
    """Steps with solid sides up to a front door, and an area railing beside them."""
    u = hw*.45*(1 if k[0] % 2 else -1)
    col, stone = light(face - n*2 + up), np.array((.46, .34, .27))
    at = face + f*u
    for s in range(7):
        high, out = 1.35 - s*.19, .55 + s*.30
        block(bag, "parapet", at + up*(high/2 + .12) - n*out, f*.82, up*high/2, n*.16, col*stone*1.25)
    block(bag, "parapet", at + up*.80 - n*.22, f*.82, up*.68, n*.22, col*stone*1.2)
    for e in (-1, 1):
        d = -n*1.05 + up*-.60
        block(bag, "parapet", at + f*e*.95 + up*1.30 - n*1.35, f*.13, up*.16, d, col*stone)
        block(bag, "parapet", at + f*e*.95 + up*.95 - n*2.42, f*.19, up*.95, n*.19, col*stone)
        block(bag, "parapet", at + f*e*.78 + up*2.85 - n*.06, f*.16, up*1.45, n*.12, col*stone*1.2)
    block(bag, "parapet", at + up*4.38 - n*.28, f*1.15, up*.16, n*.34, col*stone*1.3)
    block(bag, "post", at + up*2.75 - n*.03, f*.60, up*1.30, n*.04, col*np.array([(.10, .16, .13), (.26, .08, .07), (.07, .08, .12)][k[1] % 3]))
    side = -np.sign(u)
    a, b = u + side*1.2, side*hw*.96
    for h in (.55, 1.0):
        block(bag, "post", face + f*(a + b)/2 + up*h - n*1.5, f*abs(b - a)/2, up*.025, n*.02, col*IRON)
    for t in np.arange(min(a, b), max(a, b), .42):
        block(bag, "post", face + f*t + up*.58 - n*1.5, f*.018, up*.48, n*.018, col*IRON)


def awning(bag, face, f, n, k, light):
    """The canvas roof from the door of an apartment house to the kerb."""
    col = light(face - n*3 + up*2)
    tone = np.array([(.10, .26, .20), (.34, .08, .09), (.10, .14, .30)][k[0] % 3])
    block(bag, "post", face + up*2.95 - n*2.3, f*1.05, up*.06, n*2.3, col*tone)
    for e in (-1, 1):
        block(bag, "post", face + up*2.78 - n*2.3 + f*1.05*e, f*.03, up*.22, n*2.3, col*tone*1.1)
        block(bag, "post", face + up*1.5 - n*4.5 + f*.98*e, f*.035, up*1.4, n*.035, col*np.array((.80, .66, .34)))
    block(bag, "post", face + up*2.78 - n*4.6, f*1.05, up*.22, n*.03, col*tone*1.2)
    block(bag, "post", face + up*1.4 - n*.03, f*1.1, up*1.3, n*.05, col*np.array((.22, .17, .12)))


def screens(lv, bag, face, f, n, hw, base, top, k, turn):
    """Bright boards stacked up a front, as in the theatre district of a great city. They shine by day too."""
    x = np.cross(up, -n)
    y, j, cell = base + 1.2, turn, lambda q: (q % 4/4, q//4 % 4/4, q % 4/4 + .25, q//4 % 4/4 + .25)
    glow = np.full(3, .58)                                           # they give off light as well, and white would burn out
    while y < min(top - 2, 44):
        w = min(hw*.94, 8.5)*(1 - .18*(j % 3 == 1))
        h = w/2
        if y + 2*h > top + 3:
            break
        at = face + up*(y + h) - n*(.55 + .25*(j % 2)) + f*(hw*.94 - w)*(1 if j % 2 else -1)
        sheet(bag, "screens", at - n*.13, x*w, up*h, cell(j % 16), glow)
        block(bag, "post", at, x*(w + .12), up*(h + .12), n*.12, np.array((.10, .10, .11)))
        y, j = y + 2*h + .5, j + 5
    if top - base > 16:                                              # an upright board on the corner, read from along the street
        q = turn*5 % 16                                              # neighbours never show the same one
        u, v, tall = q % 8/8, q//8/2, 6.0
        at = face + f*hw*.88*(-1 if k[2] % 2 else 1) + up*(base + 8) - n*2.1
        for s in (-1, 1):
            sheet(bag, "blades", at + f*s*.16, n*s*np.sign(np.cross(up, f) @ n)*1.45, up*tall, (u, v, u + .125, v + .5), np.full(3, .42 if lv.night else .9))
        block(bag, "post", at, f*.14, up*(tall + .1), n*1.55, IRON)


# ---------------------------------------------------------------- at the corners
def crossing_lines(lv):
    """The middle of every crosswalk, and where the cars stop for it: (distance, for the near lanes, for the oncoming ones)."""
    out = [(float(s), s - 2.9, s + 2.9) for s in lv.spec.get("crossings", [])]
    for s, half in lv.junctions:
        out += [(s - half - 3.9, s - half - 6.8, None), (s + half + 3.9, None, s + half + 6.8)]
    return out


def crosswalks(lv, a, b, over):
    """Crosswalks of wide bars that lie along the road, and a stop line before each."""
    r, near = lv.route, lv.country.near
    def bar(s0, s1, u0, u1):
        P = np.array([[r.at(t, u0), r.at(t, u1)] for t in (s0, s1)]) + up*.045
        over.add("paint", P, strip(P), [[.1, 0], [.3, 0], [.1, 1.6], [.3, 1.6]], np.hstack([lv.open_tint(P.reshape(-1, 3)), np.full((4, 1), .9)]))
    for s, mine, theirs in crossing_lines(lv):
        if not (a <= s < b and 8 < s < r.length - 8):
            continue
        k = int(s/STEP)
        half, both = r.width[k]/2, bool(lv.two_way[k])
        for u in np.arange(-half + .6, half - .3, 1.05):
            bar(s - 1.5, s + 1.5, u - .24, u + .24)
        for at, side in ((mine, near), (theirs, -near)):
            if at is not None and (both or side == near):
                u0, u1 = (sorted((side*.25, side*(half - .35))) if both else (-half + .35, half - .35))
                for t in np.linspace(u0, u1, 5)[:-1]:                 # in pieces, because the road is domed
                    bar(at - .22, at + .22, t, t + (u1 - u0)/4)


def head(bag, at, toward, lit=0):
    """One signal: red on top, yellow in the middle, green below. toward points at its drivers."""
    x = np.cross(up, toward)
    block(bag, "post", at, x*.18, up*.54, toward*.13, SIGNAL)
    for j, mat in enumerate(("red_lamp", "amber", "glow_green")):
        p = at + up*(.34 - .34*j) + toward*.15
        block(bag, mat, p, x*.115, up*.115, toward*.02, np.ones(3)*(1 if mat == "glow_green" else .25))
        block(bag, "post", p + up*.14 + toward*.10, x*.15, up*.015, toward*.12, SIGNAL*.8)


def signals(lv, n, s, half, bag):
    """Signals on the far side of a crossing: two over the lanes on a mast arm, one on a post across the road, and the street's name."""
    r, near = lv.route, lv.country.near
    k0 = int(np.clip(s/STEP, 0, r.n - 1))
    for way in (1, -1) if lv.two_way[k0] else (1,):
        at = s + way*(half + 6.6)
        if not 4 < at < r.length - 4:
            continue
        k, side = int(at/STEP), near*way
        x, toward, w = r.right[k]*side, -r.forward[k]*way, r.width[k]
        for sd, long in ((1, float(np.clip(w*.55, 3.5, 8.5))), (-1, 0)):
            e = r.at(at, side*sd*(w/2 + .95)) + up*.15
            inward = -x*sd
            col = np.maximum(lv.tint(e[None] + up*3)[0], .25)
            steel = col*np.array((.50, .52, .52))
            block(bag, "post", e + up*3.3, inward*.09, up*3.3, toward*.09, steel)
            block(bag, "post", e + up*.25, inward*.17, up*.25, toward*.17, steel*.8)
            if long:
                block(bag, "post", e + up*6.35 + inward*long/2, inward*long/2, up*.055, toward*.055, steel)
                block(bag, "post", e + up*5.9 + inward*.5, unit(inward + up*.85)*.62, up*.03, toward*.03, steel)
                for d in (long, long*.52):
                    head(bag, e + inward*(d - .2) + up*5.62 + toward*.06, toward)
                name = (n % 16)/16
                sheet(bag, "streets", e + up*5.98 + inward*1.5 + toward*.10, np.cross(up, toward)*1.0, up*.20, (0, name, 1, name + 1/16), col)
                block(bag, "post", e + up*5.98 + inward*1.5 + toward*.06, inward*1.02, up*.22, toward*.02, steel*.6)
            else:
                head(bag, e + up*3.6 + inward*.30, toward)
        from city import plate
        foot = r.at(at + way*.9, side*(w/2 + 1.1)) + up*.15
        if half and way == 1:
            plate(lv, bag, "one_way_right" if n % 2 else "one_way_left", foot, toward, 2.7, .46)


# ---------------------------------------------------------------- along the pavement
def street(lv, a, b, bag):
    """Signals at the corners, and the small things that stand at the kerb."""
    r, rng = lv.route, np.random.default_rng(lv.seed + int(a) + 5)
    for n, (s, half) in enumerate([*lv.junctions, *((float(s), -3.0) for s in lv.spec.get("crossings", []))]):
        if a <= s < b:
            signals(lv, n, s, half, bag)
        for side in (-1, 1):
            t = s + side*(half + 15)
            if a <= t < b and (n + side) % 4 == 0 and half > 0:
                subway(lv, t, 1 if side > 0 else -1, bag)
    feet = np.array([q[0] for q in lv.lamps]).reshape(-1, 3)
    for side, sign in (("left", -1), ("right", 1)):
        for s in np.arange(math.ceil(a/17)*17, b, 17):
            s = float(s + rng.uniform(0, 8))
            k = int(s/STEP)
            if k >= r.n - 2 or lv.kind[side][k] != "street" or lv.near_mouth(s, 9) or any(abs(s - q) < 11 + w for q, w in lv.junctions):
                continue
            p = lv._edge[side][k] + r.right[k]*sign*.95 + up*.15
            if len(feet) and np.linalg.norm(feet - p, axis=1).min() < 2:
                continue
            furniture(bag, int(rng.integers(6)), p, r.right[k]*sign, r.forward[k], lv.tint(p[None] + up)[0])
        park_wall(lv, a, b, side, sign, bag)


def furniture(bag, kind, p, x, f, col):
    put = lambda c, hx, hy, hz, tone: block(bag, "post", c, x*hx, up*hy, f*hz, col*np.array(tone))
    if kind in (0, 1):                                                # a hydrant
        put(p + up*.34, .11, .34, .11, (.62, .10, .08))
        put(p + up*.72, .08, .07, .08, (.72, .74, .74))
        put(p + up*.48, .10, .06, .21, (.72, .74, .74))
    elif kind == 2:                                                   # a wire litter bin
        put(p + up*.45, .28, .45, .28, (.16, .28, .20))
        put(p + up*.91, .31, .03, .31, (.10, .16, .12))
    elif kind == 3:                                                   # a mailbox
        put(p + up*.72, .26, .46, .30, (.10, .20, .46))
        put(p + up*1.20, .20, .05, .30, (.12, .24, .54))
        for s in (-1, 1):
            put(p + up*.13 + f*.24*s, .20, .13, .03, (.08, .14, .32))
    elif kind == 4:                                                   # newspaper boxes in a row
        for j, tone in enumerate(((.70, .12, .10), (.90, .66, .10), (.12, .34, .60))):
            put(p + up*.72 + f*(j - 1)*.56, .22, .40, .24, tone)
            put(p + up*.80 + f*(j - 1)*.56 + x*.225, .01, .22, .18, (.80, .80, .76))
            put(p + up*.16 + f*(j - 1)*.56, .05, .16, .05, (.2, .2, .2))
    else:                                                             # a parking meter
        put(p + up*.55, .03, .55, .03, (.4, .4, .4))
        put(p + up*1.24, .09, .17, .11, (.34, .36, .38))


def subway(lv, s, way, bag):
    """Stairs down from the pavement: a dark opening behind green railings, with a lamp on each post."""
    r = lv.route
    k = int(np.clip(s/STEP, 0, r.n - 1))
    if lv.kind["right"][k] != "street" or lv.near_mouth(s, 6):
        return
    x, f = r.right[k], r.forward[k]*way
    c = lv._edge["right"][k] + x*1.95 + up*.17
    if not free(lv, c, f, x, 4.0, 2.2):
        return
    col = lv.tint(c[None] + up)[0]
    green = col*np.array((.10, .26, .18))
    block(bag, "post", c + up*.012, f*2.3, up*.01, x*.75, np.array((.03, .03, .03)))
    for d in (-.8, .8):
        for h in (.35, .70, 1.05):
            block(bag, "post", c + x*d + up*h, f*2.4, up*.03, x*.03, green)
        for t in np.linspace(-2.4, 2.4, 9):
            block(bag, "post", c + x*d + f*t + up*.53, f*.025, up*.53, x*.025, green)
        post = c + x*d - f*2.4
        block(bag, "post", post + up*1.3, f*.06, up*1.3, x*.06, green)
        block(bag, "glow_green", post + up*2.75, f*.17, up*.17, x*.17, (1, 1, 1))
    for h in (.35, .70, 1.05):
        block(bag, "post", c + f*2.4 + up*h, f*.03, up*.03, x*.8, green)
    y = np.cross(up, -f)
    name = (int(s) % 12)/16
    sheet(bag, "streets", c - f*2.42 + up*2.25, y*.72, up*.145, (0, name, 1, name + 1/16), col)
    block(bag, "post", c - f*2.38 + up*2.25, f*.02, up*.17, x*.78, green)


def park_wall(lv, a, b, side, sign, bag):
    """A low stone wall between the pavement and a park."""
    r, i = lv.route, lv.rows(a, b)
    for k in range(len(i) - 1):
        seg = i[k:k + 2]
        if min(lv.setback[side][seg]) < 8 or not all(q in CURB for q in lv.kind[side][seg]):
            continue
        p = lv._edge[side][seg] + r.right[seg]*sign*5.55
        p[:, 1] = GROUND
        col = lv.tint(p.mean(0)[None] + up)[0]*np.array((.56, .54, .49))
        x, d = r.right[seg[0]], (p[1] - p[0])/2
        block(bag, "parapet", p.mean(0) + up*.55, d*1.01, up*.55, x*.24, col)
        block(bag, "parapet", p.mean(0) + up*1.14, d*1.01, up*.07, x*.32, col*1.2)


def parked(lv, paints):
    """Cars along both kerbs of every side street, from its barrier to its end."""
    rng = np.random.default_rng(lv.seed + 411)
    for sp in lv.spurs:
        if sp.sides != "street" or sp.w < 6:
            continue
        for side in (-1, 1):
            t = sp.block + 4.5
            while t < sp.L - 4:
                if rng.random() < .82:
                    j = int(np.argmin(np.abs(sp.t - t)))
                    p, f = sp.centre_at(t) + sp.rs[j]*side*(sp.w/2 - 1.15), sp.forward[j]
                    lv.items.append(("car", p[0], sp.y0, p[1], math.atan2(f[0], f[1]), 1.0, paints[rng.integers(len(paints))]))
                t += rng.uniform(5.2, 6.4)
