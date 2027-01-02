---
name: "rally-car-modeling"
description: "Model original low-poly rally cars for car-game the way Sega Rally 2 built its cars. Use when designing, modeling, painting, changing or checking a car, its livery, detail levels, drivers or Godot setup."
---

# Rally car modeling

Build original cars with the construction method measured from Sega Rally 2's eight cars. The output is a GLB with livery, glass, cabin, wheels on anchors and four detail levels.

## Setup

The tools are in `sector-c/car-game` on `main`, under `tools/carkit`, and the Godot script is in `godot/addons/car_visual`. This guide is also there, in `.claude/skills/rally-car-modeling/SKILL.md`. If that copy differs from yours, follow it. `tools/carkit/README.md` is the source of truth for exact spec keys, so read it when this guide and the code disagree.

    pip install bpy numpy pillow      # bpy is Blender as a Python module and needs a matching Python version
    cd tools/carkit
    python3 build.py cars/oso_motor_co_jammer_xt.py /tmp/out   # preview, about 20 s
    python3 build.py cars/maker_model.py /tmp/out --no-render   # checks only, about 6 s
    python3 build.py cars/maker_model.py /tmp/out --plain       # no livery, for traffic
    python3 build.py cars/maker_model.py /tmp/out --paint pearl # another paint finish than SPEC["paint"]
    python3 build.py cars/maker_model.py /tmp/out --trim stock  # the road car; --list shows the slots, options and trims

`measure.py srally2.zip` reprints the reference numbers from the user's own dump. In file names below, `NAME` is the car's `asset_stem`, such as `okombi_bubbli`.

## Godot with C#

The game uses Godot 4.8 with C#. Copy the GLB into the project, add a `CarVisual` node (`godot/addons/car_visual/CarVisual.cs`), set `Model` to the GLB, and feed it from the physics: `SteerAngle` (radians, positive right), `SetWheel(i, travel, spinRate)` with the order front left, front right, rear left, rear right, `HeadLampsOn` and `BrakeLampsOn`. It turns the model so the nose faces -Z, switches detail levels by distance and stops Godot from simplifying them. Copy `NAME_paint.tres` next to the GLB under the same name: CarVisual then shades the body with `car_paint.gdshader`, so the paint reacts to the angle of light and view. Without it the car falls back to the GLB's own material and Godot prints a warning.

Each trim is its own GLB (`NAME_stock.glb` and so on). Set `Trim` on the CarVisual to load one from beside `Model`, and `ShowPart(slot, false)` takes a part off while the game runs.

**Drivers are separate models, never part of a car.** Cars ship with empty seats, a steering wheel and two nodes, `seat_driver` and `seat_codriver`. `python3 crew.py OUT` writes `driver.glb` and `codriver.glb`, near-black figures that read by their outline. The game seats them while it runs with `SetOccupant(CarSeat.Driver, scene)`, and `ClearOccupant` or `TakeOccupant` empties the seat. Any other character works if it is posed sitting, faces +Z, has its origin at the hips and is at most 0.80 m from there to the top of the head and reaches at most 0.03 m below. The full rules are in `godot/addons/car_visual/README.md`.

## How the original cars are built

Follow these unless the user asks for another style.

