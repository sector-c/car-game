"""Co-driver calls, worked out from the finished road.

Corners count from 6, hardly a bend, to 1, very tight. Hairpin, square and acute stand apart from the numbers. Other
calls: narrows, widens, jump, bump, dip, water, caution, don't cut, opens, tightens and finish."""
import math

import numpy as np

from route import STEP, smooth

# A corner gets the first number whose radius it stays under, in metres.
GRADES = ((20, 1), (32, 2), (46, 3), (66, 4), (105, 5), (math.inf, 6))
COLORS = {1: "#f2672e", 2: "#f79327", 3: "#f9bf2c", 4: "#d3d936", 5: "#85d454", 6: "#3ecf9a"}
SPECIAL = {"hairpin": "HP", "square": "SQ", "acute": "AC"}
WORDS = {"narrow": "narrows", "widen": "widens", "jump": "jump", "bump": "bump", "dip": "dip", "water": "water", "caution": "caution",
         "dont_cut": "don't cut", "opens": "opens", "tightens": "tightens", "opens_tightens": "opens and tightens", "finish": "finish"}
ADDED = ("narrow", "widen", "jump", "bump", "dip", "water", "caution", "dont_cut")       # what a level file may add with `notes`
LINKED = 25          # metres between two calls, below which they are read as one: "left 4 and right 3"


def turn(c):
    """Hairpin, square or acute, or None for a corner that goes by its number."""
    if c["degrees"] >= 100 and c["radius"] < 14:
        return "acute"
    if c["degrees"] >= 140 and c["radius"] < 32:
        return "hairpin"
    if 75 <= c["degrees"] <= 105 and c["radius"] < 28:
        return "square"
    return None


def runs(sign):
    """(from, to, sign) for each stretch of samples where sign stays the same and is not 0."""
    edges = np.concatenate([[0], np.flatnonzero(np.diff(sign)) + 1, [len(sign)]])
    return [(int(a), int(b), int(sign[a])) for a, b in zip(edges[:-1], edges[1:]) if sign[a]]


def widths(route):
    """Where the road becomes at least 8% and 0.75 m wider or narrower."""
    w = np.round(route.width, 3)
    for a, b, sign in runs(np.sign(np.diff(w)) if route.n > 1 else np.zeros(1)):
        if abs(w[b] - w[a]) >= max(.75, .08*max(w[a], w[b])):
            yield "widen" if sign > 0 else "narrow", a, b


def humps(route):
    """Where the slope changes by at least 8% within a short distance. A car leaves the ground at 145 km/h over a radius of 165 m."""
    slope = smooth(route.grade, 16, route.loop)
    bend = np.gradient(slope, STEP)
    for a, b, sign in runs(np.where(abs(bend) > .0015, np.sign(bend), 0)):
        radius = 1/abs(bend[a:b]).max()
        if abs(slope[b - 1] - slope[a]) >= .08 and radius < 450:
            yield "dip" if sign > 0 else "jump" if radius < 165 else "bump", a, b - 1


def hidden(route, c, stop):
    """True when the inside of a corner is open where it begins, and something solid stands at the road's edge farther round."""
    i, j = int(c["start"]/STEP), int(c["end"]/STEP)
    first = max(2, (j - i)//4)
    side = stop[c["side"]][i:j + 1]
    return len(side) > first and side[:first].min() > 2.5 and side[first:].min() < 1


def pace_notes(route, surface=None, stop=None, finish=None, extra=()):
    """One note per call, in driving order.

    surface: its name per sample. stop: for each side, metres from the road's edge to what stops the car, per sample.
    finish: distance of the line. extra: (distance, name) for calls that the road does not show by itself.
    Each note has `icons`, what to draw in order, and `call`, the same in words. `at` and `end` are where it applies."""
    out = []
    for c in route.corners():
        grade, kind = next(g for r, g in GRADES if c["radius"] < r), turn(c)
        grade = 1 if kind else grade
        out.append(dict(kind="turn", at=c["start"], end=c["end"], grade=grade, side=c["side"], radius=c["radius"], degrees=c["degrees"],
                        icons=[f"{c['side']}_{kind or grade}"], words=[f"{kind} {c['side']}" if kind else f"{c['side']} {grade}"]))
        if c["end"] - c["start"] > 90:
            out[-1]["words"].append("long")
        if c["shape"] != "even":
            out[-1]["icons"].append(c["shape"])
        if stop and hidden(route, c, stop):
            out[-1]["icons"].append("dont_cut")
    corners = list(out)

    def add(kind, at, end):
        out.append(dict(kind=kind, at=float(at), end=float(end), grade=6, side="", radius=0.0, degrees=0, icons=[kind], words=[]))
    for f in (widths, humps):
        for kind, a, b in f(route):
            add(kind, a*STEP, b*STEP)
    for a, b, _ in runs(np.array([str(s).startswith("Water") for s in surface], int)) if surface is not None else []:
        add("water", a*STEP, (b - 1)*STEP)
    for c in corners:                                     # a slow corner that hides behind a hump
        if c["grade"] <= 3 and any(n["kind"] in ("jump", "bump") and -40 < c["at"] - n["end"] < 60 and n["at"] < c["at"] for n in out):
            c["icons"].append("caution")
    for at, kind in extra:                                # caution and don't cut belong to the corner they are in or just before
        c = next((c for c in corners if at - 1 <= c["end"] and c["at"] <= at + 30), None) if kind in ("caution", "dont_cut") else None
        if c and kind not in c["icons"]:
            c["icons"].append(kind)
        elif not c:
            add(kind, at, at + 10)
    if finish is not None:
        add("finish", finish, finish + 10)
    out.sort(key=lambda n: n["at"])
    last = 0.0
    for i, n in enumerate(out):
        gap = max(0.0, n["at"] - last)
        words = [" ".join(n.pop("words")), *(WORDS[k] for k in n["icons"] if k in WORDS)]
        n.update(call=", ".join(filter(None, words)), gap=int(round(gap/10)*10), into=i > 0 and gap < LINKED and n["kind"] != "finish")
        last = max(last, n["end"])
    return out


def short(note):
    """What the map writes next to a note, and its colour."""
    name = note["icons"][0]
    if note["kind"] == "turn":
        kind = name.split("_")[1]
        return SPECIAL.get(kind, kind), COLORS[note["grade"]]
    return WORDS[name], "#dfe3e8"
