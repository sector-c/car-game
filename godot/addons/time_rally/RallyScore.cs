using System;
using System.Collections.Generic;

namespace TimeRally;

public enum Bonus { Overtake, Jump, Speed, SpeedTrap, Drift, GiveWay }

/// <summary>One player's points. Every bonus is worth more than the one before it, until the combo breaks.</summary>
public sealed class RallyScore
{
    public const int HighestCombo = 20;

    public int Total => (int)_total;
    /// <summary>What the next points are multiplied by, from 1.</summary>
    public int Combo { get; private set; } = 1;
    public int BestCombo { get; private set; } = 1;
    public int Count(Bonus bonus) => _counts.GetValueOrDefault(bonus);

    private readonly Dictionary<Bonus, int> _counts = new();
    private double _total;

    /// <summary>A bonus. Returns the points it brought.</summary>
    public int Add(Bonus bonus, float points)
    {
        int got = (int)Math.Round(points / 10) * 10 * Combo;
        _total += got;
        _counts[bonus] = Count(bonus) + 1;
        Raise(Combo + 1);
        return got;
    }

    /// <summary>A point for every meter driven, times the combo.</summary>
    public void Drive(float meters) => _total += meters * Combo;

    /// <summary>Points that the combo does not multiply, such as those for time left.</summary>
    public void AddPlain(int points) => _total += points;

    public void Raise(int combo)
    {
        Combo = Math.Clamp(combo, Combo, HighestCombo);
        BestCombo = Math.Max(BestCombo, Combo);
    }

    public void Break() => Combo = 1;
}
