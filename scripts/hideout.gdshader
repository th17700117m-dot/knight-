shader_type canvas_item;
// 은신처에 등불 빛을 입힌다. 빛은 도트마다 계단으로 끊고 바둑판 무늬로 잇는다.
// 경계는 dots.gdshader 와 같은 방식으로 또렷하게 그린다 (texture_filter 는 LINEAR).

uniform vec2 lamp = vec2(440.0, 290.0);  // 그림 안의 자리
uniform float power = 1.0;
uniform float gore = 0.0;  // 위험한 계약이 뜬 날 구석에 도는 핏빛
uniform vec2 gore_at = vec2(120.0, 440.0);
uniform float dim = 1.0;

void fragment() {
	vec2 at = UV / TEXTURE_PIXEL_SIZE;
	vec2 wide = clamp(fwidth(at), vec2(0.00001), vec2(1.0));
	vec2 seam = floor(at + 0.5);
	vec3 col = texture(TEXTURE, (seam + clamp((at - seam) / wide, -0.5, 0.5)) * TEXTURE_PIXEL_SIZE).rgb;
	vec2 dot_at = floor(at);
	float odd = mod(dot_at.x + dot_at.y, 2.0) * 0.5;
	float light = clamp(1.0 - length((dot_at - lamp) * vec2(1.0, 1.15)) / 330.0, 0.0, 1.0) * power;
	light = floor(light * 12.0 + odd) / 12.0;
	col *= mix(vec3(0.30, 0.37, 0.50), vec3(1.42, 1.06, 0.70), light);
	float red = clamp(1.0 - length((dot_at - gore_at) * vec2(0.8, 1.0)) / 210.0, 0.0, 1.0) * gore;
	red = floor(red * 9.0 + odd) / 9.0;
	float gray = dot(col, vec3(0.35, 0.45, 0.2));
	col = mix(col, vec3(0.42, 0.02, 0.04) * (0.45 + gray * 1.9), min(0.92, red * 1.25));
	COLOR = vec4(col * dim, 1.0);
}
