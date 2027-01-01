"""Sokombi Bubbi: an original round little two-door. A tall bubble cabin with a cut-off tail, full round wings, and a dark band across the nose that holds two round lamps."""
import math

SPEC = {
    "name": "Bubbi",
    "length": (-1.95, 1.98), "width": 1.81, "height": 1.50,
    "axles": (1.255, -1.255), "track": 1.55, "wheel_radius": .315, "wheel_width": .24, "rim_radius": .215,
    "arch_radius": .385, "flare": .045, "flare_width": .24, "arch_lip": {"width": .05, "out": .018},
    "lines": [
        {"name": "sill", "split": 2, "points": [(-1.95, .62, .34), (-1.6, .76, .25), (-.75, .80, .20), (.75, .80, .20), (1.6, .76, .22), (1.98, .60, .27)]},
        {"name": "lower", "split": 2, "until": 2, "crease": (-.84, .84), "points": [(-1.95, .70, .50), (-1.55, .82, .46), (-.75, .825, .34), (.75, .825, .34), (1.55, .81, .42), (1.98, .68, .46)]},
        {"name": "waist", "split": 2, "until": 2, "round": True, "points": [(-1.95, .715, .70), (-1.255, .865, .76), (-.5, .815, .64), (.5, .815, .64), (1.255, .855, .745), (1.98, .69, .63)]},
        {"name": "shoulder", "split": 1, "crease": True, "round": True, "points": [(-1.95, .66, .90), (-1.255, .80, .97), (-.5, .775, .915), (.5, .775, .90), (1.255, .785, .905), (1.98, .60, .775)]},
        {"name": "belt", "points": [(-1.95, .58, .96), (-1.255, .695, 1.03), (-.5, .715, .985), (.5, .715, .965), (1.255, .68, .97), (1.98, .50, .825)]},
    ],
    "crown": [(-1.95, .02), (.8, .05), (1.3, .065), (1.98, .035)],
    "stations": [(-1.78, 1), (0, 2), (1.02, 2), (1.72, 0)],
    "bumper": {"line": "lower", "out": .028},
    "nose": {"rake": [(0, -.07), (.25, .02), (.5, .02), (.75, -.015), (1, -.07)], "bulge": .065, "blend": .40, "corner": .20, "tuck": .55,
             "recess": [(.23, .36, .42, .05)]},
    "rump": {"rake": [(0, -.08), (.25, .03), (.5, .02), (.75, -.01), (1, -.06)], "bulge": .07, "blend": .34, "corner": .20, "tuck": .5},
    "cabin": {
        "cowl": .92, "tail": -1.72,
        "pillars": [(.92, .30), (-.42, -.44), (-1.72, -1.28)],       # (z at the belt, z at the roof)
        "windows": [(-.37, .81), (-1.32, -.47)],
        "roof": [(-1.28, .49, 1.345, .04), (-.85, .55, 1.435, .05), (-.35, .575, 1.465, .05), (.05, .56, 1.435, .05), (.30, .525, 1.37, .05)],
        "cowl_bulge": .17, "screen_bulge": .13, "tail_bulge": .07, "rear_bulge": .07, "tumble": .025, "banner": .85, "seat_z": -.22,
    },
}

HEAD = [(.435, .605), (.545, .605), (.545, .705), (.435, .705)]                                 # painted under the round lamps, for the levels that drop them
TAIL = ((.58, .80, .070), (.60, .635, .055))                                                   # a big round lamp over a small one


