"""City textures: photographed facades with their windows lit for the night, and shop fronts, signs and walls painted by code.

The facades and signs come as two pictures, what you see by day and the light they give off at night. All names are invented.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from photos import FACADES, load, toned
from textures import image, mix, noise, step

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "carkit", "fonts")
FACES = ("barlowcondensed/BarlowCondensed-ExtraBold.ttf", "kronaone/KronaOne-Regular.ttf", "racingsansone/RacingSansOne-Regular.ttf",
         "squadaone/SquadaOne-Regular.ttf", "syncopate/Syncopate-Bold.ttf", "yellowtail/Yellowtail-Regular.ttf")
STYLES = tuple(FACADES)
BAY, FLOOR = 3.2, 3.4                       # metres per window and per storey
GRID = {k: v[2:4] for k, v in FACADES.items()}        # windows across and storeys up in each facade picture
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
LIT = dict(ribbon=.46, punched=.40, glass=.24, flats=.40, brick=.36, fins=.42, stone=.40, piers=.38, office=.44, slab=.34)
HOMES = ("flats", "brick", "punched", "slab")


def facade(style, seed, wall, night):
    """A photographed front: its colours, the light in its windows at night, its relief and how rough it is."""
    rng = np.random.default_rng(seed)
    a = np.asarray(load("facade_" + style), float)
    rough = np.asarray(load(f"facade_{style}_rough", "L").resize((a.shape[1], a.shape[0])), float)
    pane = step(54 - rough, 0, 18)[..., None]                                   # smooth parts are glass
    solid = a[pane[..., 0] < .1]
    tone = solid.mean(0) if len(solid) > a.shape[0]*40 else a.mean((0, 1))*2
    a = a*(1 - pane)*(.35 + .65*np.array(wall, float)/tone) + a*pane*(1.15 if not night else .55)
    a = a.mean((0, 1)) + (a - a.mean((0, 1)))*1.22
    relief, slick = load(f"facade_{style}_relief"), image(np.dstack([rough*0, np.clip(rough*1.2, 14, 255), rough*0]))
    if not night:
        return image(a), None, relief, slick
    n, (cols, rows) = a.shape[0], GRID[style]
    light = np.zeros((rows, cols, 3))
    for row in range(rows):
        on, warm = False, WARM[0]
        for col in range(cols):
            if col == 0 or style in HOMES or rng.random() < .3:                 # offices light up in runs, homes one by one
                on, warm = rng.random() < LIT[style], WARM[rng.integers(len(WARM))]
            light[row, col] = warm/255*on*rng.uniform(.45, 1)
    wide = n//cols
    bare = 1 - sum(pane[:, k*wide:(k + 1)*wide, 0].mean(0) for k in range(cols))/cols
    wall_at = int(np.argmax(np.convolve(np.tile(bare, 3), np.ones(wide//5), "same")[wide:2*wide]))       # the wall between two windows
    lamp = light[np.minimum(np.arange(n)*rows//n, rows - 1)][:, (np.arange(n) - wall_at)*cols//n % cols]
    inside = np.asarray(load("facade_" + style), float)
    seen = inside.mean(2, keepdims=True)/max(1, np.median(inside[pane[..., 0] > .6]))            # furniture and blinds show against the light
    fall = (1.05 - .45*((np.arange(n)*rows/n) % 1))[:, None, None]
    return image(a), image(np.array([150, 150, 150])*(.55 if style == "glass" else 1)*np.clip(seen, .15, 1.5)*lamp*pane*fall), relief, slick


def shops(seed, night, w=2048, h=320):
    """Eight shop fronts side by side, 25.6 m long and 4 m high."""
    rng = np.random.default_rng(seed)
    im, gl = Image.new("RGB", (w, h), (70, 68, 66)), Image.new("RGB", (w, h))
    d, g = ImageDraw.Draw(im), ImageDraw.Draw(gl)
    c = w//len(SHOPS)
    rooms = load("facade_office")
    for k, name in enumerate(SHOPS):
        x, (back, ink) = k*c, INKS[(k*3 + seed) % len(INKS)]
        d.rectangle([x + 8, 14, x + c - 8, 92], fill=back)
        fitted(d, name, k + seed, (x + 12, 16, x + c - 12, 90), ink)
        if night:
            g.rectangle([x + 8, 14, x + c - 8, 92], fill=tuple(int(v*.50) for v in back))
            fitted(g, name, k + seed, (x + 12, 16, x + c - 12, 90), ink)
        # Behind the glass: a storey of the office photo, with its furniture and the people in it
        for x0, x1 in ((x + 12, int(x + c*.62)), (int(x + c*.66), x + c - 12)):
            row, col = int(rng.integers(8))*256, int(rng.integers(0, 2048 - 400))
            view = np.asarray(rooms.crop((col, row + 14, col + int((x1 - x0)*.95), row + 244)).resize((x1 - x0, h - 120), Image.LANCZOS), float)
            seen = view.mean(2, keepdims=True)/np.median(view)
            fall = np.linspace(1.15, .6, h - 120)[:, None, None]
            if night:
                tone = np.array((250, 214, 160) if k % 3 else (214, 232, 250))
                im.paste((16, 17, 20), (x0, 104, x1, h - 16))
                gl.paste(image(tone*.60*np.clip(seen, .12, 1.5)*fall), (x0, 104))
            else:
                im.paste(image(view*1.5*fall + np.array([14, 18, 22])), (x0, 104))
            for bar in np.linspace(x0, x1, 3 if x1 - x0 < 110 else 4)[1:-1]:
                d.rectangle([bar - 2, 104, bar + 2, h - 16], fill=(52, 54, 58))
                g.rectangle([bar - 2, 104, bar + 2, h - 16], fill=(0, 0, 0))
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
def paving(seed, tone=(112, 108, 103), n=1024):
    return image(toned("paving", tone, n, 1.2, .6))


def lot(seed, n=1024):
    """Plain city ground: patched asphalt, so that it reads as yards and car parks."""
    a = np.tile(toned("yard", (82, 82, 82), n//4, 1.2, .5), (4, 4, 1))
    patch = np.floor(noise(n, .4, seed + 2, 2.4)*6)/6
    return image(a*(.76 + .40*patch)[..., None])


def parapet(seed, tone=(132, 130, 125), n=1024):
    """Cast concrete with a joint every panel and dirt running down from the top."""
    a = mix(toned("concrete", tone, n, 1.3, .6), toned("stained", np.array(tone)*.8, n, 1.1, .6), .25 + .5*noise(n, .4, seed))
    run = np.repeat(noise(n, .02, seed + 2, .8)[:1], n, 0)
    a *= (1 - .42*step(run, .50, .92)*np.linspace(1, .15, n)[:, None])[..., None]
    a[:, :6] *= .4
    return image(a)


def tiles(seed, n=1024):
    dirt = .5*noise(n, .4, seed) + .5*np.repeat(noise(n, .03, seed + 1, .8)[:1], n, 0)
    return image(toned("tiles", (132, 138, 130), n, 1.6, .5)*(1.08 - .26*dirt)[..., None])


def sound_panel(seed, n=512):
    """Punched metal panels between posts."""
    y, x = np.mgrid[:n, :n]
    a = np.array([150, 164, 172])*(.86 + .2*noise(n, .4, seed))[..., None]
    holes = ((x % 16 - 8)**2 + (y % 16 - 8)**2 < 14) & (y % 128 > 14) & (x % 256 > 20)
    a = np.where(holes[..., None], a*.52, a)
    a[(y % 128 < 4)] *= .55
    a[(x % 256 < 14)] = (104, 112, 118)
    return image(a)


def tunnel(seed, n=1024):
    """Pale tiles below and bare concrete above, 5.2 m high."""
    a = np.asarray(tiles(seed, n), float)*1.15
    a[:int(n*.42)] = toned("stained", (104, 102, 98), n, 1.1, .5)[:int(n*.42)]
    a[int(n*.42):int(n*.45)] = (188, 120, 44)
    return image(a)


def washed(im, light, strength):
    """The same surface lit by lamps of one colour, as a picture of light."""
    return image(np.asarray(im, float)*np.array(light)*strength)


def marks(seed, n=512):
    """Road paint in four cells: a word, straight on, turn right, and a round cover."""
    im = Image.new("L", (n*4, n*2))
    d = ImageDraw.Draw(im)
    word = Image.new("L", (n, n//2))
    fitted(ImageDraw.Draw(word), "SLOW", 0, (4, 4, n - 4, n//2 - 4), 255, .95)
    im.paste(word.resize((n, n*2)), (0, 0))
    for k in (1, 2):
        x = k*n + n//2
        if k == 1:
            d.rectangle([x - 42, 430, x + 42, 1000], fill=255)
            d.polygon([(x, 20), (x - 180, 450), (x + 180, 450)], fill=255)
        else:
            d.rectangle([x - 120, 430, x - 36, 1000], fill=255)
            d.rectangle([x - 120, 330, x + 60, 470], fill=255)
            d.polygon([(x + 230, 400), (x + 40, 170), (x + 40, 630)], fill=255)
    a = np.asarray(im, float)/255
    worn = step(.5*noise(n*4, .1, seed)[:n*2] + .5*noise(n*4, .01, seed + 1, .3)[:n*2], .26, .44)
    out = np.zeros((n*2, n*4, 4)) + np.array([226, 224, 214, 0])
    out[..., 3] = 255*a*worn
    y, x = np.mgrid[-1:1:n*2j, -1:1:n*1j]
    q = np.hypot(x, y)
    grid = (np.abs(np.sin(x*22)) > .35) & (np.abs(np.sin(y*22)) > .35)
    out[:, n*3:, :3] = np.where(((q > .86) | grid)[..., None], (74, 72, 70), (34, 34, 36))
    out[:, n*3:, 3] = 255*(q < .97)
    return image(out)


def chain_link(n=512):
    y, x = np.mgrid[:n, :n]/n*8*np.pi
    wire = (np.abs(np.sin(x + y)) < .20) | (np.abs(np.sin(x - y)) < .20)
    a = np.zeros((n, n, 4)) + np.array([150, 154, 156, 0])
    a[..., 3] = 255*wire
    return image(a)


def cooler(seed, n=256):
    """The face of a cooling unit: a fan behind its grille, and a slatted side."""
    y, x = np.mgrid[:n, :n]
    a = np.array([186, 186, 178])*(.84 + .2*noise(n, .3, seed))[..., None]
    q = np.hypot(x - 92, y - 128)
    a[q < 82] *= .30
    a[(q < 82) & (q % 12 < 3)] = (128, 128, 124)
    a[(x > 192) & (x < 244) & (y % 16 < 6) & (y > 20) & (y < 236)] *= .45
    a[:5] *= .5; a[-5:] *= .4; a[:, :5] *= .6; a[:, -5:] *= .6
    return image(a)
