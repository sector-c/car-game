"""The stores of a city: 48 invented businesses, their shop fronts and every sign they hang out.

Two pictures hold them all, eight stores across and six down. `fronts` is the wall at street level: glass, door, name board,
and what is stuck on the window. `hung` is the art for what stands off the wall: raised boards, awnings, round signs, boards on the
pavement and paper lanterns. city.py builds those shapes. Every picture comes with the light it gives off at night.
"""
import os
import sys
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from photos import load
from textures import image

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "signkit"))
from fonts import face, missing          # noqa: E402
from icons import stamp                  # noqa: E402

ACROSS, DOWN = 8, 6
CELL_W, CELL_H = 512, 640               # one shop front, 3.2 m wide and 4 m high
ART_H = 320                             # one store's hung signs: the board on top, the small ones below
BOARD = (0, 0, 512, 192)                # where each lies in its cell
DISC, STAND, LANTERN = (0, 192, 128, 320), (128, 192, 224, 320), (224, 192, 384, 320)

CREAM, INK, RED, NAVY, GREEN, WHITE = (248, 240, 218), (30, 28, 32), (196, 32, 30), (20, 44, 104), (16, 92, 66), (250, 250, 246)
GOLD, ORANGE, PLUM, SKY, PINK, WOOD = (246, 194, 44), (232, 98, 28), (84, 36, 104), (40, 130, 196), (240, 130, 160), (92, 58, 36)


@dataclass(frozen=True)
class Store:
    name: str                           # the large words
    font: str                           # a role in signkit/fonts.py
    other: str                          # the name again in the other script
    other_font: str
    trade: str                          # what it sells, in small letters
    mark: str                           # one or two characters for the round sign and the emblem
    back: tuple
    ink: tuple
    accent: tuple
    shape: str = "flat"                 # flat: painted on the wall. box: raised. tall: above the canopy. awning: cloth
    layout: str = "centre"              # centre, emblem, block, strips or split
    extra: str = ""                     # any of: disc, stand, lantern, noren
    hours: str = "10:00–20:00"
    icon: str = ""                      # a pictogram from signkit/icons, drawn instead of the mark


