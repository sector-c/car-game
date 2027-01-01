"""The driver and co-driver: separate models that the game puts in a car's seats while it runs.

    python3 crew.py OUTDIR        # writes driver.glb and codriver.glb

Every car has a `seat_driver` and a `seat_codriver` node. A figure's origin is its hip point, it faces the same way as the car
(+Z in the GLB), it is at most HEIGHT tall from there and it reaches at most DEPTH below. The same two models therefore fit every car, and so does any other
character that is posed sitting to the same rule. The steering wheel belongs to the car and always sits at WHEEL from the
driver's seat node, so hands modeled there meet it.

Ours are near black and made to be read by their outline. They come in the same levels of detail as the cars.
"""
import math
import os
import sys

import numpy as np

PART = "body"
HEIGHT = .80                       # hip point to the top of the helmet
DEPTH = .03                        # how far a figure may reach below its hip point: a low car has its floor right there
WHEEL = (.40, .42)                 # steering wheel centre, above and ahead of the driver's hip point
WHEEL_RADIUS, WHEEL_LEAN = .165, .42
HELMET = (.125, .135, .155)        # half width, half height, half length
COLORS = {"suit": (11, 11, 12), "helmet": (20, 21, 23), "black": (12, 12, 13), "trim": (34, 35, 38)}
# Helmet outline from the chin up: height, width and length as shares of the half sizes, and how far the ring slides forward
SHELL = [(-1, .62, .66, .10), (-.62, .88, .94, .08), (-.12, 1, 1, .02), (.38, .95, .95, -.02), (.78, .66, .68, -.05), (1, .22, .24, -.06)]


def loft(m, sheet, rings, caps=True, part=PART):
    """Joins closed rings of equal length. sheet is a name or a function of (row, column)."""
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        mid = (np.mean(a, axis=0) + np.mean(b, axis=0))/2
        for k in range(len(a)):
            q = [a[k], a[(k+1) % len(a)], b[(k+1) % len(a)], b[k]]
            m.face(part, sheet(i, k) if callable(sheet) else sheet, q, np.mean(q, axis=0) - mid, False)
    if caps:
        for r, other in ((rings[0], rings[1]), (rings[-1], rings[-2])):
            m.face(part, sheet(-1, 0) if callable(sheet) else sheet, r, np.mean(r, axis=0) - np.mean(other, axis=0), False)


def limb(m, sheet, path, n, part=PART):
    """A bent tube through (point, radius) pairs."""
    pts = [np.array(p, float) for p, _ in path]
    rings = []
    for i, (p, (_, r)) in enumerate(zip(pts, path)):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        u = np.cross(d, (1, 0, 0))
        u /= np.linalg.norm(u)
        v = np.cross(d/np.linalg.norm(d), u)
        rings.append([p + r*(math.cos(2*math.pi*k/n)*u + math.sin(2*math.pi*k/n)*v) for k in range(n)])
    loft(m, sheet, rings, part=part)


def helmet(m, centre, pitch, yaw, lv):
    """A rally helmet: dark visor opening, chin bar and a peak, which is what makes the outline read as a driver."""
    n = (10, 6, 4)[lv]
    shell = SHELL if lv == 0 else [SHELL[0], SHELL[2], SHELL[3], SHELL[5]] if lv == 1 else [SHELL[0], SHELL[3], SHELL[5]]
    cp, sp, cy, sy = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)

    def put(x, y, z):                       # pitch tips the face down, yaw turns it to the right
        y, z = y*cp - z*sp, y*sp + z*cp
        return np.array(centre) + (x*cy + z*sy, y, z*cy - x*sy)
    w, h, d = HELMET
    rings = [[put(w*rx*math.sin(a), h*y, d*(rz*math.cos(a) + slide)) for a in ((k + .5)*2*math.pi/n for k in range(n))]
             for y, rx, rz, slide in shell]
    front = {n - 1, 0, n - 2, 1} if lv == 0 else {n - 1, 0} if lv == 1 else set()
    row = 2 if lv == 0 else 1
    loft(m, lambda i, k: "black" if i == row and k in front else "helmet", rings)
    if lv < 2:                              # peak, a thin wedge over the visor
        a = [put(x*w, h*y, d*z) for x, y, z in ((-.86, .50, .55), (.86, .50, .55), (.62, .34, 1.62), (-.62, .34, 1.62))]
        b = [put(x*w, h*y, d*z) for x, y, z in ((-.80, .72, .50), (.80, .72, .50), (.60, .41, 1.60), (-.60, .41, 1.60))]
        loft(m, "helmet", [a, b])


