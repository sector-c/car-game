"""Ichini Sorako R33: an original early 80s turbo coupe. Three straight boxes, four square lamps, blistered arches and a boot-lid spoiler."""

SPEC = {
    "name": "Sorako R33",
    "maker": "Ichini", "model_key": "hakuba", "asset_stem": "ichini_sorako_r33", "display_name": "Ichini Sorako R33",
    "length": (-2.24, 2.18), "width": 1.76, "height": 1.37,
    "axles": (1.28, -1.31), "track": 1.49, "wheel_radius": .315, "wheel_width": .25, "rim_radius": .215,
    "arch_radius": .385, "flare": .03, "flare_width": .12, "arch_lip": {"width": .10, "out": .038},
    "lines": [
        {"name": "sill", "split": 1, "points": [(-2.24, .74, .32), (-1.7, .79, .25), (-.8, .81, .20), (.8, .81, .20), (1.7, .79, .21), (2.18, .74, .23)]},
        {"name": "lower", "split": 1, "until": 2, "crease": (-.90, .88), "points": [(-2.24, .785, .55), (-1.5, .81, .51), (-.8, .82, .36), (.8, .82, .36), (1.5, .81, .46), (2.18, .775, .47)]},
        {"name": "waist", "split": 2, "until": 2, "crease": True, "points": [(-2.24, .79, .755), (-1.3, .825, .75), (0, .83, .725), (1.3, .815, .70), (2.18, .775, .665)]},
        {"name": "shoulder", "crease": True, "points": [(-2.24, .765, .925), (-1.3, .79, .94), (0, .79, .915), (.9, .78, .89), (1.6, .77, .845), (2.18, .74, .765)]},
        {"name": "belt", "crease": True, "points": [(-2.24, .72, .955), (-1.3, .735, .975), (0, .735, .95), (.9, .725, .92), (1.6, .715, .87), (2.18, .69, .785)]},
    ],
    "crown": [(-2.24, .01), (-1.4, .02), (.8, .03), (1.6, .03), (2.18, .01)],
    "stations": [(-1.95, 1), (0, 2), (1.05, 2), (1.92, 0)],
    "bumper": {"line": "lower", "out": .045},
    "nose": {"rake": [(0, -.06), (.25, .02), (.5, .02), (.75, .0), (1, -.05)], "bulge": .04, "blend": .28, "corner": .09, "tuck": .5,
             "recess": [(.25, .37, .50, .05), (.55, .73, .68, .035)]},
    "rump": {"rake": [(0, -.06), (.25, .01), (.5, .01), (1, .02)], "bulge": .02, "blend": .25, "corner": .08, "tuck": .45, "recess": [(.60, .82, .70, .03)]},
    "cabin": {
        "cowl": .78, "tail": -1.50,
        "pillars": [(.78, .14), (-.40, -.38), (-1.50, -.94)],
        "windows": [(-.34, .68), (-1.16, -.46)],
        "roof": [(-.94, .545, 1.29, .025), (-.5, .57, 1.325, .03), (-.1, .57, 1.325, .03), (.14, .555, 1.30, .03)],
        "cowl_bulge": .10, "screen_bulge": .07, "tail_bulge": .05, "rear_bulge": .05, "tumble": .012, "banner": .85, "seat_z": -.24,
    },
}

HEAD = [((.37, .575), (.52, .575), (.52, .705), (.37, .705)), ((.54, .575), (.69, .575), (.69, .70), (.54, .705))]
TAIL = [((.34, .63), (.50, .63), (.50, .79), (.34, .79)), ((.52, .63), (.70, .63), (.70, .79), (.52, .79))]


def extras(m, lv):
    with m.part("wing", "stock"):                                                                     # boot-lid spoiler: a low box that kicks up, with a clear gap under the outer ends
        m.box("body", "accent", (0, 1.035, -2.25), (.72, 1.065, -1.98), taper=(.99, .8), shift=(0, -.03)); m.box("body", "accent", (0, 1.06, -2.30), (.71, 1.10, -2.20), taper=(1, .5), shift=(0, -.03))
        m.box("body", "accent", (.52, .94, -2.20), (.60, 1.04, -2.02), shift=(0, -.03))
    if lv < 2:
        with m.part("mirrors", "stock"):
            m.box("body", "black", (.80, .97, .48), (.95, 1.07, .57), taper=(.9, .75)); m.box("body", "black", (.72, .95, .50), (.84, .985, .56))
        for q in HEAD:
            m.patch("lamps_head", "front", q, .010, 1)
        for q in TAIL:
            m.patch("lamps_brake", "rear", q, .010, 1)
    if lv == 0:
        with m.part("lamps", "rally"):                                                                # four lamps in covers on the bumper bar
            for x in (.14, .40):
                m.disc("lamps_head", "spot", (x, .865, 2.17), .095, (0, .03, 1), 12, .10)
            m.box("body", "black", (0, .755, 2.03), (.50, .785, 2.14))
        with m.part("hood", "stock"):                                                                 # off-centre turbo scoop
            m.box("body", "top", (-.34, .90, 1.56), (.06, .965, 1.16), taper=(.9, .5), shift=(0, -.10), mirror=False)
            m.box("body", "black", (-.315, .915, 1.49), (.035, .945, 1.563), mirror=False)
        with m.part("louvres", "rally"):                                                              # rear window slats
            for k in range(4):
                z, y = -1.06 - .115*k, 1.262 - .078*k
                m.box("body", "black", (0, y, z - .055), (.50 + .02*k, y + .016, z + .035), shift=(0, -.01))
        with m.part("front", "rally"):
            m.box("body", "black", (0, .205, 1.88), (.74, .225, 2.25), taper=(.98, 1))
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):
            for x in (-.50, -.38):
                m.tube("body", "metal", (x, .27, -2.06), (x, .27, -2.35), .042, 8, mirror=False); m.disc("body", "black", (x, .27, -2.351), .034, (0, 0, -1), 8, mirror=False)


