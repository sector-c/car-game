"""python3 build.py levels/NAME.py OUTDIR [--check] [--night] [--region NAME] [--notes]

Writes OUTDIR/NAME/ with level.glb, plants.glb, sky.jpg, level.json and map.png. --check stops after the checks and
the map, which takes a few seconds. --night builds the same level after dark, as NAME_night, and
--region builds a level with a region as if it stood in another one, as NAME_REGION.
--notes only brings the co-driver calls of a level that is already in OUTDIR up to date. Exits 1 if a check fails.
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
import gate
import countries
import overhead
import shadow
import bridges
import spurs
import widths
from city import marks
from alpine import SIDES as ALPINE_SIDES
from alpine import Alpine
from alpine import materials as alpine_materials
import regions
from valley import SIDES as VALLEY_SIDES
from valley import STYLES, Valley
from valley import materials as valley_materials
from canyon import Canyon
from canyon import materials as canyon_materials
import highway
from photos import load
from mesh import Bag, box, panel, strip
from pacenotes import ADDED, pace_notes, short
from route import STEP, Lap, outside, surface_height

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
    sides = CITY_SIDES if city else (VALLEY_SIDES if "region" in spec else ALPINE_SIDES) if spec.get("place") == "alpine" else SIDES
    if spec.get("place", "country") not in ("country", "city", "alpine"):
        wrong.append(f"place: {spec['place']!r} should be country, city or alpine")
    if spec.get("place") == "alpine":
        need = ("treeline", "snowline") if "canyon" in spec else ("rim", "peaks", "treeline", "snowline")
        wrong += [f"{key}: an alpine level needs it" for key in need if key not in spec]
    if "region" in spec and (spec["region"] not in regions.REGIONS or spec.get("place") != "alpine"):
        wrong.append(f"region: {spec['region']!r} should be {', '.join(regions.REGIONS)}, in an alpine level")
    if "canyon" in spec and ("region" not in spec or not {"bearing", "at", "width", "depth"} <= set(spec["canyon"])):
        wrong.append("canyon: it needs a level with a region, and bearing, at, width and depth")
    for c in spec.get("cliffs", []):
        if "region" not in spec or not {"bearing", "far", "width", "height"} <= set(c) or c.get("style", "granite") not in STYLES:
            wrong.append(f"cliffs: {c} needs a level with a region, bearing, far, width and height, and a style out of {', '.join(STYLES)}")
    if spec.get("country", "japan") not in countries.COUNTRIES:
        wrong.append(f"country: {spec['country']!r} is not one of {', '.join(countries.COUNTRIES)}")
        spec = {**spec, "country": "japan"}
    if spec.get("district", "loose") not in countries.DISTRICTS:
        wrong.append(f"district: {spec['district']!r} is not one of {', '.join(countries.DISTRICTS)}")
    if spec.get("district") == "grid" and not countries.of(spec).lots:
        wrong.append("district: this country has no measured blocks yet, so the grid works only with country=\"us\"")
    wrong += [f"{key}: only city levels have it" for key in ("country", "district", "two_way", "street_names") if key in spec and not city]
    if city and "styles" in spec.get("buildings", {}):
        asked = spec["buildings"]["styles"]
        asked = asked if isinstance(asked[0], str) else [n for _, v in asked for n in v]
        wrong += [f"buildings styles: there is no front called {n!r}" for n in sorted(set(asked) - set(ct.GRID))]
    if spec.get("loop") and city:
        wrong.append("loop: city levels cannot be circuits yet")
    wrong += [f"notes: {kind!r} is not one of {', '.join(ADDED)}" for q in [spec, *spec.get("layouts", [])] for _, kind in q.get("notes", []) if kind not in ADDED]
    for b in spec.get("branches", []):
        for key, known in (("surface", SURFACES), ("left", sides), ("right", sides)):
            wrong += [f"{b['name']} {key}: {n!r} is not one of {', '.join(known)}" for n in sorted(names(b.get(key, known[0] if key == "surface" else "verge")) - set(known))]
        wrong += [f"palette road: no colour for {n!r}, which {b['name']} needs" for n in sorted({n.rstrip("2") for n in names(b.get("surface", "Dirt"))} - set(spec["palette"]["road"]))]
        if not b["name"].isalnum() or b["name"] == "main":
            wrong.append(f"branch {b['name']!r}: a name of letters and digits, other than main")
    for q in spec.get("overheads", []):
        if q.get("kind") not in overhead.KINDS or "at" not in q:
            wrong.append(f"overheads: {q} needs at, and a kind out of {', '.join(overhead.KINDS)}")
    wrong += [f"{key}: only city levels have it" for key in ("overheads", "setback", "lanes", "grip", "tree_gap") if key in spec and not city]
    for q in spec.get("bridges", []):
        if city or "at" not in q:
            wrong.append(f"bridges: {q} needs at, in a country or alpine level")
    if spec.get("branches") and city:
        wrong.append("branches: city levels cannot have them yet")
    for n, q in enumerate(spec.get("spurs", [])):
        tag = f"spur {q.get('name', n)}"
        if q.get("kind") not in spurs.KINDS:
            wrong.append(f"{tag} kind: {q.get('kind')!r} is not one of {', '.join(spurs.KINDS)}")
            continue
        if q["kind"] == "highway" and "region" not in spec:
            wrong.append(f"{tag} kind: highway needs a level with a region")
        if q["kind"] == "highway" and "angle" in q:
            wrong.append(f"{tag} angle: a highway runs on from the road at `at`, so the race's own bend sets its angle")
        if (q["kind"] in spurs.CITY) != city:
            wrong.append(f"{tag} kind: {q['kind']} is for {'city' if q['kind'] in spurs.CITY else 'country and alpine'} levels")
        base = {**spurs.KINDS[q["kind"]], **q}
        if base["barrier"] not in spurs.BARRIERS:
            wrong.append(f"{tag} barrier: {base['barrier']!r} is not one of {', '.join(spurs.BARRIERS)}")
        if base.get("side", "right") not in ("left", "right", "both"):
            wrong.append(f"{tag} side: {base['side']!r} should be left, right or both")
        if base["surface"] not in SURFACES:
            wrong.append(f"{tag} surface: {base['surface']!r} is not one of {', '.join(SURFACES)}")
        elif base["surface"].rstrip("2") not in spec["palette"]["road"]:
            wrong.append(f"palette road: no colour for {base['surface']!r}, which {tag} needs")
        if base["sides"] not in (("street", "deck") if city else ("verge",)):
            wrong.append(f"{tag} sides: {base['sides']!r} should be {'street or deck' if city else 'verge'}")
        if not 5 <= base["angle"] <= 175:
            wrong.append(f"{tag} angle: {base['angle']} should be 5 to 175 degrees")
        if "at" not in q:
            wrong.append(f"{tag}: needs at, the distance along the road")
    if spec.get("layouts") and not spec.get("loop"):
        wrong.append("layouts: only circuits can have them yet")
    wrong += [f"layout {q['name']!r}: a name of letters and digits, other than full" for q in spec.get("layouts", []) if not q["name"].isalnum() or q["name"] == "full"]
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
    spare = 1/np.maximum(np.abs(r.curv), 1e-9) - r.width/2 - 6
    at = int(spare.argmin())
    say(spare[at] > 0, f"tightest corner {1/k:.0f} m radius. At {at*STEP} m the road is {r.width[at]:.1f} m wide, and its inside edge needs {r.width[at]/2 + 6:.0f} or more, has {spare[at] + r.width[at]/2 + 6:.0f}")
    say(np.abs(r.grade).max() < .17, f"steepest stretch {np.abs(r.grade).max()*100:.0f}%, limit 17")
    widest = 18 if isinstance(lv, City) else 14
    say(6 <= r.width.min() and r.width.max() <= widest, f"road {r.width.min():.1f} to {r.width.max():.1f} m wide, range 6 to {widest}")
    out += widths.checks(lv)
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
    low, far = (8, 500) if city and lv.closed else (15, 500) if city or lv.spec.get("fast") else (30, 320)              # city roads run straighter
    say(low/100 <= share <= .85, f"{len(cs)} corners on {share*100:.0f}% of the road, range {low} to 85")
    straight = max([b["start"] - a["end"] for a, b in zip(cs, cs[1:])] + ([cs[0]["start"] + r.length - cs[-1]["end"]] if r.loop else []) + [0])
    say(straight <= far, f"longest straight between corners {straight:.0f} m, limit {far}")
    late = [f"{k} at {v[0]}" for k in ("surface", "left", "right", "width") if isinstance(lv.spec[k], list) for v in lv.spec[k] if v[0] >= r.length]
    late += [f"checkpoint at {v}" for v in lv.spec.get("checkpoints", []) if v > r.length - spec_run_out(lv)]
    say(not late, f"every zone starts before the end at {r.length:.0f} m" + (f", except {', '.join(late)}" if late else ""))
    if len(lv.tree_xy):
        d, i = nearest(lv.tree_xy, lv.all.pos[:, [0, 2]])
        w = lv.all.width[i]/2
        say((d - w).min() > 2.5, f"closest tree trunk is {(d - w).min():.1f} m from the road, 2.5 needed")
    if isinstance(lv, Valley) and lv.spec.get("cliffs"):
        seen = lv.sight()
        say(seen >= .12, f"the first cliff stands ahead on {seen*100:.0f}% of the road, 12 or more needed, 30 to 40 is good")
    if len(lv.roads) > 1:
        out += branch_checks(lv)
    if city:
        out += city_checks(lv)
    out += spurs.checks(lv)
    step = np.abs(np.diff(r.grade))/STEP
    say(step.max() < .02, f"sharpest crest or dip bends {step.max()*100:.2f}% per metre, limit 2")
    return out


def branch_checks(lv):
    """What roads that part and meet must respect, on their own and in every layout."""
    out = []
    for v in lv.roads[1:]:
        r = v.route
        k, steep = np.abs(r.curv).max(), np.abs(r.grade).max()
        step = (np.abs(np.diff(r.grade))/STEP).max()
        lip = 0.0
        for side in ("left", "right"):                    # where this road's edge runs over another road, they should be level
            for name, other in lv.routes.items():
                if name == v.name:
                    break
                e = v._edge[side]
                on = outside(e[:, [0, 2]], other) < 0
                lip = max(lip, np.abs(surface_height(e[on][:, [0, 2]], other) - e[on, 1]).max(initial=0))
        out.append((lip < .15, f"{v.name}: lies within {lip*100:.0f} cm of the roads it meets, limit 15"))
        out.append((1/k > r.width.min()*.5 + 6 and steep < .17 and step < .04,
                    f"{v.name}: {r.length:.0f} m from {r.start[0]} at {r.start[1]:.0f} to {r.end[0]} at {r.end[1]:.0f}, tightest corner {1/k:.0f} m, "
                    f"{r.width.min()*.5 + 6:.0f} needed, steepest {steep*100:.0f}%, limit 17, crests {step*100:.1f}% per metre, limit 4"))
    bad = leaks(lv, lv.laps)
    out.append((not bad, "walls and barriers keep the car on every layout" + ("" if not bad else ", except " + "; ".join(bad))))
    return out


def city_checks(lv):
    """What a road through a city must respect: streets at ground level, tunnels deep enough, walls where the road is raised."""
    r, out = lv.route, []
    y = r.pos[:, 1]
    def say(bad, text):
        where = ", ".join(f"{k*STEP:.0f} m" for k in np.flatnonzero(bad)[:1])
        out.append((not bad.any(), text + (f", wrong from {where}" if bad.any() else "")))
    street, cutting = (sum((lv.kind[k] == name).astype(int) for k in ("left", "right")) > 0 for name in ("street", "cutting"))
    street = street | (lv.kind["left"] == "event") | (lv.kind["right"] == "event")
    say(street & (abs(y) > .45), f"{street.sum()*STEP:.0f} m of street lies at ground level, within 0.45 m")
    say(cutting & (y > .6), f"{cutting.sum()*STEP:.0f} m of cutting lies below ground level")
    say(lv.under & (y > -6.2), f"{lv.under.sum()*STEP:.0f} m of tunnel is at least 6.2 m deep")
    say((y < -.6) & ~cutting & ~lv.under, "every stretch below ground has cutting or tunnel sides")
    say(lv.kind[lv.country.keeps] == "twin", f"traffic keeps {lv.country.keeps}, so a second carriageway lies on the {lv.country.far_side}")
    for o in lv.over:
        out.append(o.check(lv))
    return out


# ---------------------------------------------------------------- materials
def materials(g, spec, seed):
    """Opaque ground, masked leaves, and three see-through overlays that lie on the road."""
    p, m, tex = spec["palette"], {}, {}
    for name in sorted({s.rstrip("2") for s in spec["_surfaces"]}):
        hard = name in tx.HARD
        tex[name] = tx.asphalt(seed, {k.rstrip("2"): v for k, v in p["road"].items()}[name]) if hard else (tx.track if spec.get("place") == "alpine" else tx.road)(name, seed, p)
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
    if "region" in spec:
        valley_materials(g, spec, seed, m)
    if "canyon" in spec:
        m["strata"] = canyon_materials(g, spec, seed, m)
    m["paint"] = g.material("overlay_paint", tx.paint(seed + 6), alpha="BLEND")
    if city or spec.get("yellow_line"):
        m["paint_yellow"] = g.material("overlay_paint_yellow", tx.paint(seed + 6, ct.YELLOW), alpha="BLEND")
    m["wear"] = g.material("overlay_wear", tx.wear(seed + 11), alpha="BLEND")
    m["skid"] = g.material("overlay_skid", tx.skid(seed + 7), alpha="BLEND")
    m["canopy"] = g.material("overlay_canopy", tx.canopy_shadow(seed + 8, p.get("shadow", .72)), alpha="BLEND")
    m["rail"] = g.material("rail", tx.rail(p), rough=.55, double=True)
    m["post"] = g.material("post", tx.concrete(seed + 9, p))
    m["sign_left"] = g.material("sign_left", tx.chevron(False, yellow=spec.get("yellow_line", False)), rough=.6)
    m["sign_right"] = g.material("sign_right", tx.chevron(True, yellow=spec.get("yellow_line", False)), rough=.6)
    m["lamp"] = g.material("glow_lamp", color=(1, .86, .62, 1))
    gate.materials(g, m, spec.get("time") == "night", ct.washed)
    m["stripes"] = g.material("stripes", tx.stripes(), rough=.6)
    bridges.materials(g, spec, m)
    if spec.get("spurs"):
        m["no_entry"] = g.material("sign_no_entry", tx.no_entry(), rough=.6)
        m["glow_warn"] = g.material("glow_warn", color=(1, .55, .12, 1), emissive=(1, .5, .1))
        m["field"] = g.material("field", color=(.35, .9, 1, .35), alpha="BLEND", emissive=(.2, .7, 1), double=True)
        if "shoulder" not in m:
            m["shoulder"] = m["pave"]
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
        if k == "pine":
            im["pine_needles"], im["pine_card"] = tx.needles(seed + 13, *l[k], p["bark"]), tx.pine(seed + 14, *l[k], p["bark"])
        elif k == "conifer":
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


def american_lines(lv, seg, half, lines):
    """Lines of four metres of road as (across, half width, yellow): a double yellow one between the two directions, or a yellow
    left edge where all lanes run one way. Lanes are parted by broken white lines, which run solid up to a crossing."""
    both, many, s = lv.two_way[seg].all(), min(lv.lanes[seg]), lv.route.s[seg[0]]
    out = [(u, w, not both and u < 0) for u, w in lines if abs(u) > 1 - .5/half]
    if any(abs(s + ROW/2 - at) < wide + 6.5 for at, wide in lv.junctions):      # nothing but crosswalks where streets cross
        return []
    near = any(0 < at - wide - 7 - s < 22 for at, wide in lv.junctions)
    for q in range(1, many):
        if both and q == many//2:
            out += [(.13/half, .055, True), (-.13/half, .055, True)]
        elif near or int(round(s/ROW)) % 3 == 0:
            out.append((2*q/many - 1, .06, False))
    return out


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
            over.add("wear", P + up*.008, strip(P), U*[1, lv.along/32], road_tint(lv, Q))
            U = road_uv(lv, seg)
        road.add("road_" + name, Q, strip(P), U, road_tint(lv, Q))
    # the next surface fades in over the last 10 m of this one
    country_road = isinstance(lv, Valley)
    if country_road:
        for s in lv.turnoffs:
            if a <= s*STEP < b:
                highway.changeover(lv, s, over)
        loose = next((n for n in sorted(set(lv.surface)) if not highway.hard(n)), None)
        if loose:
            highway.dust(lv, a, b, over, "blend_" + loose.rstrip("2"))
        highway.markings(lv, a, b, over)
    for s in [] if country_road else np.flatnonzero(lv.surface[1:] != lv.surface[:-1]) + 1:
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
        pts = lv.roadside(side, i, 8)
        mats = np.array([(lv.sides[k]["mats"] + ["grass"])[:7] for k in lv.kind[side][i]])
        if isinstance(lv, Alpine):                          # a loose road carries its own ragged edge in its picture
            loose = np.array([lv.surface[k].rstrip("2") not in tx.HARD for k in i])[:, None]
            mats = np.where(mats == "gutter", "shoulder", mats)
            mats = np.where(loose & (mats == "shoulder"), "grass", mats)
        shown = ~(lv.cut[side][i[:-1]] & lv.cut[side][i[1:]])
        across = np.concatenate([np.zeros((len(i), 1)), np.cumsum(np.linalg.norm(np.diff(pts, axis=1), axis=2), 1)], 1)
        T = strip(pts, sign)
        N = normals(pts.reshape(-1, 3), T).reshape(pts.shape)
        tint = lv.tint(pts.reshape(-1, 3)).reshape(pts.shape)
        for j in range(7):
            for name in sorted(set(mats[:-1, j])):
                on = (mats[:-1, j] == name) & shown
                if not on.any():
                    continue
                P = pts[:, j:j + 2]
                k = np.flatnonzero(on)
                t = np.concatenate([np.stack([k*2, k*2 + 1, k*2 + 2], 1), np.stack([k*2 + 1, k*2 + 3, k*2 + 2], 1)])
                t = t if sign > 0 else t[:, ::-1]
                flat, size = name in ("grass", "shoulder", "pave", "sand") and not lv.fine[i].any(), lv.tile[name]      # steep between two roads
                U = P[..., [0, 2]]/size if flat and j not in (0, 1) else np.stack([np.repeat(r.s[i][:, None], 2, 1)/size, -across[:, j:j + 2]/size], -1)
                c = tint[:, j:j + 2].copy()
                if name == "gutter" and j < 2:
                    c *= .8
                keep = np.unique(t)
                new = np.full(len(i)*2, -1)
                new[keep] = np.arange(len(keep))
                bag.add(name, P.reshape(-1, 3)[keep], new[t], U.reshape(-1, 2)[keep], c.reshape(-1, 3)[keep], N[:, j:j + 2].reshape(-1, 3)[keep])
        # guardrail
        on = (lv.kind[side][i] == "rail") & ~lv.cut[side][i]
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
            if lv.kind[side][i[k]] in ("verge", "bank") and lv.room[side][i[k]] > 2 and not lv.cut[side][i[k]]:
                e = lv._edge[side][i[k]] + r.right[i[k]]*sign*.55
                box(bag, "post", e + up*.42, r.right[i[k]]*.05, up*.44, r.forward[i[k]]*.05, lv.tint(e[None])[0]*1.1)
    if lv.name != "main" and a == 0:
        lv.gores(bag)
    # painted lines, on tarmac only
    half = r.width[i]/2
    hard = np.array([lv.surface[k].startswith(("Tarmac", "Wet", "Tunnel")) for k in i])
    for k in [] if country_road else np.flatnonzero(hard[:-1] & hard[1:]):
        seg = i[k:k + 2]
        lines = [(u, .07) for u, side in ((-1 + .30/half[k], "left"), (1 - .30/half[k], "right")) if not (lv.mouth[side][seg[0]] and lv.mouth[side][seg[1]])]
        bend = abs(r.curv[seg[0]]) > 1/70
        if bend or (int(round(r.s[seg[0]]/ROW)) % 3 == 0):
            many = min(lv.lanes[seg]) if isinstance(lv, City) else 2
            lines += [(2*q/many - 1, .07) for q in range(1, many)]
        for side, u in (("left", -1), ("right", 1)):            # short thick marks across the mouth of a ramp
            if lv.mouth[side][seg].all() and k % 2 and any(sp.side == side and sp.kind.endswith("ramp") and abs(sp.at - r.s[seg[0]]) < 60 for sp in lv.spurs):
                lines.append((u*(1 - .30/half[k]), .15))
        yellow = spec.get("yellow_line") or isinstance(lv, City) and lv.two_way[seg].all() and bend       # no overtaking across this line
        if isinstance(lv, City) and lv.country.yellow == "always":             # yellow parts the two directions, white the lanes of one
            lines = american_lines(lv, seg, half[k], lines)
        for u, w, *tone in lines:
            w = w/half[k]
            P, _ = lv.road_strip(seg, across=1, lift=.016, lo=u - w, hi=u + w)
            over.add("paint_yellow" if tone and tone[0] or not tone and yellow and u == 0 else "paint", P, strip(P), [[0, r.s[seg[0]]/2], [.14, r.s[seg[0]]/2], [0, r.s[seg[1]]/2], [.14, r.s[seg[1]]/2]],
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
    s = np.zeros(len(Q)) if lv.night or isinstance(lv, Valley) else np.clip(lv.shade(Q, leafy=True)*1.5, 0, 1)      # moonlight casts no leafy shadow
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
            if lv.room[side][k] < 1.6 or lv.cut[side][k]:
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


def drive(lv, g):
    """The surface the car stands on, one mesh per surface name and chunk, and a wall on each side that it cannot pass."""
    r, n, tag = lv.route, 0, "" if lv.name == "main" else "_" + lv.name
    for a, b in lv.chunks():
        i = np.arange(int(a/STEP), min(int(round(b/STEP)), r.n - 1) + 1)
        cut = [0] + [k for k in range(1, len(i)) if lv.surface[i[k]] != lv.surface[i[k - 1]]] + [len(i) - 1]
        for c0, c1 in zip(cut, cut[1:]):
            if c1 > c0:
                P, _ = lv.road_strip(i[c0:c1 + 1], across=6)
                T = strip(P)
                g.mesh(f"drive_{lv.surface[i[c0]]}_{int(a):05d}_{c0}{tag}", [dict(pos=P.reshape(-1, 3), tri=T, material=0)])
                n += len(T)
        for side, sign in (("left", -1), ("right", 1)):
            pts = lv.roadside(side, i, 7)
            W = wall(lv, side, i)
            for c0, c1 in runs(~(lv.cut[side][i[:-1]] & lv.cut[side][i[1:]])):
                part = "" if c0 == 0 else f"_{c0}"
                T = strip(pts[c0:c1 + 1], sign)
                g.mesh(f"drive_{lv.spec.get('verge_surface', 'Dirt')}_{side}_{int(a):05d}{part}{tag}", [dict(pos=pts[c0:c1 + 1].reshape(-1, 3), tri=T, material=0)])
                n += len(T)
            for c0, c1 in runs(~lv.cut[side][i][:-1] & ~lv.cut[side][i][1:]):
                part = "" if c0 == 0 else f"_{c0}"
                T = strip(W[c0:c1 + 1])
                g.mesh(f"stop_{side}_{int(a):05d}{part}{tag}", [dict(pos=W[c0:c1 + 1].reshape(-1, 3), tri=np.concatenate([T, T[:, ::-1]]), material=0)])
    wedge = []
    if tag:
        lv.gores(wedge)
    elif len(lv.roads) > 1:
        for k, (P, T, feet, _) in enumerate(lv.seams()):
            if P is not None:
                wedge.append((P.reshape(-1, 3), T))
            W = np.stack([feet - [0, 1.5, 0], feet + [0, 3.0, 0]], 1)
            g.mesh(f"stop_seam_{k}", [dict(pos=W.reshape(-1, 3), tri=np.concatenate([strip(W), strip(W)[:, ::-1]]), material=0)])
    for k, (P, T) in enumerate(wedge):
        g.mesh(f"drive_{lv.spec.get('verge_surface', 'Dirt')}_gore_{k}{tag}", [dict(pos=P, tri=T, material=0)])
        n += len(T)
    for name, k in () if r.loop or tag else (("start", 1), ("end", r.n - 2)):
        h = r.width[k]/2 + 7
        c = r.pos[k]
        P = np.array([c - r.right[k]*h - [0, 2, 0], c + r.right[k]*h - [0, 2, 0], c + r.right[k]*h + [0, 4, 0], c - r.right[k]*h + [0, 4, 0]])
        g.mesh(f"stop_{name}", [dict(pos=P, tri=[[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]], material=0)])
    for k, (names, P) in enumerate(lv.closings if not tag else []):
        W = np.stack([P - [0, 1.5, 0], P + [0, 3.0, 0]], 1)
        T = strip(W)
        g.mesh(f"only_{'+'.join(names)}_stop_closed_{k}", [dict(pos=W.reshape(-1, 3), tri=np.concatenate([T, T[:, ::-1]]), material=0)])
    return n


def wall(lv, side, i):
    """Foot and top of the wall that stops the car on one side."""
    sign = -1 if side == "left" else 1
    off = np.minimum(lv.stop[side][i], lv.room[side][i])
    foot = lv._edge[side][i] + lv.route.right[i]*(sign*off)[:, None]
    return np.stack([foot - [0, 1.5, 0], foot + [0, 3.0, 0]], 1)


def runs(on):
    """First and last row of every stretch in which the cells between rows are on."""
    edge = np.flatnonzero(np.diff(np.r_[0, np.asarray(on, int), 0]))
    return list(zip(edge[::2], edge[1::2]))


# ---------------------------------------------------------------- layouts
def closings(lv, laps):
    """Barriers across the roads that a lap leaves out, where they meet the ones it takes: who needs each, where it stands and where the lap goes."""
    found = {}
    for lap in [None, *laps]:
        used = {k: np.zeros(r.n, bool) for k, r in lv.routes.items()}
        for name, i in [("main", np.arange(lv.route.n))] if lap is None else lap.parts:
            used[name][i] = True
        on = np.concatenate([lv.routes[k].pos[u][:, [0, 2]] for k, u in used.items()])
        for name, r in lv.routes.items():
            clear = np.ones(r.n, bool)                                 # the whole width is off the roads in use
            for k, u in used.items():
                if u.any():
                    d = nearest(r.pos[:, [0, 2]], lv.routes[k].pos[u][:, [0, 2]])[0]
                    clear &= d > r.width/2 + lv.routes[k].width[u].max()/2 + 1.2
            for a, b in runs(~used[name]):
                b = min(b, r.n) - 1
                for end, way in ((a, 1), (b, -1)):
                    if nearest(r.pos[[end]][:, [0, 2]], on)[0][0] > 7:
                        continue                                       # leads to a road that is closed already
                    k = end
                    while a <= k <= b and not clear[k]:
                        k += way
                    if a <= k <= b:
                        route = lap or lv.route                        # a car that comes straight at it gets an arrow
                        j = int(nearest(r.pos[[k]][:, [0, 2]], route.pos[:, [0, 2]])[1][0])
                        ahead = route.pos[(j + 14) % (route.n - 1)] - r.pos[k]
                        arrow = int(np.sign(ahead @ r.right[k]*way)) if route.forward[j] @ r.forward[k]*way > .3 else 0
                        found.setdefault((name, int(round(k/2))*2, way, arrow), []).append("full" if lap is None else lap.name)
    return [(names, *where) for where, names in sorted(found.items())]


def layout(lv, q):
    """A layout's road, its gates, and the distances at which it passes the gates it shares with the full lap."""
    out = Lap(q, lv.routes)
    out.title, out.gates, out.checkpoints = q.get("title", q["name"]), [], []
    def passed(name, s):
        r = lv.routes[name]
        used = np.concatenate([i for n, i in out.parts if n == name] or [np.zeros(0, int)])
        if not len(used) or np.abs(used*STEP - s).min() > STEP:
            return None
        return float(nearest(r.at(s)[None, [0, 2]], out.pos[:, [0, 2]])[1][0]*STEP)
    shared = [16.0, *lv.spec.get("checkpoints", [])]
    out.line = go = q.get("start", 0) + 16.0
    if min(abs(go - s) for s in shared) > 3:
        out.gates.append(("main", go))
    for name, s in [("main", s) for s in shared] + list(q.get("gates", [])):
        at = passed(name, s)
        if at is not None and 40 < at < out.length - 40:
            out.checkpoints.append(round(at, 1))
            if name != "main" or s not in shared:
                out.gates.append((name, float(s)))
    out.checkpoints.sort()
    views = {v.name: v for v in lv.roads}
    ground = np.concatenate([views[n].surface[i] for n, i in out.parts])
    near = nearest(out.pos[:, [0, 2]], np.concatenate([views[n].route.pos[i][:, [0, 2]] for n, i in out.parts]))[1]
    out.surface = ground[near]
    # the two sides swap on a part that is driven against its direction
    against = np.concatenate([np.full(len(i), len(i) > 1 and i[1] < i[0]) for _, i in out.parts])
    left, right = (np.concatenate([views[n].stop[side][i] for n, i in out.parts]) for side in ("left", "right"))
    out.stop = dict(left=np.where(against, right, left)[near], right=np.where(against, left, right)[near])
    out.notes = q.get("notes", [])
    return out


