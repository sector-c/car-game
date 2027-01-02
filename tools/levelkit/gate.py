"""The race gantry over the start, the finish and the checkpoints: a lattice arch with a lettered board and start lights.

It is our own design. Two lattice towers stand on concrete feet, or on the wall beside a raised road, and carry a
lattice beam. Nothing hangs lower than 5.2 m.
"""
import numpy as np
from PIL import Image, ImageDraw

from mesh import box
from overhead import truss, unit
from route import STEP
from stores import write
from textures import image

ROWS = ("START", "FINISH", "CHECKPOINT", "START / FINISH")
CLEAR, HIGH = 5.3, 1.25                     # free height below the board, and its own height
up = np.array([0, 1.0, 0])


def slanted(im, word, box, ink, lean=.17):
    """A word in the race face, leaning forward as on a race car, as large as the box allows."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    mask = Image.new("L", (w, h))
    write(ImageDraw.Draw(mask), word, "race", (int(h*lean), 0, w - int(h*lean), h), 255, 1)
    mask = mask.transform((w, h), Image.AFFINE, (1, lean, -lean*h/2, 0, 1, 0), Image.BICUBIC)
    im.paste(Image.new("RGB", (w, h), ink), (x0, y0), mask)


def sheet():
    """Four boards, one above the other, each eight times as wide as high: a word between two checkered ends."""
    w, h = 2048, 256
    im = Image.new("RGB", (w, h*len(ROWS)))
    d = ImageDraw.Draw(im)
    for k, word in enumerate(ROWS):
        y, back, ink = k*h, (22, 24, 28), (246, 244, 236)
        if word == "CHECKPOINT":
            back, ink = (238, 178, 24), (20, 20, 22)
        d.rectangle([0, y, w, y + h], fill=back)
        lean = .17*h                                                     # the checks lean with the word
        for row in range(4):
            for col in range(-1, 5):
                for x0 in (col*64, w - 64 - col*64):
                    s0, s1 = lean*(.5 - row/4), lean*(.5 - (row + 1)/4)
                    black = (x0//64 + row) % 2
                    d.polygon([(x0 + s0, y + row*64), (x0 + 64 + s0, y + row*64), (x0 + 64 + s1, y + row*64 + 64), (x0 + s1, y + row*64 + 64)],
                              fill=(16, 16, 18) if black else (244, 244, 240))
        slanted(im, word, (384, y + 40, w - 384, y + h - 40), ink)
        d.rectangle([0, y, w, y + 9], fill=(206, 32, 30))
        d.rectangle([0, y + h - 10, w, y + h], fill=(206, 32, 30))
    return im


def wrap(n=256):
    """The cloth around a tower: slanted stripes that fade into plain colour."""
    y, x = np.mgrid[:n*2, :n]
    a = np.zeros((n*2, n, 3)) + (206, 32, 30)
    band = (x + y) % 128
    a = np.where(((band < 40) & (y > n*.9))[..., None], (238, 238, 232), a)
    a = np.where(((band >= 40) & (band < 58) & (y > n*.9))[..., None], (22, 24, 28), a)
    a[:10] = a[-10:] = (22, 24, 28)
    return image(a)


def materials(g, m, night, washed):
    im, cloth = sheet(), wrap()
    m["gate"] = g.material("sign_gate", im, glow=washed(im, (1, 1, 1), .7) if night else None, rough=.6)
    m["wrap"] = g.material("sign_wrap", cloth, glow=washed(cloth, (1, 1, 1), .15) if night else None, rough=.7)
    m["frame"] = g.material("frame", color=(.17, .175, .185, 1), rough=.5)
    m["ballast"] = m["post"]
    m["glow_go"] = g.material("glow_go", color=(.1, 1, .35, 1), emissive=(.05, .9, .25))


def board(bag, c, x, high, row, col):
    """The lettered board, the same from both sides."""
    f = unit(np.cross(x, up))
    v0, v1 = row/len(ROWS) + .002, (row + 1)/len(ROWS) - .002
    for s in (-1, 1):
        a = x*s
        P = np.array([c - a - up*high, c + a - up*high, c + a + up*high, c - a + up*high]) + f*s*.05
        bag.add("gate", P, [[0, 1, 2], [0, 2, 3]], [[.001, v1], [.999, v1], [.999, v0], [.001, v0]], np.repeat([col], 4, 0))


def build(lv, s, bag, word):
    r = lv.route
    k = int(np.clip(s/STEP, 0, r.n - 1))
    c, x, f = r.pos[k], r.right[k], unit(r.forward[k]*[1, 0, 1])
    lit = lambda p: np.maximum(lv.tint(np.asarray(p, float)[None])[0], .22)
    top, feet = CLEAR + HIGH + .25, []
    for side, sign in (("left", -1), ("right", 1)):
        off, h = lv.prof[side][0][k], lv.prof[side][1][k]
        o = .80 if h[3] > .3 else 1.25                       # on top of a wall where there is one
        base = float(np.interp(o, off, h)) if h[3] > .3 else min(float(np.interp(o, off, h)), .2)
        p = c + x*sign*(r.width[k]/2 + o)
        feet.append(p)
        if base > CLEAR - .5:                                # between high walls the beam alone is enough
            continue
        half, col = .24 if h[3] > .3 else .30, lit(p - x*sign*.6 + up*3)
        y0 = c[1] + base
        if h[3] <= .3:
            box(bag, "ballast", np.array([p[0], y0 + .18, p[2]]), x*.48, up*.34, f*.75, col)
        foot = np.array([p[0], y0, p[2]])
        tall = c[1] + top - y0
        for a in (-1, 1):
            for b in (-1, 1):
                box(bag, "frame", foot + x*a*half + f*b*half + up*tall/2, x*.035, up*tall/2, f*.035, col)
        n = max(3, int(round(tall/(half*2.6))))
        for j in range(n):
            for a in (-1, 1):
                t = 1 if (j + (a > 0)) % 2 else -1
                for u, v in ((x, f), (f, x)):
                    A, B = foot + v*a*half - u*t*half + up*tall*j/n, foot + v*a*half + u*t*half + up*tall*(j + 1)/n
                    m = (B - A)/2
                    q = unit(np.cross(m, v))
                    box(bag, "frame", (A + B)/2, m, q*.02, unit(np.cross(m, q))*.02, col)
        low, high = max(1.0, .5), min(3.9, tall - 1.6)
        if high - low > 1:                                   # cloth around the tower at the height of a car's windscreen
            m = foot + up*(low + high)/2
            box(bag, "wrap", m, x*(half + .05), up*(high - low)/2, f*(half + .05), lit(p - f*1.5 + up*2))
    A, B = feet
    A, B = (np.array([p[0], c[1] + CLEAR, p[2]]) for p in (A, B))
    col = lit((A + B)/2 - f*1.2)
    truss(bag, A + up*.05, B + up*.05, HIGH + .15, col, deep=.5, mat="frame", thick=.045)
    L = np.linalg.norm(B - A)
    half = min(L*.40, 5.2)
    mid = (A + B)/2 + up*(HIGH/2 + .12)
    for s_ in (-1, 1):                                        # one board in front of the beam and one behind
        P = mid + f*s_*.34
        board(bag, P, unit(B - A)*half, HIGH/2, ROWS.index(word), lit(P + f*s_))
        for t in np.linspace(-.85, .85, 4):                 # lamps on arms shine back on the board
            q = P + unit(B - A)*half*t + up*(HIGH/2 + .22) + f*s_*.35
            box(bag, "frame", q - f*s_*.2 - up*.05, unit(B - A)*.02, up*.02, f*.22, col)
            box(bag, "lamp" if lv.night else "frame", q, unit(B - A)*.12, up*.05, f*.07, (1, 1, 1) if lv.night else col)
    if "START" in word:                                       # two rows of five lights under the middle
        q = (A + B)/2 - up*.02 - f*.30
        box(bag, "frame", q, unit(B - A)*1.45, up*.30, f*.10, col*.45)
        for j in range(5):
            for row in (-1, 1):
                p = q + unit(B - A)*(j - 2)*.55 + up*row*.14 - f*.11
                box(bag, "glow_go" if row < 0 else "frame", p, unit(B - A)*.10, up*.09, f*.02, (1, 1, 1) if row < 0 else (.12, .03, .03))
                box(bag, "frame", p + up*.11 - f*.07, unit(B - A)*.13, up*.01, f*.08, col*.4)
