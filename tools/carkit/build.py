"""python3 build.py cars/NAME.py OUTDIR [--atlas 1024] [--no-render] [--final] [--plain [COLOR]] [--paint TYPE] [--trim NAME] [--list]

Writes NAME.glb, NAME.json (anchors and budgets), NAME_livery.png and, unless told not to,
NAME_sheet.png with four paint views, the wireframe and the detail levels. Exits 1 if a check fails.
--plain builds the same car with no livery graphics or lettering, in COLOR (#rrggbb or r,g,b) or, without one,
the car's own base color. Its files end in _plain, so both versions can sit in one OUTDIR.
--paint picks the finish in place of SPEC["paint"]: standard, solid, metallic, pearl or matte (see paintlut.py).
Any finish but standard also writes NAME_paint.png and NAME_paint.tres, the table the game's paint shader reads.
--trim builds one trim of the car: rally (the default, files without a suffix), stock, a tuned preset or one of SPEC["trims"].
Its files end in _TRIM. --list prints the car's slots, their options and its trims, and builds nothing.
"""
import argparse
import importlib.util
import json
import math
from collections import defaultdict
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carkit
import crew
import paintlut
from paint import RIMS, VINYLS, EmblemError, FontError, Painter, vinyl

# Polygon budgets, a little wider than the range measured on the eight original cars.
BUDGET = {"body_lod0": (1100, 1900), "body_lod1": (380, 1070), "body_lod2": (150, 460), "body_lod3": (18, 35),
          "wheel_lod0": (80, 130)}


def to_blender(p):
    return (-p[0], -p[2], p[1])      # the car faces -Y, which glTF export turns into +Z


