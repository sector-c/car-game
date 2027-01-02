using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using Godot;

namespace LevelKit;

/// <summary>One co-driver call, for the road from At to End. Kind is turn, narrow, widen, jump, bump, dip, water, caution,
/// dont_cut or finish. Grade runs from 1, the slowest corner, to 6. Call is the call in words, and Icons are the pictures
/// for it in pace_notes/, in order. Into means that it follows right after the one before.</summary>
public sealed record PaceNote(float At, string Call, int Grade, string Side, float Radius, int Gap, bool Into, string Kind, float End, IReadOnlyList<string> Icons);
/// <summary>A side road that opens off the racing road and is closed a little way in. Route runs from the racing road's edge,
/// 2 m a point. Block is where the barrier stands, in metres along it, and Barrier what it is, such as forcefield.</summary>
public sealed record Spur(string Name, string Kind, string Side, float At, float Block, string Barrier, Vector3[] Route);

/// <summary>
/// Loads a level that tools/levelkit built: the road and hills, what the car stands on, the plants, the sky and the
/// route data. Set Folder to the level's folder, add the node to a scene, and put the car at Start.
/// </summary>
[GlobalClass]
public partial class Level : Node3D
{
    /// <summary>The index of the checkpoint the followed node has just passed.</summary>
    [Signal] public delegate void CheckpointReachedEventHandler(int index);
    [Signal] public delegate void FinishedEventHandler();
    /// <summary>A lap of a circuit is complete. lap counts from 1, seconds is its time.</summary>
    [Signal] public delegate void LapCompletedEventHandler(int lap, float seconds);
    /// <summary>It is time for this call. Index is its place in PaceNotes.</summary>
    [Signal] public delegate void PaceNoteDueEventHandler(int index);

    [Export(PropertyHint.Dir)] public string Folder { get; set; } = "res://levels/cedar_pass";
    /// <summary>Which way round, on a level with several. Empty or "full" is the whole road. Set it before the level enters the tree.</summary>
    [Export] public string Layout { get; set; } = "";
    /// <summary>Barriers close the roads that the layout leaves out. Turn off to roam over all of them.</summary>
    [Export] public bool Barriers { get; set; } = true;
    /// <summary>The car. Checkpoints, the finish and pace notes follow it.</summary>
    [Export] public Node3D? Follow { get; set; }
    /// <summary>Laps until Finished, on a circuit. Other levels ignore it.</summary>
    [Export(PropertyHint.Range, "1,99")] public int Laps { get; set; } = 1;
    /// <summary>How long before its place a call is due, so a faster car hears it from farther away.</summary>
    [Export] public float CallSeconds { get; set; } = 3.5f;
    /// <summary>Collision layer of the ground and the roadside walls.</summary>
    [Export(PropertyHint.Layers3DPhysics)] public uint GroundLayer { get; set; } = 1;
    /// <summary>Collision layer of the walls of light that close side roads in some levels. Racers collide with them, other
    /// traffic drives through. The followed car is added by itself; call HoldBack for rivals.</summary>
    [Export(PropertyHint.Layers3DPhysics)] public uint FieldLayer { get; set; } = 1 << 5;
    /// <summary>Where modeled trees give way to flat ones, and where low plants disappear.</summary>
    [Export] public float TreeDistance { get; set; } = 170;
    [Export] public float PlantDistance { get; set; } = 130;
    /// <summary>Turn off when the scene brings its own sun and sky.</summary>
    [Export] public bool AddLight { get; set; } = true;

    /// <summary>Tarmac reflects lamps, signs and cars at night. Turn off to save drawing the level a second time.</summary>
    [Export] public bool RoadReflections { get; set; } = true;
    /// <summary>How wet the road looks at night, from 0, dry, to 1, just after rain. Only the look changes, not the grip.</summary>
    [Export(PropertyHint.Range, "0,1")] public float Wetness { get; set; }
    /// <summary>Shiny cars on render layer 1 reflect the sky and the level around the followed car, by day and night.</summary>
    [Export] public bool CarReflections { get; set; } = true;
    /// <summary>Strength of the star-shaped glints on lamps at night, and of the extra glow around them. 0 turns them off.</summary>
    [Export(PropertyHint.Range, "0,2")] public float GlintStrength { get; set; } = 1;

