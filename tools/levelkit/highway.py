"""What a paved road through the country looks like close up: its painted lines, its dusty edges, and the place where the race leaves it for a loose road.

Measured from a valley course: dashes of 3 m with gaps of 4 m, solid lines in corners, narrow edge lines, tarmac that gets paler over
its last half metre, and a turn-off where the race crosses the highway's own edge line while the highway carries on behind boards.
"""
import math

import numpy as np

import textures as tx
from mesh import strip
from route import STEP
from textures import noise

up = np.array([0, 1.0, 0])
DASH, GAP, LEAD = 3.0, 4.0, 26.0                        # metres of paint, of gap, and of solid line before and after a corner


def hard(name):
    return name.rstrip("2") in tx.HARD


def patch(lv, s, offs, lift):
    """Points over the road at the distances s, offs metres right of the middle."""
    r = lv.route
    half = np.interp(s, r.s, r.width)/2
    P = np.stack([r.at(s, np.broadcast_to(o, np.shape(s)).astype(float)) for o in np.moveaxis(np.broadcast_to(offs, (len(s), np.shape(offs)[-1])), 1, 0)], 1)
    P[..., 1] += lift + np.maximum(0, 1 - np.abs(np.broadcast_to(offs, P.shape[:2]))/half[:, None])*.05
    return P


def paint(lv, over, mat, s0, s1, off, w=.07, side=0):
    """A stripe along the road. With a side it keeps its distance from that edge, otherwise from the middle."""
    r = lv.route
    s = np.unique(np.concatenate([[s0], np.arange(math.ceil(s0/4)*4, s1, 4.0), [s1]]))
    o = off + side*np.interp(s, r.s, r.width)/2
    P = patch(lv, s, np.stack([o - w, o + w], 1), .016)
    Q = P.reshape(-1, 3)
    over.add(mat, P, strip(P), np.stack([np.tile([0, .14], (len(s), 1)), np.repeat(s[:, None]/2, 2, 1)], -1), np.hstack([lv.tint(Q), np.full((len(Q), 1), .9)]))


def markings(lv, a, b, over):
    """All lines between a and b: the edges, and a middle that is broken on the straights and double in and near corners."""
    r = lv.route
    b = min(b, r.length)
    ok = np.array([hard(n) for n in lv.surface])
    bend = np.abs(r.curv) > 1/90
    wide = int(LEAD/STEP)
    solid = np.convolve(bend, np.ones(2*wide + 1), "same") > 0 if not r.loop else np.array([np.roll(bend, k) for k in range(-wide, wide + 1, 3)]).any(0)
    for q in getattr(lv, "turnoffs", {}).values():                    # no lines where the race crosses the highway's edge
        ok[(r.s > q["lo"]) & (r.s < q["hi"])] = False
    at = lambda A, s: A[np.clip((np.asarray(s)/STEP).astype(int), 0, r.n - 1)]
    def spans(mask):
        i = np.arange(int(a/STEP), int(math.ceil(b/STEP)) + 1)
        m = np.concatenate([[False], at(mask, i*STEP), [False]])
        edge = np.flatnonzero(m[1:] != m[:-1])
        return [(max(a, i[p]*STEP), min(b, i[q - 1]*STEP)) for p, q in zip(edge[::2], edge[1::2]) if q - 1 > p]
    for side, sign in (("left", -1), ("right", 1)):
        for s0, s1 in spans(ok & ~lv.mouth[side]):
            paint(lv, over, "paint", s0, s1, -.30*sign, .055, sign)
    mid = "paint_yellow" if lv.spec.get("yellow_line") else "paint"
    for s0, s1 in spans(ok & solid):
        for o in (-.11, .11) if mid == "paint_yellow" else (0,):
            paint(lv, over, mid, s0, s1, o, .05 if o else .07)
    for s0 in np.arange(math.ceil(a/(DASH + GAP))*(DASH + GAP), b, DASH + GAP):
        s = np.array([s0, s0 + DASH])
        if s0 + DASH < r.length and at(ok & ~solid, s).all():
            paint(lv, over, mid, s0, s0 + DASH, 0, .06)


