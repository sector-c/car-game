using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using LevelKit;

namespace Racing;

public enum RaceState { Grid, Countdown, Racing, Over }

/// <summary>One car in a race and how it is doing.</summary>
public sealed class Entrant
{
    public required string Name { get; init; }
    public required SlideCar Car { get; init; }
    public bool IsPlayer { get; init; }
    /// <summary>Whatever steers the car. It rests until GO.</summary>
    public required Node Driver { get; set; }

    /// <summary>1 for the leader.</summary>
    public int Position { get; internal set; }
    /// <summary>Meters along the road, and meters right of its middle.</summary>
    public float Distance { get; internal set; }
    public float Side { get; internal set; }
    /// <summary>Seconds from GO to the finish line. Null while still driving.</summary>
    public float? Time { get; internal set; }
    /// <summary>How often the car had to be put back on the road.</summary>
    public int Rescues { get; internal set; }
    internal float Stopped;
}

/// <summary>
/// A race from a grid to the finish of a level. Add the cars in grid order, front first, then call Begin.
/// The race keeps the order, puts cars that got stuck back on the road, and parks them after the finish.
/// </summary>
public partial class Race : Node
{
    /// <summary>3, 2, 1, and 0 for GO.</summary>
    [Signal] public delegate void CountedEventHandler(int number);
    /// <summary>A car crossed the line. index is its place in Entrants.</summary>
    [Signal] public delegate void CrossedLineEventHandler(int index);

    public required Level Level { get; init; }
    /// <summary>Meters between one grid place and the next, which is on the other side of the road.</summary>
    public float GridGap { get; set; } = 3.4f;

    public RaceState State { get; private set; } = RaceState.Grid;
    /// <summary>Seconds since GO.</summary>
    public float Time { get; private set; }
    public IReadOnlyList<Entrant> Entrants => _entrants;
    /// <summary>The leader first.</summary>
    public IEnumerable<Entrant> Order => _entrants.OrderBy(e => e.Position);
    public Entrant? Player => _entrants.Find(e => e.IsPlayer);
    /// <summary>Worked out on first use, about a tenth of a second. Hand it to the next race on the same level.</summary>
    public RacingLine Line { get => _line ??= new RacingLine(Level); init => _line = value; }

    private readonly List<Entrant> _entrants = new();
    private RacingLine? _line;
    private double _clock;
    private int _count;

    public Entrant AddPlayer(string name, SlideCar car)
    {
        var driver = new PlayerDriver();
        car.AddChild(driver);
        return Add(new Entrant { Name = name, Car = car, Driver = driver, IsPlayer = true });
    }

    /// <summary>A rival that drives like you do: it races for the best line, and overtakes.</summary>
    public Entrant AddRival(string name, SlideCar car, RivalPace pace)
    {
        ArcadeHits(car);
        return Add(Automatic(name, car, pace, false));
    }

    /// <summary>
    /// A rival as in Sega Rally 2. It waits down the road instead of on the grid, and it is a moving obstacle: you
    /// pass it, but it never reacts to you.
    /// </summary>
    public Entrant AddRival(string name, SlideCar car, ArcadePace pace)
    {
        ArcadeHits(car);
        var entrant = new Entrant { Name = name, Car = car, Driver = null! };
        entrant.Driver = new ArcadeDriver { Line = Line, Pace = pace, Field = _entrants, Self = entrant };
        return Add(entrant, pace.HeadStart);
    }

    /// <summary>Rivals take hits as in the arcade game: pushed harder for a shorter time, and without losing speed.</summary>
    private static void ArcadeHits(SlideCar car)
    {
        car.Tuning = (CarTuning)car.Tuning.Duplicate();
        (car.Tuning.HitPush, car.Tuning.HitFade, car.Tuning.CarLoss) = (0.2f, 0.4f, 0);
    }

    /// <summary>A player's car that the computer drives, for tests and demonstrations.</summary>
    public Entrant AddStandIn(string name, SlideCar car, RivalPace pace) => Add(Automatic(name, car, pace, true));

    /// <summary>Starts the countdown.</summary>
    public void Begin()
    {
        if (State == RaceState.Grid) (State, _clock, _count) = (RaceState.Countdown, 0, 4);
    }

