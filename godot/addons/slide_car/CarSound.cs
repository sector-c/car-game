using System;
using Godot;

/// <summary>
/// Engine and tires of the parent SlideCar, by the arcade game's rules for pitch and loudness. The sounds themselves
/// are made here, so there are no files to add. Without Ear it is the player's own car. With Ear it is a car heard from
/// that one, which gets quieter with distance and has no tire sounds.
/// </summary>
[GlobalClass]
public partial class CarSound : Node
{
    private const int Rate = 22050;
    private const float MaxRpm = 9000;
    /// <summary>What an engine with four cylinders would play at 9000 rpm is two octaves higher.</summary>
    private const float LowestNote = 75;

    public SlideCar? Ear { get; set; }
    /// <summary>Loudness of everything, 1 as made.</summary>
    [Export] public float Volume { get; set; } = 1;

    private static AudioStreamWav? _dull, _bright, _skidding, _stones, _crack, _thud;
    private readonly AudioStreamPlayer[] _players = new AudioStreamPlayer[6];
    private float _rpm, _skid, _road, _wobble;
    private int _inAir, _sinceWall = 99, _sinceCar = 99;

    public override void _Ready()
    {
        ProcessPhysicsPriority = 50;
        _dull ??= Loop(EngineNote(5));
        _bright ??= Loop(EngineNote(24));
        _skidding ??= Loop(Noise(2, 1500, 2300));
        _stones ??= Loop(Noise(2, 250, 1100));
        _crack ??= Wav(Fading(Noise(0.12f, 300, 5000), 30), false);
        _thud ??= Wav(Thud(), false);
        AudioStreamWav[] all = { _dull, _bright, _skidding, _stones, _crack, _thud };
        for (int i = 0; i < (Ear == null ? 6 : 2); i++)
        {
            AddChild(_players[i] = new AudioStreamPlayer { Stream = all[i], VolumeDb = -80 });
            if (i < 4) _players[i].Play(GD.Randf() * 0.5f);
        }
    }

    public override void _PhysicsProcess(double delta)
    {
        if (GetParent() is not SlideCar car || !car.IsVisibleInTree()) { Silence(); return; }
        _rpm += (car.Rpm - _rpm) * 0.4f;
        float pitch = Math.Clamp(_rpm / MaxRpm, 0, 1.2f);
        // Out of 127, and louder on the gas at the same engine speed.
        float exhaust = (75 + Math.Min(25, Math.Max(pitch * 127 - 4, 0) * 25 / 72 + 10 * car.Gas)) / 127;
        float engine = (75 + Math.Min(40, pitch * 40 + 10 * car.Gas)) / 127;
        float near = Ear == null || !IsInstanceValid(Ear) ? 1 : Math.Max(127 - 2 * Ear.GlobalPosition.DistanceTo(car.GlobalPosition), 0) / 127;
        for (int i = 0; i < 2; i++)
        {
            _players[i].PitchScale = MathF.Pow(4, pitch);
            // From one recording to the other as it revs up. The gas opens it up too.
            float bright = Math.Clamp(pitch * 0.7f + car.Gas * 0.3f, 0, 1);
            float share = i == 0 ? MathF.Sqrt(1 - bright) * exhaust : MathF.Sqrt(bright) * engine;
            Loud(i, share * near * near * (Ear == null ? 0.3f : 0.12f));
        }
        if (Ear == null) Tires(car);
    }

    private void Tires(SlideCar car)
    {
        float slide = Math.Abs(car.Model.Slide) / car.Tuning.MaxSlide, speed = Math.Clamp(car.SpeedMs / (0.278f * car.Tuning.TopSpeed), 0, 1);
        bool tarmac = car.WheelSurface(2) is Surface.Tarmac or Surface.Tarmac2 or Surface.Tunnel or Surface.Tunnel2;
        _wobble = Mathf.Lerp(_wobble, (float)GD.RandRange(-1.0, 1.0), 0.2f);
        // Tarmac squeals past a fifth of the largest slide. Loose ground rumbles all the time, the faster the louder.
        float skid = car.IsAirborne || !tarmac || car.SpeedMs < 4 ? 0 : Math.Clamp((slide - 0.2f) * 64 + slide * _wobble * 10, 0, 63) / 63;
        if (!car.IsAirborne && tarmac && car.Brake > 0.5f && car.SpeedMs > 8) skid = Math.Max(skid, 0.25f);
        float road = car.IsAirborne || tarmac ? 0 : Math.Clamp(speed * (1.27f + _wobble), 0, 1.27f) / 1.27f;
        Loud(2, (_skid += (skid - _skid) * 0.3f) * 0.3f);
        Loud(3, (_road += (road - _road) * 0.3f) * 0.5f);
        _players[3].PitchScale = 0.8f + speed * 0.5f;

        // Off the gas at high revs, the exhaust cracks now and then.
        if (car.Rpm >= 5000 && car.Gas < 0.5f && GD.Randf() < 0.12f && !_players[4].Playing) Once(4, 0.35f, (float)GD.RandRange(0.7, 1.3));
        if (car.IsAirborne) _inAir++;
        else
        {
            if (_inAir >= 10) Once(5, Math.Min(0.4f + _inAir * 0.015f, 1), 1);
            _inAir = 0;
        }
        // Hits, once each. Scraping along a wall counts as one.
        _sinceWall++; _sinceCar++;
        if (car.WallPush > 0.02f) { if (_sinceWall > 24) Once(5, Math.Min(car.WallPush * 4, 1), 1.3f); _sinceWall = 0; }
        if (car.Contact is { } hit) { if (_sinceCar > 30) Once(5, Math.Min(hit.Length() * 3 + 0.25f, 1), 1.5f); _sinceCar = 0; }
    }

