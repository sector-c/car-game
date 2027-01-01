# Slide Car for Godot

The Sega Rally 2 style handling as a car you can drive in Godot 4.8 with C# (.NET 10). [handling.md](../docs/srally2/handling.md) explains how it works.

Open this folder in Godot, press Build, then Play. The demo has a strip of each surface, two jumps, walls and a parked car. Drive with WASD or a gamepad, Space or A for the handbrake, R to restart, and 1, 2 or 3 to switch between all, rear and front-wheel drive.

Levels from [tools/levelkit](../tools/levelkit/README.md) load with the [level kit](addons/level_kit/README.md). Build one into `levels/` and play `demo/level_demo.tscn`.

In the race and the time rally, C switches between the two cameras and M turns the sound off.

To race three computer rivals, play `demo/race_demo.tscn`. It needs `levels/cedar_pass`, and uses the cars and drivers in `cars/` if they are there. [Racing](addons/racing/README.md) explains the two kinds of rival and how to change them.

For a drive against the clock through traffic, alone or with two players on a split screen, play `demo/time_rally_demo.tscn`. It needs the same files. [Time rally](addons/time_rally/README.md) has the rules.

## Put it in your game

1. Copy `addons/slide_car` into your project and build.
2. Keep Physics Ticks per Second at 60. All tuning values are per tick.
3. Add `slide_car.tscn` to your scene. Forward is -Z and the origin is on the ground between the axles.
4. Put your car model under its `Body` node. Adjust the collision box, `WheelOffset` and `WheelRadius` to fit.
5. Keep the collision shape a `BoxShape3D`. Hits between cars use that box.
6. Add a `PlayerDriver` node as a child, or set `Steer`, `Gas`, `Brake`, `Handbrake` and `ManualGear` from your own script.
   For two players on one computer, give each `PlayerDriver` its own `Prefix`, `Keys` and `Pad`.
7. Mark the ground: on each ground collider, add metadata named `surface` with a name such as `Gravel`, `Dirt`, `Snow`, `Wet` or `Water`. Without it the ground is tarmac. For terrain with mixed surfaces, override `ReadSurface`.

Three more parts are optional, and follow the arcade game's rules:

- `CarCamera` is a camera to add anywhere. Set its `Car`. `InCar` switches to the driver's seat. [camera.md](../docs/srally2/camera.md) has the numbers.
- `CarSound`, as a child of the car, makes the engine, tires, exhaust cracks and bumps. It needs no sound files. Set `Ear` to the player's car on all other cars. [sound.md](../docs/srally2/sound.md) has the rules.
- `PlayerDriver` shakes the gamepad over loose ground, and on gear changes, landings and hits. Turn `Rumble` off if you don't want it.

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
| Harder shoves between cars | `HitPush`, or `HitFade` to make them last longer |

The presets use numbers read from the original game. Treat them as a reference and tune your own before you release anything.

## Different from the arcade game

- Walls use Godot's collision instead of the game's four corner tests. Speed loss follows the game's 1.5 rule, using how far the wall held the car back. The game loses more on diagonal walls.
- Hits between cars follow the arcade code, with two differences. Each car is hit at its own collision box, and there is no special rule for rivals. In the arcade game a rival is pushed twice as hard, loses no speed, and is not moved at all while it is behind the player. To get close to that on a computer-driven car, give it its own tuning with `HitPush` 0.2, `HitFade` 0.4 and `CarLoss` 0.
- There is no reverse gear, as in the arcade game.

## Check it

`godot --headless --fixed-fps 60 --path godot res://tests/check.tscn` compares the port with 4,800 recorded ticks of the [handling model](../docs/srally2/handling_model.py) and 400 overlaps of the [contact model](../docs/srally2/contact_model.py), then drives the car around the demo. The presets and the recording come from [export_godot.py](../docs/srally2/export_godot.py), which needs the ROM.