def torso(m, lv, top=HEIGHT, lean=.10, pitch=0.0, yaw=0.0):
    """Helmet and body, hips at the origin and the shoulders lean metres behind them. Returns the shoulders, left then right."""
    h = HELMET[1]
    cy = top - h
    helmet(m, (0, cy, -lean + .02), pitch, yaw, lv)
    n = (10, 6, 4)[lv]
    neck = cy - h*.9
    # height, half width, half depth, position along the car
    rows = [(neck + .03, .065, .065, .01), (neck - .025, .12, .075, 0), (neck - .065, .205, .095, -.01), (neck - .17, .20, .115, 0), (0, .165, .12, lean)]
    if lv:
        rows = [rows[0], rows[2], rows[4]]
    ring = lambda y, a, b, z: [np.array((a*math.sin(t), y, z - lean + b*math.cos(t))) for t in ((k + .5)*2*math.pi/n for k in range(n))]
    loft(m, "suit", [ring(*r) for r in rows])
    return [np.array((s*.185, neck - .095, -lean - .005)) for s in (-1, 1)]


def rim(a, r=WHEEL_RADIUS):
    """A point on the steering wheel, a radians right of the top. The top leans away from the driver."""
    up = np.array((0, math.cos(WHEEL_LEAN), math.sin(WHEEL_LEAN)))
    return np.array((r*math.sin(a), *WHEEL)) + up*(r*math.cos(a))


def steering_wheel(m, hip, part="interior"):
    """Part of the car, so an empty seat still has its wheel."""
    hip, k = np.array(hip, float), 12
    out = np.array((0, -math.sin(WHEEL_LEAN), math.cos(WHEEL_LEAN)))*.014
    section = lambda a: [hip + p for p in (rim(a, WHEEL_RADIUS + .014), rim(a) + out, rim(a, WHEEL_RADIUS - .014), rim(a) - out)]
    loft(m, "trim", [section(2*math.pi*i/k) for i in range(k + 1)], caps=False, part=part)
    for a in (math.pi/2, -math.pi/2, math.pi):
        limb(m, "trim", [(hip + rim(0, 0), .014), (hip + rim(a, WHEEL_RADIUS - .008) + (0, 0, .002), .012)], 4, part)


def driver(m, lv):
    """Looks ahead, hands at ten to two."""
    shoulders, n = torso(m, lv), (6, 4)[min(lv, 1)]
    for s, at in zip((-1, 1), shoulders):
        if lv > 1:
            continue
        hand = rim(s*1.0) - (0, 0, .012)
        limb(m, "suit", [(at, .058), ((at + hand)/2 + (s*.05, -.085, -.02), .047), (hand, .036)], n)
        if lv == 0:
            limb(m, "helmet", [(hand - (0, .028, .005), .034), (hand + (0, .036, .008), .030)], 6)   # gloves


def codriver(m, lv):
    """Head down over the pace notes."""
    shoulders, n = torso(m, lv, top=HEIGHT - .02, lean=.13, pitch=.32), (6, 4)[min(lv, 1)]
    if lv > 1:
        return
    book = np.array((0, shoulders[0][1] - .07, .17))
    for s, at in zip((-1, 1), shoulders):
        hand = book + (s*.085, -.01, -.02)
        limb(m, "suit", [(at, .058), ((at + hand)/2 + (s*.06, -.10, -.01), .047), (hand, .036)], n)
    lo, hi = book - (.10, 0, 0), book + (.10, 0, 0)
    face = [lo + (0, -.05, -.05), hi + (0, -.05, -.05), hi + (0, .07, .07), lo + (0, .07, .07)]
    loft(m, "trim", [face, [p + (0, -.012, .012) for p in face]])


FIGURES = {"driver": driver, "codriver": codriver}


def figure(name, lv):
    from carkit import Mesh
    m = Mesh()
    FIGURES[name](m, lv)
    return m


class Swatches:
    """Stands in for a car's atlas: one flat color per name in a strip of 16 pixel squares."""
    names = list(COLORS)

    def uv(self, sheet, p, r):
        return ((self.names.index(sheet) + .5)/len(self.names), .5)


def main(out):
    import bpy
    from PIL import Image
    import build
    os.makedirs(out, exist_ok=True)
    for name in FIGURES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        png = os.path.join(os.path.abspath(out), name + "_colors.png")
        im = Image.new("RGB", (16*len(COLORS), 16))
        for i, c in enumerate(COLORS.values()):
            im.paste(c, (16*i, 0, 16*i + 16, 16))
        im.save(png)
        img = bpy.data.images.load(png)
        img.pack()
        os.remove(png)
        root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(root)
        mats = {"paint": build.material(name, img, rough=.5)}
        for lv in range(3):
            mesh = figure(name, lv)
            build.make(f"{name}_lod{lv}", mesh, Swatches(), {"wheel_radius": 0}, mats).parent = root
            print(f"{name} level {lv}: {len(mesh.faces)} polygons")
        path = os.path.join(os.path.abspath(out), name + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=True)
        print("wrote", path)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