1. **Real size, in metres.** 3.7 to 4.4 long, bodies about 1.77 wide, wheelbase 2.15 to 2.61, visible track 1.48 to 1.58, wheel radius 0.28 to 0.31.
2. **One continuous mirrored skin.** 87 to 98% of the body polygons are a single welded surface, and the vertices mirror left to right. Only wings, mirrors, lamps and similar parts are separate.
3. **Polygons go where the silhouette is.** The nose and tail are dense, doors are a few long strips. Half are quads. Median edge is 8 to 10 cm, with 2 cm at details and 30 cm on flat panels.
4. **Wheel arches are part of the mesh flow.** The arch edge is a row of body vertices on a circle about 1.2 to 1.5 times the wheel radius, flared outward, with a black well behind it.
5. **Windows are real holes.** Glass is a separate mesh. A grey cabin with empty seats, a steering wheel and a roll cage sits behind it. The underside is flat black.
6. **Paint carries the small detail.** Door gaps, grilles, vents, badges and soft shading are drawn, not modeled. Lamps and deep intakes get geometry.
7. **Five flat projections, no unwrapping.** Left and right by Z and Y, front and rear by X and Y, top by X and Z. About 120 texels per metre on the sides, 140 on the front and rear, 70 on top. The two flanks have separate sheets so lettering never mirrors.
8. **Wheels are about 116 quads**, 18 segments around, with the spokes painted on. One left and one right model serve both axles.
9. **Detail levels are remodeled, not decimated.** About 1,600 to 1,850, then 890 to 1,070, then 220 to 450, then 20 to 31 polygons.
10. **Shine is a second mesh** of 159 to 269 polygons, a few centimetres off the body, with the scenery sphere-mapped onto it. In Godot use the sky, a reflection probe and clear coat instead.
11. **Visual wheels and physics contacts are separate.** On the Celica the physics track is 0.20 m wider.

## What makes them look good

The originals beat smoother, cleaner models. Smoothness is not the goal. A first pass almost always comes out too soft and too plain, so build these in from the start:

1. **Crisp edges, chosen by hand.** 18 to 39% of body edges are hard, and about a quarter of those are too shallow for an automatic angle rule to find. Give the shoulder, waist and bonnet edge a `crease`. Leave broad panels between them nearly flat.
2. **Parts read as separate volumes.** Step the bumper out from the body with `bumper`, put a raised `arch_lip` around each wheel, add a splitter, and sink the grille and intake with `recess`. A car with separate round wings gets `fender` instead of `arch_lip`.
3. **Shaped lamps with something in them.** Use `m.patch` with a lens painted underneath, or a `lens`, `spot` or `tail` disc. Never a plain white circle.
4. **Busy paint.** One large graphic that crosses several panels, a big emblem on each flank, then 10 to 15 small sponsor stickers per side, driver names, a windscreen banner and a number plate. Vary their size and color.
5. **Dark surrounds.** Black window trim (automatic), black intakes, smoked glass and dark gaps make the paint look brighter.
6. **Drawn light.** The paint is lighter just above a crease and darker below it and around the arches. `finish` does this along every line with a `crease`. A `metallic` or `pearl` finish adds to it in the game, since each panel then changes with its angle to the sun.
7. **Full arches.** Wheels nearly fill the opening, with lettering on the tyre and visible bolts and rim edge.
8. **Nothing floats.** Every mirror, flap, exhaust, splitter and wing reaches into the body or into a part that does. People notice a gap of 3 cm at once.

Before calling a car done, compare its three-quarter view with these eight points and fix the weakest two.

## Paint finishes

Every car names its finish in `SPEC["paint"]`: `solid`, `metallic`, `pearl` or `matte`, or `standard` for the old plain clear coat, which is also the default. Pick it like the real paint of the car's era and class: solid gloss for the 60s and 70s, metallic for most 80s and 90s cars, pearl for a late, rounded car or a white one, matte for a work vehicle. A finish changes how the colors react to light, never the colors, so choose the livery first.

- **solid**: gloss under a clear coat.
- **metallic**: glows in its own color around the sun's highlight and darkens as a panel turns away. Strong on cars with flat planes.
- **pearl**: warmer head-on, cooler at the edges. Best on white and pale colors; on dark colors keep `tint` near 1 so it doesn't look faded.
- **matte**: no clear coat and no mirrored sky.

One number can be changed at a time: `{"type": "pearl", "edge": (.70, .80, 1)}`. `paintlut.py` lists the keys and `python3 paintlut.py OUT` draws every finish on three colors in `paint_swatches.png`, so look there before changing one.

