shader_type canvas_item;
// 상점 물건 그림. dots.gdshader 에 스치는 빛과 실루엣을 더했다.

uniform float sweep = -99.0;  // 빛줄기가 지나는 자리
uniform float shadow = 0.0;  // 1이면 어두운 실루엣

varying vec4 tone;
varying vec2 local;

void vertex() {
	tone = COLOR;
	local = VERTEX;
}

void fragment() {
	vec2 at = UV / TEXTURE_PIXEL_SIZE;
	vec2 wide = clamp(fwidth(at), vec2(0.00001), vec2(1.0));
	vec2 seam = floor(at + 0.5);
	vec4 col = texture(TEXTURE, (seam + clamp((at - seam) / wide, -0.5, 0.5)) * TEXTURE_PIXEL_SIZE) * tone;
	col.rgb = mix(col.rgb, vec3(0.03, 0.035, 0.045), shadow);
	vec2 p = floor(local * 2.0) / 2.0;
	float far = abs(p.x + p.y * 0.5 - sweep);
	col.rgb += (far < 3.0 ? 0.5 : far < 6.0 ? 0.2 : 0.0) * mix(vec3(1.0, 0.93, 0.8), vec3(0.35, 0.4, 0.48), shadow);
	COLOR = col;
}
