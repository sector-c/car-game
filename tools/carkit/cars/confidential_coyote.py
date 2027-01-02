"""Confidential Coyote: an original 60s front-engined sports coupe. A long dipped bonnet between sharp wing peaks, a narrow cabin that tapers to a boat tail, and side pipes."""

SPEC = {
    "name": "Coyote",
    "maker": "Confidential", "model_key": "coyote", "asset_stem": "confidential_coyote", "display_name": "Confidential Coyote",
    "length": (-2.27, 2.19), "width": 1.80, "height": 1.25,
    "axles": (1.245, -1.245), "track": 1.52, "wheel_radius": .32, "wheel_width": .25, "rim_radius": .215,
    "arch_radius": .385, "flare": .030, "flare_width": .17, "arch_lip": {"width": .05, "out": .022},
    "lines": [
        {"name": "sill", "split": 1, "points": [(-2.27, .66, .37), (-1.75, .78, .28), (-.8, .80, .20), (.8, .80, .20), (1.7, .78, .24), (2.19, .66, .30)]},
        {"name": "lower", "split": 1, "until": 2, "crease": (-.88, .88), "points": [(-2.27, .72, .52), (-1.7, .82, .48), (-.8, .82, .33), (.8, .825, .33), (1.7, .81, .42), (2.19, .70, .45)]},
        {"name": "waist", "split": 2, "until": 2, "crease": True, "round": True, "points": [(-2.27, .76, .73), (-1.3, .855, .745), (-.4, .815, .66), (.5, .82, .655), (1.3, .84, .705), (2.19, .71, .615)]},
        {"name": "shoulder", "crease": True, "points": [(-2.27, .70, .865), (-1.9, .74, .90), (-1.25, .79, .925), (-.45, .745, .835), (.35, .755, .825), (1.2, .785, .90), (1.75, .75, .845), (2.19, .65, .715)]},
        {"name": "belt", "crease": (.55, 2.2), "points": [(-2.27, .58, .885), (-1.9, .575, .935), (-1.25, .665, .985), (-.45, .69, .87), (.35, .695, .86), (1.2, .70, .965), (1.75, .66, .895), (2.19, .57, .735)]},
    ],
    "crown": [(-2.27, .03), (-1.9, .035), (.45, .03), (.9, -.030), (1.3, -.065), (1.8, -.045), (2.19, .005)],
    "stations": [(-2.0, 1), (0, 2), (.95, 2), (1.72, 0), (1.95, 1)],
    "nose": {"rake": [(0, -.10), (.25, -.02), (.5, .03), (.75, .02), (1, -.08)], "bulge": .15, "blend": .45, "corner": .20, "tuck": .55, "recess": [(.46, .61, .66, .055)]},
    "rump": {"rake": [(0, -.16), (.25, -.05), (.5, .0), (.75, .03), (1, .05)], "bulge": .05, "blend": .30, "corner": .16, "tuck": .5, "recess": [(.56, .73, .64, .03)]},
    "cabin": {
        "cowl": .52, "tail": -1.82,
        "pillars": [(.52, .03), (-.47, -.42), (-1.82, -.86)],
        "windows": [(-.42, .42), (-1.00, -.52)],
        "roof": [(-.86, .44, 1.175, .03), (-.5, .49, 1.205, .035), (-.2, .495, 1.205, .035), (.03, .475, 1.175, .035)],
        "cowl_bulge": .18, "screen_bulge": .12, "tail_bulge": .06, "rear_bulge": .06, "tumble": .018, "banner": .86, "seat_z": -.24,
    },
}

TAIL = [(.22, .59), (.60, .59), (.61, .70), (.22, .70)]


def blade(m, side, xs, y0, y1, out):
    """A chrome bumper that follows the skin, from its inner end to its outer one."""
    d = 1 if side == "front" else -1
    ring = []
    for i, x in enumerate(xs):
        z = m.surface(side, x, (y0 + y1)/2)[2]
        a, b = z - .02*d, z + (out if i < len(xs) - 1 else .012)*d
        ring.append([(x, y0, a), (x, y0 + .008, b), (x, y1 - .008, b), (x, y1, a)])
    for p, q in zip(ring, ring[1:]):
        for k, n in enumerate(((0, -1, 0), (0, 0, d), (0, 1, 0))):
            m.face("body", "metal", [p[k], p[k+1], q[k+1], q[k]], n)
    m.face("body", "metal", ring[0], (-1, 0, 0))


