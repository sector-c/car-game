using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Racing;

/// <summary>
/// What the player reads during a race: the menu before it, the countdown, position, gaps, speed, corner calls and
/// the results. Set Race for every new race. It only shows things; the scene decides what happens.
/// </summary>
public partial class RaceHud : CanvasLayer
{
    private static readonly Color Ink = new("f4efe4"), Quiet = new("b9b6ad"), Accent = new("ffc93c"), Panel = new(0.05f, 0.06f, 0.08f, 0.78f);

    public Race? Race { get; set; }
    public string Title { get; set; } = "";
    public Difficulty Difficulty { get; set; } = Difficulty.Medium;
    public RivalStyle Style { get; set; } = RivalStyle.Racing;

    private readonly Control _driving = new(), _menu = new(), _results = new();
    private readonly List<(Label Name, Label Gap)> _rows = new();
    private readonly Label[] _choices = new Label[3], _styles = new Label[2];
    private FontVariation _font = null!;
    private Label _place = null!, _of = null!, _time = null!, _speed = null!, _middle = null!, _call = null!, _title = null!;
    private GridContainer _table = null!;
    private Label _verdict = null!;
    private float _middleAge = 9, _callAge = 9;
    private string _shown = "";

    public override void _Ready()
    {
        _font = new FontVariation { BaseFont = GD.Load<Font>("res://addons/racing/fonts/BarlowCondensed-ExtraBold.ttf"), VariationTransform = new Transform2D(1, 0, 0.14f, 1, 0, 0) };
        foreach (Control c in new[] { _driving, _menu, _results })
        {
            c.MouseFilter = Control.MouseFilterEnum.Ignore;
            AddChild(c);
            c.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);
        }
        _place = Write(_driving, 120, Ink, Control.LayoutPreset.TopLeft, new Vector2(34, 2));
        _of = Write(_driving, 44, Quiet, Control.LayoutPreset.TopLeft, new Vector2(104, 72));
        for (int i = 0; i < 8; i++)
            _rows.Add((Write(_driving, 27, Ink, Control.LayoutPreset.TopLeft, new Vector2(38, 142 + i * 32)),
                Write(_driving, 27, Quiet, Control.LayoutPreset.TopLeft, new Vector2(150, 142 + i * 32))));
        _time = Write(_driving, 46, Ink, Control.LayoutPreset.TopRight, new Vector2(-36, 18), HorizontalAlignment.Right);
        _speed = Write(_driving, 76, Ink, Control.LayoutPreset.BottomRight, new Vector2(-36, -104), HorizontalAlignment.Right);
        _call = Write(_driving, 46, Accent, Control.LayoutPreset.CenterTop, new Vector2(0, 20), HorizontalAlignment.Center);
        _middle = Write(_driving, 210, Accent, Control.LayoutPreset.Center, new Vector2(0, -230), HorizontalAlignment.Center);

        VBoxContainer card = Card(_menu, Control.LayoutPreset.BottomWide, 26);
        _title = Row(card, 62, Ink);
        foreach (Label[] labels in new[] { _styles, _choices })
        {
            var choices = new HBoxContainer { Alignment = BoxContainer.AlignmentMode.Center };
            choices.AddThemeConstantOverride("separation", 54);
            card.AddChild(choices);
            for (int i = 0; i < labels.Length; i++) labels[i] = Row(choices, 46, Quiet);
        }
        Row(card, 25, Quiet).Text = "Up and down for the kind of rivals, left and right for how fast, Enter or A to start\nW S gas and brake   A D steer   Space handbrake   R back on the road\nC driver's seat   M sound   Esc start over";

