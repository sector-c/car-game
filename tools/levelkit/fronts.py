"""Building fronts of a Japanese city, put together by code from free photos.

The free sites have about ten different photographed fronts, and all of them look like offices in the West. Here each
front starts with a photo of a real wall (small tiles, siding, brick tiles, metal, concrete) and gets its windows from
another photo, with the rooms behind them. Code adds what makes a street in Japan look like one: balconies with their
railings and partitions, cooling units, washing, access galleries with a row of doors, shutter boxes, and film on the glass.

    python3 fronts.py sheet.png [NAME ...]          # draws them side by side
"""
import sys
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import usa
from photos import load, toned
from stores import write

BAY, FLOOR = 3.2, 3.4                       # metres per window and per storey, as in citytex
COLS, ROWS, N = 6, 6, 1024                  # bays and storeys in one picture, and its size
X, Y = N/COLS/BAY, N/ROWS/FLOOR             # pixels per metre
GLASS, METAL, WALL = 16, 110, 215           # how rough each part is

# The wall: its photo, its colour, and how many metres one repeat covers. Then how the storey is laid out.
FRONTS = {
    "mansion_white": dict(wall=("tile_small", (186, 184, 176), 1.6), plan="balcony", rail="solid", trim=(150, 148, 142)),
    "mansion_beige": dict(wall=("tile_tall", (166, 150, 126), 2.0), plan="balcony", rail="bars", trim=(96, 86, 74)),
    "mansion_brown": dict(wall=("brick_tile", (112, 80, 62), 2.0), plan="balcony", rail="glass", trim=(168, 162, 150)),
    "gallery": dict(wall=("plaster", (176, 172, 160), 2.5), plan="gallery", rail="solid", trim=(132, 128, 120)),
    "stucco": dict(wall=("plaster", (186, 176, 154), 2.5), plan="homes", trim=(120, 112, 100)),
    "siding": dict(wall=("siding", (168, 170, 168), 2.0), plan="homes", trim=(92, 94, 96)),
    "pencil": dict(wall=("tile_band", (128, 118, 110), 2.1), plan="shared", trim=(74, 72, 70)),
    "striped": dict(wall=("tile_stripe", (152, 142, 130), 2.0), plan="shared", trim=(150, 148, 142)),
    "metal": dict(wall=("profile", (142, 148, 150), 2.0), plan="sparse", trim=(104, 108, 110)),
    "cast": dict(wall=("concrete", (134, 133, 129), 3.0), plan="wide", trim=(56, 58, 60)),
    "bank": dict(wall=("granite", (122, 114, 108), 1.8), plan="slots", trim=(50, 48, 46)),
    "stone_grid": dict(wall=("stone_tile", (172, 170, 164), 2.0), plan="wide", trim=(70, 72, 74)),
    "bands_dark": dict(wall=("tile_tall", (62, 64, 66), 2.0), plan="bands", trim=(40, 42, 44)),
    "bands_grey": dict(wall=("brick_grey", (150, 148, 142), 2.0), plan="bands", trim=(112, 114, 116)),
    "curtain": dict(wall=("concrete", (84, 100, 108), 3.0), plan="curtain", trim=(128, 134, 138)),
    "louvres": dict(wall=("concrete", (120, 122, 122), 3.0), plan="louvres", trim=(168, 170, 170)),
}
HOMES = ("mansion_white", "mansion_beige", "mansion_brown", "gallery", "stucco", "siding")
OFFICES = ("bands_dark", "bands_grey", "curtain", "louvres", "bank", "stone_grid")
BALCONIES = ("mansion_white", "mansion_beige", "mansion_brown", "gallery")
# What the small firms in shared buildings do, as film on their windows: the words, the film, the ink
FIRMS = (("英会話スクール", (24, 78, 140), (236, 236, 230)), ("税理士事務所", (214, 212, 200), (30, 40, 70)), ("パソコン教室", (186, 44, 36), (240, 238, 228)),
         ("整体・はり灸", (34, 104, 70), (240, 238, 228)), ("進学ゼミ学習塾", (222, 176, 40), (40, 34, 30)))


