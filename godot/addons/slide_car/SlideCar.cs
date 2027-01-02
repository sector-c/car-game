using System;
using System.Collections.Generic;
using Godot;

/// <summary>
/// A drivable car. The origin sits on the ground halfway between the axles and forward is -Z.
/// The node itself points where the car is travelling. The child node Body is what you see: it
/// turns by the slide angle, leans and bounces. Put the car model under Body.
/// Other scripts drive it by setting Steer, Gas, Brake, Handbrake and ManualGear.
/// </summary>
[GlobalClass]
public partial class SlideCar : CharacterBody3D
{
    // Body motion, in meters and ticks, from the arcade game.
    private const float Gravity = 0.004446924f;
    private const float Spring = 8.893848f;
    private const float BumpStop = 500;
    private const float Damper = 15;
    private const float Travel = 0.2f;
    private const float RestTravel = 0.125f;
    private const float Lift = 0.001f;
    private const float PitchGain = 0.001f;
    private const float RollGain = 0.002f;

    [Export] public CarTuning Tuning { get; set; } = null!;
    /// <summary>What the wheels can drive on.</summary>
    [Export(PropertyHint.Layers3DPhysics)] public uint GroundMask { get; set; } = 1;
    /// <summary>Half the distance between left and right wheels, then half the wheelbase.</summary>
    [Export] public Vector2 WheelOffset { get; set; } = new(0.85f, 1.3f);
    [Export] public float WheelRadius { get; set; } = 0.3f;
    /// <summary>How far the front wheels appear to turn, in degrees.</summary>
    [Export] public float VisibleSteerDegrees { get; set; } = 32;

    public float Steer { get; set; }
    public float Gas { get; set; }
    public float Brake { get; set; }
    public bool Handbrake { get; set; }
    public bool Boost { get; set; }
    /// <summary>0 for automatic, otherwise 1 to 4.</summary>
    public int ManualGear { get; set; }

    public HandlingModel Model { get; private set; } = null!;
    public DriverSfSpec? DriverSfVehicle { get; set; }
    public DriverSfSimulation? DriverSfModel { get; private set; }
    public bool DriverSfAssist { get; set; } = true;
    public bool DriverSfAdvanced { get; set; }
    [Export] public bool DriverSfUseArcadeGovernor { get; set; }
    public DriverSfRide? DriverSfRideModel { get; private set; }
    private readonly float[] _roadHeight = new float[4];
    public bool DriverSfReverse { get; set; }
    public float SpeedMs => Model.Speed;
    public float Rpm => Model.Rpm;
    public int Gear => Model.Gear;
    /// <summary>In radians. Positive in a right-hand slide.</summary>
    public float SlideAngle => HandlingModel.ToRadians(Model.VisibleSlide);
    /// <summary>In radians. Positive to the right.</summary>
    public float SteerAngle => DriverSfModel?.WheelAngle ?? (Steer * Mathf.DegToRad(VisibleSteerDegrees));
    public bool IsBraking => Brake > 0.2f;
    public bool IsHandbrakeOn => Handbrake;
    public bool IsAirborne { get; private set; }

    /// <summary>How far another car reaches into this one, pointing away from it. Null if none does.</summary>
    public Vector3? Contact { get; internal set; }

    private readonly float[] _travel = new float[4];
    private readonly float[] _compression = new float[4];
    private readonly bool[] _grounded = new bool[4];
    private readonly int[] _surface = new int[4];
    private readonly PhysicsRayQueryParameters3D _ray = new();
    private readonly List<(CollisionShape3D Shape, Transform3D Placed)> _shapes = new();
    private Node3D? _body;
    private Vector3 _shove;
    private float _wallPush;
    private float _rise, _pitch, _roll, _pitchRate, _rollRate;

    /// <summary>Wheel order for all wheel values: front left, front right, rear left, rear right.</summary>
    public Surface WheelSurface(int wheel) => (Surface)_surface[wheel];

    /// <summary>How far a wheel sits above its resting place in the body, in meters.</summary>
    public float WheelTravel(int wheel) => DriverSfRideModel?.Deflection[wheel] ?? (_travel[wheel] - RestTravel);

