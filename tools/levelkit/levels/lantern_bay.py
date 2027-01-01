"""Lantern Bay: out of a shopping street, up onto a raised expressway between towers, through a tunnel and back to the street."""
SPEC = dict(
    name="lantern_bay", title="Lantern Bay", seed=21, place="city",
    width=[(0, 9.0), (330, 9.4), (1560, 9.0)],
    line=[
        ("straight", 110), ("right", 60, 70), ("straight", 90), ("left", 90, 45), ("straight", 80), ("right", 150, 50), ("left", 110, 80),
        ("straight", 70), ("right", 80, 95), ("straight", 120), ("left", 130, 60), ("straight", 120), ("right", 170, 50), ("straight", 90),
        ("left", 42, 88), ("straight", 140), ("right", 55, 60), ("straight", 90),
    ],
    # Height above the street. Above 4.5 the road stands on piers, below 0 it runs in a cutting.
    heights=[(0, 0), (310, 0), (480, 10), (720, 12.5), (960, 10), (1130, 0), (1250, -7.6), (1440, -7.6), (1560, 0), (1900, 0)],
    surface=[(0, "Tarmac"), (1262, "Tunnel"), (1430, "Tarmac")],
    left=[(0, "street"), (306, "parapet"), (560, "twin"), (900, "fence"), (1010, "parapet"), (1126, "cutting"), (1562, "street")],
    right=[(0, "street"), (306, "parapet"), (500, "railing"), (660, "parapet"), (860, "panel"), (1010, "parapet"), (1126, "cutting"), (1562, "street")],
    trees=.8, mix=dict(broadleaf=1),
    sun=(46, 200),
    checkpoints=[640, 1240],
    crossings=[150, 1690],
    route_signs=[(290, "港|Harbour", "市場通り|Market St"), (900, "海底トンネル|Undersea Tunnel", "東埠頭|East Quay"), (1540, "旧市街|Old Town", "駅|Station")],
    lamps=30,
    # Streets, a car park, a driveway and a ramp open off the road, each closed a little way in.
    spurs=[
        dict(kind="side_street", at=62, side="left", barrier="forcefield"),
        dict(kind="parking", at=84, side="right"),
        dict(kind="crossroads", at=228),
        dict(kind="off_ramp", at=600, side="right", angle=10, length=150, rise=-6, block=62),
        dict(kind="side_street", at=1642, side="right", barrier="forcefield", angle=80),
        dict(kind="driveway", at=1664, side="left"),
        dict(kind="side_street", at=1824, side="left", barrier="fence", width=6),
    ],
    buildings=dict(height=22, towers=.07, density=[(0, .95), (330, .86), (1560, .95)]),
    palette=dict(
        road=dict(Tarmac=(58, 58, 61), Tunnel=(84, 82, 80)), shoulder=(120, 118, 112), concrete=(160, 158, 152), bark=(98, 82, 66), rail=(186, 190, 192),
        leaf=dict(broadleaf=((26, 54, 24), (120, 152, 66))),
        sky=(78, 132, 192), haze=(190, 204, 214), cloud=(250, 250, 250), clouds=.40, fog=.0006, shadow=.62,
    ),
)
