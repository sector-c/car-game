"""What an American city looks like: its stores, billboards, upright signs, traffic signs and building fronts.

Only tables and pictures live here. usa_parts.py builds the things that stand in the street. The rules for signs and paint
come from the Manual on Uniform Traffic Control Devices; docs/city/regions.md has the sources. Every name is invented, and
telephone numbers start with 000, which no American number does.
"""
from dataclasses import replace

import numpy as np
from PIL import Image, ImageDraw

import ads
from stores import CREAM, GOLD, GREEN, INK, NAVY, ORANGE, PINK, PLUM, RED, SKY, WHITE, WOOD, Store, write

BRICK, FOREST, TEAL = (132, 44, 34), (24, 60, 48), (20, 120, 130)


def phone(k):
    return f"(000) 555-{(1209 + k*733) % 10000:04d}"


STORES = (
    Store("Luca & Figlio", "script_bold", "BRICK OVEN PIZZA", "slab", "Slices, Calzones, Heroes", "L", RED, CREAM, GREEN, "awning", "centre", "disc stand", "11 AM-2 AM"),
    Store("CORNER DELI", "slab", "OPEN 24 HOURS", "tall", "Coffee, Sandwiches, Lottery", "D", GOLD, RED, GREEN, "awning", "strips", "", "24 HOURS"),
    Store("Umbra Coffee", "script", "ROASTED HERE", "tall", "Espresso, Pastry, Beans", "U", (38, 62, 50), CREAM, GOLD, "flat", "centre", "disc stand", "7 AM-7 PM"),
    Store("HALFMOON RECORDS", "seventies", "VINYL AND TAPES", "tall", "Jazz, Soul, Funk", "H", ORANGE, CREAM, INK, "flat", "emblem", "disc stand", "12 PM-9 PM"),
    Store("KELLERMAN HARDWARE", "slab", "SINCE 1931", "stencil", "Keys Cut, Paint, Pipe", "K", (210, 206, 196), INK, RED, "flat", "block", "", "8 AM-6 PM"),
    Store("BLUE HERON", "deco", "JAZZ CELLAR", "tall", "Cocktails, Live Music", "B", (16, 24, 58), (120, 190, 250), GOLD, "box", "centre", "disc", "6 PM-2 AM"),
    Store("PRESSED", "round", "DRY CLEANERS", "highway", "Same Day, Alterations", "P", SKY, WHITE, WHITE, "box", "block", "", "7 AM-7 PM"),
    Store("Marisol Flowers", "script", "CUT FRESH DAILY", "tall", "Bouquets, Plants, Delivery", "M", (236, 240, 222), (104, 50, 130), GREEN, "awning", "centre", "stand", "9 AM-8 PM"),
    Store("ORBIT LANES", "seventies", "BOWLING UPSTAIRS", "tall", "Lanes, Arcade, Bar", "O", PLUM, WHITE, GOLD, "tall", "strips", "disc", "12 PM-1 AM"),
    Store("PAWN & LOAN", "slab", "GOLD BOUGHT HERE", "highway", "Watches, Guitars, Cash", "$", GOLD, INK, RED, "tall", "block", "disc", "9 AM-6 PM"),
    Store("Sugar Tram", "candy", "DONUTS", "slab", "Donuts, Cake, Coffee", "S", PINK, WHITE, (120, 40, 60), "awning", "centre", "disc stand", "6 AM-4 PM"),
    Store("MIRADOR", "deco", "OPTICAL", "tall", "Eye Exams, Frames", "M", (228, 234, 238), (24, 70, 130), RED, "box", "emblem", "disc", "10 AM-7 PM"),
    Store("FADE KINGS", "stencil", "BARBER SHOP", "slab", "Cuts, Shaves, Walk In", "F", WHITE, NAVY, RED, "flat", "split", "stand", "9 AM-8 PM"),
    Store("PAPER MOON", "deco", "BOOKS", "tall", "New, Used, Rare", "PM", CREAM, NAVY, RED, "flat", "emblem", "stand", "10 AM-9 PM"),
    Store("TWENTY-FOUR", "highway", "PHARMACY", "highway", "Prescriptions, Photo, Snacks", "24", WHITE, RED, RED, "box", "split", "", "24 HOURS"),
    Store("NORDGRIP", "race", "SPORTS", "race", "Shoes, Skis, Bikes", "N", INK, GOLD, GOLD, "tall", "split", "", "10 AM-9 PM"),
    Store("Pine & Salt", "script_bold", "CHOP HOUSE", "deco", "Steaks, Oysters, Wine", "P", FOREST, CREAM, GOLD, "awning", "centre", "stand", "5 PM-11 PM"),
    Store("VOLTRA", "race", "ELECTRONICS", "race", "TV, Audio, Repairs", "V", RED, WHITE, GOLD, "tall", "strips", "", "10 AM-9 PM"),
    Store("GOLDEN WOK", "slab", "CHINESE KITCHEN", "tall", "Noodles, Dumplings, To Go", "W", RED, GOLD, INK, "box", "block", "", "11 AM-11 PM"),
    Store("LANTERN FILMS", "deco", "PHOTO LAB", "tall", "Passport Photos, Prints", "L", (34, 34, 38), (246, 226, 160), ORANGE, "box", "emblem", "", "9 AM-6 PM"),
    Store("STOOP BAGELS", "round", "BOILED AND BAKED", "tall", "Bagels, Lox, Coffee", "S", (236, 206, 150), (110, 54, 24), RED, "awning", "centre", "stand", "6 AM-3 PM"),
    Store("JUNCTION", "stencil", "VINTAGE CLOTHES", "stencil", "Denim, Boots, Coats", "J", (186, 176, 150), INK, ORANGE, "flat", "strips", "stand", "12 PM-8 PM"),
    Store("Lumika Nails", "script", "WALK INS WELCOME", "round", "Nails, Brows, Spa", "L", (250, 226, 230), (190, 50, 110), GOLD, "flat", "centre", "stand", "10 AM-8 PM"),
    Store("TANNER'S", "slab", "SHOE REPAIR", "stencil", "Soles, Heels, Shine", "T", (120, 76, 42), CREAM, GOLD, "flat", "split", "", "8 AM-6 PM"),
    Store("KESTREL TIRES", "race", "FLATS FIXED", "slab", "Tires, Brakes, Oil", "K", GOLD, INK, RED, "tall", "strips", "", "8 AM-6 PM"),
    Store("Ana's Bakery", "script_bold", "FRESH BREAD", "tall", "Rolls, Cakes, Cookies", "A", CREAM, BRICK, GOLD, "awning", "centre", "stand", "6 AM-6 PM"),
    Store("HARBOR GIN", "stencil", "TAVERN", "deco", "Beer, Burgers, Darts", "HG", (40, 48, 58), CREAM, GOLD, "flat", "split", "disc", "4 PM-4 AM"),
    Store("GREENMARKET", "round", "GROCERS", "tall", "Fruit, Juice, Flowers", "G", GREEN, WHITE, GOLD, "awning", "centre", "stand", "7 AM-10 PM"),
    Store("OCTAVE MUSIC", "deco", "PIANOS", "deco", "Guitars, Lessons, Repairs", "O", INK, WHITE, GOLD, "box", "emblem", "", "11 AM-7 PM"),
    Store("LAUNDROMAT", "tall", "WASH AND FOLD", "highway", "Wash, Dry, Fold", "W", (30, 74, 140), WHITE, GOLD, "box", "strips", "", "24 HOURS"),
    Store("GARAM HOUSE", "seventies", "CURRY AND TANDOOR", "tall", "Lunch Buffet, Naan", "G", (170, 30, 20), GOLD, (30, 110, 60), "tall", "centre", "stand", "11 AM-10 PM"),
    Store("PEDAL WORKS", "seventies", "BICYCLES", "tall", "Repairs, Rentals, Parts", "PW", (20, 130, 90), WHITE, GOLD, "awning", "centre", "stand", "10 AM-7 PM"),
    Store("FIRST HARROW", "deco", "SAVINGS BANK", "deco", "Member Deposits, ATM", "FH", NAVY, WHITE, GOLD, "box", "emblem", "", "9 AM-4 PM"),
    Store("SMOKE SHOP", "slab", "NEWS AND CANDY", "tall", "Papers, Candy, Lottery", "S", GREEN, GOLD, RED, "tall", "block", "", "7 AM-12 AM"),
    Store("TAROT & PALMS", "deco", "PSYCHIC", "script", "Readings, Candles", "T", (52, 26, 92), (250, 220, 130), PINK, "box", "emblem", "stand", "2 PM-12 AM"),
    Store("TAQUERIA SOLANO", "slab", "TACOS", "slab", "Tacos, Tortas, Aguas", "T", (250, 214, 60), (176, 40, 30), TEAL, "awning", "centre", "disc stand", "11 AM-12 AM"),
    Store("UPTOWN LIQUORS", "tall", "WINE AND SPIRITS", "slab", "Wine, Beer, Ice", "U", (24, 44, 72), CREAM, RED, "box", "block", "", "10 AM-11 PM"),
    Store("MOSAIC", "seventies", "ART SUPPLY", "tall", "Paint, Paper, Framing", "M", WHITE, TEAL, ORANGE, "box", "block", "", "9 AM-8 PM"),
    Store("Silver Spoon", "script_bold", "LUNCHEONETTE", "deco", "Breakfast All Day, Pie", "S", (190, 198, 204), RED, NAVY, "tall", "strips", "disc", "6 AM-10 PM"),
    Store("RALLYTIME HOBBY", "race", "MODELS AND TRAINS", "tall", "Kits, Slot Cars, Paint", "R", NAVY, GOLD, RED, "box", "emblem", "stand", "11 AM-8 PM"),
    Store("DENTAL", "highway", "SECOND FLOOR", "highway", "Cleanings, New Patients", "D", WHITE, SKY, PINK, "flat", "emblem", "", "9 AM-6 PM"),
    Store("SUSHI HATO", "round", "JAPANESE KITCHEN", "tall", "Rolls, Ramen, Sake", "H", INK, CREAM, RED, "flat", "centre", "stand", "12 PM-11 PM"),
    Store("GOLD'N CLUCK", "slab", "FRIED CHICKEN", "slab", "Wings, Biscuits, Shakes", "C", (226, 110, 20), WHITE, RED, "tall", "strips", "disc", "11 AM-2 AM"),
    Store("FABRIC ROW", "deco", "TEXTILES", "tall", "Silk, Wool, Buttons", "FR", (100, 40, 62), CREAM, PINK, "flat", "strips", "", "9 AM-6 PM"),
    Store("LOCKWOOD REALTY", "highway", "APARTMENTS", "highway", "Rentals, Sales, Offices", "LR", (36, 110, 84), WHITE, GOLD, "box", "strips", "", "9 AM-6 PM"),
    Store("THE ANVIL", "stencil", "GYM", "slab", "Weights, Boxing, Classes", "A", (60, 62, 66), GOLD, RED, "tall", "split", "", "5 AM-11 PM"),
    Store("Two Sparrows", "script", "WINE BAR", "tall", "Small Plates, Wine", "TS", BRICK, CREAM, GOLD, "flat", "centre", "disc", "4 PM-1 AM"),
    Store("PET PARADE", "candy", "PET SUPPLY", "round", "Food, Toys, Grooming", "PP", (130, 214, 206), (30, 60, 90), ORANGE, "awning", "centre", "stand", "9 AM-8 PM"),
)
# The pictogram on each one's round sign and emblem, from signkit/icons
ICONS = {
    "Luca & Figlio": "pizza", "CORNER DELI": "bread", "Umbra Coffee": "coffee", "HALFMOON RECORDS": "vinyl-record", "KELLERMAN HARDWARE": "hammer",
    "BLUE HERON": "martini", "PRESSED": "coat-hanger", "Marisol Flowers": "flower-tulip", "ORBIT LANES": "bowling-ball", "PAWN & LOAN": "coins",
    "Sugar Tram": "cookie", "MIRADOR": "eyeglasses", "FADE KINGS": "scissors", "PAPER MOON": "book-open", "TWENTY-FOUR": "pill",
    "NORDGRIP": "sneaker", "Pine & Salt": "knife", "VOLTRA": "television-simple", "GOLDEN WOK": "bowl-steam", "LANTERN FILMS": "camera",
    "STOOP BAGELS": "bread", "JUNCTION": "pants", "Lumika Nails": "hand", "TANNER'S": "boot", "KESTREL TIRES": "tire",
    "Ana's Bakery": "cake", "HARBOR GIN": "beer-stein", "GREENMARKET": "carrot", "OCTAVE MUSIC": "piano-keys", "LAUNDROMAT": "washing-machine",
    "GARAM HOUSE": "pepper", "PEDAL WORKS": "bicycle", "FIRST HARROW": "bank", "SMOKE SHOP": "newspaper", "TAROT & PALMS": "moon-stars",
    "TAQUERIA SOLANO": "fire", "UPTOWN LIQUORS": "wine", "MOSAIC": "palette", "Silver Spoon": "fork-knife", "RALLYTIME HOBBY": "train",
    "DENTAL": "tooth", "SUSHI HATO": "fish", "GOLD'N CLUCK": "bird", "FABRIC ROW": "yarn", "LOCKWOOD REALTY": "key",
    "THE ANVIL": "barbell", "Two Sparrows": "wine", "PET PARADE": "paw-print",
}
STORES = tuple(replace(s, icon=ICONS[s.name]) for s in STORES)
# What is stuck on shop windows and written on the boards outside
WORDS = dict(
    posters=(("SALE", GOLD, RED), ("OPEN", GREEN, WHITE), ("50% OFF", RED, WHITE), ("HIRING", WHITE, NAVY), ("NEW", SKY, WHITE), ("ATM", NAVY, GOLD), ("TO GO", RED, GOLD), ("LOTTO", GOLD, INK)),
    stand=("OPEN", "TODAY'S SPECIAL"), price=lambda k: f"${k*7 % 12 + 4}.99", hours="HOURS", phone=phone, lantern=False, pictures=ads.posters,
)
# Billboards: the large words, their face, the second line, the small print, background, ink
BILLBOARDS = (
    ("KESTREL TIRES", "race", "BUILT FOR THE RAIN", "At your garage now", GOLD, INK), ("HOSHIZORA", "deco", "THE EVENING LAGER", "Please drink responsibly", NAVY, GOLD),
    ("Umbra Coffee", "script", "Take the long way home", "14 stores in the city", (38, 62, 50), CREAM), ("ORBITO", "seventies", "THE GAME IS ON", "Play it this winter", PLUM, WHITE),
    ("HALFMOON HOTEL", "deco", "A ROOM ON THE WATER", "Alder Ave at Quill St", (24, 30, 58), (236, 214, 160)), ("TANUMA", "race", "HEAR EVERYTHING", "Headphones and speakers", WHITE, RED),
    ("VOLTRA", "race", "TOMORROW, PLUGGED IN", "Electronics since 1958", RED, WHITE), ("BLUE HERON", "deco", "LIVE JAZZ NIGHTLY", "Doors at seven", (16, 24, 58), (120, 190, 250)),
    ("Sugar Tram", "candy", "ONE MORE STOP", "Cake all day", PINK, WHITE), ("MIRADOR", "deco", "SEE THE CITY", "Eyewear", CREAM, NAVY),
    ("RED LETTER DAY", "slab", "A NEW MUSICAL", "Now playing, eight shows a week", (150, 20, 26), CREAM), ("SKYLARK AIR", "race", "LEAVE TONIGHT", "Nonstop to the coast", SKY, WHITE),
    ("NORDGRIP", "race", "RUN THE WINTER", "New season in store", INK, GOLD), ("GOLD'N CLUCK", "slab", "CRUNCH TIME", "Two blocks ahead", (226, 110, 20), WHITE),
    ("THE LATE TRAIN", "tall", "A FILM BY NO ONE YOU KNOW", "Friday in theaters", INK, ORANGE), ("LANTERN FILMS", "tall", "COMING SOON", "A season of thrillers", (120, 24, 30), CREAM),
)
NAMES = tuple(q[0] for q in BILLBOARDS)
# Upright signs: the words, their face, what stands across the foot, background, ink
BLADES = (
    ("HOTEL", "upright", "VACANCY", NAVY, WHITE), ("PIZZA", "upright", "SLICES", RED, GOLD), ("PARKING", "upright", "24 HRS", SKY, WHITE), ("CINEMA", "deco", "3 SCREENS", (120, 24, 30), CREAM),
    ("DRUGS", "upright", "SODA", GREEN, WHITE), ("BAR", "upright", "COLD BEER", INK, RED), ("RADIO", "tall", "PARTS", WHITE, NAVY), ("LOANS", "upright", "FAST", GOLD, INK),
    ("DINER", "upright", "ALL DAY", (190, 198, 204), RED), ("BOWL", "upright", "UPSTAIRS", PLUM, GOLD), ("JAZZ", "deco", "TONIGHT", (16, 24, 58), (120, 190, 250)), ("GYM", "upright", "2ND FL", INK, GOLD),
    ("LIQUOR", "upright", "WINE", ORANGE, CREAM), ("HALFMOON", "deco", "HOTEL", (24, 30, 58), (236, 214, 160)), ("STEAKS", "upright", "CHOPS", (110, 24, 24), CREAM), ("BOOKS", "upright", "USED", FOREST, CREAM),
)
STREETS = ("Quill St", "Larch St", "Pewter St", "Tallow St", "Bramble St", "Anvil St", "Harrow St", "Juniper St", "Cooper St", "Sable St", "Lockwood St", "Ferry St", "Alder Ave", "Foundry Ave", "Parkside Dr", "Mercer Wy")
# Cars parked along the streets. Every fourth is a taxi
PAINTS = np.array([(.92, .92, .92), (.06, .065, .075), (.80, .52, .02), (.50, .52, .55), (.30, .32, .34), (.80, .52, .02), (.34, .05, .05), (.05, .10, .24)])

