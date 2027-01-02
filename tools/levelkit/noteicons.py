"""python3 noteicons.py [OUTDIR]: draws the co-driver's icons as SVG files, into the level kit's pace_notes folder unless told otherwise.

The system of calls is the usual one in rallying. The drawings are our own."""
import math
import os
import sys

from pacenotes import COLORS

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../godot/addons/level_kit/pace_notes")
AMBER, RED, WHITE, WATER = "#f79327", "#f2455a", "#f4efe4", "#58c8f0"
# degrees the arrow turns, and the radius it turns with
ARROWS = {"6": (20, 90), "5": (36, 56), "4": (52, 38), "3": (68, 26), "2": (84, 16), "1": (104, 9), "hairpin": (180, 17), "square": (90, 0), "acute": (143, 0)}
PAINT = {**{str(k): v for k, v in COLORS.items()}, "square": "#f2672e", "hairpin": "#f2503a", "acute": "#ee3350"}
# letters and digits as strokes in a box 2 wide and 3 high
GLYPHS = {
    "1": "M.4 .6L1.1 0V3", "2": "M.1 .8C.1 -.3 1.9 -.3 1.9 .85C1.9 1.6 .6 2 .1 3H2", "3": "M.1 .4C.6 -.2 1.8 -.1 1.8 .75C1.8 1.4 1.2 1.45 .8 1.45C1.3 1.45 2 1.6 2 2.25C2 3.2 .5 3.2 0 2.5",
    "4": "M1.5 3V0L0 2.1H2", "5": "M1.8 0H.4L.2 1.35C.8 .95 2 1 2 2C2 3.2 .6 3.2 0 2.6", "6": "M1.7 .1C.6 .2 .1 1.2 .1 2.1C.1 3.3 1.95 3.3 1.95 2.1C1.95 1 .5 .9 .1 2",
    "H": "M.1 0V3M1.9 0V3M.1 1.5H1.9", "P": "M.1 3V0H1.1C2.2 0 2.2 1.7 1.1 1.7H.1", "S": "M1.9 .5C1.5 -.3 .1 -.2 .1 .75C.1 1.7 1.9 1.3 1.9 2.3C1.9 3.3 .3 3.2 0 2.4",
    "Q": "M1 0C-.3 0 -.3 3 1 3C2.3 3 2.3 0 1 0M1.2 2.1L2 3.1", "A": "M0 3L1 0L2 3M.4 2H1.6", "C": "M1.9 .6C1.4 -.3 .1 -.2 .1 1.5C.1 3.2 1.4 3.3 1.9 2.4", "D": "M.1 0V3H.8C2.3 3 2.3 0 .8 0Z",
}


def stroke(d, color, width, more=""):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"{more}/>'


def text(word, x, y, size, color, width):
    """Strokes do not scale with the letters, so their width is given in the letters' own units."""
    return "".join(stroke(GLYPHS[c], color, round(width/size, 3), f' transform="translate({x + i*size*2.9:.1f} {y}) scale({size})"') for i, c in enumerate(word))


def disc(color):
    return f'<circle cx="64" cy="64" r="58" fill="#11151a" fill-opacity=".86" stroke="{color}" stroke-width="7"/>'


def path(points):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)


def arrow(kind):
    """The shaft of a right turn and its head, moved to the middle of the disc."""
    angle, radius = ARROWS[kind]
    stem = {"hairpin": 42, "square": 46, "acute": 62}.get(kind, max(12, 44 - radius*.5))
    tail = {"hairpin": 22, "square": 34, "acute": 52}.get(kind, 30 if radius < 50 else 14)
    P = [(0, 0), (0, -stem)]
    steps = max(1, angle//6)
    for i in range(1, steps + 1) if radius else []:
        a = math.radians(angle*i/steps)
        P.append((radius*(1 - math.cos(a)), -stem - radius*math.sin(a)))
    a = math.radians(angle)
    way = (math.sin(a), -math.cos(a))
    tip = (P[-1][0] + way[0]*tail, P[-1][1] + way[1]*tail)
    P.append(tip)
    head = [(tip[0] - 20*math.sin(a + s), tip[1] + 20*math.cos(a + s)) for s in (-.62, .62)]
    every = P + head
    xs, ys = [p[0] for p in every], [p[1] for p in every]
    dx, dy = 64 - (min(xs) + max(xs))/2, 64 - (min(ys) + max(ys))/2
    dx -= 7 if kind in "123456" else 8
    move = lambda Q: [(x + dx, y + dy) for x, y in Q]
    return move(P), move([head[0], tip, head[1]])


def corner(side, kind):
    color = PAINT[kind]
    shaft, head = arrow(kind)
    if side == "left":
        shaft, head = ([(128 - x, y) for x, y in Q] for Q in (shaft, head))
    label = {"hairpin": "HP", "square": "SQ", "acute": "AC"}.get(kind, kind)
    wide = (len(label)*2.9 - .9)*6.4
    x = 101 - wide if side == "right" else 27
    return disc(color) + stroke(path(shaft), color, 10) + stroke(path(head), color, 10) + text(label, x, 82, 6.4, WHITE, 4.6)


def edge(d, color, width):
    """Free-standing signs get a dark outline, so they show against snow and sky."""
    return stroke(d, "#11151a", width + 9, ' stroke-opacity=".86"') + stroke(d, color, width)


def icons():
    out = {f"{side}_{kind}": corner(side, kind) for side in ("left", "right") for kind in ARROWS}
    wave = lambda y: f"M30 {y}q8.5 -9 17 0t17 0t17 0t17 0"
    out.update(
        narrow=edge("M24 108C42 84 48 54 49 20M104 108C86 84 80 54 79 20", AMBER, 11),
        widen=edge("M24 20C42 44 48 74 49 108M104 20C86 44 80 74 79 108", "#85d454", 11),
        jump=disc(AMBER) + stroke("M22 84H40L66 58M84 84H106", AMBER, 10) + stroke("M56 42L82 32M70 24L84 31L77 45", WHITE, 7),
        bump=disc(AMBER) + stroke("M20 78H34C48 78 52 46 64 46S80 78 94 78H108", AMBER, 10),
        dip=disc(AMBER) + stroke("M20 50H34C48 50 52 82 64 82S80 50 94 50H108", AMBER, 10),
        water=disc(WATER) + "".join(stroke(wave(y), WATER, 8) for y in (46, 66, 86)),
        caution=disc(RED) + stroke("M64 30V72", RED, 13) + f'<circle cx="64" cy="94" r="8" fill="{RED}"/>',
        dont_cut=disc(RED) + text("DC", 32, 41, 14.5, RED, 11),
        opens=edge("M84 22L44 64L84 106", WHITE, 12),
        tightens=edge("M44 22L84 64L44 106", WHITE, 12),
        opens_tightens=edge("M50 26L16 64L50 102M78 26L112 64L78 102", WHITE, 11),
        finish=disc(WHITE) + "".join(f'<rect x="{34 + 15*i}" y="{34 + 15*j}" width="15" height="15" fill="{WHITE if (i + j) % 2 else "#11151a"}"/>' for i in range(4) for j in range(4)),
        **{"and": edge("M64 44V84M44 64H84", WHITE, 11)},
    )
    return out


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else OUT
    os.makedirs(folder, exist_ok=True)
    for name, body in icons().items():
        with open(os.path.join(folder, name + ".svg"), "w") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">{body}</svg>\n')


if __name__ == "__main__":
    main()
