using System;
using System.Linq;
using CarVisuals;
using Godot;
using LevelKit;

/// <summary>
/// Drives a levelkit level. Arguments after -- on the command line: a level name, `auto` to let the computer drive,
/// `check` to drive it unseen and exit 1 on trouble, and `shots=DIR` to save pictures
/// along the road and quit, six of them unless `count=N` says otherwise, or at the distances in `at=100,250`.
/// `laps=N` goes round a circuit more than once.
/// `layout=NAME` takes another way round, where a level has several, and `open` leaves out the barriers.
/// `car=NAME` puts a carkit model from res://cars/NAME.glb on the road in place of the blue box.
/// `look=40` turns the camera of the pictures 40 degrees to the right.
/// `close` takes the pictures from beside the car's nose. `wet` makes the road look rained on. `plain` turns reflections, glints and the angle-based car paint off, to compare.
/// </summary>
public partial class LevelDemo : Node3D
{
    private Level _level = null!;
    private SlideCar _car = null!;
    private CarVisual? _visual;
    private Camera3D _camera = null!;
    private Label _label = null!;
    private bool _auto, _check;
    private string? _shots;
    private string _call = "";
    private double _callAge, _time, _stuck, _wall;
    private float _top;
    private bool _done;
    private readonly System.Collections.Generic.HashSet<Surface> _felt = new();

