"""Where the road passes over itself: a bridge, with the lower stretch in the open underneath, or a tunnel, with solid ground on top of it.

A bridge has not to be asked for. Two stretches that cross on the map with enough height between them get a deck by themselves.
`tunnels=[s]` makes it a tunnel where the road goes under itself near s."""
import numpy as np

from route import STEP

up = np.array([0, 1.0, 0])
LIFT, DEEP, SHARP = 6.0, 7.5, .5                                   # least metres between the two roads, for a bridge and for a tunnel, and the sine of the least angle, 30 degrees
THICK, ABUT = 1.1, 10.0                                 # the deck, and how far the parapets run on past it
CAP = .58                                               # metres from the road's edge to the outside of the parapet


ROOF, LID = 4.8, 5.5                                     # inside height of a tunnel, and where the ground over it may begin


def find(r, tunnels=()):
    """Every place where a route crosses itself: distance along the `over` and `under` stretch, and half the deck's length."""
    c, n, out = r.pos[:, [0, 2]], r.n, []
    for a in range(0, n - 1, 400):
        i = np.arange(a, min(a + 400, n - 1))
        d = ((c[i, None] - c[None, :-1])**2).sum(2)
        gap = np.abs(i[:, None] - np.arange(n - 1))
        gap = np.minimum(gap, n - 1 - gap) if r.loop else gap
        for p, j in zip(*np.nonzero((d < 9) & (gap > 15) & (np.arange(n - 1) > i[:, None]))):
            k = i[p]
            u, v, w = c[k + 1] - c[k], c[j + 1] - c[j], c[j] - c[k]
            det = u[0]*v[1] - u[1]*v[0]
            if abs(det) < 1e-9:
                continue
            s, t = (w[0]*v[1] - w[1]*v[0])/det, (w[0]*u[1] - w[1]*u[0])/det
            if not (0 <= s < 1 and 0 <= t < 1):
                continue
            ya, yb = r.pos[k, 1], r.pos[j, 1]
            hi, lo = ((k + s), (j + t)) if ya >= yb else ((j + t), (k + s))
            sine, lift = abs(det)/np.linalg.norm(u)/np.linalg.norm(v), float(abs(ya - yb))
            sunk = any(away(r, float(at))[int(lo)] <= 60 for at in tunnels)
            cover = max((r.width[int(hi)]/2 + 13)/max(sine, SHARP), 30)
            out.append(dict(tunnel=sunk, need=DEEP if sunk else LIFT, ends=(even(r, lo*STEP - cover), even(r, lo*STEP + cover)), over=float(hi*STEP), under=float(lo*STEP), lift=lift, sine=float(sine),
                            half=float((r.width[int(lo)]/2 + 3 + .9*lift)/max(sine, SHARP)), ok=bool(lift >= (DEEP if sunk else LIFT) and sine >= SHARP)))
    return out


def away(r, s):
    d = np.abs(r.s - s)
    return np.minimum(d, r.length - d) if r.loop else d


def even(r, s):
    """The nearest sample that carries a visible row."""
    k = int(round(s/STEP/2))*2
    return k % (r.n - 1) if r.loop else int(np.clip(k, 0, r.n - 1))


def between(r, a, b):
    i = np.arange(r.n)
    return (i >= a) & (i <= b) if a <= b else (i >= a) | (i <= b)


def plan(lv):
    """The decks and tunnels of a level. `apart` marks the samples that have no say in the ground around them."""
    r = lv.route
    found = [q for q in find(r, lv.spec.get("tunnels", ())) if q["ok"]]
    lv.decks, lv.tunnels = [q for q in found if not q["tunnel"]], [q for q in found if q["tunnel"]]
    lv.lifted, lv.tube = np.zeros(r.n, bool), np.zeros(r.n, bool)
    for q in lv.decks:
        lv.lifted |= away(r, q["over"]) <= q["half"]
    for q in lv.tunnels:
        lv.tube |= between(r, *q["ends"])
    lv.apart = lv.lifted | lv.tube
    if lv.tunnels:
        at = [(s, sgn) for s in np.arange(4, r.length, 12) if lv.tube[int(s/STEP)] for sgn in (-1, 1)]
        lv.tube_heads = np.array([r.at(s, sgn*(r.width[int(s/STEP)]/2 - .5)) + up*(ROOF - .25) for s, sgn in at]).reshape(-1, 3)
        lv.tube_at = at