STORES = (
    Store("麺処 なぎ", "brush", "NAGI NOODLES", "tall", "手打ち中華そば", "麺", WOOD, CREAM, RED, "flat", "centre", "noren lantern stand", "11:00–23:00"),
    Store("Umbra Coffee", "script", "ウンブラ珈琲", "retro", "自家焙煎珈琲", "珈", (38, 62, 50), CREAM, GOLD, "awning", "centre", "disc stand", "7:00–19:00"),
    Store("ケストレルタイヤ", "poster", "KESTREL TYRES", "slab", "タイヤ・ホイール・車検", "K", GOLD, INK, RED, "tall", "strips", "", "9:00–19:00"),
    Store("紙月書房", "retro", "Paper Moon Books", "deco", "古書・新刊・文具", "本", CREAM, NAVY, RED, "flat", "emblem", "stand"),
    Store("VOLTRA", "gothic_black", "ボルトラ電器", "gothic_black", "テレビ・オーディオ・修理", "電", RED, WHITE, GOLD, "tall", "strips", "", "10:00–21:00"),
    Store("さとうトラム", "candy", "Sugar Tram", "script", "ケーキと焼き菓子", "ケ", PINK, WHITE, (120, 40, 60), "awning", "centre", "disc stand"),
    Store("OKTO", "neon", "オクト", "outline", "カクテルバー 2F", "8", (22, 18, 34), (255, 120, 70), (90, 200, 230), "flat", "centre", "disc", "19:00–4:00"),
    Store("24マート", "gothic_black", "TWENTY-FOUR MART", "highway", "おにぎり・弁当・ATM", "24", WHITE, PLUM, GOLD, "box", "split", "", "24時間営業"),
    Store("アオサギ舎", "round", "AOSAGI CLEANERS", "tall", "クリーニング・即日仕上げ", "洗", SKY, WHITE, WHITE, "box", "block", "stand", "8:00–19:00"),
    Store("タヌマ無線", "gothic_black", "TANUMA RADIO", "seventies", "部品・無線機・真空管", "無", (236, 232, 214), (28, 60, 130), RED, "tall", "block", ""),
    Store("ナギサキ薬局", "round", "NAGISAKI PHARMACY", "highway", "処方せん受付", "薬", WHITE, GREEN, GREEN, "box", "block", "disc", "9:00–20:00"),
    Store("とらつぐみ", "brush", "TORATSUGUMI", "tall", "大衆居酒屋", "酒", INK, GOLD, RED, "flat", "block", "noren lantern stand", "17:00–2:00"),
    Store("鮨 はとば", "brush", "SUSHI HATOBA", "deco", "江戸前・出前承ります", "鮨", CREAM, INK, NAVY, "box", "centre", "noren", "11:30–22:00"),
    Store("すずめ丸", "brush", "YAKITORI SUZUMEMARU", "tall", "炭火焼鳥", "鳥", RED, CREAM, INK, "flat", "block", "noren lantern", "17:00–24:00"),
    Store("らーめん灯台", "diner", "RAMEN LIGHTHOUSE", "slab", "味噌・塩・とんこつ", "ラ", (226, 40, 24), GOLD, WHITE, "tall", "strips", "lantern stand", "11:00–3:00"),
    Store("カラオケ オルビト", "outline", "KARAOKE ORBITO", "seventies", "全50室・飲み放題", "歌", PLUM, WHITE, GOLD, "tall", "centre", "", "11:00–5:00"),
    Store("GAME NOVA", "action", "ゲームセンター ノヴァ", "action", "対戦台・メダル・レース", "G", (18, 26, 92), (90, 230, 240), (250, 90, 170), "box", "strips", "disc", "10:00–24:00"),
    Store("花舗 すみれ野", "retro", "Sumireno Flowers", "script", "花束・鉢植え・配達", "花", (236, 240, 222), (104, 50, 130), GREEN, "awning", "centre", "stand", "9:30–19:00"),
    Store("HALFMOON RECORDS", "seventies", "中古レコード", "diner", "ジャズ・ソウル・歌謡曲", "盤", ORANGE, CREAM, INK, "flat", "emblem", "disc stand", "12:00–21:00"),
    Store("ミラドール", "gothic_black", "MIRADOR OPTICAL", "tall", "メガネ・コンタクト", "眼", (228, 234, 238), (24, 70, 130), RED, "box", "emblem", "disc"),
    Store("こむぎ灯", "retro", "KOMUGIBI BAKERY", "slab", "石窯パン工房", "パ", (236, 206, 150), (110, 54, 24), RED, "awning", "centre", "stand", "7:00–18:00"),
    Store("理容カワセミ", "round", "BARBER KAWASEMI", "deco", "カット・顔そり", "理", WHITE, NAVY, RED, "flat", "split", "stand", "9:00–19:00"),
    Store("写真館ランタン", "retro", "LANTERN FILMS", "deco", "証明写真・現像", "写", (34, 34, 38), (246, 226, 160), ORANGE, "box", "emblem", ""),
    Store("釣具うみどり", "poster", "UMIDORI TACKLE", "stencil", "えさ・竿・氷", "釣", (10, 70, 110), WHITE, GOLD, "tall", "block", "stand", "4:00–19:00"),
    Store("ペダル坂", "pop", "PEDALZAKA CYCLES", "seventies", "自転車・修理・空気無料", "輪", (20, 130, 90), WHITE, GOLD, "awning", "centre", "stand"),
    Store("てっぱん丸", "pop", "OKONOMIYAKI", "slab", "お好み焼き・もんじゃ", "鉄", (250, 214, 60), RED, INK, "tall", "centre", "noren lantern", "11:30–23:00"),
    Store("のぼり屋酒店", "poster", "NOBORIYA LIQUOR", "stencil", "地酒・ビール・たばこ", "酒", (24, 44, 72), CREAM, RED, "box", "block", ""),
    Store("質 まるほし", "gothic_black", "PAWN & GOLD", "slab", "高価買取・即現金", "質", GOLD, RED, INK, "tall", "block", "disc"),
    Store("ハルカゼ不動産", "gothic", "HARUKAZE ESTATE", "highway", "貸室・貸店舗・駐車場", "家", (36, 150, 84), WHITE, GOLD, "box", "strips", "stand"),
    Store("しおかぜ歯科", "round", "DENTAL CLINIC", "highway", "予約制・土曜診療", "歯", WHITE, SKY, PINK, "flat", "emblem", "disc", "9:30–18:30"),
    Store("ガラム街", "diner", "GARAM CURRY", "slab", "本格カレーとナン", "辛", (170, 30, 20), GOLD, (30, 110, 60), "tall", "centre", "stand", "11:00–22:00"),
    Store("Pine & Salt", "script_bold", "パインとソルト", "retro", "洋食・ワイン", "P", (24, 60, 48), CREAM, GOLD, "awning", "centre", "stand", "11:30–22:00"),
    Store("立呑み ハーバー", "marker", "HARBOUR GIN", "stencil", "ジン・生ビール 380円", "呑", (40, 48, 58), CREAM, GOLD, "flat", "split", "lantern", "16:00–1:00"),
    Store("Blue Heron", "deco", "ブルーヘロン", "retro", "ジャズと酒", "青", (16, 24, 58), (120, 190, 250), GOLD, "box", "centre", "disc", "18:00–2:00"),
    Store("JUNCTION", "stencil", "古着ジャンクション", "gothic_black", "買取・販売・お直し", "古", (186, 176, 150), INK, ORANGE, "flat", "strips", "stand", "12:00–20:00"),
    Store("オクターヴ楽器", "gothic", "OCTAVE MUSIC", "deco", "ピアノ・ギター・教室", "音", INK, WHITE, GOLD, "box", "emblem", ""),
    Store("くろがね商店", "poster", "KUROGANE HARDWARE", "stencil", "金物・工具・合鍵", "金", (210, 206, 196), INK, RED, "flat", "block", "", "8:30–18:30"),
    Store("とうふ しらゆき", "brush", "SHIRAYUKI TOFU", "deco", "豆腐・油揚げ・豆乳", "豆", WHITE, NAVY, NAVY, "awning", "centre", "noren", "6:00–17:00"),
    Store("和菓子 ほしくず", "retro", "HOSHIKUZU SWEETS", "deco", "どら焼き・羊羹・団子", "菓", (100, 40, 62), CREAM, PINK, "box", "centre", "noren"),
    Store("NORDGRIP", "race", "ノルドグリップ", "gothic_black", "スポーツ用品・スキー", "N", GOLD, INK, INK, "tall", "split", ""),
    Store("ラリータイム模型", "action", "RALLYTIME HOBBY", "slab", "プラモデル・ラジコン", "模", NAVY, GOLD, RED, "box", "emblem", "stand", "11:00–20:00"),
    Store("ぱりぱり軒", "pop", "GYOZA PARIPARI", "slab", "餃子・炒飯・持ち帰り", "餃", WHITE, RED, GOLD, "tall", "block", "lantern", "11:00–24:00"),
    Store("ドーナツころん", "pop", "KORON DONUTS", "candy", "揚げたて 120円", "ド", (130, 214, 206), (110, 50, 30), PINK, "awning", "centre", "disc stand"),
    Store("Lumika", "script", "ネイル・まつげ", "round", "ネイルサロン 3F", "爪", (250, 226, 230), (190, 50, 110), GOLD, "flat", "centre", "stand", "11:00–21:00"),
    Store("占い 星の窓", "marker", "TAROT & PALMS", "deco", "手相・タロット", "占", (52, 26, 92), (250, 220, 130), PINK, "box", "emblem", "stand", "14:00–24:00"),
    Store("くつ あしおと", "round", "ASHIOTO SHOES", "tall", "紳士靴・修理・合鍵", "靴", (120, 76, 42), CREAM, GOLD, "flat", "split", ""),
    Store("トキノワ時計店", "retro", "TOKINOWA WATCHES", "deco", "電池交換・修理", "時", (20, 66, 60), (240, 214, 140), WHITE, "tall", "emblem", "disc"),
    Store("ゆけむり湯", "brush", "PUBLIC BATH", "tall", "銭湯・サウナ・薬湯", "ゆ", (30, 74, 140), WHITE, RED, "flat", "centre", "noren", "15:00–24:00"),
)
assert len(STORES) == ACROSS*DOWN