    /// <summary>True when the level was built after dark. The car then needs headlights, such as CarLights.</summary>
    public bool IsNight { get; private set; }
    /// <summary>True when the road leads back to its start. Progress then begins again at 0 with every lap.</summary>
    public bool IsCircuit { get; private set; }
    /// <summary>The lap the followed node is on, from 1.</summary>
    public int Lap { get; private set; } = 1;
    public string Title { get; private set; } = "";
    /// <summary>The names of all layouts, "full" first.</summary>
    public IReadOnlyList<string> Layouts { get; private set; } = new[] { Whole };
    public float Length { get; private set; }
    public float FinishAt { get; private set; }
    public IReadOnlyList<float> Checkpoints { get; private set; } = Array.Empty<float>();
    public IReadOnlyList<PaceNote> PaceNotes { get; private set; } = Array.Empty<PaceNote>();
    /// <summary>The side roads of the level, closed by barriers. Later versions may open some as forks.</summary>
    public IReadOnlyList<Spur> Spurs { get; private set; } = Array.Empty<Spur>();
    /// <summary>How far along the road the followed node is, in meters.</summary>
    public float Progress { get; private set; }
    public Transform3D Start => At(_startAt, StartRight);
    /// <summary>Meters from the middle of the road to the lane the car starts in. Below 0 where traffic keeps left.</summary>
    public float StartRight { get; private set; }

    private const string Whole = "full";
    private Vector3[] _road = Array.Empty<Vector3>();
    private float[] _heading = Array.Empty<float>(), _width = Array.Empty<float>();
    private (float From, string Name)[] _surfaces = Array.Empty<(float, string)>();
    private float _step = 4, _startAt;
    private int _nextCheckpoint, _nextNote;
    private bool _finished;
    private float _driven, _lapTime, _speed;                // metres since the line, less what was driven backward
    private Vector3 _last;
    private Vector3[] _lamps = Array.Empty<Vector3>();      // street lamps first, then tunnel lamps
    private int _street;
    private float _reach = 16;
    private Color _lampColor = Colors.White;
    private static readonly Color TunnelColor = new(1, 0.62f, 0.24f);
    private readonly OmniLight3D[] _near = new OmniLight3D[3];
    private readonly Dictionary<Material, Material> _dark = new();
    private readonly Dictionary<string, Shader> _programs = new();
    private readonly List<ShaderMaterial> _shiny = new();
    private bool _fields;
    private ShaderMaterial? _field;
    private ReflectionProbe? _around;

    public override void _Ready()
    {
        string text = FileAccess.GetFileAsString($"{Folder}/level.json");
        var scene = GD.Load<PackedScene>($"{Folder}/level.glb");
        var plants = GD.Load<PackedScene>($"{Folder}/plants.glb");
        if (text.Length == 0 || scene == null || plants == null)
        {
            GD.PushError($"{Name}: no level in {Folder}. Build one with tools/levelkit and import it.");
            return;
        }
        using JsonDocument file = JsonDocument.Parse(text);
        JsonElement d = file.RootElement;
        ReadRoute(d);
        if (IsNight && RoadReflections) RoadMirror.Prepare();
        Node world = scene.Instantiate();
        AddChild(world);
        var seen = new HashSet<Material>();
        foreach (MeshInstance3D m in Meshes(world).ToArray()) Dress(m, seen);
        Plant(d, plants, seen);
        foreach (JsonElement p in d.GetProperty("props").EnumerateArray()) Prop(p);
        Lamps(d);
        Godot.Environment? air = AddLight ? Light(d) : null;
        if (CarReflections)
            AddChild(_around = new ReflectionProbe
            {
                UpdateMode = ReflectionProbe.UpdateModeEnum.Always, Size = Vector3.One * 60, MaxDistance = 150,
                CullMask = BakedLayer | RoadLayer, ReflectionMask = 1, AmbientMode = ReflectionProbe.AmbientModeEnum.Disabled,
                Intensity = IsNight ? 1.7f : 1, Position = Start.Origin + Vector3.Up * 1.2f,
            });
        if (!IsNight) return;
        if (GlintStrength > 0) AddChild(new Glints { Strength = GlintStrength, Layers = ScreenLayer });
        if (_shiny.Count == 0) return;
        var mirror = new RoadMirror { Level = this, Roads = _shiny, Hidden = RoadLayer | ScreenLayer };
        AddChild(mirror);
        if (air != null) mirror.Use(air);
    }

    /// <summary>Forgets passed checkpoints, for a restart.</summary>
    public void Restart()
    {
        _nextCheckpoint = _nextNote = 0;
        _finished = false;
        _speed = 0;
        Progress = _startAt;
        Lap = 1;
        _driven = _startAt - FinishAt;
        _lapTime = 0;
    }

