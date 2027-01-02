"""Hontou VXT: an original 90s mid-engined coupe. A dark canopy set well forward, a long flat tail and a wing that grows out of the flanks."""

SPEC = {
    "name": "VXT",
    "maker": "Hontou", "model_key": "suzaku", "asset_stem": "hontou_vxt", "display_name": "Hontou VXT",
    "length": (-2.16, 2.10), "width": 1.84, "height": 1.19,
    "axles": (1.25, -1.28), "track": 1.56, "wheel_radius": .315, "wheel_width": .25, "rim_radius": .23,
    "arch_radius": .38, "flare": .022, "flare_width": .17, "arch_lip": {"width": .05, "out": .020},
    "lines": [
        {"name": "sill", "split": 1, "points": [(-2.16, .74, .33), (-1.7, .82, .25), (-.7, .84, .18), (.7, .84, .18), (1.7, .81, .19), (2.10, .68, .21)]},
        {"name": "lower", "split": 1, "until": 2, "crease": (-.88, .86), "points": [(-2.16, .79, .52), (-1.6, .85, .48), (-.7, .86, .33), (.7, .855, .33), (1.6, .82, .38), (2.10, .70, .36)]},
        {"name": "waist", "split": 2, "until": 2, "crease": True, "round": True, "points": [(-2.16, .80, .72), (-1.3, .86, .71), (-.3, .845, .65), (.8, .84, .62), (1.5, .80, .57), (2.10, .68, .47)]},
        {"name": "shoulder", "crease": True, "points": [(-2.16, .75, .88), (-1.3, .80, .88), (-.3, .775, .825), (.6, .775, .785), (1.25, .775, .76), (1.7, .73, .665), (2.10, .62, .535)]},
        {"name": "belt", "points": [(-2.16, .69, .905), (-1.3, .72, .915), (-.3, .705, .865), (.6, .705, .82), (1.25, .69, .795), (1.7, .65, .69), (2.10, .56, .555)]},
    ],
    "crown": [(-2.16, .01), (-1.2, .03), (.8, .03), (1.3, .0), (2.10, .02)],
    "stations": [(-1.9, 1), (.55, 1), (1.78, 0)],
    "bumper": {"line": "lower", "out": .025},
    "nose": {"rake": [(0, -.05), (.25, .02), (.5, .02), (.75, -.03), (1, -.10)], "bulge": .17, "blend": .45, "corner": .24, "tuck": .62, "recess": [(.22, .33, .50, .05)]},
    "rump": {"rake": [(0, -.12), (.25, -.02), (.5, .0), (1, -.04)], "bulge": .05, "blend": .3, "corner": .14, "tuck": .5, "recess": [(.60, .76, .66, .035)]},
    "cabin": {
        "cowl": .86, "tail": -1.46,
        "pillars": [(.86, .10), (-.42, -.34), (-1.46, -.66)],
        "windows": [(-.36, .70), (-1.06, -.50)],
        "roof": [(-.66, .50, 1.115, .025), (-.3, .53, 1.145, .03), (.10, .51, 1.12, .035)],
        "cowl_bulge": .20, "screen_bulge": .13, "tail_bulge": .05, "rear_bulge": .05, "tumble": .02, "banner": .87, "seat_z": -.18,
    },
}

HEAD = [(.30, .45), (.60, .455), (.58, .525), (.34, .515)]
TAIL = [(.04, .625), (.70, .625), (.72, .735), (.04, .735)]


