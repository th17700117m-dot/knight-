shader_type canvas_item;
// 울부짖음: 입에서 앞으로 터져 나가는 찢긴 공기. 제 색이 없이 뒤의 그림을 렌즈처럼 밀고, 앞날은 밝히고 뒤는 누른다
// 파동의 앞은 둥글지 않다. 톱니 하나하나가 저마다의 빠르기로 날아가다 먼저 지친 것부터 떨어져 나간다
// 밝기는 다섯 단이고 단 사이는 바둑판 도트로 섞는다
render_mode unshaded;
uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform vec2 box = vec2(420.0, 300.0);
uniform float age = 0.0;
uniform float face = 1.0;
uniform float power = 1.0;
uniform float gloom = 0.0;  // 1이면 파동이 지나간 자리가 잠깐 어두워진다 (어둠)

float dice(float a, float b) {
	return fract(sin(a * 12.9898 + b * 78.233) * 43758.5453);
}

uniform float tilt = 0.1;  // 양수면 위로 내지른다

void fragment() {
	vec2 cell = floor(UV * box);
	vec2 p = cell + 0.5 - box * 0.5;
	p.x *= face;
	p.y += p.x * tilt;
	float dither = (mod(cell.x + cell.y, 2.0) - 0.5) * 0.9;
	float open = 9.0 + 0.5 * max(p.x, 0.0);  // 확성기처럼 벌어진다
	float v = p.y / open;
	float push = 0.0;
	float lift = 0.0;
	float shade = 0.0;
	if (p.x > 0.0 && abs(v) < 1.2) {
		for (int i = 0; i < 3; i++) {
			float n = float(i);
			float t = (age - n * 0.15) / 0.6;
			if (t <= 0.0 || t >= 1.0) { continue; }
			float s = (v + 1.2) * (2.3 + n * 0.5) + n * 0.37;
			float id = floor(s);
			float in_tooth = fract(s);
			float luck = dice(id, n);
			float tired = 1.0 - smoothstep(0.45 + 0.5 * luck, 0.7 + 0.5 * luck, t);
			float peak = 0.3 + 0.4 * dice(id, n + 7.0);  // 뾰족한 끝이 치우쳐 있다
			float spike = in_tooth < peak ? in_tooth / peak : (1.0 - in_tooth) / (1.0 - peak);
			float far = 6.0 + (1.0 - pow(1.0 - t, 1.7)) * (172.0 - n * 26.0) * power * (0.8 + 0.34 * luck) * (1.0 - 0.22 * v * v);
			float front = far + (spike - 0.4) * (14.0 + 34.0 * t) * (0.6 + 0.8 * luck);
			float edge = 1.0 - smoothstep(0.72, 1.12, abs(v));
			float wide = (17.0 + 27.0 * t) * (0.3 + 0.7 * spike) * (0.5 + 0.5 * edge) * mix(0.7, 1.0, power);
			float x = (front - p.x) / wide;  // 0 앞 ~ 1 뒤
			float fade = edge * tired * (1.0 - 0.7 * t * t) * (1.0 - 0.18 * n);
			if (i == 0 && gloom > 0.0 && p.x < front) {
				shade = max(shade, edge * smoothstep(0.0, 0.12, t) * (1.0 - smoothstep(0.6, 1.0, t)));
			}
			if (x < 0.0 || x > 1.0) { continue; }
			push += sin(x * PI) * fade * 11.0;
			lift += (x < 0.4 ? sin(x / 0.4 * PI * 0.5 + 0.5) * 3.2 : -sin((x - 0.4) / 0.6 * PI) * 2.6) * fade;
		}
	}
	float level = clamp(floor(lift + dither + 0.5), -2.0, 3.0);
	float dark = floor(shade * gloom * 3.6 + dither + 0.5);
	vec2 shift = normalize(vec2(1.0, v * 0.5)) * push;
	shift.x *= face;
	vec3 back = texture(screen, SCREEN_UV - floor(shift + 0.5) / vec2(640.0, 360.0)).rgb;
	if (dark > 0.0) { back *= 1.0 - 0.2 * dark; }
	if (level > 0.0) { back = back * (1.0 + 0.2 * level) + vec3(0.045, 0.042, 0.038) * level; }
	else { back *= 1.0 + 0.2 * level; }
	COLOR = vec4(back, push < 0.5 && level == 0.0 && dark <= 0.0 ? 0.0 : 1.0);
}
