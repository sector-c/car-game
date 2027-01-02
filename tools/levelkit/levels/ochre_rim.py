"""Ochre Rim: a 2.3 km dirt circuit. Fast along the canyon's edge with nothing but a low wall beside you, and back through the junipers."""
SPEC = dict(
    name="ochre_rim", title="Ochre Rim", brand="OCHRE RIM", seed=61, loop=True, place="alpine", region="desert", heading=80,
    # Gaps between rock and the rim's low wall, open bends after them, a bridge over a dry wash, and a wide last corner onto the start.
    width=[(0, 13.5), (130, 11), (262, 7.5), (350, 11), (590, 14), (705, 11), (985, 8), (1080, 14), (1220, 11), (2178, 13.5)],
    bridges=[dict(at=1690, length=24, depth=4.5)],
    line=[
        # east along the rim, in and out of its bays
        ("straight", 180), ("left", 110, 44), ("right", 80, 78), ("straight", 90), ("left", 70, 70), ("straight", 60), ("right", 95, 62), ("straight", 130), ("left", 60, 52), ("right", 48, 88),
        ("straight", 120), ("left", 130, 40), ("right", 60, 68),
        # away from the edge, and back through the junipers
        ("left", 64, 36), ("right", 54, 44), ("right", 36, 92), ("straight", 40), ("right", 62, 40), ("left", 58, 44), ("straight", 30), ("right", 90, 38), ("left", 60, 66), ("right", 75, 72), ("straight", 130), ("left", 90, 50), ("right", 120, 44), ("straight", 120), ("left", 58, 60), ("right", 50, 76),
        ("straight", 90), ("right", 44, 96), ("straight", 60), ("right", 70, 24),
    ],
    heights=[(0, 0), (500, 4), (900, 1), (1300, 6), (1700, 2), (2200, 0)],
    surface=[(0, "Dirt")],
    left=[(0, "drop"), (366, "verge"), (420, "drop"), (800, "rail"), (980, "drop"), (1350, "runoff"), (1500, "verge"), (1750, "alp"), (1950, "verge"), (2080, "rail"), (2150, "drop")],
    right=[(0, "verge"), (260, "rock"), (360, "verge"), (620, "bank"), (760, "verge"), (1000, "rock"), (1120, "verge"), (1500, "verge"), (1700, "runoff"), (1800, "verge"), (2050, "bank"), (2150, "verge")],
    trees=.5, plants=1.0, rolling=.3, fast=True, margin=190, hills=.25, event=True, boulders=12,
    canyon=dict(bearing=350, at=30, width=4700, depth=950),
    mesas=[dict(bearing=78, far=1500, width=900, height=150), dict(bearing=120, far=2300, width=1500, height=210), dict(bearing=188, far=1700, width=1100, height=170), dict(bearing=262, far=1900, width=1000, height=190)],
    sun=(33, 235), checkpoints=[700, 1400, 2050],
    spurs=[dict(kind="service_path", at=930, side="left"), dict(kind="track_entrance", at=1560, side="left"), dict(kind="spectator_lane", at=1880, side="right")],
    palette={},
)
