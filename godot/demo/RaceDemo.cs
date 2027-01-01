using System;
using System.Globalization;
using System.Linq;
using CarVisuals;
using Godot;
using LevelKit;
using Racing;

/// <summary>
/// A short race: you against three computer rivals on a levelkit level. Cars and drivers come from res://cars/, and
/// colored boxes stand in for the ones that are missing. Arguments after -- on the command line:
/// a level name, `car=NAME` for your car, `difficulty=easy`, `medium` or `hard`, and `style=racing` or `arcade` for the rivals.
/// `auto` lets the computer drive your car and starts by itself. `check` does that unseen and exits 1 on trouble.
/// `turn=0.8` is how hard it then drives, `parked=N` leaves your car standing on the road after N seconds, `first`
/// puts you at the front of the grid, `inside` looks from the driver's seat, and `trace` prints where everyone is.
/// `shots=DIR` saves pictures of an `auto` race: the grid, every `every=4` seconds after `from=0`, and the results.
/// </summary>
public partial class RaceDemo : Node3D
{
    /// <summary>In grid order, front first. The paces are for Hard, see At in RivalPace and ArcadePace.</summary>
    private static readonly (string Name, string Car, string Driver, string Color, RivalPace Pace, ArcadePace Arcade)[] Rivals =
    {
        ("Otis", "bubbi", "otis_driver", "ff6fa8", new RivalPace(158, 0.68f, 14, 0.25f), new ArcadePace(110, HeadStart: 160)),
        ("Ren", "hibari", "ren_driver", "f7bd3b", new RivalPace(180, 0.70f, 17, 0.1f), new ArcadePace(115, HeadStart: 180)),
        ("Mika", "falcata", "mika_driver", "c3a1ff", new RivalPace(170, 0.76f, 18, 0.15f), new ArcadePace(120, HeadStart: 200)),
    };

    private readonly string[] _args = OS.GetCmdlineUserArgs();
    private Level _level = null!;
    private RaceHud _hud = null!;
    private Race _race = null!;
    private RacingLine? _line;
    private CarCamera _camera = null!;
    private bool _check, _auto;
    private float _age, _finished, _nextTrace, _nextShot;
    private int _passes, _shot;
    private string _order = "";
    private float[] _off = Array.Empty<float>(), _touch = Array.Empty<float>();

    public override void _Ready()
    {
        _check = _args.Contains("check");
        _auto = _check || _args.Contains("auto");
        string name = _args.FirstOrDefault(a => a is not ("check" or "auto" or "first" or "inside" or "trace") && !a.Contains('=')) ?? "cedar_pass";
        _level = new Level { Folder = $"res://levels/{name}" };
        AddChild(_level);
        if (_level.Length == 0) { GetTree().Quit(1); return; }
        _camera = new CarCamera { Far = 3000, InCar = _args.Contains("inside") };
        AddChild(_camera);
        _camera.MakeCurrent();
        GetViewport().Msaa3D = Viewport.Msaa.Msaa4X;
        AddChild(_hud = new RaceHud { Title = _level.Title });
        if (Enum.TryParse(Arg("difficulty"), true, out Difficulty wanted)) _hud.Difficulty = wanted;
        if (Enum.TryParse(Arg("style"), true, out RivalStyle style)) _hud.Style = style;
        _nextShot = Number("from", 0);
        _level.PaceNoteDue += i => _hud.Call((_level.PaceNotes[i].Into ? "into " : "") + _level.PaceNotes[i].Call);
        SetUp();
        if (_auto && Arg("shots") == null) _race.Begin();
    }

    /// <summary>Lines up a new race. The level stays.</summary>
    private void SetUp()
    {
        if (_race != null)
        {
            foreach (Entrant e in _race.Entrants) e.Car.QueueFree();
            _race.QueueFree();
        }
        _race = new Race { Level = _level, Line = _line ??= new RacingLine(_level) };
        AddChild(_race);
        if (_args.Contains("first")) AddYou();
        foreach (var r in Rivals)
        {
            SlideCar car = Car(r.Car, r.Driver, r.Color, false);
            if (_hud.Style == RivalStyle.Arcade) _race.AddRival(r.Name, car, r.Arcade.At(_hud.Difficulty));
            else _race.AddRival(r.Name, car, r.Pace.At(_hud.Difficulty));
            Tag(car, r.Name, r.Color);
        }
        if (!_args.Contains("first")) AddYou();
        _level.Follow = _camera.Car = _race.Player!.Car;
        _level.Restart();
        foreach (Entrant e in _race.Entrants) e.Car.AddChild(new CarSound { Ear = e == _race.Player ? null : _race.Player.Car });
        _race.Counted += _hud.Count;
        _hud.Race = _race;
        _age = _finished = 0;
        (_off, _touch) = (new float[_race.Entrants.Count], new float[_race.Entrants.Count]);

        void AddYou()
        {
            SlideCar car = Car(Arg("car") ?? "kestrel_rs", "driver", "ffc93c", true);
            if (_auto) _race.AddStandIn("You", car, new RivalPace(265, Number("turn", 0.8f), 18, 0.2f));
            else _race.AddPlayer("You", car);
        }
    }

