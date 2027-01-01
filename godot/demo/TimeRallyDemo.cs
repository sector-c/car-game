using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using CarVisuals;
using Godot;
using LevelKit;
using Racing;
using TimeRally;

/// <summary>
/// The time rally on a levelkit level, for one player or two on a split screen. Cars and drivers come from res://cars/,
/// and colored boxes stand in for missing ones. Arguments after -- on the command line:
/// a level name, `players=2`, `difficulty=easy`, `medium` or `hard`, and `car=NAME`.
/// `auto` lets the computer drive for the players and starts by itself. `check` does that unseen and exits 1 on trouble.
/// `turn=0.8` is how hard it then drives, and `trace` prints everything that happens. It makes room for fast cars, or
/// with `block` it stays in the middle, and with `manner=` `line`, `weave`, `brake`, `late` or `turn` it keeps its line,
/// weaves, brakes hard, moves to the fast car's side late, or turns into it. The check fails if that is ever punished.
/// `shots=DIR` saves pictures of an `auto` drive every `every=4` seconds after `from=0`, the
/// menu and the results, and `when=FastCar,GiveWay` saves one just after the first of each of those moments instead.
/// </summary>
public partial class TimeRallyDemo : Node3D
{
    private static readonly string[] Traffic = { "tabi", "dachs", "bubbi", "pronghorn", "hibari", "coyote", "tabi", "dachs", "bubbi", "pronghorn" };
    private static readonly string[] Colors = { "8fb7c9", "c98f8f", "9fc98f", "c9b98f", "a58fc9" };
    private static readonly (string Name, string Car, string Color)[] Who = { ("Player 1", "kestrel_rs", "ffc93c"), ("Player 2", "falcata", "35d0ff") };

    /// <summary>One player's picture: the whole screen, or half of it.</summary>
    private sealed record View(RallyPlayer Player, CarCamera Camera, RallyHud Hud);

    private readonly string[] _args = OS.GetCmdlineUserArgs();
    private readonly List<View> _views = new();
    private readonly bool[] _inCar = new bool[2];
    private Level _level = null!;
    private TimeRally.TimeRally _rally = null!;
    private RallyCourse? _course;
    private RacingLine _line = null!;
    private Announcer _announcer = null!;
    private CanvasLayer? _split;
    private CanvasLayer _menu = null!;
    private Label _title = null!;
    private readonly Label[] _playerChoices = new Label[2], _difficulties = new Label[3];
    private Difficulty _difficulty = Difficulty.Medium;
    private int _players = 1, _shot;
    private bool _check, _auto, _saved, _mirrored;
    private float _age, _over, _nextShot, _shootAt = -1;
    private readonly HashSet<Moment> _seen = new();
    private readonly Dictionary<Moment, int> _happened = new();
    private int _mostSlow, _touched, _unfair;
    private readonly Dictionary<RallyPlayer, int> _braking = new();

    public override void _Ready()
    {
        _check = _args.Contains("check");
        _auto = _check || _args.Contains("auto");
        _players = (int)Number("players", 1) == 2 ? 2 : 1;
        if (Enum.TryParse(Arg("difficulty"), true, out Difficulty wanted)) _difficulty = wanted;
        _nextShot = Number("from", 0);
        GetViewport().Msaa3D = Viewport.Msaa.Msaa4X;
        AddChild(_announcer = new Announcer());
        Menu();
        if (!SetUp()) { GetTree().Quit(1); return; }
        if (_auto && Arg("shots") == null) _rally.Begin();
    }

    private string LevelName => _args.FirstOrDefault(a => a is not ("check" or "auto" or "block" or "trace") && !a.Contains('=')) ?? "cedar_pass";