# ---------------------------------------------------------------- lettering
def write(d, text, role, box, ink, most=.8, align="middle", **more):
    """Text as large as the box allows. align: start, middle or end of the box."""
    if lost := missing(role, text):
        raise ValueError(f"the face {role!r} cannot write {lost!r} of {text!r}")
    x0, y0, x1, y1 = box
    l, t, r, b = d.textbbox((0, 0), text, font=face(role, 100))
    f = face(role, max(6, int(100*min((x1 - x0)/(r - l), (y1 - y0)*most/(b - t)))))
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    x = {"start": x0 - l, "middle": (x0 + x1 - l - r)/2, "end": x1 - r}[align]
    d.text((x, (y0 + y1 - t - b)/2), text, font=f, fill=ink, **more)


TURNED = "ー−-–—〜~…()()「」"            # these lie along the line, so they turn with it
SMALL = "ぁぃぅぇぉっゃゅょァィゥェォッャュョヵヶ"


def upright(im, text, role, box, ink, most=.9):
    """Text from top to bottom, one character to a cell, as Japanese signs are written."""
    if lost := missing(role, text):
        raise ValueError(f"the face {role!r} cannot write {lost!r} of {text!r}")
    x0, y0, x1, y1 = box
    each = (y1 - y0)/len(text)
    # One size for the whole word, set by its widest and its highest character
    probe = [face(role, 100).getbbox(c) for c in text if not c.isspace()]
    size = int(100*min((x1 - x0)/max(r - l for l, _, r, _ in probe), each*most/max(b - t for _, t, _, b in probe)))
    f = face(role, max(6, size))
    for k, c in enumerate(text):
        l, t, r, b = f.getbbox(c)
        if c.isspace() or r <= l:
            continue
        m = Image.new("L", (int(r - l) + 2, int(b - t) + 2))
        ImageDraw.Draw(m).text((1 - l, 1 - t), c, font=f, fill=255)
        if c in TURNED:
            m = m.transpose(Image.Transpose.ROTATE_270)
        x, y = (x0 + x1 - m.width)/2, y0 + (k + .5)*each - m.height/2
        if c in SMALL:                  # small kana sit toward the top right
            x, y = x + size*.10, y - size*.10
        im.paste(Image.new("RGB", m.size, ink), (int(x), int(y)), m)


