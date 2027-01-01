"""python3 build.py levels/NAME.py OUTDIR [--check] [--night]

Writes OUTDIR/NAME/ with level.glb, plants.glb, sky.jpg, level.json and map.png. --check stops after the checks and
the map, which takes a few seconds. --night builds the same level after dark, as NAME_night. Exits 1 if a check fails.
"""
import argparse
import importlib.util
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textures as tx
from glb import Glb
import citytex as ct
from city import City, car, city_materials, dress, zebra
from city import NIGHT as CITY_NIGHT
from city import SIDES as CITY_SIDES
from levelkit import CHUNK, ROW, SIDES, TILE, Level, Plant, grid_tris, nearest, normals, prototypes
import shadow
from city import marks
from alpine import SIDES as ALPINE_SIDES
from alpine import Alpine
from alpine import materials as alpine_materials
from photos import load
from mesh import Bag, box, panel, strip
from route import STEP, pace_notes

SURFACES = ("Tarmac", "Gravel", "Dirt", "Snow", "Wet", "Water", "Tunnel",
            "Tarmac2", "Gravel2", "Dirt2", "Snow2", "Wet2", "Water2", "Tunnel2")       # the names slide_car reads


NIGHT = dict(sky=(7, 11, 26), haze=(14, 23, 27), cloud=(20, 24, 36), clouds=.35, fog=.0035,      # replaces the day palette
             moon=(.105, .135, .190), lamp=(1.0, .80, .50))                                          # baked light, linear


# ---------------------------------------------------------------- checks
def validate(spec):
    """Names that would stop the build, caught with a readable message."""
    wrong = []
    names = lambda v: {v} if isinstance(v, str) else {n for _, n in v}
    city = spec.get("place") == "city"
    sides = CITY_SIDES if city else ALPINE_SIDES if spec.get("place") == "alpine" else SIDES
    if spec.get("place", "country") not in ("country", "city", "alpine"):
        wrong.append(f"place: {spec['place']!r} should be country, city or alpine")
    if spec.get("place") == "alpine":
        wrong += [f"{key}: an alpine level needs it" for key in ("rim", "peaks", "treeline", "snowline") if key not in spec]
    if spec.get("loop") and city:
        wrong.append("loop: city levels cannot be circuits yet")
    for key, known in (("surface", SURFACES), ("left", sides), ("right", sides)):
        wrong += [f"{key}: {n!r} is not one of {', '.join(known)}" for n in sorted(names(spec[key]) - set(known))]
    wrong += [f"palette road: no colour for {n!r}" for n in sorted({n.rstrip('2') for n in names(spec["surface"])} - set(spec["palette"]["road"]))]
    wrong += [f"palette leaf: no colours for {n!r}" for n in sorted({*spec["mix"], *(() if city else ("bush", "tuft"))} - set(spec["palette"]["leaf"]))]
    wrong += [f"line: {seg!r} should be straight, left or right" for seg in spec["line"] if seg[0] not in ("straight", "left", "right")]
    if spec.get("time", "day") not in ("day", "night"):
        wrong.append(f"time: {spec['time']!r} should be day or night")
    if wrong:
        sys.exit("FAIL " + "\nFAIL ".join(wrong))


def spec_run_out(lv):
    return lv.spec.get("run_out", 60)