    public override void _Ready()
    {
        string[] args = OS.GetCmdlineUserArgs();
        _check = args.Contains("check");
        _auto = _check || args.Contains("auto");
        _shots = args.FirstOrDefault(a => a.StartsWith("shots="))?[6..];
        string name = args.FirstOrDefault(a => a is not ("check" or "auto" or "plain" or "wet" or "close" or "open") && !a.Contains('=')) ?? "cedar_pass";
        bool plain = args.Contains("plain");
        _level = new Level { Folder = $"res://levels/{name}" };
        _level.Layout = args.FirstOrDefault(a => a.StartsWith("layout="))?[7..] ?? "";
        _level.Barriers = !args.Contains("open");
        if (plain) (_level.RoadReflections, _level.CarReflections, _level.GlintStrength) = (false, false, 0);
        if (args.Contains("wet")) _level.Wetness = 1;
        if (int.TryParse(args.FirstOrDefault(a => a.StartsWith("laps="))?[5..], out int laps)) _level.Laps = Math.Max(1, laps);
        AddChild(_level);
        if (_level.Length == 0) { GetTree().Quit(1); return; }
        _car = GD.Load<PackedScene>("res://addons/slide_car/slide_car.tscn").Instantiate<SlideCar>();
        string? model = args.FirstOrDefault(a => a.StartsWith("car="))?[4..];
        if (model != null)
        {
            _visual = new CarVisual { Model = GD.Load<PackedScene>($"res://cars/{model}.glb"), HeadLampsOn = _level.IsNight, Gloss = plain ? 0 : 1, PaintShading = !plain };
            _car.GetNode("Body").AddChild(_visual);
        }
        else Demo.Dress(_car, "2f5fb3");
        if (!_auto) _car.AddChild(new PlayerDriver());
        if (_level.IsNight) _car.GetNode("Body").AddChild(new CarLights { ShowLenses = model == null });
        AddChild(_car);
        _car.Place(_level.Start);
        _level.Follow = _car;
        _level.Finished += Finish;
        _level.LapCompleted += (lap, seconds) =>
        {
            (_call, _callAge) = ($"Lap {lap}, {seconds:0.0} s", 0);
            GD.Print($"     lap {lap} in {seconds:0.0} s");
        };
        _camera = new Camera3D { Fov = 65, Far = 7000 };
        AddChild(_camera);
        _camera.MakeCurrent();
        GetViewport().Msaa3D = Viewport.Msaa.Msaa4X;
        _label = new Label { Position = new Vector2(20, 16) };
        _label.AddThemeFontSizeOverride("font_size", 24);
        _label.AddThemeColorOverride("font_outline_color", Colors.Black);
        _label.AddThemeConstantOverride("outline_size", 6);
        var layer = new CanvasLayer { Visible = _shots == null };
        layer.AddChild(_label);
        var notes = new PaceNoteStrip { Level = _level, Font = GD.Load<Font>("res://addons/racing/fonts/BarlowCondensed-ExtraBold.ttf") };
        layer.AddChild(notes);
        notes.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.TopWide);
        notes.OffsetTop = 18;
        AddChild(layer);
        if (_shots != null) Shoot();
    }

    public override void _PhysicsProcess(double delta)
    {
        if (_visual != null)
        {
            _visual.SteerAngle = _car.SteerAngle;
            for (int i = 0; i < 4; i++) _visual.SetWheel(i, _car.WheelTravel(i), _car.WheelSpinRate(i));
            _visual.BrakeLampsOn = _car.IsBraking;
        }
        if (_done || _level.Length == 0 || _shots != null) return;
        _time += delta;
        _callAge += delta;
        if (!_auto) return;
        Steer();
        _top = Math.Max(_top, _car.SpeedMs);
        for (int i = 0; i < 4; i++) _felt.Add(_car.WheelSurface(i));
        _stuck = _car.SpeedMs < 1 && _time > 4 ? _stuck + delta : 0;
        float side = (_level.GlobalTransform.AffineInverse() * _car.GlobalPosition - _level.At(_level.Progress).Origin).Dot(_level.At(_level.Progress).Basis.X);
        if (Math.Abs(side) > _level.WidthAt(_level.Progress) / 2) _wall += delta;
        float fall = _level.At(_level.Progress).Origin.Y - _car.GlobalPosition.Y;
        if (_stuck > 4 || fall > 4 || _time > _level.Length * (_level.IsCircuit ? _level.Laps : 1) / 5)
        {
            GD.Print($"FAIL stopped at {_level.Progress:0} m, {fall:0.0} m below the road, {side:0.0} m right of the middle, {_time:0} s");
            _done = true;
            if (_check) GetTree().Quit(1);
        }
    }

    /// <summary>Aims at a point ahead and brakes for the tightest bend it can see.</summary>
    private void Steer()
    {
        float s = _level.Progress, v = _car.SpeedMs;
        Vector3 to = _car.ToLocal(_level.ToGlobal(_level.At(s + 6 + v * 0.55f).Origin));
        _car.Steer = Math.Clamp(Mathf.Atan2(to.X, -to.Z) * 2.6f, -1, 1);
        float limit = 50;
        for (float d = 4; d < 110; d += 6)
        {
            Basis a = _level.At(s + d).Basis, b = _level.At(s + d + 8).Basis;
            float bend = a.Z.AngleTo(b.Z) / 8;
            float corner = Mathf.Sqrt(6.0f / Math.Max(bend, 0.0015f));
            limit = Math.Min(limit, Mathf.Sqrt(corner * corner + 2 * 5.0f * d));
        }
        _car.Gas = v < limit ? 1 : 0;
        _car.Brake = v > limit + 1.5f ? 1 : 0;
    }

    private void Finish()
    {
        if (_done) return;
        _done = true;
        _call = $"Finish, {_time:0.0} s";
        _callAge = 0;
        GD.Print($"ok   {_level.Title}: {_level.Length:0} m driven in {_time:0.0} s, top speed {_top * 3.6f:0} km/h, {_wall:0.0} s off the road, surfaces {string.Join(", ", _felt.Order())}");
        if (_check) GetTree().Quit();
    }

    public override void _Process(double delta)
    {
        if (_level.Length == 0 || _shots != null) return;
        Vector3 at = _car.GlobalPosition;
        _camera.GlobalPosition = at + _car.GlobalBasis * new Vector3(0, 2.4f, 6.2f);
        _camera.LookAt(at + Vector3.Up * 1.1f);
        _label.Text = $"{_car.SpeedMs * 3.6f:0} km/h   {(_level.IsCircuit ? $"lap {Math.Min(_level.Lap, _level.Laps)} of {_level.Laps}   " : "")}{_level.Progress:0} of {_level.Length:0} m   {_time:0.0} s\n{(_callAge < 2.5 ? _call : "")}";
        if (Input.IsPhysicalKeyPressed(Key.R) && !_auto)
        {
            _car.Place(_level.Start);
            _level.Restart();
            (_time, _done) = (0, false);
        }
    }

    private async void Shoot()
    {
        DirAccess.MakeDirRecursiveAbsolute(_shots!);
        string? wanted = OS.GetCmdlineUserArgs().FirstOrDefault(a => a.StartsWith("count="))?[6..];
        int count = Math.Max(2, int.TryParse(wanted, out int n) ? n : 6);
        float[] stops = Enumerable.Range(0, count).Select(i => 6 + (_level.Length - 60) * i / (count - 1)).ToArray();
        if (OS.GetCmdlineUserArgs().FirstOrDefault(a => a.StartsWith("at=")) is { } at)
            stops = at[3..].Split(',').Select(a => float.Parse(a, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
        for (int i = 0; i < stops.Length; i++)
        {
            float s = stops[i];
            _car.Place(_level.At(s + 9, _level.StartRight == 0 ? 1.6f : Mathf.Sign(_level.StartRight) * _level.WidthAt(s + 9) / 4));
            _camera.GlobalPosition = _level.At(s).Origin + Vector3.Up * 2.3f;
            _camera.LookAt(_level.At(s + 16).Origin + Vector3.Up * 1.2f);
            if (OS.GetCmdlineUserArgs().FirstOrDefault(a => a.StartsWith("look=")) is { } look)
                _camera.RotateY(-Mathf.DegToRad(float.Parse(look[5..], System.Globalization.CultureInfo.InvariantCulture)));
            if (OS.GetCmdlineUserArgs().Contains("close"))
            {
                _camera.GlobalPosition = _car.GlobalTransform * new Vector3(-3.4f, 1.5f, -3.6f);
                _camera.LookAt(_car.GlobalTransform * new Vector3(0, 0.45f, 0));
            }
            for (int k = 0; k < 4; k++) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
            GetViewport().GetTexture().GetImage().SavePng($"{_shots}/{i:00}_{s:0000}m.png");
            GD.Print($"{s:0} m: {RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.TotalDrawCallsInFrame)} draw calls, {RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.TotalPrimitivesInFrame)} triangles t={Time.GetTicksMsec()}");
        }
        // Godot 4.8 can hang on exit if it quits in the first few frames of a scene with a reflection probe.
        for (int k = 0; k < 12; k++) await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
        GetTree().Quit();
    }
}
