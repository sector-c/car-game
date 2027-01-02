"""Stone bridges in the country and the mountains: a narrow road between two parapets, over a stream or a dry wash in a ravine of its own."""
import math

import numpy as np

from route import STEP

up = np.array([0, 1.0, 0])
LENGTH, WIDTH, DEPTH = 28.0, 7.5, 7.0                   # metres
FLOOR, STEEP, REACH = 4.0, .85, 85.0                    # half the ravine's floor, how steep its sides are, how far it runs each way
# The roadside on a bridge: a parapet straight at the road's edge, and a wall down into the ravine.
SIDE = dict(pts=[(0, 0), (.14, .03), (.16, .74), (.56, .76), (.60, -6.0), (.90, -7.0), (4.5, -7.6)],
            mats=["wall", "wall", "wall", "wall", "wall", "grass"], slope=-.1, stop=.12)
PLANTS = 3.2                                            # metres from the road where the first plants stand


def settle(spec):
    """Fills in what a bridge leaves out."""
    if "bridges" in spec:
        spec["bridges"] = [{"length": LENGTH, "width": WIDTH, "depth": DEPTH, "dry": spec.get("region") == "desert", **q} for q in spec["bridges"]]


def sides(lv):
    """Turns both roadsides into a bridge where there is one."""
    for q in lv.spec.get("bridges", []):
        on = np.abs(lv.route.s - q["at"]) <= q["length"]/2
        lv.kind["left"][on] = lv.kind["right"][on] = "bridge"


class Ravine:
    def __init__(self, lv, q):
        r, k = lv.route, int(round(q["at"]/STEP))
        self.q, self.k, self.lv = q, k, lv
        self.c, self.y = r.pos[k][[0, 2]], float(r.pos[k, 1])
        self.f, self.x = r.forward[k][[0, 2]], r.right[k][[0, 2]]
        self.half = q["length"]/2
        away = np.abs(r.s - q["at"])
        away = np.minimum(away, r.length - away) if r.loop else away
        others = [r.pos[away > 90][:, [0, 2]]] + [o.pos[:, [0, 2]] for n, o in lv.routes.items() if n != "main"]
        self.others = np.concatenate(others)

    def middle(self, v):
        """How far the stream has wandered along the road, v metres to the right of it."""
        return (4*np.sin(v*.07) + 2.5*np.sin(v*.16 + 1))*np.clip(np.abs(v)/25 - .3, 0, 1)

    def floor(self, v):
        """Height of the ravine's floor. It runs down from left to right, and rises back to the land where it ends."""
        return self.y - self.q["depth"] - .02*v + np.maximum(0, np.abs(v) - REACH + 25)*.5

    def flat(self, v):
        """Half the width of the floor: widest under the bridge, narrower up and down the stream until it is lost among the trees."""
        return max(FLOOR, self.half - 9)*np.interp(np.abs(v), (28, REACH - 16), (1, .2))

    def cut(self, P, H):
        d = P - self.c
        u, v = d @ self.f, d @ self.x
        on = np.flatnonzero((np.abs(v) < REACH) & (np.abs(u) < 60))
        if not len(on):
            return H
        far = np.sqrt(((P[on, None] - self.others[None, ::4])**2).sum(2)).min(1) if len(self.others) else np.full(len(on), 1e3)
        u, v = u[on], v[on]
        low = self.floor(v) + np.maximum(0, np.abs(u - self.middle(v)) - self.flat(v))*STEEP
        t = np.clip((far - 16)/18, 0, 1)                 # leaves other stretches of road alone
        H = H.copy()
        H[on] = H[on]*(1 - t) + np.minimum(H[on], low)*t
        return H

    def water(self):
        """The stream, a strip through the ravine. The ground hides its edges, which makes the shore."""
        v = np.arange(-REACH + 13, REACH - 12, 3.0)
        wide = self.flat(v) + .6
        m = self.middle(v)
        side = np.linspace(-1, 1, 5)
        P = np.stack([np.column_stack([*(self.c + self.x*v[:, None] + self.f*(m + w*wide)[:, None]).T, self.floor(v) + .55]) for w in side], 1)
        return P[..., [0, 2, 1]], v


def carve(lv, P, H):
    if not lv.spec.get("bridges"):
        return H
    if not hasattr(lv, "ravines"):
        lv.ravines = [Ravine(lv.roads[0], q) for q in lv.spec["bridges"]]
    for q in lv.ravines:
        H = q.cut(P, H)
    return H


