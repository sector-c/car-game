"""Pictures for the billboards: fetches free ones, photographs free 3D scans in a small studio, and keeps them in photos/ads.

    python3 adphotos.py [NAME ...]      # only to add or change one; the finished pictures are kept

Three kinds of source, all CC0:
- VIEWS: a window cut out of a Poly Haven panorama, flattened the way a camera would see it
- ART: a detail of a painting, print or textile from the Smithsonian's Open Access collection
- STUDIO: a Poly Haven scan (or one of our own cars) on a coloured backdrop, rendered with Blender. Needs `pip install bpy`

The pictures carry no words. ads.py sets those, in the game's own invented names.
"""
import io
import json
import math
import os
import sys
import tempfile

import numpy as np
from PIL import Image, ImageFilter

from photos import HERE, get

OUT = os.path.join(HERE, "ads")
W, H = 1024, 512
Image.MAX_IMAGE_PIXELS = None

# panorama, where to look (degrees right of its middle, degrees up), how wide the lens is, exposure, colour gain
VIEWS = {
    "curtain": ("theater_01", 0, 9, 50, 1.0, (1, 1, 1)),
    "station": ("dresden_station_night", -71, 9, 84, .80, (.66, .92, 1.25)),
    "harbour_night": ("golden_bay", 118, 6, 70, 1.0, (1, 1, 1)),
    "coast": ("thompsons_beach_overlook", 62, -2, 80, .80, (.86, 1, 1.12)),
    "snow_path": ("snowy_forest_path_01", -28, 4, 78, 1.0, (1, 1, 1)),
}
# file in the Smithsonian's public bucket, the part to keep (left, top, right, bottom, as shares), exposure, and spots to clear away,
# which also turns the cloth or paper behind the drawing white
ART = {
    "waves": ("chsdm/CHSDM-8014DBDB48652-000001", (.10, .612, .885, .885), .85),
    "herons": ("fs/FS-7916_09", (.505, .622, .95, .862), 1.3),
    "rooster": ("chsdm/CHSDM-9DA5144A21532-000001", (.50, .07, .98, .97), 1.0, ((0, 0, .20, .17), (.60, 0, 1, .22), (0, .69, .135, 1), (0, .60, .05, 1), (0, .965, 1, 1))),
}
# scan, backdrop, how it is turned, how high the camera stands (degrees), where it sits across the picture, its share of the height,
# the side light's colour, a flame inside it (0 for none) and how dull the floor is (.1 looks wet)
WARM, COOL, CLEAN = (1, .78, .55), (.55, .75, 1), (1, .96, .92)
STUDIO = {
    "croissant": ("croissant", (.045, .09, .06), 30, 32, .29, .92, WARM),
    "chess": ("chess_set", (.10, .02, .16), -28, 20, .70, 1.0, (1, .35, .8)),
    "boombox": ("boombox", (.78, .22, .02), -22, 10, .70, .95, CLEAN),
    "television": ("television_02", (.42, .008, .008), 24, 8, .72, .95, WARM),
    "cake": ("strawberry_chocolate_cake", (.85, .32, .40), 20, 30, .71, 1.1, CLEAN),
    "spectacles": ("round_spectacles", (.01, .17, .17), -24, 24, .68, 1.0, CLEAN),
    "lantern": ("Lantern_01", (.045, .006, .006), 28, 6, .26, .88, WARM, .4),
    "car": ("car:kestrel_rs", (.72, .42, .02), -38, 8, .66, 1.05, CLEAN, 0, .10),
}


# Labels and stickers on the scans themselves, smeared until nothing can be read (shares of the picture)
SMEAR = {"television": ((.76, .74, .96, .80),), "boombox": ((.84, .43, .95, .475), (.56, .575, .64, .615))}


