shader_type canvas_item;
// 정전과 안개: 플레이어 둘레, 손전등 부채꼴, 총구 불빛만 보인다
uniform vec2 center = vec2(320.0, 180.0);
uniform vec2 dir = vec2(1.0, 0.0);
uniform float radius = 90.0;
uniform float cone = 0.0;
uniform float flash = 0.0;
uniform vec4 tint : source_color = vec4(0.0, 0.0, 0.01, 0.96);
uniform float amount = 1.0;

void fragment() {
	vec2 d = floor(UV * vec2(640.0, 360.0)) - center;
	float l = length(d);
	float see = 1.0 - smoothstep(radius * 0.6, radius, l);
	float along = dot(d / max(l, 0.001), dir);
	see = max(see, cone * smoothstep(0.90, 0.97, along) * (1.0 - smoothstep(200.0, 340.0, l)));
	see = max(see, flash * (1.0 - smoothstep(110.0, 260.0, l)));
	COLOR = vec4(tint.rgb, tint.a * amount * (1.0 - see));
}