def extras(m, lv):
    # A short lip over the tail window, standing on two stems
    m.box("body", "accent", (-.50, 1.405, -1.55), (.50, 1.440, -1.30), taper=(.96, .8), shift=(0, .03), mirror=False)
    m.box("body", "black", (.26, 1.30, -1.44), (.285, 1.415, -1.33), shift=(0, .04))
    if lv < 2:
        m.box("body", "accent2", (.79, .985, .60), (.945, 1.095, .70), taper=(.82, .70)); m.box("body", "black", (.70, .955, .63), (.83, 1.01, .69))
        n = 14 if lv == 0 else 8
        m.disc("lamps_head", "lens", (.50, .655, m.surface("front", .50, .655)[2] + .030), .092, (.22, .10, 1), n, .06)
        for x, y, r in TAIL:
            m.disc("lamps_brake", "tail", (x, y, m.surface("rear", x, y)[2] - .020), r, (.22, .02, -1), n, .05)
    if lv == 0:
        for x in (.15, .36):                                                                          # four rally lamps on a bar
            m.disc("lamps_head", "spot", (x, .465, 2.125 - .16*x*x), .075, (.04, .03, 1), 12, .08)
        m.tube("body", "metal", (-.50, .385, 2.06), (.50, .385, 2.06), .016, 6, mirror=False)
        m.box("body", "accent2", (-.15, 1.495, -.14), (.15, 1.56, -.46), taper=(.85, .5), shift=(0, -.07), mirror=False)     # roof scoop
        m.box("body", "black", (-.13, 1.50, -.141), (.13, 1.54, -.137), mirror=False)
        for k in range(3):                                                                            # bonnet louvres
            z = 1.16 + .10*k
            y = m.surface("top", .30, z)[1]
            m.box("body", "black", (.19, y - .012, z - .028), (.42, y + .014, z + .028), taper=(.96, .2), shift=(0, -.025))
        m.box("body", "black", (-.60, .205, 1.66), (.60, .222, 1.985), taper=(.94, 1), mirror=False)
        m.box("body", "tyre", (.66, .05, .80), (.90, .22, .82)); m.box("body", "tyre", (.66, .05, -1.76), (.90, .25, -1.74))
        m.tube("body", "metal", (0, .30, -1.90), (0, .30, -2.11), .055, 10, mirror=False); m.disc("body", "black", (0, .30, -2.111), .045, (0, 0, -1), 10, mirror=False)


SPEC["extras"] = extras
# A geometric sans for the maker, a plump face for numbers, a condensed one for small print and a script for the car's own name.
SPEC["fonts"] = {"text": "squadaone/SquadaOne-Regular.ttf", "number": "lilitaone/LilitaOne-Regular.ttf", "maker": "jost/Jost-Bold.ttf",
                 "sponsor": "syncopate/Syncopate-Bold.ttf", "script": "yellowtail/Yellowtail-Regular.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
BERRY, PLUM, MINT, CREAM, SUN, INK = (200, 30, 88), (54, 18, 50), (140, 222, 196), (248, 243, 230), (250, 190, 50), (23, 21, 26)
SWATCHES = {"accent": PLUM, "accent2": PLUM}


def ribbon(p, sheet, mid, color):
    """A curved band through (a, b, half width) points."""
    from carkit import curve
    t = [i/40 for i in range(41)]
    n = len(mid) - 1
    get = lambda k: [float(curve([(i/n, q[k]) for i, q in enumerate(mid)], u)[0]) for u in t]
    x, y, w = get(0), get(1), get(2)
    up, down = [], []
    for i in range(41):
        j, k = max(i - 1, 0), min(i + 1, 40)
        dx, dy = x[k] - x[j], y[k] - y[j]
        L = math.hypot(dx, dy) or 1
        up.append((x[i] - dy/L*w[i], y[i] + dx/L*w[i])); down.append((x[i] + dy/L*w[i], y[i] - dx/L*w[i]))
    p.poly(sheet, up + down[::-1], color)


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, BERRY)
    # The twist inside a glass marble: three ribbons that cross and swell along the flank
    p.poly("side", [(-2.3, .1), (2.3, .1), (2.3, .30), (.8, .30), (-.8, .30), (-2.3, .38)], INK)
    ribbon(p, "side", [(2.1, .52, .02), (1.2, .78, .07), (.2, .48, .12), (-.9, .66, .11), (-2.2, .98, .15)], PLUM)
    ribbon(p, "side", [(2.1, .56, .01), (1.2, .74, .035), (.2, .56, .06), (-.9, .56, .09), (-2.2, .80, .10)], CREAM)
    ribbon(p, "side", [(2.1, .60, .01), (1.2, .68, .025), (.2, .66, .03), (-.9, .45, .055), (-2.2, .62, .07)], MINT)
    ribbon(p, "top", [(2.2, .30, .02), (1.3, -.25, .12), (.4, .10, .20), (-.5, .34, .22), (-1.3, -.10, .20), (-2.2, -.40, .12)], PLUM)
    ribbon(p, "top", [(2.2, .24, .01), (1.3, -.10, .06), (.4, -.12, .11), (-.5, .16, .12), (-1.3, .12, .11), (-2.2, -.20, .08)], CREAM)
    ribbon(p, "top", [(2.2, .18, .01), (1.3, .06, .035), (.4, -.30, .06), (-.5, -.06, .07), (-1.3, .28, .06), (-2.2, .02, .05)], MINT)
    p.poly("front", [(-1, .1), (1, .1), (1, .245), (-1, .245)], INK); p.grille("front", [(-.44, .235), (.44, .235), (.44, .355), (-.44, .355)], 4)
    band = [(.0, .565), (.40, .555), (.60, .560), (.70, .600), (.70, .700), (.60, .745), (.40, .750), (.0, .735)]
    p.poly("front", band + [(-x, y) for x, y in band[::-1]], INK)                                       # the dark band across the nose
    p.poly("side", [(1.80, .60), (2.3, .58), (2.3, .74), (1.84, .72)], INK)
    p.poly("rear", [(-1, .1), (1, .1), (1, .40), (-1, .40)], INK)
    for s in (1, -1):
        p.lens("front", [(s*x, y) for x, y in HEAD], "head", 3)
        for x, y, r in TAIL:
            r *= .75
            p.lens("rear", [(s*(x - r), y - r), (s*(x + r), y - r), (s*(x + r), y + r), (s*(x - r), y + r)], "tail", 1)
        p.lens("front", [(s*.52, .40), (s*.64, .40), (s*.64, .445), (s*.52, .445)], "indicator", 2)
        p.lens("rear", [(s*.42, .60), (s*.50, .60), (s*.50, .67), (s*.42, .67)], "indicator", 1)
    p.line("side", [(.70, .25), (.72, .60), (.78, .95)]); p.line("side", [(.70, .25), (-.45, .25), (-.47, .98)])
    p.line("side", [(-1.66, .48), (-2.3, .505)], INK, .010); p.line("side", [(1.66, .43), (2.3, .46)], INK, .010)
    p.poly("side", [(-.40, .86), (-.25, .86), (-.25, .89), (-.40, .89)], INK)
    p.line("top", [(1.02, -.58), (1.72, -.40), (1.84, -.20), (1.84, .20), (1.72, .40), (1.02, .58)])
    p.line("rear", [(-.50, .96), (-.48, .56), (.48, .56), (.50, .96)])