def clear(lv):
    """No tree stands in a stream or close beside it, so that the ravine opens a view from the bridge."""
    def wet(P, more):
        out = np.zeros(len(P), bool)
        for q in lv.ravines:
            d = P - q.c
            u, v = d @ q.f, d @ q.x
            out |= (np.abs(u - q.middle(v)) < q.flat(v) + more) & (np.abs(v) < REACH - 12)
        return out
    P, tall = np.array([(i[1], i[3]) for i in lv.items]), np.array([i[0] not in ("tuft", "bush") for i in lv.items])
    gone = np.where(tall, wet(P, 6), wet(P, .8))
    lv.items = [i for i, off in zip(lv.items, gone) if not off]
    lv.tree_xy = lv.tree_xy[~wet(lv.tree_xy, 6)]


def materials(g, spec, m):
    if not spec.get("bridges"):
        return
    ice = "Snow" in spec["_surfaces"]
    color = spec["palette"].get("water", (150, 172, 186) if ice else (38, 52, 50))
    m["stream"] = g.material("stream", color=(*((np.array(color)/255)**2.2).tolist(), 1), rough=.35 if ice else .12)
    m["arch"] = g.material("arch", color=(.012, .013, .014, 1))


def build(lv, a, b, bag):
    """The stream, and the arch in both faces of each bridge that starts between a and b."""
    from mesh import strip                                # mesh needs levelkit, which needs this file
    r = lv.route
    for q in getattr(lv, "ravines", []):
        if not a <= q.q["at"] < b or lv.name != "main":
            continue
        if not q.q["dry"]:
            P, v = q.water()
            Q = P.reshape(-1, 3)
            bag.add("stream", P, _upward(P), Q[:, [0, 2]]/6, lv.tint(Q))
        high = q.q["depth"] - 1.5                        # the arch, from the stream to under the road
        wide = min(q.half - 4, high*1.15)
        t = np.linspace(0, math.pi, 17)
        for side, sign in (("left", -1), ("right", 1)):
            o = sign*(r.width[q.k]/2 + .66)
            at = lambda u, y: np.array([*(r.at(q.q["at"] + u, o)*[1, 0, 1] + up*(q.y + y))])
            foot = -q.q["depth"] - .5
            ring = lambda k: np.array([at(-math.cos(x)*wide*k, foot + math.sin(x)*(high - 1.0)*k + .5) for x in t])
            inner, outer = ring(1.0), ring(1 + .55/wide)
            n = r.right[q.k]*sign
            P = np.concatenate([[at(0, foot)], inner]) + n*.02
            T = np.array([[0, k, k + 1] for k in range(1, len(t))])
            bag.add("arch", P, np.concatenate([T, T[:, ::-1]]), np.zeros((len(P), 2)))
            P = np.stack([inner, outer], 1) + n*.05
            T = strip(P)
            col = np.maximum(lv.tint(P.reshape(-1, 3) + n*1.5), .2)
            U = np.stack([np.repeat(t[:, None]*wide/2, 2, 1), np.tile([0, .5], (len(t), 1))], -1)
            bag.add("post", P, np.concatenate([T, T[:, ::-1]]), U, col)


def _upward(P):
    from mesh import strip
    T = strip(P)
    Q = P.reshape(-1, 3)
    n = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]])[:, 1]
    return T if n.sum() > 0 else T[:, ::-1]


OFF = {"bridge": .36, "rock": .5, "wall": .5, "bank": .9, "drop": .88, "rail": .55, "event": .6, "street": .5}


def boards(lv, found, a, b, bag):
    """A red and white board on each side where the road has become narrow, so that a driver sees the gap from far away."""
    from mesh import box, panel
    r, usual = lv.route, float(np.median(lv.route.width))
    for q in found:
        s = q["end"] - 4
        if q["kind"] != "narrows" or q["before"] - q["after"] < 2 or q["after"] > usual - 1 or not a <= s < b:
            continue
        k = int(s/STEP)
        if lv.surface[k].startswith("Tunnel"):
            continue
        for side, sign in (("left", -1), ("right", 1)):
            if lv.cut[side][k]:
                continue
            o = OFF.get(lv.kind[side][k], .7)
            off, h = lv.prof[side][0][k], lv.prof[side][1][k]
            e = lv._edge[side][k] + r.right[k]*sign*o + up*max(0, float(np.interp(o, off, h)) if lv.kind[side][k] in ("bridge", "drop") else 0)
            f = r.forward[k]*[1, 0, 1]
            col = np.maximum(lv.tint(e[None] + up)[0], .2)
            panel(bag, "stripes", e - f*.05 + up*.95, np.cross(up, -f)*.20, up*.52, col)
            box(bag, "post", e + up*.35, r.right[k]*.04, up*.62, f*.04, col)
