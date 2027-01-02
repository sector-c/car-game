"""Course sketches: roads drawn and driven in the sketchpad (tools/sketchpad), before any scenery.

    python3 sketch.py start sketches/NAME.json --like cedar_pass    # begins levels/NAME.py on that road, in that level's look
    python3 sketch.py points levels/NAME.py sketches/NAME.json      # the road of an existing level, to change in the sketchpad

A level file takes its road from a sketch with `**road("NAME")`, so a new version of the sketch moves the whole level."""
import argparse, importlib.util, json, math, os

import numpy as np

from route import Route

HERE = os.path.dirname(os.path.abspath(__file__))
# What a level can lend to another one: its country and its colours. Everything with a distance in it stays behind.
LOOK = ("place", "country", "district", "region", "two_way", "mix", "plants", "rolling", "sun", "palette", "night", "time", "verge_surface",
        "rim", "peaks", "treeline", "snowline", "event", "boulders", "buildings", "lanes", "grip", "tree_gap", "canyon", "mesas")


def level(path):
    m = importlib.util.spec_from_file_location("level_spec", path)
    mod = importlib.util.module_from_spec(m)
    m.loader.exec_module(mod)
    return mod.SPEC


def look(name):
    """The place, plants and colours of another level."""
    spec = level(os.path.join(HERE, "levels", name + ".py"))
    return {k: spec[k] for k in LOOK if k in spec}


CITY = {"track_entrance": "side_street", "farm_gate": "driveway"}      # what an opening from the course editor becomes in a city


def openings(found, city):
    """Side roads as the course editor has them, in the kinds of the place."""
    out = []
    for q in found:
        if city:
            q = {**q, "kind": CITY.get(q["kind"], q["kind"])}
        elif q["kind"] == "crossroads":                   # the country has none, so a track on each side
            q = {**q, "kind": "track_entrance", "side": "both", "angle": 90, "width": 7.0}
        out.append(q)
    return out


def road(name, city=False, spurs=()):
    """line, heights, width, surface and everything else a sketch says about its roads, ready for a level file. `spurs` are added to its own."""
    with open(os.path.join(HERE, "sketches", name + ".json")) as f:
        q = json.load(f)["road"]
    out = {k: [tuple(x) for x in q[k]] for k in ("line", "heights", "width", "surface")}
    if q.get("bank"):
        out["bank"] = [tuple(x) for x in q["bank"]]
    if q.get("tunnels"):
        out["tunnels"] = q["tunnels"]
    if "heading" in q:
        out["heading"] = q["heading"]
    if q.get("branches"):
        out["branches"] = [{"bumps": .05, **b, "leave": tuple(b["leave"]), "join": tuple(b["join"]), "points": [tuple(p) for p in b["points"]], **({"heights": [tuple(h) for h in b["heights"]]} if "heights" in b else {})} for b in q["branches"]]
        out["layouts"] = q.get("layouts", [])
    if q.get("spurs") or spurs:
        out["spurs"] = openings(q.get("spurs", []), city) + list(spurs)
    return dict(out, loop=True) if q.get("loop") else out


