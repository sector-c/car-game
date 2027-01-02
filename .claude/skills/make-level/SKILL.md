---
name: "make-level"
description: "Make original drivable levels for car-game, in the country, the high mountains or a city, as a stage or a circuit, by day or night. Use when designing, building, changing or checking a level, course, stage or track."
---

# Make level

Build original levels with the construction methods measured from arcade mountain and city courses. One short Python file describes the level. Out comes a folder that Godot loads and the `slide_car` car can drive.

## Setup

The tools are in `sector-c/car-game` under `tools/levelkit`, the sign lettering is in `tools/signkit`, and the Godot side is `godot/addons/level_kit`. `tools/levelkit/README.md` lists every key of the level file. Read it before writing one.

    pip install numpy pillow
    cd tools/levelkit
    python3 build.py levels/NAME.py /tmp/out --check               # map and checks, a few seconds
    python3 build.py levels/NAME.py ../../godot/levels             # the whole level, one to two minutes
    python3 build.py levels/NAME.py ../../godot/levels --night     # the same level after dark, as NAME_night

## How the originals are built

Follow these unless the user asks for another style. Details are in `docs/hakone/construction.md`, `docs/city/construction.md`, `docs/city/regions.md` for cities outside Japan, `docs/alpine/construction.md`, `docs/valley/construction.md` and `docs/canyon/construction.md`.

**Everywhere**

1. **The road comes first, and everything hangs off it.** About 8.6 m wide on these roads. Rally courses are wider and change more, see "Road widths".
2. **The two sides differ, and keep changing.** Something closed on one side, a view on the other, then they swap.
3. **Light is baked** into the vertex colours, by day and by night.
4. **Textures are photos.** Drawn ones look clean and even up close, and people notice.
5. **The picture is darker than you expect.** Roads are nearly black and shade is deep, so sunlit walls and signs stand out.
6. **Shadows on the road are sharp** and lie on it as their own layer.
7. **Small overlays tell the story:** worn lines, skid marks into slow corners, patches, arrow signs on the outside of bends.
8. **What you drive on is separate from what you see.** The builder makes a finer driving mesh, with walls that follow the roadside.
9. **Night is the same course with different light.** No sun or shade, lamps with a glow, and fog that goes almost black.

**Mountain**

- The road hardly ever runs straight: 43% is under 80 m radius, 36% nearly straight. Typical gradient 7%, steep parts 12%.
- Plants are 72% of the triangles. They come in depth bands: grass and bushes at the edge, modeled trees from 2 m behind it, flat trees behind those, painted tree lines, then a far ridge.

**City**

- The roads are faster: 5 to 8% is under 80 m radius, about half is nearly straight. Mostly flat, with ramps of 5 to 12%.
- The road changes level: on a deck above the streets, in a cutting, through a tunnel.
- Buildings are 30 to 57% of the triangles. They stand close, 20 to 45 m tall with a few over 80 m, and rise about 19 m above a raised road.
- Few wall and window textures serve all buildings. Outlines, billboards, shop signs and direction signs make the difference.
- At night, windows and signs give off their own light. Lamp pools are painted onto the road.
- Tunnels are orange by day and night, and so is the car inside them.
- **Streets are lopsided.** On a modern street course one side is a wall of buildings about 18 m from the middle, and the other opens up to a park or a wide square. The skyline rises 54 degrees on the high side and 16 to 33 on the low one. Our first city had tall fronts close on both sides, which reads as a corridor.
- **Something passes overhead** at a fifth of the places on its streets and half of those on its expressway: footbridges, sign gantries, raised roads.
- **It is dressed as an event.** Concrete blocks, a tall catch fence on bent posts, and banners on the blocks.
- **Roads are wide and covered in paint.** 13 to 15 m with 3 or 4 lanes. Words, arrows and diamonds every few metres, and brown anti-skid tarmac through the corners.
- **Colour comes from signs and trees.** Walls average a plain grey, tarmac (47, 48, 44), leaves a dark (38, 46, 22).
- The road is never the only road. Something opens off it every 150 to 300 m, and never more than about 600 m apart: side streets, crossroads, car parks, ramps. Each is closed within a few metres, and the city carries on behind it. See "Openings off the road".

**High mountains and event roads**

Measured from a modern console circuit. This is the level of finish to aim for outdoors.

- **Spend on what is beside the road.** Triangles there went 38% to buildings and props, 24% to trees, 18% to tapes, nets and barriers, 8% to road and verge, and 4% to ground. Ground is a few large triangles with a good picture.
- **Match the sharpness of a picture to how close you get.** Pixels per metre: props and signs 200, tarmac 120, dirt road 80, verge 45, meadow 30, rock 6 to 15, far slopes under 1.
- **Make repeats long.** A meadow picture should cover 40 m or more, and a dirt road 30 m or more in one picture, with its ragged grass edge painted in.
- **Keep the ground dull and even.** Meadow near (69, 79, 48), dirt (107, 106, 89), tarmac (62, 64, 63), spruce (54, 57, 39). Strong contrast belongs to rock, snow and signs.
- **Keep grass small.** Tufts .2 to 1 m wide and up to .45 m tall, many and close to the road.
- **Pick one main tree.** Nearly all spruce looks more like a real place than an even mix. Real models near the road, flat photos behind.
- **Dress it as an event.** Printed tape on thin stakes 6 to 7 m from the middle, orange netting and arrow boards outside corners, a few boulders, then open meadow.
- **Make far mountains dark and clear.** Dark rock, crisp snow only on gentle ground and in gullies, green lower slopes, hardly any haze.

