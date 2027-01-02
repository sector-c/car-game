"""Motogi Shellac: an original early 70s Japanese hardtop coupe. A short rounded nose with four lamps in one dark oval, a waist that kicks up over the rear wheel, and bolt-on arches."""
import math

SPEC = {
    "name": "Shellac",
    "maker": "Motogi", "model_key": "hibari", "asset_stem": "motogi_shellac", "display_name": "Motogi Shellac",
    "length": (-2.08, 1.96), "width": 1.72, "height": 1.31,
    "axles": (1.215, -1.215), "track": 1.47, "wheel_radius": .30, "wheel_width": .24, "rim_radius": .19,
    "arch_radius": .365, "flare": .040, "flare_width": .13, "arch_lip": {"width": .065, "out": .028},
    "lines": [
        {"name": "sill", "split": 1, "points": [(-2.08, .62, .38), (-1.66, .72, .28), (-.7, .755, .22), (.7, .755, .22), (1.55, .72, .24), (1.96, .60, .32)]},
        {"name": "lower", "split": 2, "until": 2, "crease": (-.83, .83), "points": [(-2.08, .69, .52), (-1.6, .775, .47), (-.7, .79, .36), (.7, .79, .36), (1.5, .77, .44), (1.96, .66, .47)]},
        {"name": "waist", "split": 2, "until": 2, "crease": True, "round": True, "points": [(-2.08, .72, .73), (-1.3, .81, .775), (-.55, .785, .655), (.5, .795, .665), (1.3, .80, .715), (1.96, .68, .665)]},
        {"name": "shoulder", "crease": True, "points": [(-2.08, .68, .865), (-1.66, .735, .925), (-1.2, .755, .935), (-.65, .735, .875), (.3, .74, .845), (1.2, .735, .835), (1.62, .70, .80), (1.96, .62, .755)]},
        {"name": "belt", "points": [(-2.08, .62, .89), (-1.66, .665, .955), (-1.2, .675, .97), (-.65, .675, .91), (.3, .68, .88), (1.2, .67, .87), (1.62, .635, .83), (1.96, .56, .775)]},
    ],
    "crown": [(-2.08, .005), (-1.6, .01), (.5, .03), (1.2, .035), (1.96, .025)],
    "stations": [(-1.86, 1), (0, 2), (.9, 2), (1.69, 0)],
    "bumper": {"line": "lower", "out": .022},
    "nose": {"rake": [(0, -.10), (.25, -.03), (.5, -.005), (.75, .015), (1, -.02)], "bulge": .08, "blend": .36, "corner": .20, "tuck": .55,
             "recess": [(.50, .715, .62, .055)]},
    "rump": {"rake": [(0, -.10), (.25, .0), (.5, .01), (.75, .0), (1, .03)], "bulge": .05, "blend": .30, "corner": .13, "tuck": .5,
             "recess": [(.58, .80, .61, .035)]},
    "cabin": {
        "cowl": .50, "tail": -1.50,
        "pillars": [(.50, .05), (-.60, -.56), (-1.50, -.98)],
        "windows": [(-.575, .41), (-1.12, -.615)],                                   # a hardtop: only a thin post between the side windows
        "roof": [(-.98, .50, 1.235, .03), (-.5, .535, 1.275, .035), (-.15, .535, 1.275, .035), (.05, .52, 1.245, .035)],
        "cowl_bulge": .13, "screen_bulge": .10, "tail_bulge": .05, "rear_bulge": .05, "tumble": .02, "banner": .85, "seat_z": -.36,
    },
}

LAMPS = ((.50, .078), (.325, .078))
TAIL = [[(x, .605), (x + w, .605), (x + w + .05, .775), (x + .05, .775)] for x, w in ((.235, .055), (.325, .075), (.435, .095))]     # three feathers that lean out and widen

OUTER = [(.450, .656), (.545, .656), (.580, .775), (.485, .775)]        # the brake lamp stops above the indicator, which is painted on the body


