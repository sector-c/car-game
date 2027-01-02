"""Heron Gap: a climb through a squeeze into a wide hairpin, a loose ridge, and a pair of tight bends on the way down.

Its road was drawn in the course editor (tools/sketchpad). Change it there, save it over sketches/heron_gap.json and build again."""
from sketch import look, road

SPEC = dict(
    look("cedar_pass"), **road("heron_gap"),
    name="heron_gap", title="Heron Gap", seed=75,
    # 2364 m. Corners: 142 right 122 m, 290 right 70 m, 454 left 46 m, 574 left 60 m, 688 right 60 m, 806 right 22 m, 944 right 89 m, 1072 left 40 m, 1192 right 50 m, 1304 right 35 m, 1442 left 59 m, 1566 right 24 m, 1686 left 24 m, 1782 left 111 m, 1910 right 79 m, 2060 right 30 m, 2202 right 58 m
    # Rock closes in on both sides of the squeeze at 520 to 750 m, then the hairpin at 806 opens out.
    left=[(0, "verge"), (122, "rail"), (223, "verge"), (270, "rail"), (377, "verge"), (434, "bank"), (540, "rock"), (668, "rail"), (875, "verge"), (924, "rail"), (1052, "bank"), (1172, "rail"), (1422, "bank"), (1546, "rail"), (1666, "rock"), (1760, "verge"), (1890, "rail"), (2133, "verge"), (2182, "rail"), (2260, "verge")],
    right=[(0, "verge"), (122, "bank"), (223, "verge"), (270, "bank"), (377, "verge"), (434, "rail"), (540, "rock"), (740, "wall"), (875, "verge"), (924, "bank"), (1052, "rail"), (1172, "verge"), (1290, "rock"), (1422, "rail"), (1546, "rock"), (1666, "rail"), (1890, "bank"), (2133, "verge"), (2182, "bank"), (2260, "verge")],
    trees=dict(left=[(0, .5), (434, 1), (1100, .4), (1500, 1), (2130, .5)], right=[(0, .7), (434, 1), (1100, .35), (1500, 1), (2130, .5)]),
    spurs=[dict(kind="farm_gate", at=60, side="left"), dict(kind="track_entrance", at=900, side="right"), dict(kind="spectator_lane", at=1235, side="right"), dict(kind="farm_gate", at=2160, side="left")],
    checkpoints=[830, 1610],
)
