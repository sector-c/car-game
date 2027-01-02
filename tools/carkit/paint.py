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

Next to the colors the painter draws a finish map: which layer of the car's paint table each pixel reads (see paintlut.py).
fill() and colored shapes are "paint", lettering and badges "vinyl", near-black shapes, trim and grilles "rubber", lenses
"metal". fill, poly, line, disc, text and badge take finish= to choose another, such as finish="metal" for a chrome strip.
While stickers(p) runs, colored shapes default to "vinyl". finish(..., layers=True) stores the map in the livery's alpha.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SWATCH = {"black": (12, 12, 13), "trim": (34, 35, 38), "suit": (190, 60, 40), "helmet": (232, 232, 228), "tyre": (26, 26, 27),
          "glass": (22, 30, 36), "head": (236, 240, 244), "brake": (190, 24, 20), "indicator": (240, 140, 30),
          "accent": (230, 60, 40), "accent2": (30, 60, 150), "metal": (150, 152, 156), "cabin": (74, 77, 82),
          "carbon": (27, 28, 31)}
SUPER = 3
LAYERS = ("paint", "vinyl", "rubber", "metal")
SWATCH_FINISH = {"black": "rubber", "trim": "rubber", "tyre": "rubber", "glass": "rubber", "cabin": "rubber", "metal": "metal",
                 "carbon": "vinyl"}
CARBON = ((34, 35, 39), (15, 16, 18))          # the two tones of a twill weave under clear coat
# Vinyl graphics that a trim can add over the paint, our own designs. Each covers the whole car, bonnet included.
VINYLS = ("stripes", "sash", "hockey", "split")


def vinyl(p, spec, design, color=None):
    """Paints one of VINYLS over the paint, in color or, without one, near black on a light car and off-white on a dark one.
    It is sticker vinyl in the finish map, so it keeps its gloss over a carbon panel too. Call it before the window trim."""
    import carkit
    if design not in VINYLS:
        raise ValueError(f"vinyl {design!r}: use one of {', '.join(VINYLS)}")
    if color is None:
        body = p.plain if isinstance(p.plain, tuple) else p.base
        color = (26, 28, 32) if sum(body)/3 > 120 else (236, 236, 230)
    color = tuple(int(v) for v in color)
    at = lambda name, z: float(carkit.curve(next(l["points"] for l in spec["lines"] if l["name"] == name), z)[1])
    z0, z1 = spec["length"]
    back, ahead = min(spec["axles"]), max(spec["axles"])
    top, w = spec["height"] + .1, spec["width"]/2 + .1
    draw = lambda sheet, pts: p.poly(sheet, pts, color, detail=True, finish="vinyl")
    if design == "stripes":                 # twin stripes over the nose, bonnet, roof and tail
        for a, b in ((.035, .165), (-.165, -.035)):
            draw("top", [(z0 - .2, a), (z1 + .2, a), (z1 + .2, b), (z0 - .2, b)])
            for sheet, z in (("front", z1), ("rear", z0)):
                y = at("lower", z) + .02
                draw(sheet, [(a, y), (b, y), (b, top), (a, top)])
    elif design == "sash":                  # a broad band that sweeps up from the front wheel to the rear pillar, and bonnet edge lines
        yl, yb = at("sill", ahead) + .10, at("belt", spec["cabin"]["tail"])
        draw("side", [(ahead - .25, yl), (ahead + .05, yl), (spec["cabin"]["tail"] + .30, yb + .05), (spec["cabin"]["tail"], yb + .05)])
        draw("side", [(ahead + .10, yl), (ahead + .15, yl), (spec["cabin"]["tail"] + .40, yb + .05), (spec["cabin"]["tail"] + .35, yb + .05)])
        for x in (.52, -.52):
            d = .05 if x > 0 else -.05
            draw("top", [(spec["cabin"]["cowl"], x), (z1 + .2, x), (z1 + .2, x + d), (spec["cabin"]["cowl"], x + d)])
    elif design == "hockey":                # a band along the waist that turns up over the rear wheel, the 80s way
        h = .09
        ys = lambda z: at("waist", z) - .03 if any(l["name"] == "waist" for l in spec["lines"]) else (at("lower", z) + at("shoulder", z))/2
        zt = back + spec["arch_radius"]*.6
        pts = [(z1 + .2, ys(z1)), (zt, ys(zt)), (zt - .12, at("belt", zt - .12) - .02), (zt - .12 - h*1.4, at("belt", zt - .12) - .02),
               (zt - h*1.2, ys(zt) + h), (z1 + .2, ys(z1) + h)]
        draw("side", [(z, y) for z, y in pts])
        y = ys(z1)
        draw("front", [(-w, y), (w, y), (w, y + h), (-w, y + h)])
        draw("top", [(spec["cabin"]["cowl"] + .1, -.09), (z1 + .2, -.09), (z1 + .2, .09), (spec["cabin"]["cowl"] + .1, .09)])
    elif design == "split":                 # two-tone: the lower body in the second color, with a pinline above it
        for z_a, z_b, sheet in ((z0 - .2, z1 + .2, "side"),):
            n = 12
            zs = [z_a + (z_b - z_a)*k/n for k in range(n + 1)]
            line = [(z, at("lower", z) + .04) for z in zs]
            draw(sheet, [(z_a, -.2)] + line + [(z_b, -.2)])
            draw(sheet, [(z, y + .03) for z, y in line] + [(z, y + .045) for z, y in line[::-1]])
        for sheet, z in (("front", z1), ("rear", z0)):
            y = at("lower", z) + .04
            draw(sheet, [(-w, -.2), (w, -.2), (w, y), (-w, y)])
    return color