    /// <summary>A place on the road: meters from the start, meters to the right of the middle. It faces along the road.</summary>
    public Transform3D At(float distance, float right = 0)
    {
        if (IsCircuit) distance = Mathf.PosMod(distance, Length);
        float t = Mathf.Clamp(distance / _step, 0, _road.Length - 1.001f);
        int i = (int)t;
        t -= i;
        float heading = Mathf.Lerp(_heading[i], _heading[i + 1], t);
        var basis = new Basis(Vector3.Up, -heading);
        return new Transform3D(basis, _road[i].Lerp(_road[i + 1], t) + basis.X * right);
    }

    /// <summary>Meters from the followed node to a place farther along the road, less than 0 behind it. On a circuit the shorter way round counts.</summary>
    public float Until(float distance) => IsCircuit ? Mathf.Wrap(distance - Progress, -Length / 2, Length / 2) : distance - Progress;

    /// <summary>The place a call warns of. One that follows right after another comes with it, as in "left 4 and right 3".</summary>
    private float CallPoint(int i) => PaceNotes[i].Into && i > 0 ? PaceNotes[i - 1].At : PaceNotes[i].At;

    public float WidthAt(float distance) => _width[Math.Clamp((int)((IsCircuit ? Mathf.PosMod(distance, Length) : distance) / _step), 0, _width.Length - 1)];

    /// <summary>The name of the road's surface at a distance, such as Tarmac or Gravel.</summary>
    public string SurfaceAt(float distance)
    {
        string name = "Tarmac";
        foreach ((float from, string here) in _surfaces)
            if (from <= distance) name = here;
        return name;
    }

    /// <summary>Meters from the start to the point of the road closest to a place. Looks near `from` when it is given.</summary>
    public float DistanceAlong(Vector3 place, float from = -1)
    {
        int legs = _road.Length - 1, a = 0, b = legs - 1;
        if (from >= 0)
        {
            a = (int)(from / _step) - 8;
            b = a + 20;
            if (!IsCircuit) (a, b) = (Math.Max(0, a), Math.Min(b, legs - 1));
        }
        float best = float.MaxValue, along = 0;
        for (int k = a; k <= b; k++)
        {
            int i = Mathf.PosMod(k, legs);                  // on a circuit the last leg is next to the first
            Vector3 leg = _road[i + 1] - _road[i];
            float t = Mathf.Clamp((place - _road[i]).Dot(leg) / leg.LengthSquared(), 0, 1);
            float far = place.DistanceSquaredTo(_road[i] + leg * t);
            if (far < best) (best, along) = (far, (i + t) * _step);
        }
        return along;
    }

    /// <summary>Makes a car stop at the walls of light, as the racers do. Traffic that should pass through is left alone.</summary>
    public void HoldBack(CollisionObject3D racer) => racer.CollisionMask |= FieldLayer;

    public override void _PhysicsProcess(double delta)
    {
        if (_fields && Follow is CollisionObject3D racer && (racer.CollisionMask & FieldLayer) == 0) HoldBack(racer);
        if (Follow == null || _road.Length == 0) return;
        Vector3 now = ToLocal(Follow.GlobalPosition);
        // A car that is put somewhere seems very fast for a moment. That must not bring far calls forward.
        _speed = Math.Min(now.DistanceTo(_last) / (float)delta, _speed + 60 * (float)delta);
        // A jump means the car was put somewhere else, so look along the whole road.
        bool moved = now.DistanceTo(_last) > 20;
        _last = now;
        float before = Progress;
        Progress = DistanceAlong(now, moved ? -1 : Progress);
        _lapTime += (float)delta;
        if (moved)
        {
            _driven = Progress - FinishAt;
            _nextCheckpoint = Checkpoints.Count(c => c <= Progress);
            _nextNote = PaceNotes.Count(n => n.At <= Progress);
            return;
        }
        if (IsCircuit)
        {
            _driven += Mathf.Wrap(Progress - before, -Length / 2, Length / 2);
            if (_driven >= Length)
            {
                _driven -= Length;
                EmitSignal(SignalName.LapCompleted, Lap, _lapTime);
                _nextCheckpoint = _nextNote = 0;
                _lapTime = 0;
                if (!_finished && Lap >= Laps)
                {
                    _finished = true;
                    EmitSignal(SignalName.Finished);
                }
                Lap++;
            }
            // Over the end of the road but not yet over the line, or backed up behind the line at the start.
            if (_driven < 0 || _driven > Length - FinishAt) return;
        }
        while (_nextNote < PaceNotes.Count && Progress + Math.Max(_speed * CallSeconds, 25) >= CallPoint(_nextNote))
        {
            // On a circuit only the last lap ends at the finish.
            if (PaceNotes[_nextNote].Kind != "finish" || !IsCircuit || Lap >= Laps) EmitSignal(SignalName.PaceNoteDue, _nextNote);
            _nextNote++;
        }
        while (_nextCheckpoint < Checkpoints.Count && Progress >= Checkpoints[_nextCheckpoint])
            EmitSignal(SignalName.CheckpointReached, _nextCheckpoint++);
        if (IsCircuit || _finished || Progress < FinishAt) return;
        _finished = true;
        EmitSignal(SignalName.Finished);
    }

