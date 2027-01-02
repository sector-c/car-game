"""Okombi Bubbli: an original round little two-door drawn with three arcs: a domed cabin over two big separate fenders, with one upright round lamp on each."""
import math

SPEC = {
    "name": "Bubbli",
    "maker": "Okombi", "model_key": "bubbi", "asset_stem": "okombi_bubbli", "display_name": "Okombi Bubbli",
    "length": (-1.96, 2.00), "width": 1.81, "height": 1.51,
    "axles": (1.255, -1.255), "track": 1.55, "wheel_radius": .315, "wheel_width": .24, "rim_radius": .215,
    "arch_radius": .375, "flare": .0,
    "fender": {"x": .905, "inner": .40, "up": .585, "nose": (.70, .56), "tail": (.64, .60)},
    "lines": [
        {"name": "sill", "split": 2, "points": [(-1.96, .66, .32), (-1.6, .74, .25), (-.75, .815, .20), (.75, .815, .20), (1.6, .74, .22), (2.00, .66, .25)]},
        {"name": "lower", "split": 2, "until": 2, "crease": (-.84, .84), "points": [(-1.96, .72, .50), (-1.55, .78, .46), (-.75, .825, .33), (.75, .825, .33), (1.55, .77, .42), (2.00, .72, .45)]},
        {"name": "waist", "split": 2, "until": 2, "round": True, "points": [(-1.96, .68, .68), (-1.255, .78, .74), (-.5, .80, .62), (.5, .80, .62), (1.255, .76, .735), (2.00, .58, .62)]},
        {"name": "shoulder", "split": 1, "crease": True, "round": True, "points": [(-1.96, .56, .80), (-1.255, .74, .90), (-.5, .765, .88), (.5, .765, .88), (1.255, .68, .84), (2.00, .50, .76)]},
        {"name": "belt", "points": [(-1.96, .48, .84), (-1.255, .68, .985), (-.5, .715, .965), (.5, .71, .965), (1.255, .61, .92), (1.65, .53, .895), (2.00, .41, .82)]},
    ],
    "crown": [(-1.96, .03), (-1.5, .05), (.8, .06), (1.3, .085), (2.00, .05)],
    "stations": [(-1.78, 1), (0, 2), (1.72, 0)],
    "bumper": {"line": "lower", "out": .028},
    "nose": {"rake": [(0, -.07), (.25, .03), (.5, .015), (.75, -.045), (1, -.17)], "bulge": .070, "blend": .60, "corner": .26, "tuck": .40,
             "recess": [(.23, .36, .46, .05)]},
    "rump": {"rake": [(0, -.08), (.25, .03), (.5, .02), (.75, -.05), (1, -.15)], "bulge": .07, "blend": .40, "corner": .28, "tuck": .55},
    "cabin": {
        "cowl": 1.00, "tail": -1.60,
        "pillars": [(1.00, .36), (-.42, -.40), (-1.60, -1.08)],       # (z at the belt, z at the roof)
        "windows": [(-.37, .81), (-1.32, -.47)],
        "roof": [(-1.08, .50, 1.275, .065), (-.75, .555, 1.385, .065), (-.35, .585, 1.44, .065), (.02, .58, 1.425, .065), (.36, .545, 1.325, .07)],
        "cowl_bulge": .20, "screen_bulge": .15, "tail_bulge": .09, "rear_bulge": .09, "tumble": .035, "screen_arc": (.050, .050), "banner": .85, "seat_z": -.22,
    },
}

HEAD = [(.60, .595), (.72, .595), (.72, .735), (.60, .735)]                                    # painted under the round lamps, for the levels that drop them
LAMP, TAIL = (.668, .665, .124), (.64, .70, .085)                                              # one big round lamp on each fender


def extras(m, lv):
    if lv < 2:
        with m.part("mirrors", "stock"):
            m.box("body", "accent2", (.79, .985, .60), (.945, 1.095, .70), taper=(.82, .70)); m.box("body", "black", (.68, .945, .63), (.83, 1.01, .69))
        n = 14 if lv == 0 else 8
        x, y, r = LAMP
        m.disc("lamps_head", "lens", (x, y, m.surface("front", x, y)[2] + .055), r, (.32, .40, 1), n, .15)
        x, y, r = TAIL
        m.disc("lamps_brake", "tail", (x, y, m.surface("rear", x, y)[2] - .025), r, (.30, .25, -1), n, .08)
    if lv == 0:
        with m.part("lamps", "rally"):                                                                # two fog lamps in the intake
            for x in (.36,):
                m.disc("lamps_head", "spot", (x, .305, m.surface("front", x, .42)[2] + .005), .062, (.04, .03, 1), 12, .09)
        with m.part("roof", "rally"):                                                                 # roof scoop
            m.box("body", "accent2", (-.15, 1.480, -.14), (.15, 1.56, -.46), taper=(.85, .5), shift=(0, -.07), mirror=False)
            m.box("body", "black", (-.13, 1.495, -.19), (.13, 1.535, -.137), mirror=False)
        with m.part("front", "rally"):
            m.box("body", "black", (-.60, .215, 1.66), (.60, .240, 2.035), taper=(.94, 1), mirror=False)
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):
            m.tube("body", "metal", (0, .30, -1.90), (0, .30, -2.11), .055, 10, mirror=False); m.disc("body", "black", (0, .30, -2.111), .045, (0, 0, -1), 10, mirror=False)


