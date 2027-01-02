"""Tamarack Fork: a 2.4 km stage. It starts on a highway and leaves it for gravel, splits into a ridge road and a dirt shortcut, and comes home on the highway."""
from sketch import look, road

SPEC = dict(
    look("anvil_valley"), **road("tamarack_fork"),         # the road, its side route, the highway and the side roads are in sketches/tamarack_fork.json
    name="tamarack_fork", title="Tamarack Fork", brand="TAMARACK FORK", seed=73,
    # Corners: 218 right 60 m, 408 right 89 m, 530 left 78 m, 698 left 78 m, 866 right 90 m, 1066 right 70 m, 1286 left 91 m, 1476 left 90 m, 1724 right 79 m, 1932 left 88 m, 2074 right 88 m, 2204 right 89 m
    left=[(0, "alp"), (90, "verge"), (330, "rail"), (500, "bank"), (590, "rail"), (680, "rock"), (790, "bank"), (850, "rail"), (1010, "verge"), (1050, "rail"), (1170, "verge"), (1270, "bank"), (1380, "verge"), (1470, "rock"), (1600, "verge"),
          (1830, "alp"), (1920, "bank"), (2050, "runoff"), (2190, "rail"), (2280, "verge")],
    right=[(0, "verge"), (200, "bank"), (310, "alp"), (400, "rock"), (500, "verge"), (700, "bank"), (850, "rock"), (960, "bank"), (1060, "rock"), (1150, "verge"), (1290, "runoff"), (1380, "verge"), (1480, "rail"), (1600, "runoff"),
           (1720, "bank"), (1820, "verge"), (1930, "runoff"), (2070, "rock"), (2150, "alp"), (2280, "verge")],
    trees=1.0, fast=True, margin=190, hills=.6,
    cliffs=[
        dict(bearing=4, far=1900, width=1100, depth=800, height=900, face=176),
        dict(bearing=66, far=1700, width=800, depth=620, height=620, face=240),
        dict(bearing=118, far=1900, width=900, depth=650, height=700, face=290),
        dict(bearing=300, far=1500, width=760, depth=600, height=560, face=120),
    ],
    checkpoints=[640, 1500, 1900],
    cabins=[(140, -26), (1560, 27), (2260, 28)],
)
