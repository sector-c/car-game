using Godot;

namespace LevelKit;

/// <summary>
/// Star-shaped glints on everything brighter than white: lamps, headlights and their reflections in car paint. A sheet
/// over the whole picture finds the bright spots and draws each out into four thin arms. Level adds one at night.
/// </summary>
public partial class Glints : MeshInstance3D
{
    public float Strength { get; init; } = 1;
    /// <summary>Brightness where a glint starts. White lettering on lit signs reaches about 2 and lamps 9.</summary>
    public float Threshold { get; init; } = 2.4f;

    public override void _Ready()
    {
        var sheet = new ShaderMaterial { RenderPriority = (int)Material.RenderPriorityMax, Shader = new Shader { Code = Code } };
        sheet.SetShaderParameter("strength", Strength);
        sheet.SetShaderParameter("threshold", Threshold);
        Mesh = new QuadMesh { Size = Vector2.One * 2, Material = sheet };
        CastShadow = ShadowCastingSetting.Off;
        CustomAabb = new Aabb(Vector3.One * -50000, Vector3.One * 100000);     // never out of sight
    }

    private const string Code = """
        shader_type spatial;
        render_mode unshaded, blend_add, depth_test_disabled, depth_draw_never, fog_disabled, shadows_disabled, cull_disabled;
        uniform sampler2D screen : hint_screen_texture, filter_linear_mipmap, repeat_disable;
        uniform float strength;
        uniform float threshold;
        void vertex() { POSITION = vec4(VERTEX.xy, 1.0, 1.0); }
        vec3 bright(vec2 uv) {
            vec3 c = min(textureLod(screen, uv, 1.0).rgb, vec3(9.0));
            float top = dot(c, vec3(0.35, 0.45, 0.20));
            return c * max(top - threshold, 0.0) / max(top, 0.001);
        }
        void fragment() {
            // Sizes are for a picture 1080 lines high, so glints look the same at any resolution.
            float scale = VIEWPORT_SIZE.y / 1080.0;
            vec2 px = scale / VIEWPORT_SIZE;
            vec2 a = normalize(vec2(1.0, 0.32)), b = vec2(-a.y, a.x);
            vec3 sum = vec3(0.0);
            for (int i = 1; i <= 14; i++) {
                float d = float(i) * 4.0;
                float w = pow(1.0 - float(i) / 15.0, 2.0);
                vec2 u = a * d * px, v = b * d * px;
                sum += (bright(SCREEN_UV + u) + bright(SCREEN_UV - u) + bright(SCREEN_UV + v) + bright(SCREEN_UV - v)) * w;
            }
            ALBEDO = sum * strength * 0.26;
        }
        """;
}