def points(spec):
    """The points a sketch would have for a level's road. Long corners take several, and short changes of height or width are lost."""
    r = Route({"bridges": [], **{k: v for k, v in spec.items() if k != "bridges"}})
    p, h, at, out = np.zeros(2), math.radians(spec.get("heading", 0)), 0.0, []
    def add(x, radius, s):
        i = min(int(round(s/2)), r.n - 1)
        name = spec.get("surface", "Tarmac")
        if not isinstance(name, str):
            name = [v for a, v in name if a <= s][-1]
        name = name.rstrip("2")
        out.append(dict(x=round(float(x[0]), 1), z=round(float(x[1]), 1), r=round(float(radius), 1), y=round(float(r.pos[i, 1]), 1),
                        w=round(float(r.width[i])*2)/2, s=name if name in ("Tarmac", "Gravel", "Dirt", "Snow") else "Tarmac"))
        if spec.get("bank"):
            out[-1]["b"] = round(abs(float(np.interp(s, *np.array(spec["bank"], float).T))))
    if not r.loop:
        add(p, 40, 0)
    from route import closed
    line = closed(spec["line"])[0] if r.loop else spec["line"]
    for kind, *v in line:
        way = lambda a: np.array([math.sin(a), -math.cos(a)])
        if kind == "straight":
            n = int(v[0]//160)                            # a long straight keeps its heights
            for k in range(1, n + 1):
                add(p + way(h)*v[0]*k/(n + 1), 40, at + v[0]*k/(n + 1))
            p, at = p + way(h)*v[0], at + v[0]
            continue
        sign, parts = (1 if kind == "right" else -1), max(1, math.ceil(v[1]/100))
        a = math.radians(v[1])/parts
        for _ in range(parts):
            t = v[0]*math.tan(a/2)
            at += v[0]*a/2
            add(p + way(h)*t, v[0], at)
            p = p + way(h)*t + way(h + sign*a)*t
            h, at = h + sign*a, at + v[0]*a/2
    if not r.loop:
        add(p, 40, at)
    return out


def sides(r):
    """A first guess at the roadsides, in the builder's own rule: a guardrail outside a bend, a bank inside it, open country between."""
    out = {"left": [(0, "verge")], "right": [(0, "verge")]}
    def put(side, s, kind):
        if out[side][-1][1] != kind:
            out[side].append((int(s), kind))
    last = 0
    for c in r.corners():
        if c["start"] - last > 90:
            for side in out:
                put(side, last + 25, "verge")
        put("left" if c["side"] == "right" else "right", max(c["start"] - 20, 1), "rail")
        put(c["side"], max(c["start"] - 20, 1), "bank")
        last = c["end"]
    for side in out:
        if r.length - last > 40:
            put(side, last + 20, "verge")
    return out


def start(path, like):
    with open(path) as f:
        q = json.load(f)
    name = os.path.splitext(os.path.basename(path))[0]
    to = os.path.join(HERE, "levels", name + ".py")
    if os.path.exists(to):
        raise SystemExit(f"{to} is there already. It takes its road from the sketch, so just build it again.")
    city = look(like).get("place") == "city"
    spec = {**look(like), **road(name, city)}
    r = Route(spec)
    guess = {k: [(0, "street")] for k in ("left", "right")} if city else sides(r)
    notes = "".join(f"    # {m['at']:.0f} m: {' '.join(str(m.get('text') or 'flagged').split())}\n" for m in q.get("marks", []))
    text = f'''"""{q["title"]}: say here what this course is about, and the one corner people should remember."""
from sketch import look, road

SPEC = dict(
    look("{like}"), **road("{name}"{", city=True" if city else ""}),             # its place and colours to begin with, and the road from sketches/{name}.json
    name="{name}", title={json.dumps(q["title"], ensure_ascii=False)}, seed={sum(map(ord, name)) % 97 + 1},
    # {r.length:.0f} m. Corners: {", ".join(f"{c['start']:.0f} {c['side']} {c['radius']:.0f} m" for c in r.corners())}
{notes}    left={guess["left"]},
    right={guess["right"]},
    checkpoints=[{round(r.length*.35/10)*10}, {round(r.length*.68/10)*10}],
)
'''
    with open(to, "w") as f:
        f.write(text)
    print(f"{to}\nNext: python3 build.py levels/{name}.py /tmp/out --check, then dress the sides.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=("start", "points")); ap.add_argument("source"); ap.add_argument("to", nargs="?"); ap.add_argument("--like", default="cedar_pass")
    o = ap.parse_args()
    if o.do == "start":
        start(o.source, o.like)
    else:
        spec = level(o.source)
        sketch = dict(title=spec["title"], loop=bool(spec.get("loop")), points=points(spec), marks=[])
        if o.to:
            with open(o.to, "w") as f:
                json.dump(sketch, f, ensure_ascii=False, separators=(",", ":"))
        else:
            print(json.dumps(sketch, ensure_ascii=False))