**Forest valleys**

Measured from a console course through a North American granite valley.

- **Give the place one landmark and aim the road at it.** A sheer rock 600 to 1,000 m tall, 1 to 2 km away, ahead on 30 to 40% of the road and then gone again. `--check` prints the share.
- **Light the landmark.** Its face towards the sun is the brightest thing in the picture, its other side almost black.
- **Keep the floor fast and flat.** 10 to 14 m wide, typical gradient 1 to 2%. The mountains stand around the road, not under it.
- **Plant trees in groups with meadow between them.** Most stand 12 to 30 m from the middle of the road. Mix heights from 8 to 30 m.
- **Throw sharp tree shadows in streaks.** 15 to 30% of the road, with long sunny runs between. Even dapple everywhere looks like a tunnel.
- **Put gravel run-off outside corners.**
- **The highway never ends, the race leaves it.** The highway runs straight on at full width, with its lines and guardrails, and stays in sight for 60 m or more. A row of printed boards stands across it along the race's edge and turns the cars onto the gravel on its shoulder, over its white edge line. If a picture looks as if the tarmac gives way to dirt, the split is wrong.
- **Paint the road properly.** Dashes of 3 m with 4 m between them, a solid line in and before corners, narrow edge lines, and tarmac that gets paler and dustier in its last half metre.
- **Add a few buildings.** Single log cabins 25 to 50 m from the road, one group of white lodges under the rock wall, and something at each junction.

**Desert canyons**

Measured from a console rally course and a photo spot on a canyon's rim.

- **The view goes down.** The far rim stands at eye level and the horizon is a straight line. Nothing tall grows between the road and the edge, and a low stone wall is all that stands there.
- **Show the canyon in places, and flat-topped hills the rest of the time.** They stand only 2 to 10 degrees up.
- **Hard beds are cliffs, soft beds are slopes,** and every bed runs level through all walls and hills. Pale on top, red below, grey at the bottom. Shade and distance are blue.
- **Keep the road loose and busy.** About 10 m wide, 11 corners per km, half the road under 80 m radius, no straight over 250 m.
- **Keep the ground brown and open.** Single low round trees, belts of blond grass, boulders, tape and orange netting.

**Which mountains?**

Not all mountains are the same. Settle the region first, because it decides the rock, the ground, the trees, the colours and the road markings. Mixing them up is what makes a level look generic. Sources are in `docs/valley/construction.md`.

- **Swiss Alps (`alps`):** green, open and lived in. Bright turf runs up past the woods, because forest was cleared for grazing. Dark spruces with branches down to the ground, larch higher up. Cool grey walls and sharp peaks with snow. Chalets, villages, hay, cable cars. White lines.
- **Sierra Nevada (`sierra`):** tall, dry and golden. Pale granite without layers, sheer faces and round domes, no snow. Pines with orange-brown bare trunks and sky between them, woods nearly to the top. Golden grass, pale sand. Hardly any buildings. Yellow centre line.
- **Rockies (`rockies`):** dark woods under banded steps. Layered limestone in light and dark beds with snow on the ledges, dense spruce, yellow aspen at the meadow's edge. Yellow centre line.
- **Desert canyon (`desert`):** brown, bare and wide. Level beds of red and pale rock, flat-topped hills, junipers and pinyon pines lower than a house, blond grass. Yellow centre line.
- **Another place:** look up its rock, tree line, main trees, ground and road markings first, then add a region to `regions.py`. Measured or sourced facts go in the docs.

## Workflow

The road comes first. Settle it as a plain road that is fun to drive, and only then spend time on scenery.

1. **Brief.** Settle place, season, day or night, surfaces, length and mood. If the user gave none, choose and say so. 1 to 2 km is a good first version, about 65 to 75 seconds of driving for 1.8 km. Don't assume what kind of game it is: no racers, characters or co-driver calls unless the user asks.
2. **Draw the road in the course editor** (`tools/sketchpad`), or let the user draw it. It is a web page: a map from above, a 3D view to raise and lower the road, and a plain test drive. Look for a rhythm: a fast section, a slow corner to brake for, a linked pair of bends, one corner people will remember.
   - The user's copy is the artifact called "Course editor". Saved courses are in its database, collection `courses`: `title`, and the whole course as JSON text in `course`. Read them with `db_list`. If there is no such artifact, build one as the sketchpad's README says and publish it.
   - To offer the user a course you drew, add it to `sketches/` and publish the editor again. It opens on the first one, and lists the others under Courses.
