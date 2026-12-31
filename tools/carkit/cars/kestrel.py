"""Kestrel RS: an original three-door rally hatch. Any likeness to a real car is generic to the class."""

SPEC = {
    "name": "Kestrel RS",
    "length": (-1.98, 2.06), "width": 1.77, "height": 1.42,
    "axles": (1.27, -1.27), "track": 1.49, "wheel_radius": .30, "wheel_width": .25, "rim_radius": .215,
    "arch_radius": .385, "flare": .035, "flare_width": .17,
    # Feature lines from the sill up. Points are (z, x, y). split adds rows above that line,
    # until drops the line at that detail level and later.
    "lines": [
        {"name": "sill", "split": 2, "points": [(-1.98, .70, .30), (-1.6, .80, .22), (-.8, .83, .19), (.8, .83, .19), (1.6, .82, .19), (2.06, .70, .20)]},
        {"name": "lower", "split": 2, "round": True, "until": 2, "points": [(-1.98, .76, .46), (-1.5, .845, .42), (0, .85, .40), (1.5, .845, .42), (2.06, .74, .42)]},
        {"name": "waist", "split": 2, "round": True, "until": 2, "points": [(-1.98, .77, .66), (-1.5, .845, .66), (0, .845, .62), (1.5, .83, .60), (2.06, .72, .56)]},
        {"name": "shoulder", "split": 1, "points": [(-1.98, .73, .92), (-1.4, .80, .92), (0, .81, .89), (.9, .80, .86), (1.5, .77, .80), (2.06, .66, .68)]},
        {"name": "belt", "points": [(-1.98, .68, .97), (-1.4, .74, .965), (0, .75, .935), (.9, .74, .90), (1.5, .70, .84), (2.06, .58, .71)]},
    ],
    "crown": [(-1.98, .02), (.8, .035), (1.4, .05), (2.06, .03)],
    "stations": [(-1.8, 1), (0, 2), (1.05, 2), (1.80, 0)],
    # rake is (height fraction, Z offset). Positive pushes the nose forward and the tail backward.
    "nose": {"rake": [(0, -.03), (.25, .02), (.5, .015), (.75, -.05), (1, -.13)], "bulge": .13, "blend": .5, "corner": .22, "tuck": .55, "recess": [(.26, .40, .50, .07)]},
    "rump": {"rake": [(0, -.06), (.25, .02), (.5, .0), (1, -.10)], "bulge": .07, "blend": .4},
    "cabin": {
        "cowl": .86, "tail": -1.72,
        # (z at the belt, z at the roof) for each pillar
        "pillars": [(.86, .16), (-.28, -.34), (-1.72, -1.36)],
        "windows": [(.74, -.22)[::-1], (-.34, -1.42)[::-1]],
        "roof": [(-1.36, .545, 1.33, .03), (-.8, .57, 1.375, .035), (-.2, .575, 1.385, .035), (.16, .555, 1.35, .035)],
        "cowl_bulge": .13, "screen_bulge": .08, "tail_bulge": .05, "rear_bulge": .05, "tumble": .02, "banner": .84, "seat_z": -.22,
    },
}


def extras(m, lv):
    # Roof wing on two stems
    m.box("body", "accent", (0, 1.44, -1.83), (.60, 1.465, -1.50), mirror=True)
    if lv < 2:
        m.box("body", "accent", (.60, 1.36, -1.86), (.62, 1.50, -1.48))
    m.box("body", "black", (.30, 1.30, -1.62), (.33, 1.45, -1.46), shift=(0, -.06))
    # Mirrors
    if lv < 2:
        m.box("body", "accent2", (.80, .95, .55), (.93, 1.06, .64), taper=(.9, .8))
        m.box("body", "black", (.72, .93, .57), (.82, .97, .62))
    if lv == 0:
        m.box("body", "top", (0, 1.41, -.02), (.16, 1.47, -.34), taper=(.9, .5), shift=(0, -.08))    # roof scoop
        m.box("body", "black", (.18, .845, 1.18), (.42, .90, 1.40), taper=(.9, .3), shift=(0, -.08))  # bonnet vents
        m.box("body", "tyre", (.62, .06, .82), (.86, .22, .84))                                       # mud flaps
        m.box("body", "tyre", (.62, .06, -1.74), (.86, .22, -1.72))
        m.tube("body", "metal", (.42, .25, -1.88), (.42, .25, -2.06), .04, 8, mirror=False)
        m.disc("body", "black", (.42, .25, -2.061), .032, (0, 0, -1), 8, mirror=False)
        m.tube("body", "metal", (.45, .88, 1.60), (.45, .90, 1.60), .02, 6)
    if lv < 2:
        n, on = (10 if lv == 0 else 6), m.surface
        lamps = [("lamps_head", "head", on("front", x, y, .035), r, (.1, .05, 1)) for x, y, r in ((.49, .60, .062), (.34, .605, .055))]
        lamps += [("lamps_head", "head", (x, .80, 1.98), .088, (0, .05, 1)) for x in (.12, .34)]      # spotlight pod
        lamps += [("lamps_brake", "brake", on("rear", .56, .81, .025), .055, (.1, 0, -1)),
                  ("lamps_brake", "indicator", on("rear", .56, .68, .025), .042, (.1, 0, -1))]
        for part, color, at, r, axis in lamps:
            m.disc(part, color, at, r, axis, n, .06)