    private void ReadRoute(JsonElement d)
    {
        IsNight = d.GetProperty("night").GetBoolean();
        if (d.TryGetProperty("spurs", out JsonElement spurs))
            Spurs = spurs.EnumerateArray().Select(q =>
            {
                float[] p = Floats(q.GetProperty("route"));
                return new Spur(q.GetProperty("name").GetString() ?? "", q.GetProperty("kind").GetString() ?? "", q.GetProperty("side").GetString() ?? "",
                    q.GetProperty("at").GetSingle(), q.GetProperty("block").GetSingle(), q.GetProperty("barrier").GetString() ?? "",
                    Enumerable.Range(0, p.Length / 3).Select(i => new Vector3(p[3 * i], p[3 * i + 1], p[3 * i + 2])).ToArray());
            }).ToArray();
        _step = d.GetProperty("route_step").GetSingle();
        if (Layout.Length == 0) Layout = Whole;
        if (d.TryGetProperty("layouts", out JsonElement layouts))
            Layouts = layouts.EnumerateArray().Select(l => l.GetProperty("name").GetString()!).Prepend(Whole).ToArray();
        if (!Layouts.Contains(Layout))
        {
            GD.PushError($"{Name}: {Folder} has no layout {Layout}, only {string.Join(", ", Layouts)}.");
            Layout = Whole;
        }
        // A layout brings its own title, road, gates and notes. The rest of the file is about the place.
        if (Layout != Whole) d = layouts.EnumerateArray().First(l => l.GetProperty("name").GetString() == Layout);
        Title = d.GetProperty("title").GetString() ?? "";
        Length = d.GetProperty("length").GetSingle();
        FinishAt = d.GetProperty("finish").GetSingle();
        _startAt = Progress = d.GetProperty("start").GetSingle();
        StartRight = d.TryGetProperty("start_right", out JsonElement lane) ? lane.GetSingle() : 0;
        IsCircuit = d.TryGetProperty("loop", out JsonElement loop) && loop.GetBoolean();
        _driven = _startAt - FinishAt;
        float[] r = Floats(d.GetProperty("route"));
        int n = r.Length / 5;
        (_road, _heading, _width) = (new Vector3[n], new float[n], new float[n]);
        for (int i = 0; i < n; i++)
        {
            _road[i] = new Vector3(r[i * 5], r[i * 5 + 1], r[i * 5 + 2]);
            (_heading[i], _width[i]) = (r[i * 5 + 3], r[i * 5 + 4]);
        }
        _surfaces = d.GetProperty("surfaces").EnumerateArray().Select(x => (x[0].GetSingle(), x[1].GetString() ?? "")).ToArray();
        Checkpoints = Floats(d.GetProperty("checkpoints"));
        PaceNotes = d.GetProperty("pace_notes").EnumerateArray().Select(Note).ToArray();
    }

    /// <summary>Levels from before the icons know corners only.</summary>
    private static PaceNote Note(JsonElement p)
    {
        bool full = p.TryGetProperty("icons", out JsonElement icons);
        return new PaceNote(
            p.GetProperty("at").GetSingle(), p.GetProperty("call").GetString() ?? "", p.GetProperty("grade").GetInt32(),
            p.GetProperty("side").GetString() ?? "", p.GetProperty("radius").GetSingle(), p.GetProperty("gap").GetInt32(),
            p.GetProperty("into").GetBoolean(), full ? p.GetProperty("kind").GetString() ?? "" : "turn",
            p.GetProperty(full ? "end" : "at").GetSingle(),
            full ? icons.EnumerateArray().Select(i => i.GetString() ?? "").ToArray() : new[] { $"{p.GetProperty("side").GetString()}_{p.GetProperty("grade").GetInt32()}" });
    }