    /// <summary>Lines up a new drive. The level stays, unless the road's reflections have to change with the number of players.</summary>
    private bool SetUp()
    {
        if (_views.Count > 0)
        {
            foreach (Node n in _cars) n.QueueFree();
            foreach (View v in _views) { v.Camera.QueueFree(); v.Hud.QueueFree(); }
            _cars.Clear();
            _views.Clear();
            _rally.QueueFree();
            _course!.QueueFree();
            _split?.QueueFree();
            _split = null;
        }
        // The mirror in a wet night road only works for one camera.
        bool mirror = _players == 1;
        if (_level == null || _level.IsNight && mirror != _mirrored)
        {
            _level?.QueueFree();
            AddChild(_level = new Level { Folder = $"res://levels/{LevelName}", RoadReflections = mirror });
            if (_level.Length == 0) return false;
            (_line, _mirrored) = (new RacingLine(_level), mirror);
        }
        var plan = new RallyPlan(_line, GD.Load<CarTuning>("res://addons/slide_car/tuning/awd.tres"), _difficulty);
        AddChild(_course = new RallyCourse { Level = _level, Plan = plan });
        AddChild(_rally = new TimeRally.TimeRally { Level = _level, Plan = plan, Line = _line });
        int[] pads = Input.GetConnectedJoypads().ToArray();
        for (int i = 0; i < _players; i++)
        {
            SlideCar car = Car(i == 0 ? Arg("car") ?? Who[0].Car : Who[i].Car, "driver", Who[i].Color, true);
            string name = _players == 1 ? "You" : Who[i].Name;
            RallyPlayer player = _auto
                ? _rally.AddStandIn(name, car, new RivalPace(265, Number("turn", 0.8f) - i * 0.08f, 18, 0.2f))
                : _rally.AddPlayer(name, car, _players == 1 ? new PlayerDriver()
                    : new PlayerDriver { Prefix = $"p{i + 1}_", Keys = i == 0 ? PlayerKeys.Left : PlayerKeys.Right, Pad = i < pads.Length ? pads[i] : 90 + i });
            Look(player, i);
        }
        for (int i = 0; i < Traffic.Length; i++) _rally.AddSlowCar(Car(Traffic[i], "driver", Colors[i % Colors.Length], false));
        for (int i = 0; i < _players; i++) _rally.AddFastCar(Car(i == 0 ? "vantir_s4" : "suzaku", "driver", "ff3b3b", true));
        GetViewport().Disable3D = _players == 2;
        _announcer.Listen(_rally);
        _rally.Happened += Note;
        _level.Follow = _rally.Players[0].Car;
        _level.Restart();
        foreach (SlideCar car in _cars.Cast<SlideCar>())
            car.AddChild(new CarSound { Ear = _rally.Players.Any(p => p.Car == car) ? null : _rally.Players[0].Car });
        (_age, _over, _saved) = (0, 0, false);
        ShowMenu();
        return true;
    }

    private readonly List<Node> _cars = new();

    /// <summary>Camera and display for one player. Two players get one half of the screen each, above each other.</summary>
    private void Look(RallyPlayer player, int index)
    {
        var camera = new CarCamera { Car = player.Car, Far = 3000, InCar = _inCar[index], HidingLayer = 15 + index };
        if (_players == 2) (camera.ChaseFov, camera.SeatFov) = (52, 42);     // half as high, so less above and below
        var hud = new RallyHud { Rally = _rally, Player = player, Zoom = _players == 2 ? 1.35f : 1, Record = _players == 1 && !_auto ? Record() : null };
        hud.Ticked += () => _announcer.Effect("tick");
        Node place = this;
        if (_players == 2)
        {
            if (_split == null) AddChild(_split = new CanvasLayer { Layer = 0 });
            var half = new SubViewportContainer { Stretch = true, MouseFilter = Control.MouseFilterEnum.Ignore };
            _split.AddChild(half);
            (half.AnchorTop, half.AnchorBottom, half.AnchorRight) = (index * 0.5f, 0.5f + index * 0.5f, 1);
            (half.OffsetTop, half.OffsetBottom, half.OffsetLeft, half.OffsetRight) = (index * 2, index * 2 - 2, 0, 0);
            var port = new SubViewport { Msaa3D = Viewport.Msaa.Msaa4X, RenderTargetUpdateMode = SubViewport.UpdateMode.Always, HandleInputLocally = false, PositionalShadowAtlasSize = 1024 };
            half.AddChild(port);
            place = port;
        }
        place.AddChild(camera);
        place.AddChild(hud);
        camera.MakeCurrent();
        _views.Add(new View(player, camera, hud));
    }

