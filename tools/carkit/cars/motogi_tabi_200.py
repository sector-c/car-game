"""Motogi Tabi 200. Cab-over van, short pressed nose and tall wraparound glass."""
BASE = (255,216,9)
INK, CHROME, MILK, ORANGE = (19,24,31), (177,191,198), (245,240,218), (248,129,30)
SWATCHES = {"accent":BASE, "accent2":CHROME}
SPEC = {'name': 'Tabi 200',
 'maker': 'Motogi',
 'model_key': 'tabi',
 'asset_stem': 'motogi_tabi_200',
 'display_name': 'Motogi Tabi 200',
 'length': (-2.306, 2.264),
 'width': 1.86,
 'height': 1.94,
 'axles': (1.285, -1.285),
 'track': 1.535,
 'wheel_radius': 0.332,
 'wheel_width': 0.222,
 'rim_radius': 0.219,
 'arch_radius': 0.391,
 'flare': 0.012,
 'flare_width': 0.14,
 'arch_lip': {'width': 0.08, 'out': 0.028},
 'lines': [{'name': 'sill',
            'split': 1,
            'points': [(-2.306, 0.796, 0.249),
                       (-1.768, 0.856, 0.199),
                       (0.0, 0.876, 0.169),
                       (1.768, 0.856, 0.189),
                       (2.264, 0.796, 0.219)]},
           {'name': 'lower',
            'split': 2,
            'until': 2,
            'crease': (-0.85, 0.85),
            'points': [(-2.306, 0.836, 0.515),
                       (-1.664, 0.876, 0.475),
                       (0.0, 0.891, 0.395),
                       (1.664, 0.876, 0.475),
                       (2.264, 0.821, 0.505)]},
           {'name': 'waist',
            'split': 1,
            'until': 2,
            'crease': True,
            'points': [(-2.306, 0.841, 0.866),
                       (-1.248, 0.886, 0.856),
                       (0.0, 0.896, 0.846),
                       (1.352, 0.886, 0.846),
                       (2.264, 0.821, 0.826)]},
           {'name': 'shoulder',
            'crease': True,
            'points': [(-2.306, 0.843, 1.076),
                       (-0.7, 0.879, 1.072),
                       (0.52, 0.884, 1.071),
                       (1.51, 0.869, 1.01),
                       (2.264, 0.811, 1.002)]},
           {'name': 'belt',
            'points': [(-2.306, 0.832, 1.158),
                       (-1.2, 0.868, 1.166),
                       (0.45, 0.867, 1.16),
                       (0.83, 0.873, 1.118),
                       (1.65, 0.857, 1.14),
                       (2.264, 0.794, 1.194)]}],
 'crown': [(-2.24, 0.01), (1.8, 0.03), (2.18, 0.015)],
 'stations': [(0.29, 0), (-0.29, 2), (2.124, 1)],
 'bumper': {'line': 'lower', 'out': 0.035},
 'nose': {'rake': [(0, -0.02), (0.25, 0.021), (0.5, 0.018), (0.75, 0), (1, -0.07)],
          'bulge': 0.065,
          'blend': 0.222,
          'corner': 0.125,
          'tuck': 0.55,
          'recess': [(0.33, 0.46, 0.46, 0.05)]},
 'rump': {'rake': [(0, -0.03), (0.25, 0.02), (0.5, 0.02), (1, 0.0)],
          'bulge': 0.02,
          'blend': 0.25,
          'corner': 0.1,
          'tuck': 0.45},
 'cabin': {'cowl': 2.036,
           'tail': -2.238,
           'pillars': [(2.036, 1.402), (0.636, 0.607), (-0.79, -0.789), (-2.238, -2.12)],
           'windows': [(0.714, 1.908), (-0.743, 0.55), (-2.15, -0.832)],
           'roof': [(-2.12, 0.761, 1.809, 0.049),
                    (-1.2, 0.79, 1.855, 0.047),
                    (0.662, 0.783, 1.855, 0.046),
                    (1.402, 0.73, 1.795, 0.048)],
           'cowl_bulge': 0.068,
           'screen_bulge': 0.041,
           'tail_bulge': 0.02,
           'rear_bulge': 0.03,
           'tumble': 0.02,
           'banner': 0.94,
           'seat_z': 1.041},
 'generic': ['front', 'skirts', 'exhaust', 'mirrors', 'cage', 'rear']}
SPEC["fonts"] = {"maker":"archivo/ArchivoExpanded-SemiBold.ttf","text":"barlowcondensed/BarlowCondensed-ExtraBold.ttf"}
SPEC["paint"] = "solid"
LIGHT = [(.39,.62),(.755,.64),(.75,.818),(.43,.80)]
TAIL = [(.62,.54),(.762,.54),(.762,1.07),(.62,1.07)]

