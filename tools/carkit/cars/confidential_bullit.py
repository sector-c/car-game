"""Confidential Bullit: an original late 60s American pony car. Long bonnet, hips over the rear wheels, a short notched roof and slatted tail lamps in a sunken panel."""

SPEC = {
    "name": "Bullit",
    "maker": "Confidential", "model_key": "pronghorn", "asset_stem": "confidential_bullit", "display_name": "Confidential Bullit",
    "length": (-2.30, 2.32), "width": 1.84, "height": 1.32,
    "axles": (1.38, -1.35), "track": 1.55, "wheel_radius": .335, "wheel_width": .26, "rim_radius": .205,
    "arch_radius": .41, "flare": .018, "flare_width": .16, "arch_lip": {"width": .05, "out": .02},
    "lines": [
        {"name": "sill", "split": 1, "points": [(-2.30, .70, .38), (-1.8, .78, .30), (-.8, .82, .23), (.8, .82, .23), (1.8, .79, .25), (2.32, .72, .30)]},
        {"name": "lower", "split": 2, "until": 2, "crease": (-.90, .92), "points": [(-2.30, .76, .54), (-1.6, .84, .50), (-.8, .855, .38), (.8, .855, .38), (1.7, .83, .46), (2.32, .76, .46)]},
        {"name": "waist", "split": 2, "until": 2, "crease": True, "round": True, "points": [(-2.30, .79, .74), (-1.35, .885, .82), (-.5, .865, .72), (.6, .865, .70), (1.38, .87, .775), (2.32, .775, .69)]},
        {"name": "shoulder", "crease": (-.2, 9), "points": [(-2.30, .745, .90), (-1.35, .82, .985), (-.6, .80, .92), (.3, .795, .885), (1.38, .795, .875), (2.32, .735, .80)]},
        {"name": "belt", "points": [(-2.30, .69, .925), (-1.35, .74, 1.02), (-.6, .735, .955), (.3, .73, .92), (1.38, .725, .905), (2.32, .69, .82)]},
    ],
    "crown": [(-2.30, .01), (-1.7, .015), (.8, .035), (1.4, .045), (2.32, .02)],
    "stations": [(-2.0, 1), (.15, 2), (1.02, 2), (2.02, 0)],
    "bumper": {"line": "lower", "out": .035},
    "nose": {"rake": [(0, -.13), (.25, -.01), (.5, .01), (.75, .04), (1, .03)], "bulge": .09, "blend": .32, "corner": .13, "tuck": .5,
             "recess": [(.52, .76, .68, .07)]},
    "rump": {"rake": [(0, -.08), (.25, .0), (.5, -.02), (.75, -.01), (1, .05)], "bulge": .03, "blend": .28, "corner": .10, "tuck": .5,
             "recess": [(.60, .86, .68, .045)]},
    "cabin": {
        "cowl": .78, "tail": -1.55,
        "pillars": [(.78, .30), (-.60, -.52), (-1.55, -.92)],
        "windows": [(-.52, .68), (-1.10, -.66)],
        "roof": [(-.92, .55, 1.25, .03), (-.4, .575, 1.285, .035), (.05, .575, 1.285, .035), (.30, .56, 1.255, .035)],
        "cowl_bulge": .12, "screen_bulge": .09, "tail_bulge": .05, "rear_bulge": .05, "tumble": .02, "banner": .85, "seat_z": -.30,
    },
}


TAIL = [[(.31, y), (.685, y), (.685, y + .062), (.31, y + .062)] for y in (.64, .717, .794)]       # three thin blades, one above another


