using System.Collections.Generic;
using Godot;

namespace TimeRally;

/// <summary>Says and plays what happens. One line at a time: an urgent one cuts in, and others are left out while it talks.</summary>
public partial class Announcer : Node
{
    private readonly AudioStreamPlayer _voice = new(), _effects = new() { Stream = new AudioStreamPolyphonic { Polyphony = 8 }, VolumeDb = -4 };
    private readonly Dictionary<string, AudioStream> _clips = new();
    private int _importance;
    private string _next = "";
    private float _waited;

    public TimeRally? Rally { get; private set; }

    public override void _Ready()
    {
        AddChild(_voice);
        AddChild(_effects);
        _effects.Play();
    }

    public void Listen(TimeRally rally)
    {
        Rally = rally;
        _next = "";
        rally.Happened += (_, what) => Hear(what);
    }

    /// <summary>A plain effect, such as tick.</summary>
    public void Effect(string name)
    {
        if (_effects.GetStreamPlayback() is AudioStreamPlaybackPolyphonic mix) mix.PlayStream(Clip("fx_" + name));
    }

    private void Hear(RallyEvent what)
    {
        string effect = what.What switch
        {
            Moment.Count => "tick", Moment.Bonus or Moment.ComboStolen => "bonus", Moment.ComboLost => "combo_lost",
            Moment.Checkpoint or Moment.Finished => "checkpoint", Moment.TimeUp => "time_up", Moment.GiveWay => "horn", _ => "",
        };
        if (effect != "") Effect(effect);
        if (what.Line == "") return;
        int importance = what.What switch
        {
            Moment.Finished or Moment.TimeUp or Moment.Count => 4, Moment.Checkpoint or Moment.FastCar or Moment.CheckBehind or Moment.GiveWay => 3,
            Moment.WrongWay or Moment.Crash => 2, _ => 1,
        };
        if (!_voice.Playing || importance > _importance) Say(what.Line, importance);
        else if (importance > 1 || what.Line is not "overtake") (_next, _waited) = (what.Line, 0);
    }

    public override void _Process(double delta)
    {
        // A line that had to wait too long is old news.
        if (_next == "" || (_waited += (float)delta) > 1.2f) _next = "";
        else if (!_voice.Playing) Say(_next, 1);
    }

    private void Say(string line, int importance)
    {
        (_importance, _next) = (importance, "");
        _voice.Stream = Clip(line);
        _voice.Play();
    }

    private AudioStream Clip(string name) => _clips.TryGetValue(name, out AudioStream? clip) ? clip : _clips[name] = GD.Load<AudioStream>($"res://addons/time_rally/sounds/{name}.ogg");
}
