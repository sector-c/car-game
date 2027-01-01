using System.Collections.Generic;
using Godot;

namespace Racing;

/// <summary>What every kind of computer driver has in common. Race adds one to each rival.</summary>
public abstract partial class ComputerDriver : Node
{
    public required RacingLine Line { get; init; }
    /// <summary>Everyone in the race, this car included.</summary>
    public required IReadOnlyList<Entrant> Field { get; init; }
    public required Entrant Self { get; init; }

    /// <summary>After the finish: where to stop, and how far right of the middle.</summary>
    public (float Distance, float Right)? Park { get; set; }

    /// <summary>Forgets what it was doing, for a car that was put somewhere else.</summary>
    public abstract void Reset();
}