def keep(im, name):
    os.makedirs(OUT, exist_ok=True)
    for box in SMEAR.get(name, ()):
        box = [int(q*s) for q, s in zip(box, im.size*2)]
        im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(9)), box[:2])
    im.convert("RGB").resize((W, H) if im.width > im.height*1.5 else (H, H), Image.LANCZOS).save(os.path.join(OUT, name + ".jpg"), quality=86, optimize=True)
    print(name)


def graded(a, gain, tint=(1, 1, 1)):
    return Image.fromarray(np.clip(np.asarray(a, float)*gain*np.array(tint), 0, 255).astype("u1"))


def view(pano, yaw, pitch, lens, gain, tint):
    im = Image.open(io.BytesIO(get(f"https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/{pano}.jpg"))).convert("RGB")
    w, h = W*2, H*2
    f = w/2/math.tan(math.radians(lens)/2)
    x, y = np.meshgrid(np.arange(w) - w/2 + .5, h/2 - np.arange(h) - .5)
    p = math.radians(pitch)
    up, ahead = y*math.cos(p) + f*math.sin(p), f*math.cos(p) - y*math.sin(p)
    u = (np.arctan2(x, ahead) + math.radians(yaw))/(2*math.pi) + .5
    v = .5 - np.arctan2(up, np.hypot(x, ahead))/math.pi
    a = np.asarray(im)
    return graded(a[np.clip(v*im.height, 0, im.height - 1).astype(int), (u*im.width).astype(int) % im.width], gain, tint)


