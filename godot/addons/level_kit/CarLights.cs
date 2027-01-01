using Godot;

namespace LevelKit;

/// <summary>Headlights and tail glow for night levels. Put it under the car's Body, so the beams turn with the car.</summary>
[GlobalClass]
public partial class CarLights : Node3D
{
    /// <summary>Half the distance between the lamps, their height, and how far ahead of the middle they sit.</summary>
    [Export] public Vector3 Lamp { get; set; } = new(0.6f, 0.65f, 2.05f);
    [Export] public float Range { get; set; } = 70;
    [Export] public float Energy { get; set; } = 30;

    /// <summary>Glowing boxes for the lamps. Turn off for a car model that has its own, such as CarVisual.</summary>
    [Export] public bool ShowLenses { get; set; } = true;

    public override void _Ready()
    {
        for (int side = -1; side <= 1; side += 2)
        {
            var beam = new SpotLight3D
            {
                Position = new Vector3(Lamp.X * side, Lamp.Y, -Lamp.Z), RotationDegrees = new Vector3(-2.2f, -3 * side, 0),
                LightColor = new Color(1, 0.96f, 0.86f), LightEnergy = Energy, SpotRange = Range, SpotAngle = 27,
                SpotAngleAttenuation = 1.4f, SpotAttenuation = 1.1f,
            };
            AddChild(beam);
            if (!ShowLenses) continue;
            AddChild(Lens(new Vector3(Lamp.X * side, Lamp.Y, -Lamp.Z), new Color(1, 0.97f, 0.88f), 4));
            AddChild(Lens(new Vector3(Lamp.X * side, Lamp.Y, Lamp.Z - 0.02f), new Color(1, 0.05f, 0.03f), 2));
        }
        AddChild(new OmniLight3D { Position = new Vector3(0, Lamp.Y, Lamp.Z + 0.5f), LightColor = new Color(1, 0.1f, 0.05f), LightEnergy = 0.18f, LightSpecular = 0, OmniRange = 3.5f });
    }

    private static MeshInstance3D Lens(Vector3 at, Color color, float energy) => new()
    {
        Position = at,
        Mesh = new BoxMesh { Size = new Vector3(0.3f, 0.12f, 0.06f), Material = new StandardMaterial3D { AlbedoColor = color, EmissionEnabled = true, Emission = color, EmissionEnergyMultiplier = energy } },
    };
}
