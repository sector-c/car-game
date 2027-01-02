"""python3 tests/road.py: the sketchpad and the level builder must make the same road of the same sketch."""
import json, os, subprocess, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "..", "levelkit")
sys.path.insert(0, KIT)
import sketch
from route import Route

NODE = """
import { Course } from %s;
import { readFileSync } from 'node:fs';
const c = new Course(JSON.parse(readFileSync(0)));
console.log(JSON.stringify({ road: c.road, heading: c.heading[0], x: c.x, y: c.y, z: c.z, w: c.width }));
"""
bad = 0
for f in sorted(os.listdir(os.path.join(KIT, "levels"))):
    if not f.endswith(".py"):
        continue
    spec = sketch.level(os.path.join(KIT, "levels", f))
    q = dict(title="", loop=bool(spec.get("loop")), points=sketch.points(spec))
    js = json.loads(subprocess.run(["node", "--input-type=module", "-e", NODE % json.dumps("file://" + os.path.join(HERE, "../js/course.js"))], input=json.dumps(q), capture_output=True, text=True, check=True).stdout)
    r = Route({**{k: [tuple(x) for x in v] if isinstance(v, list) else v for k, v in js["road"].items()}, "heading": np.degrees(js["heading"]), "bumps": 0})
    there = np.array([js["x"], js["y"], js["z"]]).T
    n = min(r.n, len(there))
    gap = np.linalg.norm(there[:n] - there[0]*[1, 0, 1] - r.pos[:n], axis=1).max() if n else 1e9
    ok = gap < .05 and abs(r.n - len(there)) <= 2
    bad += not ok
    print("ok  " if ok else "FAIL", f"{f}: {r.length:.0f} m, {len(q['points'])} points, the two roads differ {gap:.3f} m")
sys.exit(bool(bad))
