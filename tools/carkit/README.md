# carkit

Builds original low-poly rally cars the way Sega Rally 2 built its own: one mirrored body skin around real holes for the glass, five flat livery projections, separate wheels on anchors and four detail levels. One Python file per car goes in, a GLB comes out.

    pip install bpy numpy pillow
    python3 build.py cars/kestrel.py out/           # about 20 seconds, --no-render takes 3
    python3 build.py cars/kestrel.py out/ --final   # cleaner preview, about a minute

| File | Purpose |
|---|---|
| `cars/kestrel.py`, `cars/vantir.py` | Two finished cars to copy from: a front-engined hatch and a mid-engined wedge |
| `carkit.py` | Geometry: feature lines to skin, cabin, wheels, detail levels, atlas layout |
| `crew.py` | The driver and co-driver behind the glass |
| `paint.py` | Livery painter that works in metres |
| `build.py` | Checks, GLB export and the preview sheet |
| `fonts/` | Open-source faces for livery lettering, each with its licence |
| `measure.py` | Prints the measurements of the eight original cars from your own `srally2.zip` |

## What keeps a car from looking soft

`crease` on a feature line, `bumper` and `arch_lip` in the spec give crisp edges. `Mesh.patch` lays shaped lamps on the skin. `Painter.lens`, `badge`, `grille` and the automatic window trim carry the small detail. An optional `stickers(p)` in the car file paints after the trim.

## Lettering

Every word on a livery is set in a font file that the car names. The default faces people and agents reach for (Inter, Roboto, Open Sans, Montserrat, Poppins, Arial, Helvetica) make a car look generated, so pick faces for the car instead.

- Use open-source fonts whose licence allows use in a game: SIL Open Font License or Apache 2.0. The [google/fonts](https://github.com/google/fonts) repository has both, each family with its licence file.
- Fit the faces to the car's era and its invented sponsors: a condensed grotesque for race numbers, a wide or extended face for the main sponsor, a stencil, script or slab for a period brand.
- Use two or three faces per car, and vary them between sponsors so the stickers don't all read as one hand.
- Keep each font file with its licence text in `fonts/<family>/`, and name the files by role in `SPEC["fonts"]`, for example `{"text": "squadaone/SquadaOne-Regular.ttf", "sponsor": "syncopate/Syncopate-Bold.ttf"}`. `text` is the role used when a call names none.
- `Painter.text`, `badge` and `wheel` take `font=` as a role or a path. `text` also takes `bold=` to thicken a light face and `width=` to shrink a wide face onto a narrow panel. `badge` takes `fill=`, the share of the sticker's height a capital takes; a script wants about .85.
- A named file that is missing or won't load stops the build with its path. Lettering drawn with no font falls back to Pillow's built-in face, and `build.py` reports it as a failed check. The built-in face is only for the labels on the preview sheet.

`fonts/README.md` lists the faces in the folder, where they came from and which car uses them.

## The crew

Every car gets a driver and a co-driver, near black so they read by their outline: helmet with a peak, shoulders, arms on a steering wheel, pace notes. They are placed from the cabin, so a new car needs no setup. `SPEC["cabin"]["crew"]` can change them:

| Key | Meaning |
|---|---|
| `drive` | `"left"` (default) or `"right"` |
| `seats` | `"both"` (default) or `"driver"` |
| `x`, `head_z`, `drop`, `recline` | Distance from the centre line, middle of the helmet, gap to the roof, how far the hips sit ahead of the shoulders |

`"crew": False` leaves the seats empty. Three things make the outline visible: glass at 50% opacity, a grey `cabin` color behind the figures, and seats that stop at the shoulders. Keep the `suit` and `helmet` colors darker than `cabin`. `build.py` fails if any part of the crew comes within 1 cm of the body or glass above or beside it.

## What the GLB holds

Metres, Y up, front toward +Z, ground at 0, origin halfway between the axles.

- `body_lod0` to `body_lod3`, `glass_lod*`, `interior_lod*`. Show one level at a time.
- `crew_lod0` to `crew_lod2`, a separate mesh and material, so the game can hide or recolor the crew.
- `lamps_head_lod*` and `lamps_brake_lod*` with their own materials, so the game can light them. Everything in `lamps_brake` glows under braking, so indicators belong in `body`.
- `wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr`. Move the anchor for suspension, turn it about Y to steer, and turn its children about X to spin.

The JSON next to it repeats the anchors in the modeling axes, where X points to the car's right (in the GLB, +X is its left). It also gives a wider `physics_track`, because the original game keeps visual wheels and physical contact points apart. `lod_screen_size` holds the original's switching thresholds. They compare against its own size metric, so treat them as ratios.

For Godot with C#, use [CarVisual](../../godot/addons/car_visual/README.md). It turns the car to face -Z and drives all of the above.

Nothing in this folder contains game data.
