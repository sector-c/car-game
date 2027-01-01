"""City textures, painted by code: facades with their lit windows, shop fronts, signs, paving and tunnel walls.

The facades and signs come as two pictures, what you see by day and the light they give off at night. All names are invented.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from textures import image, mix, noise, step

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "carkit", "fonts")
FACES = ("barlowcondensed/BarlowCondensed-ExtraBold.ttf", "kronaone/KronaOne-Regular.ttf", "racingsansone/RacingSansOne-Regular.ttf",
         "squadaone/SquadaOne-Regular.ttf", "syncopate/Syncopate-Bold.ttf", "yellowtail/Yellowtail-Regular.ttf")
STYLES = ("ribbon", "punched", "glass", "flats", "brick", "fins")
BAY, FLOOR, CELLS = 3.2, 3.4, 8             # metres per window and per storey, and how many of each a facade picture holds
WARM = np.array([(255, 206, 138), (255, 226, 176), (238, 242, 226), (206, 228, 255), (255, 190, 110)], float)
NAMES = ("Nagi Noodles", "Umbra Coffee", "KESTREL TYRES", "Paper Moon", "ORBITO", "Halfmoon Hotel", "TANUMA RADIO", "Blue Heron", "VOLTRA",
         "Sugar Tram", "MIRADOR", "Pine & Salt", "NOVA DENKI", "Harbour Gin", "OKTO", "Lantern Films")
SHOPS = ("Umbra Coffee", "NAGI", "Books", "VOLTRA", "Sugar Tram", "24 MART", "Paper Moon", "OKTO")
BLADES = ("HOTEL", "RADIO", "BOOKS", "OKTO", "KARAOKE", "TEA", "NOODLES", "CINEMA")
INKS = (((196, 36, 34), (250, 246, 236)), ((22, 58, 128), (246, 246, 240)), ((244, 196, 44), (28, 26, 30)), ((18, 110, 92), (248, 244, 226)),
        ((30, 28, 34), (250, 120, 60)), ((240, 238, 230), (190, 30, 60)), ((226, 100, 34), (255, 250, 236)), ((92, 44, 120), (250, 226, 120)))


def font(k, size):
    return ImageFont.truetype(os.path.join(FONTS, FACES[k % len(FACES)]), size)


def fitted(d, text, k, box, fill, most=.78):
    """Text as large as the box allows, in the middle of it."""
    x0, y0, x1, y1 = box
    f = font(k, 100)
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    f = font(k, max(8, int(100*min((x1 - x0)*.86/(r - l), (y1 - y0)*most/(b - t)))))
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.text(((x0 + x1 - l - r)/2, (y0 + y1 - t - b)/2), text, font=f, fill=fill)


# ---------------------------------------------------------------- facades
WINDOWS = {"ribbon": [(0, 1, .22, .74)], "punched": [(.20, .80, .20, .74)], "glass": [(.02, .98, .03, .80)], "flats": [(.07, .46, .14, .92), (.54, .93, .14, .92)],
           "brick": [(.13, .42, .20, .76), (.58, .87, .20, .76)], "fins": [(.14, .86, .08, .88)]}
LIT = {"ribbon": .46, "punched": .40, "glass": .42, "flats": .40, "brick": .36, "fins": .42}


def facade(style, seed, wall, night):
    """One picture of 8 by 8 windows, and at night a second one of the light in them."""
    n, c = 1024, 1024//CELLS
    rng = np.random.default_rng(seed)
    wall = np.array(wall, float)
    a = mix(wall*.80, wall*1.10, .5*noise(n, .5, seed) + .5*noise(n, .02, seed + 1, .4))
    a *= (.90 + .14*np.repeat(noise(n, .05, seed + 2)[:1], n, 0))[..., None]                  # rain streaks
    if style == "brick":
        y, x = np.mgrid[:n, :n]
        seam = (y % 8 < 1) | ((x + (y//8 % 2)*10) % 20 < 1)
        a = np.where(seam[..., None], a*.72, a*(.9 + .2*rng.random((n//8, n//20 + 1)))[y//8, x//20][..., None])
    a[np.arange(0, n, c)[:, None] + np.arange(3)] *= .70                                      # a joint at every floor
    glow = np.zeros((n, n, 3))
    for row in range(CELLS):
        on, tone = rng.random() < LIT[style], WARM[rng.integers(len(WARM))]
        for col in range(CELLS):
            if style in ("flats", "brick", "punched") or rng.random() < .28:                  # offices light up in runs, homes one by one
                on = rng.random() < LIT[style]
                if style in ("flats", "brick"):
                    tone = WARM[rng.integers(len(WARM))]
            for u0, u1, v0, v1 in WINDOWS[style]:
                x0, x1, y0, y1 = int((col + u0)*c), int((col + u1)*c), int((row + v0)*c), int((row + v1)*c)
                h, w = y1 - y0, x1 - x0
                v = np.linspace(0, 1, h)[:, None, None]
                if night:
                    a[y0:y1, x0:x1] = np.array([13, 16, 22])*(1.3 - .5*v)
                    if on:
                        inside = (1.05 - .60*v)*np.ones((h, w, 1))
                        inside *= .88 + .2*noise(64, .5, int(rng.integers(1e6)), 1.5)[np.arange(h)[:, None] % 64, np.arange(w)[None] % 64][..., None]
                        drop = int(h*rng.choice([0, 0, .25, .5]))
                        inside[:drop] *= .45
                        glow[y0:y1, x0:x1] = tone*inside*rng.uniform(.30, .85)
                else:
                    top = np.array((128, 160, 184) if style == "glass" else (92, 112, 128), float)*rng.uniform(.75, 1.15)
                    a[y0:y1, x0:x1] = top*(1 - v) + np.array([30, 38, 46])*v
                    drop = int(h*rng.choice([0, 0, 0, .25, .45]))
                    a[y0:y0 + drop, x0:x1] = np.array([176, 174, 164])*rng.uniform(.7, 1)
                frame = np.array([44, 47, 52]) if style in ("glass", "ribbon", "fins") else wall*.62
                for x in np.linspace(x0, x1 - 3, 3 if w > c*.7 else 2).astype(int):
                    a[y0:y1, x:x + 3] = frame
                    glow[y0:y1, x:x + 3] *= .15
                a[y0:y0 + 3, x0:x1] = frame*.7
                a[y1 - 3:y1, x0:x1] = wall*1.12
                glow[y0:y0 + 3, x0:x1] = glow[y1 - 3:y1, x0:x1] = 0
    return image(a), image(glow) if night else None


def shops(seed, night, w=2048, h=320):
    """Eight shop fronts side by side, 25.6 m long and 4 m high."""
    rng = np.random.default_rng(seed)
    im, gl = Image.new("RGB", (w, h), (70, 68, 66)), Image.new("RGB", (w, h))
    d, g = ImageDraw.Draw(im), ImageDraw.Draw(gl)
    c = w//len(SHOPS)
    for k, name in enumerate(SHOPS):
        x, (back, ink) = k*c, INKS[(k*3 + seed) % len(INKS)]
        d.rectangle([x + 8, 14, x + c - 8, 92], fill=back)
        fitted(d, name, k + seed, (x + 12, 16, x + c - 12, 90), ink)
        if night:
            g.rectangle([x + 8, 14, x + c - 8, 92], fill=tuple(int(v*.50) for v in back))
            fitted(g, name, k + seed, (x + 12, 16, x + c - 12, 90), ink)
        glass = (250, 226, 180) if k % 3 else (226, 240, 250)
        for x0, x1 in ((x + 12, x + c*.62), (x + c*.66, x + c - 12)):
            d.rectangle([x0, 104, x1, h - 16], fill=(20, 22, 26) if night else (70, 82, 90))
            if night:
                g.rectangle([x0, 104, x1, h - 16], fill=tuple(int(v*.50) for v in glass))
            for gy in (176, 226, 276):                               # shelves of goods
                gx = x0 + 6
                while gx < x1 - 16:
                    t, tall = rng.uniform(.5, 1), rng.uniform(14, 34)
                    col = tuple(int(v) for v in (np.array([128, 116, 100]) + rng.normal(0, 34, 3)).clip(20, 220)*t)
                    wide = rng.uniform(8, 20)
                    d.rectangle([gx, gy - tall, min(x1 - 4, gx + wide), gy], fill=col if not night else (16, 16, 18))
                    if night:
                        g.rectangle([gx, gy - tall, min(x1 - 4, gx + wide), gy], fill=tuple(int(v*.55) for v in col))
                    gx += wide + rng.uniform(2, 14)
                (g if night else d).line([(x0, gy + 2), (x1, gy + 2)], fill=(60, 54, 46), width=4)
        d.rectangle([x + c*.62, 104, x + c*.66, h], fill=(36, 36, 40))
        d.rectangle([x, 0, x + 7, h], fill=(104, 100, 94))
    d.rectangle([0, h - 14, w, h], fill=(64, 62, 60))
    return im, gl if night else None


def signs(seed, names=NAMES):
    """Rooftop billboards, four across and four down, each twice as wide as high."""
    im = Image.new("RGB", (2048, 1024))
    d = ImageDraw.Draw(im)
    for k, name in enumerate(names[:16]):
        x, y, (back, ink) = k % 4*512, k//4*256, INKS[(k + seed + k//4*3) % len(INKS)]
        d.rectangle([x, y, x + 511, y + 255], fill=back)
        band = tuple(int(v*.8) for v in back)
        if k % 3 == 0:
            d.polygon([(x, y + 255), (x + 511, y + 255), (x + 511, y + 150), (x, y + 215)], fill=band)
        elif k % 3 == 1:
            d.ellipse([x + 330, y - 60, x + 640, y + 250], fill=band)
        else:
            d.rectangle([x, y + 196, x + 511, y + 255], fill=ink)
        d.rectangle([x + 512, y, x + 620, y + 255], fill=(0, 0, 0))
        fitted(d, name, k + seed, (x + 20, y + 24, x + 492, y + 192), ink, .72)
        d.rectangle([x, y, x + 511, y + 255], outline=(30, 30, 32), width=6)
    return im


def blades(seed):
    """Eight upright signs with stacked letters."""
    im = Image.new("RGB", (1024, 640))
    d = ImageDraw.Draw(im)
    for k, name in enumerate(BLADES):
        x, (back, ink) = k*128, INKS[(k*5 + seed) % len(INKS)]
        d.rectangle([x, 0, x + 127, 639], fill=back, outline=(34, 34, 36), width=5)
        each = 600/len(name)
        for i, ch in enumerate(name):
            fitted(d, ch, (k*3 + seed) % 4, (x + 16, 20 + i*each + 4, x + 112, 20 + (i + 1)*each - 4), ink, .86)
    return im


def route_signs(rows):
    """Overhead direction signs, one row each: straight on to the first place, turn off to the second."""
    im = Image.new("RGB", (1024, 256*max(1, len(rows))), (16, 92, 66))
    d = ImageDraw.Draw(im)
    for k, (ahead, turn) in enumerate(rows):
        y = k*256
        d.rectangle([0, y, 1023, y + 255], fill=(16, 92, 66))
        d.rounded_rectangle([10, y + 10, 1013, y + 245], 22, outline=(238, 242, 238), width=7)
        d.line([(600, y + 20), (600, y + 236)], fill=(238, 242, 238), width=5)
        d.polygon([(70, y + 196), (70, y + 110), (44, y + 110), (88, y + 54), (132, y + 110), (106, y + 110), (106, y + 196)], fill=(238, 242, 238))
        d.line([(650, y + 196), (650, y + 140), (716, y + 84)], fill=(238, 242, 238), width=32, joint="curve")
        d.polygon([(690, y + 50), (752, y + 52), (746, y + 116)], fill=(238, 242, 238))
        fitted(d, ahead, 0, (150, y + 40, 590, y + 216), (244, 246, 242), .58)
        fitted(d, turn, 0, (760, y + 40, 1004, y + 216), (244, 246, 242), .46)
    return im


# ---------------------------------------------------------------- ground and walls
def paving(seed, tone=(150, 146, 140), n=512):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[:n, :n]
    shade = (.86 + .22*rng.random((8, 9)))[y//64, (x + (y//64 % 2)*32)//64]
    a = np.array(tone)*shade[..., None]*(.84 + .26*noise(n, .03, seed, .5))[..., None]
    a[(y % 64 < 3) | ((x + (y//64 % 2)*32) % 64 < 3)] *= .68
    return image(a)


def lot(seed, n=1024):
    """Plain city ground: patched asphalt, so that it reads as yards and car parks."""
    a = mix((74, 74, 74), (112, 110, 106), .6*noise(n, .5, seed) + .4*noise(n, .01, seed + 1, .2))
    patch = np.floor(noise(n, .4, seed + 2, 2.4)*6)/6
    return image(a*(.84 + .26*patch)[..., None])


def parapet(seed, tone=(168, 166, 160), n=512):
    """Cast concrete with a joint every panel and dirt running down from the top."""
    a = mix(np.array(tone)*.80, np.array(tone)*1.06, .5*noise(n, .4, seed) + .5*noise(n, .02, seed + 1, .4))
    run = np.repeat(noise(n, .04, seed + 2, .8)[:1], n, 0)
    a *= (1 - .30*step(run, .55, .95)*np.linspace(1, .2, n)[:, None])[..., None]
    a[:, :4] *= .5
    return image(a)


def tiles(seed, n=512):
    a = mix((120, 128, 120), (162, 168, 156), .7*noise(n, .4, seed) + .3*noise(n, .05, seed + 1))
    a[np.arange(n) % 32 < 2] *= .62
    a[:, np.arange(n) % 32 < 2] *= .62
    return image(a)


def sound_panel(seed, n=512):
    """Punched metal panels between posts."""
    y, x = np.mgrid[:n, :n]
    a = np.array([150, 164, 172])*(.86 + .2*noise(n, .4, seed))[..., None]
    holes = ((x % 16 - 8)**2 + (y % 16 - 8)**2 < 14) & (y % 128 > 14) & (x % 256 > 20)
    a = np.where(holes[..., None], a*.52, a)
    a[(y % 128 < 4)] *= .55
    a[(x % 256 < 14)] = (104, 112, 118)
    return image(a)


def tunnel(seed, n=512):
    """Pale tiles below and bare concrete above, 5.2 m high."""
    a = np.asarray(tiles(seed, n), float)*1.15
    top = mix((104, 102, 98), (128, 126, 120), noise(n, .4, seed + 1))
    a[:int(n*.42)] = top[:int(n*.42)]
    a[int(n*.42):int(n*.45)] = (188, 120, 44)
    return image(a)


def washed(im, light, strength):
    """The same surface lit by lamps of one colour, as a picture of light."""
    return image(np.asarray(im, float)*np.array(light)*strength)