def barrier(lv, g, mats, names, road, k, way, arrow, n):
    """Red and white boards across a closed road, with an arrow for the way round it. Returns the line that it closes."""
    r, up, bag = lv.routes[road], np.array([0, 1.0, 0]), Bag()
    k = min(k, r.n - 1)
    p, x, f, half = r.pos[k], r.right[k], r.forward[k]*way, r.width[k]/2 + .3
    count = int(2*half/2.1)
    at = lambda o: p + x*o - up*(o*r.camber[k])
    col = lv.tint((p + up)[None])[0]
    for o in (np.arange(count) + .5)/count*2*half - half:
        w = half/count*.94
        box(bag, "kerb", at(o) + up*.80, x*w, up*.17, f*.04, col)
        box(bag, "kerb", at(o) + up*.36, x*w, up*.12, f*.04, col)
        for s in (-.8, .8):
            box(bag, "post", at(o + w*s) + up*.45 + f*.07, x*.05, up*.55, f*.05, col*.8)
            box(bag, "post", at(o + w*s) + up*.06 + f*.07, x*.06, up*.07, f*.42, col*.6)
    if arrow:
        for o in (-half*.45, half*.45):
            panel(bag, "sign_right" if arrow > 0 else "sign_left", at(o) + up*1.42 - f*.02, x*way*.80, up*.40, col)
    if g:
        bag.write(g, f"only_{'+'.join(names)}_side_closed_{n}", mats)
    view = next(v for v in lv.roads if v.name == road)
    ends = [wall(view, side, np.array([k]))[0].mean(0) for side in ("left", "right")]       # closes the verges as well
    return np.array([ends[0] - x*.3, p, ends[1] + x*.3])