    private void Loud(int i, float amount) => _players[i].VolumeDb = Mathf.LinearToDb(Math.Max(amount * Volume, 0.0001f));

    private void Once(int i, float amount, float pitch)
    {
        Loud(i, amount);
        _players[i].PitchScale = pitch;
        _players[i].Play();
    }

    private void Silence()
    {
        for (int i = 0; i < 4; i++) if (_players[i] != null) Loud(i, 0);
    }

    // ------------------------------------------------------------ making the sounds
    /// <summary>Eight rounds of four slightly different cylinders. More overtones sound brighter.</summary>
    private static float[] EngineNote(int overtones)
    {
        var random = new Random(4);
        float[] cylinder = { 1, 0.82f, 0.94f, 0.76f };
        int beat = (int)(Rate / LowestNote), n = beat * 32;
        var wave = new float[n];
        for (int i = 0; i < n; i++)
        {
            float t = (float)i / beat, sum = 0;
            for (int k = 1; k <= overtones; k++) sum += MathF.Sin(MathF.Tau * k * t) / k;
            sum += MathF.Sin(MathF.PI * t) * 0.5f;                              // half the note, from the uneven firing
            wave[i] = sum * cylinder[(int)t % 4] + (float)(random.NextDouble() - 0.5) * 0.12f;
        }
        return Level(wave);
    }

    /// <summary>Noise between two pitches that joins up at the ends.</summary>
    private static float[] Noise(float seconds, float low, float high)
    {
        var random = new Random(7);
        int n = (int)(Rate * seconds);
        var wave = new float[n];
        float a = 1 - MathF.Exp(-MathF.Tau * high / Rate), b = 1 - MathF.Exp(-MathF.Tau * low / Rate), one = 0, two = 0, slow = 0;
        var raw = new float[n];
        for (int i = 0; i < n; i++) raw[i] = (float)random.NextDouble() * 2 - 1;
        for (int i = -n / 2; i < n; i++)                                     // a run-up, so the filters fit the start of the loop
        {
            one += (raw[(i + n) % n] - one) * a;
            two += (one - two) * a;
            slow += (two - slow) * b;
            if (i >= 0) wave[i] = two - slow;
        }
        return Level(wave);
    }

    private static float[] Fading(float[] wave, float quickly)
    {
        for (int i = 0; i < wave.Length; i++) wave[i] *= MathF.Exp(-quickly * i / Rate);
        return wave;
    }

    private static float[] Thud()
    {
        float[] wave = Fading(Noise(0.3f, 60, 900), 22);
        float turn = 0;
        for (int i = 0; i < wave.Length; i++)
        {
            float t = (float)i / Rate;
            turn += (40 + 90 * MathF.Exp(-14 * t)) / Rate;
            wave[i] = wave[i] * 0.6f + MathF.Sin(MathF.Tau * turn) * MathF.Exp(-12 * t) * Math.Min(1, (wave.Length - i) / 400f);
        }
        return Level(wave);
    }

    private static float[] Level(float[] wave)
    {
        float top = 0;
        foreach (float x in wave) top = Math.Max(top, Math.Abs(x));
        for (int i = 0; i < wave.Length; i++) wave[i] *= 0.9f / top;
        return wave;
    }

    private static AudioStreamWav Loop(float[] wave) => Wav(wave, true);

    private static AudioStreamWav Wav(float[] wave, bool loop)
    {
        var bytes = new byte[wave.Length * 2];
        for (int i = 0; i < wave.Length; i++) BitConverter.TryWriteBytes(bytes.AsSpan(i * 2), (short)(wave[i] * 32767));
        return new AudioStreamWav
        {
            Format = AudioStreamWav.FormatEnum.Format16Bits, MixRate = Rate, Data = bytes,
            LoopMode = loop ? AudioStreamWav.LoopModeEnum.Forward : AudioStreamWav.LoopModeEnum.Disabled, LoopEnd = wave.Length,
        };
    }
}
