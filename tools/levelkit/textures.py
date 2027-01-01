"""Every texture a level uses, painted from noise and drawn leaves. Nothing is copied from a photo or another game."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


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
    a = mix(np.array(base)*.72, np.array(base)*1.28, .25*big + .35*mid + .4*grit)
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


def grass(seed, p, n=512):
    a = mix(p["grass"][0], p["grass"][1], noise(n, .35, seed))
    blades = noise(n, .05, seed + 1, .6, n)*.6 + noise(n, .012, seed + 2, .2)*.4
    a = a*(.55 + .9*blades[..., None])
    return image(mix(a, p["earth"], step(noise(n, .2, seed + 3), .74, .95)*.6))


def shoulder(seed, p, n=512):
    a = mix(np.array(p["shoulder"])*.6, np.array(p["shoulder"])*1.3, noise(n, .03, seed, .6))
    g = np.asarray(grass(seed + 5, p, n), float)
    return image(mix(a, g, step(noise(n, .15, seed + 1, 1.5), .55, .7)*.8))


def rock(seed, p, n=1024):
    """Broken blocks: a few noise layers quantised into ledges, with dark seams and moss on top of them."""
    a, b = noise(n, .5, seed, 2.0), noise(n, .22, seed + 1, 1.8)
    h = np.floor((a*5 + b*3)*1.5)/12 + .3*noise(n, .1, seed + 2, 1.4)
    gy = np.roll(h, 1, 0) - np.roll(h, -1, 0)
    gx = np.roll(h, 1, 1) - np.roll(h, -1, 1)
    light = np.clip(.66 + gy*4.5 + gx*2, .12, 1.35)
    c = mix(p["rock"][0], p["rock"][1], noise(n, .3, seed + 3))*light[..., None]
    c *= (.75 + .5*noise(n, .02, seed + 4, .5))[..., None]
    moss = step(noise(n, .25, seed + 5) + np.clip(gy, 0, .1)*3, .66, .85)
    return image(mix(c, np.array(p["grass"][0])*.8, moss*.75))


def wall(seed, p, n=1024):
    """Coursed stone blocks in mortar."""
    rng = np.random.default_rng(seed)
    a = np.zeros((n, n, 3)) + np.array(p["concrete"])*.42
    rows = 8
    for r in range(rows):
        y0, y1 = r*n//rows + 4, (r + 1)*n//rows - 4
        x = -int(rng.integers(0, 90))
        first = x
        while x < n + first:
            w = int(rng.integers(90, 190))
            if n + first - x - w < 80:
                w = n + first - x
            tone = np.array(p["concrete"])*rng.uniform(.62, 1.05)
            cols = np.arange(x + 4, x + w - 4) % n
            a[y0:y1, cols] = tone
            a[y0:y0 + 6, cols] = tone*1.25
            a[y1 - 8:y1, cols] = tone*.66
            x += w
    a *= (.66 + .6*noise(n, .05, seed, 1))[..., None]
    stain = step(noise(n, .4, seed + 1)*.6 + noise(n, .05, seed + 2)*.4, .5, .8)
    return image(mix(a, np.array(p["grass"][0])*.55, stain*.55))


def concrete(seed, p, n=256):
    a = mix(np.array(p["concrete"])*.6, np.array(p["concrete"])*1.1, .5*noise(n, .3, seed) + .5*noise(n, .03, seed + 1, .5))
    a[:5] *= .5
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


def bark(seed, p, n=256):
    a = noise(n, .06, seed, 1, n)
    a = np.repeat(a[::8], 8, 0)*.55 + noise(n, .05, seed + 1)*.45
    return image(mix(np.array(p["bark"])*.4, np.array(p["bark"])*1.35, a))


# ---------------------------------------------------------------- foliage
class Card:
    """Leaves drawn dark to light inside blobs, so each clump reads as a lit ball."""

    def __init__(self, w, h, seed):
        self.w, self.h, self.rng = w, h, np.random.default_rng(seed)
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.mean = []

    def limb(self, pts, w0, w1, color):
        for i in range(len(pts) - 1):
            t = i/max(1, len(pts) - 1)
            self.d.line([tuple(pts[i]), tuple(pts[i + 1])], fill=(*[int(c) for c in color], 255), width=max(1, int(w0*(1 - t) + w1*t)))

    def blob(self, cx, cy, rx, ry, count, size, dark, light, spread=1.0):
        r = self.rng
        a = r.random(count)*2*math.pi
        q = np.sqrt(r.random(count))*spread
        x, y = cx + np.cos(a)*q*rx, cy + np.sin(a)*q*ry
        lit = np.clip(.55 - (y - cy)/ry*.42 - (x - cx)/rx*.16 + r.normal(0, .17, count), 0, 1)
        for i in np.argsort(lit*.6 + r.random(count)*.4):
            s, t = size*r.uniform(.6, 1.25), r.random()*math.pi
            c, n = math.cos(t)*s, math.sin(t)*s
            col = np.array(dark)*(1 - lit[i]) + np.array(light)*lit[i]
            self.mean.append(col)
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
    for x in np.arange(30, 990, 13):
        reach = 215*(1 - (x/1010)**1.6) + 26
        for side in (-1, 1):
            L, y0 = reach*r.uniform(.7, 1.05), 250 + x*.04
            x1, y1 = x + L*.62, y0 + side*L*.72 + L*.10
            for t in np.linspace(.05, 1, max(4, int(L/8))):
                px, py = x + (x1 - x)*t, y0 + (y1 - y0)*t
                lit = np.clip(.45 - side*.18 + r.normal(0, .2), 0, 1)
                col = np.array(dark)*(1 - lit) + np.array(light)*lit
                c.mean.append(col)
                a = r.uniform(-.5, 1.9)*side
                c.d.line([(px, py), (px + 22*math.cos(a), py + 22*math.sin(a))], fill=(*[int(v) for v in col], 255), width=5)
    return c.done()


def conifer(seed, dark, light, bark_color, w=512, h=1024):
    c = Card(w, h, seed)
    _conifer(c, w/2, h - 4, h*.97, w*.46, dark, light, bark_color)
    return c.done()


def _conifer(c, x, base, tall, half, dark, light, bark_color, n=26):
    r = c.rng
    c.limb([(x, base), (x, base - tall*.9)], half*.11, 2, np.array(bark_color)*.55)
    for i in range(n):
        t = i/(n - 1)
        y, reach = base - tall*(.12 + .86*t), half*(1 - t)**.85 + half*.04
        c.blob(x + r.normal(0, half*.05), y + reach*.10, reach*r.uniform(.82, 1.08), tall*.034 + reach*.14,
               int(40 + 190*(reach/half)), max(4, half*.045), dark, light)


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


def chevron(right, n=256):
    im = Image.new("RGB", (n*2, n), (238, 236, 230))
    d = ImageDraw.Draw(im)
    for k in range(3):
        x = 50 + k*150
        pts = [(x, 30), (x + 55, 30), (x + 125, 128), (x + 55, 226), (x, 226), (x + 70, 128)]
        d.polygon(pts if right else [(2*n - a, b) for a, b in pts], fill=(196, 30, 26))
    d.rectangle([0, 0, 2*n - 1, n - 1], outline=(40, 40, 42), width=7)
    return im


def checker(n=256):
    a = (np.add.outer(np.arange(n)*4//n, np.arange(n*4)*16//(n*4)) % 2)[..., None]*225 + 15
    return image(np.repeat(a, 3, 2))


def sky(p, seed, sun, w=2048, night=False, city=False):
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
    a = mix(a, np.array(p["cloud"])*(.86 + .14*f[j, i])[..., None], cloud*.9)
    if night:
        a = a + np.array([190, 205, 235])*(.10*s**60 + .25*s**1500)[..., None]
        a = mix(a, (236, 238, 228), step(s, .99978, .99986))
    else:
        a = a + np.array([255, 236, 200])*(.35*s**24 + .9*s**900)[..., None]
    if city:
        a = skyline(a, E, p, seed + 7, night)
    for k, (lift, amp) in enumerate(() if city else ((.075, .05), (.03, .035))):
        r = sum(rng.normal()/m**1.1*np.sin(m*az + rng.random()*6.28) for m in range(1, 60))
        r = lift + amp*r/abs(r).max()
        ridge = step(r[None] - E, 0, .0022)
        a = mix(a, mix(p["haze"], np.array((3, 5, 8)) if night else np.array(p["leaf"]["conifer"][0])*.9, .22 + .25*k)[None, None], ridge)
    a = np.where((E < 0)[..., None], np.array(p["haze"])*.8, a)
    return image(a)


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
