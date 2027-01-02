using Godot;
using System;

/// <summary>Builds a test area: a strip of each surface, a ramp, a hill, walls and a parked car.</summary>
public partial class Demo : Node3D
{
    public SlideCar Car { get; private set; } = null!;
    private Camera3D _camera = null!;
    private readonly DynamicDrivingCamera _cameraRig = new();
    private DrivingCameraView _cameraMode = DrivingCameraView.Chase;
    private bool _reduceShake, _cameraPadPrevious;
    private SlideCar _parked = null!;
    private static Vector3 ToGodot(System.Numerics.Vector3 v)=>new(v.X,v.Y,v.Z);
    private static System.Numerics.Vector3 ToCore(Vector3 v)=>new(v.X,v.Y,v.Z);
    private Label _label = null!;
    private int _boostSize,_boostRecharge;
    private DriverSfSpec _profile = DriverSfSpec.Muscle;
    [Export] public bool DriverSfDefault { get; set; } = true;
    private bool _driverMode;
    private bool _advanced = true;
    private int _rosterIndex = -1;

    public override void _Ready()
    {
        AddChild(new DirectionalLight3D { RotationDegrees = new Vector3(-50, 40, 0), ShadowEnabled = true, LightEnergy = 0.75f });
        AddChild(new WorldEnvironment
        {
            Environment = new Godot.Environment
            {
                BackgroundMode = Godot.Environment.BGMode.Color,
                BackgroundColor = new Color(0.55f, 0.7f, 0.85f),
                AmbientLightSource = Godot.Environment.AmbientSource.Color,
                AmbientLightColor = Colors.White,
                AmbientLightEnergy = 0.25f,
            },
        });
        // Strips run along the driving direction, 60 m wide.
        (string Surface, string Color)[] strips =
        {
            ("Snow", "dfe6ea"), ("Tarmac", "55585c"), ("Gravel", "a08d6d"), ("Dirt", "7a5a3c"), ("Water", "3f7fa6"),
        };
        for (int i = 0; i < strips.Length; i++)
        {
            StaticBody3D strip = Box(new Vector3((i - 1) * 60, -0.5f, -1950), new Vector3(60, 1, 4100), strips[i].Color);
            strip.SetMeta("surface", strips[i].Surface);
            Text(strips[i].Surface, new Vector3((i - 1) * 60, 0.05f, 60));
        }
        for (int i = 0; i < 164; i++)
            for (int j = 0; j < strips.Length; j++)
                Paint(new Vector3((j - 1) * 60, 0.01f, 80 - i * 25), new Vector3(0.3f, 0.02f, 6));
        Box(new Vector3(-91, 1, -1950), new Vector3(2, 3, 4100), "c23b2e");
        Box(new Vector3(211, 1, -1950), new Vector3(2, 3, 4100), "c23b2e");
        Box(new Vector3(60, 1, -4001), new Vector3(304, 3, 2), "c23b2e");
        Box(new Vector3(60, 1, 101), new Vector3(304, 3, 2), "c23b2e");
        // A jump on the tarmac and one on the gravel.
        Ramp(new Vector3(15, 0, -200));
        Ramp(new Vector3(75, 0, -200));

        var scene = GD.Load<PackedScene>("res://addons/slide_car/slide_car.tscn");
        SlideCar parked = scene.Instantiate<SlideCar>();
        parked.Position = new Vector3(-12, 0, -60);
        Dress(parked, "e0b23a");
        AddChild(parked);
        _parked=parked;
        Car = scene.Instantiate<SlideCar>();
        _driverMode = DriverSfDefault;
        if (_driverMode)
        {
            Car.DriverSfVehicle = _profile;
            Car.DriverSfAdvanced = _advanced;
            Car.WheelRadius = _profile.WheelRadius;
            Car.WheelOffset = new Vector2(_profile.Track * .5f, _profile.Wheelbase * .5f);
            Car.Tuning = GD.Load<CarTuning>("res://addons/slide_car/tuning/rwd.tres");
        }
        else _profile = DriverSfSpec.Sports;
        Dress(Car, "2f5fb3");
        Car.AddChild(new PlayerDriver { Name = "Player" });
        AddChild(Car);

        _camera = new Camera3D { Fov = 65, Far = 2000 };
        AddChild(_camera);
        _camera.MakeCurrent();
        var layer = new CanvasLayer();
        AddChild(layer);
        _label = new Label { Position = new Vector2(20, 16) };
        _label.AddThemeFontSizeOverride("font_size", 22);
        _label.AddThemeColorOverride("font_outline_color", Colors.Black);
        _label.AddThemeConstantOverride("outline_size", 6);
        layer.AddChild(_label);
    }