def dust(lv, a, b, over, mat):
    """Tarmac gets paler towards its edges, where sand from the verge lies on it."""
    r = lv.route
    s = np.arange(a, min(b, r.length) + .1, 4.0)
    ok = np.array([hard(n) for n in lv.surface])[np.clip((s/STEP).astype(int), 0, r.n - 1)]
    if len(s) < 2 or not ok.any():
        return
    half = np.interp(s, r.s, r.width)/2
    n = noise(256, .05, lv.seed + 611, 1.2)
    for sign in (-1, 1):
        inward = np.array([0, .25, .7, 1.3])
        P = patch(lv, s, sign*(half[:, None] - inward), .010)
        Q = P.reshape(-1, 3)
        rough = n[(s*3).astype(int) % 256, 40 + sign*20]
        alpha = np.stack([.62 + .2*rough, .34 + .25*rough, .10*rough, 0*rough], 1)*ok[:, None]
        T = strip(P, -sign)
        over.add(mat, P, T, np.stack([np.tile(inward/3, (len(s), 1)), np.repeat(s[:, None]/3, 4, 1)], -1),
                 np.hstack([lv.tint(Q)*.95, alpha.reshape(-1, 1)]))


def turnoffs(lv):
    """Where the surface changes, the line that parts the two. Beside a `highway` it is that road's own edge, otherwise a ragged slant."""
    r, out = lv.route, {}
    for k in np.flatnonzero(lv.surface[1:] != lv.surface[:-1]) + 1:
        s = k*STEP
        if hard(lv.surface[k]) == hard(lv.surface[k - 1]):
            continue
        spur = next((sp for sp in getattr(lv, "spurs", []) if sp.kind == "highway" and abs(sp.at - s) < 45), None)
        f, n = r.forward[k][[0, 2]], r.right[k][[0, 2]]
        if spur:
            leaves = spur.a < math.pi/2
            side = spur.down if leaves else ("left" if spur.down == "right" else "right")
            d = spur.forward[0]
            p = spur.edge_at(side, spur.t_meet[side])
            n2 = np.array([-d[1], d[0]])
            n2 = n2 if (n2 @ f > 0) == leaves else -n2                 # towards the loose road
            reach = r.width[k]/abs(math.sin(spur.a))
            ends = sorted((spur.mouth_s[side], spur.mouth_s[side] - reach*math.cos(spur.a)))
        else:
            d = (n + .35*f)/np.hypot(1, .35)
            p = r.pos[k][[0, 2]]
            n2 = np.array([-d[1], d[0]])
            n2 = n2 if (n2 @ f > 0) == hard(lv.surface[k - 1]) else -n2
            ends = (s - 4, s + 4)
        out[int(k)] = dict(s=s, p=p, d=d, n=n2, lo=ends[0] - 1, hi=ends[1] + 1, spur=spur)
    return out