# ---------------------------------------------------------------- building fronts, drawn by fronts.py
STONE = (172, 164, 148)
FRONTS = {
    "tenement_red": dict(wall=("brick_red", (106, 62, 50), 1.1), plan="sash", trim=(150, 140, 122), pair=(.42, 1.86), head="stone"),
    "tenement_tan": dict(wall=("brick_old", (150, 118, 86), 2.6), plan="sash", trim=(122, 88, 62), pair=(.42, 1.86), head="stone"),
    "brownstone": dict(wall=("plaster", (92, 68, 54), 2.5), plan="sash", trim=(82, 60, 48), pair=(1.0,), head="heavy"),
    "apartment": dict(wall=("brick_old", (166, 146, 118), 2.6), plan="sash", trim=(176, 168, 150), pair=(.55, 1.73), head="plain", cooler=.28),
    "prewar": dict(wall=("brick_red", (90, 58, 48), 1.1), plan="sash", trim=(168, 160, 144), pair=(.30, 1.20, 2.10), width=.80, head="plain", cooler=.22),
    "limestone": dict(wall=("stone_tile", STONE, 2.4), plan="sash", trim=(150, 142, 126), pair=(.50, 1.78), head="heavy", cooler=.02),
    "loft": dict(wall=("plaster", (158, 152, 138), 2.5), plan="iron", trim=(176, 170, 156)),
    "loft_green": dict(wall=("plaster", (78, 92, 84), 2.5), plan="iron", trim=(92, 108, 98)),
    "deco": dict(wall=("stone_tile", (150, 142, 126), 2.4), plan="piers", trim=(64, 54, 46)),
    "deco_brick": dict(wall=("brick_old", (132, 112, 92), 2.6), plan="piers", trim=(74, 66, 58)),
}
HOMES = ("tenement_red", "tenement_tan", "brownstone", "apartment", "prewar")
# How wide (in bays of 3.2 m) and how high (in storeys) each kind is built
LOTS = {
    "tenement_red": (2, 3, 5, 6), "tenement_tan": (2, 3, 4, 6), "brownstone": (2, 2, 4, 4), "loft": (3, 5, 5, 8), "loft_green": (3, 4, 5, 7), "prewar": (5, 8, 8, 15), "apartment": (5, 8, 6, 16),
    "limestone": (6, 9, 11, 20), "deco": (8, 11, 22, 40), "deco_brick": (7, 10, 18, 32), "glass": (8, 11, 24, 46), "curtain": (7, 11, 20, 44), "office": (7, 10, 16, 34), "ribbon": (6, 9, 10, 24),
    "stone": (6, 9, 10, 22), "punched": (5, 8, 8, 18), "piers": (6, 9, 10, 24), "slab": (6, 9, 12, 24), "brick": (5, 8, 6, 14), "fins": (7, 10, 16, 34), "bank": (6, 9, 10, 22),
}
WALLS = dict(glass=(58, 72, 84), office=(92, 98, 102), punched=(150, 134, 112), stone=(150, 144, 130), piers=(146, 120, 100), brick=(118, 74, 58), ribbon=(150, 148, 142))
ESCAPES = ("tenement_red", "tenement_tan", "loft", "loft_green")                 # these carry fire escapes
CORNICES = ("tenement_red", "tenement_tan", "brownstone", "loft", "loft_green", "prewar", "limestone")
STEPPED = ("deco", "deco_brick")


