"""Moorlin-Boyd 170F Evo. 3: an original compact 80s saloon in homologation dress. Upright and square, high boot, boxed arches and a badger's striped face."""

SPEC = {
    "name": "170F Evo. 3",
    "maker": "Moorlin-Boyd", "model_key": "dachs", "asset_stem": "moorlin-boyd_170f_evo_3", "display_name": "Moorlin-Boyd 170F Evo. 3",
    "length": (-2.37, 2.06), "width": 1.78, "height": 1.40,
    "axles": (1.31, -1.31), "track": 1.51, "wheel_radius": .32, "wheel_width": .25, "rim_radius": .235,
    "arch_radius": .385, "flare": .035, "flare_width": .10, "arch_lip": {"width": .11, "out": .042},
    "lines": [
        {"name": "sill", "split": 1, "points": [(-2.37, .73, .30), (-1.8, .79, .23), (-.8, .815, .18), (.8, .815, .18), (1.6, .79, .19), (2.06, .73, .20)]},
        {"name": "lower", "split": 2, "until": 2, "crease": True, "points": [(-2.37, .77, .57), (-1.5, .815, .55), (-.8, .825, .47), (.8, .825, .47), (1.5, .81, .52), (2.06, .765, .51)]},
        {"name": "waist", "split": 1, "until": 2, "crease": True, "points": [(-2.37, .775, .80), (-1.3, .825, .80), (0, .83, .785), (1.3, .815, .755), (2.06, .765, .70)]},
        {"name": "shoulder", "crease": True, "points": [(-2.37, .735, 1.00), (-1.31, .785, .985), (0, .795, .945), (.9, .785, .915), (1.5, .77, .885), (2.06, .735, .825)]},
        {"name": "belt", "points": [(-2.37, .68, 1.03), (-1.31, .725, 1.02), (0, .735, .98), (.9, .72, .95), (1.5, .705, .915), (2.06, .68, .85)]},
    ],
    "crown": [(-2.37, .015), (-1.5, .03), (.9, .045), (1.5, .045), (2.06, .025)],
    "stations": [(-2.05, 1), (.35, 2), (1.02, 2), (1.84, 0)],
    "bumper": {"line": "lower", "out": .045},
    "nose": {"rake": [(0, -.02), (.25, .03), (.5, .02), (.75, .0), (1, -.07)], "bulge": .07, "blend": .30, "corner": .12, "tuck": .55,
             "recess": [(.26, .40, .48, .05), (.57, .78, .26, .035)]},
    "rump": {"rake": [(0, -.06), (.25, .02), (.5, .02), (.75, .01), (1, -.03)], "bulge": .03, "blend": .28, "corner": .11, "tuck": .5},
    "cabin": {
        "cowl": .86, "tail": -1.62,
        "pillars": [(.86, .26), (-.16, -.18), (-1.62, -1.12)],
        "windows": [(-.10, .76), (-1.24, -.22)],
        "roof": [(-1.12, .555, 1.315, .03), (-.6, .58, 1.36, .035), (-.05, .585, 1.365, .035), (.26, .57, 1.335, .035)],
        "cowl_bulge": .13, "screen_bulge": .09, "tail_bulge": .07, "rear_bulge": .07, "tumble": .02, "banner": .85, "seat_z": -.14,
    },
}

HEAD = [(.31, .575), (.70, .575), (.68, .705), (.31, .72)]
TAIL = [(.40, .70), (.755, .70), (.725, .88), (.40, .88)]


