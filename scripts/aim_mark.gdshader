shader_type canvas_item;
// 던지는 스킬의 범위. 바닥에만 깔리는 도트 표시라서 모든 계산을 한 칸 단위로 끊어서 한다
uniform vec2 spots[16];
uniform int count = 0;
uniform float r = 60.0;
uniform int kind = 0;  // 0 얼음, 1 불, 2 폭발, 3 섬광, 4 유인, 5 설치
uniform vec3 main_color = vec3(1.0);
uniform vec3 deep_color = vec3(0.5);
uniform float t = 0.0;
varying vec2 world;

void vertex() {
	world = VERTEX;
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec2 p = floor(world) + 0.5;
	float d = 1e6;
	vec2 at = vec2(0.0);
	bool cross_ = false;
	for (int i = 0; i < count; i++) {
		vec2 c = floor(spots[i]) + 0.5;
		vec2 q = abs(p - c);
		float l = length((p - c) * vec2(1.0, 1.5));
		if (l < d) {
			d = l;
			at = c;
		}
		cross_ = cross_ || (q.y < 0.6 && q.x > 1.5 && q.x < 5.0) || (q.x < 0.6 && q.y > 1.5 && q.y < 4.0);
	}
	float e = r - d;  // 테두리에서 안쪽으로 들어온 거리
	vec2 v = (p - at) * vec2(1.0, 1.5);
	float a = atan(v.y, v.x) / TAU + 0.5;
	float n = max(6.0, floor(r * TAU / 15.0));
	bool dash = fract((a + t * 0.012) * n) < 0.62;
	vec4 col = vec4(0.0);
	if (e >= 0.0) {
		col = vec4(main_color, 0.05);
		float m = max(8.0, floor(r * TAU / 7.0));
		float k = floor(a * m);
		float f = abs(fract(a * m) - 0.5) * 2.0;
		if (kind == 0) {  // 가장자리에서 안으로 자라는 서리
			float long_ = 4.0 + 17.0 * pow(hash(vec2(k, 1.0)), 2.0);
			if (e < long_ * (1.0 - f)) {
				col = vec4(e > long_ * 0.45 ? main_color : deep_color, 0.62);
			} else if (hash(floor(p / vec2(2.0, 1.0))) > 0.988) {
				col = vec4(main_color, 0.35 + 0.3 * sin(t * 3.0 + p.x));
			}
		} else if (kind == 1) {  // 그을음과 불씨, 낼름대는 불꽃
			float long_ = 3.0 + 10.0 * hash(vec2(k, floor(t * 7.0 + hash(vec2(k, 3.0)) * 4.0)));
			if (hash(floor(p / vec2(5.0, 3.0))) > 0.62) {
				col = vec4(vec3(0.05, 0.03, 0.02), 0.3);
			}
			if (e < long_ * (1.0 - f)) {
				col = vec4(e > long_ * 0.4 ? main_color : deep_color, 0.7);
			} else if (hash(p + floor(t * 5.0)) > 0.992) {
				col = vec4(main_color, 0.9);
			}
		} else if (kind == 2) {  // 경고 빗금
			if (e < 9.0 && e > 3.5 && mod(p.x + p.y - floor(t * 10.0), 9.0) < 4.0) {
				col = vec4(deep_color, 0.55);
			}
		} else if (kind == 3) {  // 가운데로 모이는 빛살
			if (hash(vec2(k, 5.0)) > 0.45 && f < 0.2 && e < r * (0.12 + 0.2 * hash(vec2(k, 7.0)))) {
				col = vec4(main_color, 0.45);
			}
		} else if (kind == 4) {  // 안으로 빨려 드는 고리
			if (mod(d + floor(t * 26.0), 40.0) < 2.0 && fract(a * n * 0.5) < 0.5) {
				col = vec4(deep_color, 0.6);
			}
		}
	}
	if (e >= 0.0 && e < 2.2 && dash) {
		col = vec4(main_color, 0.95);
	} else if (e < 0.0 && e > -1.4 && dash) {
		col = vec4(0.02, 0.02, 0.03, 0.55);
	}
	if (cross_) {
		col = vec4(main_color, 0.95);
	}
	COLOR = col;
}