Each pixel also gets a layer: the car's `paint`, sticker `vinyl`, `rubber` for black plastic and trim, and `metal`. The painter picks it: `fill` and colored shapes are paint, lettering, badges and anything drawn in `stickers(p)` are vinyl, near-black shapes, trim and grilles are rubber, lenses are metal. Pass `finish="metal"` for a chrome strip, or `finish="vinyl"` for a sticker panel drawn in `livery(p)`. The build prints how much of the livery is on each layer. If `paint` is under about half, something big was painted as the wrong finish.

The tables are generated from our own numbers in `paintlut.py`. Never copy, convert or resample a paint table, texture or shader from another game into the repository or a build, even when studying how that game did it. Use such studies for the structure only.

## Trims and parts

Every car can be built as a rally car, a road car and tuned cars from one file. Make that possible from the start:

1. **Every bolt-on goes in a slot.** Build each rally-only part inside `with m.part(slot, "rally"):` and each part the road car has too (mirrors, exhaust, a factory spoiler or bonnet scoop) inside `with m.part(slot, "stock"):`. Use the shared slot names: `wing`, `hood`, `front`, `skirts`, `rear`, `mirrors`, `exhaust`, `lamps`, `roof`, and a name of your own for anything else, such as `rack`. `m.mudflaps(SPEC)` is a part by itself. Lamps you want in both versions, the grille, bumpers and bodywork stay outside any part.
2. **A part holds on to the bare car.** Never rest one part on another part of a different slot. The build checks every option alone against the bare car and names any that floats.
3. **Measure the bare car.** Inside a part, `m.surface` and `m.under` see the car and the part being built, never other parts, so options don't move each other.
4. **Generic options come free.** `parts.py` fits lips, canards, skirts, a diffuser, four wings, six hood shapes, sport mirrors, two exhausts and a roll cage to any car by measuring it, and `paint.VINYLS` gives four vinyl graphics drawn from its feature lines. Check them on the new car with `--trim street`, `sport`, `track` and `attack` and look at each sheet: a wing that clips a roof, or a scoop over a sunken bonnet, means the car needs `SPEC["panels"]` or a trim that leaves that option out.
5. **Hood shape and finish are separate.** The `hood` slot gives the shape, `carbon` in a trim gives the finish, for panels (`hood`, `roof`, `boot`, which is the tailgate on a hatchback or van) and for any slot's parts. A vinyl is one choice for the whole car, bonnet included.
6. **Say what the road car keeps.** `SPEC["trims"] = {"stock": {"hood": "stock"}}` and the like, key by key. Plain paint, `road` rims and 2.5 cm more ride height are the stock defaults.
7. **Build `rally` and `stock` before you finish**, and read both sheets. The road car must look complete without its parts: no holes where a part used to cover one, and enough detail left.

## Workflow

1. **Brief.** Settle the class (hatch, saloon, wedge, truck), era, drivetrain layout and mood. If the user gave none, choose and say so. If they gave reference pictures, read side proportions in wheel diameters: wheelbase, overhangs, belt height, roof height, screen angles. Then name the two or three shapes that make the car recognisable, such as three arcs or a wedge nose, and get those right before anything else.
2. **Copy the nearest spec.** `cars/oso_motor_co_jammer_xt.py` for an upright front-engined car, `cars/laconica_latudis.py` for a low car with a rear deck, `cars/okombi_bubbli.py` for a round one with separate wings.
3. **Block in** `length`, `width`, `height`, `axles`, wheels and the belt line. Look only at the side view until the stance is right.
4. **Shape** the feature lines, then nose and tail, then the cabin.
5. **Check and look.** Run the build, open `NAME_sheet.png`, and compare every view with the brief. The checks catch holes, floating parts, budgets and too few crisp edges, not ugliness. Expect three to six rounds.
6. **Paint** the livery, then add `extras` and `stickers`, with every bolt-on in a part. Choose the car's fonts before the stickers, because wide faces change what fits.
7. **Finish.** Set `SPEC["paint"]`, then look at levels 1 to 3 on the sheet, run once with `--final`, once with `--plain` and once with `--trim stock`. Load the GLB in Godot and look at it from the front and the chase camera: Godot hides the backs of faces, so it shows gaps that the sheet does not. Give the user the sheet, the GLB and `NAME_paint.tres`.