def wares(s):
    """What a store sells, one thing at a time."""
    return s.trade.split(", ") if s.trade.isascii() else s.trade.replace(" ", "・").split("・")


def dim(c, k):
    return tuple(int(v*k) for v in c)


def phone(k):
    return f"TEL 00-{2130 + k*137 % 7000:04d}-{1009 + k*733 % 8000:04d}"            # no Japanese number starts with 00


# What is stuck on shop windows and written on the boards outside. usa.py has the same for an American city
WORDS = dict(
    posters=(("大売出し", RED, GOLD), ("SALE", GOLD, RED), ("求人", WHITE, NAVY), ("新発売", SKY, WHITE), ("半額", RED, WHITE), ("祭", NAVY, CREAM), ("OPEN", GREEN, WHITE), ("特価", GOLD, INK)),
    stand=("営業中", "本日のおすすめ"), price=lambda k: f"{(k*7 % 12 + 4)*100 - 20}円〜", hours="営業時間", phone=phone, lantern=True,
)


# ---------------------------------------------------------------- one sign
def badge(im, s, box, ink, most=.95):
    """A store's pictogram, or its mark where it has none."""
    if s.icon:
        return stamp(im, s.icon, box, ink)
    write(ImageDraw.Draw(im), s.mark, s.font if not missing(s.font, s.mark) else "gothic_black", box, ink, most)


