# carkit

Builds original low-poly rally cars the way Sega Rally 2 built its own: one mirrored body skin around real holes for the glass, five flat livery projections, separate wheels on anchors and four detail levels. One Python file per car goes in, a GLB comes out.

    pip install bpy numpy pillow
    python3 build.py cars/oso_motor_co_jammer_xt.py out/           # about 20 seconds, --no-render takes 3
    python3 build.py cars/oso_motor_co_jammer_xt.py out/ --final   # cleaner preview, about a minute
    python3 build.py cars/oso_motor_co_jammer_xt.py out/ --plain '#2f5d8a'   # the same car with no livery, for traffic
    python3 build.py cars/oso_motor_co_jammer_xt.py out/ --paint metallic    # another paint finish than the car's own

| File | Purpose |
|---|---|
| `cars/oso_motor_co_jammer_xt.py`, `cars/laconica_latudis.py` | Two finished cars to copy from: a front-engined hatch and a mid-engined wedge |
| `cars/fuslio_arratio.py`, `cars/motogi_tabi.py`, `cars/hontou_vxt.py`, `cars/ichini_sorako_r33.py` | Four more: a flat supercar, a service van, a mid-engined coupe and a boxy 80s coupe. [makers.md](makers.md) says who builds them |
| `cars/confidential_bullit.py`, `cars/moorlin-boyd_170f_evo_3.py` | A late 60s pony car and a square 80s saloon |
| `cars/okombi_bubbli.py` | A domed two-door with big separate fenders and one round lamp on each |
| `cars/confidential_coyote.py` | A long-nosed 60s sports coupe with side pipes |
| `cars/motogi_shellac.py` | A small early 70s hardtop coupe with four lamps and bolt-on arches |
| `carkit.py` | Geometry: feature lines to skin, cabin, wheels, detail levels, atlas layout |
| `crew.py` | The driver and co-driver, built as separate models |
| `paint.py` | Livery painter that works in metres |
| `paintlut.py` | Paint finishes that change with the angle of light and view, and the tables the game reads |
| `build.py` | Checks, GLB export and the preview sheet |
| `avatar.py`, `avatars/` | Turns a customizable toybox character into a driver, with three example recipes |
| `fonts/` | Open-source faces for livery lettering, each with its licence |
| `measure.py` | Prints the measurements of the eight original cars from your own `srally2.zip` |

## What keeps a car from looking soft

`crease` on a feature line, `bumper` and `arch_lip` in the spec give crisp edges. `Mesh.patch` lays shaped lamps on the skin. `Painter.lens`, `badge`, `grille` and the automatic window trim carry the small detail. An optional `stickers(p)` in the car file paints after the trim.

`fender` in the spec puts a separate round wing over each wheel, as on a 1940s shape: `x` is its outer face, `inner` where it ends inside the body, `up` its height above the wheel centre, and `nose` and `tail` how far it reaches towards the end of the car and towards the door. `screen_arc` in the `cabin` curves the windscreen and the tail window outward, so the cabin reads as a dome. `cars/okombi_bubbli.py` uses both.

## Nothing floats

Every added part has to reach into the body or into another part that does. `build.py` fails a car with a part that hangs in the air and prints where it is. `m.mudflaps(SPEC)` in `extras` hangs the four flaps behind the wheels: it finds the floor and the flank above each flap and runs the flap up into them, so they fit any car without measuring. For other parts, take the height or depth from `m.surface(...)` or `m.under(x, z)` and go a centimetre past it, and give a mirror a stem that ends inside the door.

## Plain paint for traffic cars

`--plain` builds any car with no livery: one body color, no stickers, no lettering, and blank tyre walls. What makes it read as a real car stays: panel gaps, vents, grilles, lamps and lenses, the window trim and the near-black surrounds and bumpers. Give a color as `#rrggbb` or `r,g,b`, or leave it out to use the color of the car's first `fill()`. The wing and other `accent` parts take the body color too. The files end in `_plain`, so a plain build and the full livery can share one output folder.

    python3 build.py cars/laconica_latudis.py out/ --plain            # the Vantir in its cream base
    python3 build.py cars/laconica_latudis.py out/ --plain 160,30,28  # a red one

The car file needs no changes. In plain mode `fill()` paints the body color, `text()` and `badge()` draw nothing, and a `poly()` in any color brighter than near-black (no channel above 50) is left off, since that is how stripes and sticker panels are drawn. A colored `disc()` keeps its shape in the body color. When a colored shape belongs to the car rather than the livery, such as an indicator painted with `poly()`, pass `detail=True` so the plain car keeps it. `lens()`, `grille()` and the window trim always stay.