def sash(c, q, x, y, r, k, trim, tone, rng, photo):
    """Windows that slide up and down, each under a lintel and over a sill, some with a cooling unit in the lower half."""
    w, y0, y1 = q.get("width", 1.0), y + .78, y + 2.72
    for u in q["pair"]:
        x0, x1 = x + u, x + u + w
        if q["head"] == "heavy":                                             # a carved frame with a hood on two brackets
            c.fill((x0 - .18, y0 - .12, x1 + .18, y1 + .1), trim*1.12, 215, .8)
            c.fill((x0 - .28, y0 - .36, x1 + .28, y0 - .12), trim*1.22, 215, 1.6)
            c.shade((x0 - .28, y0 - .12, x1 + .28, y0 + .10), .50, .8)
        elif q["head"] == "stone":
            c.fill((x0 - .14, y0 - .30, x1 + .14, y0), trim*1.08, 215, .9)
            c.shade((x0 - .14, y0, x1 + .14, y0 + .14), .55, .85)
        kind = rng.choice(["room", "curtain", "lace", "blind"], p=[.50, .14, .16, .20])
        c.fill((x0 - .05, y0 - .05, x1 + .05, y1 + .05), (44, 42, 40) if q["head"] != "plain" else (150, 148, 140), 110, -.5)
        mid = (y0 + y1)/2
        c.glass((x0, y0, x1, mid - .03), kind)
        c.glass((x0 + .03, mid + .03, x1 - .03, y1), kind if rng.random() < .6 else "room", (.88, .88, .88))
        c.fill((x0 - .14, y1 + .05, x1 + .14, y1 + .20), trim*1.1, 215, 1)
        c.shade((x0 - .1, y1 + .20, x1 + .1, y1 + .55), .74, 1)
        if rng.random() < q.get("cooler", .10):
            c.fill((x0 + .14, y1 - .44, x1 - .14, y1), (168, 166, 156), 110, 1.2)
            for v in np.arange(y1 - .38, y1 - .05, .08):
                c.shade((x0 + .18, v, x1 - .18, v + .035), .5, .5)
            c.shade((x0 + .14, y1, x1 - .14, y1 + .9), .66, 1)
    if q["head"] == "heavy" and q["wall"][0] == "stone_tile" and r % 3 == 0:     # a band every third storey
        c.fill((x, y, x + 3.2, y + .22), trim*1.15, 215, 1.2)
        c.shade((x, y + .22, x + 3.2, y + .42), .66, 1)