SPEC["extras"] = extras
# Metallic, as on most coupes of its decade.
SPEC["paint"] = "metallic"
# A heavy wide grotesque for the maker, a square 80s face for numbers, a condensed face for small print and a racing italic for the tyres.
SPEC["fonts"] = {"text": "barlowcondensed/BarlowCondensed-ExtraBold.ttf", "number": "russoone/RussoOne-Regular.ttf", "maker": "encodesansexpanded/EncodeSansExpanded-ExtraBold.ttf",
                 "sponsor": "syncopate/Syncopate-Bold.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
SNOW, ICE, COBALT, MIDNIGHT, FLARE, INK = (244, 246, 248), (126, 194, 226), (30, 92, 178), (16, 32, 74), (255, 96, 44), (22, 24, 28)
SWATCHES = {"accent": FLARE, "accent2": MIDNIGHT}


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, SNOW)
    # Three ridges of a mountain range, darker as they come nearer, higher toward the tail
    p.poly("side", [(-2.4, 1.02), (-1.72, .86), (-1.40, .99), (-1.02, .80), (-.72, .90), (-.30, .70), (.02, .78), (.50, .58), (1.0, .66), (1.7, .50), (2.4, .56), (2.4, .1), (-2.4, .1)], ICE)
    p.poly("side", [(-2.4, .88), (-2.0, .74), (-1.55, .86), (-1.10, .64), (-.86, .72), (-.42, .54), (-.08, .62), (.46, .44), (.95, .52), (1.7, .38), (2.4, .44), (2.4, .1), (-2.4, .1)], COBALT)
    p.poly("side", [(-2.4, .66), (-2.05, .58), (-1.6, .66), (-.95, .44), (-.5, .50), (0, .36), (.6, .40), (1.0, .30), (1.7, .30), (2.4, .33), (2.4, .1), (-2.4, .1)], MIDNIGHT)
    p.line("side", [(-2.4, 1.045), (-1.72, .885), (-1.40, 1.015), (-1.02, .825), (-.72, .925), (-.30, .725), (.02, .805), (.50, .605), (1.0, .685), (1.7, .525), (2.4, .585)], FLARE, .022)
    p.poly("front", [(-1, .1), (1, .1), (1, .33), (-1, .33)], MIDNIGHT); p.poly("front", [(-1, .33), (1, .33), (1, .44), (-1, .44)], COBALT)
    p.poly("rear", [(-1, .1), (1, .1), (1, .57), (-1, .57)], MIDNIGHT); p.poly("rear", [(-1, .57), (1, .57), (1, .60), (-1, .60)], FLARE)
    # Peak seen from above: it points forward on the bonnet and again on the boot
    for a, c in ((1.95, FLARE), (1.88, ICE), (1.66, COBALT), (1.44, MIDNIGHT)):
        p.poly("top", [(.70, -.95), (1.02 if c != FLARE else 1.09, -.95), (a, -.10), (a - .18, .04), (a + .02, .18), (1.02 if c != FLARE else 1.09, .95), (.70, .95)], c)
    p.poly("top", [(-2.4, -1), (-1.5, -1), (-1.5, 1), (-2.4, 1)], MIDNIGHT); p.poly("top", [(-.96, -.7), (-.84, -.7), (-.84, .7), (-.96, .7)], FLARE)
    # Face: four square lamps and a fine grille in one dark panel
    p.poly("front", [(-.73, .545), (.73, .545), (.73, .735), (-.73, .735)], INK); p.grille("front", [(-.35, .56), (.35, .56), (.35, .72), (-.35, .72)], 8)
    p.grille("front", [(-.52, .245), (.52, .245), (.52, .375), (-.52, .375)], 5)
    p.poly("rear", [(-.73, .605), (.73, .605), (.73, .815), (-.73, .815)], INK)
    for s in (1, -1):
        for q in HEAD:
            p.lens("front", [(s*x, y) for x, y in q], "head", 3)
        p.lens("rear", [(s*x, y) for x, y in TAIL[0]], "tail", 3); p.lens("rear", [(s*x, y) for x, y in TAIL[1]], "tail", 3)
        p.lens("rear", [(s*.52, .63), (s*.70, .63), (s*.70, .675), (s*.52, .675)], "indicator", 2)
        p.lens("front", [(s*.56, .385), (s*.73, .385), (s*.73, .43), (s*.56, .43)], "indicator", 2)
    p.line("side", [(.76, .26), (.72, .60), (.76, .92)]); p.line("side", [(.76, .26), (-.42, .26), (-.42, .95)])
    p.line("side", [(-2.3, .54), (-1.72, .52)], INK, .014); p.line("side", [(1.70, .465), (2.3, .47)], INK, .014)
    p.poly("side", [(-.34, .80), (-.17, .80), (-.17, .835), (-.34, .835)], INK)
    p.line("top", [(.92, -.69), (2.06, -.66), (2.06, .66), (.92, .69)]); p.line("top", [(-1.62, -.60), (-2.2, -.60)]); p.line("top", [(-1.62, .60), (-2.2, .60)]); p.line("top", [(-1.62, -.60), (-1.62, .60)])


