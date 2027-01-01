// Paint that changes with the angle of light and view, read from a carkit paint table (tools/carkit/paintlut.py).
// CarVisual puts it on the body when the car comes with NAME_paint.tres. The table's layout is described in paintlut.py:
// four reflection layers indexed by sin(N,H) and H.L, four scattering rows indexed by N.V, and a row of numbers per layer.
// The livery's alpha picks the layer: 255 paint, 191 vinyl, 127 rubber, 63 metal.
shader_type spatial;
render_mode cull_back;

uniform sampler2D livery : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D paint_table : filter_linear, repeat_disable;     // raw values: no color conversion, no mipmaps
uniform float gloss : hint_range(0.0, 1.0) = 1.0;                   // scales the clear coat and the mirrored surroundings

const float SIZE = 64.0;        // rows per reflection layer
const float WIDTH = 64.0;
const float ROWS = 261.0;        // 4 layers, 4 scattering rows, 1 row of numbers

varying vec3 v_color;            // the livery's own color, which metal flakes take
varying float v_layer;           // 0 to 3, fractional at the edge between two finishes

float across(float x) { return (clamp(x, 0.0, 1.0) * (WIDTH - 1.0) + 0.5) / WIDTH; }
vec4 row(float u, float r) { return texture(paint_table, vec2(u, (r + 0.5) / ROWS)); }
vec4 numbers(int k) { return texelFetch(paint_table, ivec2(k, 4 * int(SIZE) + 4), 0); }

vec3 reflection(int k, float s, float hl) {
	vec4 t = row(across(s), float(k) * SIZE + clamp(hl, 0.0, 1.0) * (SIZE - 1.0));
	return t.rgb / max(t.a, 1.0 / 255.0);     // stored as RGB/A, so it can go above 1
}

vec3 scattering(int k, float nv) { return row(across(nv), 4.0 * SIZE + float(k)).rgb; }

// A pixel between two layers reads both and blends them, as a four-deep 3D texture sampled at layer * 0.25 + 0.125 would.
void layers(float layer, out int k0, out int k1, out float f) {
	k0 = int(floor(layer));
	k1 = min(k0 + 1, 3);
	f = layer - float(k0);
}

void fragment() {
	vec4 c = texture(livery, UV);
	v_color = c.rgb;
	v_layer = clamp(4.0 * (1.0 - c.a), 0.0, 3.0);
	int k0, k1;
	float f;
	layers(v_layer, k0, k1, f);
	float nv = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec4 p = mix(numbers(k0), numbers(k1), f);
	float rough = mix(numbers(4 + k0).r, numbers(4 + k1).r, f);
	ALBEDO = c.rgb * mix(scattering(k0, nv), scattering(k1, nv), f);
	ROUGHNESS = rough;
	METALLIC = p.a * gloss;
	CLEARCOAT = p.r * gloss;
	CLEARCOAT_ROUGHNESS = p.g;
}

void light() {
	float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	if (nl > 0.0) {
		int k0, k1;
		float f;
		layers(v_layer, k0, k1, f);
		vec3 h = normalize(LIGHT + VIEW);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float hl = clamp(dot(h, LIGHT), 0.0, 1.0);
		float s = sqrt(1.0 - nh * nh);
		vec4 p = mix(numbers(k0), numbers(k1), f);
		vec3 lit = LIGHT_COLOR * ATTENUATION * nl;

		DIFFUSE_LIGHT += lit / PI;      // ALBEDO, with the scattering in it, multiplies this afterwards
		vec3 under = mix(reflection(k0, s, hl), reflection(k1, s, hl), f);
		SPECULAR_LIGHT += under * mix(vec3(1.0), v_color, p.b) * lit;

		// The clear coat's own highlight, which a custom light() has to draw itself.
		float a = max(p.g * p.g, 0.0004), d = nh * nh * (a * a - 1.0) + 1.0;
		float nv = clamp(dot(NORMAL, VIEW), 0.001, 1.0);
		float vis = 0.5 / (nl * (nv * (1.0 - a) + a) + nv * (nl * (1.0 - a) + a));
		float fresnel = 0.04 + 0.96 * pow(1.0 - hl, 5.0);
		SPECULAR_LIGHT += p.r * gloss * a * a / (PI * d * d) * vis * fresnel * lit;
	}
}
