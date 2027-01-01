using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using LevelKit;
using Racing;

namespace TimeRally;

public enum RallyState { Grid, Countdown, Running, Over }

public enum Moment { Count, Bonus, ComboLost, ComboStolen, Checkpoint, Missed, FastCar, CheckBehind, GiveWay, WrongWay, Crash, PaceNote, Finished, TimeUp }

/// <summary>Something to show or say. Line is the announcer's clip in sounds/, empty for none.</summary>
public readonly record struct RallyEvent(Moment What, string Text, string Line = "", int Points = 0);

/// <summary>One player in a time rally, with their own clock, score and combo.</summary>
public sealed class RallyPlayer
{
    public required Entrant Entry { get; init; }
    public RallyScore Score { get; } = new();
    public string Name => Entry.Name;
    public SlideCar Car => Entry.Car;

    /// <summary>Seconds left.</summary>
    public float Clock { get; internal set; }
    /// <summary>The next checkpoint's place in Level.Checkpoints. After the last one comes the finish.</summary>
    public int NextCheckpoint { get; internal set; }
    public bool Finished { get; internal set; }
    public bool TimeUp { get; internal set; }
    public bool IsDone => Finished || TimeUp;
    public bool WrongWay { get; internal set; }
    /// <summary>The speed trap this player is in, as its place in the plan. -1 for none.</summary>
    public int Trap { get; internal set; } = -1;
    /// <summary>Meters to the fast car behind, or null when there is none to worry about.</summary>
    public float? FastCarBehind { get; internal set; }
    public bool IsBlocking { get; internal set; }

    internal float Farthest, Shock, Off, Backwards, Stuck, Safe, Air, AirFrom, Ground, Drift, DriftTime, Straight, TrapSlowest;
    internal int NextNote;
    internal bool Clean = true;
    internal readonly HashSet<Entrant> Ahead = new(), Passed = new();
}

/// <summary>
/// A drive against the clock through slow traffic. Bonuses score points and build a combo, and leaving the road or
/// touching anything but the fast car breaks it. Add one or two players, some slow cars, and a fast car per player. Then call Begin.
/// </summary>
public partial class TimeRally : Node
{
    /// <summary>player is null for what concerns everyone, such as the countdown.</summary>
    public event Action<RallyPlayer?, RallyEvent>? Happened;

    public required Level Level { get; init; }
    public required RallyPlan Plan { get; init; }
    public required RacingLine Line { get; init; }

    public RallyState State { get; private set; } = RallyState.Grid;
    /// <summary>Seconds since GO.</summary>
    public float Time { get; private set; }
    public IReadOnlyList<RallyPlayer> Players => _players;
    /// <summary>Every car that is out there now.</summary>
    public IReadOnlyList<Entrant> Road => _road;
    public int FastCarsOut => _fast.Count(f => f.Target != null);

    private sealed class Fast
    {
        public required Entrant Entry;
        public RallyPlayer? Target;
        public float Blocked, Age, Horn;
        public bool Warned, Spoiled;
        public FastDriver Driver => (FastDriver)Entry.Driver;
    }

    private const float SlowSpeed = 62 / 3.6f;
    private readonly List<RallyPlayer> _players = new();
    private readonly List<Entrant> _slow = new(), _road = new();        // _road holds only the cars that are out there now
    private readonly List<Fast> _fast = new();
    private readonly HashSet<(float, RallyPlayer)> _served = new();
    private float[]? _slowSpeeds, _fastSpeeds;
    private int _nextSlow, _count;
    private double _clock;

    // ------------------------------------------------------------ setting up
    /// <summary>A person. Give the driver a prefix, keys and pad when there are two.</summary>
    public RallyPlayer AddPlayer(string name, SlideCar car, PlayerDriver driver) => Add(new Entrant { Name = name, Car = car, IsPlayer = true, Driver = driver });

    /// <summary>A player's car that the computer drives, for tests and demonstrations.</summary>
    public RallyPlayer AddStandIn(string name, SlideCar car, RivalPace pace)
    {
        var entry = new Entrant { Name = name, Car = car, IsPlayer = true, Driver = null! };
        entry.Driver = new RivalDriver { Line = Line, Pace = pace, Field = _road, Self = entry };
        return Add(entry);
    }

