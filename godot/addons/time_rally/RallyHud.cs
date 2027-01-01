using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using LevelKit;

namespace TimeRally;

/// <summary>
/// What one player reads: clock, score, combo, bonuses, warnings and the results. In split screen each half has its own.
/// A mirror opens while a fast car comes up from behind. It only shows things; the scene decides what happens.
/// </summary>
public partial class RallyHud : CanvasLayer
{
    private static readonly Color Ink = new("f4efe4"), Quiet = new("b9b6ad"), Accent = new("ffc93c"), Good = new("7be08a"), Bad = new("ff5a5a"), Panel = new(0.05f, 0.06f, 0.08f, 0.78f);
    private const float Height = 648;       // everything is laid out for this height, then scaled to the picture

    public required TimeRally Rally { get; init; }
    public required RallyPlayer Player { get; init; }
    /// <summary>How big everything is, for a half screen that should not shrink to half size.</summary>
    public float Zoom { get; init; } = 1;
    /// <summary>The best score before this drive. Shown with the results when it is set.</summary>
    public int? Record { get; set; }

    private readonly Control _root = new() { MouseFilter = Control.MouseFilterEnum.Ignore };
    private readonly Control _driving = new() { MouseFilter = Control.MouseFilterEnum.Ignore };
    private readonly List<(Label Label, float Age)> _news = new();
    private FontVariation _font = null!;
    private Label _clock = null!, _score = null!, _combo = null!, _speed = null!, _middle = null!, _call = null!, _warning = null!, _next = null!;
    private ColorRect _bar = null!, _fill = null!;
    private VBoxContainer _list = null!;
    private PanelContainer _results = null!, _mirror = null!;
    private StyleBoxFlat _frame = null!;
    private SubViewport _back = null!;
    private Camera3D _backCamera = null!;
    private float _middleAge = 9, _callAge = 9, _warningAge = 9, _pulse, _shown;
    private int _seconds = -1, _lastCombo = 1;

    /// <summary>A whole second of the last five has begun.</summary>
    public event Action? Ticked;

    public override void _Ready()
    {
        _font = new FontVariation { BaseFont = GD.Load<Font>("res://addons/racing/fonts/BarlowCondensed-ExtraBold.ttf"), VariationTransform = new Transform2D(1, 0, 0.14f, 1, 0, 0) };
        AddChild(_root);
        _root.AddChild(_driving);
        _driving.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        _score = Write(66, Ink, Control.LayoutPreset.TopLeft, new Vector2(32, 6));
        _combo = Write(58, Accent, Control.LayoutPreset.TopLeft, new Vector2(32, 76));
        _list = new VBoxContainer { Position = new Vector2(34, 150), MouseFilter = Control.MouseFilterEnum.Ignore };
        _list.AddThemeConstantOverride("separation", -4);
        _driving.AddChild(_list);
        _clock = Write(92, Ink, Control.LayoutPreset.CenterTop, new Vector2(0, -2), HorizontalAlignment.Center);
        _bar = new ColorRect { Color = new Color(0, 0, 0, 0.55f) };
        _fill = new ColorRect { Color = Accent, Position = Vector2.One * 2, Size = new Vector2(0, 6) };
        _driving.AddChild(_bar);
        _bar.SetAnchorsPreset(Control.LayoutPreset.CenterTop);
        (_bar.OffsetLeft, _bar.OffsetRight, _bar.OffsetTop, _bar.OffsetBottom) = (-120, 120, 104, 114);
        _bar.AddChild(_fill);
        _next = Write(24, Quiet, Control.LayoutPreset.CenterTop, new Vector2(0, 114), HorizontalAlignment.Center);
        _call = Write(36, Ink, Control.LayoutPreset.CenterTop, new Vector2(0, 142), HorizontalAlignment.Center);
        _warning = Write(Zoom > 1 ? 46 : 64, Accent, Control.LayoutPreset.CenterTop, new Vector2(0, Zoom > 1 ? 174 : 182), HorizontalAlignment.Center);
        _speed = Write(76, Ink, Control.LayoutPreset.BottomRight, new Vector2(-36, -104), HorizontalAlignment.Right);
        _middle = Write(190, Accent, Control.LayoutPreset.Center, new Vector2(0, -190), HorizontalAlignment.Center);
        Mirror();
        _results = new PanelContainer { Visible = false, MouseFilter = Control.MouseFilterEnum.Ignore };
        _results.AddThemeStyleboxOverride("panel", Box(Panel, 24, 10));
        _root.AddChild(_results);
        Rally.Happened += Hear;
    }

