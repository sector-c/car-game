# Level kit for Godot

Loads a level built by [tools/levelkit](../../../tools/levelkit/README.md).

1. Copy `addons/level_kit` into your project, build, and put the level's folder under `res://levels/`.
2. Add a `Level` node and set `Folder`.
3. Place the car with `car.Place(level.Start)` and set `level.Follow = car`.

| Member | Use |
|---|---|
| `Start`, `At(distance, right)` | Places on the road, facing along it |
| `Progress`, `Length`, `FinishAt`, `DistanceAlong(place)` | How far along the road something is |
| `WidthAt(distance)`, `SurfaceAt(distance)` | The road's width, and what it is made of |
| `CheckpointReached`, `Finished`, `PaceNoteDue` | Signals for the followed car. A call is due `CallSeconds` before its place, so faster cars get it from farther away |
| `IsCircuit`, `Laps`, `Lap`, `LapCompleted` | A circuit goes round: `Progress` starts again at 0, `At` accepts any distance, and checkpoints and calls repeat. Set `Laps` for how many laps until `Finished` |
| `Layout`, `Layouts`, `Barriers` | Some levels have several ways round. Set `Layout` to one of `Layouts` before the level enters the tree, and everything above is about that road. Barriers close the other roads unless `Barriers` is off |
| `PaceNotes` | Every co-driver call: what it is, where it begins and ends, its words and its icons. See below |
| `Until(distance)` | Meters from the followed car to a place, also round a circuit |
| `TreeDistance`, `PlantDistance` | Where modeled trees give way to flat ones, and where grass disappears |
| `FieldLayer`, `HoldBack(car)` | Some side roads are closed by a wall of light that stops only the racers. It collides on `FieldLayer`, layer 6 unless set. The followed car is held back by itself. Call `HoldBack` for rivals, and leave traffic that should drive through alone |
| `IsNight` | True for a level built after dark. Add `CarLights` under the car's `Body` for headlights |
| `RoadReflections` | Tarmac, and wet pavements a little, reflect lamps, signs and cars at night |
| `Wetness` | How wet the road looks at night, from 0, dry, to 1, just after rain. The grip stays the same |
| `CarReflections` | Shiny cars reflect the sky and the level around the `Follow` car, by day and night |
| `GlintStrength` | Star-shaped glints on lamps and the extra glow around them at night. 1 as built, 0 off |
| `AddLight` | Turn off to use your own sun and sky |

At night the level's light is baked and glows by itself, so it needs no light in the scene. Three real lights follow the lamps nearest the car and light only the car, and headlights fall on everything. The level is on render layers of its own, which those lights skip at night. In tunnels the same three lights turn orange and also work by day, where the tunnel's roof keeps the sun off the car.

## Pace notes

Add a `PaceNoteStrip` to a `CanvasLayer`, set its `Level` and `Font`, and anchor it to the top. It shows the next four calls as icons, the nearest one largest, until the car has driven through them, with the latest call in words. Call `Clear` on a restart.

| Call | When |
|---|---|
| left or right 6, 5, 4, 3, 2, 1 | Corners by their tightest radius: 105 m and more is a 6, then from 66, 46, 32 and 20 m, and tighter than 20 m is a 1 |
| square | 75 to 105 degrees, tighter than 28 m |
| hairpin | 140 degrees or more, tighter than 32 m |
| acute | 100 degrees or more, tighter than 14 m |
| tightens, opens, opens and tightens | The radius changes by a third or more through the corner |
| long | The corner goes on for more than 90 m. Words only |
| narrows, widens | The road's width changes by at least 8% and 0.75 m |
| bump, jump, dip | The slope changes by at least 8% in a short distance. A jump is sharp enough to take off at 145 km/h |
| water | The surface is `Water` |
| don't cut | The inside of a corner starts open, and has a rail, rock or wall at the road's edge farther round |
| caution | A corner of 3 or slower right behind a bump or jump |
| finish | The end of the stage, or of the last lap |

Two calls less than 25 m apart are joined with "and" and come together. The levels work all of this out when they are built, and a level file can add more with `notes`. Older levels still load, but their calls know corners only, graded the old way. `build.py --notes` updates them.

## Reflections and glints

- **Road:** a second camera under the road draws the level upside down into a half-size picture (`RoadMirror`), and the road's shader smears it towards the viewer like rough tarmac does. It follows the viewport's current camera, so split screen needs more than this. The mirror is flat and tilts with the road ahead, so reflections drift a little where a slope changes. Gravel, dirt and snow stay dull.
- **Cars:** a reflection probe moves with the `Follow` car and lights everything on render layer 1. Keep cars on that layer. `CarVisual` has the paint to go with it. Other cars see the same surroundings as the followed one.
- **Glints:** a sheet over the picture draws every lamp and bright highlight out into a four-armed star (`Glints`).

The road draws the level a second time and the probe six small times per frame. On a slow graphics card, turn off `CarReflections` first, then `RoadReflections`. The level uses render layers 11 to 13. Leave them on in your camera's cull mask, or the effects disappear.

The ground colliders carry the `surface` metadata that `slide_car` reads. Turn on MSAA for smooth leaf edges. When you export the game, add `*.json` to the files to include, or the level data stays behind.

`demo/level_demo.tscn` drives a level. From the command line:

    godot --headless --fixed-fps 60 --disable-render-loop res://demo/level_demo.tscn -- cedar_pass check    # a computer driver, about 3 seconds
    godot res://demo/level_demo.tscn -- cedar_pass shots=/tmp/shots count=6                                 # pictures along the road
    godot res://demo/level_demo.tscn -- lantern_bay_night car=vantir_s4                                     # with a carkit model from res://cars/

Add `laps=3` to go round a circuit more than once, `layout=short` to take another way round, `open` to leave out the barriers, `look=40` to turn the camera of the pictures to the right, `wet` for roads just after rain, `plain` to turn reflections and glints off, `at=20,640` to choose where the pictures are taken, and `close` to take them from beside the car.
