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
| `RivalDriver.cs` | The racing driver: same car and handling as you, follows the racing line, plans overtakes |
| `ArcadeDriver.cs` | The arcade driver: on rails, as in Sega Rally 2 |
| `ComputerDriver.cs` | What both have in common |
| `RacingLine.cs` | The fastest line down the road, and how fast a car can take each bend |
| `RivalPace.cs` | How fast a rival is, and what Easy, Medium and Hard do to that |
| `RaceHud.cs` | Menu, countdown, position, gaps, speed, corner calls and results |

## Two kinds of rival

The pace you hand to `AddRival` picks the kind, so a race can have either, or both:

```csharp
race.AddRival("Mika", car, new RivalPace(170, 0.76f, 18, 0.15f).At(Difficulty.Medium));     // racing: starts on the grid
race.AddRival("Mika", car, new ArcadePace(120, HeadStart: 200).At(Difficulty.Medium));      // arcade: waits 200 m down the road
```

| | Racing | Arcade |
|---|---|---|
| Start | On the grid with you | Spread down the road, at full speed from GO |
| Driving | Steering, gas and brake through the same handling as you | On rails, without the handling model |
| Other cars | Overtakes, and leaves room for whoever is beside it | Ignores you. Stays behind another rival |
| Bends | Brakes before them | Slows by up to 60% inside them. The body swings in early, like a slide |
| Feels like | A race for the line | Cars to hunt down and pass |

Both keep a fixed pace: nobody waits for you or speeds up because you lead. Both take hits the arcade way: harder, for a shorter time, and without losing speed.

### How the racing driver overtakes

With nobody near it drives the racing line. With a car close ahead or beside it, ten times a second:

1. It works out how fast each of those drivers is compared with itself, by watching, and where they will be over the next six seconds.
2. It drives those six seconds in its head ten times: once on the racing line, and once for each of nine places across the road.
3. It takes the one that gets it furthest without touching anyone.

That makes it go for the inside of the next corner, stay behind when a pass will not fit, and return to the line when it is clear. It tries 16% harder beside the line, or a pass would never pay.

In 40 duels on Cedar Pass, run in the [browser port](../../../web/README.md), a driver 6 to 22% quicker started right behind a slower one. It completed 39 passes with almost no contact. The driver before this one completed 34, with 18 seconds of contact in all.

### Where the arcade driver differs from Sega Rally 2

The rules come from the [arcade program](../../../docs/srally2/opponents-and-linked-play.md): the speed formula, how the car and its body turn, the running start and the queueing. Three things are ours:

- **Top speeds are 110 to 120 km/h** instead of 150 to 200. Cedar Pass is shorter and twistier than the arcade courses, and these speeds give finish times like the racing rivals'.
- **They follow our racing line**, since the arcade's own line belongs to its courses.
- **They always queue** behind each other. The arcade only does that close ahead of the player, and lets them drive through each other elsewhere.

## Make it easier or harder

The difficulties are one short table each, in `RivalPace.At` and `ArcadePace.At`. For racing rivals, lower `Commitment` is slower in bends and lower `TopSpeed` is slower on straights. Arcade rivals only have `TopSpeed` and `HeadStart`; give the fastest one the longest head start, because they never pass each other. Finish times on Cedar Pass with nobody in the way:

| | Racing: Mika | Ren | Otis | Arcade: Mika | Ren | Otis |
|---|---:|---:|---:|---:|---:|---:|
| Easy | 62.0 s | 64.4 s | 66.5 s | 59.6 s | 62.7 s | 66.0 s |
| Medium | 55.5 s | 57.6 s | 59.2 s | 53.9 s | 56.5 s | 59.5 s |
| Hard | 50.2 s | 51.8 s | 53.2 s | 49.3 s | 51.7 s | 54.3 s |

The fastest run by the computer with nothing held back is about 45 s. These targets are guesses until people have played it.

## Check it

    godot --headless --fixed-fps 60 --disable-render-loop res://demo/race_demo.tscn -- check difficulty=hard style=arcade     # a whole race, about 3 seconds

`check` prints every car's time, and exits 1 if one fails to finish, leaves the road for a second, or has to be put back. Try it with `turn=0.6` for a slow player, `first` for a player at the front of the grid, and `first parked=6` for one who stops in everyone's way. `trace` prints where everyone is. `RaceDemo.cs` lists the rest.

It does not count laps yet, so use it on levels that run from a start to a finish.