    public override void _ExitTree() => Rally.Happened -= Hear;

    private void Mirror()
    {
        // It uses the world of the viewport this is in, so the mirror shows the same road.
        _back = new SubViewport { Size = new Vector2I(420, 120), RenderTargetUpdateMode = SubViewport.UpdateMode.Disabled, PositionalShadowAtlasSize = 0 };
        _backCamera = new Camera3D { Fov = 26, Far = 400 };
        _back.AddChild(_backCamera);
        AddChild(_back);
        _mirror = new PanelContainer { Visible = false, MouseFilter = Control.MouseFilterEnum.Ignore };
        _frame = Box(Accent, 5, 8);
        _mirror.AddThemeStyleboxOverride("panel", _frame);
        _mirror.AddChild(new TextureRect { Texture = _back.GetTexture(), FlipH = true, CustomMinimumSize = new Vector2(350, 100), ExpandMode = TextureRect.ExpandModeEnum.IgnoreSize });
        _driving.AddChild(_mirror);
        _mirror.SetAnchorsPreset(Control.LayoutPreset.TopRight);
        (_mirror.OffsetLeft, _mirror.OffsetRight, _mirror.OffsetTop, _mirror.OffsetBottom) = (-386, -26, 22, 132);
    }

    private void Hear(RallyPlayer? who, RallyEvent what)
    {
        if (who != null && who != Player) return;
        switch (what.What)
        {
            case Moment.Count or Moment.TimeUp or Moment.Finished:
                Middle(what.Text, what.What == Moment.TimeUp ? Bad : Accent);
                break;
            case Moment.Bonus:
                News($"{what.Text}  +{what.Points:N0}", Good);
                break;
            case Moment.ComboStolen or Moment.Checkpoint:
                News(what.Text, Accent);
                break;
            case Moment.ComboLost:
                News(what.Text, Bad);
                break;
            case Moment.Missed:
                News(what.Text, Quiet);
                break;
            case Moment.PaceNote:
                (_call.Text, _callAge) = (what.Text, 0);
                break;
            case Moment.Crash or Moment.FastCar:
                (_warning.Text, _warningAge) = (what.Text, 0);
                break;
        }
    }

    private void Middle(string text, Color color)
    {
        (_middle.Text, _middleAge) = (text, 0);
        _middle.AddThemeColorOverride("font_color", color);
    }

    private void News(string text, Color color)
    {
        Label label = Row(_list, 34, color);
        label.Text = text;
        label.HorizontalAlignment = HorizontalAlignment.Left;
        _list.MoveChild(label, 0);
        _news.Insert(0, (label, 0));
        while (_news.Count > 5) Drop(_news.Count - 1);
    }

    private void Drop(int i)
    {
        _news[i].Label.QueueFree();
        _news.RemoveAt(i);
    }

    public override void _Process(double delta)
    {
        float dt = (float)delta;
        Vector2 size = GetViewport().GetVisibleRect().Size;
        float scale = size.Y / Height * Zoom;
        (_root.Scale, _root.Size) = (Vector2.One * scale, size / scale);
        _middleAge += dt;
        _callAge += dt;
        _warningAge += dt;
        for (int i = _news.Count - 1; i >= 0; i--)
        {
            _news[i] = (_news[i].Label, _news[i].Age + dt);
            _news[i].Label.Modulate = new Color(1, 1, 1, Math.Clamp((3.2f - _news[i].Age) * 2, 0, 1));
            if (_news[i].Age > 3.2f) Drop(i);
        }
        _middle.Visible = _middleAge < 0.95f;
        _driving.Visible = Rally.State != RallyState.Grid && (!Player.IsDone || _middleAge < 1.3f);
        if (_driving.Visible) Driving(dt);
        else _back.RenderTargetUpdateMode = SubViewport.UpdateMode.Disabled;
        bool over = Player.IsDone && !_driving.Visible;
        if (over && !_results.Visible) _shown = 0;
        _results.Visible = over;
        // Again while the other player is still scoring.
        if (over && (_shown -= dt) <= 0)
        {
            _shown = 0.5f;
            Results();
        }
    }