def extras(m, lv):
    with m.part("wing", "rally"):                                                                                # uprights that continue the rear wings, joined by a blade with a raised lip
        m.box("body", "accent", (.64, .86, -2.17), (.70, 1.045, -1.74), taper=(.8, .62), shift=(-.01, -.06))
        m.box("body", "accent", (0, 1.03, -2.17), (.70, 1.06, -1.92), taper=(.98, .9), shift=(0, -.01))
        m.box("body", "black", (0, 1.05, -2.21), (.68, 1.085, -2.12), taper=(1, .5), shift=(0, -.03))
    if lv < 2:
        with m.part("mirrors", "stock"):
            m.box("body", "accent2", (.78, .90, .50), (.95, .99, .60), taper=(.85, .65)); m.box("body", "black", (.64, .875, .52), (.82, .915, .58))
        m.patch("lamps_head", "front", HEAD, .012, 3 if lv == 0 else 1)
        m.patch("lamps_brake", "rear", TAIL, .012, 3 if lv == 0 else 1)
    if lv == 0:
        with m.part("lamps", "rally"):
            for x in (.11, .30):
                y = .66
                m.disc("lamps_head", "spot", (x, y, 2.08 - .10*x), .075, (0, .04, 1), 12, .09)
            m.box("body", "black", (0, .575, 1.98), (.34, .60, 2.07))
        with m.part("roof", "rally"):                                                                            # roof scoop
            m.box("body", "accent2", (0, 1.155, -.10), (.15, 1.215, -.50), taper=(.85, .45), shift=(0, -.10))
            m.box("body", "black", (.015, 1.16, -.10), (.13, 1.195, -.097))
        for k in range(4):                                                                                       # engine lid louvres
            z = -1.58 - .085*k
            y = m.surface("top", .2, z)[1]
            m.box("body", "black", (0, y + .002, z - .035), (.36, y + .022, z + .02), shift=(0, -.02))
        with m.part("hood", "stock"):                                                                            # bonnet exits
            for x0 in (.18,):
                y = m.surface("top", .30, 1.42)[1]
                m.box("body", "black", (x0, y - .012, 1.37), (x0 + .26, y + .010, 1.45), taper=(.95, .3), shift=(0, -.03))
        with m.part("front", "rally"):
            m.box("body", "black", (0, .19, 1.78), (.66, .207, 2.20), taper=(.96, 1))
        m.box("body", "right", (.80, .45, -.80), (.90, .74, -.66), taper=(.8, .7), shift=(-.01, -.03))              # flank intake cheeks
        m.box("body", "black", (.81, .48, -.665), (.885, .70, -.655), taper=(.85, 1))
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):
            m.tube("body", "metal", (.36, .33, -1.95), (.36, .33, -2.21), .048, 8); m.disc("body", "black", (.36, .33, -2.211), .039, (0, 0, -1), 8)
        with m.part("rear", "rally"):
            for x in (.10, .22):
                m.box("body", "black", (x, .24, -2.16), (x + .02, .36, -2.02))


