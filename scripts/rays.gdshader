shader_type canvas_item;
// 한가운데서 사방으로 뻗는 빛줄기. 두 칸짜리 도트로 끊고, 밝기는 네 단계뿐이다
uniform vec2 area = vec2(640.0, 360.0);
uniform vec2 mid = vec2(320.0, 170.0);
uniform vec3 deep : source_color = vec3(0.4, 0.2, 0.05);
uniform vec3 tone : source_color = vec3(0.95, 0.65, 0.25);
uniform vec3 hot : source_color = vec3(1.0, 0.95, 0.8);
uniform float power = 0.0; // 0~1
uniform float spin = 0.0;
uniform float far = 260.0;

float hash(float n) { return fract(sin(n * 127.1) * 43758.5453); }

void fragment() {
	vec2 p = floor(UV * area / 2.0) * 2.0 + 1.0;
	vec2 d = p - mid;
	float r = length(d * vec2(1.0, 1.12));
	float a = atan(d.y, d.x) / 6.2831853 + 0.5;
	float lit = 0.0;
	// 굵은 줄기와 가는 줄기가 서로 반대로 천천히 돈다
	for (int k = 0; k < 2; k++) {
		float n = k == 0 ? 13.0 : 22.0;
		float u = fract(a + (k == 0 ? spin : -spin * 1.6)) * n;
		float id = floor(u);
		float w = (0.16 + 0.24 * hash(id + float(k) * 40.0)) * (k == 0 ? 1.0 : 0.6);
		float reach = far * (0.62 + 0.38 * hash(id * 3.0 + 7.0 + float(k)));
		float edge = 1.0 - abs(fract(u) - 0.5) / w;
		lit += max(0.0, edge) * clamp(1.0 - r / reach, 0.0, 1.0) * (k == 0 ? 1.25 : 0.9);
	}
	lit = lit * (1.25 - 0.4 * r / far) + max(0.0, 1.0 - r / (far * 0.36)) * 0.55;
	lit *= power;
	// 단계 사이는 바둑판무늬로 섞는다
	float dither = mod(floor(p.x / 2.0) + floor(p.y / 2.0), 2.0) * 0.12;
	float s = floor((lit + dither) * 4.0) / 4.0;
	vec3 c = s > 0.74 ? hot : s > 0.49 ? tone : mix(deep, tone, s > 0.24 ? 0.55 : 0.0);
	float alpha = s <= 0.0 ? 0.0 : s < 0.26 ? 0.4 : s < 0.51 ? 0.62 : 0.85;
	COLOR = vec4(c, alpha);
}