    private void Driving(float dt)
    {
        RallyPlayer p = Player;
        Level level = Rally.Level;
        _score.Text = $"{p.Score.Total:N0}";
        if (p.Score.Combo != _lastCombo) (_lastCombo, _pulse) = (p.Score.Combo, 1);
        _pulse = Math.Max(_pulse - dt * 4, 0);
        _combo.Text = p.Score.Combo > 1 ? $"x{p.Score.Combo}" : "";
        _combo.Scale = Vector2.One * (1 + _pulse * 0.35f);
        bool low = p.Clock < 5.95f && Rally.State == RallyState.Running && !p.IsDone;
        int seconds = (int)Math.Ceiling(p.Clock);
        if (low && seconds != _seconds && seconds is > 0 and <= 5) Ticked?.Invoke();
        _seconds = seconds;
        _clock.Text = FormattableString.Invariant($"{Math.Floor(p.Clock * 10) / 10:0.0}");
        _clock.AddThemeColorOverride("font_color", low ? Bad : Ink);
        _speed.Text = $"{p.Car.SpeedMs * 3.6f:0} km/h";

        bool last = p.NextCheckpoint >= level.Checkpoints.Count;
        float from = p.NextCheckpoint == 0 ? level.DistanceAlong(level.Start.Origin) : level.Checkpoints[p.NextCheckpoint - 1];
        float to = last ? level.FinishAt : level.Checkpoints[p.NextCheckpoint];
        _fill.Size = new Vector2(236 * Math.Clamp((p.Entry.Distance - from) / (to - from), 0, 1), 6);
        _next.Text = $"{(last ? "Finish" : $"Checkpoint {p.NextCheckpoint + 1}")} in {Math.Max(to - p.Entry.Distance, 0):0} m";
        _call.Visible = _callAge < 2.5f;

        // Only one warning at a time, the most urgent one.
        bool blink = Time.GetTicksMsec() / 180 % 2 == 0;
        (string text, Color color) = p.WrongWay ? ("WRONG WAY", blink ? Bad : Ink)
            : p.IsBlocking ? ("GIVE WAY", blink ? Bad : Ink)
            : p.Trap >= 0 ? ($"STAY ABOVE {Rally.Plan.Traps[p.Trap].Kmh:0}", Accent)
            : p.FastCarBehind is < 38 ? ("CHECK BEHIND", Accent)
            : _warningAge < 1.8f ? (_warning.Text, Accent) : ("", Accent);
        if (text != "") _warning.Text = text;
        _warning.Visible = text != "" && !_middle.Visible;
        _warning.AddThemeColorOverride("font_color", color);

        bool behind = p.FastCarBehind != null;
        _mirror.Visible = behind;
        _back.RenderTargetUpdateMode = behind ? SubViewport.UpdateMode.WhenVisible : SubViewport.UpdateMode.Disabled;
        if (!behind) return;
        _frame.BgColor = p.IsBlocking ? Bad : Accent;
        Vector3 eye = p.Car.GlobalPosition + p.Car.GlobalBasis * new Vector3(0, 1.9f, 1.6f);
        // Along the road rather than straight back, so that the fast car stays in the picture in bends.
        Vector3 look = level.ToGlobal(level.At(Math.Max(p.Entry.Distance - 25, 0), p.Entry.Side * 0.5f).Origin) + Vector3.Up * 0.8f;
        if (eye.DistanceTo(look) > 2) _backCamera.LookAtFromPosition(eye, look);
    }

