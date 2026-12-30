shader_type canvas_item;
// 도트로 끊은 불길. UV 아래쪽이 불의 뿌리다
uniform vec2 cells = vec2(76.0, 58.0);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 p = floor(UV * cells);
	float t = floor(TIME * 14.0) / 14.0;
	float up = 1.0 - p.y / cells.y;
	float side = abs(p.x / cells.x - 0.5) * 2.0;
	float n = noise(vec2(p.x * 0.13 + sin(up * 5.0 + t * 2.0) * 0.5, p.y * 0.075 + t * 3.4)) * 0.65 + noise(vec2(p.x * 0.3, p.y * 0.16 + t * 5.0)) * 0.35;
	float heat = n * 1.2 + 0.3 - up * 0.95 - side * side * 0.62 - smoothstep(0.2, 0.0, up) * (0.35 + 0.5 * side);
	vec3 c = heat > 0.62 ? vec3(1.0, 0.93, 0.6) : heat > 0.44 ? vec3(1.0, 0.68, 0.2) : heat > 0.28 ? vec3(0.95, 0.4, 0.1) : vec3(0.6, 0.13, 0.07);
	COLOR = vec4(c, heat > 0.14 ? (heat > 0.28 ? 0.95 : 0.6) : 0.0);
}