SPEC["extras"] = extras
RED, NAVY, WHITE, INK, GOLD = (208, 44, 36), (22, 38, 92), (238, 237, 232), (30, 32, 36), (240, 176, 40)
SWATCHES = {"accent": RED, "accent2": NAVY}


def livery(p):
    p.fill("side", WHITE); p.fill("front", WHITE); p.fill("rear", NAVY); p.fill("top", WHITE)
    # A rising sash that wraps from the flank over the roof and onto the tail
    p.poly("side", [(-2.2, .1), (-.35, .1), (.55, .95), (-.1, 1.5), (-2.2, 1.5)], NAVY)
    p.poly("side", [(-.35, .1), (-.10, .1), (.80, .95), (.55, .95)], RED)
    p.poly("side", [(-.02, .1), (.06, .1), (.96, .95), (.88, .95)], GOLD)
    p.poly("top", [(-2.2, -1), (-.55, -1), (-.55, 1), (-2.2, 1)], NAVY)
    p.poly("top", [(-.55, -1), (-.40, -1), (-.40, 1), (-.55, 1)], RED)
    p.poly("top", [(.8, -.16), (2.3, -.30), (2.3, .30), (.8, .16)], RED)
    p.poly("top", [(.8, -.09), (2.3, -.20), (2.3, .20), (.8, .09)], NAVY)
    p.poly("front", [(-1, .1), (1, .1), (1, .24), (-1, .24)], NAVY)
    p.poly("front", [(-1, .24), (1, .24), (1, .265), (-1, .265)], RED)
    # Panel gaps carry most of the surface detail
    p.line("side", [(.70, .24), (.70, .60), (.80, .90)]); p.line("side", [(.70, .24), (-.28, .24), (-.28, 1.0)])
    p.line("side", [(-1.98, .47), (-1.68, .47)]); p.line("side", [(1.68, .44), (2.1, .44)])
    p.poly("side", [(-.20, .77), (-.05, .77), (-.05, .80), (-.20, .80)], INK)
    p.line("top", [(.95, -.72), (1.5, -.68), (2.0, -.56)]); p.line("top", [(.95, .72), (1.5, .68), (2.0, .56)])
    p.line("rear", [(-.66, .56), (.66, .56)]); p.line("rear", [(-.62, .56), (-.62, .95)]); p.line("rear", [(.62, .56), (.62, .95)])
    # Face
    p.poly("front", [(-.66, .54), (.66, .54), (.62, .69), (-.62, .69)], INK)
    p.grille("front", [(-.24, .55), (.24, .55), (.24, .68), (-.24, .68)], 4)
    p.poly("rear", [(-.72, .60), (-.48, .60), (-.48, .88), (-.72, .88)], INK); p.poly("rear", [(.72, .60), (.48, .60), (.48, .88), (.72, .88)], INK)
    # Lettering and door number
    for s in ("left", "right"):
        p.poly(s, [(.02, .42), (.42, .42), (.42, .80), (.02, .80)], WHITE)
        p.poly(s, [(.02, .74), (.42, .74), (.42, .80), (.02, .80)], GOLD)
        p.text(s, (.22, .58), .22, "27", INK)
    p.text("side", (-1.02, .82), .13, "KESTREL", WHITE, slant=.25)
    p.text("side", (1.02, .80), .05, "NORTHPASS", NAVY)
    p.text("rear", (0, .75), .12, "KESTREL", WHITE, slant=.25)
    p.poly("rear", [(-.22, .40), (.22, .40), (.22, .50), (-.22, .50)], GOLD); p.text("rear", (0, .45), .06, "RT 027", INK)
    p.text("top", (-.95, 0), .20, "27", WHITE, angle=-90)
    p.text("front", (0, .455), .05, "HALDEN", RED)
    p.wheel(spokes=8, color=WHITE)
