shader_type canvas_item;
// 계약하는 동안 화면 가장자리에서 살과 핏줄이 기어든다. 두 칸짜리 도트, 다섯 단계 색
uniform vec2 area = vec2(640.0, 360.0);
uniform vec2 corner = vec2(0.0);
const vec2 VIEW = vec2(640.0, 360.0);
uniform float grow = 0.0; // 0~1
uniform float beat = 0.0; // 0~1
uniform float age = 0.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float lumps(vec2 p) {
	return noise(p / 17.0 + vec2(0.0, age * 0.12)) * 0.6 + noise(p / 7.0 - vec2(age * 0.1, 0.0)) * 0.4;
}

// 안쪽으로 얼마나 덮였나. 0보다 크면 살
float flesh(vec2 p) {
	vec2 q = min(p, VIEW - p);
	float e = min(q.x, q.y * 1.25);
	return grow * (26.0 + 9.0 * beat) + (lumps(p) - 0.5) * 46.0 * min(1.0, grow * 1.6) - e;
}

void fragment() {
	vec2 p = floor((UV * area - corner) / 2.0) * 2.0 + 1.0;
	vec2 q = min(p, VIEW - p);
	float e = min(q.x, q.y * 1.25);
	float d = flesh(p);
	vec3 tones[5] = vec3[5](vec3(0.055, 0.008, 0.016), vec3(0.16, 0.022, 0.035), vec3(0.32, 0.05, 0.075), vec3(0.52, 0.11, 0.13), vec3(0.78, 0.30, 0.27));
	vec4 col = vec4(0.03, 0.0, 0.006, grow * 0.74);
	float web = abs(noise(p / 34.0 + 7.0) - 0.5) + abs(noise(p / 15.0 + 31.0) - 0.5) * 0.22;
	float reach = grow * 190.0 - e;
	if (reach > 0.0 && web < 0.035 * min(1.0, reach / 60.0)) {
		float wave = sin(e * 0.06 + age * 7.0) * 0.5 + 0.5;
		col = vec4(tones[web < 0.014 ? 2 + int(wave * 1.9) : 1 + int(wave * 1.3)], 1.0);
	}
	if (d > 0.0) {
		float lit = (flesh(p) - flesh(p + vec2(-3.0, -4.0))) * 0.055;
		float k = 2.0 + lit * 3.0 + (noise(p / 4.0) - 0.5) * 1.1 + beat * 0.8 - (d < 2.5 ? 1.6 : 0.0);
		col = vec4(tones[int(clamp(k + 0.3, 0.0, 4.0))], 1.0);
	}
	COLOR = col;
}