    /// <summary>A car for the slow traffic. They are used again and again, so ten are plenty for any length of road.</summary>
    public void AddSlowCar(SlideCar car)
    {
        TakeHitsLikeARival(car);
        _slowSpeeds ??= Line.Speeds(car.Tuning, SlowSpeed, 0.45f, 8, racing: false);
        var entry = new Entrant { Name = "Traffic", Car = car, Driver = null! };
        entry.Driver = new SlowDriver { Line = Line, Speeds = _slowSpeeds, Field = _road, Self = entry };
        car.AddChild(entry.Driver);
        _slow.Add(entry);
        Park(entry);
    }

    /// <summary>A car that comes up from behind. Add as many as there are players.</summary>
    public void AddFastCar(SlideCar car)
    {
        TakeHitsLikeARival(car);
        // Better than any player's car, so that it catches up with good drivers too.
        CarTuning t = car.Tuning;
        t.TopSpeed *= 1.15f;
        t.SpeedUpInertia = t.SpeedUpInertia.Select(x => x * 0.6f).ToArray();
        var surfaces = new Godot.Collections.Array<SurfaceTuning>();
        foreach (SurfaceTuning s in t.Surfaces)
        {
            var better = (SurfaceTuning)s.Duplicate();
            better.Turn *= 1.35f;
            surfaces.Add(better);
        }
        t.Surfaces = surfaces;
        car.Yields = true;          // whoever it touches feels nothing
        _fastSpeeds ??= Line.Speeds(t, 70, 0.92f, 20);
        var entry = new Entrant { Name = "Fast car", Car = car, Driver = null! };
        entry.Driver = new FastDriver { Line = Line, Speeds = _fastSpeeds, Field = _road, Self = entry };
        car.AddChild(entry.Driver);
        _fast.Add(new Fast { Entry = entry });
        Park(entry);
    }

    public void Begin()
    {
        if (State == RallyState.Grid) (State, _clock, _count) = (RallyState.Countdown, 0, 4);
    }

    private RallyPlayer Add(Entrant entry)
    {
        var player = new RallyPlayer { Entry = entry, Clock = Plan.Clock[0] };
        _players.Add(player);
        _road.Add(entry);
        // Side by side, so nobody has a head start.
        float start = Level.DistanceAlong(Level.Start.Origin), lane = Level.WidthAt(start) * 0.22f;
        for (int i = 0; i < _players.Count; i++) Put(_players[i].Entry, start, _players.Count == 1 ? 0 : i == 0 ? -lane : lane);
        player.Farthest = start;
        entry.Driver.ProcessMode = ProcessModeEnum.Disabled;
        entry.Car.AddChild(entry.Driver);
        entry.Car.Brake = 1;
        return player;
    }

    private static void TakeHitsLikeARival(SlideCar car)
    {
        car.Tuning = (CarTuning)car.Tuning.Duplicate();
        (car.Tuning.HitPush, car.Tuning.HitFade, car.Tuning.CarLoss) = (0.2f, 0.4f, 0);
    }

    // ------------------------------------------------------------ cars coming and going
    private void Put(Entrant entry, float distance, float side, float speed = 0)
    {
        entry.Car.Place(Level.GlobalTransform * Level.At(distance, side));
        entry.Car.Model.Speed = speed;
        (entry.Distance, entry.Side) = (distance, side);
    }

    /// <summary>Takes a car off the road until it is needed.</summary>
    private void Park(Entrant entry)
    {
        _road.Remove(entry);
        entry.Car.Visible = false;
        entry.Car.ProcessMode = ProcessModeEnum.Disabled;
        (entry.Car.CollisionLayer, entry.Car.CollisionMask) = (0, 0);
    }

    private void Send(Entrant entry, float distance, float side, float speed)
    {
        (entry.Car.CollisionLayer, entry.Car.CollisionMask) = (1, 1);
        entry.Car.ProcessMode = ProcessModeEnum.Inherit;
        entry.Car.Visible = true;
        Put(entry, distance, side, speed);
        _road.Add(entry);
        ((RoadDriver)entry.Driver).Reset();
    }

    /// <summary>Puts a player back on the road, standing still, a little before where they were. It costs the combo.</summary>
    public void Rescue(RallyPlayer player)
    {
        if (State != RallyState.Running || player.IsDone) return;
        BreakCombo(player, "BACK ON THE ROAD");
        for (float s = Math.Max(player.Entry.Distance - 4, 4); ; s = Math.Max(s - 7, 4))
        {
            // Not onto a ramp, and not into another car.
            bool free = !Plan.Jumps.Any(j => s > j - 4 && s < j + RallyCourse.RampLength + 3)
                && !_road.Any(e => e != player.Entry && Math.Abs(e.Distance - s) < 7 && Math.Abs(e.Side) < 2.2f);
            if (!free && s > 4) continue;
            Put(player.Entry, s, 0);
            break;
        }
        player.Entry.Rescues++;
        player.Stuck = player.Off = player.Backwards = player.Air = player.Drift = player.DriftTime = 0;
        (player.Entry.Driver as RivalDriver)?.Reset();
    }