# Rim designs that a trim can pick by name in place of the car's own wheel(). Our own designs, drawn by Painter.wheel.
RIMS = {
    "road": {"style": "spoke", "spokes": 5, "color": (196, 198, 202), "rim_ratio": .68},
    "steel": {"style": "steel", "color": (54, 56, 60), "rim_ratio": .66},
    "split": {"style": "split", "spokes": 5, "color": (178, 182, 188), "rim_ratio": .74},
    "mesh": {"style": "mesh", "spokes": 12, "color": (204, 170, 82), "rim_ratio": .75},
    "dish": {"style": "dish", "color": (226, 226, 222), "rim_ratio": .75},
    "fan": {"style": "fan", "spokes": 10, "color": (210, 212, 216), "rim_ratio": .72},
}


def layer_value(finish):
    """The alpha that stands for a finish in the livery: 255 for paint, then 191, 127 and 63."""
    if finish not in LAYERS:
        raise ValueError(f"finish {finish!r}: use one of {', '.join(LAYERS)}")
    return 255 - 64*LAYERS.index(finish)
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
EMBLEMS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emblems")   # made from Branding/ by emblems.py
EMBLEM_FILE = {"Oso Motor Co.": "Oso"}          # a maker whose badge file is not named by its full name


class FontError(RuntimeError):
    pass


class EmblemError(RuntimeError):
    pass