def iron(c, q, x, y, r, k, trim, tone, rng, photo):
    """A cast iron front: wide windows between slim columns, and a heavy moulding at every floor."""
    c.fill((x, y, x + 3.2, y + .16), trim*1.18, 215, 1.8)
    c.fill((x, y + .16, x + 3.2, y + .46), trim*.96, 215, 1.0)
    c.shade((x, y + .46, x + 3.2, y + .80), .42, 1)
    for u in (.30, 1.72):
        c.fill((x + u - .05, y + .52, x + u + 1.23, y + 3.10), (40, 42, 42), 110, -.6)
        kind = rng.choice(["room", "blind"], p=[.8, .2])
        c.glass((x + u, y + .58, x + u + 1.18, y + 1.72), kind)
        c.glass((x + u + .03, y + 1.80, x + u + 1.15, y + 3.04), "room", (.9, .9, .9))
    for u, w in ((0, .22), (1.50, .18), (3.0, .2)):                          # round columns catch the light in the middle
        for n, v in enumerate((.66, .98, 1.16, 1.0, .70)):
            c.fill((x + u + w*n/5, y + .46, x + u + w*(n + 1)/5, y + 3.4), trim*v, 215, 1.4, .02)
    c.fill((x, y + 3.12, x + 3.2, y + 3.4), trim, 215, .6)


