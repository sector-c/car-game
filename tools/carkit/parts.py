"""Bolt-on parts that fit any car: body kits, hoods, wings, mirrors and exhausts, each an option of a slot.

carkit.assemble() calls generic(m, spec, level) after the car's own extras(), so every car offers these beside its own parts.
Each builder measures the car it is put on with m.surface() and m.under(), so nothing here knows a particular car.
A builder that finds no place for its part on a car leaves that option out, and the car simply doesn't offer it.

Slots and options made here:
    front    lip, canards            a lip under the front bumper, and a deeper one with dive planes on the corners
    skirts   sport, wide             side skirts between the arches
    rear     fins                    a diffuser plate with four fins under the tail
    wing     lip, low, high, twin    on the boot or the deck, or on the roof of a hatchback
    hood     scoop, twin, bulge, vents, louvres, duct
    mirrors  sport                   small aero mirrors on stalks
    exhaust  sport, twin             one big tip, or a pair
    cage     full                    a roll cage in the cabin: roof rails, windscreen pillar tubes and door bars
The car's own parts use the same slots with the options rally and stock (see README, "Trims and parts").
"""
import numpy as np

import carkit

# Which builder makes which options, in the order the catalog lists them
BUILDERS = []


def builder(slot, *options):
    def wrap(fn):
        BUILDERS.append((slot, options, fn))
        return fn
    return wrap


def generic(m, spec, lv):
    """SPEC["generic"] lists the slots a car takes bolt-ons for, or names each slot with its options; the default is all.
    A car sold with almost no aftermarket parts offers, say, {"exhaust": ["sport"], "cage": ["full"]}."""
    offer = spec.get("generic")
    m.see_own = False                          # measure the bare car, never the part half built
    for slot, options, fn in BUILDERS:
        if offer is not None and slot not in offer:
            continue
        if isinstance(offer, dict) and offer[slot] is not None:
            options = [o for o in options if o in offer[slot]]
        for option in options:
            start, known = len(m.faces), option in m.catalog.get(slot, [])
            try:
                with m.part(slot, option):
                    fn(m, spec, lv, option)
            except ValueError:               # no place for it on this car: leave nothing behind
                del m.faces[start:]
                if not known:
                    m.catalog[slot].remove(option)
                    if not m.catalog[slot]:
                        del m.catalog[slot]
    m.see_own = True


# ---------------------------------------------------------------- measuring
def top(m, x, z):
    return m.surface("top", x, z)[1]


def sit(m, sheet, x0, x1, z0, z1, h_back, h_front, sink=.02, inset=(1, 1), mirror=True):
    """A block standing on the top of the car: its floor sinks into the skin, its top rides h above it, back to front.

    x0, x1 across, z0 behind z1. inset narrows the top in X at the back and at the front, as a fraction of the width.
    """
    c = (x0 + x1)/2
    y = {(x, z): top(m, x, z) for x in (x0, x1) for z in (z0, z1)}
    floor = min(y.values()) - sink
    def up(x, z, h, k):
        return (c + (x - c)*inset[k], y[(x, z)] + h, z)
    corners = [(x0, floor, z0), (x1, floor, z0), (x1, floor, z1), (x0, floor, z1),
               up(x0, z0, h_back, 0), up(x1, z0, h_back, 0), up(x1, z1, h_front, 1), up(x0, z1, h_front, 1)]
    m.solid("body", sheet, corners, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mirror)
    return corners


def half(spec):
    return spec["width"]/2


def hood_span(spec):
    """Where the bonnet (or the front lid) is: from a little ahead of the windscreen to a little short of the nose.
    A van's short nose gets a shorter span, from closer to the windscreen."""
    cowl, nose = spec["cabin"]["cowl"], spec["length"][1]
    z0, z1 = cowl + .08, nose - .18
    if z1 - z0 < .45:
        z0, z1 = cowl + .03, nose - .05
    if z1 - z0 < .16:
        raise ValueError("no room for a bonnet part")
    return z0, z1


def deck(spec):
    """True when the car has a boot or an engine deck behind the rear glass, False for a hatchback or a van."""
    return spec["cabin"]["tail"] - spec["length"][0] > .40


def roof_end(spec):
    return min(p[1] for p in spec["cabin"]["pillars"])


def line(spec, name, z):
    return carkit.curve(next(l["points"] for l in spec["lines"] if l["name"] == name), z)