## Spec reference

Author space is X right, Y up, Z forward, ground at 0, Z = 0 halfway between the axles. Only the right half is written.

| Key | Meaning |
|---|---|
| `name`, `maker`, `display_name`, `model_key`, `asset_stem` | Who the car is. See Names and files |
| `lines` | Feature lines from `sill` to `belt`, each with `(z, x, y)` points. Must include `sill`, `shoulder` and `belt`. `split` adds rows above a line, `round` curves them, `until` drops the line from that level on, `crease` keeps it crisp (True or a Z range) |
| `crown` | `(z, height)`: how far the bonnet and deck rise at the centre. Negative dips them between the arches |
| `stations` | Extra cross-sections as `(z, level)`: the level from which one is dropped, 0 to keep it always |
| `arch_radius`, `flare`, `flare_width` | Wheel opening and how far the body swells around it |
| `arch_lip` | `width` and `out` of the raised band around the opening. It needs that much height below the shoulder |
| `fender` | A separate round wing over each wheel. `x`: outer face. `inner`: where it ends inside the body. `up`: height above the wheel centre. `nose`, `tail`: `(reach towards the end of the car, reach towards the door)`. Keep the doors about 9 cm narrower than `x`, set `flare` to 0 and leave `arch_lip` out |
| `bumper` | `line` it reaches up to and how far it stands `out`, in front of and behind the wheels |
| `nose`, `rump` | `rake`: `(height 0 to 1, Z offset)`, positive pushes outward. `bulge`: centre ahead of the corners. `corner`, `tuck`: rounding seen from above. `recess`: `(y0, y1, half width, depth)`, with whatever is painted there showing at the bottom |
| `cabin.pillars` | `(z at belt, z at roof)` for each pillar. First and last set the screen angles |
| `cabin.windows` | `(z0, z1)` ranges along the belt that are glass. The gaps between them are the pillars |
| `cabin.roof` | `(z, half width, height, crown)` along the roof edge |
| `cabin.banner` | Height, 0 to 1, where the painted strip on the windscreen begins |
| `cabin.screen_arc` | `(windscreen, tail window)`: how far each curves outward in metres, .05 to .07 for a dome |
| `cabin.seats` | Optional. `drive`: "left" or "right". `x`, `z`, `drop` move the hip points. They are set from the roof down by default |
| `fonts` | Font file per role, such as `text`, `number`, `sponsor`. See Lettering in `tools/carkit/README.md` |
| `paint` | `solid`, `metallic`, `pearl`, `matte` or `standard`, or a dict with `type` and the numbers to change. See Paint finishes in `tools/carkit/README.md` |
| `trims` | Changes to the preset trims, or new ones: slot names with an option or `"none"`, and `base`, `paint`, `carbon`, `rims`, `vinyl`, `vinyl_color`, `ride`. See Trims and parts in `tools/carkit/README.md` |
| `panels` | Optional outlines of the `hood`, `roof` and `boot` on the top sheet as `(z, x)` points, for carbon |

`extras(m, lv)` adds parts per level with `m.box`, `m.disc`, `m.tube`. `m.surface("front", x, y, out)` returns a point on the finished skin, so use it for lamps on curved panels instead of guessing Z. `m.under(x, z)` returns the lowest point of the body there. Go a centimetre past either point, so the part ends inside the skin. Always hang the flaps with `m.mudflaps(SPEC)`, which finds the floor and flank by itself. Never place them by hand. Give a mirror a stem that ends inside the door. `m.patch(part, side, four corners, out)` lays a shaped lamp or badge on the skin and keeps that side's paint projection. Put lights in the parts `lamps_head` and `lamps_brake`. Everything in `lamps_brake` glows under braking, so keep indicators in `body`. Colors are swatch names such as `black`, `metal`, `accent`. Drop small parts from level 1 and keep the wing and its stems at level 2, or it floats.

