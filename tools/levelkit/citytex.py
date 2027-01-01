"""City textures: photographed facades with their windows lit for the night, and signs and walls painted by code. Shop fronts are in stores.py.

The facades and signs come as two pictures, what you see by day and the light they give off at night. All names are invented.
"""
import numpy as np
from PIL import Image, ImageDraw

from photos import FACADES, load, toned
from stores import CREAM, GOLD, GREEN, INK, NAVY, ORANGE, PINK, PLUM, RED, SKY, WHITE, dim, missing, phone, upright, write
from textures import image, mix, noise, step

STYLES = tuple(FACADES)
BAY, FLOOR = 3.2, 3.4                       # metres per window and per storey
GRID = {k: v[2:4] for k, v in FACADES.items()}        # windows across and storeys up in each facade picture
WARM = np.array([(255, 206, 138), (255, 226, 176), (238, 242, 226), (206, 228, 255), (255, 190, 110)], float)
# Rooftop billboards: the large words, their face, the second line, the small print, background, ink
BILLBOARDS = (
    ("KESTREL TYRES", "action", "雨に強い。", "ケストレルタイヤ株式会社", GOLD, INK), ("星空ビール", "poster", "HOSHIZORA LAGER", "お酒は二十歳になってから", NAVY, GOLD),
    ("Umbra Coffee", "script", "ほっとする一杯", "自家焙煎 ウンブラ珈琲", (38, 62, 50), CREAM), ("ORBITO", "outline", "カラオケ オルビト 24時間", "駅前・港湾通り・旧市街", PLUM, WHITE),
    ("半月ホテル", "retro", "HALFMOON HOTEL", "全室オーシャンビュー", (24, 30, 58), (236, 214, 160)), ("タヌマ無線", "gothic_black", "TANUMA RADIO", "音のことなら何でも", WHITE, RED),
    ("VOLTRA", "gothic_black", "明日の電器。", "ボルトラ電器", RED, WHITE), ("ブルーヘロン", "retro", "LIVE JAZZ NIGHTLY", "毎晩 19時開演", (16, 24, 58), (120, 190, 250)),
    ("さとうトラム", "candy", "あまい いちにち。", "ケーキと焼き菓子", PINK, WHITE), ("MIRADOR", "deco", "よく見える毎日へ", "メガネのミラドール", CREAM, NAVY),
    ("Pine & Salt", "script_bold", "港の洋食", "ご予約承ります", (24, 60, 48), CREAM), ("ノヴァ電機", "action", "NOVA DENKI", "冷暖房・工事・修理", SKY, WHITE),
    ("NORDGRIP", "action", "冬の道に、四本の安心。", "スタッドレス 早期割引", INK, GOLD), ("らーめん灯台", "diner", "RAMEN LIGHTHOUSE", "この先 300m 右側 P有", (226, 40, 24), GOLD),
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
LIT = dict(ribbon=.46, punched=.40, glass=.24, flats=.40, brick=.36, fins=.42, stone=.40, piers=.38, office=.44, slab=.34)
HOMES = ("flats", "brick", "punched", "slab")


def facade(style, seed, wall, night):
    """A photographed front: its colours, the light in its windows at night, its relief and how rough it is."""
    rng = np.random.default_rng(seed)
    a = np.asarray(load("facade_" + style), float)
    rough = np.asarray(load(f"facade_{style}_rough", "L").resize((a.shape[1], a.shape[0])), float)
    pane = step(54 - rough, 0, 18)[..., None]                                   # smooth parts are glass
    solid = a[pane[..., 0] < .1]
    tone = solid.mean(0) if len(solid) > a.shape[0]*40 else a.mean((0, 1))*2
    a = a*(1 - pane)*(.35 + .65*np.array(wall, float)/tone) + a*pane*(1.15 if not night else .55)
    a = a.mean((0, 1)) + (a - a.mean((0, 1)))*1.22
    relief, slick = load(f"facade_{style}_relief"), image(np.dstack([rough*0, np.clip(rough*1.2, 14, 255), rough*0]))
    if not night:
        return image(a), None, relief, slick
    n, (cols, rows) = a.shape[0], GRID[style]
    light = np.zeros((rows, cols, 3))
    for row in range(rows):
        on, warm = False, WARM[0]
        for col in range(cols):
            if col == 0 or style in HOMES or rng.random() < .3:                 # offices light up in runs, homes one by one
                on, warm = rng.random() < LIT[style], WARM[rng.integers(len(WARM))]
            light[row, col] = warm/255*on*rng.uniform(.45, 1)
    wide = n//cols
    bare = 1 - sum(pane[:, k*wide:(k + 1)*wide, 0].mean(0) for k in range(cols))/cols
    wall_at = int(np.argmax(np.convolve(np.tile(bare, 3), np.ones(wide//5), "same")[wide:2*wide]))       # the wall between two windows
    lamp = light[np.minimum(np.arange(n)*rows//n, rows - 1)][:, (np.arange(n) - wall_at)*cols//n % cols]
    inside = np.asarray(load("facade_" + style), float)
    seen = inside.mean(2, keepdims=True)/max(1, np.median(inside[pane[..., 0] > .6]))            # furniture and blinds show against the light
    fall = (1.05 - .45*((np.arange(n)*rows/n) % 1))[:, None, None]
    return image(a), image(np.array([150, 150, 150])*(.55 if style == "glass" else 1)*np.clip(seen, .15, 1.5)*lamp*pane*fall), relief, slick


def signs(names=NAMES):
    """Rooftop billboards, four across and four down, each twice as wide as high."""
    known = {q[0]: q for q in BILLBOARDS}
    im = Image.new("RGB", (4096, 2048))
    for k, name in enumerate(names[:16]):
        plain = ("gothic_black", "", phone(k), *BILLBOARDS[k][4:])           # a name of the level's own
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


def blades():
    """Sixteen upright signs, eight across and two down, written from top to bottom."""
    im = Image.new("RGB", (256*BLADES_ACROSS, 1024*BLADES_DOWN))
    for k, (name, role, foot, back, ink) in enumerate(BLADES):
        x, y = k % BLADES_ACROSS*256, k//BLADES_ACROSS*1024
        d = ImageDraw.Draw(im)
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
    """Overhead direction signs, one row each: straight on to the first place, turn off to the second."""
    im = Image.new("RGB", (2048, 512*max(1, len(rows))), (16, 92, 66))
    d, white = ImageDraw.Draw(im), (242, 246, 242)
    for k, (ahead, turn) in enumerate(rows):
        y = k*512
        d.rounded_rectangle([20, y + 20, 2027, y + 491], 44, outline=white, width=12)
        d.line([(1180, y + 32), (1180, y + 480)], fill=white, width=8)
        d.polygon([(140, y + 400), (140, y + 220), (88, y + 220), (176, y + 108), (264, y + 220), (212, y + 220), (212, y + 400)], fill=white)
        d.line([(1300, y + 400), (1300, y + 280), (1432, y + 168)], fill=white, width=64, joint="curve")
        d.polygon([(1380, y + 100), (1504, y + 104), (1492, y + 232)], fill=white)
        place(d, ahead, (320, y + 80, 1140, y + 432), white)
        place(d, turn, (1540, y + 80, 1990, y + 432), white)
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


def marks(seed, n=512):
    """Road paint in four cells: a word, straight on, turn right, and a round cover."""
    im = Image.new("L", (n*4, n*2))
    d = ImageDraw.Draw(im)
    word = Image.new("L", (n, n//2))
    write(ImageDraw.Draw(word), "SLOW", "highway", (34, 4, n - 34, n//2 - 4), 255, .95)
    im.paste(word.resize((n, n*2)), (0, 0))
    for k in (1, 2):
        x = k*n + n//2
        if k == 1:
            d.rectangle([x - 42, 430, x + 42, 1000], fill=255)
            d.polygon([(x, 20), (x - 180, 450), (x + 180, 450)], fill=255)
        else:
            d.rectangle([x - 120, 430, x - 36, 1000], fill=255)
            d.rectangle([x - 120, 330, x + 60, 470], fill=255)
            d.polygon([(x + 230, 400), (x + 40, 170), (x + 40, 630)], fill=255)
    a = np.asarray(im, float)/255
    worn = step(.5*noise(n*4, .1, seed)[:n*2] + .5*noise(n*4, .01, seed + 1, .3)[:n*2], .26, .44)
    out = np.zeros((n*2, n*4, 4)) + np.array([226, 224, 214, 0])
    out[..., 3] = 255*a*worn
    y, x = np.mgrid[-1:1:n*2j, -1:1:n*1j]
    q = np.hypot(x, y)
    grid = (np.abs(np.sin(x*22)) > .35) & (np.abs(np.sin(y*22)) > .35)
    out[:, n*3:, :3] = np.where(((q > .86) | grid)[..., None], (74, 72, 70), (34, 34, 36))
    out[:, n*3:, 3] = 255*(q < .97)
    return image(out)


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
