"""Oso Motor Co. Jammer XT: an original three-door rally hatch. Any likeness to a real car is generic to the class."""

SPEC = {
    "name": "Jammer XT",
    "maker": "Oso Motor Co.", "model_key": "kestrel", "asset_stem": "oso_motor_co_jammer_xt", "display_name": "Oso Motor Co. Jammer XT",
    "length": (-1.96, 2.04), "width": 1.77, "height": 1.42,
    "axles": (1.27, -1.27), "track": 1.50, "wheel_radius": .31, "wheel_width": .25, "rim_radius": .225,
    "arch_radius": .375, "flare": .012, "flare_width": .16, "arch_lip": {"width": .085, "out": .026},
    # Feature lines from the sill up. Points are (z, x, y). split adds rows above that line,
    # until drops the line at that detail level and later, crease keeps its edge crisp (True or a Z range).
    "lines": [
        {"name": "sill", "split": 2, "points": [(-1.96, .72, .30), (-1.6, .80, .24), (-.8, .835, .19), (.8, .835, .19), (1.6, .81, .19), (2.04, .74, .20)]},
        {"name": "lower", "split": 1, "until": 2, "crease": (-.86, .86), "points": [(-1.96, .77, .52), (-1.5, .82, .50), (-.8, .845, .36), (.8, .845, .36), (1.5, .815, .45), (2.04, .755, .45)]},
        {"name": "waist", "split": 2, "until": 2, "crease": True, "points": [(-1.96, .775, .70), (-1.5, .835, .70), (0, .84, .66), (1.5, .815, .63), (2.04, .75, .60)]},
        {"name": "shoulder", "split": 1, "crease": True, "points": [(-1.96, .74, .90), (-1.4, .79, .905), (0, .80, .885), (.9, .79, .865), (1.5, .765, .815), (2.04, .71, .705)]},
        {"name": "belt", "points": [(-1.96, .69, .945), (-1.4, .735, .955), (0, .745, .935), (.9, .735, .90), (1.5, .705, .845), (2.04, .65, .725)]},
    ],
    "crown": [(-1.96, .015), (.8, .035), (1.4, .045), (2.04, .02)],
    "stations": [(-1.8, 1), (0, 2), (1.05, 2), (1.80, 0)],
    "bumper": {"line": "lower", "out": .035},
    "nose": {"rake": [(0, -.05), (.25, .02), (.5, .0), (.75, -.035), (1, -.085)], "bulge": .10, "blend": .34, "corner": .15, "tuck": .5,
             "recess": [(.24, .37, .46, .06), (.52, .67, .30, .035)]},
    "rump": {"rake": [(0, -.05), (.25, .01), (.5, .0), (1, -.07)], "bulge": .05, "blend": .30, "corner": .12, "tuck": .45},
    "cabin": {
        "cowl": .84, "tail": -1.70,
        "pillars": [(.84, .14), (-.28, -.34), (-1.70, -1.36)],       # (z at the belt, z at the roof)
        "windows": [(-.22, .74), (-1.42, -.33)],
        "roof": [(-1.36, .55, 1.335, .025), (-.8, .57, 1.375, .03), (-.2, .575, 1.385, .03), (.14, .56, 1.355, .03)],
        "cowl_bulge": .12, "screen_bulge": .08, "tail_bulge": .05, "rear_bulge": .05, "tumble": .015, "banner": .84, "seat_z": -.22,
    },
}

HEAD = [(.34, .535), (.70, .525), (.67, .665), (.34, .675)]        # shaped lamps, corner by corner as (x, y)
TAIL = [(.44, .68), (.76, .68), (.74, .875), (.48, .875)]


