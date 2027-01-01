using Godot;

/// <summary>Placeholder wheels that show steering, spin and suspension travel.</summary>
public partial class DemoWheels : Node3D
{
    public SlideCar Car = null!;
    private readonly Node3D[] _wheels = new Node3D[4];
    private readonly float[] _spin = new float[4];
    private readonly CylinderMesh[] _tires = new CylinderMesh[4];

    public override void _Ready()
    {
        for (int i = 0; i < 4; i++)
        {
            _wheels[i] = new Node3D();
            var tire = new MeshInstance3D
            {
                Mesh = new CylinderMesh
                {
                    TopRadius = Car.WheelRadius, BottomRadius = Car.WheelRadius, Height = 0.22f, RadialSegments = 10,
                    Material = new StandardMaterial3D { AlbedoColor = new Color("111111") },
                },
                RotationDegrees = new Vector3(0, 0, 90),
            };
            _tires[i] = (CylinderMesh)tire.Mesh;
            _wheels[i].AddChild(tire);
            AddChild(_wheels[i]);
        }
    }

    public override void _PhysicsProcess(double delta)
    {
        for (int i = 0; i < 4; i++)
        {
            if (_tires[i].TopRadius != Car.WheelRadius)
            {
                _tires[i].TopRadius = Car.WheelRadius;
                _tires[i].BottomRadius = Car.WheelRadius;
            }
            _spin[i] = Mathf.Wrap(_spin[i] + Car.WheelSpinRate(i) * (float)delta, 0, Mathf.Tau);
            _wheels[i].Position = new Vector3(
                i % 2 == 0 ? -Car.WheelOffset.X : Car.WheelOffset.X,
                Car.WheelRadius + Car.WheelTravel(i),
                i < 2 ? -Car.WheelOffset.Y : Car.WheelOffset.Y);
            _wheels[i].Basis = new Basis(Vector3.Up, i < 2 ? -Car.SteerAngle : 0) * new Basis(Vector3.Right, -_spin[i]);
        }
    }
}