    public override void _PhysicsProcess(double delta)
    {
        float dt = (float)delta;
        if (State == RallyState.Countdown)
        {
            _clock += delta;
            int left = 3 - (int)_clock;
            if (left < _count && left >= 0)
            {
                _count = left;
                Happened?.Invoke(null, new(Moment.Count, left == 0 ? "GO!" : $"{left}", left switch { 3 => "ready", 0 => "go", _ => "" }));
            }
            if (left > 0) return;
            State = RallyState.Running;
            foreach (RallyPlayer p in _players)
            {
                p.Car.Brake = 0;
                p.Entry.Driver.ProcessMode = ProcessModeEnum.Inherit;
            }
        }
        if (State != RallyState.Running) return;
        Time += dt;
        foreach (Entrant e in _road) Locate(e);
        SendSlowCars();
        foreach (Fast f in _fast) Drive(f, dt);
        SendFastCars();
        foreach (RallyPlayer p in _players)
            if (!p.IsDone) Drive(p, dt);
        if (_players.All(p => p.IsDone)) State = RallyState.Over;
    }

    private void Locate(Entrant e)
    {
        Vector3 at = Level.ToLocal(e.Car.GlobalPosition);
        e.Distance = Level.DistanceAlong(at, e.Distance);
        Transform3D road = Level.At(e.Distance);
        e.Side = (at - road.Origin).Dot(road.Basis.X);
    }

    private IEnumerable<RallyPlayer> Active => _players.Where(p => !p.IsDone);

    private void SendSlowCars()
    {
        if (!Active.Any()) return;
        float first = Active.Max(p => p.Entry.Distance), last = Active.Min(p => p.Entry.Distance);
        foreach (Entrant e in _slow)
            if (e.Car.Visible && (e.Distance < last - 50 || e.Distance > Level.Length - 14)) Park(e);
        while (_nextSlow < Plan.Traffic.Count && first > Plan.Traffic[_nextSlow] - 160)
        {
            float at = Plan.Traffic[_nextSlow];
            // Too late to put a car there without someone seeing it appear.
            if (first > at - 70) { _nextSlow++; continue; }
            if (_slow.Find(e => !e.Car.Visible) is not { } car) break;
            // Most keep left. Every third one is on the right.
            float side = Line.Room(at) * (_nextSlow % 3 == 2 ? 0.45f : -0.45f);
            ((SlowDriver)car.Driver).Home = side;
            Send(car, at, side, SlowSpeed * 0.9f);
            foreach (RallyPlayer p in _players)
            {
                p.Ahead.Remove(car);
                p.Passed.Remove(car);
            }
            // Not the same car twice in a row.
            _slow.Remove(car);
            _slow.Add(car);
            _nextSlow++;
        }
    }

    private void SendFastCars()
    {
        foreach (float at in Plan.FastCars)
            foreach (RallyPlayer first in Active)
            {
                if (first.Entry.Distance < at || first.Entry.Distance > at + 60 || _served.Contains((at, first))) continue;
                if (_fast.Find(f => f.Target == null) is not { } fast) return;
                // One car for both players when they are close together. It starts behind the one at the back.
                RallyPlayer[] near = Active.Where(p => Math.Abs(p.Entry.Distance - first.Entry.Distance) < 120).OrderBy(p => p.Entry.Distance).ToArray();
                RallyPlayer back = near[0];
                float from = back.Entry.Distance - 75;
                if (from < 5 || _road.Any(e => Math.Abs(e.Distance - from) < 9)) continue;
                foreach (RallyPlayer p in near) _served.Add((at, p));
                Send(fast.Entry, from, Line.Offset(from), Math.Max(back.Car.SpeedMs, 15));
                (fast.Target, fast.Blocked, fast.Age, fast.Horn, fast.Warned, fast.Spoiled) = (back, 0, 0, 0, false, false);
                Tell(back, new(Moment.FastCar, "FAST CAR APPROACHING", "fast_car"));
            }
    }

