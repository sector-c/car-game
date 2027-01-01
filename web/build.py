"""Collects everything the browser version needs into one folder that any web server, or an artifact, can serve.

    npm install --prefix /tmp/npm three@0.186
    python3 build.py OUT --three /tmp/npm/node_modules/three             # the race
    python3 build.py OUT --three /tmp/npm/node_modules/three --rally     # the time rally, which also needs ffmpeg

It needs godot/levels/cedar_pass (from tools/levelkit) and the car and driver GLBs in godot/cars.
"""
import argparse, io, json, os, re, shutil, struct, subprocess
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GODOT = os.path.join(HERE, "..", "godot")
CARS = ["kestrel_rs", "bubbi", "hibari", "falcata"]
PEOPLE = ["driver", "otis_driver", "ren_driver", "mika_driver"]
RACE = dict(page="index.html", main="main.js", styles=["style.css"], models=CARS + PEOPLE)
RALLY = dict(page="rally.html", main="rally-main.js", styles=["style.css", "rally.css"],
             models=["kestrel_rs", "falcata", "tabi", "dachs", "bubbi", "pronghorn", "hibari", "coyote", "vantir_s4", "suzaku", "driver"])


def read_glb(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def view(g, blob, i):
    v = g["bufferViews"][i]
    o = v.get("byteOffset", 0)
    return blob[o:o + v["byteLength"]]


def numbers(g, blob, i):
    a = g["accessors"][i]
    kind, size = {5126: ("f", 4), 5125: ("I", 4), 5123: ("H", 2)}[a["componentType"]]
    wide = {"SCALAR": 1, "VEC3": 3}[a["type"]]
    raw = view(g, blob, a["bufferView"])
    flat = struct.unpack_from(f"<{a['count'] * wide}{kind}", raw, a.get("byteOffset", 0))
    return flat if wide == 1 else [flat[k:k + 3] for k in range(0, len(flat), 3)]


def write_glb(g, blob, path, keep=lambda name: True):
    """Writes a smaller copy: only the nodes to keep, and the pictures as WebP."""
    names = [n.get("name", "") for n in g["nodes"]]
    if not all(map(keep, names)):
        old = [i for i, n in enumerate(names) if keep(n)]
        assert not any("children" in g["nodes"][i] for i in old)
        g["nodes"] = [g["nodes"][i] for i in old]
        meshes = sorted({n["mesh"] for n in g["nodes"] if "mesh" in n})
        g["meshes"] = [g["meshes"][m] for m in meshes]
        for n in g["nodes"]:
            if "mesh" in n:
                n["mesh"] = meshes.index(n["mesh"])
        g["scenes"] = [dict(nodes=list(range(len(g["nodes"]))))]
        used = sorted({i for m in g["meshes"] for p in m["primitives"] for i in [*p["attributes"].values(), p["indices"]]})
        g["accessors"] = [g["accessors"][i] for i in used]
        for m in g["meshes"]:
            for p in m["primitives"]:
                p["indices"] = used.index(p["indices"])
                p["attributes"] = {k: used.index(v) for k, v in p["attributes"].items()}
    out, views, moved = bytearray(), [], {}

    def add(i, data):
        v = {k: x for k, x in g["bufferViews"][i].items() if k not in ("byteOffset", "byteLength", "buffer")}
        out.extend(b"\0" * (-len(out) % 4))
        views.append(dict(v, buffer=0, byteOffset=len(out), byteLength=len(data)))
        out.extend(data)
        return len(views) - 1

    for a in g["accessors"]:
        i = a["bufferView"]
        if i not in moved:
            moved[i] = add(i, view(g, blob, i))
        a["bufferView"] = moved[i]
    for image in g.get("images", []):
        picture = Image.open(io.BytesIO(view(g, blob, image["bufferView"])))
        packed = io.BytesIO()
        small = max(picture.size) <= 256
        picture.save(packed, "WEBP", lossless=small, quality=86, method=5)
        image["bufferView"] = add(image["bufferView"], packed.getvalue())
        image["mimeType"] = "image/webp"
    g["bufferViews"] = views
    out.extend(b"\0" * (-len(out) % 4))
    g["buffers"] = [dict(byteLength=len(out))]
    head = json.dumps(g, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(out)) + struct.pack("<I4s", len(head), b"JSON") + head
                + struct.pack("<I4s", len(out), b"BIN\0") + out)
    print(f"{os.path.basename(path):18} {os.path.getsize(path) / 1e6:.2f} MB")


def physics(g, blob):
    """What the car stands on, as triangles, and the roadside walls, as upright strips seen from above."""
    ground, walls = [], {}
    for node in g["nodes"]:
        name = node.get("name", "")
        if not name.startswith(("drive_", "stop_")):
            continue
        for p in g["meshes"][node["mesh"]]["primitives"]:
            at, tri = numbers(g, blob, p["attributes"]["POSITION"]), numbers(g, blob, p["indices"])
            if name.startswith("drive_"):
                ground.append(dict(surface=name.split("_")[1], at=[round(x, 3) for v in at for x in v], tri=tri))
                continue
            for k in range(0, len(tri), 3):
                v = [at[i] for i in tri[k:k + 3]]
                flat = [(round(x[0], 3), round(x[2], 3)) for x in v]
                a, b = max(((p, q) for p in flat for q in flat), key=lambda e: (e[0][0] - e[1][0]) ** 2 + (e[0][1] - e[1][1]) ** 2)
                if a == b:
                    continue
                key = (min(a, b), max(a, b))
                low, high = walls.get(key, (1e9, -1e9))
                walls[key] = (min(low, *(x[1] for x in v)), max(high, *(x[1] for x in v)))
    return ground, [[*a, *b, round(lo, 2), round(hi, 2)] for (a, b), (lo, hi) in walls.items()]


