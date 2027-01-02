"""The sign faces by role, so a sign names a job ("highway", "brush") and not a file.

    from fonts import face, pick
    f = face("highway", 64)             # a Pillow font
    f = pick("らーめん", 64, "diner", "gothic")    # the first of these faces that has every character

`python3 fonts.py` checks every file, licence and role. `python3 fonts.py sheet.png` also draws the specimen sheet.
"""
import functools
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
# role: file, whether it has kanji and kana, what it is for
FACES = {
    # road signs
    "highway": ("overpass/Overpass-Bold.ttf", False, "US highway signs; also the place names in Latin letters on Japanese ones"),
    "autobahn": ("dinish/DINish-Bold.ttf", False, "German road signs, number plates, warning plates"),
    "autobahn_narrow": ("dinish/DINishCondensed-Bold.ttf", False, "long names on German road signs, height and width limits"),
    "road_jp": ("bizudpgothic/BIZUDPGothic-Bold.ttf", True, "Japanese road, station and public signs; small print"),
    # Japanese shop signs
    "gothic": ("mplus1p/MPLUS1p-Bold.ttf", True, "plain modern shop signs, phone numbers, opening hours"),
    "gothic_black": ("mplus1p/MPLUS1p-Black.ttf", True, "electronics, sale boards, chains"),
    "poster": ("delagothicone/DelaGothicOne-Regular.ttf", True, "very heavy: tyres, liquor, karaoke"),
    "brush": ("yujiboku/YujiBoku-Regular.ttf", True, "brush writing: noodles, sushi, izakaya, lanterns"),
    "retro": ("kaiseidecol/KaiseiDecol-Bold.ttf", True, "old coffee houses, sweets, bookshops"),
    "round": ("zenmarugothic/ZenMaruGothic-Black.ttf", True, "rounded: clinics, pharmacies, cleaners, bakeries"),
    "pop": ("mochiypopone/MochiyPopOne-Regular.ttf", True, "cheerful: snacks, toys, discount shops"),
    "diner": ("rocknrollone/RocknRollOne-Regular.ttf", True, "ramen, curry, family restaurants"),
    "action": ("reggaeone/ReggaeOne-Regular.ttf", True, "jagged: arcades, toy and hobby shops"),
    "outline": ("rampartone/RampartOne-Regular.ttf", True, "standing letters with a shadow side: arcades, karaoke. Large sizes only"),
    "marker": ("yuseimagic/YuseiMagic-Regular.ttf", True, "written with a marker: price cards, menus, notices"),
    "led": ("dotgothic16/DotGothic16-Regular.ttf", True, "dot matrix: moving text, bus and parking displays"),
    "candy": ("cherrybombone/CherryBombOne-Regular.ttf", False, "bubbly kana and Latin, no kanji: sweets, toys"),
    # Latin shop signs
    "race": ("saira/SairaExpanded-Bold.ttf", False, "wide and squared: race gantries, tyre makers, motorsport boards"),
    "upright": ("bungee/Bungee-Regular.ttf", False, "made for upright signs with stacked letters"),
    "tall": ("bebasneue/BebasNeue-Regular.ttf", False, "narrow capitals: cinemas, gyms, clothes"),
    "slab": ("alfaslabone/AlfaSlabOne-Regular.ttf", False, "heavy slab: workshops, burgers, hardware"),
    "stencil": ("sairastencilone/SairaStencilOne-Regular.ttf", False, "stencil: garages, vintage clothes, warehouses"),
    "deco": ("limelight/Limelight-Regular.ttf", False, "1930s theatre: cinemas, jazz bars"),
    "neon": ("monoton/Monoton-Regular.ttf", False, "triple lines like neon tube: bars, clubs. Large sizes only"),
    "seventies": ("righteous/Righteous-Regular.ttf", False, "records, arcades, diners"),
    "script": ("pacifico/Pacifico-Regular.ttf", False, "painted script: cafes, surf shops, ice cream"),
    "script_bold": ("lobster/Lobster-Regular.ttf", False, "bold script: restaurants, bars"),
}


@functools.lru_cache(maxsize=None)
def face(role, size):
    return ImageFont.truetype(os.path.join(HERE, FACES[role][0]), size)


@functools.lru_cache(maxsize=None)
def _drawn(role, ch):
    f = face(role, 40)
    box = lambda c: (f.getbbox(c), bytes(f.getmask(c)))
    return ch.isspace() or box(ch) != box("\U0010fffd")         # a missing character draws the empty box


def missing(role, text):
    """The characters of text that the face lacks."""
    return "".join(c for c in dict.fromkeys(text) if not _drawn(role, c))


def pick(text, size, *roles):
    """The first of the roles that can write all of text. Says so when none can, as a sign with empty boxes is worse than no sign."""
    for role in roles:
        if not missing(role, text):
            return face(role, size)
    raise ValueError(f"none of {', '.join(roles)} can write {text!r}: " + "; ".join(f"{r} lacks {missing(r, text)}" for r in roles))


def check():
    bad, used = [], set()
    for role, (path, japanese, _) in FACES.items():
        used.add(path)
        folder = os.path.dirname(os.path.join(HERE, path))
        if not os.path.exists(os.path.join(HERE, path)):
            bad.append(f"{role}: no file {path}")
        elif lost := missing(role, "ABCabc0189&" + ("あいうアイウー営業中電話東京駅" if japanese else "")):
            bad.append(f"{role}: lacks {lost}")
        licence = os.path.join(folder, "OFL.txt")
        if not os.path.exists(licence) or "SIL OPEN FONT LICENSE Version 1.1" not in open(licence, encoding="utf-8").read():
            bad.append(f"{role}: no SIL Open Font License beside {path}")
    for d in os.listdir(HERE):
        for name in os.listdir(os.path.join(HERE, d)) if os.path.isdir(os.path.join(HERE, d)) else ():
            if name.endswith((".ttf", ".otf")) and f"{d}/{name}" not in used:
                bad.append(f"{d}/{name} has no role")
    return bad


def sheet(path):
    """Every face with its role and a line it suits."""
    latin = {"highway": "Harbour  Exit 24  1/2 MILE", "autobahn": "Ausfahrt 130 km", "autobahn_narrow": "Umleitung 3,8 m", "upright": "HOTEL PARKING", "neon": "OKTO BAR",
             "candy": "さとう トラム Sugar", "script": "Umbra Coffee", "script_bold": "Pine & Salt", "deco": "Blue Heron", "stencil": "JUNCTION 24"}
    rows = list(FACES.items())
    im = Image.new("RGB", (1640, 60 + 112*((len(rows) + 1)//2)), (246, 244, 238))
    d = ImageDraw.Draw(im)
    for k, (role, (_, japanese, use)) in enumerate(rows):
        x, y = 40 + k % 2*820, 30 + k//2*112
        d.text((x, y), role, font=face("gothic", 22), fill=(190, 40, 30))
        d.text((x, y + 30), use, font=face("gothic", 15), fill=(110, 108, 102))
        d.text((x, y + 76), "港湾通り 営業中 ラーメン 24" if japanese else latin.get(role, "Halfmoon Records 24"), font=face(role, 44), fill=(26, 26, 30), anchor="lm")
    im.save(path)


if __name__ == "__main__":
    problems = check()
    print("\n".join(problems) or f"ok   {len(FACES)} faces, each with its licence")
    if len(sys.argv) > 1 and not problems:
        sheet(sys.argv[1])
    sys.exit(bool(problems))
