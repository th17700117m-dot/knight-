shader_type canvas_item;
// 울부짖음: 입에서 퍼지는 두꺼운 공기 파동. 제 색이 없이 뒤의 그림을 렌즈처럼 밀고, 앞쪽은 밝히고 뒤쪽은 누른다
// 밝기는 다섯 단이고 단 사이는 바둑판 도트로 섞는다. 퍼질수록 단이 하나씩 빠지며 옅어진다
render_mode unshaded;
uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform vec2 box = vec2(420.0, 300.0);
uniform float age = 0.0;
uniform float face = 1.0;
uniform float power = 1.0;

void fragment() {
	vec2 cell = floor(UV * box);
	vec2 p = cell + 0.5 - box * 0.5;
	p.x *= face;
	vec2 q = vec2(p.x, p.y * 1.18);
	float r = length(q);
	float a = atan(q.y, q.x);
	vec2 out_dir = q / max(r, 1.0);
	float dither = (mod(cell.x + cell.y, 2.0) - 0.5) * 0.9;
	float push = 0.0;
	float lift = 0.0;
	for (int i = 0; i < 2; i++) {
		float t = (age - float(i) * 0.2) / 0.7;
		if (t <= 0.0 || t >= 1.0) { continue; }
		float far = (1.0 - pow(1.0 - t, 1.8)) * (178.0 - float(i) * 34.0) * power + 8.0;
		float edge = 1.0 - smoothstep(0.75, 1.45, abs(a + 0.1));  // 앞으로만 퍼지고 양 끝은 스러진다
		float fade = edge * (1.0 - t * t) * (1.0 - 0.3 * float(i));
		float wide = (12.0 + 16.0 * t) * (0.55 + 0.45 * edge) * mix(0.7, 1.0, power);
		float x = (far - r) / wide;  // 0 앞 ~ 1 뒤
		if (x < 0.0 || x > 1.0) { continue; }
		push += sin(x * PI) * fade * 9.0;
		// 앞 셋째까지는 밝고, 그 뒤는 어둡다
		lift += (x < 0.42 ? sin(x / 0.42 * PI * 0.5 + 0.5) * 3.1 : -sin((x - 0.42) / 0.58 * PI) * 2.6) * fade;
	}
	float level = clamp(floor(lift + dither + 0.5), -2.0, 3.0);
	vec2 shift = out_dir * push;
	shift.x *= face;
	vec3 back = texture(screen, SCREEN_UV - floor(shift + 0.5) / vec2(640.0, 360.0)).rgb;
	if (level > 0.0) { back = back * (1.0 + 0.2 * level) + vec3(0.045, 0.042, 0.038) * level; }
	else { back *= 1.0 + 0.2 * level; }
	COLOR = vec4(back, push < 0.5 && level == 0.0 ? 0.0 : 1.0);
}