    private SlideCar Car(string model, string driver, string color, bool player)
    {
        var car = GD.Load<PackedScene>("res://addons/slide_car/slide_car.tscn").Instantiate<SlideCar>();
        var body = car.GetNode<Node3D>("Body");
        string file = $"res://cars/{model}.glb", figure = $"res://cars/{driver}.glb";
        if (ResourceLoader.Exists(file))
        {
            var visual = new CarVisual { Name = "Visual", Model = GD.Load<PackedScene>(file), HeadLampsOn = _level.IsNight };
            body.AddChild(visual);
            if (ResourceLoader.Exists(figure)) visual.SetOccupant(CarSeat.Driver, GD.Load<PackedScene>(figure));
        }
        else Demo.Dress(car, color);
        if (_level.IsNight && player) body.AddChild(new CarLights { ShowLenses = !ResourceLoader.Exists(file) });
        AddChild(car);
        return car;
    }

    /// <summary>A name floating over a rival, so you know who you are chasing.</summary>
    private static void Tag(SlideCar car, string name, string color) => car.AddChild(new Label3D
    {
        Text = name, Modulate = new Color(color), Font = GD.Load<Font>("res://addons/racing/fonts/BarlowCondensed-ExtraBold.ttf"),
        Billboard = BaseMaterial3D.BillboardModeEnum.Enabled, Position = new Vector3(0, 2.05f, 0), FontSize = 72, OutlineSize = 18,
        PixelSize = 0.0065f, VisibilityRangeBegin = 8, VisibilityRangeEnd = 90,
    });

    public override void _PhysicsProcess(double delta)
    {
        if (_level.Length == 0) return;
        foreach (Entrant e in _race.Entrants)
        {
            if (e.Car.GetNodeOrNull<CarVisual>("Body/Visual") is not { } visual) continue;
            visual.SteerAngle = e.Car.SteerAngle;
            for (int i = 0; i < 4; i++) visual.SetWheel(i, e.Car.WheelTravel(i), e.Car.WheelSpinRate(i));
            visual.BrakeLampsOn = e.Car.IsBraking;
        }
        if (_auto) Watch((float)delta);
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (_auto || _level.Length == 0 || @event.IsEcho()) return;
        int step = (@event.IsActionPressed("ui_right") ? 1 : 0) - (@event.IsActionPressed("ui_left") ? 1 : 0);
        bool other = @event.IsActionPressed("ui_up") || @event.IsActionPressed("ui_down");
        bool go = @event.IsActionPressed("ui_accept");
        if (_race.State == RaceState.Grid)
        {
            if (step != 0 || other)
            {
                if (other) _hud.Style = 1 - _hud.Style;
                _hud.Difficulty = (Difficulty)Mathf.PosMod((int)_hud.Difficulty + step, 3);
                SetUp();
            }
            else if (go) _race.Begin();
        }
        else if (go && _finished > 1 || @event.IsActionPressed("ui_cancel")) SetUp();
        else if (@event is InputEventKey { Pressed: true, PhysicalKeycode: Key.R } or InputEventJoypadButton { Pressed: true, ButtonIndex: JoyButton.Y })
            _race.Rescue(_race.Player!);
        else if (@event is InputEventKey { Pressed: true, PhysicalKeycode: Key.C } or InputEventJoypadButton { Pressed: true, ButtonIndex: JoyButton.Back })
            _camera.InCar = !_camera.InCar;
        else if (@event is InputEventKey { Pressed: true, PhysicalKeycode: Key.M })
            AudioServer.SetBusMute(0, !AudioServer.IsBusMute(0));
    }

