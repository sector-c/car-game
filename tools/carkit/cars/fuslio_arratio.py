"""Fuslio Arratio: an original wide, flat mid-engined supercar. One slope from nose to roof, ribbed buttresses, a twin-fin tail."""

SPEC = {
    "name": "Arratio",
    "maker": "Fuslio", "model_key": "falcata", "asset_stem": "fuslio_arratio", "display_name": "Fuslio Arratio",
    "length": (-2.03, 2.07), "width": 1.90, "height": 1.09,
    "axles": (1.17, -1.25), "track": 1.60, "wheel_radius": .315, "wheel_width": .28, "rim_radius": .215,
    "arch_radius": .375, "flare": .02, "flare_width": .14, "arch_lip": {"width": .045, "out": .028},
    "lines": [
        {"name": "sill", "split": 1, "points": [(-2.03, .74, .34), (-1.6, .84, .24), (-.7, .86, .16), (.7, .85, .16), (1.5, .83, .18), (2.07, .74, .19)]},
        {"name": "lower", "split": 1, "until": 2, "crease": True, "points": [(-2.03, .80, .52), (-1.5, .88, .46), (-.6, .895, .32), (.7, .885, .31), (1.5, .85, .31), (2.07, .76, .285)]},
        {"name": "edge", "split": 2, "until": 2, "crease": True, "points": [(-2.03, .84, .67), (-1.25, .90, .64), (-.3, .905, .58), (.6, .885, .52), (1.5, .83, .43), (2.07, .755, .345)]},
        {"name": "shoulder", "crease": True, "points": [(-2.03, .78, .83), (-1.25, .82, .86), (-.5, .80, .825), (.4, .79, .775), (1.17, .785, .75), (1.6, .76, .575), (2.07, .71, .405)]},
        {"name": "belt", "crease": (.9, 9), "points": [(-2.03, .71, .855), (-1.25, .71, .89), (-.5, .72, .86), (.4, .72, .81), (1.17, .70, .78), (1.6, .68, .595), (2.07, .66, .42)]},
    ],
    "crown": [(-2.03, .01), (-1.1, .03), (.8, .015), (1.2, -.025), (2.07, .01)],
    "stations": [(-1.78, 1), (.60, 1), (1.72, 0), (-.72, 2)],
    "bumper": {"line": "lower", "out": .025},
    "nose": {"rake": [(0, -.07), (.25, .02), (.5, .02), (1, -.03)], "bulge": .05, "blend": .3, "corner": .12, "tuck": .55, "recess": [(.20, .285, .60, .05)]},
    "rump": {"rake": [(0, -.14), (.25, -.03), (.5, .0), (1, -.05)], "bulge": .02, "blend": .3, "corner": .09, "tuck": .5, "recess": [(.53, .68, .68, .05)]},
    "cabin": {
        "cowl": .92, "tail": -1.06,
        "pillars": [(.92, .12), (-.40, -.36), (-1.06, -.60)],
        "windows": [(-.36, .74)],
        "roof": [(-.60, .49, 1.02, .02), (-.3, .52, 1.055, .02), (.12, .50, 1.03, .025)],
        "cowl_bulge": .16, "screen_bulge": .10, "tail_bulge": .02, "rear_bulge": .02, "tumble": .01, "banner": .88, "seat_z": -.26,
    },
}

HEAD = [(.36, 1.66), (.66, 1.62), (.60, 1.84), (.40, 1.88)]        # lamps lying in the nose, corner by corner as (x, z)
TAIL = [(.20, .555), (.70, .555), (.72, .655), (.20, .655)]