    private SlideCar Car(string model, string driver, string color, bool lights)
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
        if (_level.IsNight && lights) body.AddChild(new CarLights { ShowLenses = !ResourceLoader.Exists(file) });
        AddChild(car);
        _cars.Add(car);
        return car;
    }

    // ------------------------------------------------------------ menu
    private void Menu()
    {
        AddChild(_menu = new CanvasLayer { Layer = 5 });
        var font = new FontVariation { BaseFont = GD.Load<Font>("res://addons/racing/fonts/BarlowCondensed-ExtraBold.ttf"), VariationTransform = new Transform2D(1, 0, 0.14f, 1, 0, 0) };
        var panel = new PanelContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        var box = new StyleBoxFlat { BgColor = new Color(0.05f, 0.06f, 0.08f, 0.78f) };
        box.SetContentMarginAll(18);
        panel.AddThemeStyleboxOverride("panel", box);
        _menu.AddChild(panel);
        panel.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.BottomWide);
        panel.GrowVertical = Control.GrowDirection.Begin;
        var rows = new VBoxContainer();
        panel.AddChild(rows);
        _title = RallyHud.Label(rows, font, 54, new Color("f4efe4"));
        Choices(_playerChoices);
        Choices(_difficulties);
        RallyHud.Label(rows, font, 23, new Color("b9b6ad")).Text =
            "Up and down for players, left and right for difficulty, Enter or A to start, Esc to start over\n"
            + "One player: WASD or arrows, Space handbrake, R back on the road\n"
            + "Two players: the first has WASD, Space and R, the second has the arrows, / and .   Gamepads: A handbrake, Y back on the road\n"
            + "C or the gamepad's view button looks from the driver's seat (, for the second player), and M turns the sound off";

        void Choices(Label[] labels)
        {
            var row = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center };
            row.AddThemeConstantOverride("separation", 46);
            rows.AddChild(row);
            for (int i = 0; i < labels.Length; i++) labels[i] = RallyHud.Label(row, font, 38, new Color("b9b6ad"));
        }
    }

    private void ShowMenu()
    {
        _title.Text = $"Time Rally: {_level.Title}";
        Mark(_playerChoices, new[] { "One player", "Two players" }, _players - 1);
        Mark(_difficulties, Enum.GetNames<Difficulty>(), (int)_difficulty);

        static void Mark(Label[] labels, string[] names, int chosen)
        {
            for (int i = 0; i < labels.Length; i++)
            {
                labels[i].Text = i == chosen ? $"[ {names[i]} ]" : names[i];
                labels[i].AddThemeColorOverride("font_color", new Color(i == chosen ? "ffc93c" : "b9b6ad"));
            }
        }
    }

    public override void _UnhandledInput(InputEvent @event)
    {
        if (_auto || _rally == null || @event.IsEcho()) return;
        bool go = @event.IsActionPressed("ui_accept");
        if (_rally.State == RallyState.Grid)
        {
            int step = (@event.IsActionPressed("ui_right") ? 1 : 0) - (@event.IsActionPressed("ui_left") ? 1 : 0);
            bool other = @event.IsActionPressed("ui_up") || @event.IsActionPressed("ui_down");
            if (step != 0) _difficulty = (Difficulty)Mathf.PosMod((int)_difficulty + step, 3);
            if (other) _players = 3 - _players;
            if (step != 0 || other) SetUp();
            else if (go) _rally.Begin();
        }
        else if (go && _over > 1.5f || @event.IsActionPressed("ui_cancel")) SetUp();
        else if (@event is InputEventKey { Pressed: true, PhysicalKeycode: Key.C }) Switch(0);
        else if (@event is InputEventKey { Pressed: true, PhysicalKeycode: Key.Comma }) Switch(1);
        else if (@event is InputEventJoypadButton { Pressed: true, ButtonIndex: JoyButton.Back } view) Switch(Holder(view.Device));
        else if (@event is InputEventKey { Pressed: true, PhysicalKeycode: Key.M }) AudioServer.SetBusMute(0, !AudioServer.IsBusMute(0));
        else if (@event is InputEventKey { Pressed: true, PhysicalKeycode: Key.R }) _rally.Rescue(_rally.Players[0]);
        else if (@event is InputEventKey { Pressed: true, PhysicalKeycode: Key.Period } && _players == 2) _rally.Rescue(_rally.Players[1]);
        else if (@event is InputEventJoypadButton { Pressed: true, ButtonIndex: JoyButton.Y } button)
            _rally.Rescue(_rally.Players[Holder(button.Device)]);

        int Holder(int pad) => _players == 2 && Input.GetConnectedJoypads().IndexOf(pad) == 1 ? 1 : 0;

        void Switch(int player)
        {
            if (player < _views.Count) _views[player].Camera.InCar = _inCar[player] = !_inCar[player];
        }
    }

    // ------------------------------------------------------------ every tick and frame
    public override void _PhysicsProcess(double delta)
    {
        if (_rally == null) return;
        foreach (SlideCar car in _cars.Cast<SlideCar>())
        {
            if (!car.Visible || car.GetNodeOrNull<CarVisual>("Body/Visual") is not { } visual) continue;
            visual.SteerAngle = car.SteerAngle;
            for (int i = 0; i < 4; i++) visual.SetWheel(i, car.WheelTravel(i), car.WheelSpinRate(i));
            visual.BrakeLampsOn = car.IsBraking;
        }
        if (_auto) Watch();
    }

    public override void _Process(double delta)
    {
        if (_rally == null) return;
        _age += (float)delta;
        _menu.Visible = _rally.State == RallyState.Grid;
        if (_rally.State == RallyState.Over)
        {
            _over += (float)delta;
            if (!_saved && !_auto && _players == 1) Save(_rally.Players[0].Score.Total);
            _saved = true;
        }
        foreach (View v in _views)
        {
            SlideCar car = v.Player.Car;
            Vector3 at = car.GlobalPosition;
            v.Camera.Following = !v.Player.IsDone;
            if (v.Camera.Following) continue;
            v.Camera.GlobalPosition = at + new Vector3(0, 2.2f, 7).Rotated(Vector3.Up, car.GlobalRotation.Y + _over * 0.3f);
            v.Camera.LookAt(at + Vector3.Up * 1.1f);
        }
        if (_auto && Arg("shots") is { } folder) Shoot(folder);
    }

    // ------------------------------------------------------------ best scores
    private const string Scores = "user://time_rally.cfg";

    private int Record()
    {
        using var file = new ConfigFile();
        return file.Load(Scores) == Error.Ok ? file.GetValue(LevelName, _difficulty.ToString(), 0).AsInt32() : 0;
    }

    private void Save(int score)
    {
        if (score <= Record()) return;
        using var file = new ConfigFile();
        file.Load(Scores);
        file.SetValue(LevelName, _difficulty.ToString(), score);
        file.Save(Scores);
    }

    // ------------------------------------------------------------ tests and pictures
    private void Note(RallyPlayer? who, RallyEvent what)
    {
        // Only traffic, walls, the edge of the road and blocking may cost the combo.
        if (what is { What: Moment.ComboLost, Text: "TOUCHED A CAR" } && who?.Car.ContactWith is { } by && _rally.Road.Any(e => e.Car == by && e.Driver is FastDriver)) _unfair++;
        _happened[what.What] = _happened.GetValueOrDefault(what.What) + 1;
        if (_args.Contains("trace") && what.What != Moment.PaceNote)
            GD.Print($"{_rally.Time,5:0.0} s {who?.Name,-8} {who?.Entry.Distance,5:0} m  {what.What}: {what.Text}{(what.Points > 0 ? $" +{what.Points}" : "")}  x{who?.Score.Combo}");
        if (Arg("when")?.Split(',').Contains(what.What.ToString()) == true && _seen.Add(what.What)) _shootAt = _rally.Time + Number("after", 0.5f);
    }

    private void Watch()
    {
        foreach (RallyPlayer p in _rally.Players)
        {
            bool byFast = p.Car.ContactWith is { } other && _rally.Road.Any(e => e.Car == other && e.Driver is FastDriver);
            if (byFast) _touched++;
            if (byFast && p.Car.IsPushed) _unfair++;
            if (p.Entry.Driver is RivalDriver { Park: null } driver)
                driver.Hold = Hold(p, driver);
        }
        _mostSlow = Math.Max(_mostSlow, _cars.Cast<SlideCar>().Count(c => c.Visible));
        if (!_check || _rally.State != RallyState.Over) return;
        bool ok = true;
        foreach (RallyPlayer p in _rally.Players)
        {
            ok &= p.Entry.Rescues == 0 || Arg("manner") != null;
            GD.Print($"{p.Name}: {(p.Finished ? $"finished with {p.Clock:0.0} s left" : $"time up at {p.Entry.Distance:0} m")}, {p.Score.Total} points, best combo x{p.Score.BestCombo}, put back {p.Entry.Rescues} times, "
                + string.Join(", ", Enum.GetValues<Bonus>().Select(b => $"{b} {p.Score.Count(b)}")));
        }
        GD.Print($"{_rally.Plan.Difficulty}, {_rally.Time:0.0} s, clock {string.Join("+", _rally.Plan.Clock)}, at most {_mostSlow} cars. "
            + string.Join(", ", _happened.Where(h => h.Key is not (Moment.PaceNote or Moment.Count)).Select(h => $"{h.Key} {h.Value}")));
        ok &= _unfair == 0;
        GD.Print($"Touched by a fast car for {_touched} ticks, {_unfair} of them pushed the player or cost the combo");
        GD.Print(ok ? "ok" : "FAIL");
        Close(ok ? 0 : 1);
    }

    /// <summary>Where a stand-in drives when a fast car is near. Null for its own line.</summary>
    private float? Hold(RallyPlayer p, RivalDriver driver)
    {
        float side = p.Entry.Side, near = p.FastCarBehind ?? 999, own = MathF.CopySign(1, side == 0 ? 1 : side);
        List<Entrant> road = _rally.Road.Where(e => e != p.Entry).ToList();
        float? Fast(float from, float to) => road.Find(e => e.Driver is FastDriver && e.Distance - p.Entry.Distance > from && e.Distance - p.Entry.Distance < to)?.Side;
        if (Arg("manner") == "brake")
        {
            int left = _braking[p] = near < 12 && _braking.GetValueOrDefault(p) < -300 ? 40 : _braking.GetValueOrDefault(p, -300) - 1;
            driver.ProcessMode = left > 0 ? ProcessModeEnum.Disabled : ProcessModeEnum.Inherit;
            if (left > 0) (p.Car.Gas, p.Car.Brake) = (0, 1);
        }
        bool behindTraffic = road.Any(e => e.Driver is SlowDriver && e.Distance > p.Entry.Distance && e.Distance < p.Entry.Distance + 20 && Math.Abs(e.Side - side) < 2);
        return _args.Contains("block") ? near < 30 ? 0 : null : Arg("manner") switch
        {
            "line" => near < 40 ? driver.Hold ?? side : null,
            "weave" => near < 40 ? MathF.CopySign(2.4f, MathF.Sin(_rally.Time * 2.5f)) : null,
            "brake" => near < 30 ? side : null,
            "late" => near < 9 && Fast(-9, 0) is { } its ? MathF.CopySign(3, its - side) : near < 30 ? 2 * own : null,
            "turn" => Fast(-5.5f, 5.5f) ?? (near < 30 ? 3 * own : null),
            _ => near < 30 && !behindTraffic ? 3 * own : null,
        };
    }

    private void Shoot(string folder)
    {
        bool moments = Arg("when") != null;
        float left = _rally.State == RallyState.Grid ? 0.3f - _age : _over > 0 ? 2.5f - _over : (moments ? _shootAt < 0 ? 999 : _shootAt : _nextShot) - _rally.Time;
        // Without a graphics card drawing is slow, so only the last frames before a picture are drawn. Needs --fixed-fps 60.
        RenderingServer.RenderLoopEnabled = left < 0.1f;
        if (left > 0) return;
        DirAccess.MakeDirRecursiveAbsolute(folder);
        GetViewport().GetTexture().GetImage().SavePng($"{folder}/{_shot++:00}_{_rally.Time:00}s.png");
        if (_over > 0) Close(0);
        else if (_rally.State == RallyState.Grid) _rally.Begin();
        else if (moments) _shootAt = -1;
        else _nextShot += Number("every", 4);
        if (moments && _rally.State == RallyState.Running && _seen.Count == Arg("when")!.Split(',').Length && !_args.Contains("trace")) Close(0);
    }

    /// <summary>Cleans up first, because Godot can complain or crash when it closes with copied resources still around.</summary>
    private async void Close(int code)
    {
        SetProcess(false);
        SetPhysicsProcess(false);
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
