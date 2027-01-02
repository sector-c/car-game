using System;
using System.Collections.Generic;
using Godot;

namespace CarVisuals;

public enum CarSeat { Driver, CoDriver }

/// <summary>
/// Shows a carkit GLB and moves its wheels, lamps and detail levels. It holds no physics.
/// The nose faces Godot's forward, -Z. The origin is on the ground, halfway between the axles.
/// Wheels are numbered front left, front right, rear left, rear right.
/// </summary>
[GlobalClass]
public partial class CarVisual : Node3D
{
    private static readonly string[] WheelNames = { "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr" };

    [Export] public PackedScene? Model { get; set; }

    /// <summary>Distance in meters at which each level gives way to the next, then the distance where the car disappears. 0 means never.</summary>
    [Export] public float[] LevelDistances { get; set; } = { 20f, 50f, 120f, 0f };

    /// <summary>
    /// How much the paint and windows mirror what is around them, from 0, the GLB's own satin finish, to 1, fresh wax.
    /// What they mirror comes from the scene's sky and reflection probes. A levelkit Level brings its own.
    /// </summary>
    [Export(PropertyHint.Range, "0,1")] public float Gloss { get; set; } = 1f;

    /// <summary>
    /// The paint table that shades the body by the angle of light and view. Left empty, CarVisual looks for NAME_paint.tres
    /// beside the GLB, which carkit writes for every car whose SPEC["paint"] is not "standard". Without one, the body keeps
    /// the GLB's own material, made glossier by Gloss.
    /// </summary>
    [Export] public Texture2D? PaintTable { get; set; }

    /// <summary>Turn off to show the GLB's own material even when a paint table is there, for example on a slow machine.</summary>
    [Export] public bool PaintShading { get; set; } = true;

    /// <summary>The paint type the model was built with, such as "metallic", or "standard" for none.</summary>
    public string PaintType { get; private set; } = "standard";

    /// <summary>
    /// Which trim of the car to show, such as "stock" or "sport". Left empty, CarVisual shows Model as it is. Otherwise it loads
    /// the trim's own GLB from beside Model: NAME_stock.glb for a Model of NAME.glb, and NAME.glb for "rally".
    /// carkit writes one GLB per trim with build.py --trim. Set it before the node enters the tree.
    /// </summary>
    [Export] public string Trim { get; set; } = "";

    /// <summary>Slots to hide when the car loads, such as "wing" or "lamps". ShowPart changes them later.</summary>
    [Export] public string[] HiddenSlots { get; set; } = Array.Empty<string>();

    /// <summary>The trim the shown model was built as, from its trim_ node. "rally" for a model built before trims existed.</summary>
    public string TrimName { get; private set; } = "rally";

    /// <summary>The detachable parts on the shown model: slot to option, such as "wing" to "rally" or "hood" to "scoop".</summary>
    public IReadOnlyDictionary<string, string> FittedParts => _partOptions;

    /// <summary>Radians, positive steers right.</summary>
    public float SteerAngle { get; set; }
    public bool HeadLampsOn { get; set; }
    public bool BrakeLampsOn { get; set; }

    /// <summary>How tall a seated figure may be from its hips up, in meters, to fit under every car's roof.</summary>
    public const float SeatHeight = 0.80f;

    private static readonly string[] SeatNames = { "seat_driver", "seat_codriver" };
    private static StandardMaterial3D? _shade;
    private readonly Node3D?[] _seats = new Node3D?[2], _occupants = new Node3D?[2];

    private readonly Wheel[] _wheels = new Wheel[4];
    private readonly Dictionary<string, string> _partOptions = new();
    private readonly Dictionary<string, List<Node3D>> _partNodes = new();
    private StandardMaterial3D? _head, _brake, _paint, _glass;
    private ShaderMaterial? _lacquer;
    private static Shader? _paintShader;
    private bool _ready;

    private sealed class Wheel
    {
        public required Node3D Hub;
        public Vector3 Rest;
        public Node3D[] Meshes = Array.Empty<Node3D>();
        public Basis[] MeshBasis = Array.Empty<Basis>();
        public float Travel, Rate, Angle;
    }

