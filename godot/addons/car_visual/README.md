# CarVisual

Shows a GLB from [carkit](../../../tools/carkit/README.md) in Godot 4.8 with C# and moves its wheels, lamps and detail levels. It holds no physics.

Add a `CarVisual` node and set `Model` to the imported GLB. Import settings can stay at their defaults. The nose then faces -Z, so do not rotate the node again. Each physics tick, pass in the car's state:

```csharp
visual.SteerAngle = car.SteerAngle;                 // radians, positive right
for (int i = 0; i < 4; i++)                         // fl, fr, rl, rr
    visual.SetWheel(i, car.WheelTravel(i), car.WheelSpinRate(i));
visual.BrakeLampsOn = car.IsBraking;
```

`LevelDistances` sets where each detail level takes over. The default distances are guesses to tune, not values from the original game.
