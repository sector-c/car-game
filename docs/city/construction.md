# How the city courses are built

Measured from the user's copies of `A_HIROSHIMA_DAY_NML`, `A_HIROSHIMA_NGT_NML`, `A_TOKYO_DAY_NML` and `A_TOKYO_NGT_EXT`. They use the same formats and scale as [the Hakone course](../hakone/construction.md): 14 model units per metre. Tokyo is split into six areas, and the numbers below come from two of them, C1 (the inner ring) and Yaesu. Parts were sorted by model name, so the shares are approximate.

All four archives are complete: every texture that a model uses is there.

## The road

These are mostly expressways. The road runs on a deck above the streets, down into cuttings, and through tunnels. Hiroshima adds ordinary streets with pavements, shops and trees.

| | Hiroshima | Tokyo C1 | Tokyo Yaesu |
|---|---:|---:|---:|
| Carriageway, each direction counted | 16.8 km | 17.2 km | 3.4 km |
| Usual width, two lanes | 8.6 m | 8.6 m | 8.6 m |
| Under 80 m radius | 5% | 8% | 8% |
| 80 to 200 m | 29% | 22% | 24% |
| Over 500 m, nearly straight | 45% | 51% | 50% |
| Triangles per km | 131,000 | 164,000 | 217,000 |
| Lamps per km | 18 | 21 | 55 |

Gradients are mostly under 1%, with ramps of 5 to 12%. Hakone, by comparison, has 43% of its length under 80 m radius.

## Triangles

| Part | Hiroshima | C1 | Yaesu |
|---|---:|---:|---:|
| Buildings | 29% | 40% | 57% |
| Rails, fences, sound walls | 22% | 7% | 6% |
| Bridge decks, walls, pillars | 2% | 15% | 12% |
| Plants | 12% | 10% | 2% |
| Lamps | 12% | 7% | 8% |
| Road with its lines | 6% | 7% | 5% |

## Buildings

- **Few textures, many buildings.** Most walls share one tall sheet of plain strips, and most windows share one sheet with a different window pattern in each row. A building picks strips from both. Railings, roof tanks and aerials are separate small models.
- **They stand close.** In Yaesu half the blocks have their middle within 26 m of the road. A typical block is 22 m across.
- **They rise over the road.** In C1 the middle height is 36 m, and a tenth are over 79 m. Seen from the raised road, half of them end less than about 19 m above it.
- **Signs do a lot of the work.** Rooftop billboards, shop signs and direction signs over the road are all separate pieces.

## Light by day

- Sunlight is baked into the vertex colours, as in Hakone. Shadows of buildings and of the decks overhead are painted there too.
- Glass has its own mirror picture, so windows reflect a painted skyline that is not really there.
- `SHADOW` areas mark where the road is in shade: 3,268 triangles covering 13% of the C1 road, and 19% in Yaesu. They hold positions only. We take them to be what darkens the car, since the road's own shade is already painted. Hiroshima by day has none.
- `TUNNEL` areas mark the tunnels. `EFFECT` areas named `CA_Orange`, `CA_Yellow` and `CA_White` cover the same places, triangle for triangle, in nearly every area we compared. The names suggest that they colour the car with the tunnel's lamps.

## Light at night

- **Most of it is painted.** The vertex colours are baked again. On Hiroshima's road the middle brightness falls from 255 to 115 of 255 and turns yellow. Buildings fall from 108 to 84, plants from 255 to 58.
- **Windows have two pictures.** One shows the window, the other shows which parts give off light. Signs work the same way, so they stay bright when everything else is dark.
- **Lamps do not light the scene.** Each has a small see-through glow (`bloom`) around its head, and its pool of light is part of the baked colours.
- **Walls and lamp posts carry a picture of two round spots.** It looks like the reflection of headlights.
- **Water and wet road** get blurred light streaks in a layer of their own, `REFR`.
- **`SHADOW` lists are empty,** because there is no sun to block. Tunnel areas stay.
- **Fog** is black in Hiroshima, against pale blue by day.
- **Moving things:** going by the names in `EFFECT`, Hiroshima at night has trams, trains, other cars, smoke and an airship, and Tokyo has fireworks.

## What levelkit does with it

- The height of the road decides what it is: on piers above 4.5 m, in a cutting below 0, and under the city where the surface is `Tunnel`.
- Facades are ten photographed fronts, six cut out of street photos of buildings in Japan, and sixteen Japanese ones put together from photos of tile, plaster, metal and windows (all free, CC0). The builder lights single windows at night, and the furniture in the photos shows against the light. By day the glass mirrors the sky.
- Shadows of buildings, poles and wires are baked onto the road as a sharp layer by day. Lamp pools and light from the shops are baked at night.
- Tunnels have orange lamps by day and night. Their roof casts a real shadow, so the sun leaves the car, and real lights follow it inside.
- A second carriageway can run beside the road, for show only.
- Not included: junctions you can drive through, water, traffic and trams.

## Why the originals looked better than our first city

Pictures from the same kind of place, side by side:

| | Originals | Our first city | Now |
|---|---|---|---|
| Typical brightness by day, 0 to 255 | 29 to 75 | 120 to 146 | 46 to 103 |
| Road texture | photo, 150 to 200 pixels per metre | painted, 110 | photo, 340 |
| Building textures | photos, 40 to 65 pixels per metre | painted, 40 | photos, 40 to 53 |