def sides(lv):
    for q in lv.decks:
        on = away(lv.route, q["over"]) <= q["half"] + ABUT
        lv.kind["left"][on] = lv.kind["right"][on] = "bridge"
    for q in lv.tunnels:
        a, b = q["ends"]
        for kind in lv.kind.values():
            kind[between(lv.route, even(lv.route, a*STEP - 16), even(lv.route, b*STEP + 16))] = "wall"
            kind[away(lv.route, q["over"]) <= 30/max(q["sine"], SHARP)] = "verge"
            kind[lv.tube] = "tunnel"


def profiles(lv):
    """A tunnel mouth is a clean edge: the cross-sections on both sides of it do not melt into each other."""
    near = np.convolve(lv.tube, np.ones(9), "same") > 0
    for side in lv.prof:
        pts = np.array([lv.sides[k]["pts"] for k in lv.kind[side][near]])
        lv.prof[side][0][near], lv.prof[side][1][near] = pts[..., 0], pts[..., 1]
        lv.stop[side][lv.tube] = lv.sides["tunnel"]["stop"]
        lv.room[side][lv.tube] = np.maximum(lv.room[side][lv.tube], 1)


def inside(lv, P, fade=.5):
    """1 in a tunnel, fading out over `fade` metres at its mouths."""
    r, k = lv.route, np.flatnonzero(lv.tube)
    P = np.asarray(P, float)
    from levelkit import nearest
    d, j = nearest(P[:, [0, 2]], r.pos[k][:, [0, 2]])
    i = k[j]
    end = np.min([np.minimum(np.abs(i - a), np.abs(i - b)) for a, b in (q["ends"] for q in lv.tunnels)], 0)*STEP
    way = np.abs(((P - r.pos[i])*r.forward[i]).sum(1))
    within = np.where((end == 0) & (way > .6), 0, np.clip((end + .5)/fade, 0, 1))
    return within*(d < r.width[i]/2 + 1.2)*(P[:, 1] < r.pos[i, 1] + ROOF + .2)


def terrain(lv, P):
    """The ground over a tunnel never dips into it, and is open just in front of its mouths, where the road is."""
    from levelkit import CELL, nearest
    r, shown, hole = lv.route, lv.shown.ravel(), lv.hole.ravel()
    k = np.flatnonzero(lv.tube)
    d, j = nearest(P, r.pos[k][:, [0, 2]])
    near = np.flatnonzero(d < 24)
    for q in lv.tunnels:
        a, b = q["ends"]
        for p in near:
            i = k[j[p]]
            if not between(r, a, b)[i]:
                continue
            v = P[p] - r.pos[i][[0, 2]]
            out = (v @ r.forward[i][[0, 2]])*(-1 if i == a else 1 if i == b else 0)      # metres in front of the mouth
            if abs(v @ r.right[i][[0, 2]]) < r.width[i]/2 + 1.6 + CELL*1.42:
                if out <= 0:
                    shown[p] = max(shown[p], r.pos[i, 1] + LID + .05)
                elif out < CELL*1.45:
                    hole[p] = True
    lv.shown, lv.hole = shown.reshape(lv.shown.shape), hole.reshape(lv.hole.shape)


def checks(lv, city):
    out, r = [], lv.route
    for q in find(r, lv.spec.get("tunnels", ())):
        where = f"the road crosses itself at {q['over']:.0f} and {q['under']:.0f} m"
        if city:
            out.append((False, f"{where}, and city levels cannot do that yet"))
            continue
        out.append((q["lift"] >= q["need"], f"{where}, {q['lift']:.1f} m above, {q['need']:g} needed for a {'tunnel' if q['tunnel'] else 'bridge'}"))
        out.append((q["sine"] >= SHARP, f"the crossing at {q['over']:.0f} m is {np.degrees(np.arcsin(min(1, q['sine']))):.0f} degrees sharp, 30 needed"))
        if not r.loop:
            out.append((q["half"] + ABUT < q["over"] < r.length - q["half"] - ABUT, f"the bridge at {q['over']:.0f} m ends before the road does"))
    for at in lv.spec.get("tunnels", ()):
        out.append((any(q["tunnel"] and away(r, at)[int(q["under"]/STEP)] <= 60 for q in find(r, [at])), f"the road goes under itself at {at:.0f} m, where a tunnel is asked for"))
    return out