def extras(m, lv):
    with m.part("wing", "stock"):                                                                       # ducktail: one low blade that kicks up off the boot
        m.box("body", "accent", (0, .945, -2.33), (.70, 1.035, -2.04), taper=(.99, .30), shift=(0, -.08))
    if lv < 2:
        with m.part("mirrors", "stock"):
            m.box("body", "black", (.79, .96, .42), (.95, 1.06, .51), taper=(.9, .7)); m.box("body", "black", (.72, .935, .44), (.84, .97, .50))
        n = 14 if lv == 0 else 8
        for x, r in ((.56, .088), (.37, .075)):                                                         # two round lamps each side, sunk in the grille
            z = m.surface("front", x, .645)[2]
            m.disc("lamps_head", "lens", (x, .645, z + .045), r, (0, .02, 1), n, .06)
        for q in TAIL:
            m.patch("lamps_brake", "rear", q, .010, 1)
    if lv == 0:
        with m.part("hood", "stock"):                                                                   # cowl-fed bonnet scoop with two mouths
            for k, x in enumerate((.10, .295)):
                y = m.surface("top", x, 1.10)[1]
                m.box("body", "top", (x - .09, y - .03, .98), (x + .09, y + .075, 1.50), taper=(.92, .55), shift=(0, -.10))
                m.box("body", "black", (x - .075, y - .005, 1.40), (x + .075, y + .040, 1.49), taper=(.95, .6), shift=(0, -.035))
        with m.part("lamps", "rally"):                                                                  # lamps hung below the bumper
            for x in (.15, .44):
                m.disc("lamps_head", "spot", (x, .435, 2.49), .080, (0, .03, 1), 12, .09)
        m.box("body", "metal", (0, .495, 2.30), (.70, .535, 2.47), taper=(.97, 1))                       # slim metal bumper blades, reaching back into the nose
        m.box("body", "metal", (0, .53, -2.42), (.70, .57, -2.28), taper=(.97, 1))
        with m.part("front", "rally"):
            m.box("body", "black", (0, .275, 1.98), (.68, .295, 2.34), taper=(.97, 1))
        with m.part("louvres", "rally"):                                                                # slats on the quarter window
            for k in range(3):
                m.box("body", "black", (.655, 1.045 + .05*k, -1.07 + .05*k), (.725 - .022*k, 1.06 + .05*k, -.68))
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):
            for s in (.50,):
                m.tube("body", "metal", (s, .30, -2.08), (s, .30, -2.38), .045, 8); m.disc("body", "black", (s, .30, -2.381), .036, (0, 0, -1), 8)


SPEC["extras"] = extras
# Solid gloss paint, as a late 60s car would wear.
SPEC["paint"] = "solid"
# A wide American sans for the maker, a fat slab for numbers, a condensed face for small print, a brush script for the period brands.
SPEC["fonts"] = {"text": "barlowcondensed/BarlowCondensed-ExtraBold.ttf", "number": "alfaslabone/AlfaSlabOne-Regular.ttf", "maker": "daysone/DaysOne-Regular.ttf",
                 "sponsor": "kronaone/KronaOne-Regular.ttf", "script": "yellowtail/Yellowtail-Regular.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
MUSTARD, INK, BONE, RUST, COPPER = (240, 180, 50), (22, 21, 22), (246, 240, 224), (190, 48, 26), (150, 62, 24)
SWATCHES = {"accent": INK, "accent2": RUST}


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, COPPER)
    # A desert horizon: rust and bone bands low on the flank that leap over the rear hip
    p.poly("side", [(2.5, .1), (2.5, .50), (1.0, .46), (-.3, .46), (-.95, .56), (-1.35, .80), (-1.75, .66), (-2.5, .60), (-2.5, .1)], MUSTARD)
    p.poly("side", [(2.5, .1), (2.5, .44), (1.0, .40), (-.3, .40), (-.95, .49), (-1.35, .72), (-1.75, .59), (-2.5, .53), (-2.5, .1)], BONE)
    p.poly("side", [(2.5, .1), (2.5, .385), (1.0, .345), (-.3, .345), (-.95, .43), (-1.35, .65), (-1.75, .53), (-2.5, .47), (-2.5, .1)], INK)
    # Two swept horns run back from the front wheel
    for k, c in enumerate((INK, MUSTARD)):
        y = .80 - .10*k
        p.poly("side", [(1.02 - .10*k, y), (.1 - .10*k, y + .035), (-.75 - .12*k, y + .115), (-.1 - .10*k, y + .005), (1.02 - .10*k, y - .045)], c)
    p.poly("top", [(.60, -.50), (2.5, -.42), (2.5, .42), (.60, .50)], INK)                               # matt bonnet panel
    for s in (1, -1):
        p.poly("top", [(.60, s*.50), (2.5, s*.42), (2.5, s*.455), (.60, s*.545)], BONE)
    p.poly("top", [(-2.5, -.42), (-1.45, -.42), (-1.45, .42), (-2.5, .42)], INK); p.poly("top", [(-.98, -.7), (-.84, -.7), (-.84, .7), (-.98, .7)], INK)
    p.poly("front", [(-1, .1), (1, .1), (1, .47), (-1, .47)], INK); p.poly("front", [(-.70, .515), (.70, .515), (.70, .765), (-.70, .765)], INK)
    p.grille("front", [(-.68, .525), (.68, .525), (.68, .755), (-.68, .755)], 9)
    p.poly("rear", [(-1, .1), (1, .1), (1, .53), (-1, .53)], INK); p.poly("rear", [(-.70, .595), (.70, .595), (.70, .865), (-.70, .865)], INK)
    for s in (1, -1):
        for x, r in ((.56, .06), (.37, .05)):                                                           # painted under the round lamps, for the levels that drop them
            p.lens("front", [(s*(x - r), .645 - r), (s*(x + r), .645 - r), (s*(x + r), .645 + r), (s*(x - r), .645 + r)], "head", 3)
        for q in TAIL:
            p.lens("rear", [(s*x, y) for x, y in q], "tail", 1)
        p.lens("front", [(s*.58, .40), (s*.70, .40), (s*.70, .45), (s*.58, .45)], "indicator", 2)
    p.line("side", [(.74, .28), (.70, .60), (.76, .92)]); p.line("side", [(.74, .28), (-.56, .28), (-.58, .97)])
    p.line("side", [(-1.80, .52), (-2.4, .54)], INK, .012); p.line("side", [(1.82, .47), (2.4, .47)], INK, .012)
    p.poly("side", [(-.48, .865), (-.32, .865), (-.32, .895), (-.48, .895)], INK)
    for k in range(3):                                                                                  # gills ahead of the rear wheel
        p.poly("side", [(-.72 - .055*k, .61), (-.745 - .055*k, .61), (-.725 - .055*k, .72), (-.70 - .055*k, .72)], INK)
    p.line("top", [(.90, -.66), (2.2, -.63), (2.2, .63), (.90, .66)])


