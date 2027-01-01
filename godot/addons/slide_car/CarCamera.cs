using System;
using Godot;

/// <summary>
/// The two cameras of the arcade game: behind the car, and from the driver's seat. Set Car and it follows by itself.
/// The one behind turns with the body of the car, not with the way it travels, but slowly. So a slide first shows
/// the side of the car, and then the view swings in to where the nose points.
/// </summary>
[GlobalClass]
public partial class CarCamera : Camera3D
{
    /// <summary>How much of the way to the car's direction the camera turns each tick.</summary>
    private const float Follow = 1 / 16f;

    public SlideCar? Car { get; set; }
    /// <summary>From the driver's seat. The camera then does not see its own car.</summary>
    [Export] public bool InCar { get; set; }
    /// <summary>Turn this off to place the camera yourself.</summary>
    [Export] public bool Following { get; set; } = true;
    /// <summary>From the point above the car that it looks at, in meters.</summary>
    [Export] public float Behind { get; set; } = 5;
    [Export] public float Above { get; set; } = 0.5f;
    /// <summary>How far over the ground that point is. 0.6 over the car's middle in the arcade game.</summary>
    [Export] public float LookHeight { get; set; } = 1.23f;
    [Export] public float DownDegrees { get; set; } = 5;
    /// <summary>The driver's eyes, seen from the car's origin on the ground.</summary>
    [Export] public Vector3 Seat { get; set; } = new(0, 1.38f, -0.2f);
    [Export] public float ChaseFov { get; set; } = 63.3f;
    [Export] public float SeatFov { get; set; } = 50.6f;
    /// <summary>The render layer, 1 to 20, that the car moves to while this camera sits in it. Each player needs another one.</summary>
    [Export] public int HidingLayer { get; set; } = 15;

    private SlideCar? _was;
    private Node3D? _hidden;
    private Vector3 _at;
    private float _yaw, _inside;

    public override void _Ready() => ProcessPhysicsPriority = 100;       // after the cars have moved

    public override void _ExitTree() => Hide(null);

    public override void _PhysicsProcess(double delta)
    {
        if (Car == null || !IsInstanceValid(Car) || !Car.IsInsideTree()) { _was = null; return; }
        Vector3 at = Car.GlobalPosition;
        if (Car != _was || !Following || at.DistanceTo(_at) > 3)          // a new car, or it was put somewhere else
        {
            _yaw = Car.BodyYaw;
            if (Car != _was) _inside = InCar ? 1 : 0;
            _was = Car;
        }
        _at = at;
        if (!Following) { Hide(null); return; }

        _yaw += Mathf.AngleDifference(_yaw, Car.BodyYaw) * Follow;
        _inside = Mathf.Lerp(InCar ? 1 : 0, _inside, 0.9f);
        if (Math.Abs(_inside - Mathf.Round(_inside)) < 0.002f) _inside = Mathf.Round(_inside);
        var turn = Basis.FromEuler(new Vector3(Car.BodyPitch / 2 - Mathf.DegToRad(DownDegrees), -_yaw, 0));
        var chase = new Transform3D(turn, at + Vector3.Up * LookHeight + turn * new Vector3(0, Above, Behind));
        Transform3D body = Car.BodyTransform();
        GlobalTransform = chase.InterpolateWith(body * new Transform3D(Basis.Identity, Seat), _inside);
        Fov = Mathf.Lerp(ChaseFov, SeatFov, _inside);
        Hide(_inside > 0.5f ? Car : null);
    }

    /// <summary>Moves a car to a layer that only the other cameras see, and the last one back.</summary>
    private void Hide(Node3D? car)
    {
        if (car == _hidden) return;
        uint layer = 1u << (HidingLayer - 1);
        if (_hidden != null && IsInstanceValid(_hidden)) Move(_hidden, layer, 1);
        if (car != null) Move(car, 1, layer);
        CullMask = car == null ? CullMask | layer : CullMask & ~layer;
        _hidden = car;

        static void Move(Node from, uint was, uint to)
        {
            foreach (Node child in from.GetChildren())
            {
                // Lamps stay, or the headlights would go out.
                if (child is GeometryInstance3D part && part.Layers == was) part.Layers = to;
                Move(child, was, to);
            }
        }
    }
}
