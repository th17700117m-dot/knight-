shader_type canvas_item;
// 글자들이 서로 엉키고 핏물처럼 번지다 사라진다. p: 0 그대로, 1 다 사라짐. 도트 단위로만 움직인다

uniform float p = 0.0;
uniform vec2 mid = vec2(380.0, 190.0);

float rnd(vec2 v) {
	return fract(sin(dot(v, vec2(12.9898, 78.233))) * 43758.5453);
}

float soft(vec2 v) {
	vec2 i = floor(v);
	vec2 f = fract(v);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(rnd(i), rnd(i + vec2(1.0, 0.0)), f.x), mix(rnd(i + vec2(0.0, 1.0)), rnd(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 at = floor(UV / TEXTURE_PIXEL_SIZE) + 0.5;
	vec2 from = at - mid;
	float k = p * p;
	float turn = k * 2.6 * exp(-length(from * vec2(0.6, 1.0)) / 120.0) * (soft(at * 0.012) > 0.5 ? 1.0 : -0.8);
	from = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * from;
	from.y *= 1.0 + 1.5 * k;
	vec2 bend = vec2(soft(at * 0.035 + p * 1.4), soft(at * 0.035 + 40.0 - p)) - 0.5;
	bend += (vec2(soft(at * 0.11 + 9.0), soft(at * 0.11 + 70.0)) - 0.5) * 0.4;
	vec2 to = mid + from + bend * 120.0 * k;
	float ink = 0.0;
	float wide = p * 7.0 * soft(at * 0.08 + 5.0);
	for (int i = 0; i < 12; i++) {
		float a = float(i) * 2.4;
		float r = wide * sqrt(float(i) / 11.0);
		ink = max(ink, texture(TEXTURE, floor(to + vec2(cos(a), sin(a) * 1.8) * r + vec2(0.5)) * TEXTURE_PIXEL_SIZE).r);
	}
	float gone = smoothstep(0.42, 1.0, p);
	ink *= step(gone * 1.05, soft(at * 0.09 + 3.0) * 0.6 + rnd(at) * 0.4 + 0.02);
	COLOR = vec4(ink * vec3(0.86, 0.12, 0.12) * (1.0 - 0.45 * p), 1.0);
}
