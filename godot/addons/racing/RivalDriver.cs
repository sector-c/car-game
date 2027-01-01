using System;
using System.Collections.Generic;
using Godot;

namespace Racing;

/// <summary>
/// The racing driver: drives the parent SlideCar with the same steering, gas and brake as a player. It follows the
/// racing line until someone is in the way. Then, ten times a second, it drives the next six seconds in its head once
/// for every place across the road, with the other cars going on as they do now, and picks the place that gets it
/// furthest without touching anyone. That is how it finds the inside of the next corner, gives up a pass that will
/// not fit, and leaves a car's width to whoever is beside it.
/// </summary>
public partial class RivalDriver : ComputerDriver
{
    /// <summary>A car's length and width with a little air, in meters.</summary>
    private const float Long = 4.7f, Wide = 2.2f;
    /// <summary>The look ahead: seconds per step, and steps. Then ticks between two plans.</summary>
    private const float Step = 0.25f;
    private const int Steps = 24, Replan = 6;
    /// <summary>How much harder it tries beside the racing line, or a pass would never pay.</summary>
    private const float Push = 1.16f;
    /// <summary>Meters another way has to win before it changes its mind, and what the racing line is worth on top.</summary>
    private const float Stick = 0.8f, Home = 0.3f;

    public required RivalPace Pace { get; init; }

    /// <summary>Stays this far right of the middle of the road instead of choosing its own way. Null to choose.</summary>
    public float? Hold { get; set; }

    /// <summary>It has left the racing line to get past someone, or to leave them room.</summary>
    public bool IsOffLine => _lane >= 0;

    private float[] _fast = null!;
    private float[][] _lanes = null!;
    private readonly Dictionary<Entrant, float> _seen = new();
    private readonly List<(float Along, float Side, float Speed)[]> _others = new();
    /// <summary>The place across the road it is going for, one of RacingLine.Lanes, or -1 for the racing line.</summary>
    private int _lane = -1;
    private int _think;
    private float _error, _wait;

    public override void _Ready()
    {
        CarTuning car = Self.Car.Tuning;
        float top = Pace.TopSpeed / 3.6f;
        _fast = Line.Speeds(car, top, Pace.Commitment, Pace.Braking);
        _lanes = new float[RacingLine.Lanes.Length][];
        for (int i = 0; i < _lanes.Length; i++)
            _lanes[i] = Line.LaneSpeeds(car, top * 1.05f, Math.Min(Pace.Commitment * Push, 1), Pace.Braking * Push, i);
        Reset();
        _wait = Pace.Reaction;
    }

    public override void Reset()
    {
        _lane = -1;
        _error = Self.Side - Want(Self.Distance, _lane);
    }

    public override void _PhysicsProcess(double delta)
    {
        SlideCar car = Self.Car;
        if ((_wait -= (float)delta) > 0) return;
        float s = Self.Distance, side = Self.Side, v = car.SpeedMs, room = Line.Room(s), move = Drift(v) * (float)delta;
        if ((Park?.Right ?? Hold) is { } place)
        {
            _lane = -1;
            _error = Mathf.MoveToward(_error, Math.Clamp(place, -room, room) - Want(s, _lane), move);
        }
        else
        {
            if (--_think <= 0) Plan(s, v, side);
            _error = Mathf.MoveToward(_error, 0, move);
        }

        // Steer at a point ahead, by asking for just the turn that leads there, but never into a car beside this one.
        float ahead = 5 + v * 0.38f, far = Line.Room(s + ahead);
        float right = Math.Clamp(Want(s + ahead, _lane) + _error, -far, far), limit = Cruise(s + v * 0.1f, side);
        foreach (Entrant other in Field)
        {
            float gap = other.Distance - s;
            if (other == Self || Math.Abs(gap) > Long + 1) continue;
            float edge = other.Side + Math.Sign(side - other.Side) * Wide;
            right = side > other.Side ? Math.Max(right, Math.Min(edge, far)) : Math.Min(right, Math.Max(edge, -far));
            // No room left there, so back out.
            if (Math.Abs(edge) > far + 0.2f && gap > 0) limit = Math.Min(limit, Math.Max(other.Car.SpeedMs - 2, 3));
        }
        Vector3 to = car.ToLocal(Line.Level.ToGlobal(Line.Level.At(s + ahead, right).Origin));
        car.Steer = Math.Clamp(SteerFor(car, 2 * v * to.X / (to.X * to.X + to.Z * to.Z)), -1, 1);

        limit = Math.Min(limit, Behind(s, side));
        if (Park is { } park) limit = Math.Min(limit, Mathf.Sqrt(2 * 9 * Math.Max(park.Distance - s, 0)));
        car.Gas = limit < 0.5f ? 0 : Math.Clamp(0.6f + (limit - v) * 0.5f, 0, 1);
        car.Brake = limit < 0.5f ? 1 : Math.Clamp((v - limit - 0.5f) * 0.5f, 0, 1);
    }

