"""City textures: photographed facades with their windows lit for the night, and signs and walls painted by code. Shop fronts are in stores.py.

The facades and signs come as two pictures, what you see by day and the light they give off at night. All names are invented.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import ads
import fronts
import snaps
import usa
from photos import FACADES, load, toned
from stores import CREAM, GOLD, GREEN, INK, NAVY, ORANGE, PINK, PLUM, RED, SKY, WHITE, dim, missing, phone, upright, write
from textures import image, mix, noise, step

BAY, FLOOR = 3.2, 3.4                       # metres per window and per storey
STYLES = tuple(FACADES) + tuple(fronts.FRONTS) + tuple(snaps.SNAPS)     # photographed fronts, then Japanese ones: put together in fronts.py, and cut from street photos in snaps.py
GRID = {**{k: v[2:4] for k, v in FACADES.items()}, **{k: (fronts.COLS, fronts.ROWS) for k in fronts.ALL},
        **{k: v["grid"] for k, v in snaps.SNAPS.items()}}        # windows across and storeys up in each picture
WARM = np.array([(255, 206, 138), (255, 226, 176), (238, 242, 226), (206, 228, 255), (255, 190, 110)], float)
# Rooftop billboards: the large words, their face, the second line, the small print, background, ink
BILLBOARDS = (
    ("KESTREL TYRES", "race", "雨に強い。", "ケストレルタイヤ株式会社", GOLD, INK), ("星空ビール", "poster", "HOSHIZORA LAGER", "お酒は二十歳になってから", NAVY, GOLD),
    ("Umbra Coffee", "script", "ほっとする一杯", "自家焙煎 ウンブラ珈琲", (38, 62, 50), CREAM), ("ORBITO", "outline", "カラオケ オルビト 24時間", "駅前・港湾通り・旧市街", PLUM, WHITE),
    ("半月ホテル", "retro", "HALFMOON HOTEL", "全室オーシャンビュー", (24, 30, 58), (236, 214, 160)), ("タヌマ無線", "gothic_black", "TANUMA RADIO", "音のことなら何でも", WHITE, RED),
    ("VOLTRA", "gothic_black", "明日の電器。", "ボルトラ電器", RED, WHITE), ("ブルーヘロン", "retro", "LIVE JAZZ NIGHTLY", "毎晩 19時開演", (16, 24, 58), (120, 190, 250)),
    ("さとうトラム", "candy", "あまい いちにち。", "ケーキと焼き菓子", PINK, WHITE), ("MIRADOR", "deco", "よく見える毎日へ", "メガネのミラドール", CREAM, NAVY),
    ("Pine & Salt", "script_bold", "港の洋食", "ご予約承ります", (24, 60, 48), CREAM), ("ノヴァ電機", "action", "NOVA DENKI", "冷暖房・工事・修理", SKY, WHITE),
    ("NORDGRIP", "race", "冬の道に、四本の安心。", "スタッドレス 早期割引", INK, GOLD), ("らーめん灯台", "diner", "RAMEN LIGHTHOUSE", "この先 300m 右側 P有", (226, 40, 24), GOLD),
    ("港湾大花火", "brush", "8月2日(土) 19:30", "雨天順延 旧市街埠頭", INK, ORANGE), ("LANTERN FILMS", "tall", "近日公開", "写真館ランタン提供", (120, 24, 30), CREAM),
)
NAMES = tuple(q[0] for q in BILLBOARDS)
# Upright signs: the words, their face, what stands across the foot, background, ink
BLADES = (
    ("半月ホテル", "gothic_black", "HOTEL", NAVY, WHITE), ("カラオケ", "poster", "24H", PLUM, GOLD), ("居酒屋", "brush", "2F", INK, GOLD), ("KARAOKE", "upright", "3F", RED, WHITE),
    ("質", "gothic_black", "高価買取", GOLD, RED), ("ラーメン", "diner", "深夜3時", RED, GOLD), ("しおかぜ歯科", "round", "4F", WHITE, SKY), ("HOTEL", "upright", "空室有", SKY, WHITE),
    ("中古レコード", "gothic_black", "B1F", ORANGE, CREAM), ("焼肉", "poster", "食べ放題", INK, RED), ("囲碁将棋", "retro", "5F", CREAM, INK), ("RADIO", "tall", "部品", WHITE, NAVY),
    ("サウナ", "pop", "男女", (20, 120, 130), WHITE), ("英会話", "gothic", "6F", GREEN, WHITE), ("麻雀", "brush", "3F", (16, 70, 50), GOLD), ("CINEMA", "deco", "上映中", (120, 24, 30), CREAM),
)
BLADES_ACROSS, BLADES_DOWN = 8, 2


# ---------------------------------------------------------------- facades
LIT = dict(ribbon=.46, punched=.40, glass=.24, flats=.40, brick=.36, fins=.42, stone=.40, piers=.38, office=.44, slab=.34, **{k: .36 for k in fronts.HOMES}, **{k: .42 for k in fronts.OFFICES + snaps.OFFICES}, metal=.20,
           danchi=.40, walkway=.75, hotel=.45)
HOMES = ("flats", "brick", "punched", "slab", "pencil", "striped") + fronts.HOMES + snaps.HOMES + usa.HOMES


def facade(style, seed, wall, night):
    """A photographed front: its colours, the light in its windows at night, its relief and how rough it is."""
    rng = np.random.default_rng(seed)
    if style in fronts.ALL:
        whole, rough, relief = fronts.paint(style, seed)
    else:
        whole, rough, relief = load("facade_" + style), load(f"facade_{style}_rough", "L"), load(f"facade_{style}_relief")
    a = np.asarray(whole, float)
    inside = a
    rough = np.asarray(rough.resize((a.shape[1], a.shape[0])), float)
    pane = step(54 - rough, 0, 18)[..., None]                                   # smooth parts are glass
    solid = a[pane[..., 0] < .1]
    tone = solid.mean(0) if len(solid) > a.shape[0]*40 else a.mean((0, 1))*2
    wall = tone if wall is None else np.array(wall, float)                     # the new fronts bring their own colours
    a = a*(1 - pane)*(.35 + .65*wall/tone) + a*pane*(1.15 if not night else .55)
    a = a.mean((0, 1)) + (a - a.mean((0, 1)))*1.22
    slick = image(np.dstack([rough*0, np.clip(rough*1.2, 14, 255), rough*0]))
    if not night:
        return image(a), None, relief, slick
    n, (cols, rows) = a.shape[0], GRID[style]
    light = np.zeros((rows, cols, 3))
    for row in range(rows):
        on, warm = False, WARM[0]
        for col in range(cols):
            if col == 0 or style in HOMES or rng.random() < .3:                 # offices light up in runs, homes one by one
                on, warm = rng.random() < LIT.get(style, .38), WARM[rng.integers(len(WARM))]
            light[row, col] = warm/255*on*rng.uniform(.45, 1)
    wide = n//cols
    bare = 1 - sum(pane[:, k*wide:(k + 1)*wide, 0].mean(0) for k in range(cols))/cols
    wall_at = int(np.argmax(np.convolve(np.tile(bare, 3), np.ones(wide//5), "same")[wide:2*wide]))       # the wall between two windows
    lamp = light[np.minimum(np.arange(n)*rows//n, rows - 1)][:, (np.arange(n) - wall_at)*cols//n % cols]
    seen = inside.mean(2, keepdims=True)/max(1, np.median(inside[pane[..., 0] > .6]))            # furniture and blinds show against the light
    fall = (1.05 - .45*((np.arange(n)*rows/n) % 1))[:, None, None]
    return image(a), image(np.array([150, 150, 150])*(.55 if style == "glass" else 1)*np.clip(seen, .15, 1.5)*lamp*pane*fall), relief, slick


def signs(names=NAMES, designs=BILLBOARDS, tel=phone, pictures=None):
    """Rooftop billboards, four across and four down, each twice as wide as high. pictures: ads.ADS, for the ones that have a photo."""
    known = {q[0]: q for q in designs}
    im = Image.new("RGB", (4096, 2048))
    for k, name in enumerate(names[:16]):
        plain = ("gothic_black", "", tel(k), *designs[k][4:])           # a name of the level's own
        if pictures and name in pictures and name in known:
            im.paste(ads.draw(pictures[name], known[name]), (k % 4*1024, k//4*512))
            continue
        _, role, line, small, back, ink = known.get(name) or (name, *plain)
        one = Image.new("RGB", (1024, 512), back)                            # on its own sheet, so that nothing runs over the edge
        d, band = ImageDraw.Draw(one), dim(back, .78)
        if k % 4 == 0:
            d.polygon([(0, 511), (1023, 511), (1023, 300), (0, 430)], fill=band)
        elif k % 4 == 1:
            d.ellipse([640, -140, 1280, 500], fill=band)
        elif k % 4 == 2:
            d.rectangle([0, 392, 1023, 511], fill=ink)
        else:
            for t in range(-512, 1024, 128):
                d.polygon([(t, 511), (t + 64, 511), (t + 576, 0), (t + 512, 0)], fill=dim(back, .9))
        on = back if k % 4 == 2 else ink
        write(d, name, role, (50, 40, 974, 290 if line else 380), ink, .92)
        if line:
            write(d, line, "gothic_black", (60, 300, 964, 384), ink, .8)
        write(d, small, "gothic", (60, 410, 964, 488), on, .62, align=("start", "middle", "end")[k % 3])
        d.rectangle([0, 0, 1023, 511], outline=(30, 30, 32), width=10)
        im.paste(one, (k % 4*1024, k//4*512))
    return im


def blades(rows=BLADES, looks=None):
    """Sixteen upright signs, eight across and two down, written from top to bottom."""
    im = Image.new("RGB", (256*BLADES_ACROSS, 1024*BLADES_DOWN))
    for k, (name, role, foot, back, ink) in enumerate(rows):
        x, y = k % BLADES_ACROSS*256, k//BLADES_ACROSS*1024
        d = ImageDraw.Draw(im)
        if looks and name in looks:
            im.paste(ads.blade(looks[name], rows[k]), (x, y))
            d.rectangle([x, y, x + 255, y + 1023], outline=(34, 34, 36), width=8)
            continue
        d.rectangle([x, y, x + 255, y + 1023], fill=back)
        d.rectangle([x, y + 860, x + 255, y + 1023], fill=ink)
        upright(im, name, role, (x + 34, y + 30, x + 222, y + 840), ink)
        write(d, foot, "gothic_black", (x + 24, y + 880, x + 232, y + 1000), back, .7)
        d.rectangle([x, y, x + 255, y + 1023], outline=(34, 34, 36), width=8)
    return im


def place(d, text, box, ink):
    """A place on a direction sign. "港|Harbour" puts the Japanese name over the Latin one, as Japanese road signs do."""
    x0, y0, x1, y1 = box
    top, _, low = text.partition("|")
    if low:
        cut = y0 + (y1 - y0)*.66
        write(d, top, "road_jp", (x0, y0, x1, cut), ink, .88)
        write(d, low, "highway", (x0, cut, x1, y1), ink, .80)
    else:
        write(d, top, "highway" if not missing("highway", top) else "road_jp", (x0, y0 + (y1 - y0)*.15, x1, y1 - (y1 - y0)*.15), ink, .8)


def route_signs(rows):
    """Overhead direction signs, one row each: (ahead, turn off, on an expressway). Green on expressways and blue on other
    roads, as in Japan, where the traffic keeps left and so turns off to the left."""
    im = Image.new("RGB", (2048, 512*max(1, len(rows))), (16, 92, 66))
    d, white = ImageDraw.Draw(im), (242, 246, 242)
    for k, (ahead, turn, fast) in enumerate(rows):
        y = k*512
        d.rectangle([0, y, 2047, y + 511], fill=(16, 92, 66) if fast else (18, 66, 148))
        d.rounded_rectangle([20, y + 20, 2027, y + 491], 44, outline=white, width=12)
        d.line([(868, y + 32), (868, y + 480)], fill=white, width=8)
        d.polygon([(1012, y + 400), (1012, y + 220), (960, y + 220), (1048, y + 108), (1136, y + 220), (1084, y + 220), (1084, y + 400)], fill=white)
        d.line([(300, y + 400), (300, y + 280), (168, y + 168)], fill=white, width=64, joint="curve")
        d.polygon([(220, y + 100), (96, y + 104), (108, y + 232)], fill=white)
        place(d, ahead, (1180, y + 80, 1990, y + 432), white)
        place(d, turn, (370, y + 80, 840, y + 432), white)
    return im


# ---------------------------------------------------------------- ground and walls
def paving(seed, tone=(112, 108, 103), n=1024):
    return image(toned("paving", tone, n, 1.2, .6))


def lot(seed, n=1024):
    """Plain city ground: patched asphalt, so that it reads as yards and car parks."""
    a = np.tile(toned("yard", (82, 82, 82), n//4, 1.2, .5), (4, 4, 1))
    patch = np.floor(noise(n, .4, seed + 2, 2.4)*6)/6
    return image(a*(.76 + .40*patch)[..., None])


def parapet(seed, tone=(132, 130, 125), n=1024):
    """Cast concrete with a joint every panel and dirt running down from the top."""
    a = mix(toned("concrete", tone, n, 1.3, .6), toned("stained", np.array(tone)*.8, n, 1.1, .6), .25 + .5*noise(n, .4, seed))
    run = np.repeat(noise(n, .02, seed + 2, .8)[:1], n, 0)
    a *= (1 - .42*step(run, .50, .92)*np.linspace(1, .15, n)[:, None])[..., None]
    a[:, :6] *= .4
    return image(a)


def tiles(seed, n=1024):
    dirt = .5*noise(n, .4, seed) + .5*np.repeat(noise(n, .03, seed + 1, .8)[:1], n, 0)
    return image(toned("tiles", (132, 138, 130), n, 1.6, .5)*(1.08 - .26*dirt)[..., None])


def sound_panel(seed, n=512):
    """Punched metal panels between posts."""
    y, x = np.mgrid[:n, :n]
    a = np.array([150, 164, 172])*(.86 + .2*noise(n, .4, seed))[..., None]
    holes = ((x % 16 - 8)**2 + (y % 16 - 8)**2 < 14) & (y % 128 > 14) & (x % 256 > 20)
    a = np.where(holes[..., None], a*.52, a)
    a[(y % 128 < 4)] *= .55
    a[(x % 256 < 14)] = (104, 112, 118)
    return image(a)


def tunnel(seed, n=1024):
    """Pale tiles below and bare concrete above, 5.2 m high."""
    a = np.asarray(tiles(seed, n), float)*1.15
    a[:int(n*.42)] = toned("stained", (104, 102, 98), n, 1.1, .5)[:int(n*.42)]
    a[int(n*.42):int(n*.45)] = (188, 120, 44)
    return image(a)


def washed(im, light, strength):
    """The same surface lit by lamps of one colour, as a picture of light."""
    return image(np.asarray(im, float)*np.array(light)*strength)


# Road paint, one cell each. The words stand upright, so that a driver reads them from the far end to the near one.
MARKS = ("スピード落せ", "ahead", "right", "cover", "diamond", "40", "left", "急カーブ", "止まれ")
YELLOW = (226, 170, 44)


def marks(seed, names=MARKS, n=512):
    """Japanese road paint: words, lane arrows, a cover, the diamond before a zebra crossing, and the speed limit in yellow.
    Other countries pass their own names; words in Latin capitals are written across the lane."""
    many = len(names)
    im = Image.new("L", (n*many, n*2))
    d = ImageDraw.Draw(im)
    for k, name in enumerate(names):
        x = k*n + n//2
        if name == "ahead":
            d.rectangle([x - 42, 430, x + 42, 1000], fill=255)
            d.polygon([(x, 20), (x - 180, 450), (x + 180, 450)], fill=255)
        elif name in ("left", "right"):
            s = 1 if name == "right" else -1
            for box in ((-120, 430, -36, 1000), (-120, 330, 60, 470)):
                d.rectangle([min(x + s*box[0], x + s*box[2]), box[1], max(x + s*box[0], x + s*box[2]), box[3]], fill=255)
            d.polygon([(x + s*230, 400), (x + s*40, 170), (x + s*40, 630)], fill=255)
        elif name == "diamond":
            d.polygon([(x, 30), (x - 200, 512), (x, 994), (x + 200, 512)], fill=255)
            d.polygon([(x, 220), (x - 122, 512), (x, 804), (x + 122, 512)], fill=0)
        elif name == "40" or name.isascii() and name.isupper():
            word = Image.new("L", (n, n//2))
            write(ImageDraw.Draw(word), name, "highway", (34, 4, n - 34, n//2 - 4), 255, .95)
            im.paste(word.resize((n, n*2)), (k*n, 0))
        elif name != "cover":
            wide = 2*n//len(name)
            word = Image.new("RGB", (wide, n*2))
            upright(word, name, "gothic_black", (4, 6, wide - 4, 2*n - 6), (255, 255, 255), .96)
            im.paste(word.convert("L").resize((n - 40, n*2)).filter(ImageFilter.MaxFilter(5)), (k*n + 20, 0))      # road words are painted heavy
    a = np.asarray(im, float)/255
    worn = step(.5*noise(n*4, .1, seed)[:n*2] + .5*noise(n*4, .01, seed + 1, .3)[:n*2], .26, .44)
    worn = np.tile(worn, (1, many//4 + 1))[:, :n*many]
    out = np.zeros((n*2, n*many, 4)) + np.array([226, 224, 214, 0])
    if "40" in names:
        c = names.index("40")*n
        out[:, c:c + n, :3] = YELLOW
    for k, name in enumerate(names):
        if len(name) > 2 and name[0] > "z":                                  # thin strokes must survive the wear
            worn[:, k*n:(k + 1)*n] = .35 + .65*worn[:, k*n:(k + 1)*n]
    out[..., 3] = 255*a*worn
    y, x = np.mgrid[-1:1:n*2j, -1:1:n*1j]
    q = np.hypot(x, y)
    grid = (np.abs(np.sin(x*22)) > .35) & (np.abs(np.sin(y*22)) > .35)
    c = names.index("cover")*n
    out[:, c:c + n, :3] = np.where(((q > .86) | grid)[..., None], (74, 72, 70), (34, 34, 36))
    out[:, c:c + n, 3] = 255*(q < .97)
    return image(out)


PLATES = ("stop", "limit", "crossing", "bend")


def plates(n=512):
    """Japanese traffic signs: stop (a red triangle on its point), the speed limit, a zebra crossing, and a bend ahead."""
    im = Image.new("RGBA", (n*len(PLATES), n), (128, 128, 128, 0))
    d, white, red, blue, yellow = ImageDraw.Draw(im), (244, 244, 240, 255), (200, 24, 30, 255), (22, 70, 160, 255), (250, 196, 20, 255)
    shrink = lambda P, f: [(256 + (x - 256)*f, 236 + (y - 236)*f) for x, y in P]
    tri = [(14, 30), (498, 30), (256, 490)]
    for f, c in ((1, red), (.95, white), (.90, red)):
        m = (256, 183)
        d.polygon([(m[0] + (x - m[0])*f, m[1] + (y - m[1])*f) for x, y in tri], fill=c)
    write(d, "止まれ", "road_jp", (110, 84, 402, 196), white, .95)
    write(d, "STOP", "highway", (170, 206, 342, 276), white, .9)
    x = n
    d.ellipse([x + 10, 10, x + 501, 501], fill=white)
    d.ellipse([x + 18, 18, x + 493, 493], fill=red)
    d.ellipse([x + 76, 76, x + 435, 435], fill=white)
    write(d, "40", "highway", (x + 104, 130, x + 408, 384), blue, .95)
    x = 2*n
    home = [(256, 20), (492, 226), (492, 492), (20, 492), (20, 226)]
    d.polygon([(x + a, b) for a, b in home], fill=blue)
    d.polygon([(x + a, b) for a, b in ((256, 96), (420, 430), (92, 430))], fill=white)
    d.ellipse([x + 236, 156, x + 276, 196], fill=blue)                       # someone walking, from four strokes
    for stroke in (((256, 204), (254, 300)), ((254, 296), (222, 372)), ((254, 296), (290, 368)), ((256, 226), (222, 276)), ((256, 226), (292, 270))):
        d.line([(x + a, b) for a, b in stroke], fill=blue, width=24)
    for k in range(4):
        d.rectangle([x + 128 + k*70, 392, x + 166 + k*70, 420], fill=blue)
    x = 3*n
    d.polygon([(x + 256, 8), (x + 504, 256), (x + 256, 504), (x + 8, 256)], fill=(20, 20, 22, 255))
    d.polygon([(x + 256, 30), (x + 482, 256), (x + 256, 482), (x + 30, 256)], fill=yellow)
    d.line([(x + 226, 390), (x + 226, 290), (x + 290, 210)], fill=(20, 20, 22, 255), width=44, joint="curve")
    d.polygon([(x + 236, 178), (x + 342, 138), (x + 326, 252)], fill=(20, 20, 22, 255))
    return im


def banners(names=NAMES, designs=BILLBOARDS):
    """Long boards for the blocks beside a closed street, two across and eight down, six times as wide as high."""
    known, im = {q[0]: q for q in designs}, Image.new("RGB", (2048, 1368))
    for k, name in enumerate(names[:16]):
        _, role, _, _, back, ink = known.get(name) or (name, "gothic_black", "", "", *designs[k][4:])
        one = Image.new("RGB", (1024, 171), back)
        write(ImageDraw.Draw(one), name, role, (60, 14, 964, 157), ink, .95)
        im.paste(one, (k % 2*1024, k//2*171))
    return im


def lawn(seed, tones=None, n=1024):
    """Park grass: mown, a little worn, and darker than it seems in memory."""
    lo, hi = np.array((tones or ((44, 54, 26), (92, 102, 52))), float)
    a = mix(toned("grass", lo*.5 + hi*.5, n, 1.1, .3), toned("earth", (104, 92, 72), n, 1.0, .5), step(noise(n, .25, seed), .68, .95)*.6)
    return image(a*(.84 + .3*noise(n, .4, seed + 1))[..., None])


def chain_link(n=512):
    y, x = np.mgrid[:n, :n]/n*8*np.pi
    wire = (np.abs(np.sin(x + y)) < .20) | (np.abs(np.sin(x - y)) < .20)
    a = np.zeros((n, n, 4)) + np.array([150, 154, 156, 0])
    a[..., 3] = 255*wire
    return image(a)


def cooler(seed, n=256):
    """The face of a cooling unit: a fan behind its grille, and a slatted side."""
    y, x = np.mgrid[:n, :n]
    a = np.array([186, 186, 178])*(.84 + .2*noise(n, .3, seed))[..., None]
    q = np.hypot(x - 92, y - 128)
    a[q < 82] *= .30
    a[(q < 82) & (q % 12 < 3)] = (128, 128, 124)
    a[(x > 192) & (x < 244) & (y % 16 < 6) & (y > 20) & (y < 236)] *= .45
    a[:5] *= .5; a[-5:] *= .4; a[:, :5] *= .6; a[:, -5:] *= .6
    return image(a)
