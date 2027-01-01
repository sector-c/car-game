using System;
using Godot;
using LevelKit;

namespace TimeRally;

/// <summary>The ramps, speed marks and speed traps of a plan, built onto the road of a level.</summary>
public partial class RallyCourse : Node3D
{
    public const float RampUp = 12, RampLength = 20, RampHeight = 0.85f;
    private static readonly Color JumpColor = new("ffc93c"), SpeedColor = new("35d0ff"), TrapColor = new("ff5a7a");

    public required Level Level { get; init; }
    public required RallyPlan Plan { get; init; }

    private readonly Font _font = GD.Load<Font>("res://addons/racing/fonts/BarlowCondensed-ExtraBold.ttf");

    public override void _Ready()
    {
        foreach (float at in Plan.Jumps)
        {
            Ramp(at);
            Signs(at - 45, "JUMP", "", JumpColor);
        }
        foreach ((float at, float kmh) in Plan.SpeedMarks)
        {
            Band(at - 0.5f, at + 0.5f, -1, 1, SpeedColor);
            Signs(at, $"{kmh:0}", "SPEED", SpeedColor);
        }
        foreach ((float from, float kmh) in Plan.Traps)
        {
            float to = from + RallyPlan.TrapLength;
            Band(from - 0.5f, from + 0.5f, -1, 1, TrapColor);
            Band(to - 0.5f, to + 0.5f, -1, 1, TrapColor);
            Band(from, to, -1, -0.94f, TrapColor);
            Band(from, to, 0.94f, 1, TrapColor);
            Signs(from, $"{kmh:0}", "STAY ABOVE", TrapColor);
            Signs(to, "END", "TRAP", TrapColor);
        }
    }

    /// <summary>Up over RampUp meters and down again, across the whole road. Fast cars fly over the way down.</summary>
    private void Ramp(float at)
    {
        ArrayMesh mesh = Strip(at, at + RampLength, -0.98f, 0.98f, 1,
            d => d < RampUp ? RampHeight * d / RampUp : RampHeight * (RampLength - d) / (RampLength - RampUp));
        var body = new StaticBody3D { CollisionLayer = Level.GroundLayer, CollisionMask = 0 };
        body.SetMeta("surface", "Tarmac");
        using Shape3D shape = mesh.CreateTrimeshShape();
        body.AddChild(new CollisionShape3D { Shape = shape });
        mesh.SurfaceSetMaterial(0, new StandardMaterial3D
        {
            AlbedoTexture = Chevrons(), Roughness = 0.9f, CullMode = BaseMaterial3D.CullModeEnum.Disabled,
            TextureFilter = BaseMaterial3D.TextureFilterEnum.LinearWithMipmapsAnisotropic, EmissionEnabled = Level.IsNight, Emission = JumpColor * 0.05f,
        });
        body.AddChild(new MeshInstance3D { Mesh = mesh });
        AddChild(body);
    }

    /// <summary>Paint on the road. left and right go from -1 to 1 across it.</summary>
    private void Band(float from, float to, float left, float right, Color color)
    {
        ArrayMesh mesh = Strip(from, to, left, right, Math.Min(4, to - from), _ => 0);
        mesh.SurfaceSetMaterial(0, new StandardMaterial3D { AlbedoColor = color, ShadingMode = BaseMaterial3D.ShadingModeEnum.Unshaded, CullMode = BaseMaterial3D.CullModeEnum.Disabled });
        AddChild(new MeshInstance3D { Mesh = mesh, CastShadow = GeometryInstance3D.ShadowCastingSetting.Off });
    }

    private ArrayMesh Strip(float from, float to, float left, float right, float step, Func<float, float> height)
    {
        using var tool = new SurfaceTool();
        tool.Begin(Mesh.PrimitiveType.Triangles);
        int n = (int)MathF.Ceiling((to - from) / step);
        for (int i = 0; i <= n; i++)
        {
            float d = Math.Min(i * step, to - from), half = Level.WidthAt(from + d) / 2;
            for (int k = 0; k < 2; k++)
            {
                float x = k == 0 ? left : right;
                tool.SetUV(new Vector2(k, d / 4));
                tool.AddVertex(Level.At(from + d, x * half).Origin + Vector3.Up * (height(d) + 0.04f));
            }
        }
        for (int i = 0; i < n; i++)
            foreach (int k in new[] { 0, 2, 1, 1, 2, 3 }) tool.AddIndex(i * 2 + k);
        tool.GenerateNormals();
        return tool.Commit();
    }

    /// <summary>A board on each side of the road.</summary>
    private void Signs(float at, string big, string small, Color color)
    {
        if (at < 5) return;
        foreach (int side in new[] { -1, 1 })
        {
            var sign = new Node3D { Transform = Level.At(at, side * (Level.WidthAt(at) / 2 + 0.55f)) };
            sign.AddChild(Box(new Vector3(0.09f, 1.5f, 0.09f), new Vector3(0, 0.75f, 0), new Color("c9ccd1"), 0));
            sign.AddChild(Box(new Vector3(1.15f, 0.95f, 0.05f), new Vector3(0, 1.85f, 0), color, Level.IsNight ? 0.5f : 0.15f));
            sign.AddChild(Text(big, big.Length > 3 ? 105 : 130, small == "" ? 1.85f : 1.74f));
            if (small != "") sign.AddChild(Text(small, 44, 2.18f));
            AddChild(sign);
        }
    }

    private Label3D Text(string text, int size, float height) => new()
    {
        Text = text, Font = _font, FontSize = size, PixelSize = 0.005f, Position = new Vector3(0, height, 0.035f), Modulate = new Color("14161b"),
        OutlineSize = 0, DoubleSided = false,
    };

    private static MeshInstance3D Box(Vector3 size, Vector3 at, Color color, float glow) => new()
    {
        Position = at,
        Mesh = new BoxMesh { Size = size, Material = new StandardMaterial3D { AlbedoColor = color, EmissionEnabled = glow > 0, Emission = color, EmissionEnergyMultiplier = glow } },
    };

    /// <summary>Yellow arrows that point along the road.</summary>
    private static ImageTexture Chevrons()
    {
        const int Size = 128;
        Image image = Image.CreateEmpty(Size, Size, true, Image.Format.Rgb8);
        for (int y = 0; y < Size; y++)
            for (int x = 0; x < Size; x++)
            {
                float across = Math.Abs(x / (float)Size * 2 - 1), along = (y / (float)Size + across * 0.5f) % 1;
                image.SetPixel(x, y, along < 0.42f ? JumpColor.Darkened(0.35f) : new Color("25272c"));
            }
        image.GenerateMipmaps();
        return ImageTexture.CreateFromImage(image);
    }
}