    /// <summary>Follows one fast car: who has to give way to it, and whether they do.</summary>
    private void Drive(Fast f, float dt)
    {
        if (f.Target is not { } p) return;
        f.Age += dt;
        f.Horn -= dt;
        float gap = p.Entry.Distance - f.Entry.Distance;
        if (!p.IsDone && Touching(p) == f.Entry) f.Spoiled = true;
        bool passed = gap < -4.5f;
        if (passed || p.IsDone || f.Age > 45)
        {
            if (passed && !p.IsDone && !f.Spoiled && p.Clean) Award(p, Bonus.GiveWay, 500, "GIVE WAY BONUS", "give_way_bonus");
            (p.FastCarBehind, p.IsBlocking) = (null, false);
            // On to the next player ahead, if they are close. Otherwise it drives off.
            RallyPlayer? next = Active.Where(o => o != p && o.Entry.Distance > f.Entry.Distance + 3 && o.Entry.Distance < f.Entry.Distance + 150).MinBy(o => o.Entry.Distance);
            if (passed && next != null && f.Age < 45)
            {
                (f.Target, f.Blocked, f.Age, f.Warned, f.Spoiled, f.Driver.Impatient) = (next, 0, 0, false, false, false);
                Tell(next, new(Moment.FastCar, "FAST CAR APPROACHING", "fast_car"));
            }
            else
            {
                float lead = Active.Select(o => f.Entry.Distance - o.Entry.Distance).DefaultIfEmpty(999).Min();
                bool behind = Active.Any() && Active.All(o => o.Entry.Distance - f.Entry.Distance > 40);
                if (lead > 130 || behind || f.Entry.Distance > Level.Length - 14)
                {
                    f.Target = null;
                    Park(f.Entry);
                }
                else (f.Spoiled, f.Age) = (true, 46);       // still in sight, but nothing left to win
            }
            return;
        }
        p.FastCarBehind = gap > 0 ? gap : null;
        p.IsBlocking = f.Driver.HeldUpBy == p.Entry && gap < 22;
        if (gap < 38 && !f.Warned)
        {
            f.Warned = true;
            Tell(p, new(Moment.CheckBehind, "CHECK BEHIND", "check_behind"));
        }
        if (!p.IsBlocking || f.Driver.Impatient) return;
        if (f.Horn <= 0)
        {
            Tell(p, new(Moment.GiveWay, "GIVE WAY", f.Blocked == 0 ? "give_way" : ""));
            f.Horn = 1.8f;
        }
        f.Blocked += dt;
        if (f.Blocked < 3) return;
        f.Spoiled = f.Driver.Impatient = true;
        BreakCombo(p, "BLOCKED THE FAST CAR");
    }

    // ------------------------------------------------------------ one player
    private void Drive(RallyPlayer p, float dt)
    {
        Entrant e = p.Entry;
        float s = e.Distance, before = p.Farthest, v = p.Car.SpeedMs, kmh = v * 3.6f;
        p.Clock -= dt;
        p.Clean = true;
        if (Trouble(p, dt)) return;

        // Points for distance only count once, and only on the road.
        if (s > before)
        {
            if (p.Off == 0) p.Score.Drive(s - before);
            p.Farthest = s;
        }
        Overtakes(p);
        Jump(p, dt);
        Drift(p, dt);
        foreach ((float at, float wanted) in Plan.SpeedMarks)
        {
            if (before >= at || s < at) continue;
            if (kmh < wanted) Tell(p, new(Moment.Missed, $"{kmh:0} OF {wanted:0} KM/H"));
            else if (kmh >= wanted * 1.15f) Award(p, Bonus.Speed, 200 + (kmh - wanted) * 5, $"AMAZING SPEED {kmh:0}", "amazing_speed");
            else Award(p, Bonus.Speed, 200 + (kmh - wanted) * 5, $"SPEED BONUS {kmh:0}", "speed_bonus");
        }
        Trap(p, before, s, kmh);
        while (p.NextNote < Level.PaceNotes.Count && s + Math.Max(v * Level.CallSeconds, 25) >= Level.PaceNotes[p.NextNote].At)
        {
            PaceNote note = Level.PaceNotes[p.NextNote++];
            Tell(p, new(Moment.PaceNote, (note.Into ? "into " : "") + note.Call));
        }

        if (s >= Level.FinishAt)
        {
            p.Finished = true;
            int left = (int)(Math.Max(p.Clock, 0) * 10) * 20;
            p.Score.AddPlain(left);
            Tell(p, new(Moment.Finished, "FINISH", "finish", left));
            Stop(p);
        }
        else if (p.NextCheckpoint < Level.Checkpoints.Count && s >= Level.Checkpoints[p.NextCheckpoint])
        {
            float more = Plan.Clock[++p.NextCheckpoint];
            p.Clock = Math.Max(p.Clock, 0) + more;
            Tell(p, new(Moment.Checkpoint, $"TIME EXTENDED +{more:0}", "time_extended"));
        }
        else if (p.Clock <= 0)
        {
            (p.Clock, p.TimeUp) = (0, true);
            Tell(p, new(Moment.TimeUp, "TIME UP", "game_over"));
            Stop(p);
        }
    }

