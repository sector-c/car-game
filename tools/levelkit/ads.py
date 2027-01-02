"""Billboards with pictures: one of the free pictures in photos/ads under the words of an invented brand, each laid out its own way.

ADS says which brand gets which picture. The words themselves stay in the country's BILLBOARDS, so one picture can serve a Japanese
and an American board. A brand without an entry here is painted as plain lettering by citytex.py.
"""
import os
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from photos import HERE
from stores import CREAM, GOLD, INK, NAVY, RED, WHITE, stamp, upright, write

W, H = 1024, 512


@dataclass(frozen=True)
class Ad:
    picture: str
    name: tuple                         # where the large words go: left, top, right, bottom in shares of the board
    line: tuple                         # the second line
    small: tuple                        # the small print
    ink: tuple = WHITE
    line_ink: tuple = None              # as ink when left out
    align: str = "start"
    shade: tuple = None                 # (side, colour, strength): darkens the picture behind the words. side: left, right, foot, head or all
    face: str = None                    # a face other than the one in BILLBOARDS
    line_face: str = "gothic_black"
    plate: tuple = None                 # (left, top, right, bottom, colour): a flat field under the words
    paper: tuple = None                 # the picture is printed onto this colour, at the right, with its white left out
    rule: tuple = None                  # (left, top, right, colour): a thin line between the words


ADS = {
    "KESTREL TIRES": Ad("car", (.05, .10, .56, .40), (.05, .44, .40, .54), (.05, .84, .36, .92), INK, WHITE),
    "HOSHIZORA": Ad("waves", (.045, .16, .395, .46), (.06, .56, .38, .66), (.06, .84, .38, .90), CREAM, GOLD, "middle", plate=(0, 0, .44, 1, NAVY), rule=(.16, .51, .28, GOLD)),
    "Umbra Coffee": Ad("croissant", (.56, .20, .95, .56), (.56, .60, .95, .70), (.56, .84, .95, .91), CREAM, GOLD, "end", line_face="retro"),
    "ORBITO": Ad("chess", (.05, .14, .55, .56), (.05, .62, .42, .73), (.05, .85, .36, .92), WHITE, GOLD),
    "HALFMOON HOTEL": Ad("harbour_night", (.05, .07, .80, .25), (.05, .81, .50, .90), (.64, .82, .95, .89), CREAM, shade=("foot", (6, 10, 30), .85)),
    "TANUMA": Ad("boombox", (.05, .12, .42, .38), (.05, .42, .36, .51), (.05, .85, .38, .92), CREAM, INK),
    "VOLTRA": Ad("television", (.05, .14, .52, .46), (.05, .52, .50, .62), (.05, .84, .42, .91), WHITE, GOLD),
    "BLUE HERON": Ad("herons", (.05, .09, .60, .31), (.05, .36, .36, .44), (.05, .84, .26, .91), (16, 30, 72)),
    "Sugar Tram": Ad("cake", (.05, .14, .47, .58), (.06, .64, .36, .74), (.06, .85, .30, .92), (122, 24, 54), WHITE),
    "MIRADOR": Ad("spectacles", (.05, .12, .46, .34), (.05, .39, .32, .47), (.05, .85, .20, .91), CREAM, GOLD),
    "RED LETTER DAY": Ad("curtain", (.06, .27, .94, .58), (.28, .64, .72, .73), (.20, .86, .80, .93), WHITE, GOLD, "middle", ("all", (70, 0, 8), .52)),
    "SKYLARK AIR": Ad("coast", (.05, .09, .72, .27), (.05, .31, .38, .40), (.05, .86, .40, .93), WHITE, GOLD, face="race"),
    "NORDGRIP": Ad("snow_path", (.05, .10, .74, .34), (.05, .80, .44, .90), (.66, .82, .95, .89), WHITE, GOLD, shade=("all", (8, 16, 34), .42)),
    "GOLD'N CLUCK": Ad("rooster", (.05, .14, .54, .42), (.05, .52, .46, .66), (.05, .84, .42, .92), (150, 20, 16), INK, paper=(250, 190, 40)),
    "THE LATE TRAIN": Ad("station", (.10, .48, .90, .76), (.24, .40, .76, .46), (.30, .86, .70, .93), WHITE, (190, 214, 236), "middle", ("foot", (4, 8, 18), .95), line_face="gothic"),
    "LANTERN FILMS": Ad("lantern", (.42, .20, .94, .48), (.42, .54, .74, .64), (.42, .84, .76, .91), CREAM, (240, 150, 60), shade=("right", (10, 0, 0), .35)),
}


