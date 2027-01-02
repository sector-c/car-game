"""Frost Hollow: a short, fast snow stage between ploughed banks, with one cleared tarmac stretch in the middle."""
SPEC = dict(
    name="frost_hollow", title="Frost Hollow", seed=21,
    # Wide out of the first long bend, then tight between wall and ploughed bank. A bridge over a frozen stream, and room to slide after it.
    width=[(0, 10.5), (310, 13.5), (428, 7.5), (566, 10.5), (800, 13.5), (905, 10.5)],
    bridges=[dict(at=730)],
    line=[
        ("straight", 80), ("left", 130, 52), ("straight", 40), ("right", 80, 70), ("right", 48, 44), ("straight", 90),
        ("left", 60, 88), ("straight", 30), ("right", 60, 80), ("straight", 120), ("left", 30, 118), ("straight", 70),
        ("right", 110, 60), ("straight", 110),
    ],
    heights=[(0, 30), (200, 22), (420, 26), (600, 10), (800, 14), (1200, 0)],
    surface=[(0, "Snow"), (520, "Tarmac"), (680, "Snow2")],
    left=[(0, "bank"), (260, "verge"), (470, "bank"), (640, "rail"), (860, "bank")],
    right=[(0, "verge"), (170, "bank"), (420, "wall"), (620, "bank"), (860, "rail"), (1010, "verge")],
    trees=.75, mix=dict(conifer=1), plants=.35, rolling=.8,
    sun=(24, 220),
    checkpoints=[560],
    verge_surface="Snow",
    palette=dict(
        road=dict(Tarmac=(66, 69, 74), Snow=(192, 202, 216)), shoulder=(186, 196, 210), earth=(170, 176, 182),
        grass=((178, 190, 208), (222, 230, 242)), rock=((92, 96, 104), (160, 166, 174)), concrete=(150, 154, 160), bark=(84, 70, 60), rail=(170, 176, 182),
        leaf=dict(conifer=((20, 38, 34), (150, 172, 178)), bush=((60, 72, 62), (206, 216, 224)), tuft=((120, 112, 84), (206, 200, 176))),
        sky=(120, 160, 204), haze=(214, 224, 234), cloud=(244, 246, 250), clouds=.6, fog=.0028,
        sunlight=.56, shadow=.45,
    ),
)