def piers(c, q, x, y, r, k, trim, tone, rng, photo):
    """Upright stone piers that run to the top without a break, with windows and dark metal panels between them."""
    for u in (.36, 1.86):
        c.fill((x + u - .04, y, x + u + 1.02, y + 3.4), trim, 110, -.8)
        for v in np.arange(y + .08, y + .92, .17):                             # a pleated panel in front of each floor
            c.shade((x + u, v, x + u + .98, v + .06), .68, .68)
        c.glass((x + u, y + 1.0, x + u + .98, y + 2.14), rng.choice(["room", "blind"], p=[.7, .3]))
        c.glass((x + u, y + 2.20, x + u + .98, y + 3.34), "room", (.9, .9, .9))
    for u in (0, 1.50):
        s = c.box(x + u + .06, y, x + u + .24, y + 3.4)
        c.a[s], c.high[s] = photo[s]*1.12, 1.4
        c.shade((x + u + .30, y, x + u + .42, y + 3.4), .62, .62)


LAYOUT = dict(sash=sash, iron=iron, piers=piers)

# ---------------------------------------------------------------- paint and traffic signs
MARKS = ("SLOW", "ahead", "right", "cover", "ONLY", "left", "STOP", "CURVE")
PLATES = ("stop", "limit", "crossing", "bend", "one_way_right", "one_way_left", "no_parking", "school")