SPEC["extras"] = extras
# Solid gloss paint on the round body.
SPEC["paint"] = "solid"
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
    ribbon(p, "side", [(1.0, .66, .01), (.5, .50, .07), (-.1, .46, .12), (-.9, .66, .11), (-2.2, .98, .15)], PLUM)
    ribbon(p, "side", [(1.0, .665, .006), (.5, .55, .035), (-.1, .54, .06), (-.9, .56, .09), (-2.2, .80, .10)], CREAM)
    ribbon(p, "side", [(1.0, .67, .004), (.5, .62, .022), (-.1, .60, .03), (-.9, .45, .055), (-2.2, .62, .07)], MINT)
    for zc, a, b in ((1.255, .85, .575), (-1.255, .655, .615)):                                        # the fenders stay in the body color, so their outline reads
        p.poly("side", [(zc + (a if math.cos(t) > 0 else b)*math.cos(t), .315 + .60*math.sin(t)) for t in [math.pi*k/24 for k in range(25)]], BERRY)
    p.poly("side", [(-1.9, .30), (-2.3, .30), (-2.3, 1.1), (-1.60, 1.1), (-1.60, .6)], BERRY); p.poly("side", [(-2.3, .78), (-1.02, .84), (-1.02, 1.03), (-2.3, 1.03)], BERRY)
    ribbon(p, "top", [(2.2, .30, .02), (1.3, -.25, .12), (.4, .10, .20), (-.5, .34, .22), (-1.3, -.10, .20), (-2.2, -.40, .12)], PLUM)
    ribbon(p, "top", [(2.2, .24, .01), (1.3, -.10, .06), (.4, -.12, .11), (-.5, .16, .12), (-1.3, .12, .11), (-2.2, -.20, .08)], CREAM)
    ribbon(p, "top", [(2.2, .18, .01), (1.3, .06, .035), (.4, -.30, .06), (-.5, -.06, .07), (-1.3, .28, .06), (-2.2, .02, .05)], MINT)
    p.poly("front", [(-1, .1), (1, .1), (1, .29), (-1, .29)], INK); p.grille("front", [(-.44, .235), (.44, .235), (.44, .355), (-.44, .355)], 4)
    p.poly("rear", [(-1, .1), (1, .1), (1, .40), (-1, .40)], INK)
    for s in (1, -1):
        p.lens("front", [(s*x, y) for x, y in HEAD], "head", 3)
        for x, y, r in (TAIL,):
            r *= .7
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
    p.text("side", (.12, .255), .050, "OKOMBI", CREAM, font="maker", width=.60)
    p.text("side", (-.36, .765), .085, "Bubbli", CREAM, font="script")
    p.badge("side", (.55, .84), .052, "ORRIN", CREAM, INK); p.badge("side", (.60, .36), .046, "VELMA", INK, MINT)
    p.badge("side", (.60, .43), .050, "TAVO", INK, SUN); p.badge("side", (-.34, .40), .050, "HALDEN", CREAM, PLUM, font="sponsor")
    p.badge("side", (1.74, .35), .050, "MIRREN", INK, SUN); p.badge("side", (-1.80, .425), .058, "NORDGRIP", INK, SUN, font="brand")
    p.badge("side", (1.75, .53), .056, "Brisa", CREAM, PLUM, font="script", fill=.85); p.badge("side", (-.56, .33), .040, "OSTERO", PLUM, CREAM, font="sponsor")
    p.text("side", (.14, .905), .036, "L. AMSEL   T. OKORO", CREAM)
    p.poly("top", [(.14, -.7), (.36, -.7), (.36, .7), (.14, .7)], INK); p.text("top", (.275, 0), .066, "OKOMBI", CREAM, angle=90, font="maker", width=.80)
    p.disc("top", (-.78, 0), .22, CREAM, INK, .014); p.text("top", (-.78, 0), .20, "40", PLUM, angle=-90, font="number")
    p.text("front", (0, .60), .060, "OKOMBI", CREAM, font="maker", width=.46); p.badge("front", (0, .300), .070, "SK 040", INK, SUN, border=INK)
    p.text("rear", (0, .735), .060, "OKOMBI", CREAM, font="maker", width=.62); p.badge("rear", (0, .425), .080, "SK 040", INK, SUN, border=INK)
    p.text("rear", (0, .625), .080, "Bubbli", MINT, font="script")
    p.badge("rear", (.46, .33), .060, "ORRIN", CREAM, INK); p.badge("rear", (-.46, .33), .060, "NORDGRIP", INK, SUN, font="brand")
    p.wheel(spokes=6, color=(236, 234, 226), font="brand")
