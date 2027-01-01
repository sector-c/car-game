# Slide Car for Godot

The Sega Rally 2 style handling as a car you can drive in Godot 4.8 with C# (.NET 10). [handling.md](../docs/srally2/handling.md) explains how it works.

Open this folder in Godot, press Build, then Play. The demo has a strip of each surface, two jumps, walls and a parked car. Drive with WASD or a gamepad, Space or A for the handbrake, R to restart, and 1, 2 or 3 to switch between all, rear and front-wheel drive.

Levels from [tools/levelkit](../tools/levelkit/README.md) load with the [level kit](addons/level_kit/README.md). Build one into `levels/` and play `demo/level_demo.tscn`.

## Put it in your game

1. Copy `addons/slide_car` into your project and build.
2. Keep Physics Ticks per Second at 60. All tuning values are per tick.
3. Add `slide_car.tscn` to your scene. Forward is -Z and the origin is on the ground between the axles.
4. Put your car model under its `Body` node. Adjust the collision box, `WheelOffset` and `WheelRadius` to fit.
5. Add a `PlayerDriver` node as a child, or set `Steer`, `Gas`, `Brake`, `Handbrake` and `ManualGear` from your own script.
6. Mark the ground: on each ground collider, add metadata named `surface` with a name such as `Gravel`, `Dirt`, `Snow`, `Wet` or `Water`. Without it the ground is tarmac. For terrain with mixed surfaces, override `ReadSurface`.

Put the camera behind the `SlideCar` node, not behind `Body`. The node points where the car is travelling, so slides show up by themselves.

## Tune it

Presets are in `addons/slide_car/tuning`. Duplicate one and edit it in the inspector. Start with these:

| To get | Change |
|---|---|
| Longer or shorter slides on a surface | `SlideHold`, on that surface |
| Slides that start more easily | `SlideBuild`, on that surface |
| Deeper slides | `MaxSlide` (182 is one degree) |
| Quicker straightening | `SlideRecovery` |
| Sharper steering | `Turn`, on that surface |
| Faster acceleration | lower `SpeedUpInertia` |
| Softer brakes | lower `BrakeAutomatic` |

The presets use numbers read from the original game. Treat them as a reference and tune your own before you release anything.

## Different from the arcade game

- Walls use Godot's collision instead of the game's four corner tests. Speed loss follows the game's 1.5 rule, using how far the wall held the car back. The game loses more on diagonal walls.
- Car contact is a simple shove. The original contact force was not traced.
- There is no reverse gear, as in the arcade game.

## Check it

`godot --headless --fixed-fps 60 --path godot res://tests/check.tscn` compares the port with 4,800 recorded ticks of the [Python model](../docs/srally2/handling_model.py), then drives the car around the demo. The presets and the recording come from [export_godot.py](../docs/srally2/export_godot.py), which needs the ROM.
