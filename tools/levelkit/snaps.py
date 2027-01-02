"""Real Japanese building fronts, cut out of street photos that their authors gave away on Wikimedia Commons.

A street photo shows a front at an angle, with a sky, trees and signs around it. Each entry in SNAPS says which part of
the photo repeats, by its four corners, and where its windows are. From that, this script straightens the part, fills
one square picture with it, and makes the map of the glass and the relief that citytex needs.

    python3 snaps.py FOLDER [NAME ...]          # FOLDER holds the photos, under the names in SNAPS

The photos themselves stay out of the repository. Commons often turns scripts away, so download them by hand. Take only CC0
and public domain ones, and pick parts without signs, logos or people.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

from photos import HERE, put

N = 1024
GLASS, WALL = 16, 215

# file: the photo on Commons. quads: corners of each strip that repeats, in its pixels, from the top left and clockwise.
# times: how often the strips are set side by side and above each other, with rolls that keep the copies apart.
# grid: bays of about 3.2 m across and storeys up in the finished picture. glass: where the windows are in the straightened part,
# as shares of one cell, for the number of cells given. dark: only what is darker than this counts as glass.
SNAPS = {
    "square": dict(file="YOMIURI_Osaka_Building.jpg", title="File:YOMIURI Osaka Building.JPG", quads=[[(432, 572), (1066, 448), (1070, 1370), (357, 1437)]],
                   grid=(6, 7), cells=(6, 7), glass=[(.18, .31, .785, .83)], light=1.06),
    "blue_bands": dict(file="Osaka_National_Government_Building_No.4.jpg", title="File:Osaka National Government Building No.4.JPG",
                       quads=[[(797, 521), (1181, 579), (1191, 1034), (787, 1007)]], grid=(8, 8), cells=(16, 8), glass=[(.05, .05, .93, .38)], light=1.12, tint=(1.12, 1.0, .91)),
    "steel_bands": dict(file="TOSHIBA_OSAKA_BUILDING.jpg", title="File:TOSHIBA OSAKA BUILDING.JPG", quads=[[(1058, 391), (1550, 411), (1561, 1022), (1035, 1009)]],
                        grid=(8, 8), times=(2, 2), rolls=((0, 0), (3/8, 0)), cells=(8, 1), light=1.04, tint=(1.06, 1.01, .93), patch=((0, .75, .5, 1), .5),
                        glass=[(.17, a, .95, b) for a, b in ((.012, .133), (.144, .161), (.279, .376), (.388, .406), (.525, .619), (.633, .649), (.768, .864), (.876, .892))]),
    "hotel": dict(file="Osaka_Maru_Building.jpg", title="File:Osaka Maru Building.JPG",
                  quads=[[(1000, 611), (1048, 612), (1036, 1132), (977, 1130)], [(1048, 612), (1095, 617), (1095, 1138), (1036, 1132)],
                         [(1095, 617), (1139, 625), (1152, 1148), (1095, 1138)], [(1139, 625), (1185, 638), (1205, 1163), (1152, 1148)]],
                  grid=(6, 8), times=(3, 1), rolls=((0, 0), (0, 3/8), (0, 5/8)), cells=(1, 8), glass=[(.042, .49, .204, .84), (.545, .49, .708, .84)], light=1.0),
    "danchi": dict(file="Minami_Nagata_Danchi_01.jpg", title="File:Minami Nagata Danchi 01.jpg", quads=[[(2226, 940), (3189, 835), (3244, 1621), (2236, 1670)]],
                   grid=(8, 6), cells=(1, 1), glass=[(0, y - .033, 1, y + .012) for y in (.083, .277, .425, .572, .772, .918)], dark=150, light=.74),
    "walkway": dict(file="神宮前二丁目アパート_67077.jpg", title="File:神宮前二丁目アパート (67077).jpg", quads=[[(1715, 649), (2873, 865), (2885, 1690), (1675, 1603)]],
                    grid=(8, 4), cells=(1, 1), dark=105, light=.88, tint=(1.03, 1.0, .99), patch=((.91, .90, 1, 1), -352/1024),
                    glass=[(x0, a, x1, b) for a, b in ((.105, .125), (.35, .375), (.595, .625), (.832, .872)) for x0, x1 in ((.03, .12), (.31, .43), (.48, .64), (.77, .96))]),
}
HOMES, OFFICES = ("danchi", "walkway", "hotel"), ("square", "blue_bands", "steel_bands")


def flat(im, corners, w, h):
    """The part of a photo between four corners, seen straight on."""
    a, b = [], []
    for (u, v), (x, y) in zip(((0, 0), (w, 0), (w, h), (0, h)), corners):
        a += [[u, v, 1, 0, 0, 0, -x*u, -x*v], [0, 0, 0, u, v, 1, -y*u, -y*v]]
        b += [x, y]
    return im.transform((w, h), Image.PERSPECTIVE, tuple(np.linalg.solve(np.array(a, float), np.array(b, float))), Image.BICUBIC)


def spread(a, q):
    """Sets the straightened part side by side and above itself until it fills the square."""
    across, down = q.get("times", (1, 1))
    rolls = q.get("rolls", ((0, 0),))
    roll = lambda k: np.roll(a, (int(rolls[k % len(rolls)][1]*a.shape[0]), int(rolls[k % len(rolls)][0]*a.shape[1])), (0, 1))
    return np.vstack([np.hstack([roll(i + j) if down == 1 else roll(j) for i in range(across)]) for j in range(down)])


def cut(name, folder):
    """One front as (colour, roughness, relief), each a picture."""
    q = SNAPS[name]
    im = Image.open(os.path.join(folder, q["file"])).convert("RGB")
    across, down = q.get("times", (1, 1))
    w, h = -(-N//across), N//down
    edges = [w*k//len(q["quads"]) for k in range(len(q["quads"]) + 1)]
    a = np.hstack([np.asarray(flat(im, c, edges[k + 1] - edges[k], h), float) for k, c in enumerate(q["quads"])])
    if "patch" in q:                                                            # something stands in front: take the same place one window along
        (x0, y0, x1, y1), dx = q["patch"]
        x0, x1, dx, rows = int(x0*w), int(x1*w), int(dx*w), slice(int(y0*h), int(y1*h))
        a[rows, x0:x1] = a[rows, x0 + dx:x1 + dx]
    grey = a.mean(2)
    glass = np.zeros((h, w), bool)
    cols, rows = q["cells"]
    for i in range(cols):
        for j in range(rows):
            for x0, y0, x1, y1 in q["glass"]:
                glass[int((j + y0)*h/rows):int((j + y1)*h/rows), int((i + x0)*w/cols):int((i + x1)*w/cols)] = True
    if "dark" in q:
        glass &= np.asarray(Image.fromarray(grey.astype("u1")).filter(ImageFilter.MedianFilter(5))) < q["dark"]
    # even out light that falls off across the photo, so that the copies meet without a step
    wall = np.where(glass, np.nan, grey)
    for axis in (0, 1):
        line = np.nanmedian(wall, axis)
        t = np.linspace(-1, 1, len(line))
        fit = np.polyval(np.polyfit(t, line, 1), t)
        a = a*(fit.mean()/fit)[None, :, None] if axis == 0 else a*(fit.mean()/fit)[:, None, None]
    a = spread(a*q["light"]*np.array(q.get("tint", (1, 1, 1))), q)[:N, :N]
    glass = spread(glass, q)[:N, :N]
    soft = np.asarray(Image.fromarray((glass*255).astype("u1")).filter(ImageFilter.GaussianBlur(1)), float)/255
    high = -soft*.5 + (a.mean(2)/a.mean() - 1)*.25*(1 - soft)
    gx, gy = (np.roll(high, 1, 1) - np.roll(high, -1, 1))*.7, (np.roll(high, -1, 0) - np.roll(high, 1, 0))*.7
    n = np.stack([gx, gy, np.ones_like(gx)], -1)
    n = n/np.linalg.norm(n, axis=2, keepdims=True)
    pic = lambda v: Image.fromarray(np.clip(v, 0, 255).astype("u1"))
    return pic(a), pic(WALL + (GLASS - WALL)*soft), pic((n*.5 + .5)*255)


if __name__ == "__main__":
    for name in sys.argv[2:] or SNAPS:
        day, rough, relief = cut(name, sys.argv[1])
        put(day, "facade_" + name, 84)
        put(relief, f"facade_{name}_relief", 82)
        put(rough, f"facade_{name}_rough", 80)
        print(name, os.path.getsize(os.path.join(HERE, f"facade_{name}.jpg"))//1000, "KB")