def checks(lv):
    out, r = [], lv.route
    def say(ok, text):
        out.append((bool(ok), text))
    if r.loop:
        bend, more = r.stretched
        say(bend <= 25, f"the circuit closes: corners took up {bend:.0f} degrees, limit 25, and straights {-more.min():.0f} m less to {more.max():.0f} m more")
    k = np.abs(r.curv).max()
    say(1/k > r.width.min()*.5 + 6, f"tightest corner {1/k:.0f} m radius, and the inside edge needs {r.width.min()*.5 + 6:.0f} or more")
    say(np.abs(r.grade).max() < .17, f"steepest stretch {np.abs(r.grade).max()*100:.0f}%, limit 17")
    say(6 <= r.width.min() and r.width.max() <= 14, f"road {r.width.min():.1f} to {r.width.max():.1f} m wide, range 6 to 14")
    c, worst = r.pos[:, [0, 2]], 1e9
    where = (0, 0)
    gap = int(60/STEP)
    for i in range(0, r.n - gap, 2):
        last = r.n - max(0, gap - i) if r.loop else r.n       # on a circuit the end is next to the start
        d = np.linalg.norm(c[i + gap:last] - c[i], axis=1)
        j = int(d.argmin())
        if d[j] < worst:
            worst, where = d[j], (i*STEP, (i + gap + j)*STEP)
    need = r.width.max() + 5
    say(worst > need, f"closest two stretches are {worst:.0f} m apart at {where[0]:.0f} and {where[1]:.0f} m, {need:.0f} needed")
    lips = [abs(lv.route.pos[a, 1] - lv.route.pos[b, 1]) for a, b in [(int(where[0]/STEP), min(int(where[1]/STEP), r.n - 1))]]
    say(worst > 30 or lips[0] < (worst - need + 2)*1.6, f"they differ {lips[0]:.0f} m in height, which the slope between them must hold")
    cs = r.corners()
    share = sum(x["end"] - x["start"] for x in cs)/r.length
    city = isinstance(lv, City)
    low, far = (15, 500) if city or lv.spec.get("fast") else (30, 320)              # city roads run straighter
    say(low/100 <= share <= .85, f"{len(cs)} corners on {share*100:.0f}% of the road, range {low} to 85")
    straight = max([b["start"] - a["end"] for a, b in zip(cs, cs[1:])] + ([cs[0]["start"] + r.length - cs[-1]["end"]] if r.loop else []) + [0])
    say(straight <= far, f"longest straight between corners {straight:.0f} m, limit {far}")
    late = [f"{k} at {v[0]}" for k in ("surface", "left", "right", "width") if isinstance(lv.spec[k], list) for v in lv.spec[k] if v[0] >= r.length]
    late += [f"checkpoint at {v}" for v in lv.spec.get("checkpoints", []) if v > r.length - spec_run_out(lv)]
    say(not late, f"every zone starts before the end at {r.length:.0f} m" + (f", except {', '.join(late)}" if late else ""))
    if len(lv.tree_xy):
        d, i = nearest(lv.tree_xy, c)
        say((d - r.width[i]/2).min() > 2.5, f"closest tree trunk is {(d - r.width[i]/2).min():.1f} m from the road, 2.5 needed")
    if city:
        out += city_checks(lv)
    step = np.abs(np.diff(r.grade))/STEP
    say(step.max() < .02, f"sharpest crest or dip bends {step.max()*100:.2f}% per metre, limit 2")
    return out


def city_checks(lv):
    """What a road through a city must respect: streets at ground level, tunnels deep enough, walls where the road is raised."""
    r, out = lv.route, []
    y = r.pos[:, 1]
    def say(bad, text):
        where = ", ".join(f"{k*STEP:.0f} m" for k in np.flatnonzero(bad)[:1])
        out.append((not bad.any(), text + (f", wrong from {where}" if bad.any() else "")))
    street, cutting = (sum((lv.kind[k] == name).astype(int) for k in ("left", "right")) > 0 for name in ("street", "cutting"))
    say(street & (abs(y) > .45), f"{street.sum()*STEP:.0f} m of street lies at ground level, within 0.45 m")
    say(cutting & (y > .6), f"{cutting.sum()*STEP:.0f} m of cutting lies below ground level")
    say(lv.under & (y > -6.2), f"{lv.under.sum()*STEP:.0f} m of tunnel is at least 6.2 m deep")
    say((y < -.6) & ~cutting & ~lv.under, "every stretch below ground has cutting or tunnel sides")
    return out


# ---------------------------------------------------------------- materials
def materials(g, spec, seed):
    """Opaque ground, masked leaves, and three see-through overlays that lie on the road."""
    p, m, tex = spec["palette"], {}, {}
    for name in sorted({s.rstrip("2") for s in spec["_surfaces"]}):
        hard = name in tx.HARD
        tex[name] = tx.asphalt(seed, {k.rstrip("2"): v for k, v in p["road"].items()}[name]) if hard else tx.road(name, seed, p)
        if name == "Tarmac":
            m["deck"] = g.material("deck", tex[name], rough=.92)
        m["road_" + name] = g.material("road_" + name, tex[name], rough=.92)
        m["blend_" + name] = g.material("overlay_blend_" + name, tex[name], alpha="BLEND", rough=.92)
    city = spec.get("place") == "city"
    if "road_Tunnel" in m:
        lit = ct.washed(tex["Tunnel"], (1, .62, .24), .42)
        m["road_Tunnel"] = g.material("road_Tunnel", tex["Tunnel"], glow=lit, rough=.92)
    if city:
        city_materials(g, spec, seed, m)
    else:
        country_materials(g, spec, seed, m)
    if spec.get("place") == "alpine":
        alpine_materials(g, spec, seed, m)
    m["paint"] = g.material("overlay_paint", tx.paint(seed + 6), alpha="BLEND")
    m["wear"] = g.material("overlay_wear", tx.wear(seed + 11), alpha="BLEND")
    m["skid"] = g.material("overlay_skid", tx.skid(seed + 7), alpha="BLEND")
    m["canopy"] = g.material("overlay_canopy", tx.canopy_shadow(seed + 8, p.get("shadow", .72)), alpha="BLEND")
    m["rail"] = g.material("rail", tx.rail(p), rough=.55, double=True)
    m["post"] = g.material("post", tx.concrete(seed + 9, p))
    m["sign_left"] = g.material("sign_left", tx.chevron(False), rough=.6)
    m["sign_right"] = g.material("sign_right", tx.chevron(True), rough=.6)
    m["lamp"] = g.material("glow_lamp", color=(1, .86, .62, 1))
    m["checker"] = g.material("checker", tx.checker(), rough=.7, double=True)
    return m