`livery(p)` paints in metres: `(z, y)` on `side`, `left`, `right`; `(x, y)` on `front`, `rear`; `(z, x)` on `top`. Use `fill`, `poly`, `line`, `disc`, `grille`, `lens`, `badge`, `text`, `wheel`. All but `grille`, `lens` and `wheel` take `finish=`. An optional `stickers(p)` runs after the window trim, so put all lettering there. On `top`, use angle 90 for words read from the front and -90 from behind. Draw door, bonnet and bumper gaps early. Bands that wrap a corner must reach the same height on both sheets. Main lettering needs at least 5 cm of height to be readable. Wide fonts take more room, so shrink a sticker or change its case rather than letting it run into an arch.

## When something looks wrong

| Symptom | Fix |
|---|---|
| "Arch top reaches the shoulder" | Raise the shoulder there or shrink `arch_radius` |
| Outside rays hit the back of a face | 0.4% or more fails. The message gives the spot, usually a crossed line or a part poking through |
| "Parts float free of the car" | The message gives the spot of each loose part. Run it into the skin, or add a stem or bracket that does |
| Lamp half buried | Raise `out` in `m.surface`, or face it forward on a fixed Z. Beside a nose that bulges, also make the nose narrower there |
| Dark slits at the corners of the bonnet, in Godot only | The skin folds over itself. Lower `tuck` or `bulge` on the `nose` |
| Dark flecks along the bonnet lip | The nose reaches past the livery sheet. Keep `bulge` plus `rake` under 0.10 m |
| Boxy nose | More `corner` and `bulge`, and a more negative `rake` at height 1 |
| Looks soft or like a toy | Add creases, the bumper step and arch lips, then more stickers. Adding polygons does not help |
| Lettering cut off | It runs into an arch or a panel edge. Move or shrink it |
| "seated figures clear the cabin" fails | Raise `drop`, or move `z` in `cabin.seats` back from the windscreen |
| "Seats are ... mm above the floor" fails | The car is too low for a seated figure. Raise the roof, lower the `sill`, or reduce `drop` in `cabin.seats` while the cabin check still passes |
| Driver hard to see in the game | Keep the figure darker than the `cabin` color and the glass near 50% opacity, and move `z` clear of the door pillar |
| Slab sides | Move the middle line out 2 to 4 cm and pull the sill in |
| Wrong proportions | Wheels too small, cabin too tall or glass too deep. Compare with rule 1 |
| Paint stretched | The panel faces away from its sheet. Keep lettering off steep curves |
| `verify-identities.py` stops with an error | The names, file name or keys of a car differ from `vehicle-identities.json`, or a car file is missing from it. The cars printed before the error are fine |
| The build stops with a font error | A file named in `fonts` is missing or won't load. The message gives the path. Add the font with its licence, or correct the path |
| "built-in font on ..." fails | That lettering names no font. Add a `text` role to `fonts`, or give the call a role |
| Paint looks faded or grey in a metallic or pearl | The glow around the highlight is too white for a dark color. Raise `tint` towards 1, or lower `flake` |
| Flanks too dark in metallic | Lower `flop` |
| Chrome or a sticker panel shades like body paint | Pass `finish="metal"` or `finish="vinyl"` to the call that draws it |
| "part options float when fitted alone" | That option rests on another slot's part, or hangs in the air without its rally neighbours. Run it into the skin |
| The stock build fails the outside ray check | A part used to hide a fold or a hole in the skin. The message gives the spot: fix the skin there |
| A generic wing or scoop clips the car | Give `SPEC["panels"]` a hood of its own, or leave that option out of the car's trims |
| Body plain and satin in Godot, with a warning about a missing table | Copy `NAME_paint.tres` next to the GLB with the same name, or set `PaintTable` on the CarVisual |

To model by hand in Blender instead, import the GLB as a base, keep the node names, symmetry and budgets, and keep each panel on its flat projection.

## Makers

Every car belongs to an invented maker that stands in for a real one. `tools/carkit/makers.md` has the font files, the reason for each font, and who builds what.

