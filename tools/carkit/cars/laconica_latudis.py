"""Laconica Latudis: an original mid-engined wedge. Low nose, short cabin, long engine deck."""

SPEC = {
    "name": "Latudis",
    "maker": "Laconica", "model_key": "vantir", "asset_stem": "laconica_latudis", "display_name": "Laconica Latudis",
    "length": (-1.86, 1.98), "width": 1.84, "height": 1.16,
    "axles": (1.14, -1.14), "track": 1.56, "wheel_radius": .30, "wheel_width": .26, "rim_radius": .21,
    "arch_radius": .365, "flare": .02, "flare_width": .14, "arch_lip": {"width": .10, "out": .035},
    "lines": [
        {"name": "sill", "split": 1, "points": [(-1.86, .76, .32), (-1.5, .83, .24), (-.7, .83, .17), (.7, .83, .17), (1.5, .82, .19), (1.98, .76, .20)]},
        {"name": "lower", "split": 1, "until": 2, "crease": True, "points": [(-1.86, .80, .50), (-1.4, .85, .46), (0, .86, .33), (1.4, .84, .33), (1.98, .765, .315)]},
        {"name": "crease", "split": 2, "until": 2, "crease": True, "points": [(-1.86, .82, .62), (-1.4, .855, .60), (0, .835, .54), (1.4, .815, .47), (1.98, .75, .385)]},
        {"name": "shoulder", "crease": True, "points": [(-1.86, .80, .81), (-1.1, .83, .85), (-.3, .795, .785), (.5, .77, .73), (1.14, .785, .715), (1.6, .755, .58), (1.98, .72, .445)]},
        {"name": "belt", "crease": (.74, 9), "points": [(-1.86, .74, .84), (-1.1, .72, .88), (-.3, .69, .82), (.5, .68, .77), (1.14, .70, .745), (1.6, .68, .60), (1.98, .67, .46)]},
    ],
    "crown": [(-1.86, .01), (-1.0, .04), (.6, .02), (1.2, -.03), (1.98, .01)],     # negative dips the bonnet between the arches
    "stations": [(-1.2, 1), (.95, 1), (1.62, 1), (-.95, 2)],
    "bumper": {"line": "lower", "out": .03},
    "nose": {"rake": [(0, -.05), (.25, .02), (.5, .01), (1, -.03)], "bulge": .08, "blend": .3, "corner": .10, "tuck": .45, "recess": [(.21, .30, .55, .05)]},
    "rump": {"rake": [(0, -.10), (.5, .0), (1, -.02)], "bulge": .03, "blend": .3, "corner": .08, "tuck": .45, "recess": [(.52, .80, .62, .06)]},
    "cabin": {
        "cowl": .74, "tail": -.78,
        "pillars": [(.74, -.04), (-.42, -.40), (-.78, -.62)],
        "windows": [(-.40, .60)],
        "roof": [(-.62, .50, 1.085, .025), (-.3, .53, 1.12, .025), (-.04, .52, 1.095, .03)],
        "cowl_bulge": .18, "screen_bulge": .10, "tail_bulge": .02, "rear_bulge": .02, "tumble": .012, "banner": .86, "seat_z": -.25,
    },
}


def extras(m, lv):
    with m.part("wing", "rally"):                                        # wing across the deck, two boxes for a cambered blade
        m.box("body", "accent", (0, .985, -1.74), (.80, 1.01, -1.55), shift=(0, -.01))
        m.box("body", "accent", (0, .995, -1.94), (.80, 1.045, -1.735), taper=(1, .55), shift=(0, -.05))
        m.box("body", "accent2", (.79, .80, -1.96), (.815, 1.06, -1.50), taper=(1, .8), shift=(0, -.04))
    if lv < 2:
        with m.part("mirrors", "stock"):
            m.box("body", "black", (.72, .84, .36), (.90, .935, .45), taper=(.9, .65)); m.box("body", "black", (.61, .845, .385), (.75, .872, .425))
        n = 12 if lv == 0 else 6
        for x in (.36, .52):
            m.disc("lamps_brake", "tail", (x, .665, -1.88), .068, (0, 0, -1), n, .08)
        for x in (.44, .62):                                             # lamps grouped in two raised pods, not a full row
            m.disc("lamps_head", "spot", (x, .60, 1.80), .085, (0, .05, 1), n, .10)
        m.box("body", "accent2", (.33, .47, 1.40), (.73, .69, 1.735), taper=(.94, .8), shift=(0, -.04))
    if lv == 0:
        for k in range(5):                                               # engine cover slats
            z = -.92 - .11*k
            y = m.surface("top", .3, z)[1]
            m.box("body", "black", (0, y + .004, z - .045), (.46, y + .03, z + .03), shift=(0, -.03))
        with m.part("front", "rally"):
            m.box("body", "black", (0, .183, 1.72), (.72, .20, 2.03), taper=(.98, 1))
        with m.part("roof", "rally"):
            m.box("body", "black", (.14, 1.13, -.52), (.17, 1.20, -.36), taper=(1, .5)); m.box("body", "accent", (0, 1.19, -.56), (.20, 1.225, -.30), taper=(.92, .6), shift=(0, -.05))
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):
            for x in (.12, .26):
                m.tube("body", "metal", (x, .36, -1.72), (x, .36, -1.98), .042, 8)
                m.disc("body", "black", (x, .36, -1.981), .034, (0, 0, -1), 8)


