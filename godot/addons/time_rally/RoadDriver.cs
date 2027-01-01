using System;
using System.Collections.Generic;
using Godot;
using Racing;

namespace TimeRally;

/// <summary>What the slow and the fast car have in common: following the road at a chosen place across it.</summary>
public abstract partial class RoadDriver : Node
{
    public required RacingLine Line { get; init; }
    /// <summary>In m/s for every RacingLine.Step of the road.</summary>
    public required float[] Speeds { get; init; }
    /// <summary>Every car on the road, this one included.</summary>
    public required IReadOnlyList<Entrant> Field { get; init; }
    public required Entrant Self { get; init; }

    /// <summary>How far right of the middle it is heading.</summary>
    protected float Aim;

    /// <summary>Call after the car was put somewhere.</summary>
    public virtual void Reset() => Aim = Self.Side;

    protected void Drive(float side, float limit, float delta)
    {
        SlideCar car = Self.Car;
        float s = Self.Distance, v = car.SpeedMs;
        Aim = Mathf.MoveToward(Aim, side, Math.Min(0.5f + v * 0.15f, 4.5f) * delta);
        float ahead = 5 + v * 0.38f, room = Line.Room(s + ahead);
        Vector3 to = car.ToLocal(Line.Level.ToGlobal(Line.Level.At(s + ahead, Math.Clamp(Aim, -room, room)).Origin));
        car.Steer = Math.Clamp(RivalDriver.SteerFor(car, 2 * v * to.X / (to.X * to.X + to.Z * to.Z)), -1, 1);
        car.Gas = limit < 0.5f ? 0 : Math.Clamp(0.6f + (limit - v) * 0.5f, 0, 1);
        car.Brake = limit < 0.5f ? 1 : Math.Clamp((v - limit - 0.5f) * 0.5f, 0, 1);
    }

    protected float Cruise(float distance) => RacingLine.Read(Speeds, distance);

    /// <summary>The speed for staying `space` meters behind a car.</summary>
    protected static float Follow(Entrant other, float gap, float space) => Math.Max(other.Car.SpeedMs + (gap - space) * 1.2f, gap > 7 ? 2 : 0);
}

/// <summary>A slow car. It keeps to its own side, and moves right over for anyone who comes up behind it.</summary>
public partial class SlowDriver : RoadDriver
{
    /// <summary>How far right of the middle it drives when nobody is behind it.</summary>
    public float Home { get; set; }
    public bool IsMovingOver { get; private set; }

    public override void _PhysicsProcess(double delta)
    {
        float s = Self.Distance, room = Line.Room(s), limit = Cruise(s + 3);
        IsMovingOver = false;
        foreach (Entrant other in Field)
        {
            if (other == Self) continue;
            float gap = other.Distance - s;
            if (gap > 1 && gap < 25 && Math.Abs(other.Side - Self.Side) < 2) limit = Math.Min(limit, Follow(other, gap, 8));
            if (other.Driver is not SlowDriver && gap < 6 && gap > -14 - other.Car.SpeedMs * 1.2f) IsMovingOver = true;
        }
        Drive(IsMovingOver ? MathF.CopySign(room, Home) : Math.Clamp(Home, -room, room), IsMovingOver ? limit * 0.85f : limit, (float)delta);
    }
}

/// <summary>
/// A much faster car. It only passes a player who leaves it room, unless it has lost its patience. It looks where a
/// player is heading, and drops back from one who moves over on it.
/// </summary>
public partial class FastDriver : RoadDriver
{
    /// <summary>Meters between the middles of two cars side by side: slow cars, players, and players it squeezes past.</summary>
    private const float Beside = 2.2f, Polite = 3.1f, Tight = 2.5f;

    /// <summary>Squeezes past players with little more room than it needs.</summary>
    public bool Impatient { get; set; }
    /// <summary>The player who is in its way right now.</summary>
    public Entrant? HeldUpBy { get; private set; }

