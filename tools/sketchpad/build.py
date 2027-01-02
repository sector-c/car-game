"""Collects the course editor into one folder that any web server, or an artifact, can serve.

    npm install --prefix /tmp/npm three@0.186
    python3 build.py OUT --three /tmp/npm/node_modules/three

It takes the car's handling, the controls and the sounds from web/, and the courses to open from levelkit's sketches and levels.
"""
import argparse, importlib.util, json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
KIT = os.path.join(HERE, "..", "levelkit")
sys.path.insert(0, KIT)
import sketch


def main():
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("--three", required=True, help="the folder of the three package")
    a = a.parse_args()
    m = importlib.util.spec_from_file_location("web_build", os.path.join(ROOT, "web", "build.py"))
    web = importlib.util.module_from_spec(m)
    m.loader.exec_module(web)
    for d in ("js", "lib", "data"):
        os.makedirs(os.path.join(a.out, d), exist_ok=True)
    for f in ("index.html", "style.css"):
        shutil.copy(os.path.join(HERE, f), a.out)
    for f in os.listdir(os.path.join(HERE, "js")):
        shutil.copy(os.path.join(HERE, "js", f), os.path.join(a.out, "js"))
    for f in ("car.js", "controls.js", "sound.js"):
        shutil.copy(os.path.join(ROOT, "web", "js", f), os.path.join(a.out, "js"))
    for f in ("three.module.js", "three.core.js"):
        shutil.copy(os.path.join(a.three, "build", f), os.path.join(a.out, "lib"))
    found = []
    folder = os.path.join(KIT, "sketches")
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        q = json.load(open(os.path.join(folder, f)))
        found.append({k: q[k] for k in ("title", "loop", "points", "marks", "tunnels", "branches", "openings") if k in q})
    drawn = {os.path.splitext(f)[0] for f in (os.listdir(folder) if os.path.isdir(folder) else [])}
    for f in sorted(os.listdir(os.path.join(KIT, "levels"))):
        if f.endswith(".py") and f[:-3] not in drawn:
            spec = sketch.level(os.path.join(KIT, "levels", f))
            found.append(dict(title=spec["title"], loop=bool(spec.get("loop")), points=sketch.points(spec), marks=[]))
    with open(os.path.join(a.out, "data", "start.json"), "w") as f:
        json.dump(dict(tuning=web.tuning(os.path.join(ROOT, "godot/addons/slide_car/tuning/awd.tres")), courses=found), f, ensure_ascii=False, separators=(",", ":"))
    print(len(found), "courses,", round(sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(a.out) for f in fs)/1e6, 1), "MB")


if __name__ == "__main__":
    main()
