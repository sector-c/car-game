# levelkit

Builds original levels the way the Hakone course we studied was built: one road, roadsides and hills that follow it, layers of plants, and sunlight baked into the models. One Python file per level goes in, a folder that Godot can drive comes out. City levels follow what we measured in two city courses, and alpine levels a 7 km circuit. The choices are explained for [the mountain](../../docs/hakone/construction.md), [the city](../../docs/city/construction.md), [the forest valley and the mountain regions](../../docs/valley/construction.md) and [the alpine circuit](../../docs/alpine/construction.md).

    pip install numpy pillow
    python3 build.py levels/cedar_pass.py /tmp/out --check            # map and checks, about 5 seconds
    python3 build.py levels/cedar_pass.py ../../godot/levels          # the whole level, about a minute
    python3 build.py levels/cedar_pass.py ../../godot/levels --night  # the same level after dark, as cedar_pass_night

Then, in `godot/`: build the C# project, let Godot import, and open `demo/level_demo.tscn`. `godot/levels/` is not committed, because the spec rebuilds it exactly.

| File | Purpose |
|---|---|
| `levels/cedar_pass.py`, `levels/frost_hollow.py` | Two finished levels to copy from: a wooded mountain pass with a gravel crest, and a snow stage |
| `levels/lantern_bay.py` | A finished city level: a shopping street, a raised expressway, a cutting and a tunnel |
| `levels/alder_avenue.py` | A finished city level in the style of New York: one way avenues, house streets, a park and a bright district |
| `countries.py` | What changes from country to country in a city: one entry for Japan, one for the United States |
| `usa.py`, `usa_parts.py` | The American stores, signs, paint and building fronts, and the things that stand in an American street |
| `levels/murmel_ring.py` | A finished alpine circuit of 7.3 km: villages, a climb through the wood, a gallery, gravel over the pass. Takes one to two minutes to build |
| `levels/anvil_valley.py` | A finished valley circuit of 2.3 km under a granite wall, two thirds tarmac and one third dirt. Also builds as the Rockies or the Alps with `--region` |
| `levels/heron_gap.py` | A finished country level whose road was drawn in the [course editor](../sketchpad/README.md) |
| `sketch.py`, `sketches/` | Roads from the course editor. `start` begins a level on one, `points` turns a level's road into one |
| `levels/tamarack_fork.py` | A stage that leaves a highway for gravel, with a dirt shortcut and a highway home, all from the course editor |
| `levels/kestrel_eight.py` | A figure of eight of 2.5 km with banked corners, which crosses over itself on a bridge |
| `levels/ochre_rim.py` | A finished dirt circuit of 2.3 km along the rim of a desert canyon |
| `route.py` | Corners and heights to a centre line, plus the co-driver calls |
| `levelkit.py` | Roadside cross-sections, hills, planting, baked shade, plant models |
| `city.py` | City levels: roadsides, buildings, signs, tunnels, lamps |
| `overhead.py` | Footbridges and raised roads that cross above a city road |
| `fronts.py` | Sixteen Japanese building fronts, put together from photos of walls and windows. `python3 fronts.py sheet.png` draws them all |
| `snaps.py` | Six Japanese building fronts, cut out of street photos and straightened. `python3 snaps.py FOLDER` makes them again from the downloaded photos |
| `widths.py` | Finds where the road gets narrower or wider, and looks for the reason beside it |
| `crossing.py` | Where the road crosses itself: finds the places, and builds the bridge or the tunnel |
| `bridges.py` | Stone bridges, their ravines and streams, and the red and white boards at a squeeze |
| `gate.py` | The race gantry over the start, the finish and the checkpoints |
| `alpine.py` | Alpine levels: wide slopes, peaks, chalets, galleries, cable cars, boards, kerbs |
| `valley.py`, `regions.py` | Alpine levels with a `region`: great rocks, tall trees in groups, sharp tree shadows, gravel run-off, and the look of each part of the world |
| `stores.py` | The 48 stores of a city: names, fronts, and the signs they hang out. Lettered with the faces in [signkit](../signkit/README.md) |
| `photos/`, `photos.py` | Free photo textures (CC0, public domain) from ambientCG and Poly Haven, and the script that fetches and prepares them. [SOURCES.md](photos/SOURCES.md) lists every one |
| `ads.py`, `adphotos.py`, `photos/ads/` | Billboards, upright signs and window posters with pictures on them, and the script that makes the pictures from free panoramas, 3D scans and museum art. Used where a country sets `ads` and `blade_looks` in `countries.py`: the United States so far |
| `textures.py`, `citytex.py` | Brings the photos to the level's colours, and paints what has no photo: wear, road paint, signs, glow at night |
| `shadow.py` | Sharp shadows of buildings, poles and wires, baked onto the road of a city by day |
| `build.py` | Checks, map, meshes, driving surface and export |
| `mesh.py`, `glb.py` | Triangle helpers and a small GLB writer |
| `measure.py` | Prints the Hakone numbers from your own copy of the files |

