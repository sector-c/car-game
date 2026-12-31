using Godot;

/// <summary>The surface numbers, in the order CarTuning.Surfaces lists them.</summary>
public enum Surface
{
    Tarmac, Tarmac2, Gravel, Gravel2, Water, Water2, Dirt, Dirt2, Tunnel, Tunnel2,
    Snow, Snow2, Wet, Wet2,
}

/// <summary>How one car behaves on one surface.</summary>
[GlobalClass]
public partial class SurfaceTuning : Resource
{
    /// <summary>Steering strength.</summary>
    [Export] public float Turn = 170;
    /// <summary>How fast steering builds a slide.</summary>
    [Export] public float SlideBuild = 180;
    /// <summary>How much the gas stops a slide from recovering, 0 to 1.</summary>
    [Export] public float SlideHold = 0.3f;
    /// <summary>How much a slide turns the car.</summary>
    [Export] public float SlideTurn = 0.04f;
    /// <summary>Slides smaller than ten times this always recover at full rate.</summary>
    [Export] public float SlideFloor = 400;
    /// <summary>How much the handbrake turns the car.</summary>
    [Export] public float HandbrakeTurn = 100;
    /// <summary>Speed lost per tick, in m/s.</summary>
    [Export] public float Drag;
    /// <summary>How long wheelspin lasts, for neutral and gears 1 to 4. Higher lasts longer.</summary>
    [Export] public float[] Wheelspin = { 0, 0.04f, 0.03f, 0.01f, 0.0002f };
}
