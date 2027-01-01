# CarVisual

Shows a GLB from [carkit](../../../tools/carkit/README.md) in Godot 4.8 with C# and moves its wheels, lamps and detail levels. It holds no physics.

Add a `CarVisual` node and set `Model` to the imported GLB. Import settings can stay at their defaults. The nose then faces -Z, so do not rotate the node again. Each physics tick, pass in the car's state:

```csharp
visual.SteerAngle = car.SteerAngle;                 // radians, positive right
for (int i = 0; i < 4; i++)                         // fl, fr, rl, rr
    visual.SetWheel(i, car.WheelTravel(i), car.WheelSpinRate(i));
visual.BrakeLampsOn = car.IsBraking;
```

`Gloss` sets how much the paint and windows mirror their surroundings, from 0 (the satin finish of the GLB) to 1. The picture they mirror comes from the scene: its sky, or a reflection probe such as the one in a levelkit `Level`.

`LevelDistances` sets where each detail level takes over. The default distances are guesses to tune, not values from the original game.

## Drivers

Cars come with empty seats and a steering wheel. Put people in them whenever you like, swap them, or take them out again:

```csharp
visual.SetOccupant(CarSeat.Driver, GD.Load<PackedScene>("res://crew/driver.glb"));
visual.SetOccupant(CarSeat.CoDriver, GD.Load<PackedScene>("res://crew/codriver.glb"));
visual.ClearOccupant(CarSeat.CoDriver);                     // empty the seat

if (visual.TakeOccupant(CarSeat.Driver) is { } driver)      // move the driver to another car
    other.SetOccupant(CarSeat.Driver, driver);
```

`python3 tools/carkit/crew.py out/` writes the two dark figures. Any other `Node3D` works too, such as a player's own character:

- Its origin is at the hips, and it faces +Z, as imported characters do in Godot.
- It is already in a sitting pose. Hands that hold the wheel go around a point 0.40 m above and 0.42 m ahead of the hips, 0.165 m out.
- It is at most `CarVisual.SeatHeight` (0.80 m) from hips to the top of the head or helmet, and about 0.5 m wide. Scale it if not.
- It reaches at most 0.03 m below the hips, legs included. In a low car the floor is right there, and anything lower shows underneath.
- Meshes named `_lod0` to `_lod2` switch with the car. Others show until the car's last level, which has no windows.

Pass `silhouette: true` to show a colored character as a dark outline.

[avatar.py](../../../tools/carkit/README.md#toybox-characters-as-drivers) makes such a figure from a customizable toybox character. Those read better in their own colors than as a silhouette, which mostly disappears against the dark cabin.