def stickers(p):
    for s in ("left", "right"):
        p.disc(s, (.14, .625), .225, BONE, INK, .014)
        p.text(s, (.14, .625), .20, "28", INK, font="number")
        p.poly(s, [(-.10, .385), (.38, .385), (.38, .455), (-.10, .455)], INK); p.text(s, (.14, .42), .045, "RALLYTIME", MUSTARD, font="sponsor", width=.42)
    p.text("side", (-.16, .315), .050, "CONFIDENTIAL", BONE, font="maker", width=.56)
    p.text("side", (-1.96, .775), .060, "BULLIT", BONE, font="maker", width=.52)
    p.badge("side", (.56, .60), .070, "Brisa", BONE, RUST, font="script", fill=.85); p.badge("side", (.56, .515), .060, "ORRIN", INK, BONE)
    p.badge("side", (-.42, .58), .060, "HALDEN", BONE, RUST, font="sponsor", bold=.05); p.badge("side", (-.44, .66), .058, "TAVO", INK, BONE)
    p.badge("side", (2.03, .60), .070, "Mirren", BONE, RUST, font="script", fill=.85); p.badge("side", (2.03, .385), .075, "NORDGRIP", INK, MUSTARD, font="brand")
    p.badge("side", (-2.02, .40), .080, "NORDGRIP", INK, MUSTARD, font="brand"); p.badge("side", (2.02, .70), .052, "OSTERO", INK, BONE, font="sponsor")
    p.text("side", (.10, .885), .038, "C. WADE   N. ROURKE", BONE)
    p.poly("top", [(.10, -.7), (.30, -.7), (.30, .7), (.10, .7)], INK); p.text("top", (.225, 0), .070, "CONFIDENTIAL", MUSTARD, angle=90, font="maker")
    p.text("top", (-.28, 0), .26, "28", BONE, angle=-90, font="number"); p.text("top", (1.80, 0), .085, "BULLIT", MUSTARD, angle=90, font="maker", width=.74)
    p.text("rear", (0, .73), .060, "CONFIDENTIAL", BONE, font="maker", width=.56); p.badge("rear", (0, .44), .085, "CP 028", INK, MUSTARD, border=INK)
    p.badge("rear", (.50, .44), .070, "NORDGRIP", INK, MUSTARD, font="brand"); p.badge("rear", (-.50, .44), .070, "HALDEN", BONE, RUST, font="sponsor")
    p.badge("front", (0, .645), .062, "CONFIDENTIAL", MUSTARD, INK, font="maker")
    p.wheel(spokes=5, color=(206, 206, 204), font="brand")
