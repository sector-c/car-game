"""Cedar Pass: a climb through cedars on old tarmac, a gravel crest along the ridge, and a hairpin descent."""
SPEC = dict(
    name="cedar_pass", title="Cedar Pass", seed=7,
    # Blind through a cutting in the rock, out wide. A stone bridge on the climb. Room in both hairpins to throw the car around, then tight along the wall.
    width=[(0, 12.5), (196, 8.5), (292, 12.5), (760, 11.5), (1186, 14), (1408, 12), (1436, 8.5), (1556, 12.5)],
    bridges=[dict(at=690, width=8)],
    line=[
        ("straight", 90), ("right", 75, 38), ("straight", 50), ("left", 48, 72), ("straight", 34), ("right", 34, 96),
        ("straight", 70), ("left", 90, 46), ("left", 36, 50), ("straight", 46), ("right", 55, 84), ("straight", 110),
        ("left", 120, 42), ("straight", 40), ("right", 44, 62), ("left", 42, 70), ("straight", 90), ("right", 100, 36),
        ("straight", 60), ("right", 19, 168), ("straight", 84), ("left", 19, 164), ("straight", 76),
        ("right", 46, 58), ("straight", 40), ("left", 62, 64), ("straight", 130),
    ],
    heights=[(0, 0), (110, 3), (640, 50), (820, 60), (1040, 57), (1160, 48), (1330, 30), (1660, 6), (1760, 4)],
    surface=[(0, "Tarmac"), (760, "Gravel"), (1180, "Tarmac")],
    left=[(0, "verge"), (110, "rail"), (205, "rock"), (268, "rail"), (330, "bank"), (520, "rail"), (700, "verge"), (860, "rail"), (1040, "bank"), (1180, "rock"), (1300, "rail"), (1440, "wall"), (1560, "rail"), (1660, "verge")],
    right=[(0, "verge"), (70, "bank"), (210, "rock"), (330, "rail"), (500, "wall"), (610, "bank"), (760, "verge"), (880, "bank"), (1010, "rail"), (1300, "rock"), (1440, "rail"), (1580, "bank")],
    trees=dict(left=[(0, .5), (110, .9), (840, .35), (1040, 1), (1660, .5)], right=[(0, .6), (70, 1), (760, .5), (900, 1)]),
    mix=dict(conifer=3, broadleaf=2), plants=1.0,
    sun=(44, 125),                    # height and compass bearing, degrees
    checkpoints=[560, 1130],
    # Ways off the stage, all closed: a field gate, a lane for the spectators, a track into the woods, a forestry path.
    spurs=[
        dict(kind="farm_gate", at=46, side="left"),
        dict(kind="spectator_lane", at=728, side="left"),
        dict(kind="track_entrance", at=796, side="right"),
        dict(kind="service_path", at=1690, side="left", barrier="forcefield"),
    ],
    palette=dict(
        road=dict(Tarmac=(70, 69, 70), Gravel=(128, 114, 94), Dirt=(116, 94, 68)), shoulder=(140, 128, 104), earth=(112, 92, 64),
        grass=((52, 72, 28), (104, 122, 50)), rock=((96, 92, 84), (150, 142, 124)), concrete=(168, 164, 152), bark=(104, 82, 62), rail=(176, 180, 182),
        leaf=dict(conifer=((16, 38, 26), (76, 112, 58)), broadleaf=((26, 50, 18), (136, 164, 62)), bush=((26, 48, 20), (118, 146, 58)), tuft=((48, 66, 24), (152, 164, 84))),
        sky=(74, 130, 196), haze=(186, 208, 222), cloud=(250, 250, 250), clouds=.45, fog=.0016,
    ),
)
