# How the forest valley is built, and how mountain regions differ

Two things are in here: what we measured in a PS2 course through a North American granite valley, and what makes one mountain region look unlike another.

The measurements come from the user's copy of the Yosemite courses in Gran Turismo 4: one on tarmac, one on dirt and a short dirt one. Only numbers were taken. Our level has its own road, rocks, trees, pictures and names. The file format is described in the [modding guide](https://nenkai.github.io/gt-modding-hub/). It is an older game than the alpine circuit in [docs/alpine](../alpine/construction.md), so its triangle and picture budgets are no target. What holds up is how the place is put together.

## The road

| | Original, tarmac | Original, dirt | Anvil Valley |
|---|---|---|---|
| Length | 4.9 km | 3.5 km | 2.3 km, a third of it dirt |
| Lowest to highest point | 62 m | 35 m | 31 m |
| Width, typical | 15 m | 15.5 m | 10.5 to 12 m |
| Gradient, typical and steepest tenth | .8%, over 9.5% | 2%, over 8.2% | never over 6% |
| Typical corner | 45 degrees at 58 m radius | 42 degrees at 45 m | see `map.png` |
| Tightest corner | 24 m | 14 m | 30 m |
| Share under 80 m radius | 16% | 28% | not counted |

A valley floor is a wide, fast, nearly flat road. The mountains are around it, not under it. The widths of the originals include the tarmac beside the kerbs.

## What makes the place

- **One great rock as the landmark.** A single sheer face, pale in the sun and almost black on its shaded side, 750 to 1,000 m above the road and 1 to 2 km from the middle of the map. It stands ahead on 38% of the tarmac course and 34% of the dirt one, in several separate appearances, because the roads aim at it. It fills about 3% of the picture, 7% at most.
- **Walls of different height.** The skyline is 16 to 20 degrees up straight ahead, 41 degrees on the higher side and 28 on the lower one. The sky is only about 14% of the picture.
- **Trees in groups, with meadow between them.** About 525 per km within 60 m, half of them more than 28 m from the middle of the road, and very few closer than 12 m. They are 8.6, 15 and 30 m tall (shortest tenth, middle, tallest tenth). The tall ones have bare trunks and high crowns, so you look through the wood.
- **Sharp shadows in streaks.** 21% of the tarmac and 17% of the dirt lies in tree shade. The shade comes as crisp outlines about 8 m long, with sunny runs of several hundred metres between them. An even dapple everywhere, which our country levels have, looks like a tunnel of leaves.
- **Gravel run-off outside the corners,** wide and pale, where other tracks would have grass.
- **Dark greens, bright stone.** On screen the conifers are near (20, 21, 13), meadow (46, 48, 33), tarmac (51, 50, 49), dirt (110, 103, 98) and run-off (112 to 129, 106 to 122, 102 to 118). Only sand, rock and sky are bright. These are estimates: we took the picture to be 1.9 times brighter than the stored values.
- **People.** On the dirt course 76,500 of 272,776 triangles are spectators on the banks. Our tools have none yet.

Pixels per metre: tarmac 55, dirt road 30 to 40, verge and meadow 9 to 30, rock 40, tree branches 20, signs 40 to 90. The alpine circuit is sharper everywhere, so use its numbers.

## Leaving the highway

![A highway junction onto gravel, road markings, a log cabin and a lodge in Anvil Valley](junction.jpg)

The dirt course uses part of the paved one, and the places where it leaves and joins are the best thing in it.

- **The highway goes on, and the race leaves it.** The highway keeps its full width, its middle line, both edge lines and its guardrails, and stays in sight for 60 to 90 m. Nothing about it says that it ends.
- **Boards turn the race.** A row of printed boards on stone blocks stands straight across the highway, about 25 m long. It follows the edge of the race, not of the highway, and goes on for another 20 to 35 m beside the gravel. At one junction orange arrow boards stand behind it.
- **The gravel starts on the shoulder,** outside the highway's edge line. Pale gravel fills the wedge between the two roads.
- **You cross the highway's own edge line.** It runs on without a break, and the tarmac ends along it. The loose road never starts square across the road.
- **Gravel is carried onto the tarmac.** The first stretch has a picture of its own, in which gravel thins out over dusty tarmac, and the road is clean again after about 30 m.
- **Something stands there.** A small shop faces the junction, with spectators before it.

## Paint and tarmac

- Dashes in the middle are 3.0 m long with 3.8 m between them, and the line is solid in and before corners. Both edges have a narrow line.
- The tarmac picture covers half the road, 3.2 by 7.2 m, and is mirrored. It is dark in the middle, near (60, 60, 60), and up to (90, 90, 90) in the last half metre beside the edge line, where dust lies.
- The original's middle line is white. Ours is yellow, as on real roads in the United States, and [double where nobody may overtake](https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/part3.pdf).

## Buildings

