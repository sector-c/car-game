# How the desert canyon is built

![Ochre Rim: the road on the rim, flat-topped hills, and the canyon below](views.jpg)

The measurements come from the user's copy of two Gran Turismo 4 files: the Grand Canyon dirt course, and a photo spot on the rim. Only numbers were taken. Our level, Ochre Rim, has its own road, rocks, pictures and names. Colours are estimates, as in [docs/valley](../valley/construction.md).

## The road

| | Original | Ochre Rim |
|---|---|---|
| Length | 3.5 km, all dirt | 2.3 km, all dirt |
| Lowest to highest point | 58 m | 8 m |
| Width, typical | 10 m, from 8.5 to 12.75 | 11 m |
| Gradient, typical and steepest tenth | 4%, over 10% | nearly flat |
| Corners | 38, typically 72 degrees at 35 m radius, tightest 10 m | 20 |
| Share under 80 m radius | 49% | not counted |
| Longest straight | 240 m | 226 m |

The original is a tight, hilly rally course. Ours is faster and flatter. More climb and tighter corners would bring it closer.

## What makes the place

- **The view goes down, not up.** From the rim the far side stands at eye level, and the horizon is a straight line all round. The picture falls away to 48 degrees below it. In the mountains it is the other way round.
- **On the course you mostly see flat-topped hills.** The skyline is only 2 to 8 degrees up, 10 at most, where the granite valley has 16 to 41. The canyon opens in a few places, beside the road.
- **Hard beds stand as cliffs, soft beds lie as slopes.** That makes the steps. [Coconino sandstone and Redwall limestone](https://home.nps.gov/grca/learn/nature/geologicformations.htm) are bold cliffs, and the shales between them are slopes. The Redwall alone is [400 to 500 feet high](https://hyperphysics.gsu.edu/hbase/geophys/grandstair.html).
- **Pale on top, red below, grey at the bottom.** In the sun the red beds are near (142, 101, 81) and the pale ones (155, 132, 124) to (168, 167, 169).
- **Blue shade.** The shaded side is (85, 85, 99), down to (41, 50, 67), and distance turns everything blue.
- **Brown ground.** The dirt road is near (109, 88, 73), the open ground (85, 71, 55) to (94, 81, 65).
- **Few, low, round trees.** They stand singly. Real ones are [Utah juniper, up to 6 m, and pinyon pine, up to 15 m](https://www.nps.gov/grca/learn/nature/trees.htm), with taller ponderosa pine only [where it is higher and wetter](https://www.nps.gov/grca/learn/nature/forests.htm).
- **Dry grass in belts.** Blond clumps 1.2 to 2.5 m high stand about 8 m from the middle of the road, along a third of each side.
- **A rally, with a crowd.** About 1,400 spectators stand behind tape and orange netting, 7 m from the middle of the road, along 29% of one side and 53% of the other, and also on rock ledges. They are 420,000 of 563,534 triangles. Netting 1.8 m high runs outside the corners.

The real canyon is [1.6 km deep and 16 km wide on average](https://home.nps.gov/grca/learn/management/statistics.htm). Ours is 950 m deep and 4.7 km wide, because the far country ends 5 km out.

## How levelkit does it

- `canyon.py` cuts the canyon into the far country. One profile from rim to river, `STAIR`, gives depth for every step of the way, and short steps come out as cliffs. Noise bends the rim, opens side canyons and leaves hills standing between them.
- All rock shares one tall picture, `BEDS`, placed by depth, so the beds run level through every wall and hill. How thick and what colour each bed is, is our own choice.
- The sun, the blue shade and the shadows that the walls throw on each other are in the vertex colours.
- The ground stays level for 18 m from the middle of the road. Nothing tall grows between the road and the edge.
- `mesas` are the flat-topped hills.

## Not done yet

- No people. They are what the original spends most on, and the biggest step left for all event levels.
- No ledges of flat slabs beside the road, and no dead wood.
- Close up, the rock just below the rim is coarse, because the ground is a 5 m grid.
