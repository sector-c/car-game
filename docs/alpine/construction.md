# How the alpine circuit is built

Measured from the user's copy of `c142`, which they identified as Eiger Nordwand, the long layout, from Gran Turismo on PS3. Only numbers were taken: our level has its own road, buildings, names and textures. The general layout of these games' files is described in the [modding guide](https://nenkai.github.io/gt-modding-hub/ps3/basics/file_structure/).

## Files

- `c142.rwy` is the driving surface: 17,715 points and 29,250 triangles in metres, 157 lines across the road with their distance, and 16 starting places. Each triangle has a surface number. 7 is tarmac. 8 covers the dirt stretches, by its place on the map.
- `c142.shapestream` and `c142.texstream` hold models and textures as small compressed blocks, so that the console can load them while driving. We did not rebuild the scenery from them.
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

## What levelkit does with it

- **Loops:** `closed` in `route.py` makes the road meet itself. Corners share out what is missing to a full turn, then the straights stretch or shrink.
- **Ground:** beside the road the roadsides decide, as in the country. Between the stretches of a big loop the ground is a skin stretched from one to the next, and out to heights given by compass bearing. That makes wide slopes instead of terraces.
- **Peaks:** one mesh, 10 km across, with one picture. Snow, rock and woods in it follow height and steepness, and the mountains shade each other.
- **Steep ground** turns to bare rock, and no trees stand on it.
- **Roadsides:** meadows behind wooden fences, drops behind low stone walls, and village streets.
- **Landmarks:** chalets, huts, a church, a gallery against avalanches, a cable car, hay bales, flags, boards and kerbs. All are made by code in `alpine.py`.