def extras(m, lv):
    # Twin fins belong to the body. The low blade between them is the wing.
    m.box("body", "accent2", (.60, .84, -2.02), (.63, 1.07, -1.46), taper=(.8, .5), shift=(0, -.10))
    with m.part("wing", "rally"):
        m.box("body", "accent", (0, 1.015, -2.00), (.60, 1.04, -1.74), taper=(1, .75), shift=(0, -.02))
    if lv < 2:
        with m.part("mirrors", "stock"):
            m.box("body", "black", (.74, .86, .56), (.94, .95, .66), taper=(.88, .65)); m.box("body", "black", (.63, .855, .585), (.77, .885, .635))
        m.patch("lamps_head", "top", HEAD, .010, 3 if lv == 0 else 1)
        for x0 in ((.20, .45), (.47, .72)):
            m.patch("lamps_brake", "rear", [(x0[0], .555), (x0[1], .555), (x0[1], .655), (x0[0], .655)], .012, 1)
        m.box("body", "right", (.56, .84, -1.12), (.80, .955, -.56), taper=(.80, .72), shift=(-.03, -.03))    # engine air boxes on the haunches
    if lv == 0:
        m.box("body", "black", (.60, .855, -.57), (.78, .935, -.535), taper=(.85, 1), shift=(-.02, -.02))
        for k in range(5):                                               # buttress ribs behind the door glass
            z = -.66 - .085*k
            y = m.surface("top", .56, z)[1]
            m.box("body", "black", (.50, y - .02, z - .02), (.64, y + .018, z + .02), shift=(0, -.02))
        for k in range(6):                                               # engine cover slats
            z = -1.14 - .09*k
            y = m.surface("top", .25, z)[1]
            m.box("body", "black", (0, y + .002, z - .04), (.42, y + .026, z + .025), shift=(0, -.03))
        with m.part("lamps", "rally"):                                   # low lamp row on the bumper
            for x in (.31, .47):
                m.disc("lamps_head", "spot", (x, .345, 2.17), .062, (0, .03, 1), 12, .09)
            m.box("body", "black", (.24, .25, 2.05), (.54, .285, 2.14))
        with m.part("front", "rally"):                                   # splitter
            m.box("body", "black", (0, .178, 1.80), (.74, .195, 2.13), taper=(.98, 1))
        with m.part("roof", "rally"):                                    # roof scoop
            m.box("body", "top", (0, 1.06, -.06), (.13, 1.105, -.40), taper=(.9, .5), shift=(0, -.08))
            m.box("body", "black", (.015, 1.065, -.06), (.115, 1.09, -.057))
        m.mudflaps(SPEC)
        with m.part("exhaust", "stock"):
            for x in (.10, .22):
                m.tube("body", "metal", (x, .33, -1.84), (x, .33, -2.07), .045, 8)
                m.disc("body", "black", (x, .33, -2.071), .036, (0, 0, -1), 8)


SPEC["extras"] = extras
# A flat supercar in metallic, so its long panels darken as they turn away.
SPEC["paint"] = "metallic"
# The maker's wide squared face, a square grotesque for numbers, a wide sponsor face and a period script.
SPEC["fonts"] = {"text": "squadaone/SquadaOne-Regular.ttf", "number": "russoone/RussoOne-Regular.ttf", "maker": "goldman/Goldman-Bold.ttf",
                 "sponsor": "syncopate/Syncopate-Bold.ttf", "script": "yellowtail/Yellowtail-Regular.ttf", "brand": "racingsansone/RacingSansOne-Regular.ttf"}
LIME, VIOLET, WHITE, INK, PINK = (190, 212, 38), (62, 30, 112), (246, 245, 238), (22, 22, 28), (232, 64, 122)
SWATCHES = {"accent": VIOLET, "accent2": INK}


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, LIME)
    # A curved blade, the falcata: thin at the nose, heavy over the rear wheel, hooked at the tail
    p.poly("side", [(2.2, .345), (1.2, .50), (.3, .58), (-.5, .70), (-1.1, .92), (-2.2, .92), (-2.2, .50), (-1.6, .56), (-.8, .47), (.2, .40), (1.2, .40), (2.2, .31)], VIOLET)
    p.poly("side", [(2.2, .375), (1.2, .535), (.3, .615), (-.5, .735), (-1.1, .96), (-1.18, .96), (-.55, .70), (.3, .58), (1.2, .50), (2.2, .345)], WHITE)
    p.poly("side", [(.9, .395), (.2, .395), (-.8, .465), (-1.6, .555), (-2.2, .495), (-2.2, .455), (-1.6, .515), (-.8, .425), (.2, .36), (.9, .36)], PINK)
    p.poly("side", [(-2.2, .1), (2.2, .1), (2.2, .215), (-2.2, .235)], INK)
    p.poly("side", [(-1.2, .88), (-.40, .88), (-.40, 1.12), (-1.2, 1.12)], INK)
    p.poly("top", [(-2.2, -1), (-.62, -1), (-.62, 1), (-2.2, 1)], VIOLET)
    for s in (1, -1):                                                    # twin blades down the bonnet
        p.poly("top", [(.60, s*.10), (.60, s*.52), (2.2, s*.24), (2.2, s*.10)], VIOLET)
        p.poly("top", [(.60, s*.52), (.60, s*.585), (2.2, s*.275), (2.2, s*.24)], WHITE)
        p.lens("top", [(z, s*x) for x, z in HEAD], "head", 3)
    p.poly("top", [(-.62, -1), (-.54, -1), (-.54, 1), (-.62, 1)], WHITE)
    p.poly("front", [(-1, .1), (1, .1), (1, .20), (-1, .20)], INK); p.grille("front", [(-.66, .195), (.66, .195), (.66, .29), (-.66, .29)], 4)
    p.poly("rear", [(-1, .1), (1, .1), (1, .47), (-1, .47)], INK); p.poly("rear", [(-1, .70), (1, .70), (1, 1.1), (-1, 1.1)], VIOLET)
    p.poly("rear", [(-.74, .52), (.74, .52), (.74, .69), (-.74, .69)], INK)
    for s in (1, -1):
        for a, b in ((.20, .45), (.47, .72)):
            p.lens("rear", [(s*a, .555), (s*b, .555), (s*b, .655), (s*a, .655)], "tail", 3)
        p.lens("front", [(s*.64, .315), (s*.73, .315), (s*.72, .36), (s*.64, .365)], "indicator", 2)
    # Panel gaps and vents
    p.line("side", [(.74, .22), (.66, .50), (.72, .78)]); p.line("side", [(.74, .22), (-.42, .22), (-.42, .84)]); p.line("side", [(-1.62, .48), (-2.1, .52)], INK, .010)
    p.poly("side", [(-.84, .60), (-.50, .55), (-.50, .68), (-.72, .74)], INK)
    for k in range(3):
        p.line("side", [(-.78 + .02*k, .62 + .035*k), (-.51, .585 + .035*k)], (84, 84, 96), .009)
    p.line("top", [(1.02, -.62), (1.52, -.60), (1.52, .60), (1.02, .62)])


