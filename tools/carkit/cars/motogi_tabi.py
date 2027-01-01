"""Motogi Tabi: an original flat-nosed service van, gone rallying. Tall glass, a stepped belt line, a rack of lamps and the spare on the back door."""

SPEC = {
    "name": "Tabi",
    "maker": "Motogi", "model_key": "tabi", "asset_stem": "motogi_tabi", "display_name": "Motogi Tabi",
    "length": (-2.24, 2.18), "width": 1.74, "height": 1.95,
    "axles": (1.27, -1.27), "track": 1.47, "wheel_radius": .335, "wheel_width": .24, "rim_radius": .215,
    "arch_radius": .405, "flare": .012, "flare_width": .14, "arch_lip": {"width": .08, "out": .028},
    "lines": [
        {"name": "sill", "split": 1, "points": [(-2.24, .74, .33), (-1.7, .80, .28), (0, .82, .25), (1.7, .80, .27), (2.18, .74, .30)]},
        {"name": "lower", "split": 2, "until": 2, "crease": (-.85, .85), "points": [(-2.24, .78, .56), (-1.6, .82, .52), (0, .835, .44), (1.6, .82, .52), (2.18, .765, .55)]},
        {"name": "waist", "split": 1, "until": 2, "crease": True, "points": [(-2.24, .785, .86), (-1.2, .83, .85), (0, .84, .84), (1.3, .83, .84), (2.18, .765, .82)]},
        {"name": "shoulder", "crease": True, "points": [(-2.24, .765, 1.06), (-1.2, .80, 1.06), (.3, .81, 1.05), (.8, .81, 1.00), (1.5, .80, .98), (2.18, .735, .945)]},
        {"name": "belt", "points": [(-2.24, .745, 1.15), (-1.2, .775, 1.155), (.35, .785, 1.15), (.72, .785, 1.07), (1.5, .775, 1.045), (2.18, .70, 1.00)]},
    ],
    "crown": [(-2.24, .01), (1.8, .03), (2.18, .015)],
    "stations": [(.30, 0), (-.30, 2), (2.00, 1)],
    "bumper": {"line": "lower", "out": .035},
    "nose": {"rake": [(0, -.04), (.25, .03), (.5, .03), (.75, -.01), (1, -.09)], "bulge": .07, "blend": .30, "corner": .16, "tuck": .55,
             "recess": [(.33, .46, .46, .05)]},
    "rump": {"rake": [(0, -.03), (.25, .02), (.5, .02), (1, .0)], "bulge": .02, "blend": .25, "corner": .10, "tuck": .45},
    "cabin": {
        "cowl": 1.90, "tail": -2.15,
        "pillars": [(1.90, 1.24), (.58, .48), (-.72, -.70), (-2.15, -2.05)],
        "windows": [(.72, 1.74), (-.62, .46), (-1.98, -.78)],
        "roof": [(-2.05, .66, 1.80, .05), (-1.2, .68, 1.85, .055), (.3, .68, 1.855, .055), (1.24, .64, 1.79, .055)],
        "cowl_bulge": .07, "screen_bulge": .08, "tail_bulge": .02, "rear_bulge": .03, "tumble": .02, "banner": .80, "seat_z": .84,
    },
}

TAIL = [(.60, .66), (.735, .66), (.725, 1.04), (.60, 1.04)]


