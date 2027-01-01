"""Turns a customizable toybox character into a driver.

    python3 avatar.py avatars/ren.json TOYBOX OUTDIR

TOYBOX is a checkout of sector-c/toybox-assets. The recipe picks a body, head shape, face, hair and race suit. Two files come out:

- NAME.glb, the whole character with its skeleton and its Idle and Walk clips, for menus and results
- NAME_driver.glb, the same character sitting with both hands on the wheel, as one still mesh for a car's seat

The seated figure follows crew.py's rules: origin at the hips, facing +Z, at most crew.HEIGHT from there to the top of the hair
and crew.DEPTH below them.
Needs numpy and pillow. Blender is not needed.
"""
import io
import json
import math
import os
import struct
import sys
import tempfile

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

import crew

sys.dont_write_bytecode = True      # keeps the toybox checkout clean
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "barlowcondensed", "BarlowCondensed-ExtraBold.ttf")
ATLAS = 1024                        # the toybox BodyArt layout, which every body shares
SWATCHES = (28, 92)                 # an unused corner of that layout, where the hair colors go
SEAT_LEAN = math.radians(4)         # how far the back leans away from the wheel
GRIP = 1.05                         # hands on the wheel, in radians either side of the top: about ten to two
REACH = .94                         # the arms stay this much short of straight
MAX_WIDTH = .60                     # elbow to elbow, so a broad figure clears the door and the other seat
KNEE = ("Shin", "Foot", "Toe")      # left out of the car: nobody sees them, and a van's seat is too near its nose for them


# ---- GLB reading and writing

def pack(g, buf):
    buf.extend(b"\0"*(-len(buf) % 4))
    g["buffers"] = [{"byteLength": len(buf)}]
    j = json.dumps(g, separators=(",", ":")).encode()
    j += b" "*(-len(j) % 4)
    return struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(buf)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(buf), b"BIN\0") + bytes(buf)


def compact(g, buf):
    """Drops the meshes, pictures and numbers that nothing points at any more."""
    keep_a = {i for m in g["meshes"] for p in m["primitives"] for i in (*p["attributes"].values(), p["indices"])}
    keep_a |= {s["inverseBindMatrices"] for s in g.get("skins", [])}
    keep_a |= {s[k] for a in g.get("animations", []) for s in a["samplers"] for k in ("input", "output")}
    order = sorted(keep_a)
    new, views = bytearray(), []

    def move(view):
        v = dict(g["bufferViews"][view])
        new.extend(b"\0"*(-len(new) % 4))
        at = v.get("byteOffset", 0)
        v["byteOffset"] = len(new)
        new.extend(buf[at:at + v["byteLength"]])
        views.append(v)
        return len(views) - 1
    moved = {}
    accessors = []
    for i in order:
        a = dict(g["accessors"][i])
        if a["bufferView"] not in moved:
            moved[a["bufferView"]] = move(a["bufferView"])
        a["bufferView"] = moved[a["bufferView"]]
        accessors.append(a)
    at = {old: k for k, old in enumerate(order)}
    for m in g["meshes"]:
        for p in m["primitives"]:
            p["attributes"] = {k: at[i] for k, i in p["attributes"].items()}
            p["indices"] = at[p["indices"]]
    for s in g.get("skins", []):
        s["inverseBindMatrices"] = at[s["inverseBindMatrices"]]
    for a in g.get("animations", []):
        for s in a["samplers"]:
            s["input"], s["output"] = at[s["input"]], at[s["output"]]
    for im in g["images"]:
        im["bufferView"] = move(im["bufferView"])
    g["accessors"], g["bufferViews"] = accessors, views
    return g, new


