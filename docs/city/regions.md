# Cities outside Japan

Our cities are Japanese down to the paint on the road. This is a study of what has to change for a city somewhere else. It has three parts: measurements of three console street courses (New York, Seattle and Seoul), the road rules of seven countries, and what `levelkit` needs before it can build them.

Only measurements were taken from the courses, which are the user's copies. No model, texture, sign, layout or name from them is in this repository.

## The short version

1. **A country is more than its signs.** The street plan, the height of the walls, how often side streets cut them, and the colour of the light separate these cities before any sign can be read.
2. **"Asia" is not one style.** Seoul drives on the right, paints its middle line yellow and gives its avenues ten lanes. It needs its own set as much as New York does.
3. **Neither is "America".** New York and Seattle share their paint, and almost nothing else. So the tools need two layers: a **country** for the rules, and a **city type** for the buildings and the street plan.
4. **Three of our city rules are Japanese, or come from one course.** Lopsided streets, something overhead every 100 to 300 m, and words on the road every few metres are all wrong for Manhattan.

## What the three courses measure

Distances are in metres from the middle of the road. Values are the middle of all places measured, one every 6 m.

| | New York | Seattle | Seoul |
|---|---:|---:|---:|
| Lap | 4.1 km | 3.9 km | 3.0 km |
| Corners, and how far a typical one turns | 14, 87 degrees | 23, 59 degrees | 11, 33 degrees |
| Typical tightest radius in a corner | 23 m | 27 m | 42 m |
| Nearly straight (over 500 m radius) | 54% | 46% | 52% |
| Longest straight | 590 m | 310 m | 330 m |
| Height difference | 4.5 m | 43 m | 4 m |
| Steepest 10% and 1% of the road | 1% and 2% | 7% and 14% | 1% and 2% |
| Drivable width, barrier to barrier | 21 m | 18 m | 32 m or more |
| Nearest wall 6 m up, near side / far side | 15 / 44 m | 14 / 63 m | 27 / 74 m |
| Skyline, higher side / lower side | 74 / 48 degrees | 36 / 15 | 53 / 21 |
| Top of the walls: middle / highest tenth | 51 / over 158 m | 14 / over 40 m | 28 / over 88 m |
| Gaps in the wall, each side: spacing / width | 72 / 12 m | 48 / 12 m | 69 / 18 m |
| Something overhead | 1% of places | 26% | 8% |
| Trees beside the road, one side / both | 30% / 3% | 31% / 4% | 66% / 32% |
| Tarmac, 0 to 255 | (72, 69, 67) | (55, 45, 41) | (50, 51, 49) |
| Walls near the road | (33, 33, 34), nearly all in shade | (50, 43, 39), warm | (54, 55, 56), neutral |
| Triangles per km | 34,000 | 48,000 | 32,000 |

How far to trust them:

- Colours are texture times baked light, times 1.9, our estimate of how the console showed them. Compare them with each other, not with the R246 figures in [construction.md](construction.md), which were read another way.
- Walls include grandstands, which lowers the heights in Seattle most of all.
- Gaps include yards and setbacks as well as side streets.
- Seoul's width is a lower limit, because the measurement stops 16 m from the middle.
- The line we measured along is 8% shorter than Seoul's real lap, because it cuts across two wide squares. New York and Seattle agree within 1%.

### New York: a canyon with slots