def extras(m, lv):
    # Roof rack with a lamp bar, which the simpler levels keep as one box
    with m.part("rack", "rally"):
        if lv < 2:
            for x in (.28, .58):
                m.box("body", "black", (x - .012, 1.90, -1.55), (x + .012, 1.965, .88))
            for z in (-1.55, -.75, .05, .86):
                m.box("body", "black", (0, 1.935, z - .018), (.60, 1.965, z + .018))
                m.box("body", "black", (.57, 1.84, z - .018), (.61, 1.965, z + .018))
        else:
            m.box("body", "black", (0, 1.90, -1.55), (.58, 1.95, .88))
        if lv == 0:
            for x in (.14, .40):
                m.disc("lamps_head", "spot", (x, 1.995, .98), .09, (0, -.06, 1), 12, .10)
    if lv < 2:
        with m.part("mirrors", "stock"):                                                              # tall van mirrors
            m.box("body", "black", (.81, 1.10, 1.42), (.965, 1.32, 1.50), taper=(.95, .8))
            m.box("body", "black", (.74, 1.16, 1.43), (.84, 1.19, 1.47))
        m.patch("lamps_brake", "rear", TAIL, .012, 3 if lv == 0 else 1)
        n = 14 if lv == 0 else 8
        for x, r in ((.60, .105), (.40, .080)):                                                       # a big and a small round lamp each side
            m.disc("lamps_head", "lens", m.surface("front", x, .715, .035), r, (.10, .02, 1), n, .10)
    if lv == 0:
        with m.part("bullbar", "rally"):
            m.box("body", "black", (0, .40, 2.27), (.50, .44, 2.31)); m.box("body", "black", (0, .60, 2.27), (.30, .635, 2.305))
            m.box("body", "black", (.27, .30, 2.26), (.305, .635, 2.305))
        with m.part("front", "rally"):
            m.box("body", "black", (0, .265, 1.96), (.72, .292, 2.24), taper=(.98, 1))
        with m.part("spare", "rally"):                                                                # spare wheel and ladder on the back door
            c = (-.26, .88, -2.31)
            m.tube("body", "tyre", (c[0], c[1], -2.22), (c[0], c[1], -2.40), .30, 16, mirror=False)
            m.disc("body", "accent", (c[0], c[1], -2.402), .20, (0, 0, -1), 14, mirror=False)
            m.disc("body", "metal", (c[0], c[1], -2.404), .06, (0, 0, -1), 8, mirror=False)
            for x in (.34, .54):
                m.box("body", "metal", (x - .012, .62, -2.315), (x + .012, 1.90, -2.29), mirror=False)
                for y, z in ((.70, -2.25), (1.20, -2.24), (1.84, -2.04)):                             # brackets to the door and the roof edge
                    m.box("body", "metal", (x - .010, y, -2.30), (x + .010, y + .025, z), mirror=False)
            for k in range(6):
                m.box("body", "metal", (.34, .72 + .2*k, -2.312), (.54, .74 + .2*k, -2.292), mirror=False)
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):
            m.tube("body", "metal", (.52, .27, -2.05), (.52, .27, -2.33), .04, 8, mirror=False)
            m.disc("body", "black", (.52, .27, -2.331), .032, (0, 0, -1), 8, mirror=False)


SPEC["extras"] = extras
# A service van in flat working paint.
SPEC["paint"] = "matte"
# A round friendly face for numbers, Motogi's wordmark face, a condensed face for small print and a script.
SPEC["fonts"] = {"text": "barlowcondensed/BarlowCondensed-ExtraBold.ttf", "number": "lilitaone/LilitaOne-Regular.ttf", "maker": "archivo/ArchivoExpanded-SemiBold.ttf",
                 "sponsor": "kronaone/KronaOne-Regular.ttf", "script": "yellowtail/Yellowtail-Regular.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
GREEN, IVORY, SUN, RED, INK = (22, 98, 74), (244, 241, 230), (246, 186, 40), (214, 62, 40), (24, 26, 28)
SWATCHES = {"accent": SUN, "accent2": GREEN}


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, IVORY)
    p.poly("side", [(-2.4, .1), (2.4, .1), (2.4, .84), (-2.4, .86)], GREEN)
    # A rising sun behind the front door and its rays running back along the van
    p.disc("side", (.10, .86), .40, SUN)
    for k in range(5):
        a, b = .90 + .15*k, .965 + .15*k
        p.poly("side", [(-.40, .87 + .05*k), (-2.4, a), (-2.4, b), (-.40, .895 + .05*k)], (RED, SUN, GREEN, RED, SUN)[k])
    p.poly("side", [(-2.4, .1), (2.4, .1), (2.4, .40), (-2.4, .42)], INK)
    p.poly("side", [(-2.4, .42), (2.4, .40), (2.4, .43), (-2.4, .45)], SUN)
    p.poly("side", [(.52, .84), (2.4, .84), (2.4, .875), (.52, .875)], RED)
    for s in ("front", "rear"):
        p.poly(s, [(-1, .1), (1, .1), (1, .84), (-1, .84)], GREEN); p.poly(s, [(-1, .1), (1, .1), (1, .41), (-1, .41)], INK)
        p.poly(s, [(-1, .84), (1, .84), (1, .875), (-1, .875)], RED)
    p.poly("front", [(-.74, .59), (.74, .59), (.74, .84), (-.74, .84)], INK)           # black lamp band, the van's face
    p.grille("front", [(-.28, .61), (.28, .61), (.28, .82), (-.28, .82)], 7); p.grille("front", [(-.50, .325), (.50, .325), (.50, .47), (-.50, .47)], 5)
    for k in range(6):                                                                  # roof rays
        p.poly("top", [(.65, 0), (-2.4, -1.1 + .40*k), (-2.4, -.92 + .40*k)], (RED, SUN, GREEN, GREEN, SUN, RED)[k])
    p.disc("top", (.45, 0), .30, SUN)
    # Doors: front door, sliding door with its rail, tailgate
    p.line("side", [(1.72, 1.05), (1.72, .80), (1.66, .76)]); p.line("side", [(.86, .32), (.60, .32), (.60, 1.12)])
    p.line("side", [(.54, 1.14), (.54, .32), (-.70, .32), (-.70, 1.14)]); p.line("side", [(-.70, .99), (-2.0, .99)], INK, .016)
    p.poly("side", [(.66, .93), (.82, .93), (.82, .965), (.66, .965)], INK); p.poly("side", [(.34, .93), (.50, .93), (.50, .965), (.34, .965)], INK)
    p.line("side", [(1.70, .52), (2.3, .55)], INK, .012); p.line("side", [(-1.70, .52), (-2.3, .56)], INK, .012)
    p.line("rear", [(-.60, .60), (.60, .60)]); p.line("rear", [(-.60, .60), (-.60, 1.15)]); p.line("rear", [(.60, .60), (.60, 1.15)])
    for s in (1, -1):
        p.lens("rear", [(s*x, y) for x, y in TAIL], "tail", 2)
        p.lens("rear", [(s*.60, .66), (s*.735, .66), (s*.732, .75), (s*.60, .75)], "indicator", 2)
        for x, r in ((.60, .07), (.40, .055)):                                          # painted under the round lamps, for the levels that drop them
            p.lens("front", [(s*(x - r), .715 - r), (s*(x + r), .715 - r), (s*(x + r), .715 + r), (s*(x - r), .715 + r)], "head", 3)
        p.lens("front", [(s*.56, .48), (s*.72, .48), (s*.72, .54), (s*.56, .54)], "indicator", 2)