def paint_only(g, buf, atlas, add_view):
    """One picture and one material for the whole figure, sampled without blur."""
    png = io.BytesIO()
    atlas.save(png, format="PNG", optimize=True)
    g["images"] = [{"bufferView": add_view(g, buf, png.getvalue()), "mimeType": "image/png", "name": "avatar"}]
    g["samplers"] = [{"magFilter": 9728, "minFilter": 9986, "wrapS": 33071, "wrapT": 33071}]
    g["textures"] = [{"source": 0, "sampler": 0}]
    g["materials"] = [{"name": "avatar", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": .85}}]


# ---- Race suit

def suit(face, at, skin, c, hair):
    """Paints the face and suit on one picture. The boxes are the islands in the toybox's body-art-uv-guide.png."""
    im = Image.new("RGB", (ATLAS, ATLAS), skin)
    im.paste(face, at, face)
    d = ImageDraw.Draw(im)
    main, side, accent, gloves, boots = (c[k] for k in ("main", "side", "accent", "gloves", "boots"))
    dark = tuple(int(v*.72) for v in ImageColor.getrgb(main))

    # Torso: the back is centred on x 207, the front on 483. The wrap runs over the seam at 573 and 20.
    d.rectangle((20, 31, 574, 461), fill=main)
    for x0, x1 in ((20, 123), (290, 393)):
        d.rectangle((x0, 212, x1, 461), fill=side)
    d.rectangle((20, 31, 574, 46), fill=accent)                 # collar
    d.rectangle((20, 400, 574, 418), fill=accent)               # belt
    d.rectangle((481, 46, 485, 460), fill=dark)                 # zip
    for x0, x1 in ((123, 290), (393, 574)):                     # yoke
        d.rectangle((x0, 84, x1, 104), fill=side)
        d.rectangle((x0, 104, x1, 110), fill=accent)

    def word(text, centre, width, height, fill):
        size = height
        while size > 8 and ImageFont.truetype(FONT, size).getlength(text) > width:
            size -= 1
        d.text(centre, text, font=ImageFont.truetype(FONT, size), fill=fill, anchor="mm")
    word(c.get("name", ""), (207, 160), 150, 72, side)
    d.rectangle((491, 140, 545, 164), fill=accent)
    word(c.get("patch", "RALLYTIME"), (518, 152), 48, 22, main)

    for x0, x1 in ((593, 789), (808, 1004)):                    # arms, shoulder at the top
        d.rectangle((x0, 225, x1, 656), fill=main)
        d.rectangle((x0, 225, x1, 292), fill=side)
        d.rectangle((x0, 292, x1, 302), fill=accent)
        d.rectangle((x0, 552, x1, 656), fill=gloves)
        d.rectangle((x0, 540, x1, 552), fill=accent)
    d.rectangle((836, 705, 996, 753), fill=gloves)              # hand tips
    for x0, x1 in ((20, 287), (307, 574)):                      # legs
        d.rectangle((x0, 491, x1, 973), fill=main)
        d.rectangle((x0, 846, x1, 973), fill=boots)
        d.rectangle((x0, 838, x1, 846), fill=accent)
    for x0, x1 in ((98, 130), (464, 496)):                      # stripe down the outside of each leg
        d.rectangle((x0, 491, x1, 838), fill=side)
    d.rectangle((672, 712, 834, 746), fill=boots)               # soles
    for i, rgb in enumerate(hair):
        d.rectangle((SWATCHES[0] + 20*i, SWATCHES[1], SWATCHES[0] + 20*i + 19, SWATCHES[1] + 19), fill=rgb)
    return im


def swatch(i):
    return ((SWATCHES[0] + 20*i + 10)/ATLAS, (SWATCHES[1] + 10)/ATLAS)


def to_srgb(rgb):
    return tuple(round(255*(12.92*v if v <= .0031308 else 1.055*v**(1/2.4) - .055)) for v in rgb)


def to_linear(color):
    return tuple(v/12.92 if v <= .04045 else ((v + .055)/1.055)**2.4 for v in (x/255 for x in ImageColor.getrgb(color)))


# ---- The character

def dress(recipe, toybox):
    """Head shape, face, hair and suit on the chosen body. Returns the GLB's parts, still rigged."""
    parts = os.path.join(toybox, "_Modular", "Character-Parts", "Prototype")
    for p in (parts, os.path.join(parts, "Attachments")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import assemble
    import fit
    body = recipe["body"]
    if "Child" in body or "Teen" in body:
        raise SystemExit(f"{body}: the suit is only fitted to the adult bodies.")
    hair = recipe.get("hair", {})
    with tempfile.TemporaryDirectory() as tmp:
        shaped, whole = os.path.join(tmp, "shaped.glb"), os.path.join(tmp, "whole.glb")
        config = {"shape": recipe.get("shape", {}), "face": recipe["face"]}
        assemble.assemble(os.path.join(toybox, "_Modular", "Character-Bases", body, "model.glb"), config, shaped)
        fit.fit(shaped, whole, hair.get("style", "none"), hair.get("facial", "none"), to_linear(hair.get("color", "#3a2a20")),
                hair.get("sideburns", "none"), hair.get("flip", False))
        _, g, buf = assemble.read_glb(whole)

    used, tones = [], []
    for m in g["meshes"][1:]:
        for p in m["primitives"]:
            used.append(p["material"])
            tones.append(to_srgb(g["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorFactor"][:3]))
    front = g["meshes"][0]["primitives"][1]                     # assemble.py keeps the face's own triangles apart
    uv = assemble.view(g, buf, front["attributes"]["TEXCOORD_1"])[assemble.view(g, buf, front["indices"]).ravel()]*ATLAS
    lo, hi = uv.min(0).round().astype(int), uv.max(0).round().astype(int)
    face = assemble.face_art(recipe["face"]).resize(tuple(int(v) for v in hi - lo), Image.Resampling.NEAREST)
    atlas = suit(face, tuple(int(v) for v in lo), recipe.get("skin", "#e6b48c"), recipe["suit"], tones)
    paint_only(g, buf, atlas, assemble.add_view)

    skinned = g["meshes"][0]
    for p in skinned["primitives"]:                             # the suit is drawn in the second set of coordinates, so make it the only one
        p["attributes"]["TEXCOORD_0"] = p["attributes"].pop("TEXCOORD_1")
        p["material"] = 0
    k = 0
    for m in g["meshes"][1:]:
        for p in m["primitives"]:
            n = g["accessors"][p["attributes"]["POSITION"]]["count"]
            uv = np.tile(np.array(swatch(k), "<f4"), (n, 1))
            g["accessors"].append({"bufferView": assemble.add_view(g, buf, uv.tobytes(), 34962), "componentType": 5126, "count": n, "type": "VEC2"})
            p["attributes"]["TEXCOORD_0"], p["material"] = len(g["accessors"]) - 1, 0
            k += 1
    return g, buf, assemble


# ---- The driving pose

def turn(axis, a):
    x, y, z = np.array(axis, float)/np.linalg.norm(axis)
    k = np.array(((0, -z, y), (z, 0, -x), (-y, x, 0)))
    return np.eye(3) + math.sin(a)*k + (1 - math.cos(a))*k@k


def swing(a, b):
    """The shortest turn that takes direction a to direction b."""
    a, b = a/np.linalg.norm(a), b/np.linalg.norm(b)
    axis = np.cross(a, b)
    s = np.linalg.norm(axis)
    return np.eye(3) if s < 1e-9 else turn(axis, math.atan2(s, a@b))


class Figure:
    def __init__(self, g, buf, view):
        self.g, skin = g, g["skins"][0]
        self.names = [g["nodes"][j]["name"] for j in skin["joints"]]
        inv = view(g, buf, skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        self.bind = np.linalg.inv(inv)
        self.rest = {n: self.bind[i][:3, 3] for i, n in enumerate(self.names)}
        above = {c: i for i, n in enumerate(g["nodes"]) for c in n.get("children", [])}
        name = {j: n for j, n in zip(skin["joints"], self.names)}
        self.parent = {n: name.get(above.get(j)) for j, n in name.items()}
        self.parts = []                     # position, normal, uv, joints, weights, triangles
        for p in g["meshes"][0]["primitives"]:
            a = p["attributes"]
            self.parts.append((*(view(g, buf, a[k]).astype(float) for k in ("POSITION", "NORMAL", "TEXCOORD_0")),
                               view(g, buf, a["JOINTS_0"]).astype(int), view(g, buf, a["WEIGHTS_0"]).astype(float), view(g, buf, p["indices"]).reshape(-1, 3).astype(int)))
        head = self.names.index("Head")
        for m in g["meshes"][1:]:           # hair is stored in the head's own space
            for p in m["primitives"]:
                v, n, uv = (view(g, buf, p["attributes"][k]).astype(float) for k in ("POSITION", "NORMAL", "TEXCOORD_0"))
                B = self.bind[head]
                joints = np.zeros((len(v), 4), int) + head
                self.parts.append((v@B[:3, :3].T + B[:3, 3], n@B[:3, :3].T, uv, joints, np.tile((1., 0, 0, 0), (len(v), 1)), view(g, buf, p["indices"]).reshape(-1, 3).astype(int)))

    def solve(self, turns, moved):
        """Each joint's turn in the character's own axes. A joint without one follows its parent."""
        R, at = {}, {}

        def place(n):
            if n in R:
                return
            up = self.parent[n]
            if up is None:
                R[n], at[n] = turns.get(n, np.eye(3)), self.rest[n]
            else:
                place(up)
                R[n] = turns.get(n, R[up])
                at[n] = moved.get(n, at[up] + R[up]@(self.rest[n] - self.rest[up]))
        for n in self.names:
            place(n)
        return R, at

    def skinned(self, R, at, stretch):
        """Moves every vertex. stretch maps a joint to how much longer its bone gets."""
        M = []
        for n in self.names:
            S = np.eye(3)
            if n in stretch:
                k, axis = stretch[n]
                S += (k - 1)*np.outer(axis, axis)
            M.append((R[n]@S, R[n]))
        out = []
        for v, n, uv, j, w, f in self.parts:
            p, q = np.zeros_like(v), np.zeros_like(n)
            for i, name in enumerate(self.names):
                share = (w*(j == i)).sum(1)[:, None]
                p += share*((v - self.rest[name])@M[i][0].T + at[name])
                q += share*(n@M[i][1].T)
            out.append((p, q/np.linalg.norm(q, axis=1)[:, None], uv, j, w, f))
        return out


def sit(fig, shrink=1):
    """Hands at ten to two on crew.py's wheel, thighs forward, eyes ahead. Returns one mesh in metres from the hips."""
    hip = (fig.rest["Thigh.L"] + fig.rest["Thigh.R"])/2
    top = max(p[0][:, 1].max() for p in fig.parts)
    scale = min(1, (crew.HEIGHT - .005)/(top - hip[1]))*shrink
    back = turn((1, 0, 0), -SEAT_LEAN)
    turns = {n: back for n in ("Pelvis", "Jacket", "Spine", "Chest", "Clavicle.L", "Clavicle.R")}
    turns |= {"Neck": np.eye(3), "Head": np.eye(3)}
    for s in "LR":
        turns["Thigh." + s] = turn((1, 0, 0), -math.radians(82))
        for n in KNEE:
            turns[f"{n}.{s}"] = np.eye(3)
    _, at = fig.solve(turns, {})
    origin = (at["Thigh.L"] + at["Thigh.R"])/2
    moved, stretch = {}, {}
    for s, side in (("L", 1), ("R", -1)):
        a, b, c = (fig.rest[n + s] for n in ("UpperArm.", "Forearm.", "Hand."))
        up, low = np.linalg.norm(b - a), np.linalg.norm(c - b)
        rim = crew.rim(side*GRIP)
        shoulder = at["UpperArm." + s]
        palm = .045                                             # the wrist stops this far short of the rim
        want = origin + np.array(rim)/scale
        aim = want - shoulder
        wrist = want - aim/np.linalg.norm(aim)*palm/scale
        d = np.linalg.norm(wrist - shoulder)
        k = max(1, d/(REACH*(up + low)))                        # short arms are lengthened a little, which a seated figure hides
        up, low = up*k, low*k
        along = (wrist - shoulder)/d
        out = (up*up - low*low + d*d)/(2*d)
        bend = np.array((side*.55, -1, 0))                      # elbows hang down and a little outward
        bend -= along*(bend@along)
        elbow = shoulder + along*out + bend/np.linalg.norm(bend)*math.sqrt(max(up*up - out*out, 0))
        turns["UpperArm." + s] = swing(b - a, elbow - shoulder)
        turns["Forearm." + s] = swing(c - b, wrist - elbow)
        turns["Hand." + s] = turns["Forearm." + s]
        moved["Forearm." + s], moved["Hand." + s] = elbow, wrist
        stretch["UpperArm." + s] = (k, (b - a)/np.linalg.norm(b - a))
        stretch["Forearm." + s] = (k, (c - b)/np.linalg.norm(c - b))
    R, at = fig.solve(turns, moved)
    hidden = [i for i, n in enumerate(fig.names) if n.split(".")[0] in KNEE]
    V, N, U, F, n = [], [], [], [], 0
    for p, q, uv, j, w, f in fig.skinned(R, at, stretch):
        below = (w*np.isin(j, hidden)).sum(1) > .5
        f = f[~below[f].any(1)]
        used, f = np.unique(f, return_inverse=True)
        V.append((p[used] - origin)*scale); N.append(q[used]); U.append(uv[used]); F.append(f.reshape(-1, 3) + n)
        n += len(used)
    V = np.concatenate(V)
    V[:, 1] = np.maximum(V[:, 1], -crew.DEPTH)                  # sits flat, or it would go through the floor of a low car
    wide = np.ptp(V[:, 0])
    if wide > MAX_WIDTH + .005:
        return sit(fig, shrink*MAX_WIDTH/wide)
    return V, np.concatenate(N), np.concatenate(U), np.concatenate(F), scale, k


def still(name, V, N, U, F, atlas_png):
    """A GLB with one mesh, one material and no skeleton."""
    g = {"asset": {"version": "2.0", "generator": "carkit avatar.py"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
         "accessors": [], "bufferViews": [], "meshes": []}
    buf = bytearray()

    def view(data, target=None):
        buf.extend(b"\0"*(-len(buf) % 4))
        g["bufferViews"].append({"buffer": 0, "byteOffset": len(buf), "byteLength": len(data)} | ({"target": target} if target else {}))
        buf.extend(data)
        return len(g["bufferViews"]) - 1

    def accessor(a, kind, code, target, ends=False):
        g["accessors"].append({"bufferView": view(a.tobytes(), target), "componentType": code, "count": len(a), "type": kind} |
                              ({"min": a.min(0).tolist(), "max": a.max(0).tolist()} if ends else {}))
        return len(g["accessors"]) - 1
    attributes = {"POSITION": accessor(V.astype("<f4"), "VEC3", 5126, 34962, True), "NORMAL": accessor(N.astype("<f4"), "VEC3", 5126, 34962),
                  "TEXCOORD_0": accessor(U.astype("<f4"), "VEC2", 5126, 34962)}
    g["meshes"] = [{"name": name, "primitives": [{"attributes": attributes, "indices": accessor(F.astype("<u2").reshape(-1), "SCALAR", 5123, 34963), "material": 0}]}]
    paint_only(g, buf, atlas_png, lambda g, b, data: view(data))
    return pack(g, buf)


def main(recipe_path, toybox, out):
    with open(recipe_path) as f:
        recipe = json.load(f)
    name = os.path.splitext(os.path.basename(recipe_path))[0]
    os.makedirs(out, exist_ok=True)
    g, buf, assemble = dress(recipe, toybox)
    fig = Figure(g, buf, assemble.view)
    im = g["bufferViews"][g["images"][0]["bufferView"]]
    atlas = Image.open(io.BytesIO(buf[im["byteOffset"]:im["byteOffset"] + im["byteLength"]])).convert("RGB")
    V, N, U, F, scale, stretch = sit(fig)
    g, buf = compact(g, buf)
    for end, data in (("", pack(g, buf)), ("_driver", still(name + "_driver", V, N, U, F, atlas.resize((512, 512), Image.Resampling.NEAREST)))):
        with open(os.path.join(out, name + end + ".glb"), "wb") as f:
            f.write(data)
    print(f"{name}: {len(F)} triangles seated, {V[:, 1].max():.3f} m above the hips, {np.ptp(V[:, 0]):.2f} m wide, scaled to {scale:.0%}, arms {stretch - 1:.0%} longer")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