def extras(m, lv):
    with m.part("wing", "rally"):                                                                       # tall boot wing on two swept uprights, its blade bent down at the tips
        m.box("body", "accent2", (.46, .98, -2.34), (.50, 1.24, -2.02), taper=(1, .7), shift=(0, -.10))
        m.box("body", "accent2", (0, 1.225, -2.47), (.62, 1.255, -2.16), taper=(1, .8), shift=(0, -.02))
        m.box("body", "accent", (.61, 1.10, -2.48), (.635, 1.27, -2.14), taper=(1, .9))
    if lv < 2:
        with m.part("mirrors", "stock"):
            m.box("body", "black", (.80, .99, .55), (.955, 1.09, .64), taper=(.9, .75)); m.box("body", "black", (.72, .97, .57), (.84, 1.005, .63))
        m.patch("lamps_head", "front", HEAD, .012, 3 if lv == 0 else 1)
        m.patch("lamps_brake", "rear", TAIL, .012, 3 if lv == 0 else 1)
    if lv == 0:
        with m.part("lamps", "rally"):                                                                  # lamp pod on the bonnet lip
            for x in (.13, .345):
                m.disc("lamps_head", "spot", (x, .945, 1.97), .088, (0, .03, 1), 12, .10)
            m.box("body", "black", (0, .83, 1.82), (.44, .87, 1.95))
        with m.part("front", "rally"):                                                                  # deep splitter on struts
            m.box("body", "black", (0, .180, 1.74), (.76, .205, 2.24), taper=(.97, 1))
            for x in (.30,):
                m.box("body", "metal", (x, .19, 2.16), (x + .015, .29, 2.175), shift=(0, m.surface("front", x, .28)[2] - 2.170))
        with m.part("skirts", "rally"):                                                                 # boxed sill
            m.box("body", "right", (.80, .19, -.84), (.875, .245, .84), taper=(.95, .99))
        with m.part("roof", "rally"):                                                                   # roof scoop
            m.box("body", "top", (-.16, 1.365, -.02), (.16, 1.435, -.40), taper=(.85, .5), shift=(0, -.10), mirror=False)
            m.box("body", "black", (-.135, 1.375, -.02), (.135, 1.415, -.017), mirror=False)
        with m.part("hood", "rally"):                                                                   # bonnet vents
            for z in (1.16, 1.28):
                y = m.surface("top", .40, z)[1]
                m.box("body", "black", (.28, y - .01, z - .035), (.54, y + .014, z + .035), taper=(.96, .2), shift=(0, -.03))
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):
            for x in (.40, .51):
                m.tube("body", "metal", (x, .26, -2.16), (x, .26, -2.46), .038, 8, mirror=False); m.disc("body", "black", (x, .26, -2.461), .030, (0, 0, -1), 8, mirror=False)


SPEC["extras"] = extras
# Metallic, as on most saloons of its decade.
SPEC["paint"] = "metallic"
# A bookish bold serif for the maker, a square grotesque for numbers, a condensed face for small print and a wide one for the main sponsor.
SPEC["fonts"] = {"text": "barlowcondensed/BarlowCondensed-ExtraBold.ttf", "number": "russoone/RussoOne-Regular.ttf", "maker": "taviraj/Taviraj-Bold.ttf",
                 "sponsor": "syncopate/Syncopate-Bold.ttf", "script": "yellowtail/Yellowtail-Regular.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
SILVER, INK, WHITE, TURQ, MAGENTA = (186, 192, 198), (24, 25, 29), (246, 247, 247), (0, 168, 172), (222, 36, 112)
SWATCHES = {"accent": MAGENTA, "accent2": INK}


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, SILVER)
    # The badger: black stripes start at the lamps, run over the bonnet and roof, and turn down the flank in slanted claw marks
    for s in (1, -1):
        p.poly("top", [(2.3, s*.27), (2.3, s*.66), (.7, s*.62), (-2.6, s*.56), (-2.6, s*.26), (.7, s*.24)], INK)
        p.poly("top", [(2.3, s*.66), (2.3, s*.70), (.7, s*.665), (-2.6, s*.60), (-2.6, s*.56), (.7, s*.62)], TURQ)
    p.poly("top", [(2.3, -.27), (2.3, .27), (.7, .24), (-2.6, .26), (-2.6, -.26), (.7, -.24)], WHITE)
    p.poly("side", [(-2.6, .1), (-.55, .1), (-.15, .60), (.10, 1.02), (-2.6, 1.10)], INK)
    for k, c in enumerate((WHITE, TURQ, MAGENTA)):
        x = -.49 + .20*k
        p.poly("side", [(x, .1), (x + .13 - .025*k, .1), (x + .53 - .025*k, .60), (x + .78 - .025*k, 1.02), (x + .65, 1.02), (x + .40, .60)], c)
    p.poly("side", [(-2.6, .575), (-.19, .555), (-.16, .595), (-2.6, .615)], TURQ)
    p.poly("side", [(.5, .1), (2.3, .1), (2.3, .27), (.5, .245)], INK)
    p.poly("front", [(-1, .1), (1, .1), (1, .245), (-1, .245)], INK); p.grille("front", [(-.50, .25), (.50, .25), (.50, .41), (-.50, .41)], 5)
    for s in (1, -1):
        p.poly("front", [(s*.27, .545), (s*.74, .545), (s*.70, .90), (s*.27, .90)], INK)
        p.lens("front", [(s*x, y) for x, y in HEAD], "head", 4); p.lens("front", [(s*.56, .43), (s*.73, .43), (s*.73, .485), (s*.56, .485)], "indicator", 2)
    p.poly("front", [(-.27, .545), (.27, .545), (.27, .90), (-.27, .90)], WHITE); p.grille("front", [(-.25, .575), (.25, .575), (.25, .775), (-.25, .775)], 6)
    p.poly("rear", [(-1, .1), (1, .1), (1, 1.2), (-1, 1.2)], INK); p.poly("rear", [(-.27, .60), (.27, .60), (.27, 1.2), (-.27, 1.2)], WHITE)
    p.poly("rear", [(-1, .575), (1, .575), (1, .61), (-1, .61)], TURQ)
    for s in (1, -1):
        p.lens("rear", [(s*x, y) for x, y in TAIL], "tail", 4); p.lens("rear", [(s*.40, .70), (s*.755, .70), (s*.747, .745), (s*.40, .745)], "indicator", 3)
    # Four doors
    G = (70, 74, 80)
    p.line("side", [(.84, .24), (.80, .62), (.86, .95)]); p.line("side", [(.84, .24), (-.15, .24), (-.15, .98)], G); p.line("side", [(-.15, .24), (-.84, .24), (-.92, .60), (-1.16, .82), (-1.20, 1.0)], G)
    p.line("side", [(-1.74, .56), (-2.5, .575)], G, .012); p.line("side", [(1.74, .52), (2.3, .515)], INK, .012)
    p.poly("side", [(-.10, .855), (.06, .855), (.06, .885), (-.10, .885)], INK); p.line("side", [(-1.08, .875), (-.93, .875)], G, .026)
    p.line("top", [(.98, -.68), (1.95, -.66), (1.95, .66), (.98, .68)], G)


