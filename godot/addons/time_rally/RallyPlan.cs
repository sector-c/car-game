using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using LevelKit;
using Racing;

namespace TimeRally;

/// <summary>
/// Where everything is on a level, in meters along the road, and how long a player gets. It is worked out from the
/// road: jumps on straight bits, speed marks where the road is fast. Change any list before you hand it to TimeRally.
/// </summary>
public sealed class RallyPlan
{
    public const float TrapLength = 80;

    public Difficulty Difficulty { get; }
    /// <summary>Where each ramp begins.</summary>
    public List<float> Jumps { get; } = new();
    /// <summary>Be faster than Kmh here.</summary>
    public List<(float At, float Kmh)> SpeedMarks { get; } = new();
    /// <summary>Stay faster than Kmh for TrapLength meters.</summary>
    public List<(float From, float Kmh)> Traps { get; } = new();
    /// <summary>Where slow cars join the road.</summary>
    public List<float> Traffic { get; } = new();
    /// <summary>A fast car comes up behind the first player to get here.</summary>
    public List<float> FastCars { get; } = new();
    /// <summary>Seconds on the clock at GO, then the seconds each checkpoint adds.</summary>
    public List<float> Clock { get; } = new();

    public RallyPlan(RacingLine line, CarTuning car, Difficulty difficulty)
    {
        Difficulty = difficulty;
        Level level = line.Level;
        // Easy, Medium, Hard.
        float T(float easy, float medium, float hard) => difficulty switch { Difficulty.Easy => easy, Difficulty.Medium => medium, _ => hard };
        float begin = level.DistanceAlong(level.Start.Origin), end = level.FinishAt, length = end - begin;
        float[] par = line.Speeds(car, 47, 0.62f, 12, racing: false);
        float Par(float s) => RacingLine.Read(par, s);
        float Slowest(float from, float to) => Steps(from, to, 4).Min(Par);
        float Turn(float from, float to) => Steps(from, to - 4, 4).Sum(s => level.At(s).Basis.Z.AngleTo(level.At(s + 4).Basis.Z));

        var taken = new List<(float From, float To)>();
        // The best free places for something that is `size` long, best first, none near another of its kind.
        void Pick(int count, float size, float apart, Func<float, float> worth, Action<float> add)
        {
            var chosen = new List<float>();
            foreach (float s in Steps(begin + 90, end - size - 40, 4).Where(s => worth(s) > 0).OrderByDescending(worth))
            {
                if (chosen.Count == count) break;
                if (chosen.Any(c => Math.Abs(c - s) < apart) || taken.Any(t => s < t.To && s + size > t.From)) continue;
                chosen.Add(s);
                taken.Add((s - 15, s + size + 15));
            }
            foreach (float s in chosen.Order()) add(s);
        }

        // A car cannot steer in the air, so a jump needs a straight road from before the ramp to well after it.
        Pick(Math.Max(1, (int)Math.Round(length / 550)), 60, 250, s => Slowest(s - 10, s + 10) < 20 ? 0 : 0.30f - Turn(s - 16, s + 56), Jumps.Add);
        Pick(Math.Max(1, (int)Math.Round(length / 1000)), TrapLength, 400, s => Slowest(s, s + TrapLength), s => Traps.Add((s, Round(Slowest(s, s + TrapLength) * T(0.68f, 0.79f, 0.90f)))));
        Pick(Math.Max(1, (int)Math.Round(length / 450)), 8, 200, Par, s => SpeedMarks.Add((s, Round(Par(s) * T(0.68f, 0.79f, 0.90f)))));

        for (float s = begin + 125; s < end - 130; s += T(95, 82, 70))
            if (!Jumps.Any(j => s > j - 25 && s < j + RallyCourse.RampLength + 10)) Traffic.Add(s);
        for (float s = begin + 330; s < end - 250; s += 620) FastCars.Add(s);

        float from = 0;
        foreach (float to in level.Checkpoints.Append(end))
        {
            float seconds = Steps(Math.Max(from, begin), to, RacingLine.Step).Sum(s => RacingLine.Step / Par(s));
            Clock.Add(MathF.Ceiling(seconds * T(1.35f, 1.14f, 0.96f) + (from == 0 ? 4 : 0)));
            from = to;
        }
    }

    private static float Round(float speed) => MathF.Round(speed * 3.6f / 5) * 5;

    private static IEnumerable<float> Steps(float from, float to, float step)
    {
        for (float s = from; s < to; s += step) yield return s;
    }
}