The original brightness comes from our own viewer, which has no haze and no tone curve, so compare it loosely.

1. **Photos.** Asphalt, concrete, fronts, trees and skies are all photos. Drawn textures look clean and even up close.
2. **Darkness.** Roads are nearly black and shade is deep, so sunlit walls and signs stand out. We had haze and pale asphalt.
3. **Sharp shadows.** They lie on the road as a layer of their own.
4. **Small things beside the road.** Fences, a second carriageway, wires, rooftop machines, words on the road, joints between spans.
5. **Building outlines.** Towers step back, curve and lose their corners.

What they still have and we do not: landmarks modeled one by one, hundreds of different signs, petrol stations, people, and junctions.

## A modern street race

Measured from the user's copy of one more Tokyo course, a 5.1 km street circuit made for a console two generations later. It runs along an office street, an avenue with a park, and a sunken expressway under a raised one. We measured it only. Nothing from it is in this repository, and no picture of it.

"Before" is Lantern Bay as it was, "now" is the level with the rules below. Distances are from the middle of the road, and the middle value of all places measured.

| | The course | Lantern Bay before | Now |
|---|---:|---:|---:|
| Road width on main streets | 13 to 15 m, up to 19 | 9 m | 12.6 m |
| Lanes | 3 to 4 | 2 | 3 |
| Nearest wall 6 m up, near side / far side | 18 / 95 m | 10 / 33 m | 13 / 38 m |
| Skyline, higher side / lower side | 54 / 16 degrees, 33 with trees | 65 / 48 | 59 / 35 |
| Something overhead, streets | 21% of places | 3% | 12% |
| Something overhead, expressway | 50% | 0% | 15% |
| Tarmac, 0 to 255 | (47, 48, 44) | (58, 58, 61) | (50, 50, 50) |
| Triangles per km | 114,000 | 225,000 | 252,000 |

Our triangle count is high because rooftops, signs and wires are all modeled, and half of it is flat ground and roofs. More triangles were not what was missing.

### What makes it look good

1. **Lopsided streets.** One side is tall, the other opens to trees, a square or a lower road. Ours had tall fronts close on both sides.
2. **Something above.** Footbridges, lattice sign gantries, a raised road on piers. They frame the view and throw shade across the road.
3. **A street dressed for a race.** Concrete blocks with a tall catch fence on bent posts, banners, boards on stands, water barriers, distance boards, raised stands.
4. **Paint.** Words, arrows and diamonds about every 8 m, and brown anti-skid tarmac (56, 44, 34) in the corners.
5. **Neutral buildings.** Walls average (100, 101, 102). Nearly every building near the road has photos of its own: 769 pictures on walls alone. Far ones share a few sheets. We had ten facades. There are 32 now, and this is still the largest gap.
6. **Deep shade.** The road lies mostly in shade, with sharp patches of sun. Sun and sky are baked per vertex, and shadow pictures lie over the road at about 6 pixels per metre, 4 at 8 to 20 m and 2 farther out.
7. **Detail where it shows.** 36% of the triangles are low things within 22 m of the road, 37% buildings, 14% plants, 5% things above, 8% road and ground. A typical triangle is 15 m2 on the road and over 300 beyond 60 m.

Sharpness in pixels per metre: tarmac 114, road paint 82 to 211, pavement 35 to 54, blocks and kerbs 127 to 226, signs 100 to 260, walls near the street 35 (the best tenth over 149), far towers 2 to 5.

Trees stand 4 m apart counting both sides, lamps 16 m, signal arms about 88 m.

### What levelkit took over

`event` sides, `setback`, `lanes`, `overheads`, `grip` and `tree_gap`, all described in the [README](../../tools/levelkit/README.md#city-levels), and a new race gantry of our own design. Twenty-two more facades came after that, in `fronts.py` and `snaps.py`. Not done: raised stands with people, water barriers, hedged medians, and a long raised road that follows the street from above.

## Japanese roads

Lantern Bay had an English "SLOW" on the road and the oncoming carriageway on the left. Cities now follow Japanese rules:

- Traffic keeps left ([JAF](https://english.jaf.or.jp/driving-in-japan/traffic-rules)). The car starts in the left lane, `twin` lies on the right, and ramps leave on the left.
- Words are white and stand upright, the first character farthest from the driver. 止まれ is normally written that way, and 急カーブ is one of the examples for slow-down marks ([rules for extra markings, Gifu](https://www.pref.gifu.lg.jp/uploaded/attachment/20574.pdf)). スピード落せ is our choice of common wording; that document does not list it.
- Coloured tarmac for lanes is brown, never close to white or yellow ([Shizuoka police](https://www.pref.shizuoka.jp/police/_res/projects/project_police/_page_/002/005/384/kijyun08.pdf)). Our corners use the same brown.
- Expressway signs are green and others blue, both in Japanese and Latin letters. Stop is a red triangle standing on its point. Warnings are yellow diamonds ([overview](https://en.wikipedia.org/wiki/Road_signs_in_Japan)).
- From general knowledge, not checked against the official text: the yellow line and yellow speed numbers, the white diamond before a crossing, the speed and crossing signs, and lying signals with green at the left.

Signs and words are painted by code in `marks()`, `plates()` and `route_signs()` in `citytex.py`. A city in another country needs its own set: [regions.md](regions.md) has the rules of six more countries and the plan for building them.