    /// <summary>In radians per second, positive when rolling forward.</summary>
    public float WheelSpinRate(int wheel) =>
        DriverSfModel?.Omega[wheel] ?? (wheel >= 2 && Handbrake ? 0 : Model.Speed / WheelRadius);

    public override void _EnterTree() => CarContact.Add(this);

    public override void _ExitTree() => CarContact.Remove(this);

    /// <summary>The first box-shaped collision shape. Other cars hit that.</summary>
    internal bool HitBox(out Transform3D placed, out Vector3 half)
    {
        foreach ((CollisionShape3D shape, _) in _shapes)
        {
            if (shape.Disabled || shape.Shape is not BoxShape3D box) continue;
            placed = shape.GlobalTransform;
            half = box.Size / 2;
            return true;
        }
        placed = default;
        half = default;
        return false;
    }

    public override void _Ready()
    {
        if (Tuning == null || Tuning.Surfaces.Count < Enum.GetValues<Surface>().Length)
        {
            GD.PushError($"{Name}: set Tuning to a CarTuning with one entry per surface.");
            Tuning ??= new CarTuning();
            while (Tuning.Surfaces.Count < Enum.GetValues<Surface>().Length)
                Tuning.Surfaces.Add(new SurfaceTuning());
        }
        if (Engine.PhysicsTicksPerSecond != 60)
            GD.PushWarning("SlideCar needs Physics > Common > Physics Ticks per Second set to 60.");
        Model = new HandlingModel(Tuning);
        _body = GetNodeOrNull<Node3D>("Body");
        _ray.Exclude = new Godot.Collections.Array<Rid> { GetRid() };
        MotionMode = MotionModeEnum.Floating;
        foreach (Node child in GetChildren())
            if (child is CollisionShape3D shape) _shapes.Add((shape, shape.Transform));
        Place(GlobalTransform);
    }

    /// <summary>Puts the car somewhere, standing still. Its -Z axis becomes the travel direction.</summary>
    public void Place(Transform3D where)
    {
        Vector3 forward = -where.Basis.Z;
        Model = new HandlingModel(Tuning)
        {
            Heading = HandlingModel.FromRadians(Mathf.Atan2(forward.X, -forward.Z)),
        };
        DriverSfModel = DriverSfVehicle is { } profile ? new DriverSfSimulation(profile) { Advanced = DriverSfAdvanced, UseArcadeGovernor = DriverSfUseArcadeGovernor } : null;
        DriverSfRideModel = DriverSfAdvanced && DriverSfVehicle is { } rideProfile ? new DriverSfRide(rideProfile, where.Origin.Y) : null;
        if (DriverSfVehicle is { } spec)
        {
            WheelRadius = spec.WheelRadius;
            WheelOffset = new Vector2(spec.Track * .5f, spec.Wheelbase * .5f);
        }
        DriverSfReverse = false;
        Array.Clear(_grounded, 0, _grounded.Length);
        _rise = _pitch = _roll = _pitchRate = _rollRate = _wallPush = 0;
        _shove = Vector3.Zero;
        Contact = null;
        IsAirborne = false;
        Array.Fill(_travel, RestTravel);
        GlobalPosition = where.Origin;
        Pose();
    }

    /// <summary>Pushes the car sideways without turning it, as a hit does. In meters per tick.</summary>
    public void Shove(Vector3 push) => _shove += new Vector3(push.X, 0, push.Z);

    /// <summary>
    /// Says what a wheel is standing on. By default this reads a "surface" metadata entry on the
    /// ground's collider, either a Surface name or its number. Override it for terrain or tile maps.
    /// </summary>
    protected virtual Surface ReadSurface(GodotObject ground, Vector3 point)
    {
        if (!ground.HasMeta("surface")) return Surface.Tarmac;
        Variant value = ground.GetMeta("surface");
        if (value.VariantType == Variant.Type.Int) return (Surface)Math.Clamp(value.AsInt32(), 0, 13);
        return Enum.TryParse(value.AsString(), true, out Surface surface) ? surface : Surface.Tarmac;
    }