    private void Results()
    {
        foreach (Node old in _results.GetChildren())
        {
            _results.RemoveChild(old);
            old.QueueFree();
        }
        var rows = new VBoxContainer();
        rows.AddThemeConstantOverride("separation", -2);
        _results.AddChild(rows);
        RallyPlayer p = Player;
        RallyPlayer? other = Rally.Players.FirstOrDefault(o => o != p);
        bool over = Rally.State == RallyState.Over;
        string verdict = other == null || !over ? p.Finished ? "Finished!" : "Game over"
            : p.Score.Total > other.Score.Total ? "You win!" : p.Score.Total == other.Score.Total ? "A tie!" : $"{other.Name} wins";
        Row(rows, 54, p.Finished || over && other != null && p.Score.Total > other.Score.Total ? Accent : Ink).Text = verdict;
        Row(rows, 78, Ink).Text = $"{p.Score.Total:N0}";
        if (Record is { } best) Row(rows, 28, p.Score.Total > best ? Accent : Quiet).Text = p.Score.Total > best ? "New best score!" : $"Best {best:N0}";
        var table = new GridContainer { Columns = 4, SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter };
        table.AddThemeConstantOverride("h_separation", 20);
        table.AddThemeConstantOverride("v_separation", -4);
        rows.AddChild(table);
        foreach ((string name, string value) in new[]
        {
            ("Overtakes", $"{p.Score.Count(Bonus.Overtake)}"), ("Drifts", $"{p.Score.Count(Bonus.Drift)}"),
            ("Jumps", $"{p.Score.Count(Bonus.Jump)}"), ("Give ways", $"{p.Score.Count(Bonus.GiveWay)}"),
            ("Speed bonuses", $"{p.Score.Count(Bonus.Speed)}"), ("Speed traps", $"{p.Score.Count(Bonus.SpeedTrap)}"),
            ("Best combo", $"x{p.Score.BestCombo}"), ("Time left", p.Finished ? FormattableString.Invariant($"{p.Clock:0.0} s") : "None"),
        })
        {
            Row(table, 30, Quiet).HorizontalAlignment = HorizontalAlignment.Left;
            ((Label)table.GetChild(-1)).Text = name;
            Row(table, 30, Ink).HorizontalAlignment = HorizontalAlignment.Right;
            ((Label)table.GetChild(-1)).Text = value;
        }
        Row(rows, 24, Quiet).Text = over ? "Enter or A to drive again" : $"{other?.Name} is still driving";
        _results.ResetSize();
        _results.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.Center);
        _results.GrowHorizontal = _results.GrowVertical = Control.GrowDirection.Both;
    }

    private Label Write(int size, Color color, Control.LayoutPreset corner, Vector2 at, HorizontalAlignment align = HorizontalAlignment.Left)
    {
        Label label = Row(_driving, size, color);
        label.HorizontalAlignment = align;
        label.SetAnchorsPreset(corner);
        label.GrowHorizontal = align switch { HorizontalAlignment.Right => Control.GrowDirection.Begin, HorizontalAlignment.Center => Control.GrowDirection.Both, _ => Control.GrowDirection.End };
        (label.OffsetLeft, label.OffsetRight, label.OffsetTop, label.OffsetBottom) = (at.X, at.X, at.Y, at.Y);
        return label;
    }

    private Label Row(Control on, int size, Color color) => Label(on, _font, size, color);

    /// <summary>Outlined lettering, also for a menu that should match.</summary>
    public static Label Label(Control on, Font font, int size, Color color)
    {
        var label = new Label { HorizontalAlignment = HorizontalAlignment.Center };
        label.AddThemeFontOverride("font", font);
        label.AddThemeFontSizeOverride("font_size", size);
        label.AddThemeColorOverride("font_color", color);
        label.AddThemeColorOverride("font_outline_color", new Color(0.04f, 0.04f, 0.06f, 0.85f));
        label.AddThemeConstantOverride("outline_size", 4 + size / 10);
        on.AddChild(label);
        return label;
    }

    private static StyleBoxFlat Box(Color color, int padding, int corner)
    {
        var box = new StyleBoxFlat { BgColor = color };
        box.SetContentMarginAll(padding);
        box.SetCornerRadiusAll(corner);
        return box;
    }
}
