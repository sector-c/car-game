"""Lantern Bay: out of a shopping street, up onto a raised expressway between towers, through a tunnel and back to the street."""
REAL = ["danchi", "walkway", "hotel", "square", "blue_bands", "steel_bands"]                # cut from photos of buildings in Japan: three times as common as the rest
REST = ["mansion_white", "mansion_beige", "mansion_brown", "gallery", "stucco", "siding", "pencil", "striped", "metal", "cast", "bank", "stone_grid", "bands_dark", "bands_grey",
        "curtain", "louvres", "glass", "ribbon", "office", "fins", "piers", "flats", "punched", "brick"]
SPEC = dict(
    name="lantern_bay", title="Lantern Bay", seed=21, place="city",
    # Three lanes over the roofs, a low tight tunnel, a wide way out of it, and a squeeze between concrete blocks in the old town.
    width=[(0, 12.6), (300, 9.4), (590, 13), (880, 9.4), (1242, 7.5), (1450, 9.6), (1536, 13), (1712, 8), (1806, 13)],
    lanes=[(0, 3), (306, 2), (590, 3), (880, 2), (1536, 3), (1712, 2), (1806, 3)],
    line=[
        ("straight", 110), ("right", 60, 70), ("straight", 90), ("left", 90, 45), ("straight", 80), ("right", 150, 50), ("left", 110, 80),
        ("straight", 70), ("right", 80, 95), ("straight", 120), ("left", 130, 60), ("straight", 120), ("right", 170, 50), ("straight", 90),
        ("left", 42, 88), ("straight", 140), ("right", 55, 60), ("straight", 90),
    ],
    # Height above the street. Above 4.5 the road stands on piers, below 0 it runs in a cutting.
    heights=[(0, 0), (310, 0), (480, 10), (720, 12.5), (960, 10), (1130, 0), (1250, -7.6), (1436, -7.6), (1544, 0), (1900, 0)],
    surface=[(0, "Tarmac"), (1262, "Tunnel"), (1430, "Tarmac")],
    left=[(0, "event"), (306, "parapet"), (500, "railing"), (660, "parapet"), (860, "panel"), (1010, "parapet"), (1126, "cutting"), (1572, "street"), (1716, "event"), (1804, "street")],
    right=[(0, "event"), (306, "parapet"), (560, "twin"), (900, "fence"), (1010, "parapet"), (1126, "cutting"), (1572, "street"), (1716, "event"), (1804, "street")],
    setback=dict(left=[(0, 0), (1690, 24)], right=[(0, 26), (215, 0)]),           # a park on one side, a wall of buildings on the other
    trees=.95, tree_gap=8, mix=dict(broadleaf=1), grip=70,
    overheads=[dict(kind="footbridge", at=188), dict(kind="viaduct", at=276, angle=62), dict(kind="viaduct", at=806, angle=48), dict(kind="footbridge", at=1752)],
    sun=(46, 200),
    checkpoints=[640, 1240],
    crossings=[150, 1690],
    route_signs=[(290, "港|Harbour", "市場通り|Market St"), (900, "海底トンネル|Undersea Tunnel", "東埠頭|East Quay"), (1540, "旧市街|Old Town", "駅|Station")],
    lamps=24,
    # Streets, a car park, a driveway and a ramp open off the road, each closed a little way in.
    spurs=[
        dict(kind="side_street", at=62, side="left", barrier="forcefield"),
        dict(kind="parking", at=84, side="right"),
        dict(kind="crossroads", at=228),
        dict(kind="off_ramp", at=480, side="left", angle=10, length=150, rise=-6, block=62),
        dict(kind="side_street", at=1642, side="right", barrier="forcefield", angle=80),
        dict(kind="driveway", at=1664, side="left"),
        dict(kind="side_street", at=1824, side="left", barrier="fence", width=6),
    ],
    buildings=dict(styles=REAL*3 + REST, height=22, towers=.07, density=[(0, .95), (330, .86), (1560, .95)], walls=dict(punched=(158, 152, 142), fins=(152, 150, 144), piers=(138, 130, 122), brick=(132, 104, 90))),
    palette=dict(
        road=dict(Tarmac=(50, 50, 50), Tunnel=(84, 82, 80)), shoulder=(120, 118, 112), concrete=(160, 158, 152), bark=(98, 82, 66), rail=(186, 190, 192),
        leaf=dict(broadleaf=((22, 38, 16), (92, 108, 50))),
        sky=(78, 132, 192), haze=(190, 204, 214), cloud=(250, 250, 250), clouds=.40, fog=.0006, shadow=.62,
    ),
)