    /// <summary>Meters per second a car can move across the road at a speed.</summary>
    private static float Drift(float v) => Math.Min(0.5f + v * 0.25f, 4.5f);

    /// <summary>Roughly the meters per second a car gains each second at a speed.</summary>
    private static float Gain(float v) => Math.Max(14 * (1 - v / 74), 2);

    /// <summary>Meters right of the middle: the racing line, or a lane.</summary>
    private float Want(float s, int lane) => lane < 0 ? Line.Offset(s) : RacingLine.Lanes[lane] * Line.Room(s);

    /// <summary>How fast it dares to go at a place on the road.</summary>
    private float Cruise(float s, float side)
    {
        float off = Math.Abs(side - Line.Offset(s)), fast = RacingLine.Read(_fast, s);
        if (off < 0.3f) return fast;
        float t = Math.Clamp((side / Line.Room(s) + 1) * 4, 0, 7.999f);
        int i = (int)t;
        float lane = Mathf.Lerp(RacingLine.Read(_lanes[i], s), RacingLine.Read(_lanes[i + 1], s), t - i);
        return Mathf.Lerp(fast, lane, Math.Clamp((off - 0.3f) / 1.2f, 0, 1));
    }

    /// <summary>Chooses the racing line or a lane for the next moments.</summary>
    private void Plan(float s, float v, float side)
    {
        _think = Replan;
        _others.Clear();
        foreach (Entrant e in Field)
        {
            if (e == Self || e.Time != null) continue;
            // How fast that driver goes, compared with this one in the same place. Learned by watching.
            float now = Math.Clamp(e.Car.SpeedMs / RacingLine.Read(_fast, e.Distance), 0.1f, 1.3f);
            float pace = _seen[e] = Mathf.Lerp(_seen.GetValueOrDefault(e, now), now, 0.06f), gap = e.Distance - s;
            if (gap > -Long - 1 && gap < 15 + v * 1.6f) _others.Add(Foresee(e, pace, Math.Abs(gap) < Long + 2));
        }
        int best = -1;
        float most = float.MinValue;
        for (int lane = -1; _others.Count > 0 && lane < _lanes.Length; lane++)
        {
            float score = Imagine(lane, s, v, side) + (lane == _lane ? Stick : 0) + (lane < 0 ? Home : 0);
            if (score > most) (most, best) = (score, lane);
        }
        if (best == _lane) return;
        _lane = best;
        _error = side - Want(s, best);
    }

    /// <summary>Where another car will be at each step, if it goes on as it does now.</summary>
    private (float, float, float)[] Foresee(Entrant e, float pace, bool beside)
    {
        var path = new (float, float, float)[Steps];
        float s = e.Distance, v = e.Car.SpeedMs, share = e.Side / Line.Room(s), aside = e.Side - Line.Offset(s);
        for (int k = 0; k < Steps; k++)
        {
            v = Math.Clamp(RacingLine.Read(_fast, s) * pace, v - 20 * Step, v + Gain(v) * Step);
            s += v * Step;
            path[k] = (s, beside ? share * Line.Room(s) : Line.Offset(s) + aside * (1 - (float)k / Steps), v);
        }
        return path;
    }

    /// <summary>How far this car gets in one lane, less what it costs to touch someone.</summary>
    private float Imagine(int lane, float s, float v, float side)
    {
        float cost = 0;
        for (int k = 0; k < Steps; k++)
        {
            side = Mathf.MoveToward(side, Want(s, lane), Drift(v) * Step);
            float limit = Cruise(s, side);
            foreach (var path in _others)
            {
                (float along, float where, float speed) = path[k];
                float gap = along - s - v * Step, apart = Math.Abs(where - side);
                if (apart >= Wide) continue;
                if (Math.Abs(gap) < Long) cost += (Wide - apart) * (3 - k / 12f);
                if (gap > 0 && gap < Long + 2 + Math.Max(v - speed, 0) * 0.7f) limit = Math.Min(limit, speed + (gap - Long - 0.8f) * 1.2f);
            }
            v = Math.Clamp(Math.Max(limit, 0), v - 22 * Step, v + Gain(v) * Step);
            s += v * Step;
        }
        return s - cost;
    }

    /// <summary>The speed that keeps it from running into a car it has not steered clear of.</summary>
    private float Behind(float s, float side)
    {
        float limit = float.MaxValue;
        foreach (Entrant other in Field)
        {
            float gap = other.Distance - s;
            if (other == Self || gap <= 1 || gap > 40 || Math.Abs(other.Side - side) > Wide - 0.1f) continue;
            limit = Math.Min(limit, Math.Max(other.Car.SpeedMs + (gap - Long - 0.8f) * 1.2f, 3));
        }
        return limit;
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
}