def flood(wet, shut):
    """Spreads the wet cells of a grid along rows and columns until they fill every space they can reach."""
    rooms = [(np.cumsum(s.ravel() | (np.arange(s.size) % s.shape[1] == 0)).reshape(s.shape), s) for s in (shut, shut.T)]
    while True:
        before = wet.sum()
        for n, (k, s) in enumerate(rooms):
            full = np.zeros(k.max() + 1, bool)
            w = wet.T if n else wet
            full[k[w]] = True
            w = full[k] & ~s
            wet = w.T if n else w
        if wet.sum() == before:
            return wet


def leaks(lv, laps):
    """Floods the road around every place where roads meet, in every layout, and tells where the walls let a car out or block it."""
    bad, cell, size = [], .4, 280
    spots = []
    for v in lv.roads:
        for side in ("left", "right"):
            for a, b in runs(v.cut[side]):
                p = v.route.pos[min((a + b)//2, v.route.n - 1)][[0, 2]]
                if all(np.hypot(*(p - q)) > 25 for q in spots):
                    spots.append(p)
    walls = []
    for v in lv.roads:
        for side in ("left", "right"):
            W = wall(v, side, np.arange(v.route.n)).mean(1)[:, [0, 2]]
            walls += [W[a:b + 1] for a, b in runs(~v.cut[side][:-1] & ~v.cut[side][1:])]
    walls += [feet[:, [0, 2]] for _, _, feet, _ in lv.seams()]
    for spot in spots:
        lo = spot - size*cell/2
        px = lambda P: [tuple(q) for q in ((P - lo)/cell).tolist()]
        at = (np.stack(np.meshgrid(np.arange(size), np.arange(size)), -1).reshape(-1, 2) + .5)*cell + lo
        far = np.full(size*size, 1e9)                                  # metres from the nearest road's edge
        for v in lv.roads:
            c = v.route.pos[:, [0, 2]]
            near = np.abs(c - spot).max(1) < size*cell
            if near.any():
                far = np.minimum(far, nearest(at, c[near])[0] - v.route.width[near].mean()/2)
        far = far.reshape(size, size)
        for lap in [None, *laps]:
            name, route = ("full", lv.route) if lap is None else (lap.name, lap)
            line = route.pos[:, [0, 2]]
            here = (np.abs(line - spot) < size*cell/2 - 1).all(1)
            if not here.any():
                continue
            im = Image.new("L", (size, size))
            d = ImageDraw.Draw(im)
            for W in walls + [P[:, [0, 2]] for names, P in lv.closings if name in names]:
                near = np.abs(W - spot).max(1) < size*cell/2 + 10
                if near.any():
                    d.line(px(W[near.argmax():len(near) - near[::-1].argmax()]), fill=255, width=3)      # a car is wider than a metre
            shut, wet = np.asarray(im) > 0, np.zeros((size, size), bool)
            x, y = np.array(px(line[here]), int).T
            if shut[y, x].any():
                k = shut[y, x].argmax()
                bad.append(f"{name}: a wall stands on the road near {x[k]*cell + lo[0]:.0f}, {y[k]*cell + lo[1]:.0f}")
            wet[y, x] = ~shut[y, x]
            wet = flood(wet, shut | (far > 9))
            if (wet & (far > 7)).any():
                y, x = np.argwhere(wet & (far > 7))[0]
                bad.append(f"{name}: a car can leave the road near {x*cell + lo[0]:.0f}, {y*cell + lo[1]:.0f}")
    return bad


def surfaces(names):
    """Where each surface begins."""
    return [[0.0, names[0]]] + [[float(k*STEP), names[k]] for k in np.flatnonzero(names[1:] != names[:-1]) + 1]


def start_right(lv):
    """How far right of the middle the car starts: in a city in the lane beside the pavement, on the side its country drives on."""
    if not isinstance(lv, City):
        return 0.0
    k = int(12/STEP)
    return round(float(lv.country.near*lv.route.width[k]*(.5 - .5/lv.lanes[k])), 2)


def write_map(lv, notes, path):
    """Plan view with the co-driver's calls, and the height profile under it."""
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
    for v in lv.roads[:0:-1]:                             # branches first, so that the main road lies over them
        q = list(zip(*px(v.route.pos[:, [0, 2]])))
        d.line(q, fill=(20, 20, 20), width=int(v.route.width.mean()*k) + 5, joint="curve")
        d.line(q, fill=color.get(v.surface[0].rstrip("2"), (236, 236, 236)), width=max(3, int(v.route.width.mean()*k)), joint="curve")
    for sp in getattr(lv, "spurs", []):
        q = list(zip(*px(sp.c[sp.t >= 0])))
        d.line(q, fill=(20, 20, 20), width=int(sp.w*k) + 4, joint="curve")
        d.line(q, fill=(150, 150, 150), width=max(2, int(sp.w*k)), joint="curve")
        A, B = sp.barrier_line()
        d.line(list(zip(*px(np.array([A[[0, 2]], B[[0, 2]]])))), fill=(80, 230, 255) if sp.barrier == "forcefield" else (235, 60, 50), width=5)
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
        if n["kind"] == "finish":
            continue
        i = min(int((n["at"] + 8)/STEP), r.n - 1)
        s = -1 if n["side"] == "right" else 1
        q = r.pos[i, [0, 2]] + r.right[i, [0, 2]]*s*(r.width[i]/2 + (9 if n["kind"] == "turn" else 36))       # clear of a corner at the same place
        x, y = px(q)
        tag((x - 8, y - 8), short(n)[0], small, short(n)[1])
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
    d.text((60, H + 18), f"{lv.spec['title']}   {r.length/1000:.2f} km   {np.ptp(hy):.0f} m climb   {sum(n['kind'] == 'turn' for n in notes)} corners   1 slowest to 6 fastest, HP hairpin, SQ square, AC acute", font=font, fill=(240, 240, 240))
    im.save(path)


def flat_route(r):
    """x, y, z, heading and width of every second sample in one list, as level.json has them."""
    return np.round(np.column_stack([r.pos, r.heading, r.width])[::2], 3).ravel().tolist()


def refresh(lv, notes, folder):
    """Writes new co-driver calls into a level that is already built, if its road is still the one in the level file."""
    path = os.path.join(folder, "level.json")
    if not os.path.exists(path):
        sys.exit(f"FAIL there is no {path} to update")
    with open(path) as f:
        data = json.load(f)
    parts = [(data, lv.route, notes)] + [(old, q, q.notes) for old, q in zip(data.get("layouts", []), lv.laps)]
    for old, r, new in parts:
        now = flat_route(r)
        if len(old["route"]) != len(now) or not np.allclose(old["route"], now, atol=.02):
            sys.exit(f"FAIL the road in {path} differs from the level file, so build the level again")
        old["pace_notes"] = new
    with open(path, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    write_map(lv, notes, os.path.join(folder, "map.png"))
    print(f"{lv.spec['title']}: {len(notes)} calls")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("spec"); ap.add_argument("out"); ap.add_argument("--check", action="store_true"); ap.add_argument("--night", action="store_true"); ap.add_argument("--region"); ap.add_argument("--notes", action="store_true")
    o = ap.parse_args()
    m = importlib.util.spec_from_file_location("level_spec", o.spec)
    mod = importlib.util.module_from_spec(m)
    m.loader.exec_module(mod)
    spec = mod.SPEC
    if o.region:                                          # the same valley in another part of the world
        spec.update(region=o.region, name=f"{spec['name']}_{o.region}")
    if o.night and spec.get("time", "day") == "day":
        spec.update(time="night", name=spec["name"] + "_night", title=spec["title"] + ", night")
    regions.settle(spec)
    validate(spec)
    bridges.settle(spec)
    if spec.get("time") == "night":
        spec["_night"] = {**(CITY_NIGHT if spec.get("place") == "city" else NIGHT), **spec.get("night", {})}
        spec["palette"] = {**spec["palette"], **{k: spec["_night"][k] for k in ("sky", "haze", "cloud", "clouds", "fog")}}
    lv = {"city": City, "alpine": (Canyon if "canyon" in spec else Valley) if "region" in spec else Alpine}.get(spec.get("place"), Level)(spec)
    lv.corners = lv.route.corners()
    lv.turnoffs = highway.turnoffs(lv) if isinstance(lv, Valley) else {}
    r = lv.route
    finish = 16.0 if r.loop else r.length - spec.get("run_out", 60)           # a lap ends where it began
    notes = pace_notes(r, lv.surface, lv.stop, r.length if r.loop else finish, spec.get("notes", []))
    lv.laps = [layout(lv, q) for q in spec.get("layouts", [])]
    for q in lv.laps:
        q.notes = pace_notes(q, q.surface, q.stop, q.length, q.notes)
    for v in lv.roads[1:]:
        v.corners = v.route.corners()
    spec["_surfaces"] = sorted({n for v in lv.roads for n in v.surface} | {sp.surface for sp in lv.spurs})
    folder = os.path.join(o.out, spec["name"])
    os.makedirs(folder, exist_ok=True)
    if o.notes:
        return refresh(lv, notes, folder)
    write_map(lv, notes, os.path.join(folder, "map.png"))
    shut = closings(lv, lv.laps) if lv.laps else []
    lv.closings = [(names, barrier(lv, None, None, names, *where, None)) for names, *where in shut]
    found = checks(lv)
    for ok, text in found:
        print("ok  " if ok else "FAIL", text)
    bad = [t for ok, t in found if not ok]
    if o.check or bad:
        sys.exit(bool(bad))
    if isinstance(lv, City) and lv.closed:
        spec["_styles"] = sorted({q["style"] for q in lv.houses})
    seed, r = lv.seed*101, lv.route
    g = Glb()
    mats = materials(g, spec, seed)
    far, tris = lv.far_strips(), 0
    chunks = lv.chunks()
    gates = [16.0] + list(spec.get("checkpoints", [])) + ([] if r.loop else [finish])
    made = []
    for n, (names, *where) in enumerate(shut):
        barrier(lv, g, mats, names, *where, n)
    for lap in lv.laps:                                   # a gate at the line of a lap, and where its own times are taken
        for q, at in lap.gates:
            bag = Bag()
            v = next(v for v in lv.roads if v.name == q)
            gate.build(v, at, bag, "START / FINISH" if q == "main" and at == lap.line else "CHECKPOINT")
            tris += bag.write(g, f"only_{lap.name}_side_gate_{q}_{int(at)}", mats)
    for n, (a, b) in enumerate(chunks):
        bag, road, over = Bag(), Bag(), Bag()
        build_chunk(lv, a, b, far, bag, road, over)
        bridges.build(lv, a, b, bag)
        bridges.boards(lv, widths.changes(r), a, b, bag)
        for s in gates:
            if a <= s < b:
                gate.build(lv, s, bag, "CHECKPOINT" if s not in (16.0, finish) else "START / FINISH" if r.loop else "START" if s == 16.0 else "FINISH")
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
    if len(lv.roads) > 1:
        bag = Bag()
        for P, T, _, names in lv.seams():
            if P is None:
                continue
            Q, t = P.reshape(-1, 3), T.reshape(2, 7, 3)
            col = lv.tint(Q)
            for j, name in enumerate(names):
                bag.add(name, Q, t[:, j], Q[:, [0, 2]]/lv.tile[name], col)
        tris += bag.write(g, "side_seams", mats)
    for v in lv.roads[1:]:
        for n, (a, b) in enumerate(v.chunks()):
            bag, road, over = Bag(), Bag(), Bag()
            build_chunk(v, a, b, [], bag, road, over)
            if isinstance(lv, Alpine):
                town = Bag()
                v.dress(a, b, bag, town, town, seed)
                tris += town.write(g, f"town_{v.name}_{n:02d}", mats)
            tris += road.write(g, f"road_{v.name}_{n:02d}", mats) + bag.write(g, f"side_{v.name}_{n:02d}", mats) + over.write(g, f"overlay_{v.name}_{n:02d}", mats)
    if made and not lv.night:
        tri = shadow.casters([q for x in made for q in x])
        for n, (a, b) in enumerate(chunks):
            tris += shadow.overlay(lv, g, tri, n, a, b, spec["palette"].get("shadow", .72))
    if isinstance(lv, Valley) and not lv.night:
        tri = lv.casters()
        for n, (a, b) in enumerate(chunks):
            tris += lv.shadows(g, tri, n, a, b, spec["palette"].get("shadow", .72))
        print(f"ok   tree shadows cover {np.mean(lv.shaded)*100:.0f}% of the road, 15 to 30 is good")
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
        if isinstance(lv, Canyon):
            lv._rock = mats["strata"]
        tris += lv.mountains(g, seed + 200)
    tris += spurs.build(lv, g, mats, lambda P: road_tint(lv, P), Bag)
    solid = sum(drive(v, g) for v in lv.roads)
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
        s = 1 - lv.shade(pos + [0, 1.5, 0])*(.27 if isinstance(lv, City) else .30 if isinstance(lv, Valley) else .58)
        light = np.column_stack([s**2, s**2, s**1.7])
    light = light*np.array([i[6] if len(i) > 6 else (1, 1, 1) for i in lv.items])           # parked cars bring their own colour
    near_i = nearest(pos[:, [0, 2]], lv.all.pos[:, [0, 2]])[1]
    parts = [len(v.chunks()) for v in lv.roads]
    first = np.concatenate([[0], np.cumsum(parts)])
    which = first[lv.all.road[near_i]] + np.minimum((lv.all.at[near_i]*STEP/CHUNK).astype(int), np.array(parts)[lv.all.road[near_i]] - 1)
    planting = []
    for n in range(sum(parts)):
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
        haze=pal["haze"], checkpoints=[float(x) for x in spec.get("checkpoints", [])], finish=finish, start=12.0, loop=r.loop, start_right=start_right(lv),
        route=flat_route(r), route_step=STEP*2,
        pace_notes=notes, planting=planting, props=props,
        surfaces=surfaces(lv.surface))
    if lv.spurs:
        data["spurs"] = [sp.summary() for sp in lv.spurs]
    if lv.laps:
        data["layouts"] = [dict(
            name=q.name, title=q.title, length=round(q.length, 1), start=12.0, finish=16.0, loop=True, checkpoints=q.checkpoints, surfaces=surfaces(q.surface),
            route=flat_route(q), pace_notes=q.notes) for q in lv.laps]
    with open(os.path.join(folder, "level.json"), "w") as f:
        json.dump(data, f, separators=(",", ":"))
    km = r.length/1000
    print(f"{spec['title']}: {km:.2f} km, {tris:,} triangles ({tris/km:,.0f} per km, {leaf/tris*100:.0f}% plants), {len(lv.items):,} plants, "
          f"{solid:,} driving triangles, {len(chunks)} chunks, {len(lv.lamps)} lamps" + (f", {len(lv.houses)} buildings" if isinstance(lv, City) else ""))
    for f in sorted(os.listdir(folder)):
        print(f"  {f} {os.path.getsize(os.path.join(folder, f))/1e6:.1f} MB")


if __name__ == "__main__":
    main()