    /// <summary>Names carry the meaning: drive_Gravel_... is ground, stop_... a wall, overlay_... lies on the road, roof_... covers a tunnel.
    /// only_A+B_ in front of such a name keeps it to the layouts A and B.</summary>
    private void Dress(MeshInstance3D m, HashSet<Material> seen)
    {
        string name = m.Name;
        if (name.StartsWith("only_"))
        {
            string[] parts = name.Split('_', 3);
            if (!parts[1].Split('+').Contains(Layout) || !Barriers && parts[2].Contains("closed"))
            {
                m.Free();
                return;
            }
            name = parts[2];
        }
        if (name.StartsWith("stopfield_"))
        {
            var wall = new StaticBody3D { Name = name + "_body", CollisionLayer = FieldLayer, CollisionMask = 0 };
            using Shape3D field = m.Mesh.CreateTrimeshShape();
            wall.AddChild(new CollisionShape3D { Shape = field });
            AddChild(wall);
            _fields = true;
            m.QueueFree();
            return;
        }
        if (name.StartsWith("field_"))
        {
            m.MaterialOverride = _field ??= new ShaderMaterial { Shader = new Shader { Code = FieldCode } };
            m.CastShadow = GeometryInstance3D.ShadowCastingSetting.Off;
            m.Layers = BakedLayer;
            return;
        }
        if (name.StartsWith("drive_") || name.StartsWith("stop_"))
        {
            var body = new StaticBody3D { Name = name + "_body", CollisionLayer = GroundLayer, CollisionMask = 0 };
            if (name.StartsWith("drive_")) body.SetMeta("surface", name.Split('_')[1]);
            using Shape3D shape = m.Mesh.CreateTrimeshShape();      // released here, or the engine may find it in use when it closes
            body.AddChild(new CollisionShape3D { Shape = shape });
            AddChild(body);
            m.QueueFree();
            return;
        }
        m.LodBias = 100;                            // the levels of detail are built in, so Godot must not thin them
        // Shade is baked into the vertex colors. Only a tunnel's roof casts a real shadow, to keep the sun off the car.
        m.CastShadow = name.StartsWith("roof_") ? GeometryInstance3D.ShadowCastingSetting.DoubleSided : GeometryInstance3D.ShadowCastingSetting.Off;
        for (int i = 0; i < m.Mesh.GetSurfaceCount(); i++)
        {
            Tune(m.Mesh.SurfaceGetMaterial(i), seen);
            if (IsNight) m.Mesh.SurfaceSetMaterial(i, Dark(m.Mesh.SurfaceGetMaterial(i)));
        }
        m.Layers = name.StartsWith("road_") || name.StartsWith("overlay_") ? RoadLayer : BakedLayer;
    }

    private static void Tune(Material? material, HashSet<Material> seen)
    {
        if (material is not StandardMaterial3D s || !seen.Add(s)) return;
        s.VertexColorUseAsAlbedo = true;
        s.TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmapsAnisotropic;
        string name = s.ResourceName;
        s.MetallicSpecular = name.StartsWith("facade_") ? 0.9f : 0.25f;        // window glass mirrors the sky
        if (name.StartsWith("overlay_"))
            s.RenderPriority = name.Contains("canopy") ? 4 : name.Contains("skid") ? 3 : name.Contains("paint") || name.Contains("marks") ? 2 : name.Contains("wear") ? 1 : 0;
        else if (s.Transparency == BaseMaterial3D.TransparencyEnum.AlphaScissor)
        {
            s.AlphaAntialiasingMode = BaseMaterial3D.AlphaAntiAliasing.AlphaToCoverage;     // smooth leaf edges when MSAA is on
            s.AlphaAntialiasingEdge = 0.25f;
            s.MetallicSpecular = 0.05f;
            s.BacklightEnabled = true;
            s.Backlight = new Color(0.16f, 0.20f, 0.06f);
        }
    }

    private void Plant(JsonElement d, PackedScene plants, HashSet<Material> seen)
    {
        Node library = plants.Instantiate();
        var meshes = Meshes(library).ToDictionary(m => (string)m.Name, m => m.Mesh);
        library.QueueFree();
        foreach (Mesh mesh in meshes.Values)
            for (int i = 0; i < mesh.GetSurfaceCount(); i++)
            {
                Tune(mesh.SurfaceGetMaterial(i), seen);
                if (IsNight) mesh.SurfaceSetMaterial(i, Dark(mesh.SurfaceGetMaterial(i)));
            }
        foreach (JsonElement group in d.GetProperty("planting").EnumerateArray())
        {
            string plant = group.GetProperty("plant").GetString()!;
            float[] at = Floats(group.GetProperty("at"));
            if (plant.Contains("_tree"))
            {
                Crowd(meshes[plant], at, 0, TreeDistance);
                Crowd(meshes[plant.Replace("_tree", "_card")], at, TreeDistance, 0);
            }
            else Crowd(meshes[plant], at, 0, plant.Contains("_card") ? 0 : plant == "tuft" ? PlantDistance : PlantDistance * 1.6f);
        }
    }

