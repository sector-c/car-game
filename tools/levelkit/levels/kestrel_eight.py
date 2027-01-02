"""Kestrel Eight: a figure of eight. A fast banked bowl climbs and crosses over its own start on a concrete bridge, then drops into a loose, tight loop.

Its road was drawn in the course editor (tools/sketchpad), and shows the two things that need no key in this file: a road over itself, and banked corners."""
from sketch import look, road

SPEC = dict(
    look("anvil_valley"), **road("kestrel_eight"),
    name="kestrel_eight", title="Kestrel Eight", seed=29, sun=(36, 205),
    # 2504 m, passes under itself at 302 and over at 1307. Banked: the bowl from 408 to 1136, 20 to 24 degrees.
    left=[(0, "verge"), (200, "bank"), (345, "verge"), (420, "runoff"), (560, "bank"), (680, "runoff"), (860, "bank"), (1000, "verge"), (1060, "bank"), (1150, "rail"), (1395, "verge"), (1486, "bank"),
          (1600, "rock"), (1690, "rail"), (1890, "rock"), (2010, "verge"), (2075, "rail"), (2180, "bank"), (2242, "rail"), (2460, "verge")],
    right=[(0, "verge"), (110, "runoff"), (210, "rail"), (400, "wall"), (700, "rail"), (960, "rock"), (1150, "rail"), (1486, "rail"), (1600, "bank"), (1690, "rock"), (1830, "bank"), (1930, "rail"), (2070, "rock"), (2170, "verge"),
           (2240, "bank"), (2370, "runoff"), (2470, "verge")],
    trees=.9, plants=.9, checkpoints=[860, 1650],
)