def changeover(lv, k, over):
    """Loose road and tarmac meet along a line that crosses the road at a slant, with gravel carried out onto the tarmac."""
    q, r = lv.turnoffs[k], lv.route
    first, then = lv.surface[k - 1].rstrip("2"), lv.surface[k].rstrip("2")
    loose, paved = (then, first) if hard(first) else (first, then)
    grain = noise(256, .03, lv.seed + 612, 1.0)
    for lo, hi, name in ((q["lo"] - 2, q["s"], then), (q["s"], q["hi"] + 2, first)):              # each half shows what lies past the line
        name_ = name
        if hi - lo < 1:
            continue
        s = np.linspace(max(lo, 0), min(hi, r.length), max(2, int((hi - lo)/.8)))
        half = np.interp(s, r.s, r.width)/2
        P = patch(lv, s, np.linspace(-1, 1, 21)[None]*half[:, None], .011)
        away = (P[..., [0, 2]] - q["p"]) @ q["n"]                                                   # metres onto the loose side
        rough = grain[(P[..., 0]*5).astype(int) % 256, (P[..., 2]*5).astype(int) % 256] - .5
        t = np.clip(.5 + (away + 2.2*rough)/.9, 0, 1)
        _lay(lv, over, name_, P, t if name == loose else 1 - t, s)
    # gravel carried onto the tarmac: thick near the line, then only between and beside the wheels
    way = 1 if hard(then) else -1
    far = 34.0
    a, b = sorted(((q["lo"] if way > 0 else q["hi"]), (q["hi"] if way > 0 else q["lo"]) + way*far))
    s = np.arange(max(a, 0), min(b, r.length), 1.0)
    half = np.interp(s, r.s, r.width)/2
    u = np.linspace(-1, 1, 17)
    P = patch(lv, s, u[None]*half[:, None], .013)
    away = -(P[..., [0, 2]] - q["p"]) @ q["n"]
    rough = grain[(P[..., 0]*3).astype(int) % 256, (P[..., 2]*3).astype(int) % 256]
    wheel = np.exp(-((np.abs(u)*half[:, None] - 1.9)/.75)**2)
    t = np.clip(.95*np.exp(-np.clip(away, 0, None)/11)*(.25 + 1.1*rough)*(1 - .55*wheel), 0, .8)*(away > -.5)
    t *= np.clip(np.minimum(s - s[0], s[-1] - s)/3, 0, 1)[:, None] if way < 0 else np.clip((s[-1] - s)/3, 0, 1)[:, None]
    _lay(lv, over, loose, P, t, s)
    # the highway's own edge line runs on across the mouth
    if q["spur"]:
        reach = (q["hi"] - q["lo"])*1.02
        g = np.linspace(-reach, reach, 61)
        c = q["p"] + q["d"]*g[:, None] - q["n"]*.30
        from route import beside
        i, _, o = beside(c, r)
        on = np.abs(o) < r.width[i]/2 - .1
        c = c[on]
        if len(c) > 2:
            from route import surface_height
            W = np.stack([c - q["n"]*.055, c + q["n"]*.055], 1)
            y = surface_height(W.reshape(-1, 2), r).reshape(W.shape[:2]) + .05*np.clip(1 - np.abs(o[on])/(r.width[i[on]]/2), 0, 1)[:, None] + .020
            W = np.dstack([W[..., 0], y, W[..., 1]])
            T = strip(W)
            n = np.cross(W.reshape(-1, 3)[T[0, 1]] - W.reshape(-1, 3)[T[0, 0]], W.reshape(-1, 3)[T[0, 2]] - W.reshape(-1, 3)[T[0, 0]])
            T = T if n[1] > 0 else T[:, ::-1]
            v = np.linalg.norm(c - c[0], axis=1)/2
            over.add("paint", W, T, np.stack([np.tile([0, .14], (len(c), 1)), np.repeat(v[:, None], 2, 1)], -1), np.hstack([lv.tint(W.reshape(-1, 3)), np.full((2*len(c), 1), .72)]))


def _lay(lv, over, name, P, t, s):
    if t.max() < .02:
        return
    half = np.interp(s, lv.route.s, lv.route.width)/2
    if hard(name):
        U = np.stack([np.linspace(-1, 1, P.shape[1])[None]*half[:, None]/3, np.repeat(s[:, None]/3, P.shape[1], 1)], -1)
    else:
        U = np.stack([np.tile(np.linspace(0, 1, P.shape[1]), (len(s), 1)), np.repeat(s[:, None]/lv.along, P.shape[1], 1)], -1)
    T = strip(P)
    T = T[t.ravel()[T].max(1) > .01]
    keep = np.unique(T)
    new = np.full(P.shape[0]*P.shape[1], -1)
    new[keep] = np.arange(len(keep))
    Q = P.reshape(-1, 3)[keep]
    over.add("blend_" + name, Q, new[T], U.reshape(-1, 2)[keep], np.hstack([lv.tint(Q, dark=(.72, .74, .78), jitter=.10), t.reshape(-1, 1)[keep]]))
