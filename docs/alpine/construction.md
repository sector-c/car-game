# How the alpine circuit is built

Measured from the user's copy of `c142`, which they identified as Eiger Nordwand, the long layout, from Gran Turismo on PS3. Only numbers were taken: our level has its own road, buildings, names and textures. The general layout of these games' files is described in the [modding guide](https://nenkai.github.io/gt-modding-hub/ps3/basics/file_structure/).

## Files

- `c142.rwy` is the driving surface: 17,715 points and 29,250 triangles in metres, 157 lines across the road with their distance, and 16 starting places. Each triangle has a surface number. 7 is tarmac. 8 covers the dirt stretches, by its place on the map.
- `c142.shapestream` and `c142.texstream` hold models and textures as small compressed blocks, so that the console can load them while driving. Each holds 64 KB at most. We unpacked them later to measure the scenery, see "How the scenery is made".
- The same file holds link roads that other layouts use.

## The road

| | Original | Murmel Ring |
|---|---|---|
| Shape | loop | loop |
| Length | 7.1 km | 7.3 km |
| Lowest to highest point | 443 m | 305 m |
| Gradient, typical and steepest tenth | 11%, over 26% | see `map.png`, never over 17% |
| Width | 9.75 m | 8.8 m |
| Corners under 200 m radius that turn 12 degrees or more | 52 | 41 |
| Loose surface | 14%, in the upper half | 11% gravel, over the pass |

Of the original's length, 20% is under 80 m radius, 29% from 80 to 200 m, 20% from 200 to 500 m and 31% straighter. Hakone has 43% under 80 m, and the city courses 5 to 8%. A mountain circuit sits between the two.

The widths were measured every 4 m across tarmac and dirt, without the verge. The original is steeper than `slide_car` has been tested on, so ours stays below the 17% that levelkit allows.

## How the scenery is made

Counted from all 2,387 meshes, 571 materials and 354 pictures of the main world.

### Where the triangles go

| | Original | Murmel Ring |
|---|---|---|
| Triangles at the highest detail | 489,903 | 1,837,442 |
| Per km | 69,000 | 250,606 |
| Trees | 23.5% | 62% with grass and bushes |
| Buildings and props | 37.5% | not counted |
| Tapes, nets and barriers | 18.3% | not counted |
| Rock | 8.4% | not counted |
| Road and verge | 8.2% | not counted |
| Ground | 3.8% | not counted |

The original does more with a quarter of the triangles. The ground is made of few, large triangles: a typical one is 6 m² on the road, 24 m² up to 15 m from it and over 120 m² beyond. Detail sits in the pictures and in the things beside the road.

### Pictures

Pixels per metre, from sharp to soft. Some were estimated, because those materials scale their coordinates in the shader.

| Surface | Pixels per metre | One picture covers |
|---|---|---|
| Props, tapes, signs | over 200 | many things on one sheet |
| Tarmac | 122 | half the road with its white line, mirrored, 24 m long |
| Dirt road | 83 | the whole road with its grassy edges, about 55 m long |
| Verge | 44 | a strip 24 m long |
| Meadow | 31 | 55 to 65 m |
| Rock beside the road | 6 to 15 | one outcrop, with the turf around it |
| Far slopes | below 1 | a whole mountainside, from the air |

- **The edge of a dirt road is painted, not built.** Ruts, loose stones and the ragged turf are in one picture.
- **A meadow needs a big picture.** At 60 m per repeat nobody sees the pattern. Small ones look like a carpet.
- **The ground is dull and even.** Meadows average (69, 79, 48), verges (74, 85, 53), dirt (107, 106, 89), tarmac (62, 64, 63) and spruces (54, 57, 39). Only rock has strong contrast.

### Light

- All light on the scenery is baked. Each corner of a mesh stores how much sun and how much sky it gets.
- Near the road a separate shadow picture lies on top, 6.7 pixels per metre on the road and under 1 far away.
- The fourth channel of road and wall pictures is their gloss.
- About 10,500 points hold the light that falls on the cars.

### Plants

- 24 large spruces and 12 small ones are real models, in four steps of detail. The nearest step has 2,900 to 4,500 triangles, the farthest about 130. Every other tree is a flat photo, and in the woods one flat photo shows ten spruces.
- Almost all trees are spruces.
- 60,877 tufts of grass stand close to the road, nine per metre of road. Each is only .2 to 1 m wide and .2 to .45 m tall, in 11 kinds from one picture.

### Beside the road

- Printed tape on thin stakes runs along both sides, 6 to 7 m from the middle of the road. Four fifths of all tapes and nets stand within 15 m of it.
- Orange netting, tyre walls and arrow boards stand on the outside of corners.
- Boulders, lift pylons, a railway, chalets and tents give each stretch its own mark. Between them lies a lot of open meadow.

### The distance

- All mountains together have about 14,700 triangles, with one picture of 4096 pixels and three of 2048. They stand up to 5 km away.
- Rock is dark, snow is crisp and lies only on gentle ground and in gullies, and the lower slopes are green. There is hardly any haze.

### Running it

- A second, much simpler copy of the world, about 21,000 triangles, is drawn in mirrors and reflections.
- Six lists per place say what can be seen from there.
- Pictures always keep a quarter-size version in memory. Only the two sharpest steps are loaded while driving.

**Not worked out:** the file with fog, exposure and glare settings. Its field names can be read, its values can't yet. The fog above is judged from pictures.

## What levelkit took over

| Rule | In levelkit |
|---|---|
| Large meadow picture | `hillside` in `textures.py`, 40 m per repeat |
| Dirt road with painted edges | `track` in `textures.py`, the full width and 32 m long |
| Tapes, nets and stakes | `event=True` |
| Boulders | `boulders`, number per 100 m |
| Small tufts | `event=True` plants two small ones in place of each large one |
| Spruces first | `mix=dict(conifer=12, larch=1)` in `murmel_ring.py` |
| Dull ground colours | The palette in `murmel_ring.py` |
| Dark rock, crisp snow | `mountains` in `alpine.py`. Ribs too fine for the mesh are painted with their light and shade |
| Little haze | `fog=.00007` |

Still different: we use over three times the triangles, mostly for plants. Every tree of ours near the road is a model, and we have no separate world for reflections, no tyre walls, railway or tents. Flat trees from nearer by would be the first thing to change if the frame rate is too low.

## What levelkit does with it

- **Loops:** `closed` in `route.py` makes the road meet itself. Corners share out what is missing to a full turn, then the straights stretch or shrink.
- **Ground:** beside the road the roadsides decide, as in the country. Between the stretches of a big loop the ground is a skin stretched from one to the next, and out to heights given by compass bearing. That makes wide slopes instead of terraces.
- **Peaks:** one mesh, 10 km across, with one picture. Snow, rock and woods in it follow height and steepness, and the mountains shade each other.
- **Steep ground** turns to bare rock, and no trees stand on it.
- **Roadsides:** meadows behind wooden fences, drops behind low stone walls, and village streets.
- **Landmarks:** chalets, huts, a church, a gallery against avalanches, a cable car, hay bales, flags, boards and kerbs. All are made by code in `alpine.py`.