def picture(name):
    return Image.open(os.path.join(HERE, "ads", name + ".jpg")).convert("RGB")


def shaded(im, side, colour, strength):
    """The picture, darker toward one side so that light words stand out."""
    x, y = np.meshgrid(np.linspace(0, 1, im.width), np.linspace(0, 1, im.height))
    k = dict(left=1 - x*1.6, right=x*1.6 - .6, foot=y*1.7 - .7, head=1 - y*1.7, all=np.ones_like(x))[side]
    k = (np.clip(k, 0, 1)**.8*strength)[..., None]
    return Image.fromarray((np.asarray(im, float)*(1 - k) + np.array(colour)*k).astype("u1"))


def draw(ad, design):
    """One board, 1024 x 512. design is its row in BILLBOARDS: words, face, second line, small print, ground, ink."""
    name, face, line, small, *_ = design
    if ad.paper:
        im = Image.new("RGB", (W, H), ad.paper)
        q = np.asarray(picture(ad.picture).resize((H - 30, H - 30)), float)/255
        im.paste(Image.fromarray((q*np.array(ad.paper)).astype("u1")), (W - H + 10, 15))
    else:
        im = picture(ad.picture)
    if ad.shade:
        im = shaded(im, *ad.shade)
    d = ImageDraw.Draw(im)
    at = lambda b: (b[0]*W, b[1]*H, b[2]*W, b[3]*H)
    if ad.plate:
        d.rectangle(at(ad.plate[:4]), fill=ad.plate[4])
    write(d, name, ad.face or face, at(ad.name), ad.ink, .95, ad.align)
    if line:
        write(d, line, ad.line_face, at(ad.line), ad.line_ink or ad.ink, .9, ad.align)
    write(d, small, "gothic", at(ad.small), ad.ink, .85, ad.align)
    if ad.rule:
        x0, y, x1, colour = ad.rule
        d.rectangle([x0*W, y*H, x1*W, y*H + 3], fill=colour)
    return im


# Where the subject stands in the pictures that also hang in shop windows, as a share of the width, and the brand on them
POSTERS = (("car", .68, "KESTREL TIRES"), ("croissant", .28, "Umbra Coffee"), ("cake", .72, "Sugar Tram"), ("boombox", .70, "TANUMA"), ("curtain", .62, "RED LETTER DAY"),
           ("herons", .66, "BLUE HERON"), ("coast", .30, "SKYLARK AIR"), ("station", .48, "THE LATE TRAIN"), ("lantern", .26, "LANTERN FILMS"), ("waves", .72, "HOSHIZORA"))


def posters(k, size=(108, 156)):
    """A small upright poster for a shop window."""
    name, x, brand = POSTERS[k*7 % len(POSTERS)]
    im = picture(name)
    wide = im.height*size[0]/(size[1] - 26)
    left = min(max(0, x*im.width - wide/2), im.width - wide)
    out = Image.new("RGB", size, INK)
    out.paste(im.crop([int(left), 0, int(left + wide), im.height]).resize((size[0], size[1] - 26), Image.LANCZOS))
    write(ImageDraw.Draw(out), brand, "gothic_black", (6, size[1] - 23, size[0] - 6, size[1] - 3), CREAM)
    return out


