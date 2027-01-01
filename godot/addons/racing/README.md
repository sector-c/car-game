# Racing for Godot

Computer rivals and a race from a grid to the finish of a [level kit](../level_kit/README.md) level, for [slide_car](../../README.md) cars. `demo/race_demo.tscn` is a finished example: you against three rivals on Cedar Pass.

```csharp
var race = new Race { Level = level };
AddChild(race);
race.AddRival("Mika", mikasCar, new RivalPace(170, 0.76f, 18, 0.15f).At(Difficulty.Medium));   // front of the grid first
race.AddPlayer("You", yourCar);
level.Follow = yourCar;
race.Begin();                                                                                  // 3, 2, 1, GO
```

Cars must be in the scene before you add them. To race again, free the race and its cars and make new ones. The level can stay, and so can `race.Line`.

| File | What it does |
|---|---|
| `Race.cs` | Grid, countdown, order, finish times. Puts cars that got stuck or lost back on the road, and parks everyone after the finish |
| `RivalDriver.cs` | Steers and brakes one rival, goes around other cars and passes them |
| `RacingLine.cs` | The fastest line down the road, and how fast a car can take each bend |
| `RivalPace.cs` | How fast a rival is, and what Easy, Medium and Hard do to that |
| `RaceHud.cs` | Menu, countdown, position, gaps, speed, corner calls and results |

## How rivals drive

- **They use the same car as you**, with the same handling, and the same inputs: steering, gas and brake.
- **Their pace is fixed**, as in the [arcade game](../../../docs/srally2/opponents-and-linked-play.md). Nobody waits for you or speeds up because you lead. Each has a top speed and a `Commitment`, the share of the car's turning they dare to use in bends.
- **Passing:** a rival compares places across the road and picks one that is near its line and clear of other cars. Stuck behind a slower car, it drives up to 25% harder beside the racing line for three seconds, which is what makes a pass work. With no room, it follows.
- **Hits** push rivals the arcade way: harder, for a shorter time, and without losing speed.

## Make it easier or harder

The three difficulties are one short table in `RivalPace.At`. Lower `Commitment` slows a rival in bends, and lower `TopSpeed` on straights. Finish times on Cedar Pass with nobody in the way:

| | Mika | Ren | Otis |
|---|---:|---:|---:|
| Easy | 62.4 s | 64.8 s | 66.9 s |
| Medium | 55.7 s | 58.0 s | 59.6 s |
| Hard | 50.6 s | 52.1 s | 53.3 s |

The fastest run by the computer with nothing held back is about 45 s. These targets are guesses until people have played it.

## Check it

    godot --headless --fixed-fps 60 --disable-render-loop res://demo/race_demo.tscn -- check difficulty=hard     # a whole race, about 3 seconds

`check` prints every car's time, and exits 1 if one fails to finish, leaves the road for a second, or has to be put back. Try it with `turn=0.6` for a slow player, `first` for a player at the front of the grid, and `first parked=6` for one who stops in everyone's way. `trace` prints where everyone is. `RaceDemo.cs` lists the rest.

It does not count laps yet, so use it on levels that run from a start to a finish.
