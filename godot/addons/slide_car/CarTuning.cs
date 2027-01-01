using Godot;

/// <summary>
/// Every number that makes one car feel different from another. Angles are 65536 to a full turn,
/// so 182 is one degree. Rates are per tick, at 60 ticks a second.
/// </summary>
[GlobalClass]
public partial class CarTuning : Resource
{
    /// <summary>In km/h. Real top speed is about 5% lower.</summary>
    [Export] public float TopSpeed = 265;

    [ExportGroup("Turning")]
    [Export] public float TurnOffGas = 0.55f;
    [Export] public float TurnLowSpeed = 1.05f;
    [Export] public float TurnBase = 0.25f;
    /// <summary>Limits turning near top speed.</summary>
    [Export] public float TurnLimit = 100000;
    /// <summary>The gas weakens the handbrake. Off for the front-wheel-drive preset.</summary>
    [Export] public bool GasWeakensHandbrake = true;

    [ExportGroup("Sliding")]
    [Export] public float MaxSlide = 8192;
    [Export] public float SlideRecovery = 50;
    [Export] public float SlideRecoveryLimit = 25000;
    /// <summary>How fast the brake pedal builds a slide.</summary>
    [Export] public float BrakeSlide = 5;
    /// <summary>How fast the drawn car follows the slide angle.</summary>
    [Export] public float BodyFollow = 0.11f;
    [Export] public float SlideTurnFollow = 0.04f;

    [ExportGroup("Speed lost")]
    [Export] public float BrakeAutomatic = 0.561f;
    [Export] public float BrakeManual = 0.33f;
    [Export] public float HandbrakeLoss = 0.1f;
    [Export] public float SteerLoss = 0.001f;
    [Export] public float LostTurnLoss = 0.1f;
    [Export] public float SlideLoss = 2e-6f;
    [Export] public float WallLoss = 1.5f;
    [Export] public float CarLoss = 0.2f;

    [ExportGroup("Hits between cars")]
    /// <summary>Share of the overlap added to the push each tick. Arcade rivals use 0.2.</summary>
    [Export] public float HitPush = 0.1f;
    /// <summary>Share of the push left after each tick. Arcade rivals use 0.4.</summary>
    [Export] public float HitFade = 0.8f;

    [ExportGroup("Gears")]
    /// <summary>For neutral and gears 1 to 4: how fast the car notices the gas pedal.</summary>
    [Export] public float[] GasFollow = { 0.2f, 0.2f, 0.1f, 0.03f, 0.01f };
    /// <summary>Share of top speed each gear reaches.</summary>
    [Export] public float[] GearReach = { 0, 0.5f, 0.65f, 0.85f, 1 };
    /// <summary>The automatic shifts up at this share of a gear's reach.</summary>
    [Export] public float ShiftPoint = 0.78f;
    /// <summary>Higher accelerates more slowly.</summary>
    [Export] public float[] SpeedUpInertia = { 16, 32, 48, 75, 250 };
    /// <summary>Higher coasts for longer.</summary>
    [Export] public float[] SlowDownInertia = { 32, 48, 64, 256, 512 };

    [ExportGroup("Surfaces")]
    /// <summary>One entry per value of the Surface enum, in that order.</summary>
    [Export] public Godot.Collections.Array<SurfaceTuning> Surfaces = new();
}