def extras(m, lv):
    # Each rally part is an option of a slot, so a trim can leave it off or swap it (see README, "Trims and parts").
    with m.part("wing", "rally"):                                                                     # roof wing: a curved blade, end plates and stems
        m.box("body", "accent", (0, 1.445, -1.66), (.62, 1.47, -1.46), shift=(0, -.01))
        m.box("body", "accent", (0, 1.455, -1.84), (.62, 1.50, -1.655), taper=(1, .6), shift=(0, -.05))
        m.box("body", "black", (.30, 1.32, -1.56), (.325, 1.45, -1.40), shift=(0, -.07))
        if lv < 2:
            m.box("body", "accent2", (.62, 1.37, -1.88), (.64, 1.52, -1.44), taper=(1, .85), shift=(0, -.03))
    if lv < 2:
        with m.part("mirrors", "stock"):
            m.box("body", "accent2", (.79, .94, .52), (.93, 1.06, .62), taper=(.88, .75))
            m.box("body", "black", (.72, .92, .55), (.82, .955, .61))
        m.patch("lamps_head", "front", HEAD, .012, 3 if lv == 0 else 1)
        m.patch("lamps_brake", "rear", TAIL, .012, 3 if lv == 0 else 1)
    if lv == 0:
        with m.part("lamps", "rally"):                                                                # spotlight pod
            for x in (.13, .36):
                m.disc("lamps_head", "spot", (x, .82, 1.99), .095, (0, .04, 1), 12, .10)
            m.box("body", "black", (0, .715, 1.84), (.44, .745, 1.98))
        with m.part("roof", "rally"):                                                                 # roof scoop
            m.box("body", "top", (0, 1.40, .02), (.15, 1.455, -.30), taper=(.9, .5), shift=(0, -.08))
            m.box("body", "black", (.02, 1.405, .02), (.13, 1.435, .023))
        with m.part("hood", "rally"):                                                                 # bonnet louvres
            for z in (1.12, 1.24, 1.36):
                y = m.surface("top", .36, z)[1]
                m.box("body", "black", (.22, y - .01, z - .035), (.50, y + .014, z + .035), taper=(.96, .2), shift=(0, -.03))
        with m.part("front", "rally"):                                                                # splitter
            m.box("body", "black", (0, .185, 1.80), (.72, .203, 2.07), taper=(.98, 1))
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):
            m.tube("body", "metal", (.42, .25, -1.88), (.42, .25, -2.07), .045, 8, mirror=False)
            m.disc("body", "black", (.42, .25, -2.071), .037, (0, 0, -1), 8, mirror=False)
        with m.part("rear", "rally"):                                                                 # diffuser blocks
            m.box("body", "black", (.10, .22, -1.99), (.30, .34, -1.94))