def tuning(path):
    """Reads a CarTuning resource."""
    def value(text):
        if text.startswith("PackedFloat32Array"):
            return [float(x) for x in text[19:-1].split(",")]
        return {"true": True, "false": False}.get(text) if text in ("true", "false") else float(text)
    car, surfaces, now = {}, {}, None
    for line in open(path):
        if line.startswith("["):
            m = re.match(r'\[sub_resource .*id="(\w+)"', line)
            now = surfaces.setdefault(m[1], {}) if m else car if line.startswith("[resource]") else {}
        elif " = " in line and now is not None:
            k, v = line.strip().split(" = ", 1)
            if k not in ("script", "resource_name", "Surfaces"):
                now[k] = value(v)
    order = "tarmac tarmac2 gravel gravel2 water water2 dirt dirt2 tunnel tunnel2 snow snow2 wet wet2".split()
    return dict(car, Surfaces=[surfaces[s] for s in order])


def main():
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("--three", required=True, help="the folder of the three package")
    a.add_argument("--rally", action="store_true", help="build the time rally instead of the race")
    a = a.parse_args()
    game = RALLY if a.rally else RACE
    out = lambda *p: os.path.join(a.out, *p)
    for d in ("js", "lib", "data", "fonts"):
        os.makedirs(out(d), exist_ok=True)
    shutil.copy(os.path.join(HERE, game["page"]), out("index.html"))
    for f in game["styles"]:
        shutil.copy(os.path.join(HERE, f), out(f))
    rally_only = ("rally-main.js", "rally.js", "course.js", "announcer.js")
    for f in os.listdir(os.path.join(HERE, "js")):
        if f != "main.js" if a.rally else f not in rally_only:
            shutil.copy(os.path.join(HERE, "js", f), out("js", f))
    for f in ("three.module.js", "three.core.js"):
        shutil.copy(os.path.join(a.three, "build", f), out("lib", f))
    # The loader's own imports, without an import map.
    for src, name in (("loaders/GLTFLoader.js", "GLTFLoader.js"), ("utils/BufferGeometryUtils.js", "BufferGeometryUtils.js"), ("utils/SkeletonUtils.js", "SkeletonUtils.js")):
        text = open(os.path.join(a.three, "examples/jsm", src)).read()
        text = re.sub(r"from '\.\./utils/", "from './", text).replace("from 'three'", "from './three.module.js'")
        open(out("lib", name), "w").write(text)
    fonts = os.path.join(GODOT, "addons/racing/fonts")
    shutil.copy(os.path.join(fonts, "BarlowCondensed-ExtraBold.ttf"), out("fonts", "BarlowCondensed-ExtraBold.ttf"))
    shutil.copy(os.path.join(fonts, "OFL.txt"), out("fonts", "OFL.txt"))

    level = os.path.join(GODOT, "levels/cedar_pass")
    data = json.load(open(os.path.join(level, "level.json")))
    g, blob = read_glb(os.path.join(level, "level.glb"))
    data["ground"], data["walls"] = physics(g, blob)
    data["tuning"] = tuning(os.path.join(GODOT, "addons/slide_car/tuning/awd.tres"))
    for group in data["planting"]:
        group["at"] = [round(x, 3) for x in group["at"]]
    json.dump(data, open(out("data/level.json"), "w"), separators=(",", ":"))
    write_glb(g, blob, out("data/level.glb"), lambda n: not n.startswith(("drive_", "stop_")))
    write_glb(*read_glb(os.path.join(level, "plants.glb")), out("data/plants.glb"))
    shutil.copy(os.path.join(level, "sky.jpg"), out("data/sky.jpg"))
    for name in game["models"]:
        write_glb(*read_glb(os.path.join(GODOT, "cars", name + ".glb")), out(f"data/{name}.glb"))
    size = sum(os.path.getsize(out("data", f)) for f in os.listdir(out("data")) if f != "sky.jpg")
    if a.rally:                                     # MP3, because not every browser plays OGG
        sounds = os.path.join(GODOT, "addons/time_rally/sounds")
        os.makedirs(out("sounds"), exist_ok=True)
        for f in sorted(os.listdir(sounds)):
            if f.endswith(".ogg"):
                to = out("sounds", f[:-4] + ".mp3")
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(sounds, f), "-q:a", "5", to], check=True)
                size += os.path.getsize(to)
    main = out("js", game["main"])
    text = open(main).read()
    open(main, "w").write(text.replace("const all = BYTES;", f"const all = {size};"))      # for the loading bar
    print("in all", round(sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(a.out) for f in fs) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