    public override void _Process(double delta)
    {
        int pad=-1;
        var pads=Input.GetConnectedJoypads();if(pads.Count>0)pad=pads[0];
        bool cameraButton=pad>=0&&Input.IsJoyButtonPressed(pad,JoyButton.Back);
        if(cameraButton&&!_cameraPadPrevious)CycleCamera();_cameraPadPrevious=cameraButton;
        float orbit=pad>=0?Input.GetJoyAxis(pad,JoyAxis.RightX):0;
        if(Mathf.Abs(orbit)<.13f)orbit=0;
        bool rear=Input.IsPhysicalKeyPressed(Key.Q)||(pad>=0&&Input.IsJoyButtonPressed(pad,JoyButton.RightStick));
        var dsfCam=Car.DriverSfModel;var size=CameraBody.For(_rosterIndex>=0?DriverSfRoster.Keys[_rosterIndex]:"",_profile.Wheelbase);
        var pose=_cameraRig.Step(new DrivingCameraInput(ToCore(Car.GlobalPosition),
            HandlingModel.ToRadians(Car.Model.Heading),HandlingModel.ToRadians(Car.Model.VisibleSlide),Car.SpeedMs,
            Car.DriverSfReverse,Car.DriverSfRideModel?.Roll??0,dsfCam?.Boost.Active??false,dsfCam?.Boost.Pressure??0,
            size,_cameraMode,orbit,rear,_reduceShake),(float)delta,SampleCameraGround,ClipCamera);
        Car.GetNode<Node3D>("Body").Visible=pose.BodyVisible;
        _camera.GlobalPosition=ToGodot(pose.Eye);_camera.Fov=pose.Fov;
        Vector3 look=ToGodot(pose.Focus),dir=(look-_camera.GlobalPosition).Normalized();
        _camera.LookAt(look,Vector3.Up.Rotated(dir,pose.Roll));
        _label.Text = $"{(_driverMode ? (_advanced?"DRVSF V2 (steering + ride)":"DRVSF V1") : "Sega Rally 2 baseline")} | {_profile.Label}\n"
            + $"{Car.SpeedMs * 3.6f:0} km/h   gear {Car.Gear}   {Car.Rpm:0} rpm\n"
            + $"slide {Mathf.RadToDeg(Car.SlideAngle):0} degrees on {Car.WheelSurface(2)}{(Car.IsAirborne ? ", in the air" : "")}\n"
            + $"Assist: {(Car.DriverSfAssist ? "on" : "off")}; gear -1 = reverse\n"
            + (_driverMode ? $"Speed policy: {(Car.DriverSfUseArcadeGovernor ? "DSF reference governor" : "Powertrain limited")} | G compare\n" : "")
            + (Car.DriverSfModel is { } dsf ? $"Boost: {dsf.Boost.Points:0}/{dsf.Boost.Capacity:0} {(dsf.Boost.Active ? "ACTIVE" : "")} | hold E or R1; U size, I recharge\n" : "")
            + "W/S gas/brake, A/D steer, Space handbrake, R reset; 1 AWD / 2 RWD / 3 FWD\n"
            + "T cycle V2 / V1 / SR2, F assists, V reverse (stopped); N/B car roster.\n"
            + $"Camera: {_cameraMode} | {pose.Fov:0.0}° | boost pullback {pose.Pullback:0.00} m; C/Select cycle, Q look back, J reduce shake.";
    }

    private void CycleCamera() {
        _cameraMode=(DrivingCameraView)(((int)_cameraMode+1)%Enum.GetValues<DrivingCameraView>().Length);
    }
    private float? SampleCameraGround(float x,float z,float reference) {
        var query=PhysicsRayQueryParameters3D.Create(new Vector3(x,reference+6,z),new Vector3(x,reference-8,z),1,
            new Godot.Collections.Array<Rid>{Car.GetRid(),_parked.GetRid()});
        var hit=GetWorld3D().DirectSpaceState.IntersectRay(query);
        return hit.Count>0?hit["position"].AsVector3().Y:null;
    }
    private float ClipCamera(System.Numerics.Vector3 a,System.Numerics.Vector3 b,float radius) {
        Vector3 from=ToGodot(a),to=ToGodot(b),segment=to-from;
        float length=segment.Length();if(length<.001f)return 1;
        var exclude=new Godot.Collections.Array<Rid>{Car.GetRid()};
        var side=segment.Normalized().Cross(Vector3.Up).Normalized()*radius;
        float best=1;
        foreach(var offset in new[]{Vector3.Zero,side,-side,Vector3.Up*radius,Vector3.Down*radius}){
            var ray=PhysicsRayQueryParameters3D.Create(from+offset,to+offset,1,exclude);
            var hit=GetWorld3D().DirectSpaceState.IntersectRay(ray);
            if(hit.Count>0)best=Mathf.Min(best,Mathf.Clamp(((hit["position"].AsVector3()-(from+offset)).Length()-radius)/length,0,1));
        }
        return best;
    }

