# Level kit for Godot

Loads a level built by [tools/levelkit](../../../tools/levelkit/README.md).

1. Copy `addons/level_kit` into your project, build, and put the level's folder under `res://levels/`.
2. Add a `Level` node and set `Folder`.
3. Place the car with `car.Place(level.Start)` and set `level.Follow = car`.

| Member | Use |
|---|---|
| `Start`, `At(distance, right)` | Places on the road, facing along it |
| `Progress`, `Length`, `FinishAt`, `DistanceAlong(place)` | How far along the road something is |
| `CheckpointReached`, `Finished`, `PaceNoteDue` | Signals for the followed car. A call is due `CallSeconds` before its corner, so faster cars hear it from farther away |
| `PaceNotes` | Every corner's call, grade 1 (slowest) to 6, radius and gap from the one before |
| `TreeDistance`, `PlantDistance` | Where modeled trees give way to flat ones, and where grass disappears |
| `IsNight` | True for a level built after dark. Add `CarLights` under the car's `Body` for headlights |
| `AddLight` | Turn off to use your own sun and sky |

At night the level's light is baked and glows by itself, so it needs no light in the scene. Three real lights follow the lamps nearest the car and light only the car, and headlights fall on everything. The night level is on render layer 11. In tunnels the same three lights turn orange and also work by day, where the tunnel's roof keeps the sun off the car.

The ground colliders carry the `surface` metadata that `slide_car` reads. Turn on MSAA for smooth leaf edges. When you export the game, add `*.json` to the files to include, or the level data stays behind.

`demo/level_demo.tscn` drives a level. From the command line:

    godot --headless --fixed-fps 60 --disable-render-loop res://demo/level_demo.tscn -- cedar_pass check    # a computer driver, about 3 seconds
    godot res://demo/level_demo.tscn -- cedar_pass shots=/tmp/shots count=6                                 # pictures along the road