def stickers(p):
    for s in ("left", "right"):
        p.text(s, (.10, .78), .30, "64", INK, font="number", outline=IVORY)
        p.poly(s, [(-.14, .50), (.34, .50), (.34, .58), (-.14, .58)], RED); p.text(s, (.10, .54), .05, "RALLYTIME", IVORY, font="sponsor", width=.42)
    p.text("side", (-1.52, .925), .060, "SERVICE CREW", INK)
    p.text("side", (-.06, .345), .075, "MOTOGI", IVORY, font="maker", width=.60)
    p.text("side", (-.42, .70), .12, "Tabi", SUN, font="script", bold=.03)
    p.badge("side", (.70, .71), .060, "HALDEN", IVORY, RED, font="sponsor", bold=.05); p.badge("side", (.72, .57), .060, "ORRIN", INK, IVORY)
    p.badge("side", (-.44, .54), .062, "NORTHPASS", IVORY, INK, font="sponsor"); p.badge("side", (-1.96, .70), .075, "Mirren", INK, SUN, font="script", fill=.85)
    p.badge("side", (-1.96, .60), .060, "VELMA", IVORY, RED); p.badge("side", (1.92, .70), .070, "Brisa", IVORY, RED, font="script", fill=.85)
    p.badge("side", (-1.96, .47), .085, "NORDGRIP", INK, SUN, font="brand"); p.badge("side", (1.94, .46), .080, "NORDGRIP", INK, SUN, font="brand")
    p.badge("side", (1.27, .935), .070, "OSTERO", IVORY, GREEN, font="sponsor")
    p.text("side", (-.10, 1.765), .045, "K. HOLM   Y. ARDEN", INK)
    p.poly("top", [(1.24, -.8), (1.47, -.8), (1.47, .8), (1.24, .8)], GREEN); p.text("top", (1.405, 0), .060, "MOTOGI", IVORY, angle=90, font="maker")
    p.text("top", (.45, 0), .30, "64", INK, angle=90, font="number")
    p.text("front", (0, .925), .070, "MOTOGI", GREEN, font="maker"); p.badge("front", (0, .715), .095, "MT 064", INK, SUN, border=INK)
   
    p.text("rear", (.19, .965), .050, "MOTOGI", GREEN, font="maker", width=.24); p.badge("rear", (.20, .72), .085, "MT 064", INK, SUN, border=INK)
    p.badge("rear", (-.56, .49), .075, "NORDGRIP", INK, SUN, font="brand"); p.badge("rear", (.56, .49), .075, "ORRIN", INK, IVORY)
    p.wheel(spokes=8, color=(238, 236, 228), font="brand")