def plates(n=512):
    """American traffic signs: a red octagon to stop, a white board for the limit in miles per hour, yellow diamonds for warnings."""
    im = Image.new("RGBA", (n*len(PLATES), n), (128, 128, 128, 0))
    d, white, black, red, yellow = ImageDraw.Draw(im), (244, 244, 240, 255), (20, 20, 22, 255), (190, 22, 30, 255), (250, 190, 16, 255)
    def octagon(f):
        a = np.radians(22.5 + 45*np.arange(8))
        return [(256 + 268*f*np.cos(t), 256 + 268*f*np.sin(t)) for t in a]
    d.polygon(octagon(1), fill=white)
    d.polygon(octagon(.94), fill=red)
    write(d, "STOP", "highway", (52, 160, 460, 352), white, .98)
    x = n
    d.rounded_rectangle([x + 62, 4, x + 450, 507], 28, fill=black)
    d.rounded_rectangle([x + 72, 14, x + 440, 497], 22, fill=white)
    write(d, "SPEED", "highway", (x + 100, 34, x + 412, 124), black, .95)
    write(d, "LIMIT", "highway", (x + 112, 130, x + 400, 216), black, .95)
    write(d, "25", "highway", (x + 100, 224, x + 412, 480), black, .98)
    def diamond(x):
        for f, c in ((1, black), (.945, yellow)):
            d.polygon([(x + 256, 256 - 252*f), (x + 256 + 252*f, 256), (x + 256, 256 + 252*f), (x + 256 - 252*f, 256)], fill=c)
    def walker(x, y, k=1.0):
        d.ellipse([x - 24*k, y - 128*k, x + 24*k, y - 80*k], fill=black)
        for a, b, c, e in ((0, -72, -4, 30), (-4, 26, -42, 118), (-4, 26, 40, 114), (0, -54, -48, 6), (0, -54, 46, -4)):
            d.line([x + a*k, y + b*k, x + c*k, y + e*k], fill=black, width=int(30*k))
    diamond(2*n)
    walker(2*n + 256, 256, 1.15)
    x = 3*n
    diamond(x)
    d.line([(x + 214, 400), (x + 214, 300), (x + 292, 216)], fill=black, width=48, joint="curve")
    d.polygon([(x + 232, 176), (x + 356, 138), (x + 334, 262)], fill=black)
    for k, way in ((4, 1), (5, -1)):
        c = k*n + 256
        d.rounded_rectangle([c - 250, 150, c + 250, 362], 18, fill=black)
        d.polygon([(c + way*a, b) for a, b in ((-226, 196), (110, 196), (110, 166), (232, 256), (110, 346), (110, 316), (-226, 316))], fill=white)
        write(d, "ONE WAY", "highway", (c - 176 - way*24, 212, c + 176 - way*24, 300), black, .9)
    x = 6*n
    d.rounded_rectangle([x + 112, 4, x + 400, 507], 20, fill=red)
    d.rounded_rectangle([x + 122, 14, x + 390, 497], 14, fill=white)
    d.rectangle([x + 122, 120, x + 390, 260], fill=red)
    write(d, "NO", "highway", (x + 170, 22, x + 342, 114), red, .95)
    write(d, "PARKING", "highway", (x + 136, 130, x + 376, 250), white, .9)
    write(d, "8AM-6PM", "highway", (x + 140, 276, x + 372, 350), red, .9)
    write(d, "EXCEPT SUNDAY", "highway", (x + 140, 360, x + 372, 420), red, .9)
    d.polygon([(x + 360, 456), (x + 322, 430), (x + 322, 446), (x + 156, 446), (x + 156, 466), (x + 322, 466), (x + 322, 482)], fill=red)
    diamond(7*n)
    walker(7*n + 196, 262, .95)
    walker(7*n + 316, 276, .80)
    return im