def sign(im, box, s, k, tel=phone):
    """A store's name board in any box, laid out its own way, with the small print a real one has."""
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    at = lambda a, b, c, e: (x0 + w*a, y0 + h*b, x0 + w*c, y0 + h*e)
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=s.back)
    small = s.ink
    if s.layout == "centre":
        write(d, s.name, s.font, at(.05, .06, .95, .68), s.ink)
        d.line([x0 + w*.06, y0 + h*.72, x1 - w*.06, y0 + h*.72], fill=s.accent, width=max(2, int(h*.02)))
        write(d, s.other, s.other_font, at(.06, .75, .50, .96), small, align="start")
        write(d, s.trade, "gothic", at(.54, .76, .94, .95), small, align="end")
    elif s.layout == "emblem":
        r = h*.36
        cx, cy = x0 + h*.48, y0 + h*.5
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=s.accent)
        badge(im, s, (cx - r*.66, cy - r*.7, cx + r*.66, cy + r*.7), s.back)
        left = (h*.96)/w
        write(d, s.trade, "gothic", at(left, .07, .96, .25), small, align="start")
        write(d, s.name, s.font, at(left, .26, .96, .74), s.ink, .88)
        write(d, s.other, s.other_font, at(left, .77, .96, .95), small, align="start")
    elif s.layout == "block":
        d.rectangle(at(0, 0, h/w, 1), fill=s.accent)
        on = s.back if sum(abs(a - b) for a, b in zip(s.back, s.accent)) > 90 else s.ink if s.ink != s.accent else WHITE
        badge(im, s, at(.03, .1, h/w - .03, .9), on, .9)
        write(d, s.name, s.font, at(h/w + .03, .06, .97, .66), s.ink, .88)
        write(d, s.trade, "gothic", at(h/w + .03, .72, .97, .93), small, align="start", most=.85)
    elif s.layout == "strips":
        d.rectangle(at(0, 0, 1, .22), fill=s.accent)
        on = s.back if sum(abs(a - b) for a, b in zip(s.back, s.accent)) > 90 else s.ink
        write(d, s.trade, "gothic", at(.04, .01, .96, .21), on)
        write(d, s.name, s.font, at(.04, .25, .96, .76), s.ink, .9)
        write(d, s.other, s.other_font, at(.04, .79, .50, .97), small, align="start")
        write(d, tel(k), "gothic", at(.54, .79, .96, .97), small, align="end")
    elif s.layout == "split":
        d.polygon([(x0 + w*.70, y0), (x1, y0), (x1, y1), (x0 + w*.60, y1)], fill=s.accent)
        on = s.ink if sum(abs(a - b) for a, b in zip(s.ink, s.accent)) > 90 else s.back
        write(d, s.name, s.font, at(.03, .08, .62, .70), s.ink, .9)
        write(d, s.other, s.other_font, at(.03, .75, .58, .95), small, align="start")
        for row, part in enumerate(wares(s)[:3]):
            write(d, part, "gothic_black", at(.71, .06 + row*.30, .97, .34 + row*.30), on, .72)
    else:
        raise ValueError(f"{s.name}: no layout {s.layout!r}")


def striped(im, box, s, k):
    """An awning seen from the front: cloth in stripes, the name on a plain band, a cut edge below."""
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    n = 8 + k % 3*2
    for i in range(n):
        d.rectangle([x0 + (x1 - x0)*i/n, y0, x0 + (x1 - x0)*(i + 1)/n - 1, y1 - 1], fill=s.back if i % 2 else dim(WHITE, .94) if s.back != WHITE else s.accent)
    low = y0 + (y1 - y0)*.36
    d.rectangle([x0, low, x1 - 1, y1 - 1], fill=s.back)
    write(d, s.name, s.font, (x0 + 24, low + 2, x1 - 24, y1 - 34), s.ink, .86)
    write(d, f"{s.other}  {s.trade}" if not missing("gothic", s.other) else s.trade, "gothic", (x0 + 30, y1 - 32, x1 - 30, y1 - 6), s.ink)


# ---------------------------------------------------------------- the two pictures
def cells(items):
    for k, s in enumerate(items):
        yield k, s, k % ACROSS, k//ACROSS