    private readonly record struct Near(Entrant Other, float Gap, float Low, float High)
    {
        /// <summary>Meters from a place across the road to the strip that the other car needs.</summary>
        public float Away(float x) => Math.Max(Math.Max(Low - x, x - High), 0);
    }

    private readonly Dictionary<Entrant, (float Side, float Rate)> _seen = new();
    private readonly List<Near> _near = new();

    public override void Reset()
    {
        base.Reset();
        (Impatient, HeldUpBy) = (false, null);
        _seen.Clear();
    }

    public override void _PhysicsProcess(double delta)
    {
        float s = Self.Distance, v = Self.Car.SpeedMs, room = Line.Room(s), line = Line.Offset(s + v * 0.3f);
        _near.Clear();
        foreach (Entrant other in Field)
        {
            float gap = other.Distance - s;
            if (other == Self || gap < -5 || gap > Reach(other)) continue;
            float soon = Soon(other, (float)delta);
            _near.Add(new Near(other, gap, Math.Min(other.Side, soon), Math.Max(other.Side, soon)));
        }
        float limit = Cruise(s + v * 0.1f), best = Aim, least = float.MaxValue;
        for (int i = -8; i <= 8; i++)
        {
            float x = room * i / 8, cost = Math.Abs(x - line) * 0.5f + Math.Abs(x - Aim) * 0.35f;
            foreach (Near near in _near)
            {
                float away = near.Away(x), side = near.Other.Side;
                cost += Math.Max(Space(near.Other) - away, 0) * 30;
                // Never through a car that is right beside this one.
                if (Math.Abs(near.Gap) < 5 && x > side != Self.Side > side) cost += 200;
                // Rather behind traffic than into a player.
                if (near.Other.IsPlayer && near.Gap < 12 && away < 2.3f) cost += 100;
            }
            if (cost < least) (least, best) = (cost, x);
        }
        HeldUpBy = null;
        foreach (Near near in _near)
        {
            (Entrant other, float gap) = (near.Other, near.Gap);
            // Either there is no way past, or this car is not clear of the other one yet.
            bool closed = near.Away(best) < Space(other) - 0.25f, clear = near.Away(Self.Side) >= 2.2f;
            if (gap > 4.5f)
            {
                if (closed || !clear) limit = Math.Min(limit, Follow(other, gap, closed && other.IsPlayer ? 9 : 7.5f));
                if (closed && other.IsPlayer) HeldUpBy = other;
            }
            // It drops back from a player who moves over on it, and creeps round one who stands still.
            else if (!clear && other.IsPlayer && gap > 0) limit = Math.Min(limit, other.Car.SpeedMs < 3 ? 3 : Math.Max(other.Car.SpeedMs - 6, 0));
            else if (!clear && !other.IsPlayer && gap > 1) limit = Math.Min(limit, Follow(other, gap, 7.5f));
        }
        Drive(best, limit, (float)delta);
    }

    /// <summary>Where a car will be across the road in half a second.</summary>
    private float Soon(Entrant other, float delta)
    {
        (float side, float rate) = _seen.GetValueOrDefault(other, (other.Side, 0));
        rate += ((other.Side - side) / delta - rate) * 0.2f;
        _seen[other] = (other.Side, rate);
        float edge = Line.Room(other.Distance);
        return Math.Clamp(other.Side + rate * 0.5f, Math.Min(-edge, other.Side), Math.Max(edge, other.Side));
    }

    /// <summary>On a wide road it wants a player to leave it half of the road, or nobody would ever have to move over.</summary>
    private float Space(Entrant other) => !other.IsPlayer ? Beside : Impatient ? Tight : Math.Max(Polite, Line.Room(other.Distance) * 1.2f);

    private float Reach(Entrant other) => 14 + Math.Max(Cruise(other.Distance) - other.Car.SpeedMs, 0) * 2;
}
