shader_type canvas_item;
// 바닥에 깔리는 경고. 한 칸 단위로 끊어 도트로 보인다
varying vec4 info;
varying vec2 world;

void vertex() {
	info = COLOR;
	world = VERTEX;
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

// 둘레를 따라 들쭉날쭉한 정도 0~1
float lump(float a, float seed) {
	return 0.5 + 0.22 * sin(a * 5.0 + seed) + 0.16 * sin(a * 9.0 - seed * 2.0) + 0.12 * sin(a * 16.0 + seed * 3.0);
}

void fragment() {
	vec2 p = floor(UV) + 0.5;
	vec2 cell = floor(world);
	float r = info.r * 256.0;
	float k = info.g;
	int kind = int(info.b * 8.0 + 0.5);
	vec2 v = p * vec2(1.0, 1.5);
	float d = length(v);
	float a = atan(v.y, v.x);
	float seed = floor(world.x - UV.x + 0.5) * 0.37;
	vec4 col = vec4(0.0);
	if (kind <= 1) {  // 번지는 웅덩이: 산성, 피
		vec3 lit = kind == 0 ? vec3(0.80, 0.47, 1.0) : vec3(0.86, 0.17, 0.15);
		vec3 mid = kind == 0 ? vec3(0.50, 0.20, 0.72) : vec3(0.56, 0.06, 0.08);
		vec3 deep = kind == 0 ? vec3(0.22, 0.07, 0.34) : vec3(0.27, 0.02, 0.05);
		float edge = r - 4.0 * lump(a, seed);
		float pool = (edge - 3.0) * (0.25 + 0.75 * k) - 5.0 * (1.0 - k) * lump(a, seed + 4.0);
		if (d < pool) {
			col = vec4(deep, 0.5 + 0.3 * k);
			vec2 b = floor(cell / vec2(6.0, 4.0));
			float beat = fract(TIME * (0.7 + hash(b)) + hash(b + 3.0));
			vec2 q = mod(cell, vec2(6.0, 4.0));
			if (d > pool - 3.0) {
				col = vec4(mid, 0.6 + 0.35 * k);
			} else if (hash(b + 7.0) > 0.62 && beat < 0.55) {  // 부글거리는 거품
				if (q.y == 1.0 && q.x >= 1.0 && q.x <= 3.0) {
					col = vec4(beat < 0.4 ? mid : lit, 0.9);
				} else if (q.y == 0.0 && q.x == 2.0 && beat > 0.15) {
					col = vec4(lit, 0.9);
				}
			}
		} else if (d < edge) {
			col = vec4(deep, 0.26);
			if (hash(cell) > 0.965) {
				col = vec4(mid, 0.8);
			}
		}
		if (d < edge && d > edge - 2.2) {
			col = vec4(k > 0.8 ? lit : mix(mid, lit, 0.45), 0.7 + 0.25 * k);
		}
	} else if (kind <= 3) {  // 내리꽂힐 자리: 짙어지는 그림자와 벌어지는 금
		vec3 lit = kind == 2 ? vec3(1.0, 0.33, 0.22) : vec3(0.95, 0.74, 0.36);
		vec3 mid = kind == 2 ? vec3(0.66, 0.13, 0.11) : vec3(0.60, 0.42, 0.16);
		if (d < r) {
			col = vec4(mid * 0.45, 0.2);
			if (d < r * k) {
				col = vec4(0.03, 0.02, 0.03, 0.3 + 0.25 * k);
			}
			float n = 9.0;
			float bend = 0.13 * (hash(vec2(floor(d / 7.0), seed)) - 0.5);
			float s = (a / TAU + 0.5 + bend * 0.35) * n;
			float off = abs(fract(s + hash(vec2(seed, 2.0))) - 0.5) / n * TAU * d;
			if (k > 0.0 && off < 0.9 && d > 5.0 && d < r * (0.2 + 0.75 * k)) {
				col = vec4(d > r * k * 0.7 ? lit : mid, 0.85);
			}
			float m = floor(r * TAU / 11.0);
			float chip = hash(vec2(floor((a / TAU + 0.5) * m), seed));
			if (d > r - 2.2 - step(0.6, chip) && fract((a / TAU + 0.5) * m) < 0.8) {
				col = vec4(k > 0.8 ? lit : mix(mid, lit, 0.6), 0.8 + 0.2 * k);
			}
		}
	} else if (kind == 5) {  // 돌진이 지나갈 길. 앞으로 차오르고, 다 차면 달려온다
		vec2 size = vec2(info.r * 512.0, info.a * 128.0);
		vec2 q = floor(UV) + 0.5;
		vec3 lit = vec3(1.0, 0.27, 0.18);
		vec3 mid = vec3(0.62, 0.09, 0.09);
		float side = min(q.y, size.y - q.y);
		bool full = q.x < size.x * k;
		col = vec4(mid, full ? 0.26 + 0.2 * k : 0.13);
		float bend = q.x - 26.0 * TIME * (1.0 + 2.0 * k) + abs(q.y - size.y * 0.5) * 0.9;  // 앞을 가리키는 꺾쇠
		if (mod(bend, 34.0) < 7.0 && side > 5.0) {
			col = vec4(full ? lit : mid, full ? 0.35 + 0.35 * k : 0.3);
		}
		if (side < 2.0 || q.x > size.x - 2.0) {
			col = vec4(mix(mid, lit, 0.4 + 0.6 * k), hash(vec2(floor(q.x / 5.0), 3.0)) > 0.12 ? 0.9 : 0.35);
		}
	} else if (kind == 6) {  // 내리찍혀 갈라진 바닥
		if (d < r) {
			float n = 11.0;
			float bend = 0.4 * (hash(vec2(floor(d / 6.0), seed)) - 0.5);
			float s = (a / TAU + 0.5) * n + bend;
			float ray = floor(s);
			float off = abs(fract(s) - 0.5) / n * TAU * d;
			float long_ = r * (0.45 + 0.55 * hash(vec2(ray, seed)));
			if (d < r * 0.22 && hash(floor(cell / 2.0)) > 0.3) {
				col = vec4(0.04, 0.035, 0.05, 0.85 * k);
			} else if (d < long_ && off < 1.5 * (1.0 - d / long_) + 0.5) {
				col = vec4(0.04, 0.035, 0.05, 0.9 * k);
			} else if (d < long_ && off < 1.5 * (1.0 - d / long_) + 1.5 && p.y > 0.0) {
				col = vec4(0.45, 0.45, 0.5, 0.45 * k);
			}
		}
	} else {  // 얼어붙은 바닥
		float edge = r - 5.0 * lump(a, seed);
		if (d < edge) {
			col = vec4(0.45, 0.70, 0.86, 0.3 * k);
			vec2 b = floor((cell + vec2(cell.y * 0.5, 0.0)) / vec2(17.0, 9.0));
			if (hash(b) > 0.55) {
				col = vec4(0.62, 0.84, 0.95, 0.36 * k);
			}
			float s = (cell.x + cell.y * 1.7) / 23.0;
			if (hash(cell) > 0.986 || (fract(s) < 0.05 && hash(vec2(floor(s), floor(cell.y / 6.0))) > 0.5)) {
				col = vec4(0.90, 0.97, 1.0, 0.75 * k);
			}
			if (d > edge - 2.2) {
				col = vec4(0.80, 0.94, 1.0, 0.75 * k);
			} else if (d > edge - 4.5) {
				col = vec4(0.36, 0.60, 0.78, 0.5 * k);
			}
		}
	}
	COLOR = col;
}