    public override void _PhysicsProcess(double delta)
    {
        CarContact.Update();
        _shove *= Tuning.HitFade;
        if (Contact is Vector3 contact) Shove(contact * Tuning.HitPush);
        if (DriverSfRideModel != null) UpdateAdvancedBody((float)delta); else UpdateBody();
        var input = new HandlingInput
        {
            Steer = Steer, Gas = Gas, Brake = Brake, Handbrake = Handbrake, Boost = Boost, ManualGear = ManualGear,
            FrontLeft = _surface[0], FrontRight = _surface[1],
            RearLeft = _surface[2], RearRight = _surface[3],
            Airborne = IsAirborne, WallPush = _wallPush,
            CarPush = Math.Abs(_shove.X) + Math.Abs(_shove.Z),
        };
        if (DriverSfModel is { } dsf)
        {
            dsf.Assist = DriverSfAssist;
            dsf.UseArcadeGovernor = DriverSfUseArcadeGovernor;
            dsf.Reverse = DriverSfReverse;
            dsf.Step(Model, input, _grounded, _surface, (float)delta, DriverSfRideModel?.Load);
        }
        else Model.Step(input);
        float heading = HandlingModel.ToRadians(Model.Heading);
        var forward = new Vector3(Mathf.Sin(heading), 0, -Mathf.Cos(heading));
        Pose();
        Move(forward * (Model.Speed / 60) + _shove);
        // Lets other nodes read Velocity as usual. It does not drive the car.
        Velocity = forward * Model.Speed + Vector3.Up * (_rise * 60);
    }

    /// <summary>Moves flat along the ground plane. Walls hold it back but never turn it.</summary>
    private void Move(Vector3 motion)
    {
        _wallPush = 0;
        for (int i = 0; i < 4 && motion.LengthSquared() > 1e-10f; i++)
        {
            using KinematicCollision3D? hit = MoveAndCollide(motion);
            if (hit == null) return;
            Vector3 rest = hit.GetRemainder();
            Vector3 normal = hit.GetNormal();
            normal.Y = 0;
            // The road itself is the suspension's job, so pass over it.
            if (hit.GetNormal().Y > 0.7f || normal.LengthSquared() < 1e-6f)
            {
                GlobalPosition += new Vector3(rest.X, 0, rest.Z);
                return;
            }
            normal = normal.Normalized();
            float blocked = Math.Max(-rest.Dot(normal), 0);
            _wallPush += blocked;
            motion = rest + normal * blocked;
            motion.Y = 0;
        }
    }

    /// <summary>V2: sample four ground heights, solve coupled sprung body, and pass loads to tyres.</summary>
    private void UpdateAdvancedBody(float delta)
    {
        var ride = DriverSfRideModel!;
        var space = GetWorld3D().DirectSpaceState;
        var heading = HandlingModel.ToRadians(Model.Heading + Model.VisibleSlide);
        var bodyBasis = new Basis(Vector3.Up, -heading);
        for(int i=0;i<4;i++)
        {
            float x = i%2==0 ? -WheelOffset.X : WheelOffset.X;
            float z = i<2 ? -WheelOffset.Y : WheelOffset.Y;
            var foot = GlobalPosition + bodyBasis * new Vector3(x,0,z);
            _ray.From = foot + Vector3.Up*1.2f;
            _ray.To = foot + Vector3.Down*2;
            _ray.CollisionMask=GroundMask;
            using Godot.Collections.Dictionary hit=space.IntersectRay(_ray);
            _roadHeight[i]=float.NaN;
            if(hit.Count>0 && hit["normal"].AsVector3().Y>.5f)
            {
                var point=hit["position"].AsVector3();
                _roadHeight[i]=point.Y;
                _surface[i]=(int)ReadSurface(hit["collider"].AsGodotObject(),point);
            }
        }
        ride.Step(_roadHeight, DriverSfModel!.LongitudinalG, DriverSfModel.LateralG, delta);
        for(int i=0;i<4;i++){_grounded[i]=ride.Contact[i];_travel[i]=RestTravel+ride.Deflection[i];}
        IsAirborne=!(_grounded[0]||_grounded[1]||_grounded[2]||_grounded[3]);
        _pitch=ride.Pitch;_roll=ride.Roll;_rise=ride.VerticalSpeed/60;
        GlobalPosition=new Vector3(GlobalPosition.X,ride.Height,GlobalPosition.Z);
    }

