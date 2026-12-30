shader_type canvas_item;
// 정전과 안개: 플레이어 둘레, 손전등 부채꼴, 총구 불빛만 보인다
uniform vec2 center = vec2(320.0, 180.0);
uniform vec2 dir = vec2(1.0, 0.0);
uniform float radius = 90.0;
uniform float cone = 0.0;
uniform float flash = 0.0;
uniform vec4 tint : source_color = vec4(0.0, 0.0, 0.01, 0.96);
uniform float amount = 1.0;
uniform float lamp_x[8];
uniform float lamp_on[8];

void fragment() {
	vec2 d = floor(UV * vec2(880.0, 520.0)) - center;
	float l = length(d);
	float see = 1.0 - smoothstep(radius * 0.6, radius, l);
	float along = dot(d / max(l, 0.001), dir);
	see = max(see, cone * smoothstep(0.90, 0.97, along) * (1.0 - smoothstep(200.0, 340.0, l)));
	see = max(see, flash * (1.0 - smoothstep(110.0, 260.0, l)));
	float lamps = 0.0;
	for (int i = 0; i < 8; i++) {
		lamps += lamp_on[i] * (1.0 - smoothstep(70.0, 185.0, abs(d.x + center.x - lamp_x[i])));
	}
	see = max(see, min(1.0, lamps));
	COLOR = vec4(tint.rgb, tint.a * amount * (1.0 - see));
}