| Maker | Stands in for | Wordmark font |
|---|---|---|
| Motogi | Toyota | Archivo Expanded SemiBold |
| Laconica | Lancia | Michroma |
| Seikaru | Subaru | Saira Expanded Bold |
| Oso Motor Co. | Ford | Damion |
| Sankei | Mitsubishi | Rubik Bold |
| Raymac | Peugeot | Oxanium Bold |
| Fuslio | Lamborghini | Goldman Bold |
| Hontou | Honda | Hepta Slab ExtraBold |
| Ichini | Nissan | Encode Sans Expanded ExtraBold |
| Confidential | Chevrolet | Days One |
| Moorlin-Boyd | Mercedes-Benz | Taviraj Bold |
| Okombi | Volkswagen | Jost Bold |

- Name the wordmark file as the `maker` role in `SPEC["fonts"]`, and use it for the maker's name and badges on the car.
- Put the maker's emblem on the nose and the tail with `p.emblem("front", (x, y), height)` and `p.emblem("rear", ...)` in `stickers(p)`, 7 to 14 cm high, in a grille or between the tail lamps. It comes from `Branding/` through `tools/carkit/emblems.py`, stays on plain and stock cars, and the build fails without both.
- None of the names has had a trademark check. All need one before release, Sankei especially, since it is also a Japanese newspaper group.

## Names and files

The user approves every maker and model name. The approved list is `tools/carkit/vehicle-identities.json`. Use its names exactly, on the livery too. Never go back to an old name from `previousName`, and never invent a final name yourself: suggest a few and let the user choose.

| Key in the car file | Meaning | Example |
|---|---|---|
| `maker`, `name` | Maker and model | `Okombi`, `Bubbli` |
| `display_name` | The two together, with a space between | `Okombi Bubbli` |
| `asset_stem` | The same in lower case with underscores, without full stops. Names the car file, the GLB and everything built with it | `okombi_bubbli` |
| `model_key` | A short id that never changes, even when the car is renamed | `bubbi` |

Older keys come from earlier names, so don't "correct" them. To add a car:

1. Save it as `cars/ASSET_STEM.py` with the five keys above.
2. Add it to `vehicle-identities.json` under its `model_key`, with the same fields as the other cars. A new car has no earlier name, so set `previousName` to the display name, `legacySourceFile` to `cars/MODEL_KEY.py` and `legacyAssetStem` to the key. No file may exist at that old path, so the key and the stem must differ.
3. Add it, and any new maker, to `makers.md`.
4. Run `python3 tools/carkit/verify-identities.py` from the repository root. It must list every car without an error. It compares the car files with the list, and with the handling rosters if they are there. It also fails on a file in `cars/` that is not in the list, so keep experiments elsewhere.

To rename a car, change those same places and the lettering in its `livery` and `stickers`, keep the `model_key`, and move the old name and paths to the `previousName` and `legacy` fields.

## Later: wheel swaps

Each car has four wheel anchors: `wheel_fl`, `wheel_fr`, `wheel_rl` and `wheel_rr`. Keep those names and each car's wheel radius fixed, so that wheels can be swapped later. For now, wheels are painted from the car's own sheet, and a trim picks a rim design (`road`, `steel`, `split`, `mesh`, `dish`, `fan`) for that picture.

## Rules

- Cars must be original. Never copy ROM meshes or textures into the repository or a build, and don't trace them. Use the measurements only.
- Invent sponsors and logos, and use only approved maker and model names. Don't use real brands unless the user says they have the rights.
- Paint tables come only from `paintlut.py` and our own numbers. Never ship another game's paint tables or shaders.
- Another game's car files may show which parts swap and how many choices each has. Use that list only. Model, paint and name every part ourselves, and never copy, convert or ship such files.
- Letter cars only in open-source fonts (SIL OFL or Apache 2.0) chosen for that car, two or three per car, each with its licence file. Avoid default faces such as Inter, Roboto, Arial and Montserrat.
- Report what the checks printed, including failures.
- If you can't run the build, write the spec and tell the user which command to run, then read the sheet and the checks they send back. Never say a car passes before you have seen its output.