# ---------------------------------------------------------------- front, skirts, rear
@builder("front", "lip", "canards")
def front(m, spec, lv, option):
    if lv > 1:                             # a thin lip near the ground doesn't show from far away
        return
    zf, w = spec["length"][1], half(spec)
    y = m.under(w*.35, zf - .12)
    if y is None:
        raise ValueError("no bumper")
    deep = .035 if option == "lip" else .055
    m.box("body", "front", (0, y - deep, zf - .32), (w*.86, y + .012, zf + .03 + deep/2), taper=(.97, 1))
    if option == "canards" and lv < 2:
        yc = y + .13
        x = w*.74
        zc = m.surface("front", x, yc)[2]
        for k, dy in enumerate((0, .07)):
            if lv and k:
                continue
            m.box("body", "black", (x - .04, yc + dy - .008, zc - .05), (x + .11, yc + dy + .006, zc + .045), taper=(.8, .6), shift=(.02, .02))


@builder("skirts", "sport", "wide")
def skirts(m, spec, lv, option):
    if lv > 1:                             # too small to see at the far level, and the budget is tight there
        return
    back, ahead, r = min(spec["axles"]), max(spec["axles"]), spec["arch_radius"]
    za, zb = back + r + .04, ahead - r - .04
    if zb - za < .5:
        raise ValueError("no room between the arches")
    x, y = line(spec, "sill", (za + zb)/2)
    out, up = (.028, .07) if option == "sport" else (.05, .10)
    m.box("body", "right", (x - .05, y - .035, za), (x + out, y + up, zb), taper=(.96, .99), shift=(-.01, 0))
    if option == "wide" and lv == 0:
        m.box("body", "black", (x + out - .01, y - .035, za + .02), (x + out + .008, y - .005, zb - .02))


@builder("rear", "fins")
def rear(m, spec, lv, option):
    if lv > 1:
        return
    zr, w = spec["length"][0], half(spec)
    y = m.under(w*.3, zr + .16)
    if y is None:
        raise ValueError("no tail")
    m.box("body", "black", (0, y - .016, zr - .01), (w*.56, y + .01, zr + .34), taper=(.98, 1))
    if lv < 2:
        for x in (.10, .28):
            yt = m.under(x, zr + .16) or y
            m.box("body", "black", (x - .008, y - .11, zr - .02), (x + .008, min(y, yt) + .008, zr + .30), taper=(1, .7), shift=(0, .04))


# ---------------------------------------------------------------- wings
@builder("wing", "lip", "low", "high", "twin")
def wing(m, spec, lv, option):
    w, zr = half(spec), spec["length"][0]
    if deck(spec):
        span = w*.84
        if option == "lip":                # the deck's last few centimetres may tuck under, so step in until there is a deck
            for back in (.04, .08, .12, .16):
                try:
                    sit(m, "accent", 0, span, zr + back, zr + back + .20, .065, 0, sink=.015, inset=(.99, 1))
                    return
                except ValueError:
                    continue
            raise ValueError("no deck for a lip")
        zc = zr + .24
        base = max(top(m, x, zc) for x in (0, span*.5, span*.85))
        lift = {"low": .10, "high": .28, "twin": .26}[option]
    else:                                  # hatchback: on the roof's trailing edge, like the Jammer XT's
        zt = roof_end(spec)
        span = float(carkit.curve(spec["cabin"]["roof"], zt)[0])*.98
        y = top(m, 0, zt + .10)
        if option == "lip":
            m.box("body", "accent", (0, y - .018, zt - .16), (span, y + .012, zt + .12), taper=(1, .6), shift=(0, -.05))
            return
        zc, base = zt - .14, y
        lift = {"low": .05, "high": .16, "twin": .15}[option]
    yb = base + lift
    chord = .24 if option != "low" else .20
    m.box("body", "accent", (0, yb, zc - chord/2), (span, yb + .028, zc + chord/2), taper=(1, .7), shift=(0, -.04))
    if option == "twin" and lv < 2:
        m.box("body", "accent", (0, yb + .05, zc - chord/2 - .07), (span, yb + .07, zc - chord/2 + .07), taper=(1, .6), shift=(0, -.02))
    for x in (span*.42,) if lv < 2 else (0,):     # stems, swept back, reaching down into the deck or roof; one at the far level
        zs = zc + (.08 if deck(spec) else .22)
        foot = top(m, x, zs) - .02
        m.box("body", "black", (x - .012 - (.02 if lv > 1 else 0), foot, zs - .05), (x + .012 + (.02 if lv > 1 else 0), yb + .012, zs + .03),
              shift=(0, zc - zs), mirror=lv < 2)
    if lv < 2 and option != "low":
        tall = .09 if option == "high" else .13
        m.box("body", "accent2", (span, yb - tall*.6, zc - chord/2 - (.08 if option == "twin" else .02)), (span + .018, yb + tall, zc + chord/2 + .02), taper=(1, .85))


