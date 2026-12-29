shader_type canvas_item;
// 울부짖음: 입에서 퍼지는 얇은 공기 고리. 뒤의 그림을 밀어 일그러뜨리고, 고리 자리만 도트로 옅게 밝히고 어둡게 한다
render_mode unshaded;
uniform sampler2D screen : hint_screen_texture, filter_nearest;
uniform vec2 box = vec2(420.0, 300.0);
uniform float age = 0.0;
uniform float face = 1.0;
uniform float power = 1.0;

float hash(float n) { return fract(sin(n * 91.7) * 4375.5); }

void fragment() {
	vec2 p = floor(UV * box) + 0.5 - box * 0.5;
	p.x *= face;
	vec2 q = vec2(p.x, p.y * 1.18);
	float r = length(q);
	float a = atan(q.y, q.x);
	vec2 out_dir = q / max(r, 1.0);
	float push = 0.0;
	float light = 0.0;
	float shade = 0.0;
	for (int i = 0; i < 3; i++) {
		float t = (age - float(i) * 0.13) / 0.62;
		if (t <= 0.0 || t >= 1.0) { continue; }
		float far = (1.0 - pow(1.0 - t, 1.7)) * (172.0 - float(i) * 26.0) * power + 7.0;
		float wide = 1.5 - 0.14 * float(i);  // 앞으로만 퍼지는 부채꼴
		float edge = smoothstep(wide, wide - 0.5, abs(a + 0.1));
		float wave = sin(a * 7.0 + float(i) * 2.0) * 1.1 + sin(a * 13.0 - age * 9.0) * 0.5;
		float off = r - far - wave;
		float fade = (1.0 - t * t);
		push += edge * fade * exp(-off * off / 34.0) * 5.4;
		float piece = hash(floor((a + 3.2) * (7.0 + float(i) * 2.0)) + float(i) * 13.0);  // 고리는 군데군데 끊긴다
		if (piece < t * 0.55 - 0.08) { continue; }
		float thick = mix(1.3, 0.55, t) * smoothstep(0.0, 0.6, edge);  // 가운데가 굵고 끝으로 가늘다
		if (abs(off) < thick) { light = max(light, step(0.18, edge) * (0.45 + 0.55 * fade) * (edge > 0.6 ? 1.0 : 0.6)); }
		else if (off < 0.0 && off > -3.2) { shade = max(shade, edge * fade); }
	}
	vec2 shift = out_dir * push;
	shift.x *= face;
	COLOR = vec4(texture(screen, SCREEN_UV - floor(shift + 0.5) / vec2(640.0, 360.0)).rgb, 1.0);
	COLOR.rgb = mix(COLOR.rgb, COLOR.rgb * 0.35 + vec3(0.56, 0.52, 0.48), light);
	COLOR.rgb *= 1.0 - shade * 0.4;
	if (push < 0.02 && light < 0.01 && shade < 0.01) { COLOR.a = 0.0; }
}