- **Both sides are tall at once.** Our rule says never to open or close both sides for long. Here the walls rise 74 degrees on one side and 48 on the other, and it doesn't feel like a corridor.
- **The slots are why.** A side street cuts the wall about every 72 m, and lets in a bar of sun. The real grid agrees: streets 200 feet apart, so about 80 m from one to the next ([plan of 1811](https://en.wikipedia.org/wiki/Commissioners%27_Plan_of_1811)).
- **It opens once.** A park edge with trees on one side, for about 250 m, is the relief.
- **Right angles.** Most corners are a plain 90 degrees at 16 to 25 m radius, with a long straight before them. That gives a hard braking rhythm that none of our levels has.
- **Flat, and nothing overhead.** Depth comes from the street running to a vanishing point, not from bridges.
- **Colour sits at street level and in one place.** Walls are dark and grey. One district is covered in lit boards, and the rest has hardly any.
- **The bottom floors differ from the top.** Shop fronts, awnings and scaffold roofs over the pavement fill the lowest 5 m.

### Seattle: a low brick town on a hill

- **Hills do the work.** 43 m of height and slopes up to 14%. Cross streets are flat shelves, so the car goes light at each one.
- **Low walls and a lot of sky.** The middle wall top is 14 m. Warm brick with arched windows and a heavy top edge stands near bare concrete car parks.
- **One raised road for a long stretch** instead of many small bridges. The course runs beside it and then under it.
- **Wires.** Wooden poles carry power lines along the street, and signals hang from cables across the junctions.
- **Concrete slabs** beside the tarmac, and lane lines made of raised dots.
- **Low evening sun** under purple cloud gives it the warm colour.

### Seoul: very wide and green

- **Room for ten or more lanes.** The tarmac is 38 to 40 m wide on the avenue. The race uses a part of it, behind concrete blocks.
- **Trees on both sides** at a third of the places, and on one side at two thirds. They hide the lower floors, and the towers stand free behind them.
- **Yellow in the middle.** A double yellow line, which spreads into a wide hatched island before junctions. It is the strongest colour on the road.
- **Mixed walls.** Plain office towers stand beside five-floor buildings with a sign on every floor.
- **Signals lie flat** on a long arm, as in Japan, but over the right-hand side of the road.

## Road rules by country

Each rule was looked up, except those marked with a star. Those are general knowledge and need a check before they go into a level.

| | Side | Middle line | Lane lines | Words |
|---|---|---|---|---|
| Japan | left | white, yellow for no overtaking | white | `スピード落せ`, first character farthest away |
| United States | right | always yellow: broken, or double for no overtaking | white, 3 m dash and 9 m gap | `STOP`, `ONLY`, `BUS LANE`, at least 1.8 m tall. In messages of several lines, the **first word is nearest** the driver |
| South Korea | right | yellow: solid, or broken where overtaking is allowed | white. Bus lanes blue | Korean\*, such as `정지` (stop) and `천천히` (slow) |
| Britain | left | white, 4 m mark and 2 m gap on slow roads | white | `SLOW`, `KEEP CLEAR`\* |
| France | right | white | white, 3 m dash and 10 m gap | few: `BUS`, `STOP`, 1.5 m tall in towns |
| Germany | right | white\* | white\* | few\*, mostly `30` and `BUS`. All yellow at roadworks\* |
| Italy | right | white | white | `STOP`, `BUS`, `TAXI`, all\* |

| | Zebra crossing | Stop | Warning | Speed limit |
|---|---|---|---|---|
| Japan | white bars, a diamond before it | red triangle on its point | yellow diamond | round, red ring, blue figures |
| United States | white bars .3 to .6 m wide | red octagon | yellow\* diamond | **white upright rectangle**, black figures\*, in miles per hour |
| South Korea | white bars | red octagon\*, `정지` | **yellow triangle**, red edge | round, red ring |
| Britain | black and white, **yellow globes** on posts, white zigzags before it | red octagon\* | white triangle\*, red edge | round, red ring, miles per hour\* |
| France | bars .5 m wide, gaps .5 to .8 m | red octagon\* | white triangle\*, red edge | round, red ring\* |
| Germany | bars\*, blue square sign\* | red octagon\* | white triangle\*, red edge | round, red ring\* |
| Italy | bars and gaps .5 m | red octagon\* | white triangle\*, red edge | round, red ring\* |

| | Direction signs | Signals | Edge of the road |
|---|---|---|---|
| Japan | green on expressways, blue on others | lying, green at the driver's left | |
| United States | green, white letters\* | standing, red on top. Lying is allowed with red at the left | yellow on the left of a one-way road, white on the right |
| South Korea | green, dark blue in cities, Korean over English | lying, 3 or 4 lamps with a green left arrow | yellow where parking is forbidden |
| Britain | blue on motorways, green on main roads, white on others | standing\*, on posts at the kerb | double yellow: no waiting. Yellow box junctions |
| France | blue, green or white by road\* | standing\*, on posts at the kerb, small copy low down | yellow where parking is forbidden |
| Germany | blue on motorways, yellow outside towns, white inside them | standing\* | white |
| Italy | **green** on motorways, **blue** outside towns, white inside them | standing\* | blue bays are paid parking |

Japan is from [construction.md](construction.md#japanese-roads), which says what was checked there. For the others:

- **United States:** [national manual, part 3](https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/part3.pdf) for paint, [chapter 2A](https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/Chapter2a.pdf) for sign shapes, and [an older part 4](https://mutcd.fhwa.dot.gov/HTm/2003/part4/part4d.htm) for signals (bottom of the housing at least 4.6 m above the road).
- **South Korea:** [official marking rules](https://www.law.go.kr/flDownload.do?flSeq=79139155) for paint colours, the [driver's manual](https://taas.koroad.or.kr/web/shp/dre/initSpecification.do), [signs overview](https://en.wikipedia.org/wiki/Road_signs_in_South_Korea) and [a driving guide](https://korea.stripes.com/travel/guide-driving-korea.html) for signals.
- **Britain:** [Traffic Signs Manual, chapter 5](https://assets.publishing.service.gov.uk/media/5c4ace6ded915d38a0611abc/traffic-signs-manual-chapter-05.pdf), [Know Your Traffic Signs](https://assets.publishing.service.gov.uk/media/655dca78046ed4000d8b9de7/know-your-traffic-signs-dft.pdf) and [the 1997 crossing rules](https://legislation.gov.uk/uksi/1997/2400/schedule/1/made), since replaced (globes about 30 cm wide, 2.1 to 3.1 m up).
- **France:** [official marking rules, part 7](https://equipementsdelaroute.cerema.fr/IMG/pdf/iisr_7epartie_vc_20250404.pdf).
- **Germany:** [European road safety leaflet](https://road-safety-charter.ec.europa.eu/sites/default/files/traffic_signs_and_signals_in_germany.pdf) for direction signs. This is the country with the most left to check.
- **Italy:** [marking and sign rules](https://www.cittametropolitana.bo.it/viabilita/Engine/RAServeFile.php/f/segnaletica/Normativaapposizionemanutenzionesegnaletica.pdf), articles 78 and 137 to 149.

## Recipes

Starting values for a level, to adjust by eye. The first three come from the measurements and the sources above. The European ones are only partly sourced and need a study of their own before we build one.

### New York type

- **Plan:** a grid. Avenues 30 m between walls with an 18 m roadway and 6 m pavements, streets 18 m between walls with about 10 m of road ([street widths](https://en.wikipedia.org/wiki/Commissioners%27_Plan_of_1811), [pavements a fifth of the street](https://thegreatestgrid.mcny.org/greatest-grid/sidewalks)). Blocks are 61 m along an avenue, and 185 to 280 m along a street.
- **Line:** right angles at 16 to 25 m radius, two or three straights of 300 to 600 m, and one diagonal or curved avenue to break the grid. Flat.
- **Walls:** no gaps between buildings, then a full side street every 80 m on an avenue. Heights from 15 to 160 m side by side. One park edge of 250 m or more.
- **Buildings:** four kinds are enough to start. Brick houses of 5 or 6 floors with fire escapes and a heavy top edge. Stone-faced blocks of 12 to 20 floors with a plain middle and decorated bottom and top. Towers that step back as they rise, which came from [the 1916 rules](https://en.wikipedia.org/wiki/1916_Zoning_Resolution). Glass slabs.
- **Roofs and street**, from general knowledge: wooden water tanks, awnings, scaffold roofs over the pavement, steam from covers, hydrants, no overhead wires.
- **Paint:** white dashes on one-way avenues, double yellow on two-way streets, wide white bars on all sides of a junction.
- **Trees:** few on avenues, one every 8 to 10 m on house streets, dense at the park.
- **Light:** hard sun through the side streets, everything else in shade.

### American hill town type

- **Plan:** blocks of 70 to 80 m with a flat shelf at each crossing and 7 to 14% between them.
- **Walls:** 3 to 7 floors, brick and painted stone, mixed with open car parks and multi-storey ones. Few towers, all in one direction, so they work as a landmark.
- **Street:** wooden poles with wires, signals on cables, curved lamp arms, concrete slabs at the edge.
- **Overhead:** one raised road for 300 m or more.
- **Trees:** small, in groups, on a quarter to a third of the route.
- **Light:** low and warm, or overcast.

### Seoul type

- **Plan:** one avenue about 40 m wide, and a second street about 17 m wide. Gentle bends, one tight turn round a monument or a square.
- **Walls:** set back 25 m or more on the avenue. Glass and stone offices of 15 to 25 floors, with 4 to 6 floor buildings between them that carry a sign on every floor.
- **Trees:** both sides, about 12 m apart (a rough measurement), round and dense.
- **Paint:** double yellow middle, yellow hatched islands, blue bus lane, white arrows in every lane.
- **Far view:** low green mountains at the end of the street.

### European types, a first sketch

- **Paris type:** even stone fronts up to 20 m to the top edge on streets wider than 20 m, then a sloped zinc roof ([height rules](https://www.techno-science.net/fr/definitions/reglements-d-urbanisme-de-paris)). Hardly any gaps, chamfered corners, rows of trees on the avenues, stone setts at the edges. The opposite of New York: every roof at one height.
- **British high street, German centre, Italian old town:** not studied. Each needs reference photos and its buildings looked up first.

## What levelkit has to learn

Everything below assumes Japan today. None of it has been changed by this study.

| Where | What is fixed now | What a country has to set |
|---|---|---|
| `city.py`, `lanes()` and `two_way` | oncoming lanes are on the right | side of the road |
| `build.py`, `start_right()` | the car starts in the left lane | side of the road. The game already reads the value |
| `build.py`, road lines | middle line white, yellow only in bends | colour, double or single, dash and gap |
| `build.py`, the `twin` check | `twin` must be on the right | the other side where traffic keeps right |
| `citytex.py`, `MARKS` and `city.py`, `marks()` | the words, yellow numbers, diamond before a crossing | words, their reading order, colours |
| `citytex.py`, `PLATES` and `city.py`, `signs()` | Japanese signs, on the left | four signs, and which side they stand on |
| `citytex.py`, `route_signs()` | Japanese over Latin, turn-off arrow to the left | colours, script, arrow side |
| `city.py`, signals at `crossings` | three lamps lying | standing or lying, on an arm, a post or a cable |
| `city.py`, `poles()` | power poles on every street | on or off, and wood or concrete |
| `spurs.py` | ramps leave on the left, side-street traffic keeps left | side of the road |
| `stores.py`, `BILLBOARDS`, `BLADES` | 48 Japanese stores, upright signs | a list of stores for each country |
| `fronts.py`, `photos.py` | 16 Japanese fronts, 10 that look Western | fronts for each city type |
| `_build()` | rows with small random gaps | blocks: closed walls, then a side street at a fixed spacing |

### Proposed shape

Two settings in a level file:

    country="us",            # side of the road, paint, signs, signals, lettering, stores. "japan" when left out
    district="grid",         # block length, wall heights, gaps, setbacks, roof and street furniture

Countries go in a table in one new file, so that adding one means filling in a row and painting four signs. Levels without these settings must build exactly as they do now.

### Lettering

- **United States:** ready. `highway` is drawn after the US highway face.
- **Germany:** ready. `autobahn`.
- **South Korea:** missing. No face in signkit is meant for Korean. We need two or three open ones: one for road signs and one or two for shops.
- **Britain, France, Italy:** no road face yet. `highway` can stand in, but it will look American.

### Order of work

1. `country`, with Japan moved into it and nothing else changed. Lantern Bay must come out the same as before.
2. United States rules, with an original New York type level: a grid, a park edge, one bright district. It tests the most new things at once, and its lettering is ready.
3. The hill town type, with the same country and a new district. This proves that the two settings are really separate.
4. South Korea, after adding the lettering.
5. One European country, after a study of its own.

## How it was measured

The courses are PlayStation 2 files. Another study in this project worked out how to read them, with the help of the [public format notes](https://nenkai.github.io/gt-modding-hub/formats/courses/gt4_coursedata/). Everything was drawn in our own viewer to check that it had been read correctly. The driving surface gave the line and the width. For walls, trees and things overhead, points were spread over every triangle, and every 6 m a slice 5 m deep was taken across the road.