    /// <summary>Everything that breaks the combo. True when the player was put back on the road.</summary>
    private bool Trouble(RallyPlayer p, float dt)
    {
        Entrant e = p.Entry;
        float s = e.Distance, half = Level.WidthAt(s) / 2;
        Transform3D road = Level.At(s);
        p.Safe -= dt;

        p.Off = Math.Abs(e.Side) > half + 0.15f ? p.Off + dt : 0;
        if (p.Off > 0.12f) BreakCombo(p, "OFF THE ROAD");
        if (p.Car.WallPush > 0.03f) BreakCombo(p, "HIT THE WALL");
        // A hit that takes more than 29 km/h in a moment is a crash.
        float shock = p.Shock;
        p.Shock = Math.Max(p.Shock - 12 * dt, 0) + p.Car.WallPush * p.Car.Tuning.WallLoss;
        if (shock < 8 && p.Shock >= 8) Tell(p, new(Moment.Crash, "ARE YOU OKAY?", "are_you_okay"));
        if (Touching(p) is { } other)
        {
            p.Passed.Add(other);
            if (_players.Find(o => o.Entry == other) is { } rival) Bump(p, rival);
            // The fast car's touch only costs its bonus.
            else if (other.Driver is SlowDriver) BreakCombo(p, "TOUCHED A CAR");
        }

        Vector3 ahead = Level.GlobalBasis * -road.Basis.Z;
        bool backwards = p.Car.SpeedMs > 1 && -p.Car.GlobalBasis.Z.Dot(ahead) < -0.2f;
        float was = p.Backwards;
        p.Backwards = backwards ? p.Backwards + dt : 0;
        p.WrongWay = p.Backwards > 0.5f;
        if (p.WrongWay && (was <= 0.5f || (int)(was / 3) < (int)(p.Backwards / 3))) Tell(p, new(Moment.WrongWay, "WRONG WAY", "wrong_way"));

        // The cars have no reverse gear, so someone who drives against a wall needs help.
        p.Stuck = p.Car.SpeedMs < 1 && p.Car.Gas > 0.5f && Time > 3 ? p.Stuck + dt : 0;
        bool lost = Math.Abs(road.Origin.Y - Level.ToLocal(p.Car.GlobalPosition).Y) > 5 || Math.Abs(e.Side) > half + 8;
        if (!lost && p.Stuck < 2) return false;
        Rescue(p);
        return true;
    }

    private Entrant? Touching(RallyPlayer p) => p.Car.ContactWith is { } car ? _road.Find(e => e.Car == car) : null;

    /// <summary>Two players touch. The one who came from behind, or else the faster one, takes the other's combo.</summary>
    private void Bump(RallyPlayer a, RallyPlayer b)
    {
        if (a.Safe > 0 || b.Safe > 0 || b.IsDone) return;
        a.Safe = b.Safe = 3;
        float gap = a.Entry.Distance - b.Entry.Distance;
        bool aHits = Math.Abs(gap) > 1.5f ? gap < 0 : a.Car.SpeedMs > b.Car.SpeedMs;
        (RallyPlayer thief, RallyPlayer victim) = aHits ? (a, b) : (b, a);
        if (victim.Score.Combo == 1) return;
        thief.Score.Raise(victim.Score.Combo);
        victim.Score.Break();
        Tell(thief, new(Moment.ComboStolen, $"COMBO STOLEN x{thief.Score.Combo}"));
        Tell(victim, new(Moment.ComboLost, $"{thief.Name} STOLE YOUR COMBO"));
    }

