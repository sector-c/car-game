using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using LevelKit;

/// <summary>
/// godot --headless --fixed-fps 60 --disable-render-loop res://tests/spur_check.tscn -- NAME
/// Drives a racer flat out into every side road of a level, and fails if one gets past the barrier.
/// Where the barrier is a wall of light, a car that is not held back must drive on through it.
/// </summary>
public partial class SpurCheck : Node
{
    private int _failures;

    public override async void _Ready()
    {
        string name = OS.GetCmdlineUserArgs().FirstOrDefault(a => !a.Contains('=')) ?? "lantern_bay";
        var level = new Level { Folder = $"res://levels/{name}", RoadReflections = false, CarReflections = false };
        AddChild(level);
        if (level.Spurs.Count == 0) GD.Print($"     {name} has no side roads");
        foreach (Spur spur in level.Spurs)
        {
            float racer = await Drive(level, spur, true);
            Expect(racer < spur.Block, $"{spur.Name}: {spur.Barrier} at {spur.Block:0} m, the racer got to {racer:0.0} m");
            if (spur.Barrier != "forcefield") continue;
            float traffic = await Drive(level, spur, false);
            Expect(traffic > spur.Block + 3, $"{spur.Name}: other traffic drove on to {traffic:0.0} m");
        }
        GD.Print(_failures == 0 ? "All side roads closed." : $"{_failures} checks failed.");
        GetTree().Quit(_failures == 0 ? 0 : 1);
    }

    private void Expect(bool ok, string what)
    {
        GD.Print($"{(ok ? "ok  " : "FAIL")} {what}");
        if (!ok) _failures++;
    }

    /// <summary>From the racing road, straight into the side road with the gas down. Returns how far in it got.</summary>
    private async Task<float> Drive(Level level, Spur spur, bool racer)
    {
        var car = GD.Load<PackedScene>("res://addons/slide_car/slide_car.tscn").Instantiate<SlideCar>();
        AddChild(car);
        if (racer) level.HoldBack(car);
        Vector3 a = spur.Route[0], into = (spur.Route[Math.Min(3, spur.Route.Length - 1)] - a) with { Y = 0 };
        into = into.Normalized();
        Vector3 from = a - into * (level.WidthAt(spur.At) / 2 + 1) + Vector3.Up * 0.6f;      // from just past the middle of the road
        car.Place(new Transform3D(Basis.LookingAt(into, Vector3.Up), from));
        float best = 0;
        for (int tick = 0; tick < 60 * 7; tick++)
        {
            car.Gas = 1;
            await ToSignal(GetTree(), SceneTree.SignalName.PhysicsFrame);
            Vector3 p = car.GlobalPosition;
            int i = Enumerable.Range(0, spur.Route.Length).MinBy(k => (spur.Route[k] - p).LengthSquared());
            if ((spur.Route[i] - p).Length() < 6) best = Math.Max(best, i * 2f);
        }
        car.QueueFree();
        await ToSignal(GetTree(), SceneTree.SignalName.PhysicsFrame);
        return best;
    }
}
