"""python3 tests/road.py: the sketchpad and the level builder must make the same road of the same sketch."""
import json, os, subprocess, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "..", "levelkit")
sys.path.insert(0, KIT)
import sketch
import crossing
from route import Route

NODE = """
import { Course } from %s;
import { readFileSync } from 'node:fs';
const c = new Course(JSON.parse(readFileSync(0)));
console.log(JSON.stringify({ road: c.road, heading: c.heading[0], x: c.x, y: c.y, z: c.z, w: c.width, camber: c.camber, crossings: c.crossings }));
"""
EIGHT = [(-150, -120, 0), (150, 120, 0), (260, 0, 0), (150, -120, 2), (-150, 120, 9), (-260, 0, 4)]      # crosses itself in the middle, every corner banked
cases = [("a figure of eight", dict(title="", loop=True, points=[dict(x=x, z=z, r=70, y=y, w=10, s="Tarmac", b=18) for x, z, y in EIGHT]))]
cases.append(("the same with a tunnel", {**cases[0][1], "tunnels": [dict(x=0, z=0)]}))
for f in sorted(os.listdir(os.path.join(KIT, "levels"))):
    if f.endswith(".py"):
        spec = sketch.level(os.path.join(KIT, "levels", f))
        cases.append((f, dict(title="", loop=bool(spec.get("loop")), points=sketch.points(spec))))
bad = 0
for f, q in cases:
    js = json.loads(subprocess.run(["node", "--input-type=module", "-e", NODE % json.dumps("file://" + os.path.join(HERE, "../js/course.js"))], input=json.dumps(q), capture_output=True, text=True, check=True).stdout)
    r = Route({**{k: [tuple(x) if isinstance(x, list) else x for x in v] if isinstance(v, list) else v for k, v in js["road"].items()}, "heading": np.degrees(js["heading"]), "bumps": 0})
    there = np.array([js["x"], js["y"], js["z"]]).T
    n = min(r.n, len(there))
    lean = np.degrees(np.abs(np.array(js["camber"][:n]) - r.camber[:n]).max())
    mine, theirs = crossing.find(r, js["road"].get("tunnels", ())), js["crossings"]
    gap = np.linalg.norm(there[:n] - there[0]*[1, 0, 1] - r.pos[:n], axis=1).max() if n else 1e9
    ok = gap < .05 and abs(r.n - len(there)) <= 2 and lean < .2 and len(mine) == len(theirs) and all(abs(a[k] - b[k]) < .3 for a, b in zip(mine, theirs) for k in ("over", "under", "lift", "half", "tunnel")) and all(tuple(a["ends"]) == tuple(b["ends"]) for a, b in zip(mine, theirs))
    bad += not ok
    print("ok  " if ok else "FAIL", f"{f}: {r.length:.0f} m, {len(q['points'])} points, the two roads differ {gap:.3f} m and {lean:.2f} degrees of bank, {len(mine)} crossings")
sys.exit(bool(bad))
