"""Murmel Ring: a 7 km mountain circuit. Out of a village, up through the wood, a gallery under the wall, gravel over the pass, and a fast run home."""
SPEC = dict(
    name="murmel_ring", title="Murmel Ring", seed=33, loop=True, place="alpine", heading=270,
    # Wide through the village and tight between its last houses. Narrow under rock, in the gallery, in a notch on the pass and down the esses.
    # Room out of the slow corners, and in the long bend on the fast run home.
    width=[(0, 12), (300, 10), (905, 7.5), (996, 10), (1975, 13), (2096, 10), (2862, 7.5), (3088, 10), (3390, 11.5), (3646, 7.5), (3746, 11.5), (4206, 10),
           (4450, 8), (4706, 13), (4880, 10), (5612, 13), (5740, 10), (6190, 12.5), (6496, 8), (6596, 10), (7086, 7.5), (7216, 12)],
    bridges=[dict(at=4990, length=36, width=7.5, depth=9)],
    line=[
        # out of the village and up through the wood
        ("straight", 400), ("right", 150, 48), ("left", 90, 44), ("straight", 110), ("right", 60, 92), ("straight", 140), ("left", 130, 44), ("right", 110, 50), ("straight", 130), ("left", 48, 80), ("straight", 120),
        ("right", 21, 170), ("straight", 150), ("left", 20, 166), ("straight", 130), ("right", 24, 158), ("straight", 90), ("left", 42, 86), ("straight", 60),
        # the alp, then the gallery under the wall
        ("left", 130, 42), ("right", 75, 78), ("straight", 90), ("left", 190, 38), ("right", 110, 66), ("straight", 200), ("right", 240, 28), ("left", 50, 58), ("right", 38, 84),
        # gravel over the pass
        ("straight", 110), ("left", 75, 62), ("right", 65, 84), ("straight", 90), ("left", 42, 78), ("right", 60, 96), ("straight", 80), ("left", 100, 48), ("right", 130, 54),
        # the ridge, flat out, then down the esses
        ("straight", 210), ("left", 210, 34), ("right", 170, 44), ("straight", 80), ("right", 55, 62), ("left", 50, 66), ("right", 46, 72), ("left", 60, 52),
        # into the side valley and back out
        ("straight", 130), ("right", 34, 106), ("straight", 330), ("right", 140, 30), ("left", 75, 50), ("straight", 150), ("left", 44, 92), ("straight", 120), ("left", 30, 90),
        ("straight", 120), ("right", 110, 44), ("straight", 90), ("left", 170, 40), ("straight", 200), ("right", 90, 84), ("straight", 120),
        # the fast run home
        ("right", 320, 24), ("left", 140, 40), ("straight", 230), ("right", 180, 34), ("left", 150, 34), ("straight", 150), ("right", 52, 88), ("straight", 130), ("left", 40, 50), ("right", 40, 52), ("straight", 170),
    ],
    # Dirt roads that cut across, drawn through rough points on the map. hairpin and fork let a car turn in and out at their ends.
    branches=[
        dict(name="cut", leave=("main", 2752, -1), join=("main", 5486, -1), width=7.5, surface="Dirt",
             points=[(-354, -1504), (-347, -1474), (-328, -1451), (-286, -1422), (-236, -1399), (-186, -1378), (-150, -1356), (-136, -1320), (-128, -1266), (-121, -1232), (-104, -1196), (-75, -1177), (-46, -1165)], heights=[(430, 181.5), (500, 175.6), (540, 173.6), (556, 173.3)],
             left=[(0, "verge"), (90, "bank"), (200, "alp"), (320, "rock"), (420, "alp"), (500, "verge")],
             right=[(0, "verge"), (100, "alp"), (190, "rail"), (320, "bank"), (420, "rail"), (500, "verge")], trees=[(0, .2), (110, .6), (460, .2)]),
        dict(name="hairpin", leave=("main", 2684), join=("cut", 66), radius=15, width=7.5, surface="Dirt"),
        dict(name="fork", leave=("cut", 540), join=("main", 5545), radius=25, width=7.5, surface="Dirt"),
        dict(name="loop", leave=("main", 4158), join=("main", 3470), width=7.5, surface="Dirt",
             points=[(695, -1223), (690, -1197), (674, -1174), (651, -1157), (611, -1144), (570, -1144), (541, -1158), (523, -1180), (522, -1210), (526, -1240), (520, -1270), (490, -1289), (450, -1296), (397, -1312), (343, -1328), (315, -1352),
                     (300, -1391), (276, -1438), (262, -1471), (235, -1495), (195, -1506), (143, -1522), (113, -1542), (106, -1575), (117, -1609), (138, -1653), (165, -1680), (200, -1691)],
             heights=[(190, 296.5), (320, 299.5), (470, 291), (600, 294), (740, 286.5), (870, 288), (990, 281.5), (1050, 279.8)],
             left=[(0, "verge"), (90, "alp"), (240, "bank"), (380, "alp"), (520, "rail"), (640, "bank"), (760, "alp"), (890, "bank"), (1010, "verge")],
             right=[(0, "verge"), (100, "rail"), (240, "alp"), (400, "bank"), (520, "alp"), (660, "drop"), (780, "bank"), (900, "alp"), (1030, "verge")],
             trees=[(0, .05), (110, .3), (380, .15), (620, .35), (900, .1)], bumps=.14),
    ],
    layouts=[
        dict(name="short", title="Murmel Ring, short", via=["main", "hairpin", "cut", "fork"], gates=[("cut", 320)]),
        dict(name="upper", title="Murmel Ring, upper", via=["main", "-cut"], start=4224, gates=[("cut", 320)]),
        dict(name="dirt", title="Murmel Ring, dirt", via=["main", "loop"], start=3680, gates=[("loop", 560), ("loop", 1120)]),
    ],
    # Distances are after the circuit has closed itself: read them off map.png.
    heights=[(0, 0), (330, 2), (560, 7), (700, 22), (900, 46), (1000, 52), (1130, 58), (1320, 86), (1400, 95), (1530, 108), (1560, 111), (1760, 131), (1790, 134),
             (1960, 153), (2000, 157), (2120, 170), (2240, 176), (2350, 172), (2480, 186), (2700, 218), (2880, 232), (3070, 246), (3250, 268), (3390, 276),
             (3520, 290), (3600, 287), (3720, 302), (3850, 296), (3960, 306), (4080, 302), (4200, 304), (4320, 292), (4450, 276), (4640, 252), (4800, 238),
             (4930, 226), (5040, 226), (5200, 204), (5330, 184), (5480, 174), (5570, 171), (5760, 148), (5900, 128), (6020, 124), (6200, 102), (6340, 82), (6480, 74), (6600, 58),
             (6760, 34), (6880, 24), (7030, 11), (7160, 4), (7300, 1), (7332, 0)],
    surface=[(0, "Tarmac"), (3390, "Gravel"), (4206, "Tarmac")],
    left=[(0, "street"), (300, "verge"), (470, "alp"), (600, "rail"), (760, "bank"), (900, "rock"), (1000, "rail"), (1180, "bank"), (1320, "rail"),
          (1560, "wall"), (1775, "rail"), (1980, "rock"), (2120, "bank"), (2230, "alp"), (2430, "bank"), (2560, "rock"), (2760, "bank"), (2870, "wall"),
          (3080, "rock"), (3270, "bank"), (3390, "verge"), (3620, "bank"), (3656, "rock"), (3736, "bank"), (3800, "verge"), (3960, "drop"), (4170, "drop"), (4420, "rock"), (4520, "drop"),
          (4630, "rail"), (4760, "bank"), (4860, "alp"), (5190, "rail"), (5440, "drop"), (5640, "rock"), (5770, "bank"), (5900, "alp"), (6120, "bank"),
          (6260, "rail"), (6480, "rock"), (6600, "rail"), (6800, "bank"), (6900, "alp"), (7040, "street")],
    right=[(0, "street"), (300, "alp"), (600, "bank"), (700, "rail"), (900, "rail"), (1000, "bank"), (1120, "rail"), (1390, "wall"), (1565, "rail"), (1780, "rock"),
           (1985, "drop"), (2180, "alp"), (2380, "rail"), (2560, "drop"), (2700, "alp"), (2860, "drop"), (3270, "alp"), (3390, "alp"), (3560, "verge"), (3656, "rock"), (3736, "verge"), (3760, "bank"),
           (3880, "verge"), (4170, "alp"), (4420, "drop"), (4520, "rock"), (4640, "bank"), (4730, "rail"), (4800, "rock"), (4900, "bank"), (5060, "alp"), (5240, "bank"),
           (5420, "alp"), (5640, "drop"), (5780, "alp"), (6000, "rail"), (6200, "bank"), (6320, "alp"), (6480, "rail"), (6620, "bank"), (6780, "alp"), (7040, "street")],
    trees=dict(
        left=[(0, .14), (300, .25), (600, .9), (2180, .45), (2430, .55), (2760, .12), (3080, .06), (4420, .12), (4760, .3), (5190, .5), (5640, .35), (6120, .95), (6900, .2), (7040, .05)],
        right=[(0, .14), (300, .15), (600, .9), (2180, .18), (2380, .5), (2700, .1), (2860, .08), (4420, .15), (4730, .4), (5060, .12), (5240, .3), (5780, .15), (6000, .7), (6320, .3), (6480, .9), (6780, .2), (7040, .05)]),
    mix=dict(conifer=12, larch=1), plants=1.0, rolling=.45, fast=True, margin=190,
    galleries=[(2884, 3070, "left")],
    villages=[(20, 300, "both"), (7045, 7320, "both"), (5480, 5570, "right")],
    church=[(348, -30)], huts=16,
    event=True, boulders=7,
    bales=[(395, 24), (4900, -22), (5130, 26), (5960, -24), (6350, 22)],
    flags=list(range(24, 270, 22)) + list(range(7220, 7320, 22)),
    boards=[(s, "left") for s in range(36, 120, 5)] + [(s, "right") for s in range(7226, 7300, 5)],
    cableways=[dict(start=(330, 60), end=(3225, 60), cabins=9)],
    # the country round about: height at the edge of the map by compass bearing, and peaks as (bearing, distance, height, width)
    rim=[(0, 430), (45, 330), (90, 210), (135, 30), (180, -25), (225, 20), (270, 190), (315, 360)],
    peaks=[(352, 2700, 1750, 1900), (18, 3300, 1500, 1700), (322, 3000, 1250, 1700), (290, 3600, 1000, 1700), (55, 3700, 1150, 1900), (95, 4000, 800, 1700), (200, 4600, 700, 1900), (235, 4300, 620, 1600)],
    treeline=520, snowline=980, lasttrees=265, woods=.42,
    sun=(41, 205), night=dict(fog=.0005, moon=(.16, .20, .28)),
    checkpoints=[1390, 2880, 4240, 5460, 6480],
    palette=dict(
        road=dict(Tarmac=(66, 66, 69), Gravel=(108, 103, 90), Dirt=(118, 104, 82)), shoulder=(112, 106, 88), earth=(104, 92, 70),
        grass=((56, 61, 38), (100, 103, 68)), rock=((52, 55, 58), (116, 117, 114)), concrete=(164, 162, 154), bark=(98, 78, 60), rail=(176, 180, 182), boards=(116, 72, 42),
        leaf=dict(conifer=((46, 54, 34), (112, 120, 74)), larch=((44, 54, 24), (128, 138, 70)), bush=((52, 60, 34), (104, 112, 66)), tuft=((98, 104, 62), (140, 143, 92))),
        sky=(58, 118, 196), haze=(176, 200, 224), cloud=(250, 250, 250), clouds=.35, fog=.00007,
    ),
)
