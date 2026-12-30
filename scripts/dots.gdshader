shader_type canvas_item;
// 도트를 어떤 배율로 늘려도 또렷하게 그린다. 도트 안쪽은 한 색으로 두고, 경계만 화면의 한 점 폭으로 섞는다.
// 이 재질을 쓰는 그림은 texture_filter 를 LINEAR 로 두어야 한다.

varying vec4 tone;

void vertex() {
	tone = COLOR;
}

void fragment() {
	vec2 at = UV / TEXTURE_PIXEL_SIZE;
	vec2 wide = clamp(fwidth(at), vec2(0.00001), vec2(1.0));
	vec2 seam = floor(at + 0.5);
	COLOR = texture(TEXTURE, (seam + clamp((at - seam) / wide, -0.5, 0.5)) * TEXTURE_PIXEL_SIZE) * tone;
}