    /// <summary>at holds x, y, z, yaw, scale and the baked light's red, green and blue for each plant.</summary>
    private void Crowd(Mesh mesh, float[] at, float begin, float end)
    {
        int n = at.Length / 8;
        var middle = new Vector3();
        for (int i = 0; i < n; i++) middle += new Vector3(at[i * 8], at[i * 8 + 1], at[i * 8 + 2]) / n;
        var many = new MultiMesh { TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, UseColors = true, Mesh = mesh, InstanceCount = n };
        for (int i = 0; i < n; i++)
        {
            int k = i * 8;
            var basis = new Basis(Vector3.Up, at[k + 3]).Scaled(Vector3.One * at[k + 4]);
            many.SetInstanceTransform(i, new Transform3D(basis, new Vector3(at[k], at[k + 1], at[k + 2]) - middle));
            many.SetInstanceColor(i, new Color(at[k + 5], at[k + 6], at[k + 7]));
        }
        AddChild(new MultiMeshInstance3D
        {
            Multimesh = many, Position = middle, LodBias = 100, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off,
            VisibilityRangeBegin = begin, VisibilityRangeEnd = end, Layers = BakedLayer,
        });
    }

    private void Prop(JsonElement p)
    {
        if (GD.Load<PackedScene>(p.GetProperty("scene").GetString()) is not { } scene) return;
        float[] at = Floats(p.GetProperty("pos"));
        var node = scene.Instantiate<Node3D>();
        node.Position = new Vector3(at[0], at[1], at[2]);
        node.Rotation = new Vector3(0, p.GetProperty("yaw").GetSingle(), 0);
        node.Scale = Vector3.One * p.GetProperty("scale").GetSingle();
        AddChild(node);
    }

    private Godot.Environment Light(JsonElement d)
    {
        float[] s = Floats(d.GetProperty("sun")), h = Floats(d.GetProperty("haze"));
        bool night = IsNight;
        // At night this is the moon. It lights only the cars, because the level's own light is baked.
        var sun = new DirectionalLight3D
        {
            LightColor = night ? new Color(0.62f, 0.74f, 1) : new Color(1, 0.95f, 0.86f),
            LightEnergy = night ? 0.10f : d.GetProperty("sunlight").GetSingle(),
            ShadowEnabled = !night, DirectionalShadowMaxDistance = 60, LightCullMask = night ? ~(BakedLayer | RoadLayer) : uint.MaxValue,
        };
        AddChild(sun);
        sun.LookAtFromPosition(new Vector3(s[0], s[1], s[2]) * 10, Vector3.Zero);
        var air = new Godot.Environment
        {
            BackgroundMode = Godot.Environment.BGMode.Sky,
            Sky = new Sky { SkyMaterial = new PanoramaSkyMaterial { Panorama = GD.Load<Texture2D>($"{Folder}/sky.jpg") } },
            AmbientLightSource = Godot.Environment.AmbientSource.Color,
            AmbientLightColor = new Color(0.80f, 0.88f, 1.0f), AmbientLightEnergy = night ? 0.05f : d.GetProperty("ambient").GetSingle(),
            GlowEnabled = night, GlowIntensity = 0.5f + 0.3f * GlintStrength, GlowBloom = 0.02f * (1 + GlintStrength), GlowHdrThreshold = 1.0f,
            TonemapMode = Godot.Environment.ToneMapper.Filmic, TonemapWhite = 3,
            FogEnabled = true, FogMode = Godot.Environment.FogModeEnum.Exponential, FogSkyAffect = 0, FogDensity = d.GetProperty("fog").GetSingle(),
            FogLightColor = new Color(h[0] / 255, h[1] / 255, h[2] / 255),
        };
        AddChild(new WorldEnvironment { Environment = air });
        return air;
    }

    // ------------------------------------------------------------ night
    /// <summary>
    /// The level sits on its own render layers, so that lamps and moon skip what is already baked at night, and the
    /// cars' reflections leave the cars out. The road has a layer to itself because its mirror must not show it.
    /// </summary>
    private const uint BakedLayer = 1 << 10, RoadLayer = 1 << 11, ScreenLayer = 1 << 12;