    /// <summary>travel is meters above the resting place, positive when compressed. spinRate is radians per second, positive forward.</summary>
    public void SetWheel(int index, float travel, float spinRate)
    {
        if (!_ready) return;
        _wheels[index].Travel = travel;
        _wheels[index].Rate = spinRate;
    }

    public override void _Ready()
    {
        if (Model is null)
        {
            GD.PushError($"{Name}: set Model to an imported carkit GLB.");
            return;
        }
        var scene = Model;
        var car = scene.Instantiate<Node3D>();
        string built = car.FindChild("trim_*", true, false) is { } tag ? tag.Name.ToString()[5..] : "rally";
        if (Trim != "" && Trim != built)
        {
            string path = scene.ResourcePath.GetBaseName();
            if (built != "rally" && path.EndsWith("_" + built, StringComparison.Ordinal)) path = path[..^(built.Length + 1)];
            path += (Trim == "rally" ? "" : "_" + Trim) + ".glb";
            if (ResourceLoader.Exists(path))
            {
                car.Free();
                scene = GD.Load<PackedScene>(path);
                car = scene.Instantiate<Node3D>();
                built = car.FindChild("trim_*", true, false) is { } other ? other.Name.ToString()[5..] : Trim;
            }
            else GD.PushWarning($"{Name}: no {Trim} trim at {path}. Build it with tools/carkit/build.py --trim {Trim} and copy it beside {scene.ResourcePath}.");
        }
        TrimName = built;
        car.RotateY(Mathf.Pi);          // glTF noses point to +Z, Godot's forward is -Z
        AddChild(car);

        for (int i = 0; i < 4; i++)
        {
            if (car.FindChild(WheelNames[i], true, false) is not Node3D hub)
            {
                GD.PushError($"{Name}: the model has no {WheelNames[i]} node.");
                return;
            }
            var wheel = _wheels[i] = new Wheel { Hub = hub, Rest = hub.Position };
            int n = hub.GetChildCount();
            wheel.Meshes = new Node3D[n];
            wheel.MeshBasis = new Basis[n];
            for (int k = 0; k < n; k++)
            {
                wheel.Meshes[k] = hub.GetChild<Node3D>(k);
                wheel.MeshBasis[k] = wheel.Meshes[k].Basis;
            }
        }
        if (car.FindChild("paint_*", true, false) is { } marker) PaintType = marker.Name.ToString()[6..];
        if (PaintShading && PaintTable is null && PaintType != "standard")
        {
            string table = scene.ResourcePath.GetBaseName() + "_paint.tres";
            if (ResourceLoader.Exists(table)) PaintTable = GD.Load<Texture2D>(table);
            else GD.PushWarning($"{Name}: {scene.ResourcePath} has {PaintType} paint, but {table} is missing. Copy it from the carkit output to use it.");
        }
        foreach (var node in car.FindChildren("*", nameof(MeshInstance3D), true, false))
            SetUpMesh((MeshInstance3D)node);
        foreach (string slot in HiddenSlots) ShowPart(slot, false);
        for (int i = 0; i < 2; i++)
        {
            _seats[i] = car.FindChild(SeatNames[i], true, false) as Node3D;
            Sit(i);
        }
        _ready = true;
    }

    /// <summary>
    /// Shows or hides the part in a slot, such as "wing", at every detail level: for a wing knocked off in a crash, or a
    /// garage that takes parts off. Only parts the model was built with can be shown; build another trim for other options.
    /// </summary>
    public void ShowPart(string slot, bool visible)
    {
        if (!_partNodes.TryGetValue(slot, out var nodes))
        {
            if (_ready) GD.PushWarning($"{Name}: the model has no part in slot {slot}. It has: {string.Join(", ", _partOptions.Keys)}.");
            return;
        }
        foreach (var node in nodes) node.Visible = visible;
    }

    /// <summary>Whether the part in a slot is there and shown.</summary>
    public bool IsPartShown(string slot) => _partNodes.TryGetValue(slot, out var nodes) && nodes.Count > 0 && nodes[0].Visible;

