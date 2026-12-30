shader_type canvas_item;
// 체력이 낮을 때 방독면 렌즈 위아래로 번지는 피. 한 칸이 한 도트이고 색은 넷뿐이라 게임 그림과 같은 결이다.
// 가운데와 양옆은 비워서 싸움이 그대로 보인다.

uniform float level = 0.0;  // 0 없음, 1 죽기 직전
uniform float beat = 0.0;  // 심장이 뛰는 순간 1
uniform vec2 size = vec2(640.0, 360.0);

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

float wave(float x, float seed) {
	float i = floor(x);
	float f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(hash(vec2(i, seed)), hash(vec2(i + 1.0, seed)), f);
}

float blot(vec2 p, float seed) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i + seed), hash(i + vec2(1.0, 0.0) + seed), f.x), mix(hash(i + vec2(0.0, 1.0) + seed), hash(i + vec2(1.0, 1.0) + seed), f.x), f.y);
}

// 둥근 끝을 가진 피 줄기 하나가 이 도트를 덮는가. 칸마다 하나씩, 길이와 굵기가 다르다
float drip(vec2 p, float cell, float seed, float reach) {
	float i = floor(p.x / cell);
	float pick = hash(vec2(i, seed));
	float mid = (i + 0.3 + 0.4 * hash(vec2(i, seed + 3.0))) * cell;
	float wide = 1.0 + floor(hash(vec2(i, seed + 5.0)) * 2.4);
	float len = reach * (0.25 + 0.75 * pick) * step(0.42, pick);
	float away = abs(p.x - mid);
	float end = len - away * away / wide;
	return step(away, wide) * (end - p.y);
}

void fragment() {
	vec2 p = floor(UV * size);
	float up = p.y;
	float down = size.y - 1.0 - p.y;
	float near = min(up, down);
	float reach = level * (1.0 + 0.10 * beat);
	if (near > 96.0 * reach) {
		discard;
	}
	bool top = up < down;
	float x = p.x + (top ? 0.0 : 517.0);
	// 가운데로 갈수록 얕다
	float side = abs(p.x / size.x - 0.5) * 2.0;
	float deep = reach * (0.62 + 0.38 * side * side);
	float band = deep * (top ? 6.0 + 24.0 * wave(x / 34.0, 1.0) + 9.0 * wave(x / 9.0, 2.0) : 12.0 + 44.0 * wave(x / 46.0, 7.0) + 11.0 * wave(x / 11.0, 8.0));
	float in_ = band - near;
	if (top) {
		in_ = max(in_, max(drip(p, 23.0, 11.0, 84.0 * deep), drip(p + vec2(9.0, 0.0), 41.0, 17.0, 96.0 * deep)));
	} else {
		in_ = max(in_, (blot(vec2(x, near) / 7.0, 21.0) - 0.70 - near / (150.0 * deep + 1.0) * 0.5) * 30.0);
	}
	// 튄 방울
	vec2 cell = floor(vec2(x, near) / 9.0);
	vec2 spot = (cell + 0.25 + 0.5 * vec2(hash(cell + 31.0), hash(cell + 47.0))) * 9.0;
	float far = length(vec2(x, near) + 0.5 - spot);
	float some = step(1.0 - 0.30 * deep, hash(cell + 61.0)) * step(near, 62.0 * deep);
	in_ = max(in_, some * (0.8 + 2.2 * hash(cell + 71.0) - far));
	if (in_ <= 0.0) {
		discard;
	}
	vec3 thin = vec3(0.42, 0.03, 0.05);
	vec3 mid = vec3(0.30, 0.015, 0.035);
	vec3 core = vec3(0.17, 0.008, 0.025);
	float lump = blot(vec2(x, near) / 13.0, 5.0) * 7.0;
	vec3 c = in_ < 1.6 ? thin : (in_ + lump < 14.0 ? mid : core);
	// 젖은 빛 한 줄
	if (in_ > 1.6 && in_ < 3.2 && hash(vec2(floor(x / 5.0), 91.0)) > 0.78) {
		c = vec3(0.66, 0.12, 0.12);
	}
	COLOR = vec4(c + vec3(0.10, 0.01, 0.015) * beat, in_ < 1.6 ? 0.72 : 0.9);
}