def country_materials(g, spec, seed, m):
    p = spec["palette"]
    m["shoulder"] = g.material("shoulder", tx.shoulder(seed + 1, p))
    m["gutter"] = g.material("gutter", tx.concrete(seed + 2, p))
    m["grass"] = g.material("grass", tx.grass(seed + 3, p))
    m["rock"] = g.material("rock", tx.rock(seed + 4, p), normal=load("rock_relief"))
    m["wall"] = g.material("wall", tx.wall(seed + 5, p), normal=load("blocks_relief"))
    m["forest"] = g.material("forest", tx.forest_strip(seed + 10, list(spec["mix"]), p), alpha="MASK", cutoff=.4, double=True)


def plant_materials(g, spec, seed):
    p, l = spec["palette"], spec["palette"]["leaf"]
    im = {"bark": tx.bark(seed, p)}
    if spec.get("place") != "city":
        im.update(tuft=tx.tuft(seed + 1, *l["tuft"]), bush=tx.bush(seed + 2, *l["bush"], spec.get("flower")))
    for k in spec["mix"]:
        if k == "conifer":
            im["needles"], im["conifer_card"] = tx.needles(seed + 3, *l[k], p["bark"]), tx.conifer(seed + 4, *l[k], p["bark"])
        else:
            im[f"{k}_leaf"], im[f"{k}_card"] = tx.leaves(seed + 5, *l[k]), tx.broadleaf(seed + 6, *l[k], p["bark"])
    made = {"car_paint": g.material("car_paint", rough=.35), "car_dark": g.material("car_dark", color=(.05, .06, .07, 1), rough=.25)} if spec.get("place") == "city" else {}
    return made | {k: g.material(k, v.convert("RGB") if k == "bark" else v, alpha="OPAQUE" if k == "bark" else "MASK", cutoff=.4, double=k != "bark")
            for k, v in im.items()}


# ---------------------------------------------------------------- the level
def road_tint(lv, P):
    return lv.open_tint(P) if isinstance(lv, City) else lv.tint(P, dark=(.72, .74, .78), jitter=.10)


def road_uv(lv, seg):
    """Asphalt repeats every three metres, both ways."""
    half = lv.route.width[seg]/2
    return np.stack([np.linspace(-1, 1, 5)[None]*half[:, None]/3, np.repeat(lv.route.s[seg][:, None]/3, 5, 1)], -1)


