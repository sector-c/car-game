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
- Facades are ten photographed fronts (free, CC0). The builder lights single windows at night, and the furniture in the photos shows against the light. By day the glass mirrors the sky.
- Shadows of buildings, poles and wires are baked onto the road as a sharp layer by day. Lamp pools and light from the shops are baked at night.
- Tunnels have orange lamps by day and night. Their roof casts a real shadow, so the sun leaves the car, and real lights follow it inside.
- A second carriageway can run beside the road, for show only.
- Not included: junctions, overpasses, water, traffic, trams and wet road.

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
