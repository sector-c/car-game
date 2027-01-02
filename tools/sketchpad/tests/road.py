"""python3 tests/road.py: the sketchpad and the level builder must make the same road of the same sketch."""
import json, os, subprocess, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "..", "levelkit")
sys.path.insert(0, KIT)
import sketch
import crossing
from route import Branch, Lap, Route

NODE = """
import { build } from %s;
import { readFileSync } from 'node:fs';
const c = build(JSON.parse(readFileSync(0)));
console.log(JSON.stringify({ road: c.road, heading: c.heading[0], x: c.x, y: c.y, z: c.z, w: c.width, camber: c.camber, crossings: c.crossings, branches: c.branches.map(b => ({ x: b.x, y: b.y, z: b.z, w: b.width, camber: b.camber })), ways: c.routes.slice(1).map(b => ({ x: b.x, y: b.y, z: b.z })) }));
"""
EIGHT = [(-150, -120, 0), (150, 120, 0), (260, 0, 0), (150, -120, 2), (-150, 120, 9), (-260, 0, 4)]      # crosses itself in the middle, every corner banked
cases = [("a figure of eight", dict(title="", loop=True, points=[dict(x=x, z=z, r=70, y=y, w=10, s="Tarmac", b=18) for x, z, y in EIGHT]))]
cases.append(("the same with a tunnel", {**cases[0][1], "tunnels": [dict(x=0, z=0)]}))
for f in sorted(os.listdir(os.path.join(KIT, "levels"))):
    if f.endswith(".py"):
        spec = sketch.level(os.path.join(KIT, "levels", f))
        cases.append((f, dict(title="", loop=bool(spec.get("loop")), points=sketch.points(spec))))
FORK = [(0, 0), (0, -260), (160, -420), (380, -430), (520, -600), (700, -560), (820, -380), (1000, -330), (1180, -420)]
fork = dict(title="", points=[dict(x=x, z=z, r=60, y=i*3, w=11, s="Tarmac") for i, (x, z) in enumerate(FORK)],
            branches=[dict(leave=dict(x=430, z=-490), join=dict(x=900, z=-358), points=[dict(x=560, z=-430), dict(x=700, z=-400, y=14)], w=8, s="Dirt")], openings=[dict(kind="split", x=0, z=-200, s="Gravel")])
cases.append(("a stage with a side route", fork))
cases.append(("a figure of eight with a side route", {**cases[1][1], "branches": [dict(leave=dict(x=215, z=60), join=dict(x=215, z=-60), points=[dict(x=350, z=30), dict(x=350, z=-30)], w=8, s="Dirt")]}))
bad = 0
for f, q in cases:
    js = json.loads(subprocess.run(["node", "--input-type=module", "-e", NODE % json.dumps("file://" + os.path.join(HERE, "../js/network.js"))], input=json.dumps(q), capture_output=True, text=True, check=True).stdout)
    r = Route({**{k: [tuple(x) if isinstance(x, list) else x for x in v] if isinstance(v, list) else v for k, v in js["road"].items()}, "heading": np.degrees(js["heading"]), "bumps": 0})
    there = np.array([js["x"], js["y"], js["z"]]).T
    n = min(r.n, len(there))
    lean = np.degrees(np.abs(np.array(js["camber"][:n]) - r.camber[:n]).max())
    mine, theirs = crossing.find(r, js["road"].get("tunnels", ())), js["crossings"]
    crossings = len(mine)
    gap = np.linalg.norm(there[:n] - there[0]*[1, 0, 1] - r.pos[:n], axis=1).max() if n else 1e9
    ok = gap < .05 and abs(r.n - len(there)) <= 2 and lean < .2 and len(mine) == len(theirs) and all(abs(a[k] - b[k]) < .3 for a, b in zip(mine, theirs) for k in ("over", "under", "lift", "half", "tunnel")) and all(tuple(a["ends"]) == tuple(b["ends"]) for a, b in zip(mine, theirs))
    more, roads, made = "", {"main": r}, js["road"]
    def far(mine, b):                                     # metres from the editor's line to the builder's, as they may be cut into pieces of slightly different length
        p = np.array([mine["x"], mine["y"], mine["z"]]).T - there[0]*[1, 0, 1]
        return max(min(np.linalg.norm(q - a - np.clip((q - a) @ (c - a)/((c - a) @ (c - a)), 0, 1)*(c - a)) for a, c in near(b.pos, q)) for q in p[::3])
    def near(pos, q):
        k = np.argmin(((pos - q)**2).sum(1))
        return [(pos[i], pos[i + 1]) for i in range(max(k - 1, 0), min(k + 1, len(pos) - 1))]
    for b, mine in zip(made.get("branches", []), js["branches"]):
        roads[b["name"]] = Branch({**b, "bumps": 0}, roads)
        off = far(mine, roads[b["name"]])
        ok &= off < .3
        more += f", {b['name']} {off:.2f} m"
    for lap, mine in zip(made.get("layouts", []), js["ways"]):
        off = far(mine, Lap(lap, roads))
        ok &= off < .5
        more += f", way {lap['name']} {off:.2f} m"
    bad += not ok
    print("ok  " if ok else "FAIL", f"{f}: {r.length:.0f} m, {len(q['points'])} points, the two roads differ {gap:.3f} m and {lean:.2f} degrees of bank, {crossings} crossings{more}")
sys.exit(bool(bad))
