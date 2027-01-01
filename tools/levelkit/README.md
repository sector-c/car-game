# levelkit

Builds original levels the way the Hakone course we studied was built: one road, roadsides and hills that follow it, layers of plants, and sunlight baked into the models. One Python file per level goes in, a folder that Godot can drive comes out. [What we measured](../../docs/hakone/construction.md) explains the choices.

    pip install numpy pillow
    python3 build.py levels/cedar_pass.py /tmp/out --check            # map and checks, about 3 seconds
    python3 build.py levels/cedar_pass.py ../../godot/levels          # the whole level, about 15 seconds
    python3 build.py levels/cedar_pass.py ../../godot/levels --night  # the same level after dark, as cedar_pass_night

Then, in `godot/`: build the C# project, let Godot import, and open `demo/level_demo.tscn`. `godot/levels/` is not committed, because the spec rebuilds it exactly.

| File | Purpose |
|---|---|
| `levels/cedar_pass.py`, `levels/frost_hollow.py` | Two finished levels to copy from: a wooded mountain pass with a gravel crest, and a snow stage |
| `route.py` | Corners and heights to a centre line, plus the co-driver calls |
| `levelkit.py` | Roadside cross-sections, hills, planting, baked shade, plant models |
| `textures.py` | Every texture, painted by code |
| `build.py` | Checks, map, meshes, driving surface and export |
| `glb.py` | A small GLB writer |
| `measure.py` | Prints the Hakone numbers from your own copy of the files |

## The level file

Distances are metres along the road. A list such as `[(0, "rail"), (330, "bank")]` means "from here on".

| Key | Meaning |
|---|---|
| `line` | The road, in order: `("straight", metres)`, `("left", radius, degrees)`, `("right", radius, degrees)` |
| `heights` | `(distance, height)` points. They are smoothed over `crest` metres, 50 by default |
| `width` | Road width, 6 to 14 |
| `surface` | `Tarmac`, `Gravel`, `Dirt`, `Snow`, `Wet`, `Water` or `Tunnel`, or the same with a 2. These are the names `slide_car` reads. Each changes over a 10 m blend |
| `left`, `right` | `verge` (flat grass), `bank` (grass rising), `rock` (cut cliff), `wall` (stone), `rail` (guardrail over a drop) |
| `trees` | 0 to 1, or `dict(left=..., right=...)` with lists |
| `mix` | Share of each tree: `conifer`, and any other name for a broadleaf tree with its own leaf colours |
| `plants` | Amount of grass and low bushes, 1 is normal |
| `sun` | Height and compass bearing in degrees |
| `time` | `day` or `night`. Night takes away the sun and leaf shadows, darkens the fog, adds stars and a moon where `sun` points, and lights the lamps |
| `lamps` | Metres between street lamps, or a list such as `[(0, 36), (700, 0)]` to leave a stretch dark. 36 at night and none by day unless set |
| `night` | Overrides for the night look: `sky`, `haze`, `cloud`, `clouds`, `fog`, and the baked `moon` and `lamp` light |
| `checkpoints` | Distances. Start, checkpoints and finish get a gantry |
| `props` | `dict(scene="res://...", at=, offset=, turn=, scale=)` for your own models. `offset` is metres right of the centre |
| `palette` | All colours, plus `clouds`, `fog`, `sunlight` and `shadow` (strength of the leaf shadows) |

Optional: `seed`, `heading`, `easing` (metres to ease into a corner), `camber`, `bumps`, `hills` and `rolling` (strength of the slopes and of the far hills), `margin`, `run_out` (road after the finish, 60) and `verge_surface` (what the roadside drives like, `Dirt`).

## What comes out

- `level.glb`: `road_*`, `side_*` and `overlay_*` per 128 m of road, `land_*` tiles for the hills, and hidden `drive_SURFACE_*` and `stop_*` meshes for the physics.
- `plants.glb` and the planting list in `level.json`: about 20 small models placed thousands of times.
- `level.json`: route, checkpoints, surfaces and co-driver calls.
- `sky.png` and `map.png`.

[Level.cs](../../godot/addons/level_kit/README.md) loads the folder. Nothing in this folder contains game data.
