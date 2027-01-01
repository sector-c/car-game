using System;
using System.Collections.Generic;
using Godot;
using LevelKit;

namespace Racing;

/// <summary>
/// Drives the parent SlideCar along a racing line, steers around other cars, and passes them when there is room.
/// Race adds one to every rival.
/// </summary>
public partial class RivalDriver : Node
{
    /// <summary>Meters between the middles of two cars side by side. A car is 1.8 wide.</summary>
    private const float SideBySide = 2.3f;
    /// <summary>Meters along the road within which two cars are beside each other. A car is 4 long.</summary>
    private const float Beside = 5;

    public required RacingLine Line { get; init; }
    public required RivalPace Pace { get; init; }
    /// <summary>Everyone in the race, this car included.</summary>
    public required IReadOnlyList<Entrant> Field { get; init; }
    public required Entrant Self { get; init; }

    /// <summary>How much harder it drives for AttackSeconds after a slower car held it up, while beside the racing line.</summary>
    private const float Attack = 1.25f, AttackSeconds = 3;

    /// <summary>After the finish: where to stop, and how far right of the middle.</summary>
    public (float Distance, float Right)? Park { get; set; }

    /// <summary>Stays this far right of the middle of the road instead of choosing its own way. Null to choose.</summary>
    public float? Hold { get; set; }

    /// <summary>The car ahead holds this one up.</summary>
    public bool IsHeldUp { get; private set; }

    private float[] _line = null!, _road = null!, _push = null!;
    private float _aside, _wait, _attack;

    public override void _Ready()
    {
        _line = Line.Speeds(Self.Car.Tuning, Pace.TopSpeed / 3.6f, Pace.Commitment, Pace.Braking);
        _road = Line.Speeds(Self.Car.Tuning, Pace.TopSpeed / 3.6f, Pace.Commitment, Pace.Braking, racing: false);
        _push = Line.Speeds(Self.Car.Tuning, Pace.TopSpeed * 1.08f / 3.6f, Math.Min(Pace.Commitment * Attack, 1), Pace.Braking * Attack, racing: false);
        Reset();
        _wait = Pace.Reaction;
    }

    /// <summary>Forgets what it was doing, for a car that was put somewhere else.</summary>
    public void Reset() => _aside = Self.Side - Line.Offset(Self.Distance);

    public override void _PhysicsProcess(double delta)
    {
        SlideCar car = Self.Car;
        if ((_wait -= (float)delta) > 0) return;
        float s = Self.Distance, v = car.SpeedMs, room = Line.Room(s);
        float wanted = Park is { } park ? park.Right - Line.Offset(s) : Hold is { } hold ? Math.Clamp(hold, -room, room) - Line.Offset(s) : Choose(s, room);
        float pace = Math.Min(0.5f + v * 0.15f, 4.5f) * (float)delta;
        _aside = Mathf.MoveToward(_aside, wanted, pace);

        // Steer at a point ahead, by asking for just the turn that leads there.
        float ahead = 5 + v * 0.38f, far = Line.Room(s + ahead);
        float right = Math.Clamp(Line.Offset(s + ahead) + _aside, -far, far);
        Vector3 to = car.ToLocal(Line.Level.ToGlobal(Line.Level.At(s + ahead, right).Origin));
        float turn = 2 * v * to.X / (to.X * to.X + to.Z * to.Z);
        car.Steer = Math.Clamp(SteerFor(car, turn), -1, 1);

        // The line's speed only holds on the line, so a car beside it goes by the bends of the road itself.
        float limit = Math.Min(Cruise(s + v * 0.1f), Behind(s, v));
        _attack = IsHeldUp ? AttackSeconds : _attack - (float)delta;
        if (Park is { } place) limit = Math.Min(limit, Mathf.Sqrt(2 * 9 * Math.Max(place.Distance - s, 0)));
        car.Gas = limit < 0.5f ? 0 : Math.Clamp(0.6f + (limit - v) * 0.5f, 0, 1);
        car.Brake = limit < 0.5f ? 1 : Math.Clamp((v - limit - 0.5f) * 0.5f, 0, 1);
    }

    /// <summary>The speed it would drive at a place with nobody in the way.</summary>
    private float Cruise(float distance)
    {
        float line = RacingLine.Read(_line, distance);
        float road = _attack > 0 ? Math.Max(RacingLine.Read(_push, distance), line) : Math.Min(RacingLine.Read(_road, distance), line);
        return Mathf.Lerp(line, road, Math.Clamp(Math.Abs(_aside) / 2, 0, 1));
    }

    /// <summary>The handling model's own turning rule, solved for the steering wheel. turn is in radians per second.</summary>
    internal static float SteerFor(SlideCar car, float turn)
    {
        HandlingModel m = car.Model;
        CarTuning t = car.Tuning;
        int outside = m.Slide > 0 ? 0 : 1;
        float share = m.Speed / (t.TopSpeed * 0.278f);
        float full = t.Surfaces[(int)car.WheelSurface(outside)].Turn * ((1 - m.Power) * t.TurnOffGas + (1 - share) * t.TurnLowSpeed + t.TurnBase);
        float slide = m.SlideTurn * t.Surfaces[(int)car.WheelSurface(outside + 2)].SlideTurn;
        return (HandlingModel.FromRadians(turn / 60) - slide) / Math.Max(full, 1);
    }

    /// <summary>
    /// Picks how far to drive from the racing line, out of a row of places across the road: near the line, near where
    /// the car already is, and clear of every car it is beside or catching up with.
    /// </summary>
    private float Choose(float s, float room)
    {
        float line = Line.Offset(s), best = _aside, least = float.MaxValue;
        for (float x = -room; x <= room + 0.01f; x += room / 8)
        {
            float cost = Math.Abs(x - line) * 0.5f + Math.Abs(x - line - _aside) * 0.35f;
            foreach (Entrant other in Field)
            {
                if (other == Self) continue;
                float gap = other.Distance - s, closing = Math.Max(Cruise(other.Distance) - other.Car.SpeedMs, 0), reach = 12 + closing * 2;
                if (gap < -Beside || gap > reach) continue;
                float near = gap < Beside ? 1 : 1 - 0.7f * (gap - Beside) / (reach - Beside);
                cost += Math.Max(SideBySide - Math.Abs(x - other.Side), 0) * 6 * near;
                // Never through a car that is right beside this one.
                if (Math.Abs(gap) < Beside && x > other.Side != Self.Side > other.Side) cost += 20;
            }
            if (cost < least) (least, best) = (cost, x - line);
        }
        return best;
    }

    /// <summary>The speed that keeps this car from running into one ahead that it has not steered clear of.</summary>
    private float Behind(float s, float v)
    {
        float limit = float.MaxValue;
        IsHeldUp = false;
        foreach (Entrant other in Field)
        {
            float gap = other.Distance - s;
            if (other == Self || gap <= 1 || gap > 40 || Math.Abs(other.Side - Self.Side) > SideBySide - 0.3f) continue;
            float mine = Math.Max(other.Car.SpeedMs + (gap - 6.5f) * 1.2f, 2);
            if (mine < v + 1) IsHeldUp = true;
            limit = Math.Min(limit, mine);
        }
        return limit;
    }
}