    /// <summary>
    /// A wall of light across a closed side road: cyan ribs a metre and a half apart, chevrons drifting the way the racers go,
    /// a bright amber seam where it meets the road, fading out towards the top. UV.x is metres along it, UV.y 0 at the foot
    /// and 1 at the top. The strip on the road in front of it has UV.y under 0.05.
    /// </summary>
    private const string FieldCode = """
        shader_type spatial;
        render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
        uniform vec3 body : source_color = vec3(0.10, 0.78, 1.0);
        uniform vec3 seam : source_color = vec3(1.0, 0.56, 0.12);
        void fragment() {
            float u = UV.x, v = UV.y;
            if (v < 0.05) {                                  // the glow on the road in front of it
                float pulse = 0.7 + 0.3 * sin(TIME * 4.0 - u * 1.3);
                ALBEDO = seam * pulse * (1.0 - v / 0.05) * 0.9;
            } else {
                float ribs = pow(abs(cos(u * 3.14159 / 1.5)), 40.0);
                float chev = smoothstep(0.42, 0.5, fract(u * 0.55 - abs(v - 0.42) * 0.9 - TIME * 0.7));
                chev *= smoothstep(0.78, 0.15, abs(v - 0.42) * 2.0);
                float scan = smoothstep(0.02, 0.0, abs(fract(v - TIME * 0.25) - 0.5) - 0.01) * 0.35;
                float fade = pow(1.0 - v, 1.4);
                float foot = smoothstep(0.12, 0.0, v);
                ALBEDO = body * (0.10 + 0.55 * chev + 0.8 * ribs + scan) * fade + seam * foot * 1.2;
            }
        }
        """;

    /// <summary>
    /// Baked light goes out as emission, so it needs no light in the scene. Headlights still fall on the plain texture.
    /// </summary>
    private Material Dark(Material? from)
    {
        if (from is not StandardMaterial3D s) return from!;
        if (_dark.TryGetValue(s, out Material? made)) return made;
        string name = s.ResourceName;
        bool lamp = name.StartsWith("glow_"), leaf = s.Transparency == BaseMaterial3D.TransparencyEnum.AlphaScissor, over = name.StartsWith("overlay_");
        string modes = "ambient_light_disabled" + (over ? ", blend_mix, depth_draw_never" : "") + (s.CullMode == BaseMaterial3D.CullModeEnum.Disabled ? ", cull_disabled" : "");
        string alpha = leaf ? "ALPHA = t.a; ALPHA_SCISSOR_THRESHOLD = 0.4; ALPHA_ANTIALIASING_EDGE = 0.25; ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(tex, 0));"
            : over ? "ALPHA = t.a * COLOR.a;" : "";
        if (leaf) modes += ", alpha_to_coverage";
        // Tarmac shines, and wet pavement a little. Extra layers of it lie over the joints.
        bool shiny = RoadReflections && (name.StartsWith("road_") || name.StartsWith("overlay_blend_")) && (name.EndsWith("Tarmac") || name.EndsWith("Tunnel")) || RoadReflections && name == "pave";
        string code = $$"""
            shader_type spatial;
            render_mode {{modes}};
            uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
            uniform vec4 tint : source_color;
            uniform sampler2D glow : source_color, hint_default_black, filter_linear_mipmap_anisotropic, repeat_enable;
            {{(RoadReflections ? "global uniform vec4 road_mirror;" : "")}}
            {{(shiny ? RoadMirror.Declare : "")}}
            void fragment() {
                {{(RoadReflections ? RoadMirror.Clip(RoadLayer) : "")}}
                vec4 t = texture(tex, UV) * tint;
                ALBEDO = t.rgb * {{(lamp ? "0.0" : "0.8")}};
                EMISSION = t.rgb * {{(lamp ? GlintStrength > 0 ? "9.0" : "5.0" : "COLOR.rgb * COLOR.rgb * 1.7")}};
                EMISSION += texture(glow, UV).rgb * 1.5;
                ROUGHNESS = {{(name == "rail" || name.StartsWith("sign") ? "0.5" : "0.9")}};
                SPECULAR = 0.2;
                {{(shiny ? Shine : "")}}
                {{alpha}}
            }
            """;
        // Many materials need the same program. Sharing it makes the level load much faster the first time.
        if (!_programs.TryGetValue(code, out Shader? shader)) _programs[code] = shader = new Shader { Code = code };
        var dark = new ShaderMaterial { Shader = shader, RenderPriority = s.RenderPriority };
        if (s.AlbedoTexture != null) dark.SetShaderParameter("tex", s.AlbedoTexture);
        dark.SetShaderParameter("tint", s.AlbedoColor);
        if (s.EmissionTexture != null) dark.SetShaderParameter("glow", s.EmissionTexture);
        if (shiny)
        {
            dark.SetShaderParameter("wet", Wetness);
            dark.SetShaderParameter("amount", name == "pave" ? 0.3f * Wetness : 1);
            _shiny.Add(dark);
        }
        return _dark[s] = dark;
    }

