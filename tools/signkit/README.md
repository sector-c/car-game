# signkit

Open-source faces for signs in the game's world, English and Japanese: road signs, shop signs, billboards, posters, price cards. Car lettering has its own faces in [carkit](../carkit/README.md).

    from fonts import face, pick, missing
    face("highway", 64)                            # a Pillow font, by the job it does
    pick("らーめん", 64, "candy", "diner")          # the first face that has every character
    missing("script", "珈琲")                       # the characters a face lacks

    python3 fonts.py                # checks files, licences and roles
    python3 fonts.py sheet.png      # draws every face

Needs `pip install pillow`. levelkit draws its stores, billboards and direction signs with these faces.

## Faces

| Role | File | Kanji and kana | Use |
|---|---|---|---|
| `highway` | `overpass/Overpass-Bold.ttf` | no | US highway signs; also the place names in Latin letters on Japanese ones |
| `autobahn` | `dinish/DINish-Bold.ttf` | no | German road signs, number plates, warning plates |
| `autobahn_narrow` | `dinish/DINishCondensed-Bold.ttf` | no | long names on German road signs, height and width limits |
| `road_jp` | `bizudpgothic/BIZUDPGothic-Bold.ttf` | yes | Japanese road, station and public signs; small print |
| `gothic` | `mplus1p/MPLUS1p-Bold.ttf` | yes | plain modern shop signs, phone numbers, opening hours |
| `gothic_black` | `mplus1p/MPLUS1p-Black.ttf` | yes | electronics, sale boards, chains |
| `poster` | `delagothicone/DelaGothicOne-Regular.ttf` | yes | very heavy: tyres, liquor, karaoke |
| `brush` | `yujiboku/YujiBoku-Regular.ttf` | yes | brush writing: noodles, sushi, izakaya, lanterns |
| `retro` | `kaiseidecol/KaiseiDecol-Bold.ttf` | yes | old coffee houses, sweets, bookshops |
| `round` | `zenmarugothic/ZenMaruGothic-Black.ttf` | yes | rounded: clinics, pharmacies, cleaners, bakeries |
| `pop` | `mochiypopone/MochiyPopOne-Regular.ttf` | yes | cheerful: snacks, toys, discount shops |
| `diner` | `rocknrollone/RocknRollOne-Regular.ttf` | yes | ramen, curry, family restaurants |
| `action` | `reggaeone/ReggaeOne-Regular.ttf` | yes | jagged: arcades, toy and hobby shops |
| `outline` | `rampartone/RampartOne-Regular.ttf` | yes | standing letters with a shadow side: arcades, karaoke. Large sizes only |
| `marker` | `yuseimagic/YuseiMagic-Regular.ttf` | yes | written with a marker: price cards, menus, notices |
| `led` | `dotgothic16/DotGothic16-Regular.ttf` | yes | dot matrix: moving text, bus and parking displays |
| `candy` | `cherrybombone/CherryBombOne-Regular.ttf` | kana only | bubbly kana and Latin, no kanji: sweets, toys |
| `race` | `saira/SairaExpanded-Bold.ttf` | no | wide and squared: race gantries, tyre makers, motorsport boards |
| `upright` | `bungee/Bungee-Regular.ttf` | no | made for upright signs with stacked letters |
| `tall` | `bebasneue/BebasNeue-Regular.ttf` | no | narrow capitals: cinemas, gyms, clothes |
| `slab` | `alfaslabone/AlfaSlabOne-Regular.ttf` | no | heavy slab: workshops, burgers, hardware |
| `stencil` | `sairastencilone/SairaStencilOne-Regular.ttf` | no | stencil: garages, vintage clothes, warehouses |
| `deco` | `limelight/Limelight-Regular.ttf` | no | 1930s theatre: cinemas, jazz bars |
| `neon` | `monoton/Monoton-Regular.ttf` | no | triple lines like neon tube: bars, clubs. Large sizes only |
| `seventies` | `righteous/Righteous-Regular.ttf` | no | records, arcades, diners |
| `script` | `pacifico/Pacifico-Regular.ttf` | no | painted script: cafes, surf shops, ice cream |
| `script_bold` | `lobster/Lobster-Regular.ttf` | no | bold script: restaurants, bars |

## Pictograms

`icons.py` holds plain one-colour shapes for what a shop sells: a pizza, a key, a tooth. They are the filled set of [Phosphor Icons](https://phosphoricons.com) 2.1.1, under the MIT licence in `icons/LICENSE`.

    from icons import icon, stamp
    stamp(im, "pizza", (x0, y0, x1, y1), (196, 32, 30))      # drawn onto a picture
    python3 icons.py guitar                                  # fetches one more, needs `pip install cairosvg`

The set also holds logos of real companies. Never use those.

## Road signs: what is exact and what is close

- **US:** Overpass is the open face drawn after Highway Gothic, the lettering on US highway signs.
- **Germany:** DINish is drawn after DIN 1451. It is close, not identical.
- **Japan:** BIZ UDPGothic is a stand-in. It is a clear public-sign gothic, not a copy of the lettering on Japanese roads. The two free fonts that do copy it can't go in this repository: GD-HighwayGothicJA (GD-高速道路ゴシックJA) asks for permission before use in an app and forbids passing the file on, and Nu Michishirube (ぬみちしるべ) also forbids passing the file on.
- **UK:** none yet. The open recreation of Transport Heavy on GitHub states a licence for the government drawings but none for the font files.

## Licences and sources

Every face is under the SIL Open Font License 1.1, and its text lies beside it in `fonts/<family>/OFL.txt`. Keep the two together. The licence allows use in a game and on anything drawn with the fonts. It forbids selling the fonts on their own.

Taken on 2027-01-01 from [google/fonts](https://github.com/google/fonts) at `d50d12f`, except DINish from [playbeing/dinish](https://github.com/playbeing/dinish) at `a5f3b2a`. Overpass Bold is a static instance of the variable font, made with fontTools `instancer`. The other files are unchanged.

## Adding a face

Put the file and its licence in `fonts/<family>/`, give it a role in `FACES`, and run `python3 fonts.py`. Only add a font whose licence lets the file itself be passed on. "Free for commercial use" often does not.