def material(name, image=None, color=None, rough=.35, alpha=1, coat=0.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    if image:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = image
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if emit:
            m.node_tree.links.new(t.outputs["Color"], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = emit
    if color:
        b.inputs["Base Color"].default_value = (*color, 1)
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    return m


def paint_preview(image, lut, sun, strength):
    """The body material for the preview sheet when the car's paint reads a table, as the game's shader does.
    Cycles gives a material no light direction, so the one sun's direction goes in as a constant. The table's part
    therefore ignores shadows; the clear coat, the sky and the base color are lit by Cycles as usual."""
    m = bpy.data.materials.new("paint_table")
    m.use_backface_culling = True
    nt, L = m.node_tree, Vector(sun).normalized()
    N, link = nt.nodes.new, nt.links.new
    b = nt.nodes["Principled BSDF"]
    rows, size, width = lut.size[1], paintlut.SIZE, paintlut.WIDTH

    def math_(op, a, c=None, clamp=False):
        n = N("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                link(v, n.inputs[i])
        return n.outputs[0]

    def vec(op, a, c=None):
        n = N("ShaderNodeVectorMath")
        n.operation = op
        for i, v in enumerate((a, c)):
            if v is None:
                continue
            if isinstance(v, (tuple, Vector)):
                n.inputs[i].default_value = tuple(v)
            else:
                link(v, n.inputs[i])
        return n.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def texel(u, row, nearest=False):
        """Sample the table at u (0 to 1 across texel centres, or a texel index with nearest) and a row index."""
        uv = N("ShaderNodeCombineXYZ")
        link(u, uv.inputs[0]) if not isinstance(u, (int, float)) else setattr(uv.inputs[0], "default_value", u)
        link(math_("SUBTRACT", 1, math_("DIVIDE", math_("ADD", row, .5), rows)), uv.inputs[1])
        t = N("ShaderNodeTexImage")
        t.image, t.interpolation, t.extension = lut, "Closest" if nearest else "Linear", "EXTEND"
        link(uv.outputs[0], t.inputs[0])
        return t

    tex = N("ShaderNodeTexImage")
    tex.image = image
    geo = N("ShaderNodeNewGeometry")
    layer = math_("ROUND", math_("MULTIPLY", math_("SUBTRACT", 1, tex.outputs["Alpha"]), 4))
    layer = math_("MINIMUM", math_("MAXIMUM", layer, 0), 3)
    nv = math_("MAXIMUM", vec("DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"]), 0)
    nl = math_("MAXIMUM", vec("DOT_PRODUCT", geo.outputs["Normal"], L), 0)
    h = vec("NORMALIZE", vec("ADD", geo.outputs["Incoming"], L))
    nh = math_("MINIMUM", math_("MAXIMUM", vec("DOT_PRODUCT", geo.outputs["Normal"], h), 0), 1)
    s = math_("SQRT", math_("SUBTRACT", 1, math_("MULTIPLY", nh, nh)))
    hl = math_("MAXIMUM", vec("DOT_PRODUCT", h, L), 0)
    across = lambda x: math_("DIVIDE", math_("ADD", math_("MULTIPLY", x, width - 1), .5), width)
    refl = texel(across(s), math_("ADD", math_("MULTIPLY", layer, size), math_("MULTIPLY", hl, size - 1)))
    scat = texel(across(nv), math_("ADD", layer, 4*size))
    p0 = texel(math_("DIVIDE", math_("ADD", layer, .5), width), 4*size + 4, True)
    p1 = texel(math_("DIVIDE", math_("ADD", layer, 4.5), width), 4*size + 4, True)
    sep, sep1 = N("ShaderNodeSeparateColor"), N("ShaderNodeSeparateColor")
    link(p0.outputs["Color"], sep.inputs[0])
    link(p1.outputs["Color"], sep1.inputs[0])
    value = vec("DIVIDE", refl.outputs["Color"], math_("MAXIMUM", refl.outputs["Alpha"], 1/255))
    mix = N("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (1, 1, 1, 1)
    link(sep.outputs[2], mix.inputs["Factor"])
    link(tex.outputs["Color"], mix.inputs["B"])
    glow = vec("MULTIPLY", vec("MULTIPLY", value, mix.outputs["Result"]), math_("MULTIPLY", nl, strength*math.pi))
    base = N("ShaderNodeMix")
    base.data_type, base.blend_type = "RGBA", "MULTIPLY"
    base.inputs["Factor"].default_value = 1
    link(tex.outputs["Color"], base.inputs["A"])
    link(scat.outputs["Color"], base.inputs["B"])
    link(base.outputs["Result"], b.inputs["Base Color"])
    link(sep.outputs[0], b.inputs["Coat Weight"])
    link(sep.outputs[1], b.inputs["Coat Roughness"])
    link(sep1.outputs[0], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = .25
    link(glow, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1
    return m


def make(name, mesh, atlas, spec, mats, smooth=38):
    index, verts, faces, uvs = {}, [], [], []
    for part, sheet, pts in mesh.faces:
        ids = []
        for p in pts:
            k = tuple(np.round(p*2048).astype(int))      # the original's own vertex grid, about half a millimetre
            if k not in index:
                index[k] = len(verts)
                verts.append(to_blender(p))
            ids.append(index[k])
        if len(set(ids)) < 3:
            continue
        faces.append(ids[::-1])                          # author space is left-handed
        uvs.append([atlas.uv(sheet, p, spec["wheel_radius"]) for p in pts][::-1])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="UVMap")
    for poly, uv in zip(me.polygons, uvs):
        for li, c in zip(poly.loop_indices, uv):
            layer.data[li].uv = c
    if me.validate(verbose=True):
        print(f"FAIL {name} had invalid faces, which Blender removed")
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(smooth))
    key = lambda p: index.get(tuple(np.round(p*2048).astype(int)))
    hard = {frozenset((key(a), key(c))) for a, c in mesh.hard}
    sharp = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
    for e in me.edges:
        if frozenset(e.vertices) in hard:
            sharp.data[e.index].value = True
    me["hard"] = sum(d.value for d in sharp.data)/max(1, len(me.edges))
    me["edges"] = len(me.edges)
    kind = carkit.base_of(name.split("_lod")[0])
    me.materials.append(mats.get(kind, mats["paint"]))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if kind == "body":       # big panels decide the shading, so small bevels do not smear across them
        w = ob.modifiers.new("weighted", "WEIGHTED_NORMAL")
        w.keep_sharp, w.weight = True, 80
    return ob


# ---------------------------------------------------------------- checks
def level0(meshes, kinds=("body", "lamps_head", "lamps_brake", "glass", "interior")):
    """The level 0 nodes of these kinds, the car's own and its parts'."""
    return [n for n in sorted(carkit.meshes_of(meshes)) if n.endswith("_lod0") and carkit.base_of(n[:-5]) in kinds]


def floating(meshes, tolerance=.006):
    """Centres of the parts of level 0 that touch nothing leading back to the body shell. Mudflaps, stems and lamps belong to it.

    Each option of a slot must hold on by itself: it may touch the car, or pieces of the same option, never another option.
    Returns (centre, "slot/option" or None) pairs."""
    names = level0(meshes)
    rows = [(f[2], carkit.base_of(n[:-5]) in ("glass", "interior"), carkit.part_of(n[:-5])) for n in names for f in meshes[n].faces]
    faces = [r[0] for r in rows]
    owner = list(range(len(faces)))
    def find(i):
        while owner[i] != i:
            owner[i] = owner[owner[i]]
            i = owner[i]
        return i
    at = {}
    for i, q in enumerate(faces):                      # faces that share a corner are one part, inside one option
        for p in q:
            k = (tuple(np.round(p, 4)), rows[i][2])
            owner[find(i)] = find(at.setdefault(k, i))
    parts = defaultdict(list)
    for i in range(len(faces)):
        parts[find(i)].append(i)
    trees = []
    for group in parts.values():
        v, f = [], []
        for q in (faces[i] for i in group):
            f.append(tuple(range(len(v), len(v) + len(q))))
            v += [tuple(p) for p in q]
        a = np.array(v)
        trees.append((BVHTree.FromPolygons(v, f), a, a.min(0) - tolerance, a.max(0) + tolerance, len(group),
                      all(rows[i][1] for i in group), rows[group[0]][2]))
    def touch(a, b):
        if a[6] is not None and b[6] is not None and a[6] != b[6]:
            return False
        if (a[2] > b[3]).any() or (b[2] > a[3]).any():
            return False
        if a[0].overlap(b[0]):
            return True
        return any(q[0].find_nearest(Vector(p), tolerance)[0] is not None for p_, q in ((a, b), (b, a)) for p in p_[1])
    left = sorted(trees, key=lambda t: (t[6] is not None, -t[4]))
    queue = [left.pop(0)]
    while queue:
        near = queue.pop()
        hit = [t for t in left if touch(near, t)]
        left = [t for t in left if not any(t is h for h in hit)]
        queue += hit
    return [(np.round((t[2] + t[3])/2, 2).tolist(), "/".join(t[6]) if t[6] else None) for t in left if not t[5]]


def checks(spec, meshes, ride=0.0, every=None, stock=False):
    """every: the car with all options of every slot, to check that each option holds on to the bare car by itself.
    stock: a trim without its rally parts, which may come in under the originals' polygon budget."""
    out = []
    def say(ok, text):
        out.append((bool(ok), text))
    nodes = carkit.meshes_of(meshes)
    for k, (lo, hi) in BUDGET.items():
        kind, lv = k.split("_lod")
        n = sum(len(m.faces) for name, m in nodes.items() if carkit.base_of(name.split("_lod")[0]) == kind and name.endswith(f"_lod{lv}"))
        low = lo if not stock or kind != "body" else int(lo*.7)
        say(low <= n <= hi, f"{k}: {n} polygons with its parts, range {low} to {hi}")
    skin = [f for n in level0(meshes) for f in meshes[n].faces]   # lamps too: without them, rays see into their rims
    body = [f for n in level0(meshes, ("body",)) for f in meshes[n].faces]
    P = np.concatenate([np.array(f[2]) for f in body])
    size = P.max(0) - P.min(0)
    say(abs(size[0] - spec["width"]) < .25, f"width {size[0]:.3f} m with mirrors, spec {spec['width']}")
    say(abs(size[2] - (spec['length'][1] - spec['length'][0])) < .35, f"length {size[2]:.3f} m")
    say(abs(P[:, 1].max() - ride - spec["height"]) < .25, f"height {P[:, 1].max():.3f} m, spec {spec['height']}" + (f" and {ride*100:g} cm of ride" if ride else ""))
    x = spec["track"]/2 + spec["wheel_width"]/2
    say(x < spec["width"]/2 + .02, f"tyre face at {x:.3f} m, body side at {spec['width']/2:.3f} m")
    say(spec["arch_radius"] > spec["wheel_radius"]*1.15, f"arch radius {spec['arch_radius']} clears wheel radius {spec['wheel_radius']}")
    # Rays from outside must meet the front of a face. A back face means a hole or a flipped polygon.
    v, f = [], []
    for _, _, pts in skin:
        f.append(tuple(range(len(v), len(v) + len(pts))))
        v += [tuple(p) for p in pts]
    tree = BVHTree.FromPolygons(v, f)
    rng, bad, hits = np.random.default_rng(1), [], 0
    for _ in range(60000):                             # fewer make the share swing by a tenth of a percent between builds
        a, e = rng.uniform(0, 2*math.pi), rng.uniform(.03, 1.3)
        d = np.array((math.cos(a)*math.cos(e), math.sin(e), math.sin(a)*math.cos(e)))
        t = P.min(0) + rng.random(3)*size
        loc, n, i, _ = tree.ray_cast(Vector(t + d*12), Vector(-d))
        if loc is None:
            continue
        hits += 1
        if np.dot(carkit.newell(skin[i][2]), d) < 0:
            bad.append((np.round(loc, 2), skin[i][0], skin[i][1]))
    share = len(bad)/max(hits, 1)
    say(share < .004, f"{share:.2%} of {hits} outside rays hit the back of a face" + (f", e.g. {[(b[0].tolist(), *b[1:]) for b in bad[:6]]}" if bad else ""))
    # A figure in either seat, helmet to elbows, must stay under the roof and behind the glass.
    v, f = [], []
    for _, _, pts in body + meshes["glass_lod0"].faces:
        f.append(tuple(range(len(v), len(v) + len(pts))))
        v += [tuple(p) for p in pts]
    shell, gap, where = BVHTree.FromPolygons(v, f), 9, None
    for name, hip in carkit.seats(spec, ride).items():
        for p in {tuple(p + hip) for face in crew.figure(name[5:], 0).faces for p in face[2]}:
            for d in ((0, 1, 0), (1, 0, 0), (-1, 0, 0)):
                t = shell.ray_cast(Vector(p), Vector(d))[3]
                if (t or 0) < gap:
                    gap, where = t or 0, np.round(p, 2).tolist()
    say(gap > .01, f"seated figures clear the cabin by {gap*1000:.0f} mm" + ("" if gap > .01 else f", closest at {where}"))
    # Below the seats, the floor pan must leave room for a figure's hips and thighs.
    room = 9
    for hip in carkit.seats(spec, ride).values():
        for dx in np.linspace(-.2, .2, 9):
            for dz in np.linspace(-.24, .5, 16):
                room = min(room, shell.ray_cast(Vector((hip[0] + dx, hip[1], hip[2] + dz)), Vector((0, -1, 0)))[3] or 9)
    say(room > crew.DEPTH + .005, f"seats are {room*1000:.0f} mm above the floor, a figure needs {crew.DEPTH*1000:.0f}")
    thin = [q for part, _, q in meshes["body_lod0"].faces if np.linalg.norm(carkit.newell(q)) < 2e-6]
    say(len(thin) < 12, f"{len(thin)} sliver polygons")
    loose = floating(meshes)
    say(not loose, "every part is attached to the car" if not loose else f"{len(loose)} parts float free of the car, near {loose[:12]}")
    if every is not None:
        loose = floating(every)
        options = sum(len(o) for o in every["catalog"].values())
        say(not loose, f"each of the {options} part options holds on to the bare car by itself" if not loose else
            f"{len(loose)} pieces of part options float when fitted alone: {sorted({o or 'the car' for _, o in loose})}, near {[c for c, _ in loose[:8]]}")
    return out


# ---------------------------------------------------------------- contact sheet
SUN = (math.radians(42), math.radians(-18), math.radians(-35)), 2.6


def render(spec, obs, path, final, body=None):
    """body: a material to show on the body in place of the exported one, such as paint_preview."""
    sc = bpy.context.scene
    if body is not None:
        for o in obs:
            if o.type == "MESH" and o.name.startswith("body"):
                o.data.materials[0] = body
    sc.render.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples = "CPU", 16 if final else 4
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 4, 8
    W, h = sc.render.resolution_x, sc.render.resolution_y = (960, 560) if final else (640, 374)
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("sky")
    sc.world = w
    nt = w.node_tree
    grad, ramp = nt.nodes.new("ShaderNodeTexGradient"), nt.nodes.new("ShaderNodeValToRGB")
    co, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, math.pi/2, 0)
    nt.links.new(co.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Color"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (.80, .84, .88, 1), (.16, .27, .46, 1)
    nt.nodes["Background"].inputs["Strength"].default_value = .75
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = SUN[1], .03
    sun.rotation_euler = SUN[0]
    sc.collection.objects.link(sun)
    me = bpy.data.meshes.new("ground")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(material("ground", color=(.23, .20, .17), rough=.95))
    sc.collection.objects.link(bpy.data.objects.new("ground", me))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_width = 36
    H, L = spec["height"], spec["length"][1] - spec["length"][0]

    def shot(name, yaw, pitch, dist, level=0, ortho=0.0, at=None):
        for o in obs:
            if o.type == "MESH":
                n = o["lod"] if "lod" in o else int(o.name[-1])
                o.hide_render = n != level
        d = Vector((-math.sin(yaw)*math.cos(pitch), -math.cos(yaw)*math.cos(pitch), math.sin(pitch)))
        target = Vector(at or (0, 0, H*.46))
        cam.location = target + d*dist
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "ORTHO" if ortho else "PERSP"
        cam.data.ortho_scale = ortho or 1
        cam.data.lens = 60
        sc.render.filepath = f"{path}_{name}.png"
        bpy.ops.render.render(write_still=True)
        return Image.open(sc.render.filepath).convert("RGB")

    k = L*1.95
    tiles = [("Front three-quarter", shot("f", .62, .24, k)), ("Rear three-quarter", shot("r", 2.55, .27, k)),
             ("Side", shot("s", math.pi/2, .0, 12, ortho=L*1.12)), ("Front", shot("n", 0, .06, k)), ("Top", shot("t", math.pi/2, 1.45, 12, ortho=L*1.12))]
    clay, edge = material("clay", color=(.55, .57, .58), rough=.8), material("edge", color=(.02, .25, .2), rough=1)
    wires = []
    for o in [o for o in obs if o.type == "MESH" and o.name.endswith("_lod0")]:
        c = o.copy()
        c.data = o.data.copy()
        c.data.materials.clear()
        c.data.materials.append(edge)
        md = c.modifiers.new("w", "WIREFRAME")
        md.thickness, md.use_replace = .006, True
        sc.collection.objects.link(c)
        c["lod"] = 0
        wires.append(c)
        o["mat"] = o.data.materials[0].name
        o.data.materials[0] = clay
    obs2 = list(obs)
    obs.extend(wires)
    tiles.append(("Wireframe", shot("w", .62, .24, k)))
    for c in wires:
        obs.remove(c)
        bpy.data.objects.remove(c)
    for o in obs2:
        if o.get("mat"):
            o.data.materials[0] = bpy.data.materials[o["mat"]]
    for lv in (1, 2, 3):
        tiles.append((f"Level {lv}", shot(f"l{lv}", .62, .24, k, lv)))
    sheet = Image.new("RGB", (W*3, h*3))
    d = ImageDraw.Draw(sheet)
    from PIL import ImageFont
    font = ImageFont.load_default(26)        # labels on the preview sheet only, never on a livery
    for i, (label, im) in enumerate(tiles):
        at = (i % 3*W, i//3*h)
        sheet.paste(im, at)
        d.text((at[0] + 18, at[1] + 14), label, "white", font=font, stroke_width=2, stroke_fill="black")
    sheet.save(f"{path}_sheet.png")
    for n in "f r s n t w l1 l2 l3".split():
        os.remove(f"{path}_{n}.png")


def color(text):
    """#rrggbb, rrggbb or r,g,b."""
    t = text.strip().lstrip("#")
    try:
        c = tuple(int(v) for v in t.split(",")) if "," in t else tuple(int(t[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        c = ()
    if len(c) != 3 or len(t) < 5 or not all(0 <= v <= 255 for v in c):
        raise argparse.ArgumentTypeError(f"{text!r} is not a color: use #rrggbb or r,g,b")
    return c


def resolve_source(source):
    """Keep legacy build command paths working without duplicate car specs."""
    source = Path(source)
    if source.is_file():
        return source
    here = Path(__file__).resolve().parent
    catalog = json.loads((here / "vehicle-identities.json").read_text())
    for key, item in catalog.items():
        legacy = [item["legacySourceFile"], *item.get("sourceAliases", [])]
        if str(source) == key or any(source.resolve() == (here / path).resolve() for path in legacy):
            return here / item["sourceFile"]
    return source


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("car")
    ap.add_argument("out")
    ap.add_argument("--atlas", type=int, default=1024)
    ap.add_argument("--final", action="store_true", help="larger, cleaner preview sheet")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--plain", nargs="?", const=True, type=color, metavar="COLOR",
                    help="no livery graphics or lettering, in COLOR or the car's base color, for traffic cars")
    ap.add_argument("--paint", choices=paintlut.TYPES, help="the paint finish, in place of SPEC['paint']")
    ap.add_argument("--trim", default="rally", help="rally (default), stock, street, sport, track, attack or one of SPEC['trims']")
    ap.add_argument("--list", action="store_true", help="print the slots, options and trims, and build nothing")
    a = ap.parse_args()
    mod = importlib.util.spec_from_file_location("car", resolve_source(a.car))
    car = importlib.util.module_from_spec(mod)
    mod.loader.exec_module(car)
    spec = car.SPEC

    every = carkit.assemble(spec)              # every option of every slot, for the catalog and the fit check
    catalog = every["catalog"]
    try:
        trims = carkit.trims(spec, catalog)
        if a.trim not in trims:
            raise carkit.TrimError(f"no trim {a.trim!r}: the car has {', '.join(trims)}")
        trim = trims[a.trim]
    except carkit.TrimError as e:
        print("FAIL", e)
        sys.exit(1)
    if a.list:
        print(spec["name"])
        for slot, options in catalog.items():
            print(f"  {slot:8} {', '.join(options)}, none")
        print("  rims     car, " + ", ".join(RIMS))
        print("  carbon   " + ", ".join(carkit.CARBON) + ", or any slot")
        print("  vinyl    none, " + ", ".join(VINYLS))
        for name, t in trims.items():
            on = ", ".join(f"{k} {v}" for k, v in t["parts"].items() if v != "none")
            extra = [str(t["paint"]) if t["paint"] != "livery" else "livery", f"rims {t['rims']}"]
            if t["carbon"]:
                extra.append("carbon " + "+".join(t["carbon"]))
            if t["ride"]:
                extra.append(f"ride {t['ride']*100:+g} cm")
            if t["vinyl"] != "none":
                extra.append(f"vinyl {t['vinyl']}")
            print(f"{name:8} {', '.join(extra)}: {on or 'no parts'}")
        sys.exit(0)
    plain = a.plain
    if plain is None and trim["paint"] != "livery":
        plain = True if trim["paint"] == "plain" else trim["paint"]
    os.makedirs(a.out, exist_ok=True)
    suffix = ("" if a.trim == "rally" else "_" + a.trim) + ("_plain" if a.plain else "")
    path = os.path.join(os.path.abspath(a.out), spec.get("asset_stem", spec["name"].lower().replace(" ", "_")) + suffix)

    paint = a.paint or spec.get("paint", "standard")
    try:
        finish = paintlut.finish(paint)
    except paintlut.PaintError as e:
        print("FAIL", e)
        sys.exit(1)
    kind = finish["type"] if finish else "standard"

    meshes = carkit.assemble(spec, trim)
    ride = trim["ride"]
    atlas = carkit.Atlas(spec, a.atlas)
    carbon = {}
    try:
        p = Painter(atlas, swatches=getattr(car, "SWATCHES", None), fonts=spec.get("fonts"), plain=plain, maker=spec.get("maker"))
        car.livery(p)
        if trim["vinyl"] != "none":
            p.body_color() if plain else None
            vinyl(p, spec, trim["vinyl"], trim["vinyl_color"])
        p.trim(meshes["openings"])
        for name in trim["carbon"]:
            if name in carkit.CARBON:
                sheet, outline = carkit.panel_sheet(spec, name)
                carbon[name] = (p.carbon(outline, sheet=sheet), sheet)
        if hasattr(car, "stickers"):
            p.surface = "vinyl"
            car.stickers(p)
            p.surface = "paint"
        if trim["rims"] != "car":
            p.wheel(tyre="", **RIMS[trim["rims"]])
        elif plain and not p.wheel_done:
            p.wheel()
    except (FontError, EmblemError) as e:
        print("FAIL", e)
        sys.exit(1)
    p.finish(spec, layers=finish is not None).save(path + "_livery.png")
    lut = paintlut.table(paint) if finish else None
    if lut is not None:
        lut.save(path + "_paint.png")
        paintlut.godot(lut, path + "_paint.tres")
    carkit.save_report(spec, meshes, path + ".json", ride)
    with open(path + ".json") as f:
        report = json.load(f)
    report["trim"] = {"name": a.trim, **{k: (list(v) if isinstance(v, tuple) else v) for k, v in trim.items()}}
    report["slots"] = catalog
    report["trims"] = list(trims)
    report["paint"] = {"type": kind, "table": os.path.basename(path) + "_paint.tres" if lut is not None else None,
                       "layers": list(paintlut.LAYERS) if lut is not None else None}
    with open(path + ".json", "w") as f:
        json.dump(report, f, indent=1)
    result = checks(spec, meshes, ride, every, stock=all(v in ("none", "stock") for v in trim["parts"].values()))
    used = {k: v for k, v in trim["parts"].items() if v != "none"}
    result.append((True, f"trim {a.trim}: " + (", ".join(f"{k} {v}" for k, v in used.items()) or "no parts") +
                   f", rims {trim['rims']}" + (f", vinyl {trim['vinyl']}" if trim["vinyl"] != "none" else "") + (f", ride {ride*100:+g} cm" if ride else "")))
    for name in trim["carbon"]:
        if name in carkit.CARBON:
            share, sheet = carbon[name]
            result.append((share > .0005, f"carbon {name}: {share:.1%} of the {sheet} sheet" if share > .0005 else
                           f"carbon {name} found no body paint inside its panel: check SPEC['panels']"))
    missing = [where for sheet, where in (("front", "nose"), ("rear", "tail")) if sheet not in p.emblems]
    result.append((not missing, f"{spec.get('maker')} emblem on the nose and the tail" if not missing else
                   f"no {spec.get('maker')} emblem on the {' or the '.join(missing)}: call p.emblem('front', ...) and "
                   "p.emblem('rear', ...) in stickers(p)"))
    loose = sorted(set(p.builtin))
    if plain:
        result.append((not loose, "plain paint in #%02x%02x%02x, no lettering" % p.body_color()))
    else:
        result.append((not loose, f"lettering uses the car's fonts: {', '.join(spec.get('fonts', {})) or 'none named'}" if not loose
                       else f"built-in font on {', '.join(loose)}: name a font in SPEC['fonts']"))
    if lut is not None:
        fin = np.asarray(p.fin)
        share = np.bincount(np.clip(np.round((255 - fin)/64), 0, 3).astype(int).ravel(), minlength=4)/fin.size
        result.append((share[0] > .05, f"{kind} paint, finish map {', '.join(f'{n} {v:.0%}' for n, v in zip(paintlut.LAYERS, share))}"))
    else:
        result.append((True, "standard paint, no table"))
    for ok, text in result:
        print("ok  " if ok else "FAIL", text)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    img = bpy.data.images.load(path + "_livery.png")
    if lut is not None:
        img.alpha_mode = "CHANNEL_PACKED"     # the alpha is the finish map, not transparency
    img.pack()
    mats = {"paint": material("paint", img, rough=.32, coat=.6), "interior": material("interior", img, rough=.9),
            "glass": material("glass", color=(.02, .03, .035), rough=.04, alpha=.5),
            "wheel": material("wheel", img, rough=.6),
            "lamps_head": material("lamps_head", img, rough=.1, emit=.6), "lamps_brake": material("lamps_brake", img, rough=.2, emit=.25)}
    root = bpy.data.objects.new(spec.get("display_name", spec["name"]), None)
    bpy.context.scene.collection.objects.link(root)
    obs, hubs = [], {}
    for name, m in sorted(carkit.meshes_of(meshes).items()):
        if not m.faces or name.startswith("wheel"):
            continue
        o = make(name, m, atlas, spec, mats, 30 if name == "body_lod3" else 38)
        o.parent = root
        obs.append(o)
    wheels = {lv: make(f"wheelmesh{lv}", meshes[f"wheel_lod{lv}"], atlas, spec, {"paint": mats["wheel"]}, 50) for lv in range(3)}
    for name, at in carkit.anchors(spec).items():
        e = bpy.data.objects.new(name, None)
        e.location, e.parent = to_blender(at), root
        bpy.context.scene.collection.objects.link(e)
        for lv, w in wheels.items():
            c = bpy.data.objects.new(f"{name}_lod{lv}", w.data)
            c.parent = e
            if name[-1] == "l":
                c.rotation_euler = (0, 0, math.pi)
            bpy.context.scene.collection.objects.link(c)
            obs.append(c)
    for w in wheels.values():
        bpy.data.objects.remove(w)
    for name, at in carkit.seats(spec, ride).items():
        e = bpy.data.objects.new(name, None)
        e.location, e.parent = to_blender(at), root
        bpy.context.scene.collection.objects.link(e)
    if lut is not None:                       # tells CarVisual which paint table to use when NAME_paint.tres is not beside the GLB
        e = bpy.data.objects.new(f"paint_{kind}", None)
        e.parent = root
        bpy.context.scene.collection.objects.link(e)
    e = bpy.data.objects.new(f"trim_{a.trim}", None)      # tells CarVisual which trim this is, beside the part nodes
    e.parent = root
    bpy.context.scene.collection.objects.link(e)
    bodies = [o.data for o in obs if o.name.endswith("_lod0") and carkit.base_of(o.name[:-5]) == "body"]      # the car and its parts
    hard = sum(d["hard"]*d["edges"] for d in bodies)/max(1, sum(d["edges"] for d in bodies))
    result.append((hard >= .18, f"{hard:.0%} of body edges are crisp, the originals have 18 to 39%"))
    print("ok  " if result[-1][0] else "FAIL", result[-1][1])
    bpy.ops.export_scene.gltf(filepath=path + ".glb", export_format="GLB", export_yup=True, export_apply=True, export_extras=False)
    print("wrote", path + ".glb", os.path.getsize(path + ".glb")//1024, "KB")
    if not a.no_render:
        bpy.context.view_layer.update()
        body = None
        if lut is not None:
            table = bpy.data.images.load(path + "_paint.png")
            table.colorspace_settings.name, table.alpha_mode = "Non-Color", "CHANNEL_PACKED"
            sun = Vector((0, 0, 1))
            sun.rotate(Euler(SUN[0]))
            body = paint_preview(img, table, sun, SUN[1])
        render(spec, obs, path, a.final, body)
        print("wrote", path + "_sheet.png")
    sys.exit(0 if all(ok for ok, _ in result) else 1)


if __name__ == "__main__":
    main()
