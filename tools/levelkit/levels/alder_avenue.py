"""Alder Avenue: up a one way avenue of lofts, past brownstones, along a park, through the bright boards of Mercer Way and back down between towers."""
AVENUE, MARKET, TOWERS, BACK = range(92, 420, 80), range(1290, 1500, 80), range(1640, 1800, 80), range(2130, 2300, 80)
SPEC = dict(
    name="alder_avenue", title="Alder Avenue", seed=34, place="city", country="us", district="grid",
    line=[
        ("straight", 470), ("right", 24, 90), ("straight", 215), ("left", 24, 90),
        ("straight", 110), ("left", 260, 14), ("straight", 50), ("right", 240, 20), ("straight", 90), ("right", 70, 42), ("straight", 290),
        ("left", 46, 48), ("straight", 240), ("right", 22, 90), ("straight", 190), ("right", 26, 90), ("straight", 340),
    ],
    heights=[(0, 0), (2600, 0)],
    width=[(0, 16), (478, 10.4), (745, 13.2), (1170, 15), (1570, 16), (1860, 10.4), (2090, 15)],
    lanes=[(0, 5), (478, 2), (745, 4), (1170, 4), (1570, 5), (1860, 2), (2090, 4)],
    two_way=[(0, 0), (478, 1), (1170, 0), (1860, 1), (2090, 0)],
    surface=[(0, "Tarmac")], left=[(0, "street")], right=[(0, "street")],
    setback=dict(left=[(0, 0), (775, 64), (1120, 0)], right=0),
    trees=dict(left=[(0, .18), (478, .95), (775, .95), (1120, .1), (1860, .7), (2090, .2)], right=[(0, .18), (478, .95), (775, .8), (1120, .1), (1860, .7), (2090, .2)]),
    tree_gap=8, mix=dict(broadleaf=1),
    sun=(40, 152),
    checkpoints=[640, 1250, 1900],
    lamps=32,
    spurs=[
        *(dict(kind="crossroads", at=s, width=10, length=92) for s in AVENUE),
        dict(kind="crossroads", at=612, width=9, length=80),
        *(dict(kind="side_street", at=s, side="right", width=10, length=92) for s in (850, 930, 1010)),
        *(dict(kind="crossroads", at=s, width=10, length=92) for s in MARKET),
        *(dict(kind="crossroads", at=s, width=10, length=92) for s in TOWERS),
        dict(kind="side_street", at=1975, side="left", width=9, length=80),
        *(dict(kind="crossroads", at=s, width=10, length=80) for s in BACK),
    ],
    buildings=dict(
        density=.96, signs=.16,
        shops=[(0, 1), (478, 0), (775, 0), (1120, 1)],
        screens=[(0, 0), (1180, .85), (1560, 0)],
        styles=[
            (0, ["loft", "loft", "loft_green", "tenement_red", "tenement_red", "tenement_tan", "punched", "apartment", "prewar"]),
            (478, ["brownstone", "brownstone", "brownstone", "tenement_red", "tenement_tan"]),
            (745, ["prewar", "limestone", "limestone", "apartment", "prewar", "deco"]),
            (1150, ["glass", "office", "curtain", "deco", "stone", "limestone", "loft", "ribbon"]),
            (1570, ["deco", "deco_brick", "glass", "stone", "limestone", "curtain", "tenement_red", "office"]),
            (1860, ["loft", "loft_green", "tenement_red", "tenement_tan", "brownstone"]),
            (2090, ["prewar", "loft", "tenement_red", "tenement_tan", "apartment", "deco_brick", "limestone", "punched"]),
        ],
    ),
    palette=dict(
        road=dict(Tarmac=(58, 57, 55)), shoulder=(120, 118, 112), concrete=(150, 146, 138), bark=(98, 82, 66), rail=(186, 190, 192),
        leaf=dict(broadleaf=((24, 42, 16), (96, 112, 50))),
        sky=(74, 126, 188), haze=(192, 200, 206), cloud=(250, 250, 250), clouds=.40, fog=.0006, shadow=.62, ambient=.46,
    ),
)
