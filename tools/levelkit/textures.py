"""Every texture a level uses: free photos (see photos.py) brought to the level's own colours, with wear and joints painted on."""
import functools
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from photos import load, toned


def noise(n, scale, seed, beta=2.0, m=None):
    """Tileable noise, 0 to 1. scale is the size of its largest blotches as a share of the tile."""
    m = m or n
    rng = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(m)[:, None]*m, np.fft.fftfreq(n)[None]*n
    f = np.hypot(fx, fy)
    amp = np.where(f < .5, 0, 1/np.maximum(f, 1/scale)**(beta/2 + .5))
    a = np.fft.ifft2(amp*np.exp(2j*np.pi*rng.random((m, n)))).real
    lo, hi = np.percentile(a, [1, 99])
    return np.clip((a - lo)/(hi - lo), 0, 1)


def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return np.asarray(a, float)*(1 - t) + np.asarray(b, float)*t


def step(a, lo, hi):
    t = np.clip((a - lo)/(hi - lo), 0, 1)
    return t*t*(3 - 2*t)


def image(a):
    return Image.fromarray(np.clip(a, 0, 255).astype("u1"))


def cracks(n, seed, width=.012):
    a = noise(n, .25, seed, 1.9)
    return np.clip(1 - abs(a - .5)/width, 0, 1)*(noise(n, .3, seed + 1) > .55)


