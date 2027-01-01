# Time rally for Godot

A drive against the clock through slow traffic, for one player or two on a split screen. Bonuses build a combo that multiplies every point, and a mistake breaks it. It works on any [level kit](../level_kit/README.md) level that runs from a start to a finish, and uses the driving and the racing line of [racing](../racing/README.md).

`demo/time_rally_demo.tscn` is the finished game mode. It needs `levels/cedar_pass`, and uses the cars in `cars/` if they are there.

## Rules

| Bonus | Points before the combo | For |
|---|---:|---|
| Overtake | 100 | Passing a slow car. They move over when you come up behind them |
| Jump | 100 and up | At least 0.2 s and 12 m in the air. Longer is more |
| Speed bonus | 200 and up | Passing a blue mark faster than its number. 15% over is "amazing speed" |
| Speed trap | 300 and up | Staying above the number for the whole pink stretch |
| Drift | 50 and up | A slide over 12 degrees for 0.7 s or more. Longer and deeper is more |
| Give way | 500 | Letting a fast car from behind pass without a touch. Move to one side to give it room |

- Every bonus raises the combo by one, up to x20. Every meter on the road is a point, times the combo.
- **The combo breaks** when you leave the road, hit a wall, touch a slow car, hold a fast car up for three seconds, or are put back on the road.
- **The fast car** waits behind you until there is room, and drops back if you move over on it. It can still touch you, and a touch costs its bonus. But it takes the whole push (`SlideCar.Yields`): you are not moved or slowed, and you keep your combo.
- **The clock** runs for each player. Checkpoints add time. At the finish every second left is worth 200 points, without the combo.
- **Two players** share the same traffic. Bump the other player from behind and you take their combo. The higher score wins, even if that player ran out of time.

## Use it

```csharp
var line = new RacingLine(level);
var plan = new RallyPlan(line, tuning, Difficulty.Medium);
AddChild(new RallyCourse { Level = level, Plan = plan });                  // ramps and signs
var rally = new TimeRally.TimeRally { Level = level, Plan = plan, Line = line };
AddChild(rally);
RallyPlayer you = rally.AddPlayer("You", yourCar, new PlayerDriver());
for (int i = 0; i < 10; i++) rally.AddSlowCar(cars[i]);
rally.AddFastCar(fastCar);                                                 // one per player
AddChild(new RallyHud { Rally = rally, Player = you });
announcer.Listen(rally);
rally.Begin();                                                             // 3, 2, 1, GO
```

Cars must be in the scene before you add them. `TimeRallyDemo.cs` shows the split screen: a `SubViewport` with its own camera and `RallyHud` for each player.

| File | What it does |
|---|---|
| `TimeRally.cs` | The rules: clock, bonuses, combo, and when other cars come and go |
| `RallyPlan.cs` | Where ramps, speed marks, traps and cars are, and how long the clock gives. Worked out from the road, and you can change every list |
| `RallyCourse.cs` | Builds the ramps and signs onto the road |
| `RallyScore.cs` | One player's points |
| `RoadDriver.cs` | The slow cars and the fast one |
| `RallyHud.cs` | One player's display, mirror and results |
| `Announcer.cs`, `sounds/` | The voice and effects, made by [tools/announcer](../../../tools/announcer/make.py) |

## Make it easier or harder

The `T(easy, medium, hard)` numbers in `RallyPlan.cs` set the clock, the speeds and how much traffic there is. They were tuned with the computer driving, so they are guesses until people have played it.

## Check it

    godot --headless --fixed-fps 60 --disable-render-loop res://demo/time_rally_demo.tscn -- check trace      # a whole drive, a few seconds

Add `players=2`, `difficulty=hard`, `turn=0.3` for a driver who runs out of time, `block` for one who will not give way, or `manner=line`, `weave`, `brake`, `late` or `turn` for one who does something unexpected in front of a fast car. The check fails if the fast car's touch ever pushes a player or costs the combo. `TimeRallyDemo.cs` lists the rest.

At night, two players get a road without reflections, because the mirror in the road follows only one camera.