SPEC["extras"] = extras
# White pearl: warm head-on, cool along the flanks, which suits a white hatch.
SPEC["paint"] = "pearl"
# A condensed grotesque for numbers and small print, a wide face for the main sponsors, a racing italic for the maker and the tyres.
SPEC["fonts"] = {"text": "barlowcondensed/BarlowCondensed-ExtraBold.ttf", "number": "barlowcondensed/BarlowCondensed-ExtraBold.ttf",
                 "sponsor": "kronaone/KronaOne-Regular.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
RED, NAVY, WHITE, INK, GOLD, SKY = (206, 38, 32), (18, 32, 84), (240, 239, 234), (24, 26, 30), (244, 178, 36), (64, 140, 205)
SWATCHES = {"accent": RED, "accent2": NAVY}


def livery(p):
    p.fill("side", WHITE); p.fill("front", WHITE); p.fill("rear", NAVY); p.fill("top", WHITE)
    # A sash that starts at the front wheel and grows toward the tail, edged with thin bands
    p.poly("side", [(-2.2, .1), (-.30, .1), (.62, .98), (.0, 1.5), (-2.2, 1.5)], NAVY)
    for a, b, c in ((-.30, .20, RED), (.24, .07, GOLD), (.0, .0, WHITE), (.35, .05, SKY)):
        if b:
            p.poly("side", [(-.30 + (a + .30), .1), (-.30 + (a + .30) + b, .1), (.62 + (a + .30) + b, .98), (.62 + (a + .30), .98)], c)
    p.poly("top", [(-2.2, -1), (-.75, -1), (-.45, 0), (-.75, 1), (-2.2, 1)], NAVY)
    p.poly("top", [(-.75, -1), (-.58, -1), (-.28, 0), (-.58, 1), (-.75, 1), (-.45, 0)], RED)
    p.poly("top", [(-.54, -1), (-.48, -1), (-.18, 0), (-.48, 1), (-.54, 1), (-.24, 0)], GOLD)
    p.poly("top", [(.80, -.9), (1.30, -.9), (2.3, -.30), (2.3, -.14), (.80, -.56)], NAVY); p.poly("top", [(.80, .9), (1.30, .9), (2.3, .30), (2.3, .14), (.80, .56)], NAVY)
    p.poly("top", [(.80, -.56), (2.3, -.14), (2.3, -.07), (.80, -.42)], RED); p.poly("top", [(.80, .56), (2.3, .14), (2.3, .07), (.80, .42)], RED)
    p.poly("front", [(-1, .1), (1, .1), (1, .235), (-1, .235)], NAVY)
    p.poly("front", [(-1, .385), (1, .385), (1, .40), (-1, .40)], RED)
    p.poly("rear", [(-1, .1), (1, .1), (1, .30), (-1, .30)], INK); p.poly("rear", [(-1, .505), (1, .505), (1, .53), (-1, .53)], RED)
    # Panel gaps
    p.line("side", [(.76, .26), (.72, .60), (.80, .90)]); p.line("side", [(.76, .26), (-.28, .26), (-.28, .95)])
    p.line("side", [(-2, .51), (-1.62, .51)], INK, .012); p.line("side", [(1.62, .45), (2.1, .45)], INK, .012)
    p.poly("side", [(-.20, .775), (-.04, .775), (-.04, .81), (-.20, .81)], INK)
    p.disc("side", (-1.05, .80), .045, NAVY, INK)
    p.line("top", [(.93, -.70), (1.5, -.67), (1.98, -.62)]); p.line("top", [(.93, .70), (1.5, .67), (1.98, .62)])
    p.line("rear", [(-.68, .60), (.68, .60)]); p.line("rear", [(-.42, .60), (-.42, .95)]); p.line("rear", [(.42, .60), (.42, .95)])
    # Face and tail
    p.lens("front", HEAD, "head", 3); p.lens("front", [(-x, y) for x, y in HEAD], "head", 3)
    p.poly("front", [(.31, .50), (-.31, .50), (-.31, .69), (.31, .69)], INK); p.grille("front", [(-.30, .51), (.30, .51), (.30, .68), (-.30, .68)], 7)
    p.grille("front", [(-.47, .235), (.47, .235), (.47, .375), (-.47, .375)], 5)
    for s in (1, -1):
        p.lens("rear", [(s*x, y) for x, y in TAIL], "tail", 4)
        p.poly("rear", [(s*.62, .685), (s*.755, .685), (s*.75, .745), (s*.62, .745)], (238, 144, 40), detail=True)
        p.badge("front", (s*.60, .32), .058, "HALDEN", WHITE, NAVY, font="sponsor", bold=.06)
        p.badge("rear", (s*.60, .41), .075, "NORDGRIP", INK, GOLD, font="brand")


def stickers(p):
    """Lettering goes on last, over the window trim."""
    for s in ("left", "right"):
        p.poly(s, [(.02, .40), (.44, .40), (.44, .84), (.02, .84)], WHITE)
        p.poly(s, [(.02, .745), (.44, .745), (.44, .84), (.02, .84)], RED); p.text(s, (.23, .792), .055, "RALLYTIME", WHITE, font="sponsor", bold=.08, width=.38)
        p.poly(s, [(.02, .40), (.44, .40), (.44, .46), (.02, .46)], GOLD); p.text(s, (.23, .43), .04, "HALDEN OILS", INK, width=.38)
        p.text(s, (.23, .60), .22, "27", INK, font="number")
    p.disc("side", (-.58, .63), .20, WHITE); p.disc("side", (-.58, .63), .183, RED); p.disc("side", (-.58, .63), .14, WHITE)
    p.text("side", (-.58, .63), .13, "J", NAVY, font="brand")
    p.text("side", (-.50, .315), .07, "JAMMER XT", WHITE, font="brand", width=.72)
    p.text("side", (-1.60, .80), .085, "XT", GOLD, font="brand")
    p.badge("side", (1.02, .775), .062, "NORTHPASS", WHITE, NAVY, font="sponsor", bold=.06); p.badge("side", (1.72, .69), .055, "HALDEN", WHITE, RED, font="sponsor", bold=.06)
    p.badge("side", (1.80, .32), .085, "NORDGRIP", INK, GOLD, font="brand"); p.badge("side", (-1.80, .38), .085, "NORDGRIP", INK, GOLD, font="brand")
    p.text("side", (.585, .60), .05, "ORRIN", NAVY); p.text("side", (.575, .53), .045, "TAVO", RED); p.text("side", (.56, .465), .045, "VELMA", NAVY)
    p.badge("side", (.48, .215), .055, "ORRIN BRAKES", WHITE, INK)
    p.text("side", (-.62, 1.10), .05, "L. MARSH", WHITE); p.text("side", (-.62, 1.03), .05, "A. OKORO", WHITE)
    p.poly("top", [(.17, -.7), (.34, -.7), (.34, .7), (.17, .7)], NAVY); p.text("top", (.262, 0), .070, "OSO MOTOR CO.", WHITE, angle=90, font="brand", width=1.18)
    p.text("top", (1.62, 0), .07, "HALDEN", RED, angle=90, font="sponsor", bold=.06, width=1.1)
    p.text("top", (-1.02, 0), .26, "27", WHITE, angle=-90, font="number")
    p.disc("front", (0, .60), .052, RED, WHITE); p.text("front", (0, .60), .05, "O", WHITE, font="brand")
    p.text("rear", (0, .82), .085, "JAMMER XT", WHITE, font="brand", width=.67); p.badge("rear", (.24, .72), .05, "HALDEN", WHITE, RED, font="sponsor", bold=.06)
    p.badge("rear", (0, .41), .10, "RT 027", INK, GOLD, border=INK, font="number")
    p.wheel(spokes=12, color=(236, 236, 232), font="brand")
