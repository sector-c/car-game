using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace LevelKit;

/// <summary>
/// Shows the co-driver's calls of a level as a row of icons, the next one first and largest, with the latest call in
/// words under it. A call appears when the level says it is due and goes when the car has driven through it.
/// Place it with its anchors: the row is centered on its width and hangs from its top edge.
/// </summary>
[GlobalClass]
public partial class PaceNoteStrip : Control
{
    /// <summary>The level whose calls it shows.</summary>
    [Export] public Level? Level { get => _level; set => Listen(value); }
    /// <summary>Height of the next call's icon. The ones after it are smaller.</summary>
    [Export] public float IconSize { get; set; } = 100;
    /// <summary>The most calls in the row.</summary>
    [Export(PropertyHint.Range, "1,8")] public int Most { get; set; } = 4;
    /// <summary>The words under the icons. No font leaves them out.</summary>
    [Export] public Font? Font { get; set; }
    [Export] public int FontSize { get; set; } = 34;
    [Export] public Color FontColor { get; set; } = new("f4efe4");

    private const string Icons = "res://addons/level_kit/pace_notes/";
    private const float Farthest = 600, WordSeconds = 2.5f;        // a call farther off than this is from before a restart
    private readonly List<PaceNote> _shown = new();
    private readonly Dictionary<string, Texture2D> _pictures = new();      // drawing does not keep a picture alive
    private Level? _level;
    private string _words = "";
    private float _age = 9;

    public override void _Ready() => MouseFilter = MouseFilterEnum.Ignore;

    public override void _ExitTree() => Level = null;

    /// <summary>Empties the row, for a restart.</summary>
    public void Clear()
    {
        _shown.Clear();
        _age = WordSeconds;
        QueueRedraw();
    }

    private void Listen(Level? level)
    {
        if (IsInstanceValid(_level)) _level!.PaceNoteDue -= Add;
        _level = level;
        if (_level != null) _level.PaceNoteDue += Add;
        Clear();
    }

    private void Add(int index)
    {
        PaceNote note = _level!.PaceNotes[index];
        // Two calls that come at once are read as one.
        _words = note.Into && _age < 0.3f ? $"{_words} and {note.Call}" : note.Call;
        _age = 0;
        if (!_shown.Contains(note)) _shown.Add(note);
        QueueRedraw();
    }

    public override void _Process(double delta)
    {
        if (_level == null) return;
        bool worded = _age < WordSeconds;
        _age += (float)delta;
        int gone = _shown.RemoveAll(n => _level.Until(n.End) < 0 || _level.Until(n.At) > Farthest);
        if (gone > 0 || worded) QueueRedraw();
    }

    public override void _Draw()
    {
        PaceNote[] row = _shown.Take(Most).ToArray();
        var parts = new List<(Texture2D Icon, float Size, float Advance, float Alpha)>();
        for (int i = 0; i < row.Length; i++)
        {
            float size = IconSize * (i == 0 ? 1 : 0.74f), alpha = i == 0 ? 1 : 0.85f;
            if (i > 0 && row[i].Into) parts.Add((Icon("and"), IconSize * 0.5f, IconSize * 0.36f, alpha));
            else if (i > 0) parts.Add((Icon("and"), 0, IconSize * 0.22f, 0));
            // What changes in the corner follows its arrow, half as large.
            for (int k = 0; k < row[i].Icons.Count; k++)
            {
                float s = size * (k == 0 ? 1 : 0.62f);
                parts.Add((Icon(row[i].Icons[k]), s, s, alpha));
            }
        }
        float x = (Size.X - parts.Sum(p => p.Advance)) / 2;
        foreach ((Texture2D icon, float size, float advance, float alpha) in parts)
        {
            if (size > 0) DrawTextureRect(icon, new Rect2(x + (advance - size) / 2, (IconSize - size) / 2, size, size), false, new Color(1, 1, 1, alpha));
            x += advance;
        }
        if (Font == null || _age >= WordSeconds) return;
        var at = new Vector2(0, IconSize + 6 + Font.GetAscent(FontSize));
        float fade = Math.Clamp((WordSeconds - _age) * 4, 0, 1);
        DrawStringOutline(Font, at, _words, HorizontalAlignment.Center, Size.X, FontSize, 7, new Color(0.04f, 0.04f, 0.06f, 0.85f * fade));
        DrawString(Font, at, _words, HorizontalAlignment.Center, Size.X, FontSize, FontColor with { A = fade });
    }

    private Texture2D Icon(string name) => _pictures.TryGetValue(name, out Texture2D? t) ? t : _pictures[name] = GD.Load<Texture2D>($"{Icons}{name}.svg");
}