## Paint finishes

`SPEC["paint"]` says what the paint is made of: `"solid"`, `"metallic"`, `"pearl"`, `"matte"`, or `"standard"` for the plain clear coat of earlier builds, which is also what a car without the key gets. `--paint TYPE` builds any car with another finish. The finish changes how the colors react to light, never the colors themselves, so the livery PNG keeps the same colors whatever the finish.

- **solid**: gloss paint under a clear coat. Close to `standard`, with slightly darker edges.
- **metallic**: flakes under the coat. The paint glows in its own color around the sun's highlight and darkens as a panel turns away from you, which shows off the planes of a body.
- **pearl**: warmer head-on and cooler towards the edges, with a soft glow around the highlight. Best on white and pale colors.
- **matte**: no clear coat, a faint white sheen and no mirrored sky.

The numbers behind a finish can be changed one by one: `SPEC["paint"] = {"type": "pearl", "face": (1, .94, .86), "edge": (.70, .80, 1)}`. `paintlut.py` lists them: `coat`, `coat_rough`, `flake`, `spread`, `f0`, `tint`, `flop`, `face`, `edge`, `metal` and `rough`. `python3 paintlut.py out/` writes the four tables and `paint_swatches.png`, every finish on a blue, a red and a white ball.

Each pixel of a car reads one of four layers of its table, and the painter decides which while it paints. `fill()` and colored shapes are `paint`. Lettering and badges, and colored shapes drawn in `stickers(p)`, are sticker `vinyl`. Near-black shapes, window trim and grilles are `rubber`. Lenses are `metal`. `fill`, `poly`, `line`, `disc`, `text` and `badge` take `finish=` to choose another, such as `finish="metal"` for a chrome strip or `finish="vinyl"` for a sticker panel drawn in `livery(p)`. The layers go in the livery's alpha channel (255 paint, 191 vinyl, 127 rubber, 63 metal), so they travel inside the GLB. The material stays opaque.