def stickers(p):
    for s in ("left", "right"):
        p.poly(s, [(-.06, .35), (.36, .35), (.36, .755), (-.06, .755)], WHITE)
        p.poly(s, [(-.06, .675), (.36, .675), (.36, .755), (-.06, .755)], INK); p.text(s, (.15, .715), .05, "RALLYTIME", LIME, font="sponsor", width=.37)
        p.poly(s, [(-.06, .35), (.36, .35), (.36, .40), (-.06, .40)], PINK); p.text(s, (.15, .375), .033, "OSTERO LAMPS", WHITE, font="sponsor", width=.37)
        p.text(s, (.15, .537), .20, "63", INK, font="number")
    p.text("side", (-1.775, .775), .060, "ARRATIO", LIME, slant=.15, font="maker", width=.42)
    p.text("side", (.10, .275), .060, "FUSLIO", VIOLET, font="maker", width=.70)
    p.badge("side", (.54, .665), .060, "Brisa", WHITE, PINK, font="script", fill=.85); p.badge("side", (-.24, .74), .062, "Caldo", INK, WHITE, font="script", fill=.85)
    p.badge("side", (-.24, .655), .055, "ORRIN", WHITE, INK); p.badge("side", (.50, .46), .055, "VELMA", INK, LIME)
    p.badge("side", (1.76, .245), .060, "NORDGRIP", INK, (244, 190, 50), font="brand"); p.badge("side", (-1.82, .405), .066, "NORDGRIP", INK, (244, 190, 50), font="brand")
    p.badge("side", (1.60, .475), .050, "OSTERO", WHITE, VIOLET, font="sponsor")
    p.text("side", (-.62, .815), .035, "D. SERRA", WHITE); p.text("side", (-.62, .77), .035, "M. ILIC", WHITE)
    p.emblem("front", (0, .36), .075)
    p.text("top", (-.24, 0), .20, "63", INK, angle=-90, font="number")
    p.poly("top", [(-.02, -.7), (.13, -.7), (.13, .7), (-.02, .7)], INK); p.text("top", (.075, 0), .065, "FUSLIO", LIME, angle=90, font="maker")
    p.text("top", (1.22, .255), .060, "OSTERO", WHITE, angle=90, font="sponsor", width=.24); p.text("top", (1.22, -.255), .060, "OSTERO", WHITE, angle=90, font="sponsor", width=.24)
    p.text("rear", (0, .76), .065, "FUSLIO", LIME, font="maker"); p.emblem("rear", (0, .605), .075); p.badge("rear", (0, .43), .075, "BF 063", INK, (244, 190, 50), border=INK)
    p.badge("rear", (.58, .42), .062, "NORDGRIP", INK, (244, 190, 50), font="brand"); p.badge("rear", (-.58, .42), .062, "Caldo", WHITE, PINK, font="script", fill=.85)
    p.wheel(spokes=5, color=(226, 226, 222), font="brand")