def together(lv, i, j):
    """True for two samples that are close only because their roads cross there."""
    r = lv.route
    out = np.zeros(np.broadcast(i, j).shape, bool)
    for q in find(r):
        reach = max(q["half"], 24) + 30/max(q["sine"], SHARP)
        a, b = away(r, q["over"]) < reach, away(r, q["under"]) < reach
        out |= a[i] & b[j] | b[i] & a[j]
    return out


def clear(lv):
    """No tree stands under a deck or grows through it."""
    r = lv.route
    c, w = r.pos[lv.lifted][:, [0, 2]], r.width[lv.lifted]/2
    near = lambda P: (np.sqrt(((P[:, None] - c[None])**2).sum(2)) - w).min(1) if len(P) else np.zeros(0)
    P, tall = np.array([(i[1], i[3]) for i in lv.items]), np.array([i[0] not in ("tuft", "bush") for i in lv.items])
    d = near(P)
    lv.items = [q for q, k, t in zip(lv.items, d, tall) if k > (5 if t else .8)]
    lv.tree_xy = lv.tree_xy[near(lv.tree_xy) > 5]


def shade(lv, P):
    """1 in the shadow of a deck."""
    out, r = inside(lv, P) if lv.tunnels else np.zeros(len(P)), lv.route
    for q in lv.decks:
        k = int(q["over"]/STEP)
        t = (r.pos[k, 1] - THICK - P[:, 1])/max(lv.sun[1], .05)
        d = (P + lv.sun*t[:, None] - r.pos[k])[:, [0, 2]]
        along, across = np.abs(d @ r.forward[k][[0, 2]]), np.abs(d @ r.right[k][[0, 2]])
        out = np.maximum(out, (t > 1)*np.clip(q["half"] + .5 - along, 0, 1)*np.clip(r.width[k]/2 + CAP + .5 - across, 0, 1))
    return out


def outline(lv, k):
    """The four corners across a deck: parapet and underside on the left, underside and parapet on the right."""
    r, out = lv.route, lv.route.right[k]*CAP
    a, b = r.at(r.s[k], -r.width[k]/2) - out, r.at(r.s[k], r.width[k]/2) + out
    return np.stack([a + up*.76, a - up*THICK, b - up*THICK, b + up*.76], -2)


def casters(lv):
    """What throws the sharp shadow of a deck: its underside and its parapets."""
    from mesh import strip
    r, out = lv.route, [np.zeros((0, 3, 3))]
    for q in lv.tunnels:                                 # the head walls, as a slab across each mouth
        for a, to in zip(q["ends"], (1, -1)):
            c, x, f = r.pos[a] + up*LID, r.right[a]*(r.width[a]/2 + 7), r.forward[a]*to*8
            out.append(np.array([[c - x, c + x, c + x + f], [c - x, c + x + f, c - x + f]]))
    for k in np.flatnonzero(lv.lifted[:-1] & lv.lifted[1:]):
        R = outline(lv, np.array([k, k + 1]))
        out.append(R.reshape(-1, 3)[strip(R)])
    return np.concatenate(out)