def extras(m, lv):
    with m.part("wing", "stock"):                                                                       # a low ducktail that follows the deck
        m.box("body", "accent", (-.63, .895, -2.115), (.63, .985, -1.96), taper=(.97, .28), shift=(0, -.08), mirror=False)
    if lv < 2:
        with m.part("mirrors", "stock"):                                                                # wing mirrors
            m.box("body", "metal", (.685, .925, .985), (.805, 1.005, 1.055), taper=(.9, .65)); m.tube("body", "metal", (.66, .82, 1.07), (.735, .94, 1.03), .012, 4)
        for x, r in LAMPS:
            m.disc("lamps_head", "lens", (x, .60, m.surface("front", x, .60)[2] + .035), r, (0, .02, 1), 14 if lv == 0 else 8, .05)
        for q in TAIL[:2] + [OUTER]:
            m.patch("lamps_brake", "rear", q, .010, 1)
    if lv == 0:
        with m.part("lamps", "rally"):                                                                  # a pair of big rally lamps either side of the plate
            for x in (.33,):
                m.disc("lamps_head", "spot", (x, .435, 2.055 - .12*x), .100, (0, .03, 1), 12, .09)
        for s, d in (("front", 1), ("rear", -1)):                                                       # slim metal quarter bumpers
            y = .50 if d == 1 else .545
            pts = [m.surface(s, x, y) for x in (.40, .52, .62)]
            for a, b in zip(pts, pts[1:]):
                f = lambda p, h, o: (p[0], y + h, p[2] + o*d)
                m.face("body", "metal", [f(a, -.018, .035), f(b, -.018, .035), f(b, .018, .035), f(a, .018, .035)], (0, 0, d))
                m.face("body", "metal", [f(a, .018, -.01), f(a, .018, .035), f(b, .018, .035), f(b, .018, -.01)], (0, 1, 0))
        with m.part("hood", "rally"):                                                                   # a pair of stepped bonnet vents
            for k in range(3):
                z = 1.02 - .085*k
                y = m.surface("top", .36, z)[1]
                m.box("body", "black", (.25, y - .004, z - .03), (.47, y + .016, z + .025), shift=(0, .02))
        with m.part("roof", "rally"):                                                                   # roof vent
            y = m.surface("top", 0, -.16)[1]
            m.box("body", "accent2", (-.15, y - .015, -.44), (.15, y + .05, -.14), taper=(.85, .5), shift=(0, -.06), mirror=False)
            m.box("body", "black", (-.13, y - .005, -.145), (.13, y + .035, -.135), taper=(.95, 1), mirror=False)
        with m.part("front", "rally"):
            m.box("body", "black", (-.56, .245, 1.60), (.56, .262, 1.90), taper=(.96, 1), mirror=False)
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):                                                                # twin pipes on one side
            for x in (.36, .45):
                m.tube("body", "metal", (x, .365, -1.95), (x, .365, -2.14), .032, 8, mirror=False); m.disc("body", "black", (x, .365, -2.141), .025, (0, 0, -1), 8, mirror=False)


SPEC["extras"] = extras
# Solid gloss paint, as an early 70s coupe would wear.
SPEC["paint"] = "solid"
# A wide sans for the maker, a round heavy face for numbers, a condensed one for small print, a script for the car's own name.
SPEC["fonts"] = {"text": "barlowcondensed/BarlowCondensed-ExtraBold.ttf", "number": "rubik/Rubik-Bold.ttf", "maker": "archivo/ArchivoExpanded-SemiBold.ttf",
                 "sponsor": "syncopate/Syncopate-Bold.ttf", "script": "damion/Damion-Regular.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
YOLK, CREAM, SKY, NIGHT, RED, INK = (248, 196, 28), (248, 243, 226), (96, 178, 220), (26, 42, 78), (212, 50, 36), (22, 22, 24)
SWATCHES = {"accent": INK, "accent2": INK}


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, YOLK)
    # A lark climbing out of the front wheel: three ribbons run back, then lift over the hip
    for k, c in enumerate((CREAM, SKY, NIGHT)):
        o = .072*k
        p.poly("side", [(.95, .50 - o), (.10, .545 - o), (-.62, .60 - o), (-1.18, .80 - o), (-1.60, .96 - o), (-2.4, 1.10 - o), (-2.4, 1.03 - o), (-1.60, .89 - o), (-1.18, .728 - o), (-.62, .528 - o), (.10, .473 - o), (.95, .428 - o)], c)
    p.poly("side", [(.95, .284), (.10, .329), (-.62, .384), (-1.18, .584), (-1.60, .746), (-2.4, .886), (-2.4, .1), (.95, .1)], INK)
    p.poly("side", [(2.4, .1), (.9, .1), (.9, .30), (2.4, .36)], INK)
    for z in (1.215, -1.215):                                                                           # black bolt-on arches with their rivets
        p.disc("side", (z, .30), .445, INK)
        for k in range(9):
            a = math.radians(6 + 21*k)
            p.disc("side", (z + .415*math.cos(a), .30 + .415*math.sin(a)), .008, (150, 152, 156))
    p.poly("top", [(.44, -.52), (1.38, -.46), (1.62, -.20), (1.62, .20), (1.38, .46), (.44, .52)], INK)  # anti-glare bonnet
    for s in (1, -1):
        for k, c in enumerate((NIGHT, SKY, CREAM)):
            p.poly("top", [(-2.5, s*(.02 + .10*k)), (-1.45, s*(.02 + .10*k)), (-1.45, s*(.12 + .10*k)), (-2.5, s*(.12 + .10*k))], c)
            p.poly("top", [(-1.05, s*(.02 + .10*k)), (.15, s*(.02 + .10*k)), (.15, s*(.12 + .10*k)), (-1.05, s*(.12 + .10*k))], c)
        p.poly("top", [(-2.5, 0), (-1.45, 0), (-1.45, s*.03), (-2.5, s*.03)], NIGHT); p.poly("top", [(-1.05, 0), (.15, 0), (.15, s*.03), (-1.05, s*.03)], NIGHT)
    p.poly("front", [(-1, .1), (1, .1), (1, .36), (-1, .36)], INK); p.poly("front", [(-.64, .49), (.64, .49), (.64, .71), (-.64, .71)], INK)
    p.grille("front", [(-.61, .50), (.61, .50), (.61, .70), (-.61, .70)], 7)
    p.poly("rear", [(-1, .1), (1, .1), (1, .49), (-1, .49)], INK); p.poly("rear", [(-.63, .57), (.63, .57), (.63, .81), (-.63, .81)], INK)
    for s in (1, -1):
        for x, r in LAMPS:                                                                              # under the round lamps, for the levels that drop them
            r *= .72
            p.lens("front", [(s*(x - r), .60 - r), (s*(x + r), .60 - r), (s*(x + r), .60 + r), (s*(x - r), .60 + r)], "head", 3)
        for q in TAIL:
            p.lens("rear", [(s*x, y) for x, y in q], "tail", 1)
        p.lens("rear", [(s*.435, .605), (s*.53, .605), (s*.543, .65), (s*.448, .65)], "indicator", 1)
        p.lens("front", [(s*.50, .385), (s*.62, .385), (s*.62, .43), (s*.50, .43)], "indicator", 2)
    p.line("side", [(.56, .26), (.54, .60), (.50, .88)]); p.line("side", [(.56, .26), (-.60, .26), (-.60, .91)])
    p.line("side", [(-1.68, .50), (-2.3, .525)], INK, .010); p.line("side", [(1.62, .445), (2.3, .47)], INK, .010)
    p.poly("side", [(-.53, .80), (-.38, .80), (-.38, .828), (-.53, .828)], INK)
    p.line("top", [(.62, -.60), (1.74, -.52), (1.74, .52), (.62, .60)]); p.line("top", [(-1.55, -.58), (-1.98, -.56), (-1.98, .56), (-1.55, .58)])