def hung(night, items=STORES, words=WORDS):
    """Art for the signs that stand off the wall."""
    im = Image.new("RGB", (ACROSS*CELL_W, DOWN*ART_H), (48, 46, 46))
    gain = np.zeros((im.height, im.width, 1))
    for k, s, col, row in cells(items):
        x, y = col*CELL_W, row*ART_H
        put = lambda box: (x + box[0], y + box[1], x + box[2], y + box[3])
        (striped if s.shape == "awning" else sign)(im, put(BOARD), s, k, *(() if s.shape == "awning" else (words["phone"],)))
        d = ImageDraw.Draw(im)
        def lit(box, v):
            a, b, c, e = put(box)
            gain[b:e, a:c] = v
        lit(BOARD, .16 if s.shape == "awning" else .78)
        a, b, c, e = put(DISC)
        d.rectangle([a, b, c - 1, e - 1], fill=s.ink)
        d.ellipse([a + 6, b + 6, c - 7, e - 7], fill=s.back)
        badge(im, s, (a + 26, b + 14 if s.icon else b + 18, c - 26, e - 42), s.ink)
        write(d, s.other if not missing("gothic", s.other) else s.name, "gothic", (a + 24, e - 42, c - 24, e - 22), s.ink)
        lit(DISC, .75)
        a, b, c, e = put(STAND)
        board = (34, 48, 42) if k % 2 else dim(WHITE, .95)
        chalk = (244, 240, 226) if k % 2 else INK
        d.rectangle([a, b, c - 1, e - 1], fill=board, outline=WOOD if k % 2 else s.back, width=5)
        for r, (text, role, tone) in enumerate(((words["stand"][0 if k % 3 else 1], "marker", GOLD if k % 2 else RED), (s.trade.split(", " if s.trade.isascii() else "・")[0], "marker", chalk), (s.hours, "gothic", chalk),
                                              (words["price"](k), "marker", GOLD if k % 2 else RED))):
            write(d, text, role, (a + 10, b + 8 + r*28, c - 10, b + 34 + r*28), tone, .84)
        lit(STAND, .14)
        if not words["lantern"]:
            continue
        a, b, c, e = put(LANTERN)
        d.rectangle([a, b, c - 1, e - 1], fill=(206, 34, 22))
        word = s.mark*2 if len(s.mark) == 1 and s.font == "brush" else "らーめん" if "麺" in s.mark or "ラ" in s.mark else "営業中"
        for t in range(2):              # once on each side of the lantern
            upright(im, word, "brush", (a + 80*t + 18, b + 18, a + 80*t + 62, e - 18), CREAM if k % 2 else INK)
        for t in range(b, e, 9):
            d.line([a, t, c, t], fill=(158, 22, 16), width=1)
        d.rectangle([a, b, c - 1, b + 11], fill=INK)
        d.rectangle([a, e - 12, c - 1, e - 1], fill=INK)
        lit(LANTERN, .85)
    return im, image(np.asarray(im, float)*gain) if night else None