3. **Agree on the road.** Ask the user to drive it and to flag what feels wrong (F). Each flag in `marks` is a distance and a note. Change the sketch, not the level, and repeat until they like it. Without a user to ask, go by the computer driver's time, the speed colours and the "To fix" list.
4. **Save it as `sketches/NAME.json`** in levelkit, the text in `course` as it is, and run `python3 sketch.py start sketches/NAME.json --like cedar_pass`. That writes `levels/NAME.py` with the road, its side routes and what leads off it, a first guess at the roadsides and the flags as comments. Use `--like` with the nearest place: `cedar_pass` for a wooded mountain pass, `frost_hollow` for snow, `lantern_bay` for a Japanese city, `alder_avenue` for an American one, `murmel_ring` for high mountains, `anvil_valley` for a forest valley, `ochre_rim` for a desert canyon. A sketch with a highway that runs on or comes in needs one of the last two. Read that file too: landmarks, its side roads and villages are not copied.
5. **Run `--check`** and open `map.png`. Distances for everything that follows come from there.
6. **Dress the sides** with `left` and `right`. Change something every 100 to 250 m, and give every change of width a reason (see "Road widths").
7. **Set the palette.** The photos take on its colours. Keep tarmac dark, about 55 to 75. In the country, give two colours for each leaf and for grass, dark to light, and keep grass duller than feels right. For snow or sand lower `sunlight` to about 0.55 and `shadow` to about 0.45, or it burns out.
8. **Build and drive it.** Run the computer driver, then take pictures and look at every one. Its time should be within a few seconds of the editor's.
9. **Fix the two weakest views** and repeat. Expect two to four rounds. Take the same views before and after each round, and put them side by side.
10. **Deliver** three or four pictures and the level file. Zip the built folder if the user has no Python. A 7 km level takes one to two minutes to build and is about 50 MB.

When the road changes later, replace the sketch and build again. Distances in the level file don't move with it, so read `map.png` and move the sides, spurs and checkpoints that need it.

To change the road of a level that has no sketch, run `python3 sketch.py points levels/NAME.py sketches/NAME.json`, open the result in the editor and use `**road("NAME")` in place of the level's `line`, `heights`, `width` and `surface`. A level can also be written by hand with those four keys.

## Country sides

Put `rail` where the hill falls away, usually the outside of a climbing bend, and `rock`, `wall` or `bank` opposite. `verge` is flat and open.

## Road widths

**Never build a course at one width, and never let the width wander.** A squeeze or a wide spot makes a section memorable or changes how hard it is. A road that swells and shrinks for no reason only looks wobbly. The arcade's rally courses work like this: the narrowest tenth of its desert is 7.5 m, the middle 11.5 m and the widest tenth 15.5 m.

Plan the widths together with the corners, before dressing the sides:

1. **Pick the usual width:** 10 to 12.5 m on a rally stage or a circuit, 9.5 m for a two-lane city road.
2. **Choose two to four places per kilometre that should be remembered,** and say in the level file what each one is for.
3. **Give each a reason the driver can see.** Change `left` and `right` in the same place.

| Use | For | How |
|---|---|---|
| Squeeze, 7.5 to 8.5 m | Nerve, and a place where overtaking stops | `bridges`, rock on both sides, a gallery, a tunnel, wall against guardrail, the last houses of a village, concrete blocks in a city |
| Wide spot, 13 to 14 m | Room to slide and to overtake | In and after a slow corner, both hairpins of a pair, the start and finish, a third lane on an expressway |
| Squeeze, then a wide corner | The best pair: hold your breath, then throw the car | End the squeeze at the corner's entry or in its middle |
| Wide, then tight | A trap that punishes speed | Only where the squeeze can be seen 60 m ahead |

- Keep a squeeze 40 to 100 m long, and leave 60 m or more before the next change, so that each one is noticed.
- A change takes about 40 m of road, half of it on each side of the distance in `width`. Add 20 m at both ends of a squeeze. `bridges` do this by themselves.
- Keep 7.5 m or more where cars race each other. Keep corners under 25 m radius at the usual width or wider.
- Red and white boards mark every real squeeze by themselves.
- `--check` lists each change with the reason it found. It fails on a road of one width, on too many changes, and on a change that nothing beside the road explains. Give that place a reason or take the change out. Don't add a change only to please the check.

## Circuits

- `loop=True` closes a country or alpine road into a circuit. Cities can't do this yet.
- **A road over itself** makes a place people remember: you see the bridge first, and drive it later. Give it a bend or a climb on each side, so that the crossing is not one long straight. With 6 m between the two, the bridge builds itself. `tunnels=[distance]` puts the lower road under solid ground instead, which needs 7.5 m. `levels/kestrel_eight.py` shows one.
- **Bank a corner** with the slider in the editor, which writes `bank`. 5 to 10 degrees reads as a fast country bend, 18 to 24 as a bowl. Bank a run of fast corners of 70 m or more, and leave slow and loose ones flat. The car's handling takes no extra grip from it: it changes the look and the lean.
- Let the corners add up to about 360 degrees in all, counting left against right. `--check` says how far corners and straights had to give to meet.
- Settle the line first. Closing the loop moves every distance, so read `heights`, `surface`, `left` and `right` off `map.png` afterwards.
- Keep the same height, surface and sides at the start and the finish.
- In the game, set `Laps` on the `Level` node. `Lap` and `LapCompleted` follow the car, and checkpoints and calls repeat every lap.