def build_chunk(lv, a, b, far, bag, road, over):
    r, spec = lv.route, lv.spec
    i = lv.rows(a, b)
    up = np.array([0, 1.0, 0])
    # road, cut where the surface changes
    cut = [0] + [k for k in range(1, len(i)) if lv.surface[i[k]] != lv.surface[i[k - 1]]] + [len(i) - 1]
    for c0, c1 in zip(cut, cut[1:]):
        if c1 <= c0:
            continue
        seg = i[c0:c1 + 1]
        name = lv.surface[seg[0]].rstrip("2")
        P, U = lv.road_strip(seg)
        Q = P.reshape(-1, 3)
        if name in tx.HARD:
            over.add("wear", P + up*.008, strip(P), U*[1, .25], road_tint(lv, Q))
            U = road_uv(lv, seg)
        road.add("road_" + name, Q, strip(P), U, road_tint(lv, Q))
    # the next surface fades in over the last 10 m of this one
    for s in np.flatnonzero(lv.surface[1:] != lv.surface[:-1]) + 1:
        if a <= s*STEP < b and s > 5:
            seg = np.arange(s - 5, s + 1)
            P, U = lv.road_strip(seg, lift=.012)
            if lv.surface[s].rstrip("2") in tx.HARD:
                U = road_uv(lv, seg)
            t = np.repeat(np.linspace(0, 1, len(seg))[:, None], P.shape[1], 1).ravel()
            C = np.hstack([road_tint(lv, P.reshape(-1, 3)), t[:, None]**1.3])
            over.add("blend_" + lv.surface[s].rstrip("2"), P, strip(P), U, C)
    # roadsides
    for side, sign in (("left", -1), ("right", 1)):
        pts = np.stack([lv.side_point(side, i, j) for j in range(8)], 1)
        mats = np.array([(lv.sides[k]["mats"] + ["grass"])[:7] for k in lv.kind[side][i]])
        across = np.concatenate([np.zeros((len(i), 1)), np.cumsum(np.linalg.norm(np.diff(pts, axis=1), axis=2), 1)], 1)
        T = strip(pts, sign)
        N = normals(pts.reshape(-1, 3), T).reshape(pts.shape)
        tint = lv.tint(pts.reshape(-1, 3)).reshape(pts.shape)
        for j in range(7):
            for name in sorted(set(mats[:-1, j])):
                on = mats[:-1, j] == name
                P = pts[:, j:j + 2]
                k = np.flatnonzero(on)
                t = np.concatenate([np.stack([k*2, k*2 + 1, k*2 + 2], 1), np.stack([k*2 + 1, k*2 + 3, k*2 + 2], 1)])
                t = t if sign > 0 else t[:, ::-1]
                flat, size = name in ("grass", "shoulder", "pave"), lv.tile[name]
                U = P[..., [0, 2]]/size if flat and j not in (0, 1) else np.stack([np.repeat(r.s[i][:, None], 2, 1)/size, -across[:, j:j + 2]/size], -1)
                c = tint[:, j:j + 2].copy()
                if name == "gutter" and j < 2:
                    c *= .8
                keep = np.unique(t)
                new = np.full(len(i)*2, -1)
                new[keep] = np.arange(len(keep))
                bag.add(name, P.reshape(-1, 3)[keep], new[t], U.reshape(-1, 2)[keep], c.reshape(-1, 3)[keep], N[:, j:j + 2].reshape(-1, 3)[keep])
        # guardrail
        on = lv.kind[side][i] == "rail"
        for k in np.flatnonzero(on[:-1] & on[1:]):
            e = lv._edge[side][i[k:k + 2]] + r.right[i[k:k + 2]]*(sign*.72)
            h = r.right[i[k:k + 2]]*sign
            ring = [(0, .78), (-.05, .66), (.02, .58), (-.05, .48), (0, .38)]
            P = np.stack([e + h*o + up*y for o, y in ring], 1)
            U = np.stack([np.repeat(r.s[i[k:k + 2]][:, None]/4, 5, 1), np.tile(np.linspace(0, 1, 5), (2, 1))], -1)
            bag.add("rail", P, strip(P, sign), U, np.repeat(lv.tint(e), 5, 0)*.9)
            f = r.forward[i[k]]
            box(bag, "post", e[0] + h[0]*.10 + up*.32, h[0]*.06, up*.40, f*.06, lv.tint(e[:1])[0]*.9)
        # marker posts where the verge is open
        for k in range(0, len(i) - 1, 5):
            if lv.kind[side][i[k]] in ("verge", "bank") and lv.room[side][i[k]] > 2:
                e = lv._edge[side][i[k]] + r.right[i[k]]*sign*.55
                box(bag, "post", e + up*.42, r.right[i[k]]*.05, up*.44, r.forward[i[k]]*.05, lv.tint(e[None])[0]*1.1)
    # painted lines, on tarmac only
    half = r.width[i]/2
    hard = np.array([lv.surface[k].startswith(("Tarmac", "Wet", "Tunnel")) for k in i])
    for k in np.flatnonzero(hard[:-1] & hard[1:]):
        seg = i[k:k + 2]
        lines = [(-1 + .30/half[k], .07), (1 - .30/half[k], .07)]
        bend = abs(r.curv[seg[0]]) > 1/70
        if bend or (int(round(r.s[seg[0]]/ROW)) % 3 == 0):
            lines.append((0, .07))
        for u, w in lines:
            w = w/half[k]
            P, _ = lv.road_strip(seg, across=1, lift=.016, lo=u - w, hi=u + w)
            over.add("paint", P, strip(P), [[0, r.s[seg[0]]/2], [.14, r.s[seg[0]]/2], [0, r.s[seg[1]]/2], [.14, r.s[seg[1]]/2]],
                     np.hstack([lv.open_tint(P.reshape(-1, 3)) if isinstance(lv, City) else lv.tint(P.reshape(-1, 3)), np.full((4, 1), .9)]))
    # skid marks into the slow corners
    for c in lv.corners:
        if c["radius"] < 45 and a <= c["start"] < b and hard[min(len(i) - 1, int((c["start"] - a)/ROW))]:
            sgn = 1 if c["side"] == "right" else -1
            for n, lane in enumerate((-.42, .30)):
                seg = np.arange(max(0, int((c["start"] - 14 + 9*n)/STEP)), min(r.n - 1, int((c["start"] + 24 + 9*n)/STEP)) + 1)
                P, _ = lv.road_strip(seg, across=1, lift=.014, lo=0, hi=.1)
                hw = r.width[seg]/2
                t = np.linspace(0, 1, len(seg))
                u0 = (lane*hw - sgn*t**2*.9)
                P = np.stack([r.at(r.s[seg], u0 - .95), r.at(r.s[seg], u0 + .95)], 1) + up*.04
                over.add("skid", P, strip(P), np.stack([np.tile([0., 1.], (len(seg), 1)), np.repeat(t[:, None], 2, 1)], -1))
    # leafy shadow over road and verge
    P, U = lv.road_strip(i, across=6, lift=.022, lo=-1.12, hi=1.12)
    Q = P.reshape(-1, 3)
    s = np.zeros(len(Q)) if lv.night else np.clip(lv.shade(Q, leafy=True)*1.5, 0, 1)      # moonlight casts no leafy shadow
    if s.max() > .05:
        T = strip(P)
        T = T[s[T].max(1) > .04]
        keep = np.unique(T)
        new = np.full(len(Q), -1)
        new[keep] = np.arange(len(keep))
        over.add("canopy", Q[keep], new[T], Q[keep][:, [0, 2]]/9, np.hstack([np.ones((len(keep), 3)), s[keep, None]]))
    # corner signs on the outside
    for c in lv.corners:
        if c["radius"] > 62 or c["degrees"] < 35:
            continue
        side, sign = ("left", -1) if c["side"] == "right" else ("right", 1)
        for s in np.arange(c["start"] + 4, c["end"], max(8, min(14, c["radius"]*.3))):
            if not a <= s < b:
                continue
            k = int(s/STEP)
            if lv.room[side][k] < 1.6:
                continue
            e = lv._edge[side][k] + r.right[k]*sign*{"rock": .5, "wall": .5, "bank": .9}.get(lv.kind[side][k], 1.15)
            back = -(r.forward[k]*.80 + r.right[k]*sign*.60)         # faces the cars coming in
            x = np.cross(up, back)
            col = lv.tint(e[None])[0]
            panel(bag, "sign_" + c["side"], e + up*1.35, x*{"rock": .46, "wall": .46}.get(lv.kind[side][k], .62), up*.31, col)
            box(bag, "post", e - back*.07 + up*.52, x*.035, up*.56, back*.035, col)
    for foot, head, out, f in lv.lamps:
        k = int(np.argmin(np.linalg.norm(r.pos - foot, axis=1)))*STEP
        if a <= k < b:
            col = np.maximum(lv.tint(foot[None])[0], .25)
            tall, arm = head[1] - foot[1], np.linalg.norm((head - foot)[[0, 2]])
            box(bag, "post", foot + up*(tall/2 - .05), out*.055, up*(tall/2 + .1), f*.055, col)
            box(bag, "post", (foot + up*(tall + .02) + head + up*.02)/2 + up*.02, out*(arm/2 + .03), up*.035, f*.035, col)
            box(bag, "lamp" if lv.night else "post", head - up*.06, out*.26, up*.06, f*.11, (1, 1, 1))
    for V, U, s, off in far:
        if a <= s < b:
            tone = .74 + .1*math.sin(s*.05 + off)
            C = np.array([[.35]*3, [.35]*3, [tone]*3, [tone]*3])
            if lv.night:
                C = np.sqrt(C*lv.spec["_night"]["moon"])
            bag.add("forest", V, [[0, 1, 2], [0, 2, 3]], U, C, np.repeat([[0, 1.0, 0]], 4, 0))