def fronts(seed, night, items=STORES, words=WORDS):
    """The walls at street level."""
    rng = np.random.default_rng(seed)
    w, h = ACROSS*CELL_W, DOWN*CELL_H
    im, gl = Image.new("RGB", (w, h), (70, 68, 66)), Image.new("RGB", (w, h))
    rooms = load("facade_office")
    for k, s, col, row in cells(items):
        x, y = col*CELL_W, row*CELL_H
        d, g = ImageDraw.Draw(im), ImageDraw.Draw(gl)
        frame = [(54, 56, 60), (96, 72, 50), (150, 150, 148), dim(s.back, .45)][k % 4]
        d.rectangle([x, y, x + CELL_W - 1, y + CELL_H - 1], fill=frame)
        # Above the glass: the painted board, or the plain wall behind a raised one
        top = (x + 14, y + 26, x + CELL_W - 14, y + 184)
        if s.shape == "flat":
            sign(im, top, s, k, words["phone"])
            if night:
                sign(gl, top, s, k, words["phone"])
                gl.paste(image(np.asarray(gl.crop(top), float)*.72), top[:2])
            d, g = ImageDraw.Draw(im), ImageDraw.Draw(gl)
        else:
            d.rectangle(top, fill=dim(s.back, .55))
            for t in range(top[0], top[2], 24):
                d.line([t, top[1], t, top[3]], fill=dim(s.back, .48), width=2)
        # Behind the glass: a storey of the office photo with its furniture and people. Where the door is differs
        door = (.64, .93) if k % 3 == 0 else (.07, .34) if k % 3 == 1 else (.38, .62)
        doors = (x + int(CELL_W*door[0]), x + int(CELL_W*door[1]))
        panes = [p for p in ((x + 22, doors[0] - 14), doors, (doors[1] + 14, x + CELL_W - 22)) if p[1] - p[0] > 40]
        low = y + CELL_H - 30
        for x0, x1 in panes:
            is_door = (x0, x1) == doors
            bottom = low + 20 if is_door else low - (0 if k % 2 else 70)           # some windows have a wall below them
            size = (x1 - x0, bottom - y - 206)
            r, c = int(rng.integers(8))*256, int(rng.integers(0, 2048 - 400))
            view = np.asarray(rooms.crop((c, r + 14, c + max(40, int((x1 - x0)*.5)), r + 244)).resize(size, Image.LANCZOS), float)
            seen = view.mean(2, keepdims=True)/np.median(view)
            fall = np.linspace(1.15, .6, size[1])[:, None, None]
            if night:
                tone = np.array([(250, 214, 160), (214, 232, 250), (255, 196, 120), (244, 240, 224)][(k*5 + k//8) % 4])
                im.paste((16, 17, 20), (x0, y + 206, x1, bottom))
                gl.paste(image(tone*.58*np.clip(seen, .12, 1.5)*fall), (x0, y + 206))
            else:
                im.paste(image(view*1.5*fall + np.array([14, 18, 22])), (x0, y + 206))
            d, g = ImageDraw.Draw(im), ImageDraw.Draw(gl)
            if is_door:
                d.rectangle([x1 - 20, y + 400, x1 - 14, y + 470], fill=(190, 190, 184))
            elif x1 - x0 > 200:
                for q, t in ((d, frame), (g, (0, 0, 0))):
                    q.rectangle([(x0 + x1)//2 - 4, y + 206, (x0 + x1)//2 + 4, bottom], fill=t)
        # Words on the largest window, posters on it, and the opening hours by the door
        x0, x1 = max((p for p in panes if p != doors), key=lambda p: p[1] - p[0])
        def stuck(draw):
            for q, e, v in ((im, d, .9), (gl, g, .42 if night else 0)):
                draw(q, e, v)
        text = s.trade.replace("・", " ").replace(", ", "  ")
        stuck(lambda q, e, v: (e.rectangle([x0, y + 208, x1, y + 250], fill=dim(s.back, v)), write(e, text, "gothic_black", (x0 + 10, y + 210, x1 - 10, y + 248), dim(s.ink, v), .8)))
        printed = bool(words.get("pictures")) and k % 3 and x1 - x0 > 200          # a printed advertisement in the corner of the window
        for t in range(int(rng.integers(1, 4))):
            word, back, ink = words["posters"][int(rng.integers(len(words["posters"])))]
            px, py = x0 + 12 + t*82, y + 388 + int(rng.integers(-16, 16))
            if px + 70 > x1 - (126 if printed else 8):
                break
            def poster(q, e, v, px=px, py=py, word=word, back=back, ink=ink):
                e.rectangle([px, py, px + 70, py + 100], fill=dim(back, v*.9))
                if missing("pop", word) or word.isascii():
                    write(e, word, "gothic_black", (px + 6, py + 10, px + 64, py + 60), dim(ink, v))
                else:
                    upright(q, word, "poster", (px + 16, py + 6, px + 54, py + 94), dim(ink, v))
            stuck(poster)
        if printed:
            for q, v in ((im, 1), (gl, .5 if night else 0)):
                q.paste(image(np.asarray(words["pictures"](k), float)*v), (x1 - 118, y + 262))
        cx = (doors[0] + doors[1])//2
        stuck(lambda q, e, v: (e.rectangle([cx - 54, y + 480, cx + 54, y + 538], fill=dim(CREAM, v)),
                               write(e, words["hours"] if k % 2 else "OPEN", "gothic", (cx - 46, y + 484, cx + 46, y + 508), dim(RED, v)),
                               write(e, s.hours, "gothic", (cx - 48, y + 510, cx + 48, y + 534), dim(INK, v))))
        if "noren" in s.extra:          # a split curtain over the door
            cloth = s.accent if sum(s.accent) < 560 else NAVY
            n = 3
            a0, a1 = doors[0] - 10, doors[1] + 10
            word = (s.mark*3 if len(s.mark) == 1 else s.mark)
            for t in range(n):
                q0, q1 = a0 + (a1 - a0)*t/n, a0 + (a1 - a0)*(t + 1)/n - 4
                for q, v in ((d, 1), (g, .30 if night else 0)):
                    q.rectangle([q0, y + 210, q1, y + 310], fill=dim(cloth, v))
                    write(q, word[t], "brush", (q0 + 5, y + 222, q1 - 5, y + 300), dim(WHITE, v), .9)
        d.rectangle([x, y, x + 9, y + CELL_H], fill=(104, 100, 94))
        d.rectangle([x, y + CELL_H - 12, x + CELL_W, y + CELL_H], fill=(64, 62, 60))
    return im, gl if night else None