def stickers(p):
    for s in ("left", "right"):
        p.poly(s, [(-.72, .36), (-.27, .36), (-.27, .84), (-.72, .84)], WHITE)
        p.poly(s, [(-.72, .75), (-.27, .75), (-.27, .84), (-.72, .84)], MAGENTA); p.text(s, (-.495, .795), .05, "RALLYTIME", WHITE, font="sponsor", width=.40)
        p.poly(s, [(-.72, .36), (-.27, .36), (-.27, .42), (-.72, .42)], TURQ); p.text(s, (-.495, .39), .042, "OSTERO LAMPS", WHITE, width=.40)
        p.text(s, (-.495, .585), .20, "16", INK, font="number")
    p.text("side", (-2.02, .865), .058, "170F EVO. 3", WHITE, font="maker", width=.37)
    p.badge("side", (.66, .80), .062, "HALDEN", WHITE, MAGENTA, font="sponsor", bold=.05); p.badge("side", (.68, .71), .062, "ORRIN", WHITE, INK); p.badge("side", (.68, .62), .062, "VELMA", INK, WHITE)
    p.badge("side", (1.86, .655), .062, "Caldo", WHITE, MAGENTA, font="script", fill=.85); p.badge("side", (1.96, .38), .058, "NORDGRIP", INK, (244, 190, 50), font="brand")
    p.badge("side", (-2.02, .42), .085, "NORDGRIP", INK, (244, 190, 50), font="brand"); p.badge("side", (-2.02, .72), .058, "OSTERO", INK, WHITE, font="sponsor")
    p.badge("side", (1.40, .83), .055, "NORTHPASS", WHITE, INK, font="sponsor")
    p.text("side", (-.60, .915), .040, "T. BRANDT   I. SOLE", WHITE)
    p.poly("top", [(.10, -.7), (.44, -.7), (.44, .7), (.10, .7)], INK); p.text("top", (.185, 0), .075, "MOORLIN-BOYD", WHITE, angle=90, font="maker")
    p.text("top", (-.68, 0), .24, "16", INK, angle=-90, font="number"); p.text("top", (1.38, 0), .075, "HALDEN", MAGENTA, angle=90, font="sponsor", width=.44)
    p.badge("front", (0, .675), .055, "MOORLIN-BOYD", WHITE, INK, font="maker"); p.badge("front", (0, .455), .080, "SD 016", INK, (244, 190, 50), border=INK)
    p.text("rear", (0, .935), .055, "MOORLIN-BOYD", INK, font="maker", width=.48); p.badge("rear", (0, .76), .095, "SD 016", INK, (244, 190, 50), border=INK)
    p.badge("rear", (.54, .46), .075, "NORDGRIP", INK, (244, 190, 50), font="brand"); p.badge("rear", (-.54, .46), .075, "ORRIN", INK, WHITE); p.text("rear", (0, .46), .056, "170F EVO. 3", WHITE, font="maker", width=.49)
    p.wheel(spokes=10, color=(232, 234, 236), font="brand")