    /// <summary>A detachable part's node is named like body_part_wing_rally_lod0: its kind, then slot and option, then its level.</summary>
    private static (string Slot, string Option)? PartOf(string name)
    {
        int at = name.IndexOf("_part_", StringComparison.Ordinal);
        if (at < 0) return null;
        string rest = name[(at + 6)..];
        int lod = rest.LastIndexOf("_lod", StringComparison.Ordinal);
        if (lod >= 0) rest = rest[..lod];
        string[] bits = rest.Split('_');
        return bits.Length == 2 ? (bits[0], bits[1]) : null;
    }

    /// <summary>
    /// Puts a figure in a seat, at any time, in place of whoever is there. The old figure is freed;
    /// call TakeOccupant first to keep it. The figure's origin is its hips and it faces +Z, as imported characters do.
    /// silhouette paints all of it near black, for a character with its own colors.
    /// </summary>
    public void SetOccupant(CarSeat seat, Node3D figure, bool silhouette = false)
    {
        int i = (int)seat;
        if (_occupants[i] != figure) TakeOccupant(seat)?.QueueFree();
        _occupants[i] = figure;
        if (silhouette)
            foreach (var part in Parts(figure))
                part.MaterialOverride = _shade ??= new StandardMaterial3D { AlbedoColor = new Color(0.006f, 0.006f, 0.007f), Roughness = 0.5f };
        if (_ready) Sit(i);
    }

    /// <summary>The same for a model file, such as carkit's driver.glb. Returns the new figure.</summary>
    public Node3D SetOccupant(CarSeat seat, PackedScene figure, bool silhouette = false)
    {
        var node = figure.Instantiate<Node3D>();
        SetOccupant(seat, node, silhouette);
        return node;
    }

    public Node3D? Occupant(CarSeat seat) => _occupants[(int)seat];

    /// <summary>Empties a seat and frees the figure.</summary>
    public void ClearOccupant(CarSeat seat) => TakeOccupant(seat)?.QueueFree();

    /// <summary>Empties a seat and hands over the figure, for example to put it in another car.</summary>
    public Node3D? TakeOccupant(CarSeat seat)
    {
        var figure = _occupants[(int)seat];
        _occupants[(int)seat] = null;
        figure?.GetParent()?.RemoveChild(figure);
        return figure;
    }

    private void Sit(int i)
    {
        if (_occupants[i] is not { } figure) return;
        if (_seats[i] is not { } place)
        {
            GD.PushError($"{Name}: the model has no {SeatNames[i]} node. Build it again with the current carkit.");
            return;
        }
        if (figure.GetParent() is null) place.AddChild(figure);
        else if (figure.GetParent() != place) figure.Reparent(place, false);
        foreach (var part in Parts(figure)) SetRange(part);
    }

    private static IEnumerable<GeometryInstance3D> Parts(Node3D figure)
    {
        if (figure is GeometryInstance3D self) yield return self;
        foreach (var node in figure.FindChildren("*", nameof(GeometryInstance3D), true, false)) yield return (GeometryInstance3D)node;
    }

    /// <summary>Shows a mesh only at its own level's distances. A figure without levels shows until the car turns into a solid box.</summary>
    private void SetRange(GeometryInstance3D mesh)
    {
        float End(int k) => k >= 0 && k < LevelDistances.Length ? LevelDistances[k] : 0f;
        string name = mesh.Name;
        int at = name.LastIndexOf("_lod", StringComparison.Ordinal);
        bool leveled = int.TryParse(at < 0 ? "" : name.AsSpan(at + 4), out int level);
        mesh.VisibilityRangeBegin = leveled ? End(level - 1) : 0f;
        mesh.VisibilityRangeEnd = End(leveled ? level : 2);
        mesh.LodBias = 128f;             // the levels are hand built, so keep Godot from simplifying them further
    }