## The level file

Distances are metres along the road. A list such as `[(0, "rail"), (330, "bank")]` means "from here on".

| Key | Meaning |
|---|---|
| `line` | The road, in order: `("straight", metres)`, `("left", radius, degrees)`, `("right", radius, degrees)` |
| `bank` | `(distance, degrees)`, positive leans into a right bend, with an even change from one to the next. 30 is as steep as a speedway. The course editor writes it. Roadsides stay level |
| `tunnels` | Nothing is needed where the road crosses itself: with 6 m or more between the two stretches, at 30 degrees or more, the upper one gets a bridge. A distance in this list, near where the road passes below, makes it a tunnel of about 60 m, which needs 7.5 m. Not in cities |
| `loop` | `True` makes a circuit: the road is bent and stretched until it meets itself, and `--check` prints by how much. Turn about 360 degrees in all, or 0 for a figure of eight. Distances are those after closing, so read them off `map.png`. `run_out` has no effect. Not for cities yet |
| `heights` | `(distance, height)` points. They are smoothed over `crest` metres, 50 by default |
| `width` | Road width, 6 to 14. Give a list: each change eases in over about 40 m, half of it before the distance you name. See "Widths" |
| `bridges` | `dict(at=)`, and if wanted `length` (28), `width` (7.5), `depth` of the ravine (7) and `dry` (no stream, as in a desert). A narrow stone bridge over a ravine of its own. Not in cities. Put it on a straight, 60 m or more from side roads and other stretches |
| `surface` | `Tarmac`, `Gravel`, `Dirt`, `Snow`, `Wet`, `Water` or `Tunnel`, or the same with a 2. These are the names `slide_car` reads. Each changes over a 10 m blend |
| `left`, `right` | `verge` (flat grass), `bank` (grass rising), `rock` (cut cliff), `wall` (stone), `rail` (guardrail over a drop) |
| `trees` | 0 to 1, or `dict(left=..., right=...)` with lists |
| `mix` | Share of each tree: `conifer`, and any other name for a broadleaf tree with its own leaf colours |
| `plants` | Amount of grass and low bushes, 1 is normal |
| `sun` | Height and compass bearing in degrees |
| `time` | `day` or `night`. Night takes away the sun and leaf shadows, darkens the fog, adds stars and a moon where `sun` points, and lights the lamps |
| `lamps` | Metres between street lamps, or a list such as `[(0, 36), (700, 0)]` to leave a stretch dark. 36 at night and none by day unless set |
| `night` | Overrides for the night look: `sky`, `haze`, `cloud`, `clouds`, `fog`, and the baked `moon` and `lamp` light |
| `checkpoints` | Distances. Start, checkpoints and finish get a gantry: a lattice arch with a lettered board, and start lights at the start |
| `props` | `dict(scene="res://...", at=, offset=, turn=, scale=)` for your own models. `offset` is metres right of the centre |
| `palette` | All colours, plus `clouds`, `fog`, `sunlight`, `ambient` (light in the shade), `shadow` (strength of the shadows on the road) and `sky_photo` (`fair` or `dull`; `None` paints a sky instead) |

## Widths

A level should have squeezes and wide spots, each for a reason. `--check` prints every change of at least 0.75 m and 8%, and what explains it:

    ok   narrows from 12.5 to 8.5 m at 176: rock on both sides
    ok   widens from 8.5 to 12.5 m at 272: room in the left bend at 186

It fails if

- the widest and the narrowest place differ by less than 2.5 m,
- there are more than 5.5 changes per kilometre, or more than 1 km without one,
- nothing explains a change. A squeeze needs something close on both sides, or rock or a wall on one. A wide spot needs a bend, a junction, or the start and finish, within 80 m. In a city a sharp corner into another street explains both. Going back to the usual width needs nothing.

## City levels

Set `place="city"`. The ground is flat at height 0, and the road's `heights` decide what it is:

