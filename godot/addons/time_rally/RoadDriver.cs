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
        car.Gas = Math.Clamp(0.6f + (limit - v) * 0.5f, 0, 1);
        car.Brake = Math.Clamp((v - limit - 0.5f) * 0.5f, 0, 1);
    }

    protected float Cruise(float distance) => RacingLine.Read(Speeds, distance);

    /// <summary>The speed for staying `space` meters behind a car.</summary>
    protected static float Follow(Entrant other, float gap, float space) => Math.Max(other.Car.SpeedMs + (gap - space) * 1.2f, 2);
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

/// <summary>A much faster car. It only passes a player who leaves it room, unless it has lost its patience.</summary>
public partial class FastDriver : RoadDriver
{
    /// <summary>Meters between the middles of two cars side by side, for slow cars and for players.</summary>
    private const float Beside = 2.2f, Polite = 3.1f;

    /// <summary>Squeezes past players with no more room than it needs.</summary>
    public bool Impatient { get; set; }
    /// <summary>The player who is in its way right now.</summary>
    public Entrant? HeldUpBy { get; private set; }

    public override void Reset()
    {
        base.Reset();
        (Impatient, HeldUpBy) = (false, null);
    }

    public override void _PhysicsProcess(double delta)
    {
        float s = Self.Distance, v = Self.Car.SpeedMs, room = Line.Room(s), line = Line.Offset(s + v * 0.3f);
        float limit = Cruise(s + v * 0.1f), best = Aim, least = float.MaxValue;
        for (int i = -8; i <= 8; i++)
        {
            float x = room * i / 8, cost = Math.Abs(x - line) * 0.5f + Math.Abs(x - Aim) * 0.35f;
            foreach (Entrant other in Field)
            {
                float gap = other.Distance - s;
                if (other == Self || gap < -5 || gap > Reach(other)) continue;
                cost += Math.Max(Space(other) - Math.Abs(x - other.Side), 0) * 30;
                // Never through a car that is right beside this one.
                if (Math.Abs(gap) < 5 && x > other.Side != Self.Side > other.Side) cost += 200;
            }
            if (cost < least) (least, best) = (cost, x);
        }
        HeldUpBy = null;
        foreach (Entrant other in Field)
        {
            float gap = other.Distance - s;
            if (other == Self || gap < 3 || gap > Reach(other)) continue;
            // Either there is no way past, or this car is not clear of the other one yet.
            bool closed = Math.Abs(best - other.Side) < Space(other) - 0.25f;
            if (!closed && Math.Abs(Self.Side - other.Side) >= 2) continue;
            limit = Math.Min(limit, Follow(other, gap, closed && other.IsPlayer ? 9 : 6.5f));
            if (closed && other.IsPlayer) HeldUpBy = other;
        }
        Drive(best, limit, (float)delta);
    }

    private float Space(Entrant other) => other.IsPlayer && !Impatient ? Polite : Beside;

    private float Reach(Entrant other) => 14 + Math.Max(Cruise(other.Distance) - other.Car.SpeedMs, 0) * 2;
}