# ---------------------------------------------------------------- ground
def road(surface, seed, p):
    """The full road width across, 8 m along. Wheel tracks and edges are painted in."""
    n = 1024
    u = (np.arange(n) + .5)/n
    wobble = (noise(n, .3, seed + 9)[:, :1] - .5)*.02
    x = abs(u[None] + wobble - .5)*2                                        # 0 in the middle, 1 at the edge
    lane = np.abs(np.abs(x - .5) - .22)                                     # four wheel tracks, two per lane
    track = np.exp(-(lane/.09)**2)
    grit, big, mid = noise(n, .01, seed, .2), noise(n, .5, seed + 1), noise(n, .08, seed + 2, 1.2)
    edge = step(x + (mid - .5)*.10, .90, 1.0)
    base = {k.rstrip("2"): v for k, v in p["road"].items()}[surface]
    a = mix(np.array(base)*.80, np.array(base)*1.20, .4*big + .6*mid)
    close = toned("snow" if surface == "Snow" else "gravel", (1, 1, 1), 1024//3, 1.0, .3)     # single stones, three times across
    a = a*np.tile(close, (4, 4, 1))[:n, :n] if surface not in ("Tarmac", "Tunnel") else a
    if surface in ("Tarmac", "Tunnel"):
        a = a*(1 - .20*track[..., None])
        stones = noise(n, .006, seed + 3, .1) > .86
        a = mix(a, (168, 166, 160), stones*.45)
        a = mix(a, (24, 24, 26), .7*cracks(n, seed + 4))
        a = mix(a, p["shoulder"], edge*.7)
    else:
        ruts = np.exp(-((np.abs(x - .36))/.13)**2)
        a = a*(1 - .24*(ruts*(.6 + .8*mid))[..., None])
        stones = noise(n, .012, seed + 3, .3)
        a = mix(a, np.array(base)*1.5, step(stones, .74, .9)*(1 - ruts)*.6)
        a = mix(a, np.array(base)*.45, step(1 - stones, .8, .95)*.5)
        a = mix(a, p["shoulder"], edge*.6)
    return image(a)


def grass(seed, p, n=1024):
    lo, hi = np.array(p["grass"][0], float), np.array(p["grass"][1], float)
    if (lo + hi).mean()/2 > 150:                                # a snowy level
        return image(toned("snow", (lo + hi)/2*1.03, n, 1.1, .3))
    a = mix(toned("grass", lo*.62 + hi*.30, n, 1.2, .25), toned("moss", (lo + hi)*.43, n, 1.15, .4), step(noise(n, .3, seed), .45, .7)*.7)
    return image(mix(a, toned("earth", p["earth"], n, 1.1, .6), step(noise(n, .2, seed + 3), .70, .92)*.7))


def hillside(seed, p, n=2048):
    """Forty metres of mountain meadow in one picture: short turf, damp hollows, worn earth and scattered stones, all close in tone."""
    lo, hi = np.array(p["grass"][0], float), np.array(p["grass"][1], float)
    mean = (lo + hi)/2
    near = lambda name, tone, times, contrast, keep: np.tile(toned(name, tone, n//times, contrast, keep), (times, times, 1))
    lumps, blots, big = noise(n, .035, seed, 1.1), noise(n, .10, seed + 1, 1.3), noise(n, .5, seed + 2, 1.8)
    a = mix(near("grass", mean, 8, .85, .20), near("moss", mean*[1.0, .96, .86], 4, .85, .35), step(blots, .42, .74)*.75)
    a = a*(.80 + .22*lumps + .18*big)[..., None]
    a = mix(a, near("earth", np.array(p["earth"])*.80, 8, .9, .5), step(.6*blots + .4*noise(n, .012, seed + 3, .6), .62, .78)*.6)
    stones = step(noise(n, .006, seed + 4, .25)*.7 + .3*blots, .70, .78)
    return image(mix(a, near("rock", np.array(p["rock"][1])*1.05, 4, 1.0, .3), stones*.65))


def track(surface, seed, p, n=1024, m=4096):
    """A loose road, its full width across and 32 m along, with its own ragged edges: packed stones between the wheels, smooth ruts,
    dust at the sides, then turf that grows in. One long picture, so that no pothole comes back before the next bend."""
    base = np.array({k.rstrip("2"): v for k, v in p["road"].items()}[surface], float)
    long = lambda scale, k, beta: noise(m, scale, seed + k, beta)[:, :n]
    fine, mid, big = long(.004, 1, .5), long(.03, 2, 1.2), long(.16, 3, 1.7)
    u = np.abs((np.arange(n) + .5)/n - .5)[None]*2 + .05*(big - .5)
    near = lambda name, tone, times, contrast, keep: np.tile(toned(name, tone, n//times, contrast, keep), (times*m//n, times, 1))
    rut = np.exp(-((u - .42)/.15)**2)
    a = mix(near("gravel", base*.98, 2, .95, .45), near("earth", base*1.06, 2, .9, .45), np.clip(.35 + .9*rut + .7*(mid - .5), 0, 1))
    a = a*(.80 + .22*big + .20*mid)[..., None]
    a = mix(a, base*[.70, .66, .58], step(.55*mid + .45*big, .62, .78)*.45*(.4 + rut))                       # damp, darker patches
    a = mix(a, base*1.28, step(fine*.75 + .25*mid, .72, .84)*(1 - .8*np.clip(rut, 0, 1))*.55)              # loose stones, out of the wheel tracks
    turf = np.tile(np.asarray(hillside(seed + 5, p, 1024), float), (m//1024, 1, 1))
    edge = u + .16*(mid - .5) + .10*(fine - .5)
    a = mix(a, np.array(p["earth"])*.62, step(edge, .84, .93)*.55)
    return image(mix(a, turf[:, :n]*.92, step(edge, .92, 1.0)*.95))


def shoulder(seed, p, n=1024):
    a = toned("earth", p["shoulder"], n, 1.25, .5)
    g = np.asarray(grass(seed + 5, p, n), float)
    return image(mix(a, g, step(noise(n, .15, seed + 1, 1.5), .55, .7)*.8))


def rock(seed, p, n=1024):
    return image(toned("rock", (np.array(p["rock"][0]) + np.array(p["rock"][1]))*.47, n, 1.25, .55))


def wall(seed, p, n=1024):
    """Coursed stone blocks in mortar."""
    stain = step(noise(n, .4, seed + 1)*.6 + noise(n, .05, seed + 2)*.4, .5, .8)
    return image(mix(toned("blocks", np.array(p["concrete"])*.72, n, 1.05, .4), np.array(p["grass"][0])*.55, stain*.35))


def concrete(seed, p, n=512):
    a = toned("stained", np.array(p["concrete"])*.86, n, .9, .4)
    a[:8] *= .55
    return image(a)


def paint(seed, color=(226, 224, 214), n=256):
    worn = step(noise(n, .15, seed, 1.0)*.5 + noise(n, .02, seed + 1, .3)*.5, .24, .40)
    a = np.zeros((n, n, 4)) + np.array([*color, 0])
    a[..., :3] *= (.8 + .25*noise(n, .05, seed + 2))[..., None]
    a[..., 3] = 255*worn
    return image(a)


def skid(seed, n=256):
    a = np.zeros((n*2, n, 4))
    u = np.arange(n)/n
    for c, w in ((.18, .06), (.78, .06)):
        a[..., 3] += np.exp(-((u - c)/w)**2)[None]
    a[..., 3] *= 190*(.45 + .55*noise(n, .1, seed, 1, n*2))*np.sin(np.linspace(0, math.pi, n*2))[:, None]
    a[..., :3] = (16, 16, 17)
    return image(a)


def bark(seed, p, n=512):
    return image(toned("bark", np.array(p["bark"])*.9, n, 1.2, .5))


# ---------------------------------------------------------------- foliage
GRID = {"broad": (3, 3, 9), "oak": (3, 2, 6), "maple": (3, 3, 9), "sprig": (1, 3, 3)}        # leaves in one photo: across, down, all


@functools.lru_cache(maxsize=256)
def sprites(kind, size):
    """Every leaf of a photo in sixteen directions, as brightness around 1 and cover."""
    sheet = load("leaf_" + kind, "RGBA")
    across, down, _ = GRID[kind]
    w, h, out = sheet.width//across, sheet.height//down, []
    for k in range(across*down):
        one = sheet.crop((k % across*w, k//across*h, (k % across + 1)*w, (k//across + 1)*h))
        one = one.crop(one.getchannel("A").point(lambda v: 255*(v > 90)).getbbox())
        big = Image.new("RGBA", (max(one.size),)*2)
        big.paste(one, ((big.width - one.width)//2, (big.height - one.height)//2))
        turns = []
        for a in range(16):
            px = np.asarray(big.rotate(a*22.5, Image.BICUBIC).resize((size, size), Image.LANCZOS), float)
            grey, cover = px[..., :3].mean(2), px[..., 3]
            turns.append((np.clip(grey/max(1, grey[cover > 128].mean() if (cover > 128).any() else 1), .55, 1.6), np.clip(cover*(1.9 if kind == "sprig" else 1.2), 0, 255)))
        out.append(turns)
    return out


class Card:
    """Leaves drawn dark to light inside blobs, so each clump reads as a lit ball."""

    def __init__(self, w, h, seed):
        self.w, self.h, self.rng = w, h, np.random.default_rng(seed)
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.mean = []

    def leaf(self, kind, x, y, size, turn, col):
        """One photographed leaf or sprig in the wanted colour."""
        light, cover = sprites(kind, max(8, int(size/2 + .5)*4))[int(self.rng.integers(99)) % GRID[kind][2]][int(turn/math.pi*8) % 16]
        px = np.dstack([np.clip(light[..., None]*col, 0, 255), cover]).astype("u1")
        im = Image.fromarray(px)
        self.im.paste(im, (int(x - im.width/2), int(y - im.height/2)), im.getchannel("A"))

    def limb(self, pts, w0, w1, color):
        for i in range(len(pts) - 1):
            t = i/max(1, len(pts) - 1)
            self.d.line([tuple(pts[i]), tuple(pts[i + 1])], fill=(*[int(c) for c in color], 255), width=max(1, int(w0*(1 - t) + w1*t)))

    def blob(self, cx, cy, rx, ry, count, size, dark, light, spread=1.0, kind="broad"):
        r = self.rng
        count = int(count*1.5) if size >= 9 and kind != "sprig" else count
        a = r.random(count)*2*math.pi
        q = np.sqrt(r.random(count))*spread
        x, y = cx + np.cos(a)*q*rx, cy + np.sin(a)*q*ry
        lit = np.clip(.55 - (y - cy)/ry*.42 - (x - cx)/rx*.16 + r.normal(0, .17, count), 0, 1)
        for i in np.argsort(lit*.6 + r.random(count)*.4):
            s, t = size*r.uniform(.6, 1.25), r.random()*math.pi
            c, n = math.cos(t)*s, math.sin(t)*s
            col = np.array(dark)*(1 - lit[i]) + np.array(light)*lit[i]
            self.mean.append(col)
            if size >= 9:
                self.leaf(kind, x[i], y[i], s*(1.6 if kind == "sprig" else .80), t*2, col)
                continue
            self.d.polygon([(x[i] + c, y[i] + n), (x[i] - n*.42, y[i] + c*.42), (x[i] - c, y[i] - n), (x[i] + n*.42, y[i] - c*.42)],
                           fill=(*[int(v) for v in col], 255))

    def done(self, w=None):
        """Halves the size, then fills the see-through pixels with leaf colour so mipmaps get no dark rim."""
        im = self.im.resize((self.w//2, self.h//2), Image.LANCZOS)
        a = np.asarray(im, float)
        col = np.mean(self.mean, 0) if self.mean else np.zeros(3)
        soft = np.asarray(self.im.resize((self.w//16, self.h//16), Image.BOX).resize(im.size, Image.BILINEAR), float)
        under = np.where(soft[..., 3:] > 8, soft[..., :3]/np.maximum(soft[..., 3:]/255, .2), col)
        under = np.clip(under, 0, 255)
        k = np.clip(a[..., 3:]/255, 0, 1)
        return image(np.dstack([a[..., :3]*k + under*(1 - k), a[..., 3]]))


def leaves(seed, dark, light):
    c = Card(1024, 1024, seed)
    r = c.rng
    for _ in range(9):
        a, q = r.random()*6.28, r.uniform(0, 250)
        c.blob(512 + math.cos(a)*q, 512 + math.sin(a)*q, r.uniform(150, 230), r.uniform(120, 190), 420, 21, dark, light)
    c.blob(512, 512, 480, 470, 420, 20, dark, light)
    return c.done()


def needles(seed, dark, light, bark_color):
    """One flat conifer bough, stem at the left."""
    c = Card(1024, 512, seed)
    r = c.rng
    c.limb([(0, 250), (500, 262), (980, 290)], 16, 4, np.array(bark_color)*.6)
    for x in np.arange(40, 1000, 30):
        reach = 200*(1 - (x/1010)**1.6) + 30
        for side in (-1, 1):
            for t in np.arange(.12, 1, max(.16, 26/reach)):
                px, py = x + reach*.62*t, 250 + x*.04 + side*reach*t
                lit = np.clip(.45 - side*.18 + r.normal(0, .2), 0, 1)
                col = np.array(dark)*(1 - lit) + np.array(light)*lit
                c.mean.append(col)
                c.leaf("sprig", px, py, 48*(1 - .35*t), r.uniform(-.5, .5) - side*.8 + (math.pi if r.random() < .5 else 0) + 2*math.pi, col)
    return c.done()


def conifer(seed, dark, light, bark_color, w=512, h=1024):
    c = Card(w, h, seed)
    _conifer(c, w/2, h - 4, h*.97, w*.46, dark, light, bark_color)
    return c.done()


def pine(seed, dark, light, bark_color, w=512, h=1024):
    """A whole tall pine from the side: bare trunk, then loose tiers with sky between them."""
    c = Card(w, h, seed)
    r, x, base, tall = c.rng, w/2, h - 4, h*.97
    c.limb([(x, base), (x + 3, base - tall*.5), (x, base - tall*.95)], 15, 3, np.array(bark_color)*.85)
    for _ in range(5):
        y, s = base - tall*r.uniform(.2, .4), r.choice((-1, 1))
        c.limb([(x, y), (x + s*r.uniform(25, 60), y - r.uniform(-8, 14))], 4, 2, np.array(bark_color)*.5)
    for k in range(15):
        t = k/14
        y, reach = base - tall*(.42 + .55*t), w*.44*min(1, .5 + 1.7*t)*(1 - t)**.65 + w*.03
        for s in (-1, 1):
            if r.random() < .13 and k < 12:
                continue
            q = reach*r.uniform(.6, 1.12)
            c.limb([(x, y + q*.10), (x + s*q*.8, y)], 5, 2, np.array(bark_color)*.45)
            c.blob(x + s*q*.55, y - q*.04, q*.50, tall*.017 + q*.085, int(28 + 90*q/(w*.44)), 20, dark, light, kind="sprig")
    c.blob(x, base - tall*.955, w*.035, tall*.03, 30, 14, dark, light, kind="sprig")
    return c.done()


def _conifer(c, x, base, tall, half, dark, light, bark_color, n=26):
    r = c.rng
    c.limb([(x, base), (x, base - tall*.9)], half*.11, 2, np.array(bark_color)*.55)
    for i in range(n):
        t = i/(n - 1)
        y, reach = base - tall*(.12 + .86*t), half*(1 - t)**.85 + half*.04
        c.blob(x + r.normal(0, half*.05), y + reach*.10, reach*r.uniform(.82, 1.08), tall*.034 + reach*.14,
               int(40 + 150*(reach/half)), max(4, half*.045), dark, light, kind="sprig")


def broadleaf(seed, dark, light, bark_color, w=1024, h=1024):
    c = Card(w, h, seed)
    _broadleaf(c, w/2, h - 4, h*.96, w*.46, dark, light, bark_color)
    return c.done()


def _broadleaf(c, x, base, tall, half, dark, light, bark_color, leaf=.030):
    r = c.rng
    for _ in range(4):
        dx = r.uniform(-.5, .5)*half
        c.limb([(x + dx*.1, base), (x + dx*.35, base - tall*.35), (x + dx, base - tall*.7)], half*.10, half*.02, np.array(bark_color)*.6)
    for i in range(15):
        a, q = r.random()*6.28, math.sqrt(r.random())*.62
        cx, cy = x + math.cos(a)*q*half, base - tall*.62 + math.sin(a)*q*tall*.34
        c.blob(cx, cy, half*r.uniform(.25, .42), tall*r.uniform(.11, .18), 230, max(4, half*leaf), dark, light)


def bush(seed, dark, light, flower=None):
    c = Card(1024, 640, seed)
    r = c.rng
    for _ in range(14):
        x = 512 + r.normal(0, 190)
        c.blob(x, 400 + r.uniform(-130, 110)*(1 - abs(x - 512)/560), r.uniform(110, 190), r.uniform(90, 140), 210, 15, dark, light)
    if flower:
        c.blob(512, 330, 400, 210, 90, 11, np.array(flower)*.8, flower)
    return c.done()


def tuft(seed, dark, light, blades=230):
    c = Card(1024, 512, seed)
    r = c.rng
    for _ in range(blades):
        x, L, lean = r.uniform(60, 964), r.uniform(150, 480), r.normal(0, .30)
        lit = np.clip(r.normal(.5, .25), 0, 1)
        col = np.array(dark)*(1 - lit) + np.array(light)*lit
        c.mean.append(col)
        pts = [(x + lean*L*t*t, 510 - L*t) for t in np.linspace(0, 1, 7)]
        c.limb(pts, 10, 2, col)
    return c.done()


def forest_strip(seed, kinds, p, w=4096, h=1024):
    """A tileable row of whole trees with a solid foot, for the hillsides behind the modeled ones."""
    c = Card(w, h, seed)
    r = c.rng
    for row, shade in ((0, .62), (1, .82), (2, 1.0)):
        for x in np.arange(0, w, 190 if row else 150) + r.uniform(0, 90):
            kind = kinds[int(r.integers(len(kinds)))]
            d, l = [np.array(v)*shade for v in p["leaf"][kind]]
            tall, half = h*r.uniform(.6, .94)*(1 - .17*row), r.uniform(95, 150)
            x += r.uniform(-50, 50)
            for xx in (x, x - w, x + w):
                if -half*1.3 < xx < w + half*1.3:
                    keep = r.bit_generator.state
                    f = _conifer if kind == "conifer" else _broadleaf
                    f(c, xx, h - 2, tall, half*(.72 if kind == "conifer" else 1.25), d, l, p["bark"], *([14] if kind == "conifer" else []))
                    if xx != x:
                        r.bit_generator.state = keep
    im = np.asarray(c.done(), float).copy()
    foot = im[-int(h*.5*.20):]
    dark = np.array(p["leaf"][kinds[0]][0])*.55
    k = foot[..., 3:]/255
    foot[..., :3] = foot[..., :3]*k + dark*(1 - k)
    foot[..., 3] = 255
    return image(im)


def canopy_shadow(seed, strength=.72, n=1024):
    """Alpha only: a leafy shadow with flecks of sun. The level's baked shade fades it in and out."""
    a = noise(n, .22, seed, 1.5)*.55 + noise(n, .05, seed + 1, .9)*.45
    im = Image.fromarray((255*step(a, .30, .47)).astype("u1")).filter(ImageFilter.GaussianBlur(2.2))
    out = np.zeros((n, n, 4))
    out[..., :3] = (10, 14, 22)
    out[..., 3] = np.asarray(im)*strength
    return image(out)


# ---------------------------------------------------------------- made things
def rail(p, n=256):
    a = np.zeros((n, n, 3)) + np.array(p["rail"])
    v = np.linspace(0, 1, n)[:, None, None]
    a = a*(.62 + .5*np.abs(np.sin(v*2*math.pi + .6)))*(.85 + .25*noise(n, .1, 5)[..., None])
    a[:, :6] *= .55
    return image(mix(a, (120, 74, 44), step(noise(n, .2, 6, 1.4), .82, .97)*.6))


def chevron(right, n=256, yellow=False):
    im = Image.new("RGB", (n*2, n), (232, 178, 30) if yellow else (238, 236, 230))
    d = ImageDraw.Draw(im)
    for k in range(3):
        x = 50 + k*150
        pts = [(x, 30), (x + 55, 30), (x + 125, 128), (x + 55, 226), (x, 226), (x + 70, 128)]
        d.polygon(pts if right else [(2*n - a, b) for a, b in pts], fill=(22, 22, 24) if yellow else (196, 30, 26))
    d.rectangle([0, 0, 2*n - 1, n - 1], outline=(40, 40, 42), width=7)
    return im


def sky(p, seed, sun, w=2048, night=False, city=False, ridges=True):
    """Panorama with a haze band, clouds on a flat layer and two far ridges. sun is a unit vector toward the sun, or the moon."""
    h = w//2
    az = (np.arange(w) + .5)/w*2*math.pi                      # Godot's panorama starts at -Z and turns right
    el = (.5 - (np.arange(h) + .5)/h)*math.pi
    A, E = np.meshgrid(az, el)
    D = np.dstack([np.cos(E)*np.sin(A), np.sin(E), -np.cos(E)*np.cos(A)])
    t = np.clip(D[..., 1], 0, 1)**.55
    a = mix(p["haze"], p["sky"], np.clip(t*1.15, 0, 1))
    n = 1024
    f = noise(n, .5, seed, 1.9)*.7 + noise(n, .12, seed + 1, 1.5)*.3
    y = np.maximum(D[..., 1], .02)
    i, j = ((D[..., 0]/y*.10*n).astype(int) % n, (D[..., 2]/y*.10*n).astype(int) % n)
    lo = 1 - p["clouds"]
    cloud = step(f[j, i], lo*.75 + .1, lo*.75 + .42)*step(D[..., 1], .03, .25)
    rng = np.random.default_rng(seed)
    s = np.clip(D @ np.asarray(sun), 0, 1)
    if night:
        # Stars by solid angle, so they do not crowd toward the top of the panorama.
        m = 3000
        row, col = ((.5 - np.arcsin(rng.uniform(.04, 1, m))/math.pi)*h).astype(int), rng.integers(0, w - 1, m)
        bright = 40 + 215*rng.random(m)**5
        for dx in (0, 1):
            big = bright > (0 if dx == 0 else 150)
            a[row[big], col[big] + dx] += bright[big, None]*np.array([.95, .97, 1.0])
    photo = None if night else p.get("sky_photo", "fair")
    if photo:
        a = photo_sky(a, E, p, photo, sun)
        cloud = cloud*0
    a = mix(a, np.array(p["cloud"])*(.86 + .14*f[j, i])[..., None], cloud*.9)
    if night:
        a = a + np.array([190, 205, 235])*(.10*s**60 + .25*s**1500)[..., None]
        a = mix(a, (236, 238, 228), step(s, .99978, .99986))
    else:
        a = a + np.array([255, 236, 200])*((.35*s**24 + .9*s**900)*(.3 if photo else 1))[..., None]
    if city:
        a = skyline(a, E, p, seed + 7, night)
    for k, (lift, amp) in enumerate(() if city or not ridges else ((.075, .05), (.03, .035))):
        r = sum(rng.normal()/m**1.1*np.sin(m*az + rng.random()*6.28) for m in range(1, 60))
        r = lift + amp*r/abs(r).max()
        ridge = step(r[None] - E, 0, .0022)
        a = mix(a, mix(p["haze"], np.array((3, 5, 8)) if night else np.array(p["leaf"]["conifer"][0])*.9, .22 + .25*k)[None, None], ridge)
    a = np.where((E < 0)[..., None], np.array(p["haze"])*.8, a)
    return image(a)


def photo_sky(a, E, p, name, sun):
    """A photographed sky, turned so that its sun stands over the level's. Near the ground it fades into the haze."""
    h, w = E.shape
    im = load("sky_" + name).resize((w, h//2), Image.LANCZOS)
    at = int(math.atan2(sun[0], -sun[2])/(2*math.pi)*w)
    top = np.roll(np.asarray(im, float), at - w//2, 1)
    top = 255*(top/255)**.80                                     # the photo is exposed for its clouds
    blue = np.clip((top[..., 2:] - top[..., :1])/90, 0, 1)
    top = mix(top, np.array(p["sky"])*(top.mean(2, keepdims=True)/135), blue[..., 0]*.55)*p.get("sky_light", 1.12)
    out = a.copy()
    out[:h//2] = top[:h//2]
    return mix(out, p["haze"], (1 - step(E, -.01, .22))*.75)


def skyline(a, E, p, seed, night):
    """Three rows of far towers, each paler than the one before it. At night they are dark with a few lit windows."""
    h, w = E.shape
    rng = np.random.default_rng(seed)
    for k, (lift, amp) in enumerate(((.050, .085), (.040, .060), (.030, .040))):
        top, x = np.zeros(w), 0
        while x < w:
            n = int(w*rng.uniform(.0025, .009))
            top[x:x + n] = lift*rng.uniform(.3, 1) + amp*rng.random()**4
            x += n
        body = mix(p["haze"], (10, 12, 18) if night else (84, 96, 108), .30 + .22*k)
        inside = E < top[None]
        a = np.where(inside[..., None], body, a)
        if night:
            y, c = np.mgrid[:h, :w]
            lit = rng.random((h//4 + 1, w//3 + 1))[y//4, c//3] < .16
            lit &= inside & (E > -.01) & (y % 4 < 2) & (c % 3 < 2)
            a = np.where(lit[..., None], np.array([214, 176, 120])*(.35 + .22*k), a)
    return a


HARD = ("Tarmac", "Wet", "Tunnel")          # surfaces that show as a small asphalt tile under a layer of wear


def asphalt(seed, tone, n=1024):
    """Three metres of asphalt with single stones, so that it stays sharp right in front of the car."""
    return image(toned("asphalt", tone, n, 2.1, .6)*(.93 + .14*noise(n, .3, seed))[..., None])


def wear(seed, w=512, h=2048):
    """What traffic does to a road, over its full width and 32 m: dark wheel tracks, oil, filled cracks and patches."""
    rng = np.random.default_rng(seed)
    big, mid = (noise(h, q, seed + k, b)[:, :w] for k, (q, b) in enumerate(((.25, 2.0), (.03, 1.0))))
    u = np.abs((np.arange(w) + .5)/w - .5)*2
    track = np.exp(-((np.abs(u - .5) - .22)/.085)**2)[None]
    a = .30*track*(.55 + .9*big) + .10*np.exp(-((u - .5)/.07)**2)[None]*(.3 + mid) + .16*step(u[None] + .14*(mid - .5), .88, 1.0)
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)
    for _ in range(4):                                          # repairs, square and a little darker
        x, y, wide, long = rng.integers(0, w - 150), rng.integers(40, h - 420), rng.integers(70, 200), rng.integers(90, 360)
        d.rectangle([x, y, x + wide, y + long], fill=42, outline=95, width=2)
    for _ in range(6):                                          # cracks sealed with tar
        x, y, way = rng.integers(0, w), rng.integers(60, h - 60), rng.random()*6.28
        line = [(x, y)]
        for _ in range(int(rng.integers(8, 26))):
            way += rng.normal(0, .5)
            line.append((line[-1][0] + 9*math.cos(way), line[-1][1] + 22*math.sin(way)))
        d.line([(min(max(p, 0), w), min(max(q, 4), h - 4)) for p, q in line], fill=int(rng.integers(60, 115)), width=2)
    a = 1 - (1 - np.clip(a, 0, 1))*(1 - np.asarray(im, float)/255)
    return image(np.dstack([np.full((h, w), 12), np.full((h, w), 12), np.full((h, w), 14), 255*a]))


def stripes(n=256):
    """Red and white bands on a slant, for barrier arms, tape, crash cushions and fence feet."""
    u, v = np.meshgrid(np.arange(n), np.arange(n))
    band = ((u + v)//(n//4)) % 2
    a = np.where(band[..., None] == 0, np.array([206, 34, 28]), np.array([238, 236, 228])).astype(float)
    a *= (.9 + .12*noise(n, .08, 91))[..., None]
    return image(a)


def no_entry(n=256):
    """A red disc with a white bar: no entry."""
    im = Image.new("RGB", (n, n), (70, 72, 74))
    d = ImageDraw.Draw(im)
    d.ellipse([8, 8, n - 9, n - 9], fill=(238, 236, 230))
    d.ellipse([20, 20, n - 21, n - 21], fill=(196, 28, 24))
    d.rectangle([48, n//2 - 22, n - 49, n//2 + 22], fill=(242, 240, 236))
    return im