| Height | The road | Sides to use |
|---|---|---|
| 0 (within 0.45 m) | A street | `street`: kerb, pavement, fence, trees, shops. `event`: the same street closed for a race, with concrete blocks, a catch fence and banners |
| Above 0 | A ramp, then a deck on piers from 4.5 m up | `parapet` (concrete), `panel` (sound wall), `railing` (open, with a view), `fence` (chain link on a wall), `twin` (a second carriageway beside yours, 10 m wide, on the right only) |
| Below 0 | A cutting between tiled walls | `cutting` |
| -6.2 or lower | A tunnel, wherever `surface` is `Tunnel` | Set for you |

| Key | Meaning |
|---|---|
| `country` | `"japan"` unless set, or `"us"`. See [Countries](#countries) |
| `district` | `"loose"` unless set: rows of buildings with small gaps. `"grid"` builds closed blocks, wall to wall, along the road and every side street. Each building front has its own usual width and height then, so `height`, `spread` and `towers` have no effect. Only with `country="us"` so far |
| `buildings` | `dict(height=22, spread=.42, towers=.06, density=.86, signs=.30, shops=True, styles=[...], walls={style: colour})`. `height` is the usual height in metres, `towers` the share of very tall ones. `density` can be a list along the road. In a grid, `styles` and `shops` can be lists too, such as `styles=[(0, [...]), (500, [...])]`, and `screens=[(0, 0), (1180, .85)]` is the share of fronts covered in bright boards |
| `route_signs` | `(distance, "straight on", "turn off")`: direction signs over the road. `"港\|Harbour"` sets the Japanese name over the Latin one |
| `crossings` | Distances of zebra crossings with signals. Put them on streets |
| `signs_names` | Up to sixteen names for the billboards, in any script. A name from `BILLBOARDS` in `citytex.py` keeps its design. Leave it out for all sixteen |
| `lamps` | 30 by day and night unless set |
| `two_way` | `1` where a street carries both directions and `0` where it does not, or a list along the road. Leave it out and the number of lanes decides |
| `street_names` | Up to sixteen names for the boards at American street corners |
| `lanes` | Lanes across the road, 2 unless set, or a list along it. A street with 2 carries both directions. With 3 or more, and on decks and in tunnels, all lanes run your way |
| `setback` | Metres that the buildings of a street stand back, such as `dict(left=0, right=[(0, 26), (215, 0)])`. Grass and rows of trees fill the space. 0 unless set |
| `overheads` | What crosses above: `dict(kind="footbridge", at=188)`, which needs a pavement on both sides, or `dict(kind="viaduct", at=276, angle=62)`, a raised road on piers. `wide`, `reach`, `clear` and `deep` change their size in metres |
| `grip` | Brown anti-skid tarmac in corners under this radius, with bars in front of them. None unless set |
| `tree_gap` | Metres between street trees, 13 unless set |

The palette can also have `grass` (two colours, for `setback`) and `grip` (one).

### Countries

A city level stands in Japan unless it sets `country`. The setting brings its own side of the road, paint, signs, signals, stores, billboards and building fronts.

**Japan.** Traffic keeps left, so the car starts in the left lane (`Level.StartRight`), `twin` lies on the right and ramps leave on the left unless told otherwise. Words on the road are `スピード落せ`, `急カーブ` and `止まれ`. Direction signs are green on expressways and blue on streets. [docs/city/construction.md](../../docs/city/construction.md#japanese-roads) has the list and the sources.

**United States** (`country="us"`). Traffic keeps right, so the car starts in the right lane, `twin` lies on the left and ramps leave on the right. The middle line is double yellow, lanes are parted by white dashes, and a one way road has a yellow left edge. Each side street or crossroads 6 m wide or more gets crosswalks, stop lines, standing signals on mast arms, and a street name. Words are `SLOW`, `ONLY` and `STOP`. Streets have no power lines. Older houses carry fire escapes, cornices and water tanks by themselves, and there are hydrants, scaffold roofs, subway stairs and parked cars. [docs/city/regions.md](../../docs/city/regions.md) has the measurements and the sources.

To add a country, add a `Country` to the table in `countries.py`. What it shares with another one it can take from there. Road words, signs, stores and fronts of its own go in a file like `usa.py`.

Facade styles. Unless `styles` picks some, a city uses all that its country lists, photographed fronts included. Name a style more than once to see it more often:

| Kind | Styles |
|---|---|
| Photographed fronts | `glass`, `ribbon`, `office`, `fins`, `piers`, `slab`, `flats`, `punched`, `stone`, `brick`. `walls` sets the colour of their solid parts |
| Real fronts in Japan, from street photos | `danchi`, `walkway`, `hotel`, `square`, `blue_bands`, `steel_bands` |
| Japanese homes | `mansion_white`, `mansion_beige`, `mansion_brown`, `gallery` (balconies or open walkways), `stucco`, `siding` |
| Small shared buildings on shopping streets | `pencil`, `striped` (firms' names on the windows), `metal` |
| Japanese offices | `cast`, `bank`, `stone_grid`, `bands_dark`, `bands_grey`, `curtain`, `louvres` |
| American houses | `tenement_red`, `tenement_tan` and `brownstone` (4 to 6 floors), `apartment`, `prewar` (6 to 16) |
| American business streets | `loft`, `loft_green` (cast iron, 5 to 8 floors), `limestone` (11 to 20), `deco`, `deco_brick` (towers that step back, 18 to 40) |

The palette needs no grass, rock, bush or tuft colours, but `road` needs a colour for `Tunnel` if there is one. Keep 50 m or more between stretches of road, so that buildings fit.

## Alpine levels

Set `place="alpine"`. Everything of a country level works, and three more roadsides: `alp` (meadow behind a wooden fence), `drop` (low stone wall over a steep fall) and `street` (kerb and pavement through a village).

| Key | Meaning |
|---|---|
| `rim` | Needed. `(bearing, height)` points: how high the country stands at the edge of the map |
| `peaks` | Needed. `(bearing, distance, height, width)` of each mountain, in metres from the middle of the map. The mesh ends 5 km out |
| `treeline`, `snowline` | Needed. Heights for the far mountains |
| `woods`, `lasttrees` | Share of wood beyond the roadside planting, and the height where it stops |
| `villages` | `(from, to, "left", "right" or "both")`: rows of chalets |
| `church`, `huts` | `(distance, offset)` of each church, and how many huts to scatter over the meadows |
| `galleries` | `(from, to, side of the hill)`: a roof against avalanches. Use `wall` on the hill side and `drop` on the other |
| `cableways` | `dict(start=(distance, offset), end=(distance, offset), cabins=6, gap=210)` |
| `bales`, `flags`, `boards` | `(distance, offset)`, distances, and `(distance, side)`. Quick corners get boards by themselves |
| `event` | `True` dresses the road for a race: printed tape on stakes along loose roads, orange netting outside corners under 95 m radius, and two small tufts of grass in place of each large one |
| `boulders` | Boulders per 100 m of road, 0 unless set |
| `fast` | `True` allows straights up to 500 m, and only 15% corners |

Keep `fog` between .00007 and .00013, or the peaks disappear, and give the game's camera a `Far` of about 7000. Tarmac corners under 130 m radius get kerbs. The names on the flags, boards and tapes are set in `alpine.py`.

### Regions

Not all mountains are the same. `region` in an alpine level sets the rock, the ground, the trees, the colours and the road markings of one part of the world. Anything the file says itself wins, also single colours in `palette`. `--region NAME` builds a level with a region as if it stood in another one.

| `region` | Rock | Trees | Ground and road |
|---|---|---|---|
| `alps` | Cool grey walls, snow on the peaks | Tall spruce, some larch and broadleaf. Meadows above the woods | Green turf, white centre line |
| `sierra` | Pale, sheer, warm granite, no snow | Tall pines with bare trunks, some fir and oak, far up the slopes | Dry golden grass, yellow centre line |
| `rockies` | Limestone in light and dark steps, snow on the ledges | Dark spruce, yellow aspen | Grey-green grass, yellow centre line |
| `desert` | Flat beds of red, pale and grey rock | A few low junipers and pinyon pines | Brown earth, blond grass, yellow centre line |

These keys need a `region`:

| Key | Meaning |
|---|---|
| `cliffs` | Great rocks, the landmark first: `dict(bearing=, far=, width=, height=)` from the middle of the map, and if wanted `depth`, `face` (the compass bearing the sheer side looks to), `style` (`granite` or `layered`), `skirt` (height of the wooded slope at its foot as a share of the rock's) and `seed`. Keep `far` above half the map plus half the rock |
| `runoff` | A roadside for `left` and `right`: 9 m of gravel outside a corner |
| `forested`, `slope_trees` | How much of the far slopes is wood, and how many real trees stand on the nearest ones |
| `spruce` | Size of the spruces, 1 is 5 to 20 m |
| `cabins`, `lodges` | `(distance, offset)` of log cabins (12.5 by 8 m) and white lodges (40 by 11 m), offset right of the middle of the road. Their fronts face it. They need fairly flat ground, about 25 and 44 m out, and the build prints `FAIL` where there is none |
| `canyon` | `dict(bearing=, at=, width=, depth=)`: a canyon beside the road. `bearing` points from the middle of the map to the far rim, and `at` is how many metres out the near rim lies. The road may run past it, because the ground near the road stays level. It takes the place of `rim` and `peaks` |
| `mesas` | With a `canyon`: flat-topped hills, `dict(bearing=, far=, width=, height=)` |
| `canyon_light` | How bright the canyon's rock is, .46 unless set |
| `yellow_line`, `brand` | Centre line and corner boards in yellow, and the name on tapes and boards |

Levels with a region get finer road paint: dashes of 3 m, a double line in and near corners, and dusty edges. Where the surface changes, the two meet along a ragged slant with gravel carried onto the tarmac. To leave a highway for a loose road, add a `highway` spur on the outside of a bend: `dict(kind="highway", at=1318, side="left", bend=30, rise=5)`. Here `at` is where the race starts to bend away, and the highway runs straight on from there with its width, lines and guardrails. Boards turn the race onto the loose road on its shoulder. With `joins=True` the highway comes in from behind, and `at` is where the race has finished bending onto it. Put the surface change where the two part, about 25 m on. `--check` says the exact distance. `bend` and `rise` turn and lift the highway further on, so that it can be seen over the boards. It takes no `angle`, because the bend sets it. `levels/anvil_valley.py` has both, and `levels/ochre_rim.py` is a canyon.

`--check` says on how much of the road the first rock stands ahead. 30 to 40% is good. Turn straights towards it, or move it, and keep the trees on the inside of the bend thin. The full build also says how much of the road lies in tree shade, where 15 to 30% is good.

## Roads that branch off

A country or alpine level can have more roads than the one in `line`, and offer several ways round. `levels/murmel_ring.py` has both on a circuit, and `levels/tamarack_fork.py` on a stage.

`branches` lists the extra roads. Each leaves a road and flows into another one, or back into the same one, without a step or a corner:

| Key | Meaning |
|---|---|
| `name` | Letters and digits. The road in `line` is called `main` |
| `leave`, `join` | `(road, distance)`, along the direction of that road, or `(road, distance, -1)` against it. The road must stand earlier in the list |
| `points` | Rough `(x, z)` places on the map to pass through. Sharp corners get rounded, by `easing` (26) |
| `radius` | In place of `points`: one bend that touches both roads, such as a hairpin into a road that comes back alongside. It looks for the best spot within 70 m of `leave` and `join` |
| `width`, `surface`, `left`, `right`, `trees`, `camber`, `bumps` | As for the level. Without them: 7.5, `Dirt`, `verge`, `verge`, .5 |
| `heights` | `(distance, height)` between the two ends. The ends follow the roads they meet. Without it the road climbs evenly |

Where roads meet, the roadsides turn to `verge` by themselves, and a bare wedge fills the gap until both have a roadside again.

`layouts` lists the ways round, next to the whole road, which is always called `full`:

| Key | Meaning |
|---|---|
| `name`, `title` | `Level.Layout` takes the name |
| `via` | The roads in driving order, such as `["main", "cut"]`, with `-cut` to drive one against its direction. A lap comes back to the first. On a stage, begin and end with `main` |
| `start` | On a circuit, where on `main` the lap begins, 0 if left out. It gets a gate of its own if none is there |
| `gates` | `(road, distance)`: checkpoints for this layout only. It keeps those of the full circuit that it passes |

Red and white barriers close every road that a layout leaves out. `--check` floods each junction in each layout, and fails if the walls and barriers let a car out or stand in its way.

## Openings off the road

A road with nothing opening off it looks like a test track. `spurs` adds side roads that leave the racing road and are closed a little way in: a street, a car park, a ramp, a field gate. The car can turn into the mouth and meets a barrier. Past the barrier the road goes on for show. [docs/city/junctions.md](../../docs/city/junctions.md) has the measurements behind the defaults. `levels/lantern_bay.py` and `levels/cedar_pass.py` have some of each.

    spurs=[dict(kind="side_street", at=62, side="left", barrier="forcefield"), dict(kind="crossroads", at=228)]

| Kind | Where | Width, angle, length, barrier at | Barrier | Sides |
|---|---|---|---|---|
| `side_street` | city | 7 m, 90 degrees, 70 m, 12 m | `jersey` | kerb and pavement, buildings along it and across its end |
| `crossroads` | city | 8 m each side, 90, 70, 12 | `jersey` | the same on both sides of the road |
| `driveway` | city | 4 m, 90, 16, 5 | `boom` | kerb and pavement |
| `parking` | city | 6.5 m, 90, 30, 8 | `boom`, with a booth | kerb and pavement |
| `off_ramp`, `on_ramp` | city | 7.5 m, 12 or 168 degrees, 160 m, 60 m | `jersey` | parapets, a deck on piers, a gore with a crash cushion |
| `service_path` | country | 3.6 m, 75, 45, 5 | `tape` | verge |
| `farm_gate` | country | 4.2 m, 90, 24, 7 | `gate` | verge |
| `track_entrance` | country | 5 m, 70, 40, 7 | `bales` | verge |
| `spectator_lane` | country | 3 m, 90, 30, 4 | `tape` | verge |
| `highway` | alpine with a `region` | the road's own, set by the bend, 150, set by the bend | `banners` | guardrails and painted lines |

| Key | Meaning |
|---|---|
| `kind` | One of the above. City kinds only in a city, the others only in the country or the mountains |
| `at`, `side` | Metres along the road, and `left`, `right` or `both`. A crossroads is both unless set |
| `angle` | Degrees from the driving direction: 90 is square, less leaves forward, more comes in from behind |
| `width`, `length`, `bend` | Metres, and degrees it turns over its length, right positive |
| `block` | Metres in from the road's edge where the barrier stands. Left out, it stands just clear of the corners |
| `barrier` | `jersey` (red and white blocks with a no-entry sign), `boom` (a gate arm), `fence` (a site fence), `cones`, `tape`, `gate` (a wooden field gate), `bales`, `logs`, `banners` (printed boards on stone blocks, alpine levels only), or `forcefield` |
| `rise` | Metres it climbs (or falls, below 0) over its length. For ramps |
| `corner` | Radius of the kerb where it meets the road. A corner under 50 degrees gets a gore instead |
| `fence` | Country spurs only: `rail` (wooden posts and rails), `tape` or `none`. It lines both sides up to the barrier and runs on along the field's edge past each end, so that the barrier doesn't stand alone in the grass. `rail` behind a gate, bales or logs, `tape` otherwise |
| `surface`, `sides`, `lines` | What it is made of, `street`, `deck` or `verge` sides, and whether it gets a stop line and a centre line |
| `name` | Letters and digits. It names the spur in `level.json`, and later a road of its own |

`forcefield` is the arcade barrier: a wall of light that stops the racers and lets other traffic through. It is built as `field_N`, which Godot draws with a shader of its own, and `stopfield_N`, which Godot puts on `FieldLayer`. Everything else a spur has is an ordinary `stop_` wall.

Keep a spur's mouth away from the start, the finish, tunnels and other mouths, and street kinds on a street at ground level. `--check` fails if one breaks these rules, runs into another stretch of road, or if a car could get past a barrier. Each spur goes into `level.json` under `spurs`, with its line on the map, so that a later version can turn it into a real fork.

## More keys

Optional: `seed`, `heading`, `easing` (metres to ease into a corner), `camber`, `bumps`, `hills` and `rolling` (strength of the slopes and of the far hills), `margin`, `run_out` (road after the finish, 60) and `verge_surface` (what the roadside drives like, `Dirt`).

## What comes out

- `level.glb`: `road_*`, `side_*` and `overlay_*` per 128 m of road, and `*_spur_N` and `field_N` for each spur, `land_*` tiles for the hills, `town_*` and `roof_*` in a city, and hidden `drive_SURFACE_*` and `stop_*` meshes for the physics.
- `plants.glb` and the planting list in `level.json`: about 20 small models placed thousands of times.
- `level.json`: route, checkpoints, surfaces and co-driver calls, for the whole road and for each layout. Meshes that only some layouts show are called `only_NAME+NAME_*`.
- `sky.jpg` and `map.png`.

[Level.cs](../../godot/addons/level_kit/README.md) loads the folder. Nothing in this folder contains game data.

## Stores

`STORES` in `stores.py` lists every store: its name in both scripts with a face for each, trade, colours, hours, `shape` (`flat`, `box`, `tall`, `awning`), `layout` of the board and `extra` (`disc`, `stand`, `lantern`, `noren`). They follow one another along each side of the road, so a store comes back only after the other 47. Keep the list at 48, or change `ACROSS` and `DOWN` with it. All names are invented, and phone numbers start with 00, which no real Japanese number does.