def gantry(lv, s, bag):
    r, up = lv.route, np.array([0, 1.0, 0])
    k = int(np.clip(s/STEP, 0, r.n - 1))
    c, x, f = r.pos[k], r.right[k], r.forward[k]
    w = r.width[k]/2 + 1.0
    for sgn in (-1, 1):
        box(bag, "post", c + x*sgn*w + up*2.6, x*.14, up*2.8, f*.14, (.8, .8, .8))
    panel(bag, "checker", c + up*5.0, -x*w, up*.42, (.55,)*3 if lv.night else (1, 1, 1), both="checker")


def drive(lv, g):
    """The surface the car stands on, one mesh per surface name and chunk, and a wall on each side that it cannot pass."""
    r, n = lv.route, 0
    for a, b in lv.chunks():
        i = np.arange(int(a/STEP), min(int(round(b/STEP)), r.n - 1) + 1)
        cut = [0] + [k for k in range(1, len(i)) if lv.surface[i[k]] != lv.surface[i[k - 1]]] + [len(i) - 1]
        for c0, c1 in zip(cut, cut[1:]):
            if c1 > c0:
                P, _ = lv.road_strip(i[c0:c1 + 1], across=6)
                T = strip(P)
                g.mesh(f"drive_{lv.surface[i[c0]]}_{int(a):05d}_{c0}", [dict(pos=P.reshape(-1, 3), tri=T, material=0)])
                n += len(T)
        for side, sign in (("left", -1), ("right", 1)):
            pts = np.stack([lv.side_point(side, i, j) for j in range(7)], 1)
            T = strip(pts, sign)
            g.mesh(f"drive_{lv.spec.get('verge_surface', 'Dirt')}_{side}_{int(a):05d}", [dict(pos=pts.reshape(-1, 3), tri=T, material=0)])
            n += len(T)
            off = np.minimum(lv.stop[side][i], lv.room[side][i])
            foot = lv._edge[side][i] + r.right[i]*(sign*off)[:, None]
            W = np.stack([foot - [0, 1.5, 0], foot + [0, 3.0, 0]], 1)
            T = strip(W)
            g.mesh(f"stop_{side}_{int(a):05d}", [dict(pos=W.reshape(-1, 3), tri=np.concatenate([T, T[:, ::-1]]), material=0)])
    for name, k in () if r.loop else (("start", 1), ("end", r.n - 2)):
        h = r.width[k]/2 + 7
        c = r.pos[k]
        P = np.array([c - r.right[k]*h - [0, 2, 0], c + r.right[k]*h - [0, 2, 0], c + r.right[k]*h + [0, 4, 0], c - r.right[k]*h + [0, 4, 0]])
        g.mesh(f"stop_{name}", [dict(pos=P, tri=[[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]], material=0)])
    return n


