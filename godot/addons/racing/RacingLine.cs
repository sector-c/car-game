using System;
using Godot;
using LevelKit;

namespace Racing;

/// <summary>
/// The fastest way down a level's road: wide into a bend, close to its inside, wide out again. It also works out how
/// fast a car can take every meter of it, by asking the handling model how sharply the car can turn.
/// </summary>
public sealed class RacingLine
{
    public const float Step = 4;
    /// <summary>How close the middle of a car may come to the edge of the road, in meters.</summary>
    public const float Margin = 1.25f;

    /// <summary>Places across the road a driver can hold, as shares of Room. Left is minus.</summary>
    public static readonly float[] Lanes = { -1, -0.75f, -0.5f, -0.25f, 0, 0.25f, 0.5f, 0.75f, 1 };

    public readonly Level Level;
    private readonly float[] _offset, _lineBend;
    private readonly float[][] _laneBend;
    private readonly Surface[] _surface;

    public RacingLine(Level level)
    {
        Level = level;
        int n = (int)(level.Length / Step) + 1;
        _offset = new float[n];
        _surface = new Surface[n];
        var middle = new Vector3[n];
        var right = new Vector3[n];
        var room = new float[n];
        for (int i = 0; i < n; i++)
        {
            Transform3D at = level.At(i * Step);
            (middle[i], right[i]) = (Flat(at.Origin), at.Basis.X);
            room[i] = Room(i * Step);
            _surface[i] = Enum.TryParse(level.SurfaceAt(i * Step), out Surface s) ? s : Surface.Tarmac;
        }
        // Each point in turn moves sideways to where the line around it bends least.
        for (int pass = 0; pass < 1500; pass++)
            for (int i = 2; i < n - 2; i++)
            {
                Vector3 want = ((Place(i - 1) + Place(i + 1)) * 4 - Place(i - 2) - Place(i + 2)) / 6;
                _offset[i] = Math.Clamp((want - middle[i]).Dot(right[i]), -room[i], room[i]);
            }
        _lineBend = Bends(Place);
        _laneBend = Array.ConvertAll(Lanes, share => Bends(i => middle[i] + right[i] * share * room[i]));

        Vector3 Place(int i) => middle[i] + right[i] * _offset[i];

        float[] Bends(Func<int, Vector3> place)
        {
            var bend = new float[n];
            for (int i = 2; i < n - 2; i++)
            {
                Vector3 a = place(i) - place(i - 2), b = place(i + 2) - place(i);
                bend[i] = a.AngleTo(b) / ((a.Length() + b.Length()) / 2);
            }
            return bend;
        }
    }

    /// <summary>Meters to the right of the middle of the road.</summary>
    public float Offset(float distance) => Read(_offset, distance);

    /// <summary>How far from the middle of the road a car can drive.</summary>
    public float Room(float distance) => Level.WidthAt(distance) / 2 - Margin;

    /// <summary>
    /// Top speed in m/s at every step of the road. commitment is the share of the car's turning it uses in a bend,
    /// braking is in m/s². With racing false it is the speed for following the middle of the road instead of the line.
    /// </summary>
    public float[] Speeds(CarTuning car, float top, float commitment, float braking, bool racing = true) =>
        Speeds(car, top, commitment, braking, racing ? _lineBend : _laneBend[Lanes.Length / 2]);

    /// <summary>The same for staying at one place across the road, an index into Lanes.</summary>
    public float[] LaneSpeeds(CarTuning car, float top, float commitment, float braking, int lane) => Speeds(car, top, commitment, braking, _laneBend[lane]);

    private float[] Speeds(CarTuning car, float top, float commitment, float braking, float[] bend)
    {
        float[] speed = new float[bend.Length];
        float fastest = car.TopSpeed * 0.278f;
        for (int i = 0; i < speed.Length; i++)
        {
            // The car turns less the faster it goes. This is the speed at which the turn it has left just fits the bend.
            float turn = commitment * HandlingModel.ToRadians(car.Surfaces[(int)_surface[i]].Turn) * 60;
            speed[i] = Math.Min(top, turn * (car.TurnBase + car.TurnLowSpeed) / (bend[i] + turn * car.TurnLowSpeed / fastest));
        }
        for (int i = speed.Length - 2; i >= 0; i--)
            speed[i] = Math.Min(speed[i], Mathf.Sqrt(speed[i + 1] * speed[i + 1] + 2 * braking * Step));
        return speed;
    }

    public static float Read(float[] values, float distance)
    {
        float t = Math.Clamp(distance / Step, 0, values.Length - 1.001f);
        return Mathf.Lerp(values[(int)t], values[(int)t + 1], t - (int)t);
    }

    private static Vector3 Flat(Vector3 v) => new(v.X, 0, v.Z);
}
