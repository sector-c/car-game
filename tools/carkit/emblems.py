"""python3 emblems.py [--check]

Turns the maker badges in Branding/ into the pictures the painter lays on a car: emblems/color/MAKER.png, the chrome and
enamel badge, and emblems/white/MAKER.png, the flat white one. Run it after a badge in Branding/ changes, and commit the
pictures with it, so a car build needs nothing but Pillow. A maker with only a white badge gets a chrome one made from
its outline, in the same chrome the other badges use. --check only says whether the pictures match the badges.

Needs cairosvg (pip install cairosvg), which needs the cairo library: brew install cairo, or apt install libcairo2.
"""
import io
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BRANDING = os.path.join(HERE, "..", "..", "Branding")
OUT = os.path.join(HERE, "emblems")
HEIGHT = 256        # pixels of the badge's own height; the painter draws a car's emblem at about 60 per metre of badge
# The chrome of the badges in Branding/Color, top to bottom, for a maker that has only a white badge
CHROME = ((0, (255, 255, 255)), (.167, (216, 224, 235)), (.333, (149, 157, 170)), (.5, (98, 105, 119)),
          (.667, (185, 196, 206)), (.833, (255, 255, 255)), (1, (166, 177, 191)))


def render(path):
    """The badge as an RGBA picture HEIGHT pixels high, cut to its own outline."""
    import cairosvg
    png = cairosvg.svg2png(url=path, output_height=HEIGHT*4)
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    return im.resize((max(1, round(im.width*HEIGHT/im.height)), HEIGHT), Image.LANCZOS)


def chrome(white):
    """A chrome badge from a white one: the same outline, shaded like the chrome on the color badges."""
    w, h = white.size
    ramp = Image.new("RGB", (1, h))
    for y in range(h):
        t = y/max(1, h - 1)
        k = next(i for i in range(1, len(CHROME)) if CHROME[i][0] >= t)
        (t0, a), (t1, b) = CHROME[k - 1], CHROME[k]
        u = (t - t0)/(t1 - t0)
        ramp.putpixel((0, y), tuple(round(p + (q - p)*u) for p, q in zip(a, b)))
    im = ramp.resize((w, h)).convert("RGBA")
    im.putalpha(white.getchannel("A"))
    return im


def build():
    """{(style, maker file name): picture} for every badge in Branding/."""
    out = {}
    for name in sorted(os.listdir(os.path.join(BRANDING, "White"))):
        if not name.endswith(".svg"):
            continue
        stem = name[:-4]
        white = render(os.path.join(BRANDING, "White", name))
        color = os.path.join(BRANDING, "Color", name)
        out[("white", stem)] = white
        out[("color", stem)] = render(color) if os.path.isfile(color) else chrome(white)
    return out


def same(path, im):
    if not os.path.isfile(path):
        return False
    old = Image.open(path).convert("RGBA")
    if old.size != im.size:
        return False
    import numpy as np
    return int(np.abs(np.asarray(old, int) - np.asarray(im, int)).max()) <= 8


if __name__ == "__main__":
    check = "--check" in sys.argv[1:]
    stale = []
    for (style, stem), im in build().items():
        path = os.path.join(OUT, style, stem + ".png")
        if check:
            if not same(path, im):
                stale.append(os.path.relpath(path, HERE))
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im.save(path, optimize=True)
        print("wrote", os.path.relpath(path, HERE), "%dx%d" % im.size)
    if check:
        print("FAIL out of date: " + ", ".join(stale) + ". Run python3 emblems.py" if stale else "ok   emblems match Branding/")
        sys.exit(1 if stale else 0)