    private void Overtakes(RallyPlayer p)
    {
        foreach (Entrant e in _road)
        {
            if (e.Driver is not SlowDriver || p.Passed.Contains(e)) continue;
            float gap = e.Distance - p.Entry.Distance;
            if (gap > 3) p.Ahead.Add(e);
            else if (gap < -3 && p.Ahead.Contains(e))
            {
                p.Passed.Add(e);
                if (p.Off == 0) Award(p, Bonus.Overtake, 100, "OVERTAKE", "overtake");
            }
        }
    }

    private void Jump(RallyPlayer p, float dt)
    {
        if (!p.Clean) p.Air = -1;                       // no points for this one
        if (p.Car.IsAirborne)
        {
            if (p.Air == 0) p.AirFrom = p.Entry.Distance;
            if (p.Air >= 0) p.Air += dt;
            p.Ground = 0;
            return;
        }
        // A bounce does not end a jump.
        if ((p.Ground += dt) < 0.07f) return;
        float air = p.Air;
        p.Air = 0;
        float far = p.Entry.Distance - p.AirFrom;
        if (air < 0.2f || far < 12 || p.Off > 0) return;        // less is only a bump
        (string name, string line) = air > 0.5f ? ("NICE JUMP", "nice_jump") : air > 0.38f ? ("JUMP", "jump") : ("GOOD JUMP", "good_jump");
        Award(p, Bonus.Jump, 100 + (air - 0.2f) * 800, $"{name} {far:0} M", line);
    }

    /// <summary>Longer and deeper slides score more. The slide counts once the car is straight again.</summary>
    private void Drift(RallyPlayer p, float dt)
    {
        float angle = Mathf.RadToDeg(Math.Abs(p.Car.SlideAngle));
        if (!p.Clean || p.Off > 0) (p.Drift, p.DriftTime) = (0, 0);
        else if (angle > 12 && p.Car.SpeedMs > 10)
        {
            p.Drift += angle * dt;
            p.DriftTime += dt;
            p.Straight = 0;
            return;
        }
        if ((p.Straight += dt) < 0.3f) return;
        if (p.DriftTime > 0.7f) Award(p, Bonus.Drift, 50 + p.Drift * 6, $"NICE DRIFT {p.DriftTime:0.0} S", "nice_drift");
        (p.Drift, p.DriftTime) = (0, 0);
    }

    private void Trap(RallyPlayer p, float before, float s, float kmh)
    {
        for (int i = 0; i < Plan.Traps.Count; i++)
        {
            (float from, float wanted) = Plan.Traps[i];
            if (before < from && s >= from) (p.Trap, p.TrapSlowest) = (i, 999);
            if (p.Trap != i) continue;
            p.TrapSlowest = Math.Min(p.TrapSlowest, kmh);
            if (p.TrapSlowest < wanted)
            {
                p.Trap = -1;
                Tell(p, new(Moment.Missed, $"TOO SLOW, {kmh:0} OF {wanted:0}"));
            }
            else if (s >= from + RallyPlan.TrapLength)
            {
                p.Trap = -1;
                Award(p, Bonus.SpeedTrap, 300 + (p.TrapSlowest - wanted) * 5, $"SPEED TRAP {p.TrapSlowest:0}", "speed_trap");
            }
        }
    }

    private void Award(RallyPlayer p, Bonus bonus, float points, string text, string line) =>
        Tell(p, new(Moment.Bonus, text, line, p.Score.Add(bonus, points)));

    private void BreakCombo(RallyPlayer p, string why)
    {
        p.Clean = false;
        if (p.Score.Combo == 1) return;
        p.Score.Break();
        Tell(p, new(Moment.ComboLost, why));
    }

    /// <summary>The computer brakes for a player who is done, on the side of the road.</summary>
    private void Stop(RallyPlayer p)
    {
        (p.Trap, p.FastCarBehind, p.IsBlocking, p.WrongWay) = (-1, null, false, false);
        p.Entry.Driver.QueueFree();
        float side = _players.Count == 1 ? 0 : _players[0] == p ? -2 : 2;
        var driver = new RivalDriver { Line = Line, Pace = new RivalPace(200, 0.9f, 12, 0), Field = _road, Self = p.Entry };
        p.Entry.Driver = driver;
        p.Car.Handbrake = false;
        p.Car.AddChild(driver);
        driver.Park = (Math.Min(p.Entry.Distance + Math.Max(p.Car.SpeedMs * p.Car.SpeedMs / 20, 2), Level.Length - 8), side);
    }

    private void Tell(RallyPlayer p, RallyEvent what) => Happened?.Invoke(p, what);
}