def write_map(lv, notes, path):
    """Plan view with corner calls, and the height profile under it."""
    r, W = lv.route, 1500
    font, small = ImageFont.load_default(20), ImageFont.load_default(15)
    lo, hi = r.pos.min(0)[[0, 2]] - 45, r.pos.max(0)[[0, 2]] + 45
    k = min(W/(hi[0] - lo[0]), 1100/(hi[1] - lo[1]))
    H = int((hi[1] - lo[1])*k)
    city = isinstance(lv, City)
    im = Image.new("RGB", (W, H + 260), (24, 30, 28))
    ox = (W - (hi[0] - lo[0])*k)/2
    px = lambda p: (ox + (p[..., 0] - lo[0])*k, (p[..., 1] - lo[1])*k)
    xs, ys = np.meshgrid((np.arange(0, W, 4) - ox)/k + lo[0], np.arange(0, H, 4)/k + lo[1])
    P = np.stack([xs, ys], -1)
    h, cov = lv.grid(lv.H, P), lv.grid(lv.cover, P)
    gy, gx = np.gradient(h)
    light = np.clip(.75 - gx*.10 - gy*.16, .35, 1.25)
    base = np.array([118, 132, 88])*(1 - cov[..., None]) + np.array([46, 78, 44])*cov[..., None]
    base = np.where((np.floor(h/10) != np.floor(np.roll(h, 1, 1)/10))[..., None], base*.72, base)
    if city:
        u, v = np.clip(np.searchsorted(lv.fx, xs), 0, len(lv.fx) - 1), np.clip(np.searchsorted(lv.fz, ys), 0, len(lv.fz) - 1)
        tall = np.clip(lv.tops[v, u]/70, 0, 1)[..., None]
        base = np.where(tall > 0, np.array([78, 92, 104])*(1 - tall) + np.array([206, 212, 214])*tall, (52, 56, 56))
    off = (xs < lv.gx[0]) | (xs > lv.gx[-1]) | (ys < lv.gz[0]) | (ys > lv.gz[-1])
    base = np.where(off[..., None], (24, 30, 28), base)
    light = np.where(off | city, 1, light)
    im.paste(Image.fromarray(np.clip(base*light[..., None], 0, 255).astype("u1")).resize((P.shape[1]*4, P.shape[0]*4), Image.BILINEAR), (0, 0))
    d = ImageDraw.Draw(im)
    color = {"Tarmac": (236, 236, 236), "Gravel": (230, 190, 120), "Dirt": (190, 130, 80), "Snow": (200, 225, 250), "Wet": (150, 180, 220), "Tunnel": (240, 150, 60)}
    X, Y = px(r.pos[:, [0, 2]])
    pts = list(zip(X, Y))
    d.line(pts, fill=(20, 20, 20), width=int(r.width.mean()*k) + 6, joint="curve")
    for i in range(r.n - 1):
        d.line(pts[i:i + 2], fill=color.get(lv.surface[i].rstrip("2"), (236, 236, 236)), width=max(3, int(r.width[i]*k)))
    def tag(at, text, f, fill):
        x, y = at
        box_ = d.textbbox((x, y), text, font=f)
        d.rectangle([box_[0] - 4, box_[1] - 3, box_[2] + 4, box_[3] + 3], fill=(18, 20, 22))
        d.text((x, y), text, font=f, fill=fill)
    for n in notes:
        i = int((n["at"] + 8)/STEP)
        s = -1 if n["side"] == "right" else 1
        q = r.pos[i, [0, 2]] + r.right[i, [0, 2]]*s*(r.width[i]/2 + 9)
        x, y = px(q)
        tag((x - 8, y - 8), str(n["grade"]), small, [(255, 90, 80), (255, 140, 80), (255, 200, 90), (220, 220, 120), (170, 220, 140), (150, 210, 200)][n["grade"] - 1])
    tag((pts[0][0] + 14, pts[0][1] - 10), "START", font, (255, 255, 255))
    if not r.loop:
        tag((pts[-1][0] + 14, pts[-1][1] - 10), "FINISH", font, (255, 255, 255))
    y0, y1 = H + 210, H + 60
    hy = r.pos[:, 1]
    fy = lambda v: y0 - (v - hy.min())/max(1, np.ptp(hy))*(y0 - y1)
    fx = lambda s: 60 + s/r.length*(W - 120)
    d.polygon([(fx(0), y0 + 14)] + [(fx(s), fy(v)) for s, v in zip(r.s, hy)] + [(fx(r.length), y0 + 14)], fill=(70, 92, 70))
    for i in range(r.n - 1):
        d.line([(fx(r.s[i]), fy(hy[i])), (fx(r.s[i + 1]), fy(hy[i + 1]))], fill=color.get(lv.surface[i].rstrip("2"), (236, 236, 236)), width=5)
    for s in range(0, int(r.length), 250):
        d.text((fx(s), y0 + 18), f"{s} m", font=small, fill=(200, 205, 200))
    d.text((60, H + 18), f"{lv.spec['title']}   {r.length/1000:.2f} km   {np.ptp(hy):.0f} m climb   {len(notes)} corners   numbers: 1 slowest, 6 fastest", font=font, fill=(240, 240, 240))
    im.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("spec"); ap.add_argument("out"); ap.add_argument("--check", action="store_true"); ap.add_argument("--night", action="store_true")
    o = ap.parse_args()
    m = importlib.util.spec_from_file_location("level_spec", o.spec)
    mod = importlib.util.module_from_spec(m)
    m.loader.exec_module(mod)
    spec = mod.SPEC
    if o.night and spec.get("time", "day") == "day":
        spec.update(time="night", name=spec["name"] + "_night", title=spec["title"] + ", night")
    validate(spec)
    if spec.get("time") == "night":
        spec["_night"] = {**(CITY_NIGHT if spec.get("place") == "city" else NIGHT), **spec.get("night", {})}
        spec["palette"] = {**spec["palette"], **{k: spec["_night"][k] for k in ("sky", "haze", "cloud", "clouds", "fog")}}
    lv = {"city": City, "alpine": Alpine}.get(spec.get("place"), Level)(spec)
    lv.corners = lv.route.corners()
    notes = pace_notes(lv.route)
    spec["_surfaces"] = sorted(set(lv.surface))
    folder = os.path.join(o.out, spec["name"])
    os.makedirs(folder, exist_ok=True)
    write_map(lv, notes, os.path.join(folder, "map.png"))
    found = checks(lv)
    for ok, text in found:
        print("ok  " if ok else "FAIL", text)
    bad = [t for ok, t in found if not ok]
    if o.check or bad:
        sys.exit(bool(bad))
    seed, r = lv.seed*101, lv.route
    g = Glb()
    mats = materials(g, spec, seed)
    far, tris = lv.far_strips(), 0
    chunks = lv.chunks()
    finish = 16.0 if r.loop else r.length - spec.get("run_out", 60)           # a lap ends where it began
    gates = [16.0] + list(spec.get("checkpoints", [])) + ([] if r.loop else [finish])
    made = []
    for n, (a, b) in enumerate(chunks):
        bag, road, over = Bag(), Bag(), Bag()
        build_chunk(lv, a, b, far, bag, road, over)
        for s in gates:
            if a <= s < b:
                gantry(lv, s, bag)
        if isinstance(lv, City):
            town, roof = Bag(), Bag()
            dress(lv, a, b, town, roof, over)
            zebra(lv, a, b, over)
            marks(lv, a, b, over)
            made.append((town, bag, roof))
            tris += town.write(g, f"town_{n:02d}", mats) + roof.write(g, f"roof_{n:02d}", mats)
        if isinstance(lv, Alpine):
            town, roof = Bag(), Bag()
            lv.dress(a, b, bag, town, roof, seed)
            if n == 0:
                lv.cableway(town)
            tris += town.write(g, f"town_{n:02d}", mats) + roof.write(g, f"roof_{n:02d}", mats)
        tris += road.write(g, f"road_{n:02d}", mats) + bag.write(g, f"side_{n:02d}", mats) + over.write(g, f"overlay_{n:02d}", mats)
    if made and not lv.night:
        tri = shadow.casters([q for x in made for q in x])
        for n, (a, b) in enumerate(chunks):
            tris += shadow.overlay(lv, g, tri, n, a, b, spec["palette"].get("shadow", .72))
    ground = "lot" if isinstance(lv, City) else "grass"
    for n, (P, hole) in enumerate(lv.terrain_tiles()):
        T = grid_tris(*P.shape[:2])[:, ::-1]
        T = T[~hole.ravel()[T].any(1)]
        if not len(T):
            continue
        Q = P.reshape(-1, 3)
        N = normals(Q, T)
        if N[:, 1].mean() < 0:
            T, N = T[:, ::-1], -N
        col, parts = lv.tint(Q), [(ground, T, Q[:, [0, 2]])]
        if isinstance(lv, Alpine):
            col, parts = lv.meadow(Q, col), lv.ground_parts(Q, T, N)
        g.mesh(f"land_{n:02d}", [dict(pos=Q, tri=t, uv=U/lv.tile[name], col=col, nrm=N, material=mats[name]) for name, t, U in parts if len(t)])
        tris += len(T)
    if isinstance(lv, Alpine):
        tris += lv.mountains(g, seed + 200)
    solid = drive(lv, g)
    g.save(os.path.join(folder, "level.glb"))
    pg = Glb()
    pm = plant_materials(pg, spec, seed + 40)
    protos = prototypes(spec["mix"], seed + 41)
    if isinstance(lv, City):
        protos["car"] = car(Plant())
        del protos["bush"], protos["tuft"]
    for name, p in protos.items():
        pg.mesh(name, p.prims(pm))
    pg.save(os.path.join(folder, "plants.glb"))
    tx.sky(spec["palette"], seed + 60, lv.sun, night=lv.night, w=4096, city=isinstance(lv, City), ridges=not isinstance(lv, Alpine)).save(os.path.join(folder, "sky.jpg"), quality=92)
    # planting, grouped by the chunk it stands next to
    pos = np.array([i[1:4] for i in lv.items])
    names = np.array([i[0] for i in lv.items])
    turn = np.array([i[4:6] for i in lv.items])
    if lv.night:
        light = np.sqrt(lv.glow(pos + [0, 1.5, 0]))
    else:
        s = 1 - lv.shade(pos + [0, 1.5, 0])*(.27 if isinstance(lv, City) else .58)
        light = np.column_stack([s**2, s**2, s**1.7])
    light = light*np.array([i[6] if len(i) > 6 else (1, 1, 1) for i in lv.items])           # parked cars bring their own colour
    near_i = nearest(pos[:, [0, 2]], r.pos[:, [0, 2]])[1]
    which = np.minimum((near_i*STEP/CHUNK).astype(int), len(chunks) - 1)
    planting = []
    for n in range(len(chunks)):
        for name in sorted(protos):
            k = np.flatnonzero((which == n) & (names == name))
            if len(k):
                rows = np.round(np.column_stack([pos[k], turn[k], light[k]]), 3)
                planting.append(dict(chunk=n, plant=name, at=rows.ravel().tolist()))
                tris += len(k)*protos[name].tris
    leaf = sum(len(x["at"])//8*protos[x["plant"]].tris for x in planting)
    props = []
    for q in spec.get("props", []):                 # scene, at, offset (metres right of the centre), turn (degrees), scale
        p = r.at(float(q["at"]), float(q["offset"]))
        k = int(q["at"]/STEP)
        if abs(q["offset"]) > r.width[k]/2 + 2:
            p[1] = lv.ground(p[[0, 2]])[0]
        props.append(dict(scene=q["scene"], pos=[round(float(x), 3) for x in p], yaw=round(float(-r.heading[k] + math.radians(q.get("turn", 0))), 4), scale=q.get("scale", 1)))
    pal = spec["palette"]
    data = dict(
        name=spec["name"], title=spec["title"], length=round(r.length, 1), sun=[round(float(x), 4) for x in lv.sun], fog=pal["fog"], ambient=pal.get("ambient", .36 if isinstance(lv, City) else .55), sunlight=0.0 if lv.night else pal.get("sunlight", 1.55 if isinstance(lv, City) else 1.15),
        night=lv.night, lamps=np.round(lv.heads, 3).ravel().tolist() if lv.night else [], lamp_reach=getattr(lv, "lamp_reach", 7.0)*2.3,
        tunnel_lamps=np.round(getattr(lv, "tube_heads", np.zeros((0, 3))), 3).ravel().tolist(), lamp_color=(spec["_night"]["lamp"] if lv.night else []),
        haze=pal["haze"], checkpoints=[float(x) for x in spec.get("checkpoints", [])], finish=finish, start=12.0, loop=r.loop,
        route=np.round(np.column_stack([r.pos, r.heading, r.width])[::2], 3).ravel().tolist(), route_step=STEP*2,
        pace_notes=notes, planting=planting, props=props,
        surfaces=[[float(r.s[0]), lv.surface[0]]] + [[float(r.s[k]), lv.surface[k]] for k in np.flatnonzero(lv.surface[1:] != lv.surface[:-1]) + 1])
    with open(os.path.join(folder, "level.json"), "w") as f:
        json.dump(data, f, separators=(",", ":"))
    km = r.length/1000
    print(f"{spec['title']}: {km:.2f} km, {tris:,} triangles ({tris/km:,.0f} per km, {leaf/tris*100:.0f}% plants), {len(lv.items):,} plants, "
          f"{solid:,} driving triangles, {len(chunks)} chunks, {len(lv.lamps)} lamps" + (f", {len(lv.houses)} buildings" if isinstance(lv, City) else ""))
    for f in sorted(os.listdir(folder)):
        print(f"  {f} {os.path.getsize(os.path.join(folder, f))/1e6:.1f} MB")


if __name__ == "__main__":
    main()