def build(lv, i, bag):
    """Underside, outer faces and end walls of the decks, on the same rows as the road above."""
    from mesh import strip
    below = lambda P: lv.tint(P) if lv.night else np.full((len(P), 3), (.44, .46, .48))
    r, on, ring = lv.route, lv.lifted[i], lambda k: outline(lv, k)
    for k in np.flatnonzero(on[:-1] & on[1:]):
        R = ring(i[k:k + 2])
        for a in range(3):
            P = R[:, a:a + 2]
            T, Q = strip(P), P.reshape(-1, 3)
            size = np.linalg.norm(P[0, 1] - P[0, 0])
            U = np.array([[q/4.5, y] for q in r.s[i[k:k + 2]] for y in (0, size/4.5)])
            bag.add("wall", Q, np.concatenate([T, T[:, ::-1]]), U, lv.tint(Q)*.9 if a != 1 else below(Q))
    for k in np.flatnonzero(on):                         # where the deck rests on the bank
        for to in (-1, 1):
            n = i[k] + to*(i[1] - i[0])
            if 0 <= n < r.n and lv.lifted[n] and (0 <= k + to < len(i)) or not (0 <= n < r.n) or lv.lifted[n]:
                continue
            R = ring(i[k:k + 1])[0]
            q = min(lv.decks, key=lambda q: away(r, q["over"])[i[k]])
            foot = R[[1, 2]].copy()
            foot[:, 1] = r.pos[int(q["under"]/STEP), 1] - 1.5          # the bank in front of it is anyone's guess, the lower road is not
            P = np.stack([R[1] + up*.6, R[2] + up*.6, foot[0], foot[1]])
            wide, tall = np.linalg.norm(R[2] - R[1])/4.5, (P[0, 1] - foot[0, 1])/4.5
            T = np.array([[0, 1, 2], [1, 3, 2]])
            bag.add("wall", P, np.concatenate([T, T[:, ::-1]]), [[0, 0], [wide, 0], [0, tall], [wide, tall]], below(P))


def tunnels(lv, i, a, b, bag, roof):
    """Ceiling, lamps and mouths, on the same rows as the road."""
    from mesh import box, strip
    r, on = lv.route, lv.tube[i]
    for k in np.flatnonzero(on[:-1] & on[1:]):
        left, right = lv.side_point("left", i[k:k + 2], 5), lv.side_point("right", i[k:k + 2], 5)
        P = np.stack([right + (left - right)*t for t in np.linspace(0, 1, 6)], 1)
        roof.add("tunnel", P, strip(P), np.stack([np.repeat(r.s[i[k:k + 2]][:, None]/ROOF, 6, 1), np.tile([.02, .40]*3, (2, 1))], -1), lv.tint(P.reshape(-1, 3) - up*.3))
    for (s, _), p in zip(lv.tube_at, lv.tube_heads):
        if a <= s < b:
            k = int(s/STEP)
            box(bag, "glow_tunnel", p + up*.12, r.right[k]*.16, up*.07, -r.forward[k]*.75, (1, 1, 1))
    for q in lv.tunnels:
        for m, to in zip(q["ends"], (-1, 1)):
            if not a <= m*STEP < b:
                continue
            x, out, c, w = r.right[m], r.forward[m]*to, r.pos[m], r.width[m]/2 + .62
            tall, wide = LID + 1.1, w + 8.5
            # the face with its opening: a beam over the road and a wing on each side that steps down with the hill
            shape = [[(-w, ROOF - .05), (w, ROOF - .05), (w, tall), (-w, tall)]]
            shape += [[(sgn*w, -1.5), (sgn*wide, -1.5), (sgn*wide, tall - 2.6), (sgn*w, tall)] for sgn in (-1, 1)]
            for quad in shape:
                for off in (.12, -.7):
                    P = np.array([c + x*u + up*v + out*off for u, v in quad])
                    face(bag, P, [[u/4.5, -v/4.5] for u, v in quad], lv.tint(P + out*.8 if off > 0 else P + up*2))
            rim = [(-wide, tall - 2.6), (-w, tall), (w, tall), (wide, tall - 2.6)]
            for (u0, v0), (u1, v1) in zip(rim, rim[1:]):
                P = np.array([c + x*u + up*v + out*o for u, v, o in ((u0, v0, .2), (u1, v1, .2), (u1, v1, -.75), (u0, v0, -.75))])
                face(bag, P, [[0, 0], [abs(u1 - u0)/4.5, 0], [abs(u1 - u0)/4.5, .2], [0, .2]], lv.tint(P + up*.1))
            G = np.array([c + x*u + out*o + up*LID for u, o in ((-wide + 1, -.6), (wide - 1, -.6), (wide - 1, -9), (-wide + 1, -9))])
            face(bag, G, G[:, [0, 2]]/lv.tile["grass"], lv.tint(G + up), "grass")


def face(bag, P, uv, col, mat="wall"):
    bag.add(mat, P, [[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]], uv, col)