    /// <summary>Springs, gravity, lean and pitch. The handling only uses IsAirborne from this.</summary>
    private void UpdateBody()
    {
        PhysicsDirectSpaceState3D space = GetWorld3D().DirectSpaceState;
        float force = 0, pitch = 0, roll = 0;
        float share = Math.Abs(Model.Slide) / Tuning.MaxSlide;
        if (DriverSfModel != null) share = Math.Min(1, share);
        _rise -= Gravity;
        if (!(_grounded[0] && _grounded[1])) _rise = Math.Min(_rise, 0.03f);
        for (int i = 0; i < 4; i++)
        {
            float x = i % 2 == 0 ? -WheelOffset.X : WheelOffset.X;
            float z = i < 2 ? -WheelOffset.Y : WheelOffset.Y;
            Vector3 foot = BodyTransform() * new Vector3(x, 0, z);
            _ray.From = foot + Vector3.Up;
            _ray.To = foot + Vector3.Down;
            _ray.CollisionMask = GroundMask;
            using Godot.Collections.Dictionary hit = space.IntersectRay(_ray);
            float compression = -1;
            Vector3 normal = Vector3.Up;
            if (hit.Count > 0)
            {
                normal = hit["normal"].AsVector3();
                var point = hit["position"].AsVector3();
                if (normal.Y > 0.5f)
                {
                    compression = point.Y - foot.Y + RestTravel;
                    _surface[i] = (int)ReadSurface(hit["collider"].AsGodotObject(), point);
                }
            }
            _grounded[i] = compression > 0;
            if (!_grounded[i])
            {
                _travel[i] *= 0.92f;
                continue;
            }
            float spring = Math.Min(compression, Travel);
            float push = spring * Spring + (compression - spring) * BumpStop
                + (spring - _travel[i]) * Damper;
            push = Math.Max(push, 0) * normal.Y;
            force += push;
            pitch -= push * z;
            roll -= push * x;
            // The outer wheels sink during a slide, which leans the car.
            bool outer = (i % 2 == 0) == (Model.Slide > 0);
            float target = Math.Min(spring + share * (outer ? 0.1f : -0.01f), Travel);
            _travel[i] += (target - _travel[i]) * 0.2f;
        }
        IsAirborne = !_grounded[0] && !_grounded[1] && !_grounded[2] && !_grounded[3];
        _rise += force * Lift;
        // Positive pitch lifts the nose. Positive roll drops the right side.
        _pitchRate = Math.Clamp(_pitchRate + pitch * PitchGain, -0.03f, 0.03f);
        _rollRate = Math.Clamp(_rollRate + roll * RollGain, -0.1f, 0.1f);
        _pitch += _pitchRate - _pitch * Math.Abs(_pitch) * 1.02f;
        _roll += _rollRate - _roll * Math.Abs(_roll) * 2.6f;
        GlobalPosition += Vector3.Up * _rise;
    }

    private Transform3D BodyTransform() => new(
        Basis.FromEuler(new Vector3(_pitch, -HandlingModel.ToRadians(Model.Heading + Model.VisibleSlide), -_roll)),
        GlobalPosition);

    /// <summary>Points the node along the travel direction and the body along the slide.</summary>
    private void Pose()
    {
        GlobalBasis = new Basis(Vector3.Up, -HandlingModel.ToRadians(Model.Heading));
        Transform3D body = GlobalTransform.AffineInverse() * BodyTransform();
        if (_body != null) _body.Transform = body;
        foreach ((CollisionShape3D shape, Transform3D rest) in _shapes) shape.Transform = body * rest;
    }
}