class Painter:
    def __init__(self, atlas, base=(235, 235, 232), swatches=None, fonts=None, font_dir=FONTS, plain=None, maker=None):
        """plain: None paints the full livery. True paints plain, in the color of the car's first fill(). A color paints plain in it.
        maker: whose badge emblem() draws, as in SPEC["maker"]."""
        self.maker, self.emblems = maker, []
        self.fonts, self.font_dir, self._faces, self.builtin = dict(fonts or {}), font_dir, {}, []
        self.plain, self.base, self.wheel_done = plain, tuple(base), False
        for role in self.fonts:                  # load every named face now, so a bad path fails before any painting
            self.face(role, 100)
        self.a, n = atlas, atlas.size*SUPER
        self.im = Image.new("RGB", (n, n), base)
        self.d = ImageDraw.Draw(self.im)
        self.fin = Image.new("L", (n, n), layer_value("paint"))       # the finish map, one layer per pixel
        self.fd = ImageDraw.Draw(self.fin)
        self.surface = "paint"           # what a colored shape is when it names no finish; build.py sets "vinyl" for stickers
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
        box = [x*SUPER, y*SUPER, (x+s)*SUPER, (y+s)*SUPER]
        self.d.rectangle(box, fill=tuple(c))
        self.fd.rectangle(box, fill=layer_value(SWATCH_FINISH.get(name, "paint")))

    def _finish(self, color, finish):
        """The finish a shape gets: the one it names, rubber for near-black, else paint (vinyl while stickers run)."""
        if finish is not None:
            return finish
        return "rubber" if max(color[:3]) <= 50 else self.surface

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
            self.fd.rectangle([x, y, x + s, y + s], fill=layer_value("metal"))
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
                self.poly(s, pts, color, detail=True, finish="rubber")
                self.line(s, pts + pts[:2], color, 2*width, finish="rubber")

    def badge(self, sheet, centre, height, text, fg, bg, shape="box", border=None, font=None, bold=0.0, fill=.56, finish="vinyl"):
        """Sponsor sticker: lettering on a box, pill or oval. height is the sticker's own height, fill the share of it
        that a capital takes. A script face wants more, since its lower case is small."""
        if self.plain is not None:
            return
        if font is None and "text" not in self.fonts:
            self.builtin.append(text)
            font = False
        w = self._width(font, text)*height*fill + height*.7
        for s in self.sheets(sheet):
            def go(d, t, im, v):
                x, y = t(centre)
                k = self.a.density*SUPER
                box = [x - w*k/2, y - height*k/2, x + w*k/2, y + height*k/2]
                line = max(1, round(height*k*.07)) if border else 1
                fill_, edge = (bg, border) if v is None else (v, v if border else None)
                if shape == "oval":
                    d.ellipse(box, fill=fill_, outline=edge, width=line)
                else:
                    d.rounded_rectangle(box, height*k*(.5 if shape == "pill" else .1), fill=fill_, outline=edge, width=line)
            self._on(s, go, finish)
        self.text(sheet, centre, height*fill, text, fg, font=font if font is not False else None, bold=bold, _counted=font is False, finish=finish)

    def emblem(self, sheet, centre, height, style="color", angle=0, maker=None, finish=None):
        """The maker's own badge, from Branding/, with its centre at centre and height metres high. It belongs to the car,
        not the livery, so a plain car and every trim keep it. style "color" is the chrome and enamel badge and "chrome" an
        all-chrome one, both in the metal finish; "white" and "black" are flat ones, as sticker vinyl. chrome and black are
        made from the white badge's outline. maker defaults to the car's own."""
        maker = maker or self.maker
        if not maker:
            raise EmblemError("emblem: no maker; give the Painter the car's SPEC['maker']")
        if style not in ("color", "white", "chrome", "black"):
            raise EmblemError(f"emblem style {style!r}: use color, white, chrome or black")
        path = os.path.join(EMBLEMS, "color" if style == "color" else "white", EMBLEM_FILE.get(maker, maker) + ".png")
        if not os.path.isfile(path):
            raise EmblemError(f"emblem {maker!r}: no badge at {path}; add it to Branding/ and run emblems.py")
        src = Image.open(path).convert("RGBA")
        if style == "chrome":
            from emblems import chrome
            src = chrome(src)
        elif style == "black":
            src = Image.merge("RGBA", (*Image.new("RGB", src.size, (20, 21, 23)).split(), src.getchannel("A")))
        px = height*self.a.density*SUPER
        im = src.resize((max(1, round(src.width*px/src.height)), max(1, round(px))), Image.LANCZOS)
        if angle:
            im = im.rotate(angle, expand=True, resample=Image.BICUBIC)
        mask = im.getchannel("A")
        finish = finish or ("metal" if style in ("color", "chrome") else "vinyl")
        for s in self.sheets(sheet):
            def go(d, t, tile, v):
                x, y = t(centre)
                at = (int(x - im.width/2), int(y - im.height/2))
                tile.paste(im.convert("RGB") if v is None else Image.new("L", im.size, v), at, mask)
            self._on(s, go, finish)
            self.emblems.append(s)

    def _width(self, font, text):
        """Width of text in units of its cap height."""
        if font is False:
            return ImageFont.load_default(100).getlength(text)/72
        return self.face(font, 100, text).getlength(text)/self.cap(font)

    def lens(self, sheet, pts, kind="head", cells=3):
        """Shaped lamp glass drawn on a flat sheet, to sit under Mesh.patch."""
        colors = {"head": [(206, 214, 222), (176, 186, 196)], "tail": [(186, 22, 20), (150, 14, 14)], "indicator": [(240, 140, 36), (214, 112, 24)]}[kind]
        self.poly(sheet, pts, colors[0], detail=True, finish="metal")
        a, b, c, d = [np.array(p, float) for p in pts]
        for k in range(cells):
            u, v = k/cells, (k + .5)/cells
            self.poly(sheet, [a*(1-u)+b*u, a*(1-v)+b*v, d*(1-v)+c*v, d*(1-u)+c*u], colors[1], detail=True, finish="metal")
        self.line(sheet, [a, b, c, d, a], (16, 17, 18), .012)

    def sheets(self, sheet):
        return ("left", "right") if sheet == "side" else (sheet,)

    def _on(self, sheet, draw, finish="paint"):
        """Draw on one sheet without spilling onto its neighbours: the colors with v None, then the finish map with v its value."""
        x0, y0, x1, y1 = self.clip[sheet]
        t = lambda p: tuple(v*SUPER - o for v, o in zip(self.a.px(sheet, *p), (x0, y0)))
        for image, v in ((self.im, None), (self.fin, layer_value(finish))):
            tile = image.crop((x0, y0, x1, y1))
            draw(ImageDraw.Draw(tile), t, tile, v)
            image.paste(tile, (x0, y0))

    def fill(self, sheet, color, finish="paint"):
        if self.plain is not None:
            color = self.body_color(color)
        for s in self.sheets(sheet):
            self._on(s, lambda d, t, im, v: d.rectangle([0, 0, *im.size], fill=color if v is None else v), finish)

    def poly(self, sheet, pts, color, detail=False, finish=None):
        if self._livery(color, detail):
            return
        for s in self.sheets(sheet):
            self._on(s, lambda d, t, im, v: d.polygon([t(p) for p in pts], fill=color if v is None else v), self._finish(color, finish))

    def line(self, sheet, pts, color=(40, 42, 46), width=.008, finish=None):
        w = max(1, round(width*self.a.density*SUPER))
        for s in self.sheets(sheet):
            self._on(s, lambda d, t, im, v: d.line([t(p) for p in pts], fill=color if v is None else v, width=w, joint="curve"),
                     self._finish(color, finish))

    def disc(self, sheet, c, r, color, ring=None, ring_width=.012, detail=False, finish=None):
        if self._livery(color, detail):          # on a plain car a colored disc keeps its shape, as a filler cap would
            color = self.body_color()
            if ring is not None and max(ring[:3]) > 50:
                ring = None
        px = r*self.a.density*SUPER
        for s in self.sheets(sheet):
            def go(d, t, im, v):
                x, y = t(c)
                d.ellipse([x-px, y-px, x+px, y+px], fill=color if v is None else v, outline=(ring if v is None else v) if ring else None,
                          width=round(ring_width*self.a.density*SUPER) if ring else 1)
            self._on(s, go, self._finish(color, finish))

    def text(self, sheet, centre, height, text, color, angle=0, slant=0.0, outline=None, font=None, bold=0.0, width=None, _counted=False,
             finish="vinyl"):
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
            def go(d, t, im, v):
                x, y = t(centre)
                at = (int(x - m.size[0]/2), int(y - m.size[1]/2))
                if outline:
                    im.paste(Image.new(im.mode, m.size, outline if v is None else v), at, m.filter(ImageFilter.MaxFilter(2*(size//22) + 1)))
                im.paste(Image.new(im.mode, m.size, color if v is None else v), at, m)
            self._on(s, go, finish)

    def grille(self, sheet, pts, bars=5, color=(16, 17, 18), bar=(58, 60, 64)):
        self.poly(sheet, pts, color, detail=True, finish="rubber")
        lo, hi = np.min(pts, 0), np.max(pts, 0)
        for k in range(1, bars):
            y = lo[1] + (hi[1] - lo[1])*k/bars
            self.line(sheet, [(lo[0] + .02, y), (hi[0] - .02, y)], bar, .006, finish="rubber")

    def wheel(self, spokes=8, color=(238, 238, 236), gap=(30, 31, 33), rim_ratio=.72, tyre="NORDGRIP", font=None, style="spoke"):
        """The rim and tyre picture. style: spoke (the default), split (pairs of thin spokes), mesh (crossed wires), dish
        (a flat face with holes), steel (a pressed wheel with a small cap) or fan (curved vanes). RIMS names ready designs."""
        x, y, s = [v*SUPER for v in self.a.rect["wheel"]]
        cx, cy, R = x + s/2, y + s/2, s*.48
        self.wheel_done = True
        if self.plain is not None:               # a plain car's tyres carry no brand
            tyre = ""
        d = self.d
        circle = lambda r, c: d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=c)
        d.rectangle([x, y, x+s, y+s], fill=SWATCH["tyre"])
        self.fd.rectangle([x, y, x+s, y+s], fill=layer_value("rubber"))
        self.fd.ellipse([cx - R*rim_ratio, cy - R*rim_ratio, cx + R*rim_ratio, cy + R*rim_ratio], fill=layer_value("metal"))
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
        r0, r1 = R*.12, R*rim_ratio*.9
        at = lambda r, b: (cx + r*math.cos(b), cy + r*math.sin(b))
        if style in ("spoke", "split"):
            for k in range(spokes):
                for off in ((0,) if style == "spoke" else (-.11, .11)):
                    a = 2*math.pi*k/spokes + off
                    half = math.pi/spokes*(.62 if style == "spoke" else .16)
                    d.polygon([at(r, b) for r, b in ((r0, a - half*1.6), (r1, a - half*.62), (r1, a + half*.62), (r0, a + half*1.6))], fill=color)
                    d.line([*at(r0, a), *at(r1, a)], fill=shade(.80), width=max(1, int(R*.02)))
        elif style == "mesh":
            for k in range(spokes*2):
                for turn in (-.42, .42):
                    a = math.pi*k/spokes
                    d.line([*at(r0, a), *at(r1, a + turn)], fill=color, width=max(1, int(R*.032)))
        elif style == "dish":
            circle(R*rim_ratio*.9, shade(.92))
            for k in range(6):
                a = 2*math.pi*k/6 + .26
                px, py = at(R*rim_ratio*.58, a)
                hr = R*rim_ratio*.17
                d.ellipse([px-hr, py-hr, px+hr, py+hr], fill=gap)
        elif style == "steel":
            circle(R*rim_ratio*.9, shade(.9))
            circle(R*rim_ratio*.62, shade(1.15))
            for k in range(8):
                a = 2*math.pi*k/8
                px, py = at(R*rim_ratio*.74, a)
                hr = R*rim_ratio*.07
                d.ellipse([px-hr, py-hr, px+hr, py+hr], fill=gap)
            color = (196, 198, 202)              # a small chrome cap
        elif style == "fan":
            circle(R*rim_ratio*.9, shade(.55))
            for k in range(spokes):
                a = 2*math.pi*k/spokes
                d.polygon([at(r0, a), at(R*rim_ratio*.55, a + .30), at(r1, a + .62), at(r1, a + .80), at(R*rim_ratio*.55, a + .52), at(r0, a + .30)], fill=color)
        else:
            raise ValueError(f"rim style {style!r}: use spoke, split, mesh, dish, steel or fan")
        circle(R*.21, shade(.86))
        for k in range(5):
            a = 2*math.pi*k/5 + .3
            bx, by, br = cx + R*.145*math.cos(a), cy + R*.145*math.sin(a), R*.026
            d.ellipse([bx-br, by-br, bx+br, by+br], fill=gap)
        circle(R*.075, gap)

    def carbon(self, outline, cell=.02, sheet="top"):
        """Carbon fibre over the body paint inside an outline on a sheet, given in that sheet's metres ((z, x) on top): a carbon
        bonnet, roof, boot lid or tailgate. Only pixels painted as body paint change, so lamps, grilles, vents and trim keep their own look.
        A panel with no body paint in it, such as a roof the livery paints black, turns to carbon where it is black.
        Lettering painted after this call goes on top, as stickers would on a real carbon panel."""
        x0, y0, x1, y1 = self.clip[sheet]
        mask = Image.new("L", (x1 - x0, y1 - y0), 0)
        t = lambda p: tuple(v*SUPER - o for v, o in zip(self.a.px(sheet, *p), (x0, y0)))
        ImageDraw.Draw(mask).polygon([t(p) for p in outline], fill=255)
        fin = np.asarray(self.fin.crop((x0, y0, x1, y1)))
        inside = (np.asarray(mask) > 0) & (fin == layer_value("paint"))
        if not inside.any():             # a panel the livery paints black, such as a black roof: carbon takes its place
            inside = (np.asarray(mask) > 0) & (fin == layer_value("rubber"))
        if not inside.any():
            return 0.0
        c = cell*self.a.density*SUPER                          # one tow of the weave, in pixels
        yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0]
        i, j = np.floor(xx/c).astype(int), np.floor(yy/c).astype(int)
        warp = ((i + j)//2) % 2 == 0                           # a 2 by 2 twill: the diagonal bands of a real weave
        along = np.where(warp, (xx % c)/c, (yy % c)/c)
        sheen = .78 + .22*np.sin(along*math.pi)
        a, b = np.array(CARBON[0], float), np.array(CARBON[1], float)
        rgb = np.where(warp[..., None], a, b)*sheen[..., None]
        tile = np.asarray(self.im.crop((x0, y0, x1, y1))).copy()
        tile[inside] = np.clip(rgb[inside], 0, 255).astype("uint8")
        self.im.paste(Image.fromarray(tile), (x0, y0))
        fin = np.asarray(self.fin.crop((x0, y0, x1, y1))).copy()
        fin[inside] = layer_value("vinyl")
        self.fin.paste(Image.fromarray(fin), (x0, y0))
        return inside.mean()

    def finish(self, spec, strength=1.0, layers=False):
        """Bake soft shading into the paint: darker sills and arches, lighter shoulders. The originals do this too.
        layers=True puts the finish map in the alpha channel, for a car whose paint reads a table."""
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
        out = Image.fromarray(np.clip(im*k[..., None], 0, 255).astype("uint8"))
        if layers:                       # a box filter, so an edge between two finishes blends them as the shader does
            out.putalpha(self.fin.resize((self.a.size, self.a.size), Image.BOX))
        return out