# ---------------------------------------------------------------- hoods
@builder("hood", "scoop", "twin", "bulge", "vents", "louvres", "duct")
def hood(m, spec, lv, option):
    z0, z1 = hood_span(spec)
    L = z1 - z0
    if L < .45 and option in ("scoop", "twin"):
        raise ValueError("a scoop needs a longer bonnet")
    if option == "scoop":                  # a raised scoop on the centre line with its mouth to the front
        a, b = z0 + L*.18, z0 + L*.62
        y = top(m, 0, b)
        sit(m, "top", -.16, .16, a, b, .02, .075, inset=(.8, 1), mirror=False)
        if lv < 2:
            m.box("body", "black", (-.125, y + .006, b - .02), (.125, y + .06, b + .004), mirror=False)
    elif option == "twin":                 # two smaller scoops over the engine
        a, b = z0 + L*.15, z0 + L*.50
        y = top(m, .28, b)
        sit(m, "top", .20, .36, a, b, .015, .055, inset=(.8, 1))
        if lv < 2:
            m.box("body", "black", (.215, y + .005, b - .015), (.345, y + .042, b + .003))
    elif option == "bulge":                # a low power dome down the middle
        sit(m, "top", 0, .34, z0 + L*.05, z0 + L*.80, .045, .012, inset=(.75, .6))
    elif option == "vents":                # two heat exits by the front wings
        if lv > 1:
            return
        for k in range(3 if lv == 0 else 1):
            z = z0 + L*((.45 + .11*k) if L >= .45 else (.25 + .25*k))
            y = top(m, .52, z)
            m.box("body", "black", (.42, y - .01, z - .03), (.62, y + .013, z + .03), taper=(.95, .25), shift=(0, -.02))
    elif option == "louvres":              # rows of slats behind the engine
        if lv > 1:
            return
        rows = (4 if lv == 0 else 2) if L >= .45 else 2
        for k in range(rows):
            z = z0 + L*(.12 + (.12 if L >= .45 else .40)*k)
            y = top(m, .30, z)
            m.box("body", "black", (.14, y - .01, z - .035), (.44, y + .014, z + .035), taper=(.96, .2), shift=(0, -.03))
    elif option == "duct":                 # a flush intake: a dark wedge that widens to the back
        sit(m, "black", -.14, .14, z0 + L*.15, z0 + L*.55, .006, .006, sink=.012, inset=(1, .35), mirror=False)


# ---------------------------------------------------------------- mirrors and exhausts
@builder("mirrors", "sport")
def mirrors(m, spec, lv, option):
    if lv > 1:
        return
    zb = max(p[0] for p in spec["cabin"]["pillars"])       # the windscreen pillar, at the belt
    z = zb - .26
    y = float(line(spec, "belt", z)[1]) + .02
    x = m.surface("right", z, y)[0]
    m.tube("body", "black", (x - .03, y, z), (x + .09, y + .045, z - .02), .012, 4)
    m.box("body", "accent2", (x + .06, y + .02, z - .075), (x + .16, y + .095, z + .015), taper=(.85, .7), shift=(-.01, -.02))


@builder("exhaust", "sport", "twin")
def exhaust(m, spec, lv, option):
    if lv > 1:
        return
    zr = spec["length"][0]
    tips = [(.40, False)] if option == "sport" else [(.30, True)]
    r = .058 if option == "sport" else .045
    for x, mirror in tips:
        u = m.under(x, zr + .12)
        if u is None:
            raise ValueError("no floor at the tail")
        y = u - r + .014
        m.tube("body", "metal", (x, y, zr + .14), (x, y, zr - .07), r, 10 if lv == 0 else 6, mirror=mirror)
        m.disc("body", "black", (x, y, zr - .071), r*.8, (0, 0, -1), 10 if lv == 0 else 6, mirror=mirror)


@builder("cage", "full")
def cage(m, spec, lv, option):
    """Tubes inside the cabin, in the cabin's grey, joining the hoop behind the seats that every car already has."""
    if lv > 0:
        return
    g = spec["cabin"]
    roof = lambda z: carkit.curve(g["roof"], z)
    belt = lambda z: line(spec, "belt", z)
    front = max(g["pillars"])                      # (z at the belt, z at the roof) of the windscreen pillar
    zh = g.get("seat_z", -.22) - .42                # where the hoop stands
    zf = front[1] - .06
    corner = lambda z: np.array((float(roof(z)[0])*.86, float(roof(z)[1]) - .07, z))
    dash = np.array((float(belt(front[0] - .12)[0])*.84, float(belt(front[0] - .12)[1]) - .06, front[0] - .12))
    low = np.array((float(belt(zh)[0])*.86, float(belt(zh)[1]) - .30, zh))
    mid = np.array((float(belt(zf - .2)[0])*.86, float(belt(zf - .2)[1]) - .12, (zh + front[0])/2))
    for a, b in ((corner(zh), corner(zf)), (corner(zf), dash), (low, mid), (mid, dash)):
        m.tube("interior", "trim", a, b, .018, 5, ends=False)
    m.tube("interior", "trim", corner(zf), corner(zf)*(-1, 1, 1), .018, 5, mirror=False, ends=False)