def extras(m, lv):
    with m.part("wing", "stock"):                                                                             # ducktail: a low lip that follows the narrow deck
        m.box("body", "accent", (-.60, .895, -2.33), (.60, .965, -2.06), taper=(.96, .30), shift=(0, -.09), mirror=False)
    if lv < 2:
        with m.part("mirrors", "stock"):
            m.box("body", "metal", (.79, .885, .22), (.92, .965, .31), taper=(.85, .7)); m.box("body", "black", (.70, .86, .24), (.81, .90, .29))
        m.patch("lamps_brake", "rear", TAIL, .012, 3 if lv == 0 else 1)
        with m.part("exhaust", "stock"):                                                                      # side pipe
            m.tube("body", "metal", (.835, .175, .78), (.835, .175, -.76), .052, 8 if lv == 0 else 5)
            if lv == 0:
                m.disc("body", "black", (.835, .175, -.761), .042, (0, 0, -1), 8)
                for z in (.62, .30, -.02, -.34, -.62):                                                        # heat shield bands
                    m.box("body", "black", (.78, .205, z - .02), (.893, .232, z + .02))
        for x in (.53,):
            m.disc("lamps_head", "lens", (x, .535, m.surface("front", x, .535)[2] + .05), .082, (.10, 0, 1), 14 if lv == 0 else 8, .10)
    if lv == 0:
        with m.part("hood", "stock"):                                                                         # power bulge with a slot at the back
            m.box("body", "top", (-.20, .84, .86), (.20, .945, 1.66), taper=(.72, .72), shift=(0, -.08), mirror=False)
            m.box("body", "black", (-.14, .895, .868), (.14, .932, .852), mirror=False)
        with m.part("lamps", "rally"):                                                                        # rally lamps on a bar
            for x in (.14, .36):
                m.disc("lamps_head", "spot", (x, .79, 2.17 - .12*x), .085, (0, .03, 1), 12, .09)
            m.box("body", "black", (0, .695, 2.00), (.44, .72, 2.12))
        blade(m, "front", (.24, .38, .52, .64), .405, .45, .045); blade(m, "rear", (.24, .40, .56, .66), .495, .54, .045)   # small split bumpers
        with m.part("front", "rally"):
            m.box("body", "black", (0, .27, 1.90), (.62, .288, 2.20), taper=(.97, 1))
        m.mudflaps(SPEC)
        with m.part("filler", "rally"):                                                                       # racing filler cap
            m.disc("body", "metal", (.33, *m.surface("top", .33, -1.99, .008)[1:]), .065, (0, 1, -.1), 10, .02, mirror=False)
        for k in range(3):                                                                                    # wing vents behind the front wheels
            z = .74 - .075*k
            x = m.surface("right", z, .56)[0]
            m.box("body", "black", (x - .02, .48, z - .018), (x + .012, .625, z + .022), shift=(0, -.03))


SPEC["extras"] = extras
# Solid gloss paint, as a 60s sports car would wear.
SPEC["paint"] = "solid"
SPEC["fonts"] = {"text": "barlowcondensed/BarlowCondensed-ExtraBold.ttf", "number": "lilitaone/LilitaOne-Regular.ttf", "maker": "daysone/DaysOne-Regular.ttf",
                 "sponsor": "kronaone/KronaOne-Regular.ttf", "script": "yellowtail/Yellowtail-Regular.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
TEAL, DEEP, CREAM, CORAL, SUN, INK = (10, 104, 112), (8, 52, 66), (246, 236, 212), (236, 84, 52), (240, 180, 50), (22, 21, 22)
SWATCHES = {"accent": CREAM, "accent2": DEEP}


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, TEAL)
    # A cream panel sweeps up from the front wheel over the hips, edged in coral
    p.poly("side", [(.95, .10), (.30, .47), (-.55, .60), (-1.35, .80), (-2.4, .87), (-2.4, .10)], CORAL)
    p.poly("side", [(.84, .10), (.24, .43), (-.58, .555), (-1.37, .755), (-2.4, .825), (-2.4, .10)], CREAM)
    p.poly("side", [(-2.4, .10), (2.4, .10), (2.4, .27), (1.6, .25), (-1.7, .25), (-2.4, .37)], INK)
    # Twin cream stripes with a coral keyline, nose to tail
    for s in (1, -1):
        for z0, z1 in ((-2.5, 2.5),):
            p.poly("top", [(z0, s*.055), (z1, s*.055), (z1, s*.235), (z0, s*.235)], CREAM); p.poly("top", [(z0, s*.265), (z1, s*.265), (z1, s*.285), (z0, s*.285)], CORAL)
        p.poly("front", [(s*.055, .60), (s*.235, .60), (s*.235, 1), (s*.055, 1)], CREAM); p.poly("front", [(s*.265, .60), (s*.285, .60), (s*.285, 1), (s*.265, 1)], CORAL)
        p.poly("rear", [(s*.055, .74), (s*.235, .74), (s*.235, 1.3), (s*.055, 1.3)], CREAM); p.poly("rear", [(s*.265, .74), (s*.285, .74), (s*.285, 1.3), (s*.265, 1.3)], CORAL)
    p.poly("front", [(-1, .1), (1, .1), (1, .31), (-1, .31)], INK); p.poly("front", [(-.66, .445), (.66, .445), (.62, .62), (-.62, .62)], INK)
    p.grille("front", [(-.42, .455), (.42, .455), (.42, .61), (-.42, .61)], 7, bar=(150, 152, 156))
    p.poly("rear", [(-1, .1), (1, .1), (1, .40), (-1, .40)], INK); p.poly("rear", [(-.66, .55), (.66, .55), (.64, .735), (-.64, .735)], INK)
    for s in (1, -1):
        p.lens("rear", [(s*x, y) for x, y in TAIL], "tail", 5); p.lens("rear", [(s*.50, .59), (s*.60, .59), (s*.61, .70), (s*.50, .70)], "indicator", 2)
        p.lens("front", [(s*.52, .36), (s*.66, .36), (s*.66, .395), (s*.52, .395)], "indicator", 2)
    p.line("side", [(.50, .25), (.48, .60), (.50, .86)]); p.line("side", [(.50, .25), (-.50, .25), (-.50, .87)])
    p.poly("side", [(-.45, .765), (-.31, .765), (-.31, .792), (-.45, .792)], INK)
    p.line("top", [(.66, -.58), (1.98, -.47), (1.98, .47), (.66, .58)])
    p.line("rear", [(-.60, .79), (.60, .79)])