def stickers(p):
    for s in ("left", "right"):
        p.disc(s, (.0, .60), .205, CREAM, INK, .014)
        p.text(s, (.0, .60), .19, "72", INK, font="number")
        p.poly(s, [(-.24, .325), (.24, .325), (.24, .395), (-.24, .395)], CREAM); p.text(s, (.0, .36), .040, "RALLYTIME", RED, font="sponsor", width=.42)
    p.text("side", (-.03, .278), .040, "MOTOGI", CREAM, font="maker", width=.5)
    p.text("side", (-1.87, .70), .095, "Shellac", CREAM, font="script")
    p.badge("side", (.37, .745), .050, "ORRIN", CREAM, INK); p.badge("side", (-.40, .715), .050, "VELMA", CREAM, NIGHT)
    p.badge("side", (.37, .665), .050, "NORDGRIP", INK, CREAM, font="brand")
    p.badge("side", (1.74, .405), .050, "TAVO", INK, CREAM); p.badge("side", (-1.89, .42), .058, "NORDGRIP", INK, CREAM, font="brand")
    p.badge("side", (1.74, .665), .044, "HALDEN", CREAM, RED, font="sponsor"); p.badge("side", (1.76, .565), .060, "Brisa", RED, CREAM, font="script", fill=.85)
    p.badge("side", (-1.87, .525), .052, "OSTERO", CREAM, NIGHT, font="sponsor")
    p.badge("side", (.70, .715), .052, "Caldo", CREAM, RED, font="script", fill=.85); p.text("side", (-.05, .845), .034, "H. SORA   E. LINDQVIST", INK)
    p.poly("top", [(-.10, -.7), (.09, -.7), (.09, .7), (-.10, .7)], INK); p.text("top", (.005, 0), .070, "MOTOGI", CREAM, angle=90, font="maker")
    p.disc("top", (-.68, 0), .20, CREAM, INK, .014); p.text("top", (-.68, 0), .19, "72", INK, angle=-90, font="number")
    p.text("top", (1.32, 0), .13, "Shellac", YOLK, angle=90, font="script")
    p.badge("front", (0, .60), .062, "MOTOGI", CREAM, RED, font="maker"); p.badge("front", (0, .415), .075, "MT 072", INK, YOLK, border=INK)
    p.text("rear", (0, .69), .050, "MOTOGI", CREAM, font="maker", width=.40); p.badge("rear", (0, .43), .080, "MT 072", INK, YOLK, border=INK)
    p.badge("rear", (.46, .40), .060, "ORRIN", CREAM, INK); p.badge("rear", (-.46, .40), .060, "NORDGRIP", INK, CREAM, font="brand")
    p.wheel(spokes=8, color=(226, 226, 220), font="brand")
