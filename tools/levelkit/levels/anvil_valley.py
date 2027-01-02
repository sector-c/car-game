"""Anvil Valley: a 2.3 km circuit on the floor of a granite valley. Up the meadow with the great rock ahead, dirt through the old pines, and home under the walls."""
SPEC = dict(
    name="anvil_valley", title="Anvil Valley", brand="ANVIL VALLEY", seed=52, loop=True, place="alpine", region="sierra", heading=352,
    # Through a split rock into the long hairpin, and wide out of it. A bridge on the climb, a gap between boulders in the pines, and a wide last corner.
    width=[(0, 14), (130, 12), (878, 8), (985, 14), (1095, 12), (1210, 10.5), (1690, 7.5), (1796, 10.5), (1900, 12), (2212, 14)],
    bridges=[dict(at=1162, width=8, depth=6)],
    line=[
        # north up the meadow, the rock straight ahead
        ("straight", 190), ("right", 200, 30), ("straight", 90), ("left", 150, 52), ("straight", 150), ("right", 70, 64), ("left", 62, 48), ("straight", 170),
        # round the top of the valley
        ("right", 60, 84), ("left", 48, 52), ("straight", 50), ("right", 30, 142),
        # dirt through the old pines
        ("straight", 130), ("left", 105, 42), ("right", 72, 78), ("straight", 90), ("left", 62, 62), ("right", 150, 46), ("straight", 150),
        # tarmac again, and home along the foot of the wall
        ("left", 46, 52), ("right", 56, 82), ("straight", 110), ("right", 42, 86), ("left", 60, 42), ("straight", 60), ("right", 45, 86),
    ],
    heights=[(0, 0), (400, 3), (870, 9), (1080, 18), (1310, 31), (1560, 24), (1850, 10), (2100, 3), (2268, 0)],
    surface=[(0, "Tarmac"), (1346, "Dirt"), (1948, "Tarmac")],
    left=[(0, "alp"), (190, "verge"), (360, "alp"), (440, "bank"), (540, "verge"), (620, "alp"), (700, "rock"), (770, "runoff"), (872, "rock"), (958, "runoff"), (1120, "rail"), (1260, "runoff"), (1360, "verge"),
          (1500, "bank"), (1600, "verge"), (1700, "rock"), (1786, "runoff"), (1880, "rail"), (1990, "runoff"), (2130, "drop"), (2200, "alp")],
    right=[(0, "verge"), (230, "bank"), (340, "runoff"), (420, "alp"), (600, "runoff"), (680, "verge"), (800, "bank"), (900, "rock"), (1000, "bank"), (1140, "verge"), (1230, "rock"), (1300, "verge"), (1420, "runoff"),
           (1510, "verge"), (1700, "rock"), (1790, "verge"), (1980, "bank"), (2080, "verge")],
    trees=1.0, plants=.8, rolling=.35, fast=True, margin=190, hills=.6, event=True, boulders=5,
    rim=[(0, 70), (60, 150), (90, 190), (150, 90), (180, 40), (215, 60), (270, 150), (320, 100)],
    peaks=[(28, 3300, 1100, 1900), (62, 2700, 900, 1500), (105, 2600, 950, 1500), (150, 3600, 900, 1700), (215, 3800, 1000, 1800), (262, 2700, 900, 1500), (305, 2900, 1050, 1600), (340, 4200, 1200, 1900)],
    # the first one is the landmark that the roads aim at
    cliffs=[
        dict(bearing=356, far=1800, width=1000, depth=800, height=980, face=168),
        dict(bearing=40, far=1650, width=760, depth=620, height=640, face=235),
        dict(bearing=84, far=1350, width=900, depth=600, height=620, face=262),
        dict(bearing=303, far=1500, width=820, depth=600, height=600, face=118),
        dict(bearing=262, far=1400, width=700, depth=520, height=520, face=95),
        dict(bearing=186, far=2100, width=900, depth=760, height=760, face=20),
    ],
    sun=(38, 152), checkpoints=[800, 1430, 1870],
    spurs=[dict(kind="farm_gate", at=300, side="left"), dict(kind="spectator_lane", at=640, side="left"), dict(kind="highway", at=1318, side="left", bend=30, rise=5), dict(kind="track_entrance", at=1650, side="left"),
           dict(kind="highway", at=1990, side="left", joins=True)],
    cabins=[(150, 25), (186, -27), (404, 27), (1290, -27), (1480, -26), (1950, 26), (2010, 27), (2150, -30)], lodges=[(250, -44), (500, 44)],
    palette={},
)
