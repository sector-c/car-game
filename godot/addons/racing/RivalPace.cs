namespace Racing;

public enum Difficulty { Easy, Medium, Hard }

/// <summary>Racing rivals start on the grid and overtake. Arcade rivals are spread down the road and follow one line, as in Sega Rally 2.</summary>
public enum RivalStyle { Racing, Arcade }

/// <summary>
/// How fast a racing driver is. As in the arcade game it is fixed for the whole race: nobody speeds up or waits
/// because of where you are. TopSpeed is in km/h. Commitment is the share of the car's turning used in bends, 0 to 1.
/// Braking is in m/s², and Reaction is the seconds between GO and the gas.
/// </summary>
public sealed record RivalPace(float TopSpeed, float Commitment, float Braking, float Reaction)
{
    /// <summary>The same driver at another difficulty. Change these numbers to make the whole race easier or harder.</summary>
    public RivalPace At(Difficulty difficulty) => difficulty switch
    {
        Difficulty.Easy => new(TopSpeed * 0.82f, Commitment * 0.66f, Braking * 0.7f, Reaction + 0.35f),
        Difficulty.Medium => new(TopSpeed * 0.91f, Commitment * 0.81f, Braking * 0.85f, Reaction + 0.15f),
        _ => this,
    };
}