Any finish but `standard` also writes `NAME_paint.tres` for Godot and `NAME_paint.png`, the same table to look at. Copy the `.tres` next to the GLB. [CarVisual](../../godot/addons/car_visual/README.md#paint) finds it there and puts `car_paint.gdshader` on the body. The GLB also carries an empty node named after the finish, such as `paint_metallic`, so the game knows what it has. The preview sheet shades the body the same way. It can't tell the table part where a shadow falls, so the sheet shows a little of it under the wing; Godot shadows it properly.

### How the table works

The idea comes from how some console racing games of the 2000s shaded car paint: read the paint's response from small tables instead of working it out per pixel. The tables here are our own, worked out from the numbers in `paintlut.py`. No table, texture or shader from another game is in this folder or was used to make one.

- **Reflection**: four layers of 64 by 64. Across, sin of the angle between the surface normal N and the half vector H, the direction halfway between the light and the eye. Down, H·L. The value is how much the paint under the coat sends back, and can be above 1, so it is stored as RGB×A and read as RGB/A.
- **Scattering**: one row of 64 per layer, indexed by N·V, the angle to the eye. It multiplies the livery color: this is where a metallic paint darkens and a pearl changes hue.
- **Numbers per layer**: the clear coat's weight and roughness, how much of the reflection takes the livery's own color, and how much the surroundings are mirrored.

The layer index is `4 × (1 − alpha)`, and the layer's centre in the four-layer stack is `layer × 0.25 + 0.125`. Where two finishes meet, the shader blends both layers. The clear coat's own highlight and the mirrored sky come from the ordinary coat model on top.

## Seats and drivers

Cars ship with empty seats, a steering wheel, and two nodes, `seat_driver` and `seat_codriver`, at the hip points. People are separate models that the game adds while it runs. [CarVisual](../../godot/addons/car_visual/README.md#drivers) does it in one call, and that page has the rules a custom character must meet.

    python3 crew.py out/        # driver.glb and codriver.glb, in three levels of detail

Both are near black, so they read by their outline: helmet with a peak, shoulders, arms, and pace notes for the co-driver. Glass at 50% opacity, a grey `cabin` color and seats that stop at the shoulders keep that outline visible.

Seats are set from the roof down, so the same figures fit every car. `SPEC["cabin"]["seats"]` can change them: `drive` is `"left"` (default) or `"right"`, `x` the distance from the centre line, `z` the hip point along the car and `drop` the gap under the roof. `build.py` fails if a seated figure comes within 1 cm of the body or glass above or beside it, or if the floor is too close under the hips.

## Toybox characters as drivers

`avatar.py` builds a driver from the customizable characters in [toybox-assets](https://github.com/sector-c/toybox-assets), under `_Modular`. It needs a checkout of that repository, numpy and pillow, but not Blender.

    python3 avatar.py avatars/ren.json ../../../toybox-assets out/

- `ren.glb` is the whole character with its skeleton and its Idle and Walk clips, for menus and results.
- `ren_driver.glb` is the same character seated with both hands on the wheel: one mesh, one material, about 490 to 840 triangles depending on the hair. Seat it with `CarVisual.SetOccupant`.

A recipe is a small JSON file. `body` is any adult folder in `Character-Bases`. `shape` and `face` are passed to the toybox's own head builder. `hair` takes a `style` from its hair catalog, a `color`, and optionally `sideburns`, `facial` and `flip`. `skin` is a color. `suit` has the colors `main`, `side`, `accent`, `gloves` and `boots`, and a `name` for the back. The suit is painted on, since the toybox bodies come undressed.

Every seated figure is scaled so that its hair ends 0.795 m above the hips, so a tall character is no taller in the car. Its underside is flattened 3 cm below the hips, so it stays above the floor of the lowest car. Arms that fall short of the wheel are lengthened. The lower legs are left out, because they can't be seen and would poke through the nose of a van. The pose is fixed, so the arms do not follow the steering, and there is no co-driver pose yet.

## Lettering

Every word on a livery is set in a font file that the car names. The default faces people and agents reach for (Inter, Roboto, Open Sans, Montserrat, Poppins, Arial, Helvetica) make a car look generated, so pick faces for the car instead.

- Use open-source fonts whose licence allows use in a game: SIL Open Font License or Apache 2.0. The [google/fonts](https://github.com/google/fonts) repository has both, each family with its licence file.
- Fit the faces to the car's era and its invented sponsors: a condensed grotesque for race numbers, a wide or extended face for the main sponsor, a stencil, script or slab for a period brand.
- Use two or three faces per car, and vary them between sponsors so the stickers don't all read as one hand.
- Keep each font file with its licence text in `fonts/<family>/`, and name the files by role in `SPEC["fonts"]`, for example `{"text": "squadaone/SquadaOne-Regular.ttf", "sponsor": "syncopate/Syncopate-Bold.ttf"}`. `text` is the role used when a call names none.
- `Painter.text`, `badge` and `wheel` take `font=` as a role or a path. `text` also takes `bold=` to thicken a light face and `width=` to shrink a wide face onto a narrow panel. `badge` takes `fill=`, the share of the sticker's height a capital takes; a script wants about .85.
- A named file that is missing or won't load stops the build with its path. Lettering drawn with no font falls back to Pillow's built-in face, and `build.py` reports it as a failed check. The built-in face is only for the labels on the preview sheet.

`fonts/README.md` lists the faces in the folder, where they came from and which car uses them.

## What the GLB holds

Metres, Y up, front toward +Z, ground at 0, origin halfway between the axles.

- `body_lod0` to `body_lod3`, `glass_lod*`, `interior_lod*`. Show one level at a time.
- `seat_driver` and `seat_codriver`, empty nodes at the hip points.
- `lamps_head_lod*` and `lamps_brake_lod*` with their own materials, so the game can light them. Everything in `lamps_brake` glows under braking, so indicators belong in `body`.
- `wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr`. Move the anchor for suspension, turn it about Y to steer, and turn its children about X to spin.

The JSON next to it repeats the anchors in the modeling axes, where X points to the car's right (in the GLB, +X is its left). It also gives a wider `physics_track`, because the original game keeps visual wheels and physical contact points apart. `lod_screen_size` holds the original's switching thresholds. They compare against its own size metric, so treat them as ratios.

For Godot with C#, use [CarVisual](../../godot/addons/car_visual/README.md). It turns the car to face -Z and drives all of the above.

Nothing in this folder contains game data. The paint tables are generated from our own numbers.

## Model identifiers and display names

The owner-approved manufacturer/model catalog is [vehicle-identities.json](vehicle-identities.json). The catalog records the canonical source filename and generated asset stem alongside the previous source/asset names and stable model keys. Sources and newly generated assets use full manufacturer/model filenames. Old build commands are resolved through the legacy source alias; existing model keys and wheel links stay unchanged. Run `python tools/carkit/verify-identities.py` from the repository root to check all model identities and any installed handling rosters.
