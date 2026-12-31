"""Vantir S4: an original mid-engined wedge. Low nose, short cabin, long engine deck."""

SPEC = {
    "name": "Vantir S4",
    "length": (-1.86, 1.98), "width": 1.84, "height": 1.16,
    "axles": (1.14, -1.14), "track": 1.56, "wheel_radius": .29, "wheel_width": .26, "rim_radius": .20,
    "arch_radius": .37, "flare": .055, "flare_width": .13,
    "lines": [
        {"name": "sill", "split": 2, "points": [(-1.86, .74, .32), (-1.5, .82, .24), (-.7, .82, .17), (.7, .82, .17), (1.5, .82, .19), (1.98, .74, .20)]},
        {"name": "lower", "split": 2, "until": 2, "points": [(-1.86, .80, .48), (-1.4, .86, .44), (0, .85, .34), (1.4, .84, .34), (1.98, .74, .30)]},
        {"name": "crease", "split": 2, "until": 2, "points": [(-1.86, .82, .62), (-1.4, .865, .60), (0, .845, .54), (1.4, .82, .48), (1.98, .72, .38)]},
        {"name": "shoulder", "points": [(-1.86, .78, .80), (-1.1, .84, .84), (-.3, .80, .78), (.5, .77, .73), (1.14, .79, .715), (1.6, .75, .58), (1.98, .68, .44)]},
        {"name": "belt", "points": [(-1.86, .72, .83), (-1.1, .72, .87), (-.3, .69, .82), (.5, .68, .77), (1.14, .69, .74), (1.6, .66, .60), (1.98, .62, .455)]},
    ],
    "crown": [(-1.86, .02), (-1.0, .05), (.6, .02), (1.2, -.03), (1.98, .015)],     # negative dips the bonnet between the arches
    "stations": [(-1.2, 1), (.95, 1), (1.62, 1), (-.95, 2)],
    "nose": {"rake": [(0, -.06), (.25, .0), (.5, .02), (1, -.03)], "bulge": .10, "blend": .4, "corner": .16, "tuck": .5},
    "rump": {"rake": [(0, -.12), (.5, .0), (1, -.03)], "bulge": .04, "blend": .35, "corner": .10, "tuck": .5, "recess": [(.50, .78, .60, .05)]},
    "cabin": {
        "cowl": .74, "tail": -.78,
        "pillars": [(.74, -.02), (-.42, -.40), (-.78, -.62)],
        "windows": [(-.40, .60)],
        "roof": [(-.62, .50, 1.08, .03), (-.3, .53, 1.12, .03), (-.02, .52, 1.09, .035)],
        "cowl_bulge": .20, "screen_bulge": .12, "tail_bulge": .02, "rear_bulge": .02, "tumble": .015, "banner": .87, "seat_z": -.25,
    },
}


def extras(m, lv):
    # Ducktail across the whole deck
    m.box("body", "accent", (0, .98, -1.90), (.80, 1.01, -1.58), shift=(0, -.03))
    m.box("body", "accent", (.74, .80, -1.88), (.80, .99, -1.52), taper=(1, .8), shift=(0, -.04))
    if lv < 2:
        m.box("body", "black", (.74, .86, .36), (.90, .94, .44), taper=(.9, .7))
        n = 10 if lv == 0 else 6
        for x in (.14, .40):
            m.disc("lamps_head", "head", (x, .56, 1.93), .10, (0, .05, 1), n, .10)
        for x in (.36, .51):
            m.disc("lamps_brake", "brake", (x, .66, -1.90), .062, (0, 0, -1), n, .05)
    if lv == 0:
        for k in range(4):      # engine cover slats
            z = -.92 - .13*k
            m.box("body", "black", (0, .915, z - .05), (.42, .945, z + .03), shift=(0, -.03))
        m.box("body", "tyre", (.66, .05, .70), (.88, .20, .72))
        m.box("body", "tyre", (.66, .05, -1.60), (.88, .22, -1.58))
        m.tube("body", "metal", (.14, .34, -1.75), (.14, .34, -1.96), .045, 8)
        m.disc("body", "black", (.14, .34, -1.961), .036, (0, 0, -1), 8)


SPEC["extras"] = extras
GREEN, CREAM, ORANGE, INK = (18, 84, 66), (240, 232, 210), (236, 110, 32), (26, 30, 30)
SWATCHES = {"accent": GREEN, "accent2": ORANGE}


def livery(p):
    for s in ("side", "front", "rear", "top"):
        p.fill(s, CREAM)
    p.poly("side", [(-2, .1), (2.2, .1), (2.2, .30), (-2, .50)], GREEN)
    p.poly("side", [(-2, .50), (2.2, .30), (2.2, .34), (-2, .56)], ORANGE)
    p.poly("side", [(-2, .84), (-.5, .84), (-.2, 1.3), (-2, 1.3)], GREEN)
    p.poly("top", [(-2, -1), (-.62, -1), (-.62, 1), (-2, 1)], GREEN)
    p.poly("top", [(2.2, -.62), (.70, -.30), (.70, .30), (2.2, .62)], GREEN)
    p.poly("top", [(2.2, -.50), (.70, -.24), (.70, .24), (2.2, .50)], ORANGE)
    p.poly("top", [(2.2, -.42), (.70, -.20), (.70, .20), (2.2, .42)], CREAM)
    p.poly("front", [(-1, .1), (1, .1), (1, .29), (-1, .29)], GREEN)
    p.poly("rear", [(-1, .1), (1, .1), (1, .50), (-1, .50)], GREEN)
    p.line("side", [(.72, .22), (.66, .50), (.66, .76)]); p.line("side", [(.72, .22), (-.42, .22), (-.42, .80)])
    p.poly("side", [(-.88, .66), (-.52, .62), (-.52, .76), (-.80, .80)], INK)          # intake, painted
    p.line("top", [(.86, -.68), (1.7, -.60)]); p.line("top", [(.86, .68), (1.7, .60)])
    p.grille("front", [(-.50, .22), (.50, .22), (.50, .28), (-.50, .28)], 3)
    for x in (-.60, .60):
        p.poly("front", [(x-.09, .36), (x+.09, .36), (x+.09, .42), (x-.09, .42)], ORANGE)
    for s in ("left", "right"):
        p.poly(s, [(-.12, .36), (.28, .36), (.28, .72), (-.12, .72)], (250, 250, 248)); p.text(s, (.08, .53), .22, "8", INK)
    p.text("side", (-1.22, .915), .075, "VANTIR", CREAM, slant=.2)
    p.text("side", (.98, .665), .05, "OSTERO", GREEN)
    p.text("front", (0, .37), .075, "VANTIR", GREEN, slant=.2)
    p.text("top", (-.30, 0), .24, "8", GREEN, angle=-90)
    p.wheel(spokes=5, color=(214, 170, 70))