SPEC["extras"] = extras
# Metallic: the colored glow around the sun and the darker flanks show the wedge's planes.
SPEC["paint"] = "metallic"
# A squared condensed face for numbers and small print, a wide face for the main sponsors, a period script for the smaller brands.
SPEC["fonts"] = {"text": "squadaone/SquadaOne-Regular.ttf", "number": "squadaone/SquadaOne-Regular.ttf",
                 "sponsor": "syncopate/Syncopate-Bold.ttf", "script": "yellowtail/Yellowtail-Regular.ttf"}
TEAL, CREAM, ORANGE, INK, PLUM = (14, 92, 96), (243, 234, 210), (238, 104, 28), (24, 26, 30), (74, 26, 62)
SWATCHES = {"accent": ORANGE, "accent2": PLUM}


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, CREAM)
    # Sunrise bands: broad at the tail, thinning into the front wheel
    for k, c in enumerate((PLUM, TEAL, ORANGE)):
        hi, lo = .86 - .13*k, .73 - .13*k
        p.poly("side", [(-2.1, hi + .12), (-.9, hi + .12), (.9, .50 - .055*k), (2.2, .42 - .05*k), (2.2, .37 - .05*k), (.9, .445 - .055*k), (-.9, lo + .12), (-2.1, lo + .12)], c)
    p.poly("side", [(-2, .84), (-.66, .84), (-.44, 1.3), (-2, 1.3)], PLUM)
    p.poly("top", [(-2.1, -1), (-.55, -1), (-.55, 1), (-2.1, 1)], PLUM)
    for x0, c in ((-.98, PLUM), (-.80, TEAL), (-.62, ORANGE)):           # the bands cross the bonnet at an angle
        p.poly("top", [(2.2, x0 + .20), (.60, x0 + .78), (.60, x0 + .96), (2.2, x0 + .32)], c)
    p.poly("front", [(-1, .1), (1, .1), (1, .20), (-1, .20)], INK)
    p.grille("front", [(-.60, .20), (.60, .20), (.60, .305), (-.60, .305)], 4)
    p.poly("rear", [(-1, .1), (1, .1), (1, .50), (-1, .50)], PLUM); p.poly("rear", [(-1, .485), (1, .485), (1, .505), (-1, .505)], ORANGE)
    p.line("side", [(.70, .20), (.66, .50), (.66, .76)]); p.line("side", [(.70, .20), (-.42, .20), (-.42, .80)])
    p.poly("side", [(-.92, .60), (-.52, .56), (-.52, .75), (-.80, .80)], INK)
    for k in range(4):
        p.line("side", [(-.86 + .02*k, .635 + .04*k), (-.53, .61 + .04*k)], (70, 72, 78), .01)
    p.line("top", [(.90, -.66), (1.86, -.62), (1.86, .62), (.90, .66)])
    p.grille("rear", [(-.66, .52), (.66, .52), (.66, .81), (-.66, .81)], 8)
    for s in (1, -1):
        p.lens("front", [(s*.50, .33), (s*.72, .33), (s*.71, .385), (s*.50, .39)], "indicator", 2)


def stickers(p):
    for s in ("left", "right"):
        p.poly(s, [(-.10, .33), (.30, .33), (.30, .74), (-.10, .74)], (250, 250, 248))
        p.poly(s, [(-.10, .65), (.30, .65), (.30, .74), (-.10, .74)], TEAL); p.text(s, (.10, .695), .052, "RALLYTIME", CREAM, font="sponsor", width=.36)
        p.poly(s, [(-.10, .33), (.30, .33), (.30, .385), (-.10, .385)], ORANGE); p.text(s, (.10, .358), .033, "OSTERO LAMPS", INK, font="sponsor", width=.36)
        p.text(s, (.10, .515), .20, "8", INK, font="number")
    p.text("side", (-1.50, .80), .07, "LATUDIS", CREAM, slant=.2, font="sponsor")
    p.text("side", (.0, .25), .065, "LACONICA SPORT", TEAL, slant=.2, font="sponsor", width=.80)
    p.badge("side", (1.02, .672), .058, "OSTERO", CREAM, TEAL, font="sponsor"); p.badge("side", (.50, .60), 0.068, "Caldo", INK, ORANGE, font="script", fill=.85)
    p.badge("side", (.50, .685), 0.061, "Mirren", CREAM, PLUM, font="script", fill=.85); p.badge("side", (1.72, .27), .07, "NORDGRIP", INK, (244, 190, 50))
    p.badge("side", (-1.68, .42), .075, "NORDGRIP", INK, (244, 190, 50)); p.badge("side", (-.62, .28), 0.074, "Brisa", CREAM, PLUM, font="script", fill=.85)
    p.badge("front", (0, .39), .075, "LACONICA", CREAM, PLUM, "pill", font="sponsor")

    p.text("top", (-.15, 0), .17, "8", PLUM, angle=-90, font="number"); p.text("top", (1.72, .0), .085, "OSTERO", INK, angle=90, slant=.2, font="sponsor", width=.6)
    p.poly("top", [(-.03, -.7), (.10, -.7), (.10, .7), (-.03, .7)], TEAL); p.text("top", (.04, 0), .07, "LACONICA SPORT", CREAM, angle=90, slant=.2, font="sponsor", width=1.18)
    p.badge("rear", (0, .43), .09, "VS 408", INK, (244, 190, 50), border=INK, font="number"); p.badge("rear", (.58, .41), 0.081, "Brisa", CREAM, TEAL, font="script", fill=.85); p.badge("rear", (-.58, .41), 0.081, "Mirren", INK, ORANGE, font="script", fill=.85)
    p.wheel(spokes=5, color=(216, 172, 74))
