using System.Collections.Generic;
using Godot;

namespace LevelKit;

/// <summary>
/// The picture that shiny tarmac reflects at night. A second camera looks at the level from under the road, where the
/// mirror image of the player's camera would be. Level adds one by itself, and it follows the viewport's current camera.
/// </summary>
public partial class RoadMirror : SubViewport
{
    public required Level Level { get; init; }
    /// <summary>Every material that samples the mirror. Code() goes into their shaders.</summary>
    public required IReadOnlyCollection<ShaderMaterial> Roads { get; init; }
    /// <summary>Size of the mirror picture against the screen. The road blurs it, so half is plenty.</summary>
    public float Detail { get; init; } = 0.5f;
    public float Reach { get; init; } = 350;
    public uint Hidden { get; init; }

    private readonly Camera3D _eye = new();
    private float _along = -1;
    private Vector3 _last;

    public override void _Ready()
    {
        ProcessPriority = 1000;                 // after the game has moved its camera
        RenderTargetUpdateMode = UpdateMode.Always;
        UseHdr2D = true;                        // lamps stay brighter than white
        PositionalShadowAtlasSize = 0;
        AddChild(_eye);
        foreach (ShaderMaterial road in Roads)
        {
            road.SetShaderParameter("mirror", GetTexture());
            // The Compatibility renderer hands the picture over ready for the screen, so its curve has to come off again.
            road.SetShaderParameter("curve", RenderingServer.GetCurrentRenderingMethod() == "gl_compatibility" ? 2.2f : 1);
        }
    }

    /// <summary>The mirror needs the sky and fog of the level but no glow or tone mapping, because the main picture adds those.</summary>
    public void Use(Environment world)
    {
        var plain = (Environment)world.Duplicate();
        plain.GlowEnabled = false;
        plain.TonemapMode = Environment.ToneMapper.Linear;
        _eye.Environment = plain;
    }

    public override void _Process(double delta)
    {
        Viewport screen = GetParent().GetViewport();
        if (screen.GetCamera3D() is not { } from) return;
        Vector2I size = (Vector2I)(screen.GetVisibleRect().Size * Detail).Max(Vector2.One * 16);
        if (Size != size) Size = size;

        // The mirror lies along the stretch of road in front of the camera.
        Vector3 at = Level.ToLocal(from.GlobalPosition);
        _along = Level.DistanceAlong(at, at.DistanceTo(_last) > 20 ? -1 : _along);
        _last = at;
        Transform3D near = Level.GlobalTransform * Level.At(_along + 4);
        Vector3 ahead = (Level.ToGlobal(Level.At(_along + 24).Origin) - near.Origin).Normalized();
        if (ahead.IsZeroApprox()) ahead = -near.Basis.Z;        // the last meters of the road
        Vector3 up = near.Basis.X.Cross(ahead).Normalized();
        var road = new Plane(up, near.Origin);

        Transform3D eye = from.GlobalTransform.Orthonormalized();
        Vector3 Flip(Vector3 v) => v - 2 * v.Dot(up) * up;
        // A mirrored basis is left-handed, so X is turned around as well. The shader turns the picture back.
        _eye.GlobalTransform = new Transform3D(
            new Basis(-Flip(eye.Basis.X), Flip(eye.Basis.Y), Flip(eye.Basis.Z)),
            eye.Origin - 2 * road.DistanceTo(eye.Origin) * up);
        (_eye.Fov, _eye.Size, _eye.Near, _eye.Far) = (from.Fov, from.Size, from.Near, Mathf.Min(from.Far, Reach));
        (_eye.Projection, _eye.KeepAspect) = (from.Projection, from.KeepAspect);
        _eye.CullMask = from.CullMask & ~Hidden;
        RenderingServer.GlobalShaderParameterSet(Plane, new Vector4(up.X, up.Y, up.Z, road.D));
    }

    /// <summary>Where the mirror lies, as a shader global. Every material of the level reads it, so it has to exist before they do.</summary>
    private const string Plane = "road_mirror";

    private static bool _prepared;

    public static void Prepare()
    {
        if (_prepared) return;
        _prepared = true;
        RenderingServer.GlobalShaderParameterAdd(Plane, RenderingServer.GlobalShaderParameterType.Vec4, new Vector4(0, 1, 0, 0));
    }

    /// <summary>
    /// Goes first in the fragment() of everything in the level. The mirror's camera is under the road, so whatever is
    /// down there with it, such as the streets below a raised road, must not get in its way.
    /// </summary>
    public static string Clip(uint hidden) => $$"""
        if ((CAMERA_VISIBLE_LAYERS & {{hidden}}u) == 0u) {
            vec3 place = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
            if (dot(road_mirror.xyz, place) - road_mirror.w < -0.3 + 0.03 * VERTEX.z) discard;
        }
        """;

    /// <summary>Shader declarations for a surface that reflects. Call reflection() in fragment().</summary>
    public const string Declare = """
        uniform sampler2D mirror : filter_linear, repeat_disable, hint_default_black;
        uniform float wet = 1.0;
        uniform float amount = 1.0;
        uniform float curve = 1.0;
        vec3 reflection(vec3 at, vec3 view, vec3 normal, float grain, mat4 to_screen, float to_screen_up, vec2 pixel) {
            // A point as far under the mirror as the road is above it, so that things meet their reflection on slopes too.
            float h = dot(road_mirror.xyz, at) - road_mirror.w;
            vec4 p = to_screen * vec4(at - 2.0 * h * road_mirror.xyz, 1.0);
            vec2 uv = p.xy / p.w * 0.5 + 0.5;
            uv = vec2(1.0 - uv.x, to_screen_up > 0.0 ? 1.0 - uv.y : uv.y) + vec2(grain * 0.010, 0.0);
            // Rough tarmac drags each light out into a streak towards the viewer.
            vec3 sum = vec3(0.0);
            float all = 0.0;
            float noise = fract(52.9829189 * fract(dot(pixel, vec2(0.06711056, 0.00583715))));    // hides the steps between samples
            for (int i = 0; i < 16; i++) {
                float k = (float(i) + noise) / 16.0 * 2.0 - 1.0;
                float w = 1.0 - 0.85 * k * k;
                vec2 q = uv + vec2(0.0, k * mix(0.12, 0.075, wet));
                w *= step(0.0, q.y) * step(q.y, 1.0);
                sum += min(texture(mirror, q).rgb, vec3(3.0)) * w;
                all += w;
            }
            // Water shines from every side. Dry tarmac only does so far ahead, where the eye skims along it.
            float skim = 1.0 - clamp(dot(normal, view), 0.0, 1.0);
            float fresnel = mix(0.015 + 0.33 * pow(skim, 5.0), 0.10 + 0.70 * pow(skim, 3.0), wet);
            return pow(sum / max(all, 0.001), vec3(curve)) * fresnel * amount * smoothstep(2.5, 1.0, abs(h));
        }
        """;
}