    public override void _Process(double delta)
    {
        if (_level.Length == 0) return;
        _age += (float)delta;
        SlideCar car = _race.Player!.Car;
        Vector3 at = car.GlobalPosition;
        _camera.Following = _race.State != RaceState.Grid && _race.Player.Time == null;
        if (_race.State == RaceState.Grid)
        {
            _camera.Fov = 48;
            // Along the grid from the front, so you see who you are up against.
            float sway = Mathf.Sin(_age * 0.35f);
            _camera.GlobalPosition = _level.ToGlobal(_level.At(21.5f, 0.2f + sway * 0.8f).Origin) + Vector3.Up * 2.3f;
            _camera.LookAt(_level.ToGlobal(_level.At(8, 0).Origin) + Vector3.Down * 0.6f);
        }
        else if (_race.Player.Time != null)
        {
            _finished += (float)delta;
            _camera.Fov = 65;
            _camera.GlobalPosition = at + new Vector3(0, 2.2f, 7).Rotated(Vector3.Up, car.GlobalRotation.Y + _finished * 0.3f);
            _camera.LookAt(at + Vector3.Up * 0.8f);
        }
        if (_auto && Arg("shots") is { } folder) Shoot(folder);
    }

    /// <summary>The grid first, then the race, then the results two seconds after your finish.</summary>
    private void Shoot(string folder)
    {
        float left = _race.State == RaceState.Grid ? 0.2f - _age : _finished > 0 ? 2 - _finished : _nextShot - _race.Time;
        // Without a graphics card drawing is slow, so only the last frames before a picture are drawn. Needs --fixed-fps 60.
        RenderingServer.RenderLoopEnabled = left < 0.1f;
        if (left > 0) return;
        DirAccess.MakeDirRecursiveAbsolute(folder);
        GetViewport().GetTexture().GetImage().SavePng($"{folder}/{_shot++:00}_{_race.Time:00}s.png");
        if (_finished > 0) Close(0);
        else if (_race.State == RaceState.Grid) _race.Begin();
        else _nextShot += Number("every", 4);
    }

    /// <summary>Keeps the score of an automatic race and ends it.</summary>
    private void Watch(float delta)
    {
        Entrant you = _race.Player!;
        if (_race.Time >= Number("parked", 9999) && you.Driver.ProcessMode != ProcessModeEnum.Disabled)
        {
            you.Driver.ProcessMode = ProcessModeEnum.Disabled;
            (you.Car.Gas, you.Car.Brake) = (0, 1);
        }
        for (int i = 0; i < _race.Entrants.Count; i++)
        {
            Entrant e = _race.Entrants[i];
            if (e.Time != null) continue;
            if (Math.Abs(e.Side) > _level.WidthAt(e.Distance) / 2) _off[i] += delta;
            if (e.Car.Contact != null) _touch[i] += delta;
        }
        string order = string.Join(" ", _race.Order.Select(e => e.Name));
        if (order != _order && _race.Time > 0)
        {
            if (_order != "") _passes++;
            _order = order;
            if (_args.Contains("trace")) GD.Print($"{_race.Time:0.0} s: {order}");
        }
        if (_args.Contains("trace") && _race.Time >= _nextTrace)
        {
            _nextTrace += 2;
            GD.Print($"{_race.Time:0} s  " + string.Join("   ", _race.Entrants.Select(e => $"{e.Name} {e.Distance:0} m {e.Side:+0.0;-0.0} {e.Car.SpeedMs * 3.6f:0} km/h")));
        }
        bool parked = _args.Any(a => a.StartsWith("parked="));
        bool done = _race.Entrants.All(e => e.Time != null || parked && e.IsPlayer);
        if (!done && _race.Time < _level.Length / 5) return;
        bool ok = done;
        foreach (Entrant e in _race.Order)
        {
            int i = _race.Entrants.ToList().IndexOf(e);
            bool fine = (e.Time != null || parked && e.IsPlayer) && e.Rescues == 0 && _off[i] < 1;
            ok &= fine;
            GD.Print($"{(fine ? "ok  " : "FAIL")} {e.Position} {e.Name,-5} {(e.Time is { } t ? $"{t:0.00} s" : "parked")}, {_off[i]:0.0} s off the road, {_touch[i]:0.0} s touching, put back {e.Rescues} times");
        }
        GD.Print($"{_hud.Style}, {_hud.Difficulty}: the order changed {_passes} times");
        SetPhysicsProcess(false);
        if (_check) Close(ok ? 0 : 1);
    }

    /// <summary>Cleans up first, because Godot can complain or crash when it closes with copied resources still around.</summary>
    private async void Close(int code)
    {
        SetProcess(false);
        foreach (Node n in GetChildren()) n.QueueFree();
        for (int k = 0; k < 8; k++)
        {
            await ToSignal(GetTree(), SceneTree.SignalName.PhysicsFrame);
            if (k != 3) continue;
            GC.Collect();
            GC.WaitForPendingFinalizers();
        }
        GetTree().Quit(code);
    }

    private string? Arg(string name) => _args.FirstOrDefault(a => a.StartsWith(name + "="))?[(name.Length + 1)..];

    private float Number(string name, float otherwise) => Arg(name) is { } text ? float.Parse(text, CultureInfo.InvariantCulture) : otherwise;
}