# Upright signs, by their word. photo: a picture over the word, or behind it ("full"). icon: a pictogram over it. bulbs: a border of
# light bulbs. neon: glowing tube on a dark board. Words without an entry stay plain lettering, as some always are.
LOOKS = {
    "HOTEL": ("neon", "moon-stars"), "PIZZA": ("icon", "pizza"), "CINEMA": ("full", "curtain", .30), "DRUGS": ("neon", "pill"), "BAR": ("neon", "martini"), "RADIO": ("photo", "boombox", .72),
    "LOANS": ("bulbs", "coins"), "DINER": ("bulbs", "coffee"), "BOWL": ("icon", "bowling-ball"), "JAZZ": ("full", "herons", .72), "GYM": ("icon", "barbell"), "LIQUOR": ("full", "waves", .80),
    "HALFMOON": ("full", "harbour_night", .42), "STEAKS": ("bulbs", "knife"), "BOOKS": ("icon", "book-open"),
}


def blade(look, row, size=(256, 1024)):
    """One upright sign. row is its entry in the country's BLADES: word, face, foot, ground, ink."""
    kind, what, *more = look
    word, role, foot, back, ink = row
    w, h = size
    if kind in ("photo", "full"):
        im, x = Image.new("RGB", size, back), more[0]
        q = picture(what)
        tall = h if kind == "full" else 330
        wide = q.height*w/tall
        left = min(max(0, x*q.width - wide/2), q.width - wide)
        im.paste(q.crop([int(left), 0, int(left + wide), q.height]).resize((w, tall), Image.LANCZOS))
        if kind == "full":
            im = shaded(im, "all", (0, 0, 0), .42)
            ink = WHITE
        upright(im, word, role, (40, 40 if kind == "full" else 350, w - 40, 850), ink)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 880, w, h], fill=INK if kind == "full" else ink)
        write(d, foot, "gothic_black", (24, 892, w - 24, 1008), GOLD if kind == "full" else back, .7)
    elif kind == "neon":
        tube = Image.new("RGB", size)
        glow = tuple(int(90 + .65*c) for c in max(back, ink, key=lambda c: max(c) - min(c)))
        d = ImageDraw.Draw(tube)
        d.rounded_rectangle([20, 20, w - 20, h - 20], 40, outline=glow, width=7)
        stamp(tube, what, (62, 44, w - 62, 176), glow)
        upright(tube, word, role, (56, 196, w - 56, 850), glow)
        write(d, foot, "gothic_black", (44, 872, w - 44, 980), glow, .7)
        halo = np.asarray(tube.filter(ImageFilter.GaussianBlur(16)), float)*1.1
        upright(tube, word, role, (56, 196, w - 56, 850), tuple((c + 510)//3 for c in glow))
        im = Image.fromarray(np.clip(np.asarray(tube, float) + halo + np.array([16, 15, 20]), 0, 255).astype("u1"))
    else:
        im = Image.new("RGB", size, back)
        d = ImageDraw.Draw(im)
        if kind == "bulbs":
            d.rectangle([0, 0, w, h], fill=tuple(int(c*.45) for c in back))
            d.rectangle([40, 40, w - 40, h - 40], fill=back)
            for y in range(20, h, 41):
                for x in (20, w - 20):
                    d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=(255, 232, 170))
            for x in range(63, w - 30, 43):
                for y in (20, h - 20):
                    d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=(255, 232, 170))
            stamp(im, what, (66, 54, w - 66, 180), ink)
            upright(im, word, role, (62, 196, w - 62, 840), ink)
            write(d, foot, "gothic_black", (54, 856, w - 54, 964), ink, .7)
        else:
            d.ellipse([14, 14, w - 14, w - 14], fill=ink)
            stamp(im, what, (54, 54, w - 54, w - 54), back)
            upright(im, word, role, (40, 276, w - 40, 860), ink)
            write(d, foot, "gothic_black", (24, 886, w - 24, 1000), ink, .7)
    return im