    /// <summary>Only a camera that sees the glints' layer gets road reflections, which leaves out the cars' own reflections.</summary>
    private static readonly string Shine = $$"""
        if ((CAMERA_VISIBLE_LAYERS & {{ScreenLayer}}u) != 0u) {
            vec3 at = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
            EMISSION += reflection(at, VIEW, NORMAL, dot(t.rgb, vec3(4.0)), PROJECTION_MATRIX * VIEW_MATRIX, PROJECTION_MATRIX[1][1], FRAGCOORD.xy);
        }
        """;

    /// <summary>
    /// A halo on every lamp, and three real lights that move to the lamps nearest the car. Tunnel lamps burn by day too.
    /// </summary>
    private void Lamps(JsonElement d)
    {
        float[] at = Floats(d.GetProperty("lamps")), c = Floats(d.GetProperty("lamp_color"));
        Vector3[] street = Points(at), tunnel = Points(Floats(d.GetProperty("tunnel_lamps")));
        _lamps = street.Concat(tunnel).ToArray();
        _street = street.Length;
        if (_lamps.Length == 0) return;
        _reach = d.GetProperty("lamp_reach").GetSingle();
        if (c.Length == 3) _lampColor = new Color(c[0], c[1], c[2]);
        for (int i = 0; i < _near.Length; i++)
            AddChild(_near[i] = new OmniLight3D { LightEnergy = 0, LightCullMask = IsNight ? ~(BakedLayer | RoadLayer) : uint.MaxValue, Position = _lamps[0] });
        if (_street == 0) return;
        var halo = new ShaderMaterial
        {
            Shader = new Shader
            {
                Code = """
                    shader_type spatial;
                    render_mode unshaded, blend_add, depth_draw_never, fog_disabled, shadows_disabled;
                    uniform vec4 tint : source_color;
                    void vertex() {
                        float far = length((MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz);
                        mat4 face = mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
                        MODELVIEW_MATRIX = VIEW_MATRIX * face;
                        VERTEX *= 1.0 + far * 0.012;
                        MODELVIEW_MATRIX[3].xyz *= 1.0 - min(0.5 / far, 0.5);      // in front of its own lamp
                    }
                    void fragment() {
                        float r = length(UV - 0.5) * 2.0;
                        float glow = pow(max(1.0 - r, 0.0), 2.6) * 0.55 + smoothstep(0.16, 0.0, r);
                        ALBEDO = tint.rgb * glow;
                    }
                    """,
            },
        };
        halo.SetShaderParameter("tint", _lampColor);
        var many = new MultiMesh
        {
            TransformFormat = MultiMesh.TransformFormatEnum.Transform3D, InstanceCount = _street,
            Mesh = new QuadMesh { Size = Vector2.One * 3.4f, Material = halo },
        };
        for (int i = 0; i < _street; i++) many.SetInstanceTransform(i, new Transform3D(Basis.Identity, _lamps[i] + Vector3.Down * 0.12f));
        AddChild(new MultiMeshInstance3D { Multimesh = many, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off, Layers = BakedLayer });
    }

    public override void _Process(double delta)
    {
        if (Follow == null) return;
        Vector3 car = ToLocal(Follow.GlobalPosition);
        if (_around != null) _around.Position = car + Vector3.Up * 1.2f;
        if (_lamps.Length == 0) return;
        Span<int> close = stackalloc int[_near.Length];
        Span<float> far = stackalloc float[_near.Length];
        far.Fill(float.MaxValue);
        for (int i = 0; i < _lamps.Length; i++)
        {
            int at = i;
            float d = _lamps[i].DistanceSquaredTo(car);
            for (int k = 0; k < far.Length; k++)
                if (d < far[k]) (far[k], d, close[k], at) = (d, far[k], at, close[k]);
        }
        for (int i = 0; i < Math.Min(close.Length, _lamps.Length); i++)
        {
            bool tunnel = close[i] >= _street;
            _near[i].Position = _lamps[close[i]] + Vector3.Down * 0.3f;
            _near[i].LightColor = tunnel ? TunnelColor : _lampColor;
            _near[i].OmniRange = tunnel ? 9 : _reach;
            // By day these only light the car inside a tunnel. Taller lamps need more power to light it as well.
            _near[i].LightEnergy = tunnel ? 1.6f : 2.2f * _reach / 16;
        }
    }

    private static IEnumerable<MeshInstance3D> Meshes(Node node) => node.FindChildren("*", "MeshInstance3D", true, false).Cast<MeshInstance3D>();

    private static Vector3[] Points(float[] a) => Enumerable.Range(0, a.Length / 3).Select(i => new Vector3(a[i * 3], a[i * 3 + 1], a[i * 3 + 2])).ToArray();

    private static float[] Floats(JsonElement e) => e.EnumerateArray().Select(x => x.GetSingle()).ToArray();
}