ALL = {**FRONTS, **usa.FRONTS}               # the American ones are in usa.py


class Front:
    """Three pictures of the same front that are painted together: colour, roughness and height."""

    def __init__(self, seed):
        self.rng, self.shift = np.random.default_rng(seed), seed//17 % 9
        self.a = np.zeros((N, N, 3))
        self.rough, self.high = np.full((N, N), float(WALL)), np.zeros((N, N))

    def box(self, x0, y0, x1, y1):
        """Pixels of a rectangle given in metres from the top left corner of the picture."""
        return slice(int(round(y0*Y)), max(int(round(y1*Y)), int(round(y0*Y)) + 1)), slice(int(round(x0*X)), max(int(round(x1*X)), int(round(x0*X)) + 1))

    def fill(self, at, color, rough=WALL, high=None, grain=.05):
        q = self.box(*at)
        part = self.a[q]
        if not part.size:
            return
        part[:] = np.array(color, float)*(1 + grain*self.rng.normal(0, 1, part.shape[:2]))[..., None]
        self.rough[q] = rough
        if high is not None:
            self.high[q] = high

    def shade(self, at, top, bottom):
        """Darkens a rectangle, from `top` to `bottom`."""
        q = self.box(*at)
        h = self.a[q].shape[0]
        self.a[q] *= np.linspace(top, bottom, h)[:, None, None] if h else 1

    def glass(self, at, kind=None, tint=(1, 1, 1)):
        """A pane with a room behind it, cut from a photographed front, or curtains, blinds or frosted glass."""
        q = self.box(*at)
        h, w = self.a[q].shape[:2]
        if not h or not w:
            return
        kind = kind or self.rng.choice(["room", "curtain", "lace", "blind"], p=[.46, .20, .20, .14])
        rooms = panes()
        im = np.asarray(Image.fromarray(rooms[self.rng.integers(len(rooms))]).resize((w, h), Image.LANCZOS), float)*1.1
        u = np.linspace(0, 1, w)
        if kind in ("curtain", "lace"):
            cloth = np.array([(150, 142, 126), (116, 108, 98), (146, 148, 146), (122, 102, 84)][self.rng.integers(4)], float)*(1.1 if kind == "lace" else .8)
            folds = .80 + .20*np.sin(u*w*.55 + self.rng.random()*6)
            part = u < self.rng.uniform(.35, 1.0) if self.rng.random() < .5 else u > self.rng.uniform(0, .6)
            im = np.where(part[None, :, None], (cloth*folds[:, None])[None]*(.62 if kind == "lace" else .72), im)
        elif kind == "blind":
            drop = int(h*self.rng.uniform(.4, 1))
            im[:drop] = np.where((np.arange(drop) % 4 < 3)[:, None, None], (142, 142, 136), im[:drop])
        elif kind == "frost":
            im = np.zeros((h, w, 3)) + (118, 126, 124)
        im = im*np.linspace(.62, 1.05, h)[:, None, None]             # the head of the window throws a shadow
        self.a[q] = im*np.array(tint)
        self.rough[q], self.high[q] = GLASS, -1

    def window(self, x0, y0, x1, y1, panes=2, frame=(62, 64, 66), sill=None, kind=None, tint=(1, 1, 1), bar=None):
        """Sliding panes in a metal frame, set a little into the wall."""
        f = .055
        self.fill((x0 - f, y0 - f, x1 + f, y1 + f), frame, METAL, -.5)
        w = (x1 - x0)/panes
        for k in range(panes):
            self.glass((x0 + k*w + (f*.5 if k else 0), y0, x0 + (k + 1)*w - (f*.5 if k < panes - 1 else 0), y1), kind, tint)
        if bar:
            self.fill((x0, bar - f*.5, x1, bar + f*.5), frame, METAL, -.5)
        if sill is not None:
            self.fill((x0 - .1, y1 + f, x1 + .1, y1 + f + .09), sill, WALL, .6)
            self.shade((x0 - .1, y1 + .15, x1 + .1, y1 + .55), .78, 1)
            for x in (x0 - .04, x1 - .02):                            # rain runs down from the ends of a sill
                self.shade((x, y1 + .15, x + .07, y1 + 1.0), .80, 1)

    def cooler(self, x, y):
        """The outdoor half of an air conditioner, .8 m wide and .6 m high, with its pipe."""
        self.fill((x - .04, y - 1.5, x + .04, y - .3), (188, 184, 172), METAL, .4)
        self.fill((x, y - .6, x + .8, y), (182, 182, 174), METAL, 1)
        self.fill((x + .07, y - .54, x + .55, y - .06), (92, 94, 92), METAL, .6)
        self.fill((x + .62, y - .5, x + .74, y - .1), (134, 134, 128), METAL, .8)
        self.shade((x, y, x + .8, y + .07), .5, .7)

    def washing(self, x0, x1, y):
        self.fill((x0, y, x1, y + .035), (196, 198, 198), METAL, .8)
        x = x0 + .1
        while x < x1 - .4:
            w, h = self.rng.uniform(.28, .55), self.rng.uniform(.45, .85)
            tone = [(176, 176, 172), (108, 122, 142), (142, 92, 88), (164, 156, 132), (82, 86, 96), (168, 168, 166)][self.rng.integers(6)]
            self.fill((x, y + .03, min(x + w, x1), y + h), tone, WALL, .8, .03)
            x += w + self.rng.uniform(.04, .3)