    /// <summary>Puts a car back in the middle of the road, standing still, a little before where it was.</summary>
    public void Rescue(Entrant entrant)
    {
        if (State != RaceState.Racing || entrant.Time != null) return;
        // The nearest place with no other car in it.
        for (float s = Math.Max(entrant.Distance - 4, 4); ; s -= 7)
        {
            s = Math.Max(s, 4);
            float side = new[] { 0f, -1.8f, 1.8f }.FirstOrDefault(x => !_entrants.Any(e =>
                e != entrant && Math.Abs(e.Distance - s) < 7 && Math.Abs(e.Side - x) < 2.2f), float.NaN);
            if (float.IsNaN(side) && s > 4) continue;
            Put(entrant, s, float.IsNaN(side) ? 0 : side);
            break;
        }
        entrant.Rescues++;
        (entrant.Driver as ComputerDriver)?.Reset();
    }

    private Entrant Automatic(string name, SlideCar car, RivalPace pace, bool player)
    {
        var entrant = new Entrant { Name = name, Car = car, Driver = null!, IsPlayer = player };
        entrant.Driver = new RivalDriver { Line = Line, Pace = pace, Field = _entrants, Self = entrant };
        return entrant;
    }

    private Entrant Add(Entrant entrant, float headStart = 0)
    {
        int place = _entrants.Count(e => e.Driver is not ArcadeDriver);
        _entrants.Add(entrant);
        entrant.Position = _entrants.Count;
        float front = Level.DistanceAlong(Level.Start.Origin) + 1;
        if (headStart > 0) Put(entrant, front + headStart, Line.Offset(front + headStart));
        else Put(entrant, Math.Max(front - place * GridGap, 2.2f), Level.WidthAt(front) * (place % 2 == 0 ? -0.24f : 0.24f));
        entrant.Driver.ProcessMode = ProcessModeEnum.Disabled;
        if (entrant.Driver.GetParent() == null) entrant.Car.AddChild(entrant.Driver);
        entrant.Car.Brake = 1;
        return entrant;
    }

    private void Put(Entrant entrant, float distance, float side)
    {
        entrant.Car.Place(Level.GlobalTransform * Level.At(distance, side));
        (entrant.Distance, entrant.Side, entrant.Stopped) = (distance, side, 0);
    }

    public override void _PhysicsProcess(double delta)
    {
        if (State == RaceState.Countdown)
        {
            _clock += delta;
            int left = 3 - (int)_clock;
            if (left < _count && left >= 0) EmitSignal(SignalName.Counted, _count = left);
            if (left <= 0)
            {
                State = RaceState.Racing;
                foreach (Entrant e in _entrants)
                {
                    e.Car.Brake = 0;
                    e.Driver.ProcessMode = ProcessModeEnum.Inherit;
                }
            }
        }
        if (State < RaceState.Racing) return;
        Time += (float)delta;
        for (int i = 0; i < _entrants.Count; i++) Follow(i, (float)delta);
        // Whoever has finished keeps the place they took at the line.
        int place = 1;
        foreach (Entrant e in _entrants.OrderBy(e => e.Time ?? float.MaxValue).ThenByDescending(e => e.Distance)) e.Position = place++;
        if (_entrants.All(e => e.Time != null)) State = RaceState.Over;
    }

    private void Follow(int index, float delta)
    {
        Entrant e = _entrants[index];
        Vector3 at = Level.ToLocal(e.Car.GlobalPosition);
        e.Distance = Level.DistanceAlong(at, e.Distance);
        Transform3D road = Level.At(e.Distance);
        e.Side = (at - road.Origin).Dot(road.Basis.X);
        if (e.Time != null) return;
        if (e.Distance >= Level.FinishAt)
        {
            e.Time = Time - Math.Min((e.Distance - Level.FinishAt) / Math.Max(e.Car.SpeedMs, 1), delta);
            Park(e);
            EmitSignal(SignalName.CrossedLine, index);
            return;
        }
        bool lost = Math.Abs(road.Origin.Y - at.Y) > 5 || Math.Abs(e.Side) > Level.WidthAt(e.Distance) / 2 + 8;
        e.Stopped = e.Car.SpeedMs < 1 && Time > 3 && e.Driver is ComputerDriver { ProcessMode: not ProcessModeEnum.Disabled } ? e.Stopped + delta : 0;
        if (lost || e.Stopped > 2) Rescue(e);
    }

    /// <summary>The computer takes over and stops the car past the line, the first ones farthest on.</summary>
    private void Park(Entrant e)
    {
        int before = _entrants.Count(x => x != e && x.Time != null);
        float last = Level.Length - 9, side = before % 2 == 0 ? -1.9f : 1.9f;
        if (e.Driver is not ComputerDriver driver)
        {
            e.Driver.QueueFree();
            driver = new RivalDriver { Line = Line, Pace = new RivalPace(200, 0.9f, 12, 0), Field = _entrants, Self = e };
            e.Driver = driver;
            e.Car.Handbrake = false;
            e.Car.AddChild(driver);
        }
        driver.Park = (last - before * 6, side);
    }
}