    private void SetUpMesh(MeshInstance3D mesh)
    {
        string name = mesh.Name;
        if (name.Contains("_lod", StringComparison.Ordinal)) SetRange(mesh);
        if (PartOf(name) is { } part)
        {
            _partOptions[part.Slot] = part.Option;
            if (!_partNodes.TryGetValue(part.Slot, out var nodes)) _partNodes[part.Slot] = nodes = new List<Node3D>();
            nodes.Add(mesh);
        }

        // Each car gets its own lamp material. Otherwise one car braking would light up every car.
        if (name.StartsWith("lamps_head", StringComparison.Ordinal)) mesh.SetSurfaceOverrideMaterial(0, _head ??= Own(mesh));
        else if (name.StartsWith("lamps_brake", StringComparison.Ordinal)) mesh.SetSurfaceOverrideMaterial(0, _brake ??= Own(mesh));
        else if (PaintShading && PaintTable is not null && name.StartsWith("body", StringComparison.Ordinal)) mesh.SetSurfaceOverrideMaterial(0, _lacquer ??= Lacquer(mesh));
        else if (Gloss > 0 && name.StartsWith("body", StringComparison.Ordinal)) mesh.SetSurfaceOverrideMaterial(0, _paint ??= Wax(mesh, 0.05f, 0.3f));
        else if (Gloss > 0 && name.StartsWith("glass", StringComparison.Ordinal)) mesh.SetSurfaceOverrideMaterial(0, _glass ??= Wax(mesh, 0.02f, 0.1f));
    }

    private static StandardMaterial3D? Own(MeshInstance3D mesh)
    {
        var copy = mesh.Mesh.SurfaceGetMaterial(0)?.Duplicate() as StandardMaterial3D;
        if (copy is not null) copy.EmissionEnabled = true;
        return copy;
    }

    /// <summary>The paint shader on the body's own livery. The livery's alpha tells it which layer of the table each pixel reads.</summary>
    private ShaderMaterial? Lacquer(MeshInstance3D mesh)
    {
        if (mesh.Mesh.SurfaceGetMaterial(0) is not StandardMaterial3D from) return null;
        var paint = new ShaderMaterial { Shader = _paintShader ??= GD.Load<Shader>("res://addons/car_visual/car_paint.gdshader") };
        paint.SetShaderParameter("livery", from.AlbedoTexture);
        paint.SetShaderParameter("paint_table", PaintTable);
        paint.SetShaderParameter("gloss", Gloss);
        return paint;
    }

    /// <summary>A smoother, more reflective copy. Reflections grow towards the edges of the car, as they do on real lacquer.</summary>
    private StandardMaterial3D? Wax(MeshInstance3D mesh, float roughness, float metallic)
    {
        var copy = mesh.Mesh.SurfaceGetMaterial(0)?.Duplicate() as StandardMaterial3D;
        if (copy is null) return null;
        copy.Roughness = Mathf.Lerp(copy.Roughness, roughness, Gloss);
        copy.MetallicSpecular = Mathf.Lerp(copy.MetallicSpecular, 0.8f, Gloss);
        copy.Metallic = Mathf.Lerp(copy.Metallic, metallic, Gloss);      // real lacquer reflects less head-on, but then a dark street hardly shows
        return copy;
    }

    public override void _Process(double delta)
    {
        if (!_ready) return;
        for (int i = 0; i < 4; i++)
        {
            Wheel w = _wheels[i];
            w.Angle = Mathf.PosMod(w.Angle + w.Rate * (float)delta, Mathf.Tau);
            w.Hub.Position = w.Rest + new Vector3(0, w.Travel, 0);
            w.Hub.Basis = new Basis(Vector3.Up, i < 2 ? -SteerAngle : 0f);
            // The left wheels are the right model turned around, so spin in the hub's axes, not the mesh's own.
            var spin = new Basis(Vector3.Right, w.Angle);
            for (int k = 0; k < w.Meshes.Length; k++) w.Meshes[k].Basis = spin * w.MeshBasis[k];
        }
        if (_head is not null) _head.EmissionEnergyMultiplier = HeadLampsOn ? 3f : 0f;
        if (_brake is not null) _brake.EmissionEnergyMultiplier = BrakeLampsOn ? 4f : 0f;
    }
}