@lru_cache(None)
def panes():
    """Dark rooms seen through windows, cut out of two photographed fronts."""
    a, b = np.asarray(load("facade_office")), np.asarray(load("facade_flats"))
    out = [a[r*256 + 16:r*256 + 240, c*128 + 8:c*128 + 62] for r in range(8) for c in range(16)]
    w = 2048/12
    for r in range(12):
        for c in range(12):
            x, y = int(c*w + 28), int(r*w + 32)
            out.append(b[y:y + 104, x:x + 56])
    return [q for q in out if q.mean() < 62]                          # those without blinds


def wall_photo(name, tone, metres):
    path = "wall_" + name if name not in ("concrete", "plaster") else name
    im = toned(path, tone, None, .45 if name == "plaster" else 1.1, .35)
    # a whole number of repeats, or the seam would show at the edge of the picture
    nx, ny = max(1, round(COLS*BAY/metres)), max(1, round(ROWS*FLOOR/metres))
    w, h = -(-N//nx), -(-N//ny)
    one = np.asarray(Image.fromarray(np.clip(im, 0, 255).astype("u1")).resize((w, h), Image.LANCZOS))
    return np.asarray(Image.fromarray(np.tile(one, (ny, nx, 1))).resize((N, N), Image.BICUBIC), float)


def paint(name, seed=0):
    """One front as (colour, roughness, relief), each a picture. Storeys start at the top edge, bays at the left one."""
    table = FRONTS if name in FRONTS else usa.FRONTS
    q = table[name]
    c = Front(seed + sorted(table).index(name)*17)
    photo = wall_photo(*q["wall"])
    c.a[:] = photo
    trim, tone, rng = np.array(q["trim"], float), np.array(q["wall"][1], float), c.rng
    plan = q["plan"]
    for r in range(ROWS):
        y = r*FLOOR
        for k in range(COLS):
            x = k*BAY
            LAYOUT[plan](c, q, x, y, r, k, trim, tone, rng, photo)
        if plan in ("shared", "wide", "homes", "sparse"):
            c.fill((0, y, COLS*BAY, y + .035), tone*.55, WALL, -.4)         # the joint between two storeys
    # dirt: runs down from the top of each part of the wall, and a little more at the bottom
    run = np.repeat(np.asarray(Image.fromarray((rng.random((1, 128))*255).astype("u1")).resize((N, 1), Image.BICUBIC), float), N, 0)/255
    c.a *= np.where(c.rough > 150, .90 + .14*run, 1)[..., None]
    h = np.asarray(Image.fromarray(((c.high + 1.5)*80).clip(0, 255).astype("u1")).filter(ImageFilter.GaussianBlur(.8)), float)/80
    h = h + (photo.mean(2)/photo.mean() - 1)*.25*(c.rough > 150)
    gx, gy = (np.roll(h, 1, 1) - np.roll(h, -1, 1))*.7, (np.roll(h, -1, 0) - np.roll(h, 1, 0))*.7
    n = np.stack([gx, gy, np.ones_like(gx)], -1)
    n = n/np.linalg.norm(n, axis=2, keepdims=True)
    pic = lambda v: Image.fromarray(np.clip(v, 0, 255).astype("u1"))
    return pic(c.a), pic(c.rough), pic((n*.5 + .5)*255)


# ---------------------------------------------------------------- one bay of one storey, each
def balcony(c, q, x, y, r, k, trim, tone, rng, photo):
    """A flat's balcony: a recess in shade with a sliding door, closed off by a railing. Every second bay has a partition."""
    c.fill((x, y, x + BAY, y + FLOOR), tone*.60, WALL, -1, .03)
    c.shade((x, y + .14, x + BAY, y + 1.5), .42, 1)
    c.window(x + .45, y + .75, x + 2.55, y + 2.95, 2, (70, 70, 70))
    if rng.random() < .24:
        c.washing(x + .3, x + 2.7, y + .95)
    if rng.random() < .5:
        c.cooler(x + 2.25, y + 3.1)
    if k % 2 == 0:
        c.fill((x, y + .14, x + .09, y + FLOOR), (176, 176, 170), WALL, .2)
        c.shade((x + .09, y + .14, x + .35, y + FLOOR), .7, .7)
    c.fill((x, y, x + BAY, y + .16), trim, WALL, 1)                          # edge of the slab above
    top, low = y + 2.2, y + FLOOR
    if q["rail"] == "solid":
        s = c.box(x, top, x + BAY, low)
        c.a[s], c.rough[s], c.high[s] = photo[s]*1.04, WALL, 1.1
    elif q["rail"] == "glass":
        s = c.box(x, top + .06, x + BAY, low)
        c.a[s] = c.a[s]*.30 + np.array((138, 154, 152))*.62
        c.rough[s], c.high[s] = METAL, 1.0
        for u in (0, BAY/2):
            c.fill((x + u, top, x + u + .05, low), (150, 152, 150), METAL, 1.2)
    else:
        for u in np.arange(0, BAY - .01, BAY/24):
            c.fill((x + u, top, x + u + .035, low - .1), (64, 58, 52), METAL, 1.1)
        c.fill((x, low - .12, x + BAY, low), trim, METAL, 1.1)
    c.fill((x, top - .03, x + BAY, top + .05), (150, 150, 146) if q["rail"] != "bars" else (64, 58, 52), METAL, 1.3)


def gallery(c, q, x, y, r, k, trim, tone, rng, photo):
    """The back of a block of flats: an open corridor with a door, a barred window and a meter box for every flat."""
    c.fill((x, y, x + BAY, y + FLOOR), tone*.74, WALL, -1, .03)
    c.shade((x, y + .2, x + BAY, y + 1.5), .46, 1)
    door = [(92, 98, 90), (104, 78, 62), (84, 92, 104)][k//2 % 3]
    c.fill((x + .35, y + .95, x + 1.25, y + 3.3), door, METAL, -.8)
    c.fill((x + 1.12, y + 2.1, x + 1.18, y + 2.3), (190, 190, 186), METAL, -.5)
    c.fill((x + .55, y + .32, x + 1.0, y + .42), (222, 220, 200), METAL, -.5)
    c.window(x + 1.65, y + 1.1, x + 2.75, y + 2.0, 2, (120, 120, 116), kind="frost")
    for u in np.arange(1.65, 2.76, .11):
        c.fill((x + u, y + 1.05, x + u + .025, y + 2.05), (168, 168, 164), METAL, -.3)
    c.fill((x, y, x + BAY, y + .20), trim, WALL, 1)
    s = c.box(x, y + 2.2, x + BAY, y + FLOOR)
    c.a[s], c.rough[s], c.high[s] = photo[s]*1.02, WALL, 1.1
    c.fill((x, y + 2.15, x + BAY, y + 2.24), trim*1.1, WALL, 1.3)
    if k % 3 == 0:
        c.fill((x + .02, y, x + .30, y + FLOOR), tone*.96, WALL, 1.2)


def homes(c, q, x, y, r, k, trim, tone, rng, photo):
    """A small house or block: sliding windows with a shutter box beside or above, a cooler on its bracket, a drainpipe."""
    big = (k + r//7) % 2 == 0
    w, h = (1.75, 1.35) if big else (1.05, .95)
    x0, y0 = x + (BAY - w)/2, y + 1.0
    c.window(x0, y0, x0 + w, y0 + h, 2, (88, 84, 78) if tone[2] < 160 else (196, 196, 194), trim, kind=None if big else rng.choice(["frost", "curtain"]))
    if big:
        c.fill((x0 - .1, y0 - .32, x0 + w + .1, y0 - .06), trim*1.1, METAL, .9)        # the box a shutter rolls into
        c.shade((x0 - .1, y0 - .06, x0 + w + .1, y0 + .12), .7, .9)
        if rng.random() < .35:
            drop = y0 + h*rng.choice([.45, 1.0])
            s = (x0, y0, x0 + w, drop)
            c.fill(s, (164, 162, 154), METAL, -.3)
            for v in np.arange(y0, drop, .12):
                c.shade((x0, v, x0 + w, v + .03), .72, .72)
    if rng.random() < .45:
        c.cooler(x + (.15 if k % 2 else BAY - .95), y + FLOOR - .25)
    if k % 3 == 1:
        c.fill((x + .03, y, x + .11, y + FLOOR), trim*.9, METAL, .8)


def shared(c, q, x, y, r, k, trim, tone, rng, photo):
    """One small business to a storey: a wide window of four panes, often with the firm's name in film on the glass."""
    if k % 3 == 2:                                                   # lift and stairs
        c.window(x + 1.2, y + 1.0, x + 2.0, y + 2.3, 1, (70, 70, 70), kind="frost")
        c.fill((x + .2, y + 2.6, x + .9, y + 2.95), (120, 120, 116), METAL, .4)
        for v in np.arange(2.62, 2.94, .07):
            c.shade((x + .2, y + v, x + .9, y + v + .03), .5, .5)
        return
    c.window(x + (.18 if k % 3 == 0 else .03), y + .85, x + BAY - (.18 if k % 3 == 1 else .03), y + 2.55, 3, (66, 66, 68), trim, tint=(1.05, 1.08, 1.1))
    firm = (r*5 + k//3*3 + c.shift) % 9
    if firm < len(FIRMS) and k % 3 == 1:                              # the film covers the lower half of both bays
        words, back, ink = FIRMS[firm]
        s = c.box(x - BAY + .18, y + 1.66, x + BAY - .18, y + 2.46)
        h, w = c.a[s].shape[:2]
        im = Image.new("RGB", (w, h), back)
        write(ImageDraw.Draw(im), words, "gothic_black", (w//16, 2, w - w//16, h - 2), ink, .86)
        c.a[s] = np.where((c.rough[s] == GLASS)[..., None], np.asarray(im, float)*.80, c.a[s])


def sparse(c, q, x, y, r, k, trim, tone, rng, photo):
    """A workshop or store in metal sheet, with few windows, vents and a pipe."""
    if (k + 2*r) % 4 == 0:
        c.window(x + .7, y + 1.1, x + 2.5, y + 2.1, 2, (150, 152, 152), trim, kind=rng.choice(["frost", "room"]))
    elif (k + r) % 5 == 1:
        c.fill((x + 1.1, y + .9, x + 1.8, y + 1.5), (110, 112, 112), METAL, .6)
        for v in np.arange(.94, 1.5, .09):
            c.shade((x + 1.1, y + v, x + 1.8, y + v + .04), .5, .5)
        c.shade((x + 1.15, y + 1.5, x + 1.75, y + 2.6), .72, 1)
    if k % 6 == 4:
        c.fill((x + .1, y, x + .24, y + FLOOR), trim*1.15, METAL, .9)


def wide(c, q, x, y, r, k, trim, tone, rng, photo):
    """One large window to a bay in a calm wall. Cast concrete keeps the holes of its formwork."""
    c.window(x + .35, y + .8, x + BAY - .35, y + 2.7, 2, tuple(trim), bar=y + 2.2)
    c.shade((x + .3, y + 2.76, x + BAY - .3, y + 3.1), .82, 1)
    if q["wall"][0] == "concrete":
        for u in (.14, BAY - .18):
            for v in (.5, 1.7, 2.9):
                c.fill((x + u, y + v, x + u + .05, y + v + .05), tone*.45, WALL, -.5)


def slots(c, q, x, y, r, k, trim, tone, rng, photo):
    """Tall narrow windows deep in polished stone."""
    for u in (.45, 1.95):
        c.fill((x + u - .12, y + .42, x + u + .92, y + 3.05), tone*.42, WALL, -.6)
        c.window(x + u, y + .55, x + u + .8, y + 2.95, 1, tuple(trim), kind=rng.choice(["room", "blind"], p=[.7, .3]), bar=y + 1.3)


def bands(c, q, x, y, r, k, trim, tone, rng, photo):
    """Windows in an unbroken row between bands of tile."""
    c.fill((x, y + .78, x + BAY, y + 2.62), trim, METAL, -.5)
    kind = "blind" if (r*7 + k//2*3) % 5 == 0 else None
    for u in (0, BAY/2):
        c.glass((x + u + .03, y + .84, x + u + BAY/2 - .03, y + 2.56), kind or "room", (1.0, 1.06, 1.1))
    c.shade((x, y + 2.62, x + BAY, y + 2.85), .7, 1)


def curtain(c, q, x, y, r, k, trim, tone, rng, photo):
    """Glass from floor to floor behind thin metal bars, with a dull pane in front of each slab."""
    c.fill((x, y, x + BAY, y + FLOOR), trim, METAL, 0, .02)
    for u in (0, BAY/2):
        s = c.box(x + u + .03, y + .03, x + u + BAY/2 - .03, y + .95)
        c.a[s], c.rough[s], c.high[s] = photo[s]*.78, GLASS + 26, -.6
        c.glass((x + u + .03, y + 1.0, x + u + BAY/2 - .03, y + FLOOR - .02), rng.choice(["room", "blind"], p=[.82, .18]), (.92, 1.12, 1.2))


def louvres(c, q, x, y, r, k, trim, tone, rng, photo):
    """Upright metal blades in front of the glass, and a slab at each floor."""
    c.fill((x, y, x + BAY, y + .42), tone, WALL, 0)
    c.glass((x, y + .42, x + BAY/2, y + FLOOR), "room")
    c.glass((x + BAY/2, y + .42, x + BAY, y + FLOOR), "room")
    for u in np.arange(0, BAY - .01, BAY/6):
        c.fill((x + u, y + .3, x + u + .16, y + FLOOR), trim, METAL, 1)
        c.shade((x + u + .16, y + .42, x + u + .27, y + FLOOR), .5, .5)
    c.fill((x, y + .30, x + BAY, y + .42), trim*.8, METAL, 1.1)


LAYOUT = dict(balcony=balcony, gallery=gallery, homes=homes, shared=shared, sparse=sparse, wide=wide, slots=slots, bands=bands, curtain=curtain, louvres=louvres, **usa.LAYOUT)


if __name__ == "__main__":
    names = sys.argv[2:] or list(ALL)
    size = 480
    sheet = Image.new("RGB", (4*size, -(-len(names)//4)*size))
    for n, name in enumerate(names):
        one = paint(name, 7)[0].resize((size, size), Image.LANCZOS)
        ImageDraw.Draw(one).text((6, 4), name, fill=(255, 230, 0))
        sheet.paste(one, (n % 4*size, n//4*size))
    sheet.save(sys.argv[1])