def art(key, box, gain, clear=()):
    im = Image.open(io.BytesIO(get(f"https://smithsonian-open-access.s3.us-west-2.amazonaws.com/media/{key}.jpg"))).convert("RGB")
    im = graded(im.crop([int(q*s) for q, s in zip(box, im.size*2)]), gain)
    if clear:
        a = np.asarray(im, float)
        paper = np.median(a[:, -a.shape[1]//40:], (0, 1))
        a = np.clip((a/paper - .30)/.58, 0, 1)*255
        for x0, y0, x1, y1 in clear:
            a[int(y0*a.shape[0]):int(y1*a.shape[0]), int(x0*a.shape[1]):int(x1*a.shape[1])] = 255
        im = Image.fromarray(a.astype("u1"))
    return im


def scan(name, folder):
    """Downloads one Poly Haven model at 2K and returns the path of its glTF file."""
    q = json.loads(get(f"https://api.polyhaven.com/files/{name}"))["gltf"]["2k"]["gltf"]
    for path, url in [(name + ".gltf", q["url"])] + [(k, v["url"]) for k, v in q["include"].items()]:
        to = os.path.realpath(os.path.join(folder, path))
        if not to.startswith(os.path.realpath(folder) + os.sep):
            raise ValueError(f"{name}: odd path {path!r}")
        os.makedirs(os.path.dirname(to), exist_ok=True)
        with open(to, "wb") as f:
            f.write(get(url))
    return os.path.join(folder, name + ".gltf")


def studio(model, back, turn, high, across, share, light, inside=0, floor=.62, samples=48):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with tempfile.TemporaryDirectory() as folder:
        cars = os.environ.get("CARS", os.path.join(HERE, "..", "..", "..", "godot", "cars"))
        bpy.ops.import_scene.gltf(filepath=os.path.join(cars, model[4:] + ".glb") if model.startswith("car:") else scan(model, folder))
        scene = bpy.context.scene
        if model.startswith("car:"):                                    # only the closest of its detail levels
            for o in list(scene.objects):
                if any(t in o.name.lower() for t in ("lod1", "lod2", "lod3", "_l1", "_l2", "_l3", "far", "shadow", "collision")):
                    bpy.data.objects.remove(o)
        root = bpy.data.objects.new("root", None)
        scene.collection.objects.link(root)
        for o in scene.objects:
            if o.parent is None and o != root:
                o.parent = root
        root.rotation_euler[2] = math.radians(turn)
        bpy.context.view_layer.update()
        P = [o.matrix_world @ Vector(c) for o in scene.objects if o.type == "MESH" for c in o.bound_box]
        lo, hi = (Vector([f(p[k] for p in P) for k in range(3)]) for f in (min, max))
        size = (hi - lo).length
        root.scale = [1/size]*3
        root.location = [-(lo.x + hi.x)/2/size, -(lo.y + hi.y)/2/size, -lo.z/size]
        bpy.context.view_layer.update()
        top = (hi.z - lo.z)/size
        wide = (hi.x - lo.x)/size

        def paint(name, color, rough):
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*color, 1), rough
            return m
        # the floor bends up into the wall, so no edge shows
        V, n = [], 24
        for k in range(n + 1):
            a = math.pi/2*k/n
            V.append((2.2 + 1.2*math.sin(a), 1.2 - 1.2*math.cos(a)))
        V = [(-9, 0)] + V + [(3.4, 9)]
        mesh = bpy.data.meshes.new("sweep")
        mesh.from_pydata([(x, y, z) for y, z in V for x in (-14, 14)], [], [(2*k, 2*k + 1, 2*k + 3, 2*k + 2) for k in range(len(V) - 1)])
        mesh.polygons.foreach_set("use_smooth", [True]*len(mesh.polygons))
        sweep = bpy.data.objects.new("sweep", mesh)
        mesh.materials.append(paint("sweep", back, floor))
        scene.collection.objects.link(sweep)

        def lamp(at, power, side, color):
            d = bpy.data.lights.new("lamp", "AREA")
            d.energy, d.size, d.color = power, side, color
            o = bpy.data.objects.new("lamp", d)
            o.location = at
            o.rotation_euler = (Vector((0, 0, top*.5)) - o.location).to_track_quat("-Z", "Y").to_euler()
            scene.collection.objects.link(o)
        lamp((-1.6, -1.3, 1.9), 42, 1.0, (1, .97, .93))
        lamp((1.9, -.4, 1.1), 30, .7, light)
        lamp((.3, 1.5, 1.8), 34, .8, light)                              # from behind, for a bright edge
        if inside:
            d = bpy.data.lights.new("flame", "POINT")
            d.energy, d.color, d.shadow_soft_size = inside*10, (1, .55, .18), .04
            o = bpy.data.objects.new("flame", d)
            o.location = (0, 0, top*.42)
            scene.collection.objects.link(o)
        scene.world = bpy.data.worlds.new("w")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.35, .37, .42, 1)
        scene.world.node_tree.nodes["Background"].inputs[1].default_value = .5
        # a long lens, far enough away for the object to fill its share of the picture
        tall = max(top*math.cos(math.radians(high)) + .5*math.sin(math.radians(high)), wide/1.15)/share
        cam = bpy.data.cameras.new("cam")
        cam.sensor_width, cam.lens = 36, 85
        far = tall*2*cam.lens/cam.sensor_width
        o = bpy.data.objects.new("cam", cam)
        a = math.radians(high)
        aim = Vector((0, 0, top*.46))
        o.location = aim + Vector((0, -far*math.cos(a), far*math.sin(a)))
        o.rotation_euler = (aim - o.location).to_track_quat("-Z", "Y").to_euler()
        cam.shift_x = .5 - across
        scene.collection.objects.link(o)
        scene.camera = o
        r = scene.render
        r.engine, r.resolution_x, r.resolution_y, r.filepath = "CYCLES", W, H, os.path.join(folder, "out.png")
        scene.cycles.samples, scene.cycles.use_denoising = samples, True
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        bpy.ops.render.render(write_still=True)
        return Image.open(r.filepath).convert("RGB")


def main():
    only = sys.argv[1:]
    for table, make in ((VIEWS, view), (ART, art), (STUDIO, studio)):
        for name, row in table.items():
            if not only or name in only:
                keep(make(*row), name)


if __name__ == "__main__":
    main()