def street_names(names=STREETS):
    """Green name boards for the corners, sixteen under one another, each five times as wide as high."""
    im = Image.new("RGB", (640, 128*16), (0, 96, 62))
    d = ImageDraw.Draw(im)
    for k, name in enumerate((tuple(names)*16)[:16]):
        y = k*128
        d.rounded_rectangle([5, y + 5, 634, y + 122], 12, outline=(240, 244, 240), width=5)
        write(d, name, "highway", (34, y + 12, 606, y + 116), (244, 248, 244), .92)
    return im


def route_signs(rows):
    """Overhead direction signs, one row each: (ahead, turn off, on an expressway). Green, with the way off on the right."""
    im = Image.new("RGB", (2048, 512*max(1, len(rows))), (0, 92, 58))
    d, white = ImageDraw.Draw(im), (242, 246, 242)
    for k, (ahead, turn, _) in enumerate(rows):
        y = k*512
        for x0, x1 in ((16, 1120), (1148, 2031)):
            d.rounded_rectangle([x0, y + 16, x1, y + 495], 44, outline=white, width=12)
        d.polygon([(150 + a, y + b) for a, b in ((-36, 420), (-36, 240), (-92, 240), (0, 100), (92, 240), (36, 240), (36, 420))], fill=white)
        write(d, ahead.partition("|")[2] or ahead, "highway", (280, y + 80, 1080, y + 432), white, .62)
        write(d, turn.partition("|")[2] or turn, "highway", (1190, y + 80, 1790, y + 432), white, .62)
        d.line([(1838, y + 420), (1838, y + 330), (1920, y + 216)], fill=white, width=52, joint="curve")
        d.polygon([(1850, y + 190), (1984, y + 120), (1972, y + 272)], fill=white)
    return im