## Roads that branch off

Country and alpine levels can have extra roads in `branches`, and several ways round in `layouts`. `levels/murmel_ring.py` has both on a circuit and `levels/tamarack_fork.py` on a stage, and "Roads that branch off" in the README lists the keys.

- Each branch has a `leave` and a `join`, and either rough map `points` or one `radius`. Each layout lists its roads in driving order in `via`. Barriers close the roads a layout leaves out.
- A drawn shortcut often meets the road against the driving direction. Add a short `radius` branch at each end to turn in and out.
- If the road it joins lies lower, give the branch `heights` near its ends, or the link gets too steep.
- Keep checkpoints and surface changes about 50 m away from a junction.
- Drive every layout: add `layout=NAME` to the Godot check. Take pictures at each junction from both directions.

## Openings off the road

A road with nothing opening off it reads as a test track. `spurs` adds side roads that leave the racing road and are closed a little way in. The README's "Openings off the road" lists the keys, and `docs/city/junctions.md` the measurements behind them. `lantern_bay.py` has the city kinds and `cedar_pass.py` the country ones.

- **Space them like a real place.** In a city, one every 150 to 300 m on street stretches, in clusters: two or three within 35 m, or a crossroads, then 200 to 450 m with none. A ramp every 600 to 1300 m on an expressway. In the country nothing was measured. As a start, a gate, lane or track every 300 to 600 m, more near villages and where spectators would stand.
- **Shape them like the originals.** Side streets meet the road at 55 to 90 degrees, 5 to 7 m wide one way or 11 to 12 m both ways. Ramps leave at 10 to 25 degrees, about half the road's width, and climb or fall 5 to 8%. An on-ramp comes in from behind at 15 to 50 degrees (`angle` 130 to 165).
- **Close them where the player can see the barrier.** 8 to 30 m in for a street, 5 to 8 m for a gate or a car park, 50 to 80 m for a ramp. Past the barrier the road should go on, with buildings along it or a field beyond, so it looks like somewhere you could go.
- **Pick the barrier for the game's style.** Real ones: `jersey` blocks for streets and ramps, `boom` for car parks and driveways, `fence` for roadworks, `cones`, and `tape`, `gate`, `bales` or `logs` on a rally stage. `forcefield` is the arcade choice, a wall of light that stops the racers and lets traffic through. Use one style through a level unless the user asks for a mix.
- **Make the barrier part of a line.** A barrier standing alone in open ground looks as if you could drive round it, even where a wall stops you. In the country every spur is fenced along both sides to its barrier, and the fence runs on along the field's edge (`fence`: `rail` or `tape`). In a city, the buildings along a side street do this.
- **Dress the mouth.** A shallow corner becomes a gore with hatching, a crash cushion and a chevron board by itself. Direction signs (`route_signs`) before a ramp, and a crossing near a crossroads, finish it.
- **At night** every corner of a side street gets a lamp, and barriers carry amber lights. Look at the openings in the night pictures too: an unlit mouth is a hole in the wall of lights.
- Keep mouths 25 m from the start and the finish, out of tunnels, and apart from each other. Street kinds need the road at ground level.
- The city is built around them: buildings line each side street and close its end, and trees and lamps keep off it. Look at the map: a side street should show as a gap with buildings either side, not an empty lot.

## Forks, later

Some day a level should let the racer choose, as an expressway does when it splits: two lit boards, one road each way, and the race going on down either. Nothing in the game does this yet. The data is ready for it:

- Every spur is in `level.json` under `spurs`, with its name, kind, side, barrier and line on the map. `Level.Spurs` reads them in Godot.
- A drivable fork is a branch, not a spur. In country and alpine levels, `branches` and `layouts` already make roads that leave and rejoin. To open a spur, give it a `name`, move it to `branches` with `leave=("main", at)`, a `join` and `points` or a `radius`, and take out its barrier.
- Still to build: branches in cities, a route that can end on either of two roads (not only a lap), the choice itself (a trigger before the fork, the boards over the road, and which way the racer went), and barriers that open or close by layout. Use our own sign style and invented road names.

## High mountains

Set `place="alpine"`. Everything of a country level works, with three more sides: `alp` (meadow behind a wooden fence), `drop` (low stone wall over a steep fall) and `street` (kerb and pavement through a village).

- `rim`, `peaks`, `treeline` and `snowline` are needed. They shape the country around the road and the far mountains.
- Set `event=True` for tape, netting and small grass, and `boulders` to about 7 per 100 m.
- Keep `fog` between .00007 and .00013 and the game camera's `Far` near 7000, or the peaks vanish.
- Keep rock and grass colours darker than feels right. Bright rock burns out to white.
- Two stretches that lie close together at very different heights get a cliff between them. Move them apart if you don't want one.
- Villages, a church, a gallery and cable cars give people something to remember. The README lists their keys.

