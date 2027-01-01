using System;
using Godot;

namespace Racing;

/// <summary>
/// An arcade rival. TopSpeed is in km/h, Acceleration in km/h per tick, and HeadStart is how many meters ahead of the
/// front of the grid it waits. Give the fastest rival the longest head start, because they never pass each other.
/// </summary>
public sealed record ArcadePace(float TopSpeed, float Acceleration = 0.1f, float HeadStart = 160)
{
    /// <summary>The same driver at another difficulty.</summary>
    public ArcadePace At(Difficulty difficulty) => this with
    {
        TopSpeed = TopSpeed * difficulty switch { Difficulty.Easy => 0.8f, Difficulty.Medium => 0.9f, _ => 1 },
    };
}

/// <summary>
/// Drives the parent SlideCar by the rules read from Sega Rally 2 (docs/srally2/opponents-and-linked-play.md).
/// It runs on rails: everyone follows one line at a fixed speed, slows a little in sharp bends without braking
/// first, and never looks at the player. It has no steering wheel, so the handling model is left out. The body turns
/// into a bend before the car does, which looks like a slide.
/// </summary>
public partial class ArcadeDriver : ComputerDriver
{
    /// <summary>Meters between the points it follows, as in the arcade game.</summary>
    private const float Waypoint = 10;

    public required ArcadePace Pace { get; init; }

    private float _speed, _travel, _body;

    public override void _Ready() => Reset();

    /// <summary>Arcade rivals have no standing start: they are at full speed from the first tick.</summary>
    public override void Reset()
    {
        _speed = Pace.TopSpeed / 3.6f;
        _travel = _body = HandlingModel.ToRadians(Self.Car.Model.Heading);
    }

    public override void _PhysicsProcess(double delta)
    {
        SlideCar car = Self.Car;
        float s = Self.Distance;
        float corner = Math.Clamp(0.0002f * Point(s - 5 * Waypoint).DistanceSquaredTo(Point(s + 5 * Waypoint)), 0.4f, 1);
        _speed = Math.Min(_speed + Pace.Acceleration / 3.6f, Pace.TopSpeed / 3.6f * corner);
        if (Park is { } park) _speed = Math.Min(_speed, Mathf.Sqrt(2 * 9 * Math.Max(park.Distance - s, 0)));
        // The only thing it does about another rival: it stays behind, a little slower.
        foreach (Entrant e in Field)
            if (e != Self && e.Driver is ArcadeDriver && e.Time == null && e.Distance > s && e.Distance - s < Waypoint && _speed > e.Car.SpeedMs)
                _speed = Math.Max(e.Car.SpeedMs - 1 / 3.6f, 0);
        _travel += Angle(_travel, s + Waypoint) / 12;
        _body += Angle(_body, s + (1 + (int)((corner - 0.4f) * 7)) * Waypoint) / 16;
        car.Rails = (_travel, _body, _speed);
        // The front wheels keep pointing down the road.
        car.Steer = Math.Clamp((_travel - _body) / Mathf.DegToRad(car.VisibleSteerDegrees), -1, 1);
    }

    /// <summary>A place on the line, in the level.</summary>
    private Vector3 Point(float distance) => Line.Level.At(distance, Line.Offset(distance)).Origin;

    /// <summary>How far a direction is from pointing at a place down the road, in radians.</summary>
    private float Angle(float from, float distance)
    {
        Vector3 to = Line.Level.GlobalTransform * Point(distance) - Self.Car.GlobalPosition;
        return Mathf.AngleDifference(from, Mathf.Atan2(to.X, -to.Z));
    }
}