SPEC["extras"] = extras
# Few aftermarket parts were ever made for this class of car: it takes a sport exhaust and a roll cage, and nothing else bolts on.
SPEC["generic"] = {"exhaust": ["sport"], "cage": ["full"]}
# A pearl finish for the late, rounded coupe.
SPEC["paint"] = "pearl"
# A wide slab for the maker, a racing italic for numbers, a squared face for small print and a wide one for the main sponsor.
SPEC["fonts"] = {"text": "squadaone/SquadaOne-Regular.ttf", "number": "racingsansone/RacingSansOne-Regular.ttf", "maker": "heptaslab/HeptaSlab-ExtraBold.ttf",
                 "sponsor": "kronaone/KronaOne-Regular.ttf", "script": "yellowtail/Yellowtail-Regular.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
VERMILION, WHITE, GOLD, INK, WINE = (222, 58, 28), (246, 244, 238), (240, 180, 54), (20, 20, 24), (112, 16, 30)
SWATCHES = {"accent": VERMILION, "accent2": INK}


def livery(p):
    for s in ("side", "front", "top"):
        p.fill(s, WHITE)
    p.fill("rear", VERMILION)
    # A spread wing: five feathers sweep back from the front wheel, each longer than the one above
    p.poly("side", [(-2.3, .1), (-.9, .1), (.45, .46), (1.0, .80), (.5, 1.0), (-2.3, 1.0)], VERMILION)
    for k, c in enumerate((GOLD, WINE, WHITE, WINE, GOLD)):
        y, t = .76 - .105*k, .034
        p.poly("side", [(.62 - .17*k, y + .015), (-.5 - .05*k, y + .02), (-1.45 - .16*k, y + .135), (-1.35 - .16*k, y + .135 - .015), (-.5 - .05*k, y + .02 - t), (.62 - .17*k, y - .005)], c)
    p.poly("side", [(-2.3, .1), (2.3, .1), (2.3, .215), (-2.3, .245)], INK)
    p.poly("side", [(-1.5, .90), (.84, .845), (.3, 1.3), (-1.5, 1.3)], INK)                 # black canopy
    p.poly("top", [(-2.3, -1), (-1.2, -1), (-1.2, 1), (-2.3, 1)], VERMILION); p.poly("top", [(-1.45, -.62), (.9, -.62), (.9, .62), (-1.45, .62)], INK); p.poly("top", [(.16, -.9), (.84, -.9), (.84, .9), (.16, .9)], INK)
    for s in (1, -1):                                                                      # feathers on the bonnet meet at the nose
        for k, c in enumerate((VERMILION, GOLD, VERMILION)):
            p.poly("top", [(2.3, s*(.02 + .05*k)), (.80, s*(.20 + .21*k)), (.80, s*(.36 + .21*k)), (2.3, s*(.06 + .05*k))], c)
    p.poly("front", [(-1, .1), (1, .1), (1, .215), (-1, .215)], INK); p.grille("front", [(-.56, .215), (.56, .215), (.56, .345), (-.56, .345)], 5)
    p.poly("front", [(-.66, .435), (.66, .435), (.62, .535), (-.62, .535)], INK)            # lamps sit in one dark band
    p.poly("rear", [(-1, .1), (1, .1), (1, .44), (-1, .44)], INK); p.poly("rear", [(-.76, .59), (.76, .59), (.78, .77), (-.78, .77)], INK)
    for s in (1, -1):
        p.lens("front", [(s*x, y) for x, y in HEAD], "head", 4); p.lens("rear", [(s*x, y) for x, y in TAIL], "tail", 6)
        p.lens("rear", [(s*.58, .63), (s*.70, .63), (s*.715, .73), (s*.58, .73)], "indicator", 2)
    p.line("side", [(.74, .25), (.68, .55), (.78, .82)]); p.line("side", [(.74, .25), (-.46, .25), (-.46, .86)])
    p.line("side", [(-1.66, .50), (-2.3, .53)], INK, .010); p.line("side", [(1.64, .385), (2.3, .36)], INK, .010)
    p.poly("side", [(-.38, .745), (-.24, .745), (-.24, .775), (-.38, .775)], INK)
    p.line("top", [(.98, -.64), (1.95, -.44), (1.95, .44), (.98, .64)])
    p.line("rear", [(-.70, .80), (.70, .80)])


def stickers(p):
    for s in ("left", "right"):
        p.poly(s, [(.02, .36), (.44, .36), (.44, .77), (.02, .77)], WHITE)
        p.poly(s, [(.02, .69), (.44, .69), (.44, .77), (.02, .77)], INK); p.text(s, (.23, .73), .05, "RALLYTIME", GOLD, font="sponsor", width=.37)
        p.poly(s, [(.02, .36), (.44, .36), (.44, .41), (.02, .41)], GOLD); p.text(s, (.23, .385), .035, "MIRREN FUELS", INK, width=.37)
        p.text(s, (.23, .55), .21, "19", VERMILION, font="number")
    p.text("side", (-.50, .305), .070, "HONTOU", WHITE, font="maker", width=.52)
    p.text("side", (-1.86, .84), .060, "VXT", WHITE, font="maker", width=.44)
    p.badge("side", (.58, .665), .058, "Caldo", WHITE, VERMILION, font="script", fill=.85)
    p.badge("side", (.58, .585), .052, "ORRIN", WHITE, INK); p.badge("side", (.56, .505), .052, "VELMA", INK, GOLD)
    p.badge("side", (1.80, .30), .062, "NORDGRIP", INK, GOLD, font="brand"); p.badge("side", (-1.90, .41), .070, "NORDGRIP", INK, GOLD, font="brand")
    p.badge("side", (1.78, .50), .050, "HALDEN", WHITE, VERMILION, font="sponsor"); p.badge("side", (-1.92, .62), .060, "Brisa", INK, WHITE, font="script", fill=.85)
    p.text("side", (-.44, .965), .034, "R. ASANTE", WHITE); p.text("side", (-.44, .92), .034, "J. LUND", WHITE)
    p.poly("top", [(-.04, -.7), (.12, -.7), (.12, .7), (-.04, .7)], VERMILION); p.text("top", (.055, 0), .068, "HONTOU", WHITE, angle=90, font="maker")
    p.text("top", (-.34, .32), .17, "19", WHITE, angle=-90, font="number")
    p.badge("front", (0, .395), .055, "HONTOU", WHITE, VERMILION, font="maker")
    p.text("rear", (0, .475), .055, "HONTOU", WHITE, font="maker"); p.badge("rear", (0, .375), .075, "HS 019", INK, GOLD, border=INK)
    p.badge("rear", (.56, .48), .062, "ORRIN", WHITE, INK); p.badge("rear", (-.56, .48), .062, "NORDGRIP", INK, GOLD, font="brand")
    p.wheel(spokes=7, color=(240, 240, 236), font="brand")