### Regions and great rocks

- Set `region` to `alps`, `sierra`, `rockies` or `desert`. It fills in everything the file does not set, so `palette={}` is enough to start.
- `--region NAME` builds the same road in another region as NAME_REGION. Put the pictures side by side: if they look alike, the region is not coming through.
- `cliffs` places the rocks, the landmark first. `runoff` is the gravel roadside. The README lists the keys.
- Point the sun at the landmark's face: a face that looks south wants `sun=(38, 150)`.
- To leave a highway for a loose road, or to join one, put a `highway` spur on the outside of a bend, with `at` where the race starts to bend away. To join one, add `joins=True` and put `at` where the race has finished bending in. Change `surface` where the two part, at the distance `--check` names. Use `bend` and `rise` to keep the highway in sight over the boards. Lines, guardrails, boards and arrows follow by themselves.
- `cabins` and `lodges` place buildings beside the road. They need flat ground, and the build prints `FAIL` where there is none.
- `canyon` cuts a canyon beside the road, in place of `rim` and `peaks`, and `mesas` adds flat-topped hills. Draw the road along the near rim and read `map.png`: the canyon must not reach the side where you put a side road.
- Build at most two levels at the same time. Each needs up to 6 GB of memory.

## City

Set `place="city"`. The ground is flat at height 0, and `heights` decides what the road is:

| Height | The road | Sides |
|---|---|---|
| 0, within 0.45 m | A street with shops, trees, power lines and pavements | `street`, or `event` (closed for a race: concrete blocks, catch fence, banners) |
| Above 0 | A ramp, then a deck on piers from 4.5 m | `parapet`, `panel` (sound wall), `railing` (open), `fence` (chain link), `twin` (a second carriageway) |
| Below 0 | A cutting between tiled walls | `cutting` |
| -6.2 or lower | A tunnel where `surface` is `Tunnel` | Set for you |

- Use all four in one level if it fits. Coming out of a tunnel or up over the roofs is what people remember.
- Allow 170 m of ramp for 10 m of height. Change from `street` to `parapet` just before the ramp starts to rise.
- Use `railing` where there is something to see, and `panel` to close a side before a view opens. `twin` makes an expressway feel wide. It is scenery, 10 m across, and needs that room. It goes on the right, because traffic keeps left.
- `buildings` sets their usual `height`, the share of `towers`, `density`, `styles` and wall colours. Low `flats`, `punched` and `brick` with `density=.6` read as a suburb. `glass`, `ribbon`, `office` and `fins` with more towers read as a business district.
- A city in Japan has 32 facade styles, and all are used unless `styles` picks some. Name a style more than once to see it more often. The six cut from street photos of buildings in Japan look the most real, so use them most: `danchi`, `walkway`, `hotel`, `square`, `blue_bands`, `steel_bands`. Sixteen more are Japanese: homes with balconies and washing (`mansion_*`, `gallery`, `stucco`, `siding`), shared buildings with firms' names on the windows (`pencil`, `striped`), and offices (`bands_*`, `curtain`, `bank` and more). The README has the list. For a city elsewhere, name the styles that fit. Variety of fronts is what a real street has most of, so add fronts before you add props.
- **Make streets lopsided** with `setback`: `setback=dict(left=0, right=[(0, 26), (215, 0)])` puts 26 m of park with rows of trees on the right, then buildings again. Swap sides every 200 m or so, and never open both at once for long.
- **Widen the main street** to 12 to 13 m with `lanes=3`. Keep 9 to 9.5 m and two lanes for side districts and expressways.
- **Put something overhead** every 100 to 300 m with `overheads`: a `footbridge` on a street, a `viaduct` at 45 to 65 degrees to the road over a street or a deck. Buildings, trees and lamps make room by themselves.
- **Use `event` sides** for the start and the busiest street, and plain `street` elsewhere, so the level has both.
- `grip=70` lays brown anti-skid tarmac through corners under 70 m radius, with bars in front. Higher values cover too much of the road.
- Use `tree_gap=8` and `lamps=24` on a main avenue. Keep leaves dark, near (22, 38, 16) to (92, 108, 50), and tarmac near 50. Keep most `walls` a neutral grey, with one warm style among them.
- Put `route_signs` before a ramp or tunnel, and `crossings` on streets.
- Keep 50 m or more between two stretches of road, so buildings fit between them.
- Keep `fog` low, about .0006. Haze is what makes a city look washed out.

## Make it the right country

Decide the country in the brief, then get its road rules right. People who know the place notice at once. Look up the official marking and sign rules, and don't guess or fall back on English.

Set `country` in the level file. levelkit has `"japan"`, which a city gets when it says nothing, and `"us"`. These rules come by themselves:

| | In Japan | In the United States |
|---|---|---|
| Side of the road | Traffic keeps left. The car starts in the left lane, the other carriageway lies on the right, ramps leave on the left | Everything the other way round |
| Words on the road | `スピード落せ` (slow down) before bends, `急カーブ` (sharp bend) before tight ones, `止まれ` (stop) where side streets come out. Written upright, the first character farthest from the driver, and turned around in the oncoming lane | `SLOW`, `ONLY`, `STOP`. In a message of several lines the first word is nearest the driver |
| Lines | White. A solid yellow middle line in bends of a two-way street means no overtaking | The middle line is double yellow. White dashes between lanes, solid before a crossing. One way roads have a yellow left edge |
| Numbers | The speed limit is painted in yellow, and stands on a round white sign with a red ring and blue figures | A white upright board in miles per hour, nothing on the road |
| Crossings | White bars, a white diamond in each lane before them, and a blue five-sided sign | White bars and a stop line at every corner |
| Stop and warning signs | Stop is a red triangle standing on its point. Warnings are yellow diamonds | Stop is a red octagon. Warnings are yellow diamonds |
| Direction signs | Green on expressways, blue on other roads, Japanese over Latin letters | Green with white letters |
| Signals | Three lamps lying in a row, green at the driver's left | Standing, red on top, on an arm across the far side of the crossing |

For any other country, say that levelkit doesn't have it yet, and add it to the table in `countries.py` first. `docs/city/regions.md` has the road rules of seven countries and recipes for a New York, an American hill town and a Seoul type of city. Look up the rules it marks with a star before you use them.

- **Settle two things: the country and the kind of city.** The country sets paint, signs, signals and the side of the road. The kind of city sets block length, wall heights, gaps and trees. New York and Seattle share the first and differ in the second.
- **A New York type city:** copy `levels/alder_avenue.py`. Set `country="us"` and `district="grid"`, which closes the walls and gives each building front its own width and height. Put a `crossroads` every 80 m on avenues. Avenues are 15 to 18 m wide with 4 or 5 lanes one way, house streets about 10 m with `two_way`. Give each stretch its own list in `styles`: lofts and brick houses, then `brownstone` with trees and no shops, then tall stone beside a park, then glass with `screens` for a bright district.
- **Turn the sun so that it shines along the avenue or across one wall of it.** In a closed grid one side is always in shade, so raise `ambient` to about .46.
- **South Korea is not Japan.** Traffic keeps right, the middle line is yellow, bus lanes are blue, and warnings are yellow triangles with a red edge. signkit has no Korean face yet.
- **Britain keeps left, the rest of Europe in the study keeps right.** Middle lines are white. Direction signs change colour by country: motorways are blue in Britain and Germany, and green in Italy.
- **The lopsided streets and bridges of the City section are not for everywhere.** A Manhattan avenue is tall on both sides with nothing overhead. What keeps it from being a corridor is a full side street about every 80 m, letting in sun, and one long park edge. Corners are plain right angles at 16 to 25 m radius.
- **An American hill town** has walls of 3 to 7 floors, slopes of 7 to 14% with flat crossings, wooden poles with wires, and signals on cables. **A Seoul avenue** has about 40 m of tarmac, trees on both sides and towers set far back.

Country and alpine levels have only plain white lines. Check arrow boards and posts there against the country too.

## Stores and signs

- Lettering comes from `tools/signkit`: 27 open-source English and Japanese faces, picked by the job they do, such as `highway`, `road_jp`, `race`, `brush` or `neon`. Its README says what each is for. `pick(text, size, roles...)` finds a face that has every character.
- A shopping street looks generic when the same flat board repeats. Mix Japanese and English, add small print such as opening hours and phone numbers, and vary the shape: flat boards, boxes, tall signs, awnings, round signs, lanterns.
- The 48 Japanese stores are in `STORES` in `stores.py`, the 48 American ones in `usa.py`. Keep the list at 48, or change `ACROSS` and `DOWN` with it. Invent every name, and start phone numbers with 00.
- `signs_names` picks the billboards, and `route_signs` takes `"港|Harbour"` for a Japanese name over the Latin one.
- Race gantries and tyre brands use `race`, a wide, squared motorsport face. Keep the Japanese display faces for Japanese words and shops: English set in `action` looks like a fake Asian font.
- Add a font only if its licence lets the file itself be passed on, and keep the licence beside it.

### Use free pictures on signs and ads

Lettering on a flat colour looks generic once a street has more than a few of them. Start from free material and add only the words by hand.

| For | Source | Licence |
|---|---|---|
| Product photos: food, radios, glasses, furniture | Poly Haven models, rendered on a coloured backdrop by `adphotos.py` | CC0 |
| Travel, hotel, film and theatre ads | A window cut from a Poly Haven panorama | CC0 |
| Beer, tea, jazz, old-fashioned brands, murals | Smithsonian Open Access: Japanese prints, textiles, old advertising art. Free to fetch from its public Amazon bucket, where `metadata/edan/` is the catalogue | CC0, marked on each picture |
| More art | The Met's Open Access pictures, in the public Google bucket `gcs-public-data--met` | CC0 only for works the Met marks as public domain. Check each one |
| What a shop sells | Phosphor pictograms, `tools/signkit/icons.py` | MIT, keep the licence file |
| Tyres, race sponsors | Our own cars, rendered the same way | Ours |