def stickers(p):
    for s in ("left", "right"):
        p.disc(s, (.0, .565), .205, CREAM, ring=INK, ring_width=.014)                                             # period roundel
        p.text(s, (.0, .56), .20, "53", INK, font="number")
        p.poly(s, [(-.21, .285), (.21, .285), (.21, .355), (-.21, .355)], INK); p.text(s, (.0, .32), .042, "RALLYTIME", SUN, font="sponsor", width=.38)
    p.text("side", (-.535, .345), .062, "CONFIDENTIAL", INK, font="maker", width=.50)
    p.text("side", (1.86, .735), .075, "Coyote", CREAM, font="script")
    p.poly("side", [(-2.17, .625), (-1.67, .625), (-1.67, .745), (-2.17, .745)], CORAL); p.poly("side", [(-2.155, .638), (-1.685, .638), (-1.685, .732), (-2.155, .732)], CREAM)
    p.text("side", (-1.92, .685), .062, "CONFIDENTIAL", CORAL, width=.44)                                            # a rubber stamp over two struck-out lines
    p.poly("side", [(-2.13, .565), (-1.67, .565), (-1.67, .600), (-2.13, .600)], INK); p.poly("side", [(-1.96, .510), (-1.67, .510), (-1.67, .545), (-1.96, .545)], INK)
    p.badge("side", (.36, .73), .052, "ORRIN", CREAM, INK); p.badge("side", (.36, .665), .052, "VELMA", INK, SUN); p.badge("side", (.36, .60), .052, "Caldo", CREAM, CORAL, font="script", fill=.85)
    p.badge("side", (1.84, .345), .066, "NORDGRIP", INK, SUN, font="brand"); p.badge("side", (-1.93, .445), .070, "NORDGRIP", INK, SUN, font="brand")
    p.badge("side", (1.85, .555), .060, "HALDEN", CREAM, CORAL, font="sponsor"); p.badge("side", (-.36, .685), .050, "TAVO", CREAM, DEEP)
    p.text("side", (-.70, .80), .036, "MIRREN FUELS", CREAM)
    p.poly("top", [(-.06, -.7), (.13, -.7), (.13, .7), (-.06, .7)], INK); p.text("top", (.055, 0), .066, "CONFIDENTIAL", CREAM, angle=90, font="maker", width=.72)
    p.disc("top", (-.45, 0), .20, CREAM, ring=INK, ring_width=.014); p.text("top", (-.45, 0), .20, "53", INK, angle=-90, font="number")
    p.text("top", (1.55, .42), .050, "HALDEN", CREAM, angle=90, font="sponsor", width=.24); p.text("top", (1.55, -.42), .050, "OSTERO", CREAM, angle=90, font="sponsor", width=.24)
    p.badge("front", (0, .53), .078, "CONFIDENTIAL", SUN, INK, font="maker"); p.badge("front", (0, .385), .075, "CF 053", INK, SUN, border=INK)
    p.text("rear", (0, .645), .050, "CONFIDENTIAL", CREAM, font="maker", width=.40); p.badge("rear", (0, .465), .085, "CF 053", INK, SUN, border=INK)
    p.badge("rear", (.50, .435), .055, "ORRIN", CREAM, INK); p.badge("rear", (-.50, .435), .055, "NORDGRIP", INK, SUN, font="brand")
    p.wheel(spokes=5, color=(206, 208, 212), font="brand")
