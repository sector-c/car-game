# carkit

Builds original low-poly rally cars the way Sega Rally 2 built its own: one mirrored body skin around real holes for the glass, five flat livery projections, separate wheels on anchors and four detail levels. One Python file per car goes in, a GLB comes out.

    pip install bpy numpy pillow
    python3 build.py cars/kestrel.py out/           # about 20 seconds, --no-render takes 3
    python3 build.py cars/kestrel.py out/ --final   # cleaner preview, about a minute

| File | Purpose |
|---|---|
| `cars/kestrel.py`, `cars/vantir.py` | Two finished cars to copy from: a front-engined hatch and a mid-engined wedge |
| `carkit.py` | Geometry: feature lines to skin, cabin, wheels, detail levels, atlas layout |
| `paint.py` | Livery painter that works in metres |
| `build.py` | Checks, GLB export and the preview sheet |
| `measure.py` | Prints the measurements of the eight original cars from your own `srally2.zip` |

## What keeps a car from looking soft

`crease` on a feature line, `bumper` and `arch_lip` in the spec give crisp edges. `Mesh.patch` lays shaped lamps on the skin. `Painter.lens`, `badge`, `grille` and the automatic window trim carry the small detail. An optional `stickers(p)` in the car file paints after the trim.

## What the GLB holds

Metres, Y up, front toward +Z, ground at 0, origin halfway between the axles.

- `body_lod0` to `body_lod3`, `glass_lod*`, `interior_lod*`. Show one level at a time.
- `lamps_head_lod*` and `lamps_brake_lod*` with their own materials, so the game can light them. Everything in `lamps_brake` glows under braking, so indicators belong in `body`.
- `wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr`. Move the anchor for suspension, turn it about Y to steer, and turn its children about X to spin.

The JSON next to it repeats the anchors in the modeling axes, where X points to the car's right (in the GLB, +X is its left). It also gives a wider `physics_track`, because the original game keeps visual wheels and physical contact points apart. `lod_screen_size` holds the original's switching thresholds. They compare against its own size metric, so treat them as ratios.

For Godot with C#, use [CarVisual](../../godot/addons/car_visual/README.md). It turns the car to face -Z and drives all of the above.

Nothing in this folder contains game data.
