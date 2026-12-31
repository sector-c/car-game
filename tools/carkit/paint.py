"""Paint a livery in metres on the five flat sheets of the atlas.

On "side", "left" and "right" a point is (z, y). On "front" and "rear" it is (x, y). On "top" it is (z, x).
"side" paints both flanks. Shapes mirror, lettering never does.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SWATCH = {"black": (12, 12, 13), "trim": (34, 35, 38), "suit": (190, 60, 40), "helmet": (232, 232, 228), "tyre": (26, 26, 27),
          "glass": (22, 30, 36), "head": (236, 240, 244), "brake": (190, 24, 20), "indicator": (240, 140, 30),
          "accent": (230, 60, 40), "accent2": (30, 60, 150), "metal": (150, 152, 156)}
SUPER = 3


class Painter:
    def __init__(self, atlas, base=(235, 235, 232), swatches=None):
        self.a, n = atlas, atlas.size*SUPER
        self.im = Image.new("RGB", (n, n), base)
        self.d = ImageDraw.Draw(self.im)
        for name, c in {**SWATCH, **(swatches or {})}.items():
            x, y, s = atlas.swatch(name)
            self.d.rectangle([x*SUPER, y*SUPER, (x+s)*SUPER, (y+s)*SUPER], fill=tuple(c))
        self.clip = {}
        d = atlas.density
        for s in ("left", "right", "top", "front", "rear"):
            x, y = atlas.rect[s]
            w = d*(atlas.z1 - atlas.z0) if s in ("left", "right", "top") else d*2*atlas.w
            h = d*2*atlas.w if s == "top" else d*atlas.h
            self.clip[s] = [int(v*SUPER) for v in (x, y, x + w, y + h)]

    def sheets(self, sheet):
        return ("left", "right") if sheet == "side" else (sheet,)

    def _on(self, sheet, draw):
        """Draw on one sheet without spilling onto its neighbours."""
        x0, y0, x1, y1 = self.clip[sheet]
        tile = self.im.crop((x0, y0, x1, y1))
        d = ImageDraw.Draw(tile)
        draw(d, lambda p: tuple(v*SUPER - o for v, o in zip(self.a.px(sheet, *p), (x0, y0))), tile)
        self.im.paste(tile, (x0, y0))

    def fill(self, sheet, color):
        for s in self.sheets(sheet):
            self._on(s, lambda d, t, im: d.rectangle([0, 0, *im.size], fill=color))

    def poly(self, sheet, pts, color):
        for s in self.sheets(sheet):
            self._on(s, lambda d, t, im: d.polygon([t(p) for p in pts], fill=color))

    def line(self, sheet, pts, color=(40, 42, 46), width=.008):
        w = max(1, round(width*self.a.density*SUPER))
        for s in self.sheets(sheet):
            self._on(s, lambda d, t, im: d.line([t(p) for p in pts], fill=color, width=w, joint="curve"))

    def disc(self, sheet, c, r, color, ring=None, ring_width=.012):
        px = r*self.a.density*SUPER
        for s in self.sheets(sheet):
            def go(d, t, im):
                x, y = t(c)
                d.ellipse([x-px, y-px, x+px, y+px], fill=color, outline=ring, width=round(ring_width*self.a.density*SUPER) if ring else 1)
            self._on(s, go)

    def text(self, sheet, centre, height, text, color, angle=0, slant=0.0, outline=None):
        size = max(8, round(height*self.a.density*SUPER*1.35))
        font = ImageFont.load_default(size)
        x0, y0, x1, y1 = font.getbbox(text)
        stroke = max(1, size//28)
        pad = size//2
        m = Image.new("L", (x1 - x0 + 2*pad, y1 - y0 + 2*pad), 0)
        ImageDraw.Draw(m).text((pad - x0, pad - y0), text, 255, font=font, stroke_width=stroke)   # stroke = bolder
        if slant:
            m = m.transform(m.size, Image.AFFINE, (1, slant, -slant*m.size[1]/2, 0, 1, 0), Image.BICUBIC)
        m = m.rotate(angle, expand=True, resample=Image.BICUBIC)
        for s in self.sheets(sheet):
            def go(d, t, im):
                x, y = t(centre)
                at = (int(x - m.size[0]/2), int(y - m.size[1]/2))
                if outline:
                    im.paste(Image.new("RGB", m.size, outline), at, m.filter(ImageFilter.MaxFilter(2*(size//22) + 1)))
                im.paste(Image.new("RGB", m.size, color), at, m)
            self._on(s, go)

    def grille(self, sheet, pts, bars=5, color=(16, 17, 18), bar=(58, 60, 64)):
        self.poly(sheet, pts, color)
        lo, hi = np.min(pts, 0), np.max(pts, 0)
        for k in range(1, bars):
            y = lo[1] + (hi[1] - lo[1])*k/bars
            self.line(sheet, [(lo[0] + .02, y), (hi[0] - .02, y)], bar, .006)

    def wheel(self, spokes=8, color=(238, 238, 236), gap=(30, 31, 33), rim_ratio=.72):
        x, y, s = [v*SUPER for v in self.a.rect["wheel"]]
        cx, cy, R = x + s/2, y + s/2, s*.48
        d = self.d
        circle = lambda r, c: d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=c)
        d.rectangle([x, y, x+s, y+s], fill=SWATCH["tyre"])
        circle(R*rim_ratio, color)
        circle(R*rim_ratio*.86, gap)
        for k in range(spokes):
            a = 2*math.pi*k/spokes
            half = math.pi/spokes*.62
            r0, r1 = R*.12, R*rim_ratio*.9
            d.polygon([(cx + r*math.cos(b), cy + r*math.sin(b)) for r, b in
                       ((r0, a - half*1.6), (r1, a - half*.62), (r1, a + half*.62), (r0, a + half*1.6))], fill=color)
        circle(R*.2, color)
        circle(R*.09, gap)

    def finish(self, spec, strength=1.0):
        """Bake soft shading into the paint: darker sills and arches, lighter shoulders. The originals do this too."""
        im = np.asarray(self.im.resize((self.a.size, self.a.size), Image.LANCZOS)).astype(float)
        k = np.ones(im.shape[:2])
        d, a = self.a.density, self.a
        for s in ("left", "right", "front", "rear"):
            x0, y0, x1, y1 = [v//SUPER for v in self.clip[s]]
            yy = a.h - (np.arange(y0, y1) - a.rect[s][1])/d
            g = .80 + .20*np.clip((yy - .15)/.5, 0, 1)
            block = np.repeat(g[:, None], x1 - x0, 1)
            if s in ("left", "right"):
                u = (np.arange(x0, x1) - a.rect[s][0])/d
                z = a.z0 + u if s == "right" else a.z1 - u
                for zc in spec["axles"]:
                    r = np.hypot(z[None, :] - zc, yy[:, None] - spec["wheel_radius"]) - spec["arch_radius"]
                    block = block*(1 - .22*np.exp(-np.clip(r, 0, None)/.05))
            k[y0:y1, x0:x1] = block
        x0, y0, x1, y1 = [v//SUPER for v in self.clip["top"]]
        xx = np.abs((np.arange(y0, y1) - a.rect["top"][1])/d - a.w)/a.w
        k[y0:y1, x0:x1] = (1 - .10*xx**3)[:, None]
        k = 1 - (1 - k)*strength
        return Image.fromarray(np.clip(im*k[..., None], 0, 255).astype("uint8"))