def extras(m, lv):
    if lv < 2:
        n=4 if not lv else 2
        m.patch("lamps_head","front",LIGHT,.012,n)
        m.patch("lamps_brake","rear",TAIL,.012,n)
        with m.part("mirrors","stock"):
            z=1.75
            m.box("body","black",(.735,1.17,z-.04),(.92,1.21,z+.04))
            m.box("body","accent",(.847,1.16,z-.045),(1.007,1.315,z+.055),taper=(.86,.79))
            m.box("body","metal",(.866,1.18,z-.046),(.99,1.298,z-.035))
        with m.part("wing","rally"):
            m.box("body","accent",(-.723,1.805,-2.403),(.723,1.859,-2.063),taper=(.96,.86),mirror=False)
        with m.part("front","rally"):
            m.box("body","black",(-.80,.166,2.07),(.80,.224,2.39),taper=(.975,1),mirror=False)
    if lv == 0:
        with m.part("exhaust","stock"):
            m.tube("body","metal",(.48,.23,-2.04),(.48,.23,-2.39),.044,10,mirror=False)
            m.disc("body","black",(.48,.23,-2.391),.035,(0,0,-1),10,mirror=False)
        m.mudflaps(SPEC)
        # Brightwork at the waist of the grille and the sliding door track.
        for y in ([.583,.81]):
            m.patch("body","front",[(0,y),(.74,y),(.74,y+.018),(0,y+.018)],.005,4,sheet="metal")
        with m.part("kerbmirror","stock"):
            m.tube("body","metal",(-.706,1.028,2.17),(-1.015,1.156,2.222),.016,7,mirror=False)
            m.tube("body","metal",(-1.015,1.156,2.222),(-1.038,1.242,2.22),.017,7,mirror=False)
            m.box("body","black",(-1.072,1.205,2.16),(-.998,1.328,2.25),mirror=False)
SPEC["extras"]=extras

def livery(p):
    for s in ("front","rear","side","top"):
        p.fill(s,BASE)
    def panel(s,x,y,u,v,c):
        p.poly(s,[(x,y),(u,y),(u,v),(x,v)],c,detail=True)
    # Forward cab and long sliding door.
    for z in (.67,.60,-.79):
        p.line("side",[(z,1.15),(z,.29)],INK,.009)
    p.line("side",[(-.79,.29),(.60,.29)],INK,.010)
    p.line("side",[(.67,.29),(.91,.29)],INK,.010)
    p.line("side",[(1.9,1.14),(1.9,.771),(1.684,.624)],INK,.011)
    panel("side",-2.14,.941,-.79,.982,INK)
    panel("side",-2.13,.967,-.79,.976,CHROME)
    for x,y,a,b in [(.739,.947,.946,1.002),(.45,.909,.52,1.052)]:
        panel("side",x,y,a,b,INK)
        panel("side",x+.012,y+.021,a-.012,b-.01,CHROME)
    p.line("side",[(-2.35,.242),(2.4,.242)],INK,.033)
    panel("side",2.045,.656,2.39,.8,ORANGE)
    panel("side",-2.38,.65,-2.206,.867,(166,21,26))
    if p.plain is None: p.poly("side",[(-2.33,.30),(-1.87,.31),(-.22,.83),(.616,.83),(.616,.721),(-.25,.721),(-1.46,.30)],INK)
    p.poly("side",[(-2.33,.32),(-2.33,.45),(-.72,.92),(.6,.92),(.6,.86),(-.64,.86)],MILK)
    for s in ("front","rear"):
        panel(s,-.84,.12,.84,.226,INK)
    p.grille("front",[(-.53,.283),(.53,.283),(.412,.52),(-.412,.52)],6)
    p.line("front",[(-.67,.25),(-.565,.26),(-.434,.54),(.434,.54),(.565,.26),(.67,.25)],CHROME,.032)
    p.grille("front",[(-.42,.628),(.42,.628),(.42,.79),(-.42,.79)],4)
    for sign in (1,-1):
        def mirror(pts):return [(x*sign,y) for x,y in pts]
        p.line("front",mirror(LIGHT+[LIGHT[0]]),INK,.04)
        p.lens("front",mirror(LIGHT),"head",3)
        p.lens("rear",mirror(TAIL),"tail",4)
        for y in ([.32,.38,.44,.5]):
            p.line("front",mirror([(.575,y),(.765,y+.025)]),INK,.022)
        p.line("front",mirror([(.09,1.16),(.11,.88),(.47,.88),(.57,1.13)]),(185,137,12),.012)
        panel("front",sign*.684,.837,sign*.775,1.036,INK)
        for y in [.86,.927,.99]:
            p.line("front",mirror([(.690,y),(.772,y)]),CHROME,.037)
    panel("rear",-.41,.756,.41,.83,INK)
    panel("rear",-.27,.5,.27,.681,INK)
    panel("rear",-.252,.52,.252,.664,MILK)
    p.line("rear",[(-.58,1.16),(-.58,.441),(.58,.441),(.58,1.16)],INK,.012)
    panel("rear",-.84,.26,.84,.299,CHROME)
    p.wheel(spokes=9,color=CHROME,tyre="")

def stickers(p):
    number="20"
    p.badge("side",(.404,.562),.315,number,MILK,INK,fill=.78)
    p.text("side",(-.105,.610),.085,"MOTOGI",INK,width=.53,font="maker")
    p.text("side",(-.105,.491),.048,"TABI  SERVICE",INK,width=.48)
    p.emblem("rear", (0, .793), .073, style="white")
    p.text("rear",(0,.59),.074,"MT  200",INK)
    p.text("top",(-.30,0),.54,number,INK,angle=90)
    p.emblem("front", (0, .71), .09, style="white")