- **A new ad:** add a row to `VIEWS`, `ART` or `STUDIO` in `adphotos.py`, run it with that name, then lay the words out in `ADS` in `ads.py`. Add the source to `photos/SOURCES.md`.
- **Free pictures don't clear brands.** A free licence covers the picture, not a real company's name or logo in it. Keep the invented names, and look at every picture at full size for labels, stickers, shop names and recognisable products. `SMEAR` blurs small ones. Choose another picture when the shape itself is a known product.
- **Skip licences that bind the game:** "non-commercial", "no derivatives" and "share alike" (CC BY-SA). CC BY is usable, but needs a credit for each picture.
- **Mix the kinds of sign.** Upright signs dominate the driver's view, more than billboards. `LOOKS` in `ads.py` has neon, light bulbs, a pictogram, a picture, and plain. Leave a few plain.
- **Give every ad its own layout and backdrop colour.** Use strong, dark backdrops. White and pale ones burn out on lit boards, by day and by night.
- **Judge them from the driver's seat**, in the same views before and after. A picture that looks good on its own can vanish at 40 m.
- Only `country="us"` uses pictures so far. A Japanese set needs its own rows for the names in `BILLBOARDS` and `BLADES` in `citytex.py`, then `ads` and `blade_looks` in `countries.py`.

## Textures

- The photos are in `tools/levelkit/photos`, all CC0 or public domain, from ambientCG, Poly Haven and Wikimedia Commons. `photos/SOURCES.md` lists them.
- To add or change one, edit the tables at the top of `photos.py` and run `python3 photos.py NAME`. Both sites must be reachable: `ambientcg.com` and `dl.polyhaven.org`.
- Only use pictures whose licence allows use and redistribution in a game. Check it at the source, and keep the credit list complete.
- A street photo of a building makes the best front. Wikimedia Commons has many that are CC0 or public domain, but it often refuses downloads from a cloud session: then give the user links to candidates and ask them to drop the files in. Good ones are in even daylight, show four storeys or more, and have little in front. An angle is fine. Enter the corners of the part that repeats in `snaps.py`, which straightens it and marks the glass. Leave out signs, logos and people, and credit the photo.
- With no photo, put a front together in `fronts.py`: a wall photo, windows cut from another front, and painted slabs, rails, pipes and washing. `python3 fronts.py sheet.png` draws them all.
- Wikimedia Commons is also good for what the other two lack: a local bark, a rock face, old signs. Open the picture's own page and take only CC0 or public domain. Many pictures there are CC BY or CC BY-SA, which ask for credit and sometimes for the same licence on what you make. Space out searches, because the site soon answers 429 and may refuse every download. In a cloud session, `commons.wikimedia.org` and `upload.wikimedia.org` must be allowed.
- Good finds for a new place: a building front with its own window grid, a local paving, a bark or leaf, another sky.

## Night

- Use `--night` for a night version of a daytime level. For a level that is only ever dark, set `time="night"` in its file.
- Get the road and roadsides right by day first. Mistakes are hard to see in the dark.
- `lamps` is the distance between street lamps in metres, 36 in the country and 30 in a city unless set. A list such as `[(0, 36), (700, 0), (1100, 30)]` leaves a stretch dark, which makes the next lit part feel welcome. Light the slow corners.
- `night=dict(...)` changes the look: `sky`, `haze`, `cloud`, `clouds`, `fog`, `moon` and `lamp`. Raise `moon` if the unlit road is hard to read.
- In another scene, add the `CarLights` node under the car's `Body` when `Level.IsNight` is true. The demo does this already.

## Reflections and glints

- The `Level` node does these by itself. At night, tarmac reflects lamps, signs and cars. Shiny cars reflect the sky and the level around the followed car, by day and night.
- `Wetness`, 0 to 1, makes a night road look just rained on. The grip stays the same, so use the `Wet` surface if it should also be slippery.
- `GlintStrength` sets the stars on lamps, 1 as built and 0 off.
- Gravel, dirt and snow stay dull. Keep cars on render layer 1, and leave layers 11 to 13 on in the camera's cull mask.
- If the game runs slowly, turn off `CarReflections` first, then `RoadReflections`. The speed on a real graphics card has not been measured yet, so ask the user how it runs.

## Check in Godot

The game uses Godot 4.8 with C# (.NET 10). From `godot/`, after the level is in `godot/levels/`:

    dotnet build
    godot --headless --import
    godot --headless --fixed-fps 60 --disable-render-loop res://demo/level_demo.tscn -- NAME check
    xvfb-run -a godot --rendering-driver opengl3 --audio-driver Dummy --resolution 960x540 res://demo/level_demo.tscn -- NAME shots=/tmp/shots count=6

Run the import again after every rebuild, or the pictures show the old models. On a circuit, add `laps=2` to the check, so that the car also crosses the line. Add `look=40` to the pictures to turn the camera towards the roadside.