def stickers(p):
    for s in ("left", "right"):
        p.poly(s, [(.02, .38), (.46, .38), (.46, .84), (.02, .84)], SNOW)
        p.poly(s, [(.02, .75), (.46, .75), (.46, .84), (.02, .84)], MIDNIGHT); p.text(s, (.24, .795), .055, "RALLYTIME", SNOW, font="sponsor", width=.40)
        p.poly(s, [(.02, .38), (.46, .38), (.46, .44), (.02, .44)], FLARE); p.text(s, (.24, .41), .04, "NORTHPASS TOOLS", INK, width=.40)
        p.text(s, (.24, .595), .20, "30", MIDNIGHT, font="number")
    p.text("side", (-.14, .305), .065, "ICHINI", SNOW, font="maker", width=.52)
    p.text("side", (-1.93, .80), .070, "SORAKO R33", SNOW, font="maker", width=.44)
    p.badge("side", (1.02, .815), .060, "RS-T", SNOW, FLARE, font="maker"); p.badge("side", (.60, .74), .055, "ORRIN", SNOW, INK); p.badge("side", (.60, .66), .055, "VELMA", INK, FLARE); p.badge("side", (.60, .50), .055, "TAVO", MIDNIGHT, SNOW)
    p.badge("side", (1.92, .68), .060, "OSTERO", SNOW, MIDNIGHT, font="sponsor", bold=.04); p.badge("side", (1.93, .34), .080, "NORDGRIP", INK, (244, 190, 50), font="brand")
    p.badge("side", (-1.96, .42), .085, "NORDGRIP", INK, (244, 190, 50), font="brand"); p.badge("side", (-.62, .60), .065, "HALDEN", SNOW, FLARE, font="sponsor", bold=.04)
    p.badge("side", (-.64, .40), .060, "NORTHPASS", MIDNIGHT, ICE, font="sponsor", bold=.04)
    p.text("side", (-.05, .885), .042, "E. VARGA   S. TEO", MIDNIGHT)
    p.poly("top", [(-.02, -.7), (.16, -.7), (.16, .7), (-.02, .7)], MIDNIGHT); p.text("top", (.085, 0), .075, "ICHINI", SNOW, angle=90, font="maker")
    p.text("top", (-.46, 0), .28, "30", COBALT, angle=-90, font="number"); p.text("top", (1.24, .42), .065, "HALDEN", SNOW, angle=90, font="sponsor", width=.44)
    p.text("top", (-1.80, 0), .085, "SORAKO R33", SNOW, angle=-90, font="maker", width=1.25)
    p.badge("front", (0, .64), .070, "ICHINI", SNOW, COBALT, font="maker"); p.badge("front", (0, .435), .075, "NR 030", INK, (244, 190, 50), border=INK)
    p.text("rear", (0, .875), .050, "ICHINI", MIDNIGHT, font="maker"); p.badge("rear", (0, .71), .095, "NR 030", INK, (244, 190, 50), border=INK)
    p.badge("rear", (.56, .47), .070, "NORDGRIP", INK, (244, 190, 50), font="brand"); p.badge("rear", (-.56, .47), .070, "ORRIN", SNOW, FLARE); p.text("rear", (0, .47), .055, "RS-T TURBO", SNOW, font="maker", width=.50)
    p.wheel(spokes=6, color=(232, 234, 238), font="brand")