- About ten log cabins stand along the tarmac course, 7 m high and 25 to 50 m from the road, with 142 triangles each. They come singly.
- One village lies on both sides of a slow part: long white lodges with dark roofs, 42 m long and 10 to 12 m high, and one larger house of 1,001 triangles 41 m from the road. Behind them the rock wall rises, which makes it look higher.
- The dirt course also crosses a bridge with a plank floor. We have none yet.

## Not all mountains are the same

![The same road in the Sierra Nevada, the Rockies and the Swiss Alps](three_regions.jpg)

Each region in `tools/levelkit/regions.py` sets the colours, the trees and the rock. The differences below decide what a place looks like. Where a line has no source, it is our own reading of pictures and maps, and worth checking when a level needs it.

| | Swiss Alps | Sierra Nevada | Rocky Mountains |
|---|---|---|---|
| Rock | Folded and mixed. The northern Prealps are [mainly limestone](https://en.wikipedia.org/wiki/Swiss_Alps) | [Over 90% granite](https://www.nps.gov/yose/learn/nature/geology.htm) in Yosemite, "an unlayered rock" | In Canada [layered limestone and shale](https://en.wikipedia.org/wiki/Canadian_Rockies), in the US mostly gneiss and granite |
| Shape of the rock | Sharp ridges and pyramids, grey walls above green slopes | Sheer faces where the granite has few cracks, towers where it has many, [rounded domes](https://en.wikipedia.org/wiki/Geology_of_the_Yosemite_area) where it peels | Canada: jagged, in steps, with wide U-shaped valleys. US: more rounded, with V-shaped ones |
| Rock colour in our levels | Cool mid grey | Pale and warm, dark water streaks | Light and dark bands, a little brown |
| Snow in summer | From [2,800 to 3,200 m](https://en.wikipedia.org/wiki/Swiss_Alps), so nearly always in sight | None in our level | On ledges and in gullies |
| Trees end at | About [1,800 m in the north, 2,000 m in the south](https://en.wikipedia.org/wiki/Swiss_Alps), several hundred metres [lower than they could](https://www.publish.csiro.au/rj/Fulltext/RJ18031), because forest was cleared for grazing | [3,200 to 3,600 m](https://en.wikipedia.org/wiki/Treeline): the woods climb over nearly everything | [2,400 m in Canada, 3,250 to 3,550 m in Colorado](https://en.wikipedia.org/wiki/Treeline) |
| Trees | Spruce, with larch and stone pine higher up, [by altitude](https://www.geo.uzh.ch/microsite/alpecole/static/course/lessons/12/12b.htm). Branches down to the ground | Pine and fir about half and half. Ponderosa pine has [orange-brown bark, an open crown](https://ucanr.edu/site/forest-research-and-outreach/ponderosa-pine-pinus-ponderosa) and a bare lower trunk. Oaks on the valley floor | [Dense spruce and fir, lodgepole pine, and aspen in the valley bottoms](https://home.nps.gov/glac/learn/education/life_zones.htm), yellow in autumn |
| Spacing | Closed woods with sharp edges against the meadow | Open. Near [100 big trees per hectare](https://link.springer.com/10.1186/s42408-018-0008-6) before fires were put out | Closed and dark |
| Ground | Grazed turf, bright green, up to the rock. Summer pasture is [about 11% of Switzerland](https://www.publish.csiro.au/rj/Fulltext/RJ18031) | Dry golden grass, pine needles, pale granite sand | Grey-green grass and low shrubs |
| People's marks | Villages, chalets, hay, cable cars | Few: log cabins, a white lodge, a fence, a parking place | The same |
| Road | White lines | [Yellow centre line](https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/part3.pdf), white edges, [yellow diamond signs](https://mutcd.fhwa.dot.gov/HTM/2009/part2/part2c.htm) | The same |

So a Swiss valley reads as green, open and lived in, with snow on top. A Sierra valley reads as tall, dry and golden, under one pale wall. The Rockies read as dark woods under banded grey steps.

## How levelkit does it

- `regions.py` fills in whatever the level file leaves out. `build.py levels/NAME.py OUT --region rockies` builds the same road in another region, which is a quick way to compare.
- `valley.py` holds the rest. A rock in `cliffs` is a closed shape of 4,320 or 10,320 triangles with its own picture, in which cracks, streaks, ledges, trees and sunlight are painted. `granite` is sheer and rounded on top. `layered` stands in steps and carries snow on them. A wooded skirt is raised at its foot, so it grows out of the hills.
- The build says how much of the road the first rock stands ahead on, and how much of it lies in tree shade. Anvil Valley has 36% and 16%.
- Each tree near the road is thrown along the sunlight as a flat jagged outline and drawn into one small picture per chunk, with the method the city uses for buildings.
- Trees stand in groups decided by a noise map, and the nearest slopes get real flat trees instead of a painted wood.

- `highway.py` paints the lines, dusts the edges and builds the changeover wherever the surface changes. `split.py` lays the highway on from where the race bends away, shapes the ground for it, and sets the guardrails and boards. `lodges.py` has the two buildings.

## Not done yet

- No people, no river, no plank bridge, and no tunnel through rock.
- Yellow diamond warning signs are missing. Corner boards are black on yellow in North America.