The `check` run must print `ok` with about 0 s off the road and every surface the level has. It takes a few seconds. Pictures take about 20 seconds without a graphics card, and need no `xvfb-run` on a computer with a screen. To play a level by hand, run the demo scene with `-- NAME`, such as `-- lantern_bay_night`. Add `car=NAME` for a car from `godot/cars/`, `wet` for a road after rain, `plain` to compare without the effects, `at=20,640` to choose where pictures are taken and `close` for pictures beside the car.

If the level has `spurs`, drive into each of them:

    godot --headless --fixed-fps 60 --disable-render-loop res://tests/spur_check.tscn -- NAME

It must print `ok` for every spur: the racer stops before the barrier, and where the barrier is a `forcefield`, a car that is not held back drives on through. Take pictures of each mouth from the racing road, with `look=45` or `look=-45`.

To race the finished level against three rivals, play `res://demo/race_demo.tscn -- NAME`. With `-- NAME check` the computer drives all four cars and the run must print `ok` for each.

In a cloud session without Godot: download the mono build from the `godotengine/godot-builds` releases on GitHub. If Microsoft's download site is blocked, the conda-forge packages `dotnet-sdk` and `dotnet-runtime` hold the same SDK. Set `DOTNET_ROOT` to their `lib/dotnet` folder and `DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1`. Their newest list may offer only a newer SDK. That builds the game too, as long as `dotnet-runtime` 10 is unpacked beside it. A `.conda` file is a zip holding `.tar.zst` archives.

## When a check fails

- **Two stretches too close, or too different in height:** lengthen the straight between the hairpins, or flatten `heights` there.
- **Corner too tight:** the inside edge needs about 10 m of radius on a 7.5 m road. Hairpins work well at 16 to 20.
- **Zone after the end:** the map shows the real length. Move the zones, or add road.
- **Too few corners or a long straight:** split the straight with a gentle 100 m bend.
- **Street not at ground level, or tunnel not deep enough:** the message names the first bad distance. `heights` are smoothed over 50 m, so put the flat part 30 to 50 m before the zone that needs it.
- **The computer driver gets stuck or falls:** read the distance it prints and look at that spot on the map.
- **The level loads with an error, or its sky is black:** it was built by another version of the tools. Build it again.

## Look for these in the pictures

Put them beside a picture of the style you are after. Differences are easier to see than faults.

- Everything pale and grey: lower `fog`, `ambient` and the tarmac colour.
- Country: bare ground between road and trees. Raise `plants` and `trees`.
- Country: trees all one colour. Add a second broadleaf kind to `mix` with autumn or lighter leaves.
- City: empty ground beside the road. Raise `density`, or turn it into a park with `setback`.
- City: tall buildings on both sides for more than 200 m, or nothing overhead for 300 m. Use `setback` and `overheads`.
- City: a sign, a road word or a side of the road from the wrong country, or words that read upside down from the driver's lane.
- City: a street that is all in shade. Turn `sun` so that it shines along the street.
- The same roadside on both sides for long stretches.
- A squeeze you only notice on the map. Bring rock, a wall or a bridge right up to the road.
- Mountains: trees that turn black against the light. Raise their dark colour.
- Mountains: a landmark that looks like a muffin or a pleated curtain. Give it another `seed`, or a different `width` and `face`.
- Mountains: you can't say which part of the world it is. Check rock, trees, grass and centre line against "Which mountains?".
- Desert: orange or white rock that glows. Lower `canyon_light`, and darken the ground before the rock.
- A surface that changes along a straight cut across the road. Give the level a region, and add a `highway` spur if one side is tarmac.
- City: shops that look alike. Check that names, scripts, shapes and colours change from door to door.
- Country: grass or dirt that looks like a carpet. Use a picture that covers more ground, and duller colours.
- Country: tufts as tall as the car's doors. Make them smaller and plant more.
- Mountains that look like pale noise. Darken the rock, and keep snow off steep faces.
- At night, a road you can't read beyond the headlights. Add lamps at the next corner or raise `moon`.
- A road that runs on and on with nothing opening off it. Add `spurs`.
- A side street that looks like an empty lot. Its buildings couldn't fit: move it away from the next corner or shorten it.
- A view with nothing in it. Place a landmark with `props`: a GLB of a hut, bridge, tower or parked car.

## Limits

- Roads can fork and rejoin, and a country or alpine road can pass over itself on a bridge or through a tunnel. No drivable crossroads, no crossings in cities and none between a road and a branch, and no drivable forks or circuits in cities. Side roads that are closed (`spurs`) work everywhere. Long tunnels exist only in cities. Add to the tools when a level needs more, and keep the checks passing.
- Water only as the stream under a bridge. No traffic, trams or people yet.
- Landmarks are models you make or the user supplies.

## Originality

Use the original courses for measurements only. Never copy their models, textures, signs, road layout or place names into a level or the repository. Textures are CC0 photos or painted by code. Invent names and logos. Use only open-source lettering, from `tools/signkit` for the world and `tools/carkit` for cars.