    public override void _UnhandledKeyInput(InputEvent @event)
    {
        if (@event is not InputEventKey { Pressed: true, Echo: false } key) return;
        if(key.PhysicalKeycode==Key.C){CycleCamera();return;}
        if(key.PhysicalKeycode==Key.J){_reduceShake=!_reduceShake;return;}
        if(key.PhysicalKeycode==Key.G && _driverMode){Car.DriverSfUseArcadeGovernor=!Car.DriverSfUseArcadeGovernor;return;}
        string? preset = key.PhysicalKeycode switch
        {
            Key.Key1 => "awd", Key.Key2 => "rwd", Key.Key3 => "fwd", _ => null,
        };
        if (preset != null)
        {
            _rosterIndex=-1;
            Car.Tuning = GD.Load<CarTuning>($"res://addons/slide_car/tuning/{preset}.tres");
            _profile = preset switch {
                "awd" => DriverSfSpec.Sports, "fwd" => DriverSfSpec.Compact, _ => DriverSfSpec.Muscle
            };
        }
        bool rosterChange=key.PhysicalKeycode==Key.N||key.PhysicalKeycode==Key.B;
        if(rosterChange)
        {
            int count=DriverSfRoster.Keys.Length;
            _rosterIndex=_rosterIndex<0?(key.PhysicalKeycode==Key.N?0:count-1):(_rosterIndex+(key.PhysicalKeycode==Key.N?1:count-1))%count;
            _profile=DriverSfRoster.Get(DriverSfRoster.Keys[_rosterIndex]);
            string drive=_profile.FrontDrive==0?"rwd":_profile.FrontDrive==1?"fwd":"awd";
            Car.Tuning=GD.Load<CarTuning>($"res://addons/slide_car/tuning/{drive}.tres");
        }
        if (key.PhysicalKeycode == Key.T)
        {
            if (_driverMode && _advanced) _advanced=false;
            else if (_driverMode) _driverMode=false;
            else { _driverMode=true; _advanced=true; }
        }
        if (key.PhysicalKeycode == Key.U && _driverMode) { _boostSize=(_boostSize+1)%4; Car.DriverSfModel?.Boost.Configure(_boostSize,_boostRecharge); }
        if (key.PhysicalKeycode == Key.I && _driverMode) { _boostRecharge=(_boostRecharge+1)%4; Car.DriverSfModel?.Boost.Configure(_boostSize,_boostRecharge); }
        if (key.PhysicalKeycode == Key.F) Car.DriverSfAssist = !Car.DriverSfAssist;
        if (key.PhysicalKeycode == Key.V && _driverMode && Car.SpeedMs < .3f)
            Car.DriverSfReverse = !Car.DriverSfReverse;
        if (preset != null || rosterChange || key.PhysicalKeycode == Key.R || key.PhysicalKeycode == Key.T)
        {
            Car.DriverSfVehicle = _driverMode ? _profile : null;
            Car.DriverSfAdvanced = _driverMode && _advanced;
            Car.WheelRadius = _profile.WheelRadius;
            Car.WheelOffset = new Vector2(_profile.Track*.5f, _profile.Wheelbase*.5f);
            Car.Place(Transform3D.Identity);
            _cameraRig.Reset();
            Car.DriverSfModel?.Boost.Configure(_boostSize,_boostRecharge);
        }
    }

    private StaticBody3D Box(Vector3 position, Vector3 size, string color)
    {
        var body = new StaticBody3D { Position = position };
        body.AddChild(new CollisionShape3D { Shape = new BoxShape3D { Size = size } });
        body.AddChild(Mesh(size, color));
        AddChild(body);
        return body;
    }

    private void Ramp(Vector3 position)
    {
        StaticBody3D ramp = Box(position + Vector3.Down * 0.35f, new Vector3(10, 1, 18), "d9a441");
        ramp.RotationDegrees = new Vector3(6, 0, 0);
    }

    private void Paint(Vector3 position, Vector3 size)
    {
        MeshInstance3D line = Mesh(size, "f2f2f2");
        line.Position = position;
        AddChild(line);
    }

    private void Text(string text, Vector3 position) => AddChild(new Label3D
    {
        Text = text, Position = position, RotationDegrees = new Vector3(-90, 0, 0), PixelSize = 0.05f, FontSize = 96,
    });

    private static MeshInstance3D Mesh(Vector3 size, string color) => new()
    {
        Mesh = new BoxMesh { Size = size, Material = new StandardMaterial3D { AlbedoColor = new Color(color) } },
    };

    /// <summary>A placeholder body with four wheels.</summary>
    public static void Dress(SlideCar car, string color)
    {
        var body = car.GetNode<Node3D>("Body");
        MeshInstance3D hull = Mesh(new Vector3(1.7f, 0.5f, 4), color);
        hull.Position = new Vector3(0, 0.55f, 0);
        body.AddChild(hull);
        MeshInstance3D cabin = Mesh(new Vector3(1.4f, 0.5f, 1.8f), "20242a");
        cabin.Position = new Vector3(0, 1.0f, 0.3f);
        body.AddChild(cabin);
        body.AddChild(new DemoWheels { Car = car });
    }
}