def stickers(p):
    for s in ("left", "right"):
        p.disc(s, (.14, .625), .225, CREAM, INK, .014)
        p.text(s, (.14, .625), .21, "40", PLUM, font="number")
        p.poly(s, [(-.10, .335), (.38, .335), (.38, .405), (-.10, .405)], PLUM); p.text(s, (.14, .37), .040, "RALLYTIME", SUN, font="sponsor", width=.42)
    p.text("side", (.12, .255), .050, "SOKOMBI", CREAM, font="maker", width=.60)
    p.text("side", (-1.70, .865), .100, "Bubbi", CREAM, font="script")
    p.badge("side", (.55, .84), .052, "ORRIN", CREAM, INK); p.badge("side", (-.28, .78), .052, "VELMA", INK, MINT)
    p.badge("side", (.55, .42), .052, "TAVO", INK, SUN); p.badge("side", (-.30, .40), .056, "HALDEN", CREAM, PLUM, font="sponsor")
    p.badge("side", (1.74, .35), .050, "MIRREN", INK, SUN); p.badge("side", (-1.80, .425), .058, "NORDGRIP", INK, SUN, font="brand")
    p.badge("side", (1.75, .53), .056, "Brisa", CREAM, PLUM, font="script", fill=.85); p.badge("side", (-1.82, .56), .054, "OSTERO", PLUM, CREAM, font="sponsor")
    p.text("side", (.14, .905), .036, "L. AMSEL   T. OKORO", CREAM)
    p.poly("top", [(.14, -.7), (.36, -.7), (.36, .7), (.14, .7)], INK); p.text("top", (.275, 0), .066, "SOKOMBI", CREAM, angle=90, font="maker", width=.80)
    p.disc("top", (-.78, 0), .22, CREAM, INK, .014); p.text("top", (-.78, 0), .20, "40", PLUM, angle=-90, font="number")
    p.text("front", (0, .655), .052, "SOKOMBI", CREAM, font="maker", width=.50); p.badge("front", (0, .300), .070, "SK 040", INK, SUN, border=INK)
    p.text("rear", (0, .84), .060, "SOKOMBI", CREAM, font="maker", width=.62); p.badge("rear", (0, .47), .085, "SK 040", INK, SUN, border=INK)
    p.text("rear", (0, .70), .085, "Bubbi", MINT, font="script")
    p.badge("rear", (.46, .33), .060, "ORRIN", CREAM, INK); p.badge("rear", (-.46, .33), .060, "NORDGRIP", INK, SUN, font="brand")
    p.wheel(spokes=6, color=(236, 234, 226), font="brand")