        VBoxContainer board = Card(_results, Control.LayoutPreset.Center, 30);
        _verdict = Row(board, 74, Accent);
        _table = new GridContainer { Columns = 4, SizeFlagsHorizontal = Control.SizeFlags.ShrinkCenter };
        _table.AddThemeConstantOverride("h_separation", 34);
        board.AddChild(_table);
        Row(board, 25, Quiet).Text = "Enter or A to race again";
    }

    /// <summary>Shows a corner call for a moment.</summary>
    public void Call(string text) => (_call.Text, _callAge) = (text, 0);

    /// <summary>Connect this to Race.Counted.</summary>
    public void Count(int number) => (_middle.Text, _middleAge) = (number == 0 ? "GO!" : $"{number}", 0);

    public override void _Process(double delta)
    {
        if (Race?.Player is not { } you) return;
        _middleAge += (float)delta;
        _callAge += (float)delta;
        bool finished = you.Time != null;
        _menu.Visible = Race.State == RaceState.Grid;
        _driving.Visible = !_menu.Visible && !finished;
        _results.Visible = finished;
        _title.Text = Title;
        for (int i = 0; i < 3; i++) Choice(_choices[i], $"{(Difficulty)i}", (int)Difficulty == i);
        for (int i = 0; i < 2; i++) Choice(_styles[i], $"{(RivalStyle)i} rivals", (int)Style == i);
        if (_driving.Visible) Driving(you);
        if (finished) Results(you);
    }

    private static void Choice(Label label, string text, bool on)
    {
        label.Text = on ? $"[ {text} ]" : text;
        label.AddThemeColorOverride("font_color", on ? Accent : Quiet);
    }

    private void Driving(Entrant you)
    {
        _place.Text = $"{you.Position}";
        _of.Text = $"/ {Race!.Entrants.Count}";
        _time.Text = Clock(Race.Time);
        _speed.Text = $"{you.Car.SpeedMs * 3.6f:0} km/h";
        _middle.Visible = _middleAge < 0.95f;
        _middle.Modulate = new Color(1, 1, 1, Math.Clamp((0.95f - _middleAge) * 4, 0, 1));
        _call.Visible = _callAge < 2.5f;
        int i = 0;
        foreach (Entrant e in Race.Order.Take(_rows.Count))
        {
            (Label name, Label gap) = _rows[i++];
            name.Text = $"{e.Position}  {e.Name}";
            name.AddThemeColorOverride("font_color", e == you ? Accent : Ink);
            gap.Text = e == you || Race.Time < 2 ? "" : e.Time != null ? "Finished" : Gap(e, you);
        }
        for (; i < _rows.Count; i++) _rows[i].Name.Text = _rows[i].Gap.Text = "";
    }

    /// <summary>Seconds between a car and the player, by the speed of whichever is behind. Minus is ahead.</summary>
    private static string Gap(Entrant other, Entrant you)
    {
        float meters = you.Distance - other.Distance;
        float seconds = meters / Math.Max((meters > 0 ? you : other).Car.SpeedMs, 10);
        return seconds.ToString("+0.0;-0.0;0.0", System.Globalization.CultureInfo.InvariantCulture);
    }

    private void Results(Entrant you)
    {
        Entrant[] order = Race!.Order.ToArray();
        string now = string.Concat(order.Select(e => $"{e.Name}{e.Time}"));
        if (now == _shown) return;
        _shown = now;
        _verdict.Text = you.Position switch { 1 => "You win!", 2 => "2nd place", 3 => "3rd place", _ => $"{you.Position}th place" };
        foreach (Node old in _table.GetChildren())
        {
            _table.RemoveChild(old);
            old.QueueFree();
        }
        foreach (Entrant e in order)
        {
            Color color = e == you ? Accent : Ink;
            Row(_table, 38, color).Text = $"{e.Position}";
            Row(_table, 38, color).Text = e.Name;
            Label time = Row(_table, 38, color), gap = Row(_table, 38, Quiet);
            time.Text = e.Time is { } t ? Clock(t) : "Driving";
            gap.Text = e.Time is { } s && order[0].Time is { } first && e != order[0] ? FormattableString.Invariant($"+{s - first:0.00}") : "";
            time.HorizontalAlignment = gap.HorizontalAlignment = HorizontalAlignment.Right;
            time.CustomMinimumSize = gap.CustomMinimumSize = new Vector2(120, 0);
        }
    }

    private static string Clock(float seconds) => FormattableString.Invariant($"{(int)(seconds / 60)}:{seconds % 60:00.00}");

    private Label Write(Control on, int size, Color color, Control.LayoutPreset corner, Vector2 at, HorizontalAlignment align = HorizontalAlignment.Left)
    {
        Label label = Row(on, size, color);
        label.HorizontalAlignment = align;
        label.SetAnchorsPreset(corner);
        label.Position = at;
        label.GrowHorizontal = align switch { HorizontalAlignment.Right => Control.GrowDirection.Begin, HorizontalAlignment.Center => Control.GrowDirection.Both, _ => Control.GrowDirection.End };
        (label.OffsetLeft, label.OffsetRight, label.OffsetTop, label.OffsetBottom) = (at.X, at.X, at.Y, at.Y);
        return label;
    }

    private Label Row(Control on, int size, Color color)
    {
        var label = new Label { HorizontalAlignment = HorizontalAlignment.Center };
        label.AddThemeFontOverride("font", _font);
        label.AddThemeFontSizeOverride("font_size", size);
        label.AddThemeColorOverride("font_color", color);
        label.AddThemeColorOverride("font_outline_color", new Color(0.04f, 0.04f, 0.06f, 0.85f));
        label.AddThemeConstantOverride("outline_size", 4 + size / 10);
        on.AddChild(label);
        return label;
    }

    private static VBoxContainer Card(Control on, Control.LayoutPreset where, int padding)
    {
        var panel = new PanelContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        var box = new StyleBoxFlat { BgColor = Panel };
        box.SetContentMarginAll(padding);
        box.SetCornerRadiusAll(where == Control.LayoutPreset.Center ? 10 : 0);
        panel.AddThemeStyleboxOverride("panel", box);
        on.AddChild(panel);
        panel.SetAnchorsPreset(where);
        (panel.OffsetLeft, panel.OffsetRight, panel.OffsetTop, panel.OffsetBottom) = (0, 0, 0, 0);
        panel.GrowHorizontal = Control.GrowDirection.Both;
        panel.GrowVertical = where == Control.LayoutPreset.Center ? Control.GrowDirection.Both : Control.GrowDirection.Begin;
        var rows = new VBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
        panel.AddChild(rows);
        return rows;
    }
}
