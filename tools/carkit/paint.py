"""Paint a livery in metres on the five flat sheets of the atlas.

On "side", "left" and "right" a point is (z, y). On "front" and "rear" it is (x, y). On "top" it is (z, x).
"side" paints both flanks. Shapes mirror, lettering never does.

Lettering uses font files that the car names in SPEC["fonts"], by role: {"number": "barlowcondensed/BarlowCondensed-ExtraBold.ttf", ...}.
Paths are relative to fonts/ next to this file. text(), badge() and wheel() take font= as a role or a path; without one they
use the role "text". A named file that is missing or won't load stops the build. Lettering with no font at all falls back to
Pillow's built-in face and is listed by Painter.builtin, which build.py reports as a failed check.

Painter(plain=...) paints the same car with no livery graphics, for traffic and other background cars. Every fill() becomes
one body color, lettering and badges are skipped, and a shape in a light or bright color is left off. Shapes in near-black
(vents, bumpers, surrounds), lines, lamps, lenses, grilles and the window trim stay. poly() and disc() take detail=True for
a colored shape that belongs to the car rather than the livery, such as an indicator.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SWATCH = {"black": (12, 12, 13), "trim": (34, 35, 38), "suit": (190, 60, 40), "helmet": (232, 232, 228), "tyre": (26, 26, 27),
          "glass": (22, 30, 36), "head": (236, 240, 244), "brake": (190, 24, 20), "indicator": (240, 140, 30),
          "accent": (230, 60, 40), "accent2": (30, 60, 150), "metal": (150, 152, 156), "cabin": (74, 77, 82)}
SUPER = 3
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")


class FontError(RuntimeError):
    pass


class Painter:
    def __init__(self, atlas, base=(235, 235, 232), swatches=None, fonts=None, font_dir=FONTS, plain=None):
        """plain: None paints the full livery. True paints plain, in the color of the car's first fill(). A color paints plain in it."""
        self.fonts, self.font_dir, self._faces, self.builtin = dict(fonts or {}), font_dir, {}, []
        self.plain, self.base, self.wheel_done = plain, tuple(base), False
        for role in self.fonts:                  # load every named face now, so a bad path fails before any painting
            self.face(role, 100)
        self.a, n = atlas, atlas.size*SUPER
        self.im = Image.new("RGB", (n, n), base)
        self.d = ImageDraw.Draw(self.im)
        for name, c in {**SWATCH, **(swatches or {})}.items():
            self._swatch(name, c)
        if plain is not None and plain is not True:
            self.plain = True
            self.body_color(plain)
        self.clip = {}
        d = atlas.density
        for s in ("left", "right", "top", "front", "rear"):
            x, y = atlas.rect[s]
            w = d*(atlas.z1 - atlas.z0) if s in ("left", "right", "top") else d*2*atlas.w
            h = d*2*atlas.w if s == "top" else d*atlas.h
            self.clip[s] = [int(v*SUPER) for v in (x, y, x + w, y + h)]

        self.lamps()

    def _swatch(self, name, c):
        x, y, s = self.a.swatch(name)
        self.d.rectangle([x*SUPER, y*SUPER, (x+s)*SUPER, (y+s)*SUPER], fill=tuple(c))

    def body_color(self, color=None):
        """The one body color of a plain car, fixed by the first call. The accent parts (wings, spoilers) take it too."""
        if self.plain is True:
            self.plain = tuple(int(v) for v in (color if color is not None else self.base))
            for name in ("accent", "accent2"):
                self._swatch(name, self.plain)
        return self.plain

    def _livery(self, color, detail=False):
        """True when a plain car should leave this shape off: a color brighter than near-black, not marked as detail."""
        return self.plain is not None and not detail and max(color[:3]) > 50

    def face(self, font, size, text=""):
        """A Pillow font for a role in SPEC["fonts"] or a path under fonts/. None means the role "text"."""
        if font is None and "text" in self.fonts:
            font = "text"
        if font is None:
            self.builtin.append(text)
            return ImageFont.load_default(size)
        path = self.fonts.get(font, font)
        path = path if os.path.isabs(path) else os.path.join(self.font_dir, path)
        key = (path, size)
        if key not in self._faces:
            if not os.path.isfile(path):
                raise FontError(f"font {font!r}: no file at {path}")
            try:
                self._faces[key] = ImageFont.truetype(path, size)
            except OSError as e:
                raise FontError(f"font {font!r}: {path} would not load ({e})") from None
        return self._faces[key]

    def cap(self, font):
        """Height of a capital H at size 100, in pixels. Lettering is sized by its capitals."""
        x0, y0, x1, y1 = self.face(font, 100).getbbox("H")
        return y1 - y0

    def lamps(self, lens=(226, 232, 238), tail=(178, 20, 18)):
        """Round lamp faces: ribbed headlamp, spotlight with a cover pattern, tail lamp with a bright centre."""
        for name in ("lens", "spot", "tail"):
            x, y, s = [v*SUPER for v in self.a.lens_rect(name)]
            c, d = (x + s/2, y + s/2), self.d
            ring = lambda r, col: d.ellipse([c[0]-r*s, c[1]-r*s, c[0]+r*s, c[1]+r*s], fill=col)
            dark = (22, 24, 27)
            ring(.5, dark)
            if name == "tail":
                ring(.44, tail); ring(.30, tuple(min(255, int(v*1.25)) for v in tail)); ring(.13, (240, 150, 120))
                continue
            for k in range(14):                     # brighter toward the upper left, as if it caught the sky
                t = k/13
                r = .45*(1 - t)
                d.ellipse([c[0]-r*s-.05*s*t, c[1]-r*s-.07*s*t, c[0]+r*s-.05*s*t, c[1]+r*s-.07*s*t],
                          fill=tuple(int(a*(.50 + .5*t)) for a in lens))
            step = .075 if name == "lens" else .11
            for k in range(-5, 6):
                h = math.sqrt(max(0, .43**2 - (k*step)**2))
                col = tuple(int(v*.66) for v in lens)
                d.line([c[0]+k*step*s, c[1]-h*s, c[0]+k*step*s, c[1]+h*s], fill=col, width=max(1, int(s*.012)))
                if name == "spot":
                    d.line([c[0]-h*s, c[1]+k*step*s, c[0]+h*s, c[1]+k*step*s], fill=col, width=max(1, int(s*.012)))
            ring(.055, (250, 252, 255))

    def trim(self, openings, width=.022, color=(14, 14, 16)):
        """Black rubber around every window. It sharpens the cabin more than any polygon does."""
        for sheet, pts in openings:
            for s in (("left", "right") if sheet == "right" else (sheet,)):
                self.poly(s, pts, color, detail=True)
                self.line(s, pts + pts[:2], color, 2*width)

    def badge(self, sheet, centre, height, text, fg, bg, shape="box", border=None, font=None, bold=0.0, fill=.56):
        """Sponsor sticker: lettering on a box, pill or oval. height is the sticker's own height, fill the share of it
        that a capital takes. A script face wants more, since its lower case is small."""
        if self.plain is not None:
            return
        if font is None and "text" not in self.fonts:
            self.builtin.append(text)
            font = False
        w = self._width(font, text)*height*fill + height*.7
        for s in self.sheets(sheet):
            def go(d, t, im):
                x, y = t(centre)
                k = self.a.density*SUPER
                box = [x - w*k/2, y - height*k/2, x + w*k/2, y + height*k/2]
                line = max(1, round(height*k*.07)) if border else 1
                if shape == "oval":
                    d.ellipse(box, fill=bg, outline=border, width=line)
                else:
                    d.rounded_rectangle(box, height*k*(.5 if shape == "pill" else .1), fill=bg, outline=border, width=line)
            self._on(s, go)
        self.text(sheet, centre, height*fill, text, fg, font=font if font is not False else None, bold=bold, _counted=font is False)

    def _width(self, font, text):
        """Width of text in units of its cap height."""
        if font is False:
            return ImageFont.load_default(100).getlength(text)/72
        return self.face(font, 100, text).getlength(text)/self.cap(font)

    def lens(self, sheet, pts, kind="head", cells=3):
        """Shaped lamp glass drawn on a flat sheet, to sit under Mesh.patch."""
        colors = {"head": [(206, 214, 222), (176, 186, 196)], "tail": [(186, 22, 20), (150, 14, 14)], "indicator": [(240, 140, 36), (214, 112, 24)]}[kind]
        self.poly(sheet, pts, colors[0], detail=True)
        a, b, c, d = [np.array(p, float) for p in pts]
        for k in range(cells):
            u, v = k/cells, (k + .5)/cells
            self.poly(sheet, [a*(1-u)+b*u, a*(1-v)+b*v, d*(1-v)+c*v, d*(1-u)+c*u], colors[1], detail=True)
        self.line(sheet, [a, b, c, d, a], (16, 17, 18), .012)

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
        if self.plain is not None:
            color = self.body_color(color)
        for s in self.sheets(sheet):
            self._on(s, lambda d, t, im: d.rectangle([0, 0, *im.size], fill=color))

    def poly(self, sheet, pts, color, detail=False):
        if self._livery(color, detail):
            return
        for s in self.sheets(sheet):
            self._on(s, lambda d, t, im: d.polygon([t(p) for p in pts], fill=color))

    def line(self, sheet, pts, color=(40, 42, 46), width=.008):
        w = max(1, round(width*self.a.density*SUPER))
        for s in self.sheets(sheet):
            self._on(s, lambda d, t, im: d.line([t(p) for p in pts], fill=color, width=w, joint="curve"))

    def disc(self, sheet, c, r, color, ring=None, ring_width=.012, detail=False):
        if self._livery(color, detail):          # on a plain car a colored disc keeps its shape, as a filler cap would
            color = self.body_color()
            if ring is not None and max(ring[:3]) > 50:
                ring = None
        px = r*self.a.density*SUPER
        for s in self.sheets(sheet):
            def go(d, t, im):
                x, y = t(c)
                d.ellipse([x-px, y-px, x+px, y+px], fill=color, outline=ring, width=round(ring_width*self.a.density*SUPER) if ring else 1)
            self._on(s, go)

    def text(self, sheet, centre, height, text, color, angle=0, slant=0.0, outline=None, font=None, bold=0.0, width=None, _counted=False):
        """height is the height of a capital. bold thickens the strokes by that fraction of it.
        width, in metres, shrinks the lettering until it fits: wide faces need it on a narrow panel."""
        if self.plain is not None:
            return
        px = height*self.a.density*SUPER
        if width and font is not False:
            w = self._width(font if font is not None or "text" in self.fonts else False, text)*height
            px *= min(1, width/w)
        if font is None and "text" not in self.fonts:
            if not _counted:
                self.builtin.append(text)
            size = max(8, round(px*1.35))
            face, stroke = ImageFont.load_default(size), max(1, size//28)   # the built-in face is thin, so stroke it
        else:
            size = max(8, round(px*100/self.cap(font)))
            face = self.face(font, size, text)
            stroke = round(bold*px)
        x0, y0, x1, y1 = face.getbbox(text, stroke_width=stroke)
        pad = size//2
        m = Image.new("L", (x1 - x0 + 2*pad, y1 - y0 + 2*pad), 0)
        ImageDraw.Draw(m).text((pad - x0, pad - y0), text, 255, font=face, stroke_width=stroke)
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
        self.poly(sheet, pts, color, detail=True)
        lo, hi = np.min(pts, 0), np.max(pts, 0)
        for k in range(1, bars):
            y = lo[1] + (hi[1] - lo[1])*k/bars
            self.line(sheet, [(lo[0] + .02, y), (hi[0] - .02, y)], bar, .006)

    def wheel(self, spokes=8, color=(238, 238, 236), gap=(30, 31, 33), rim_ratio=.72, tyre="NORDGRIP", font=None):
        x, y, s = [v*SUPER for v in self.a.rect["wheel"]]
        cx, cy, R = x + s/2, y + s/2, s*.48
        self.wheel_done = True
        if self.plain is not None:               # a plain car's tyres carry no brand
            tyre = ""
        d = self.d
        circle = lambda r, c: d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=c)
        d.rectangle([x, y, x+s, y+s], fill=SWATCH["tyre"])
        if font is None and "text" not in self.fonts:
            if tyre:
                self.builtin.append(tyre)
            font, stroke = ImageFont.load_default(int(R*.15)), max(1, int(R*.008))
        else:
            font, stroke = self.face(font, max(8, round(R*.105*100/self.cap(font))), tyre), 0
        for word, turn in ((tyre, 0), (tyre, 180)):            # lettering on the sidewall
            for i, ch in enumerate(word):
                a = turn + (i - (len(word) - 1)/2)*9.5
                g = Image.new("L", (int(R*.3),)*2, 0)
                ImageDraw.Draw(g).text((g.size[0]/2, g.size[1]/2), ch, 255, font=font, anchor="mm", stroke_width=stroke)
                g = g.rotate(-a, resample=Image.BICUBIC)
                px, py = cx + R*.86*math.sin(math.radians(a)), cy - R*.86*math.cos(math.radians(a))
                self.im.paste(Image.new("RGB", g.size, (206, 206, 200)), (int(px - g.size[0]/2), int(py - g.size[1]/2)), g)
        shade = lambda f: tuple(int(v*f) for v in color)
        circle(R*rim_ratio, shade(.62))
        circle(R*rim_ratio*.965, color)
        circle(R*rim_ratio*.87, gap)
        for k in range(spokes):
            a = 2*math.pi*k/spokes
            half = math.pi/spokes*.62
            r0, r1 = R*.12, R*rim_ratio*.9
            d.polygon([(cx + r*math.cos(b), cy + r*math.sin(b)) for r, b in
                       ((r0, a - half*1.6), (r1, a - half*.62), (r1, a + half*.62), (r0, a + half*1.6))], fill=color)
            d.line([cx + r0*math.cos(a), cy + r0*math.sin(a), cx + r1*math.cos(a), cy + r1*math.sin(a)], fill=shade(.80), width=max(1, int(R*.02)))
        circle(R*.21, shade(.86))
        for k in range(5):
            a = 2*math.pi*k/5 + .3
            bx, by, br = cx + R*.145*math.cos(a), cy + R*.145*math.sin(a), R*.026
            d.ellipse([bx-br, by-br, bx+br, by+br], fill=gap)
        circle(R*.075, gap)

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
                for line in spec["lines"]:                       # light catches a crease from above and leaves it dark below
                    if line.get("crease"):
                        h = np.interp(z, *zip(*[(q[0], q[2]) for q in line["points"]]))
                        r = yy[:, None] - h[None, :]
                        block = block*(1 + .10*np.exp(-np.abs(r - .012)/.022) - .16*np.exp(-np.abs(r + .04)/.035))
            k[y0:y1, x0:x1] = block
        x0, y0, x1, y1 = [v//SUPER for v in self.clip["top"]]
        xx = np.abs((np.arange(y0, y1) - a.rect["top"][1])/d - a.w)/a.w
        k[y0:y1, x0:x1] = (1 - .10*xx**3)[:, None]
        k = 1 - (1 - k)*strength
        return Image.fromarray(np.clip(im*k[..., None], 0, 255).astype("uint8"))
