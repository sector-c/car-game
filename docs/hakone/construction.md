# How the Hakone course is built

Measured from the user's copy of `A_HAKONE_DAY_EXT`, an arcade course with files dated 2011 to 2015. The names and formats suggest Namco's Wangan Midnight Maximum Tune series, but nothing in the files says so. Reprint the numbers with `python3 tools/levelkit/measure.py FOLDER`. Lengths assume 14 model units per metre, which makes the parked cars life-sized.

## Files

- Everything is gzip-compressed. `.bin` files hold `NDWD` models, one file per road section (101 to 106). `.nut` files hold 262 `NTWD` textures, nearly all DXT-compressed.
- `LOADLIST_*.lua` is the index: section, layer, model name, offset and size.
- **The archive has no driving surface and no start, checkpoint or opponent data.** Those must live elsewhere in the game.

## Layers

| Layer | What is in it |
|---|---|
| ROAD | Road, roadsides, rails, lamps and trees |
| ONRD | Painted lines, skid marks and repairs, lying on the road |
| NEAR | Ground beyond the roadside, low plants, mountain tops |
| REFC | A second copy of nearly everything with simpler materials, probably for reflections on the cars |

`HIDECLIP` areas hide whole sections while you are in a place that cannot see them. `SHADOW` areas mark where the car is in shade, `FOG` areas carry haze colour and strength, and `EFFECT` areas are named for lens flare.

## The road

| | |
|---|---|
| Length | 6.16 km, one way |
| Width | 8.6 m for most of it |
| Mesh | Two quads across, a row every 3.6 m or 7.2 m |
| Corners | 62. Typical: 57 degrees at 38 m radius. Tightest tenth: under 23 m |
| Mix | 15% under 40 m radius, 28% from 40 to 80, 21% from 80 to 200, 36% nearly straight |
| Gradient | Typical 6.7%, steepest tenth over 12% |

The surface mixes two textures: a small tarmac tile and one that spans the full width with wheel tracks and cracks.

## Triangles

1.37 million without the reflection copy, 223,000 per km.

| Part | Share |
|---|---:|
| Plants | 72.1% |
| Roadsides | 6.6% |
| Rails, lamps, signs | 6.4% |
| Parked cars | 5.7% |
| Far tree lines and mountains | 3.7% |
| Road with lines and shadows | 2.9% |
| Ground | 2.6% |

Plants come in depth bands: grass and bushes start about 4 m from the centre line plus a narrow verge, modeled trees stand from about 6 m, two crossed pictures do from there back, and long painted tree lines cover the hills at 10 to 60 m. Mountain tops close the view.

## Light

Sunlight is baked. Vertex colours run from about 250 in the sun to a bluish 30 in the shade. A see-through strip of leafy shadow lies over the road. Together they do most of the work of making it look like a wood.

## The night version

Measured from the settings files of `A_HAKONE_NGT_EXT`. That copy holds no models or textures, so the night lighting itself could not be seen.

- **Same course:** the same six sections, and a model list with the same parts under night names.
- **No sun:** the sun rays and the leafy road shadow are gone from the list, and the shade areas are empty.
- **Lamps:** `LampBloom` effects come in groups, and areas along the road say which groups to show. In the daytime models there are about 23 lamps per km close to the road, typically 27 m from the next one, 4.2 m up and 5.3 m from the centre line.
- **Lamp reflections** on the road have their own layer, `REFR`. There are also four models named `BUGS`, and `meteor` effects on some stretches.
- **Fog:** almost black with a green-blue tint (0.045, 0.075, 0.072), against pale blue by day.

## What levelkit does differently

- It creates its own driving surface, at twice the detail of the visible road, and walls that follow the roadside.
- Plants are placed copies of about 20 models instead of one merged mesh per section.
- Godot draws the sun, sky and car shadow. The baked shade stays in the vertex colours.
- Night uses the same level file. Lamp light is baked into the vertex colours, and each lamp gets a halo. Lamp reflections, insects and shooting stars are not included.
- There is no reflection copy and no hide list. Distance limits do that job.
