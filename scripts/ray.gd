class_name Ray
extends RefCounted
## 레이저와 입자포의 광선. 도트 칸마다 가장자리가 일렁이고, 심 안에서 밝은 마디가 앞으로 흐른다. 번지는 빛은 없다

const CYAN := [Color("123a8c"), Color("2f9cf0"), Color("8cecff"), Color("ffffff")]
const VIOLET := [Color("34126e"), Color("7a3cf0"), Color("c89cff"), Color("ffffff")]
const RED := [Color("5a0a14"), Color("e0301c"), Color("ff9a58"), Color("fff0d8")]
const STEP := 3.0  ## 한 칸의 길이
const REST := 0.1  ## 이만큼 새로 쏘지 않으면 꺼지기 시작한다
const FADE := 0.13


static func tones(b: Dictionary) -> Array:
	var hot := smoothstep(0.5, 1.0, float(b.heat))
	var out := []
	for i in 4:
		out.append((VIOLET if b.big else CYAN)[i].lerp(RED[i], hot))
	return out


## b: {a, b, thick, big, heat, on(켜진 시간), idle(마지막으로 쏜 뒤 지난 시간)}, view: 보이는 가로 범위
static func draw(c: CanvasItem, b: Dictionary, now: float, view: Vector2) -> void:
	var tone := tones(b)
	var hot := smoothstep(0.5, 1.0, float(b.heat))
	var gone := clampf((float(b.idle) - REST) / FADE, 0.0, 1.0)
	var open := smoothstep(0.0, 0.09, float(b.on)) * (1.0 - gone * 0.8)
	var long: float = b.a.distance_to(b.b)
	var dir: Vector2 = (b.b - b.a).normalized()
	var half: float = b.thick * 0.5 * open * (1.0 + 0.09 * sin(now * 34.0))
	c.draw_set_transform(b.a, dir.angle())
	if b.big:
		_coil(c, long, b.thick * 0.5 + 3.5, now, tone, open, false)
	var tick := int(now * 30.0)
	var x := 0.0
	var n := 0
	while x < long:
		var at: float = b.a.x + dir.x * x
		if at > view.x and at < view.y and not (gone > 0.0 and _noise(n / 5, tick / 2) < gone * 1.15):  # 꺼질 때는 토막토막 끊긴다
			var grow := minf(1.0, 0.45 + x / 26.0)  # 총구에서 벌어진다
			var up := half * grow + (_noise(n, tick) - 0.35) * (1.6 + 1.4 * hot)
			var down := half * grow + (_noise(n + 77, tick) - 0.35) * (1.6 + 1.4 * hot)
			var bead := pow(maxf(0.0, sin(x * 0.115 - now * 62.0)), 6.0)
			var core := maxf(0.5, half * (0.3 + 0.38 * bead))
			var wide := minf(STEP, long - x)
			_bar(c, x, wide, up + 1.0, down + 1.0, tone[0])
			_bar(c, x, wide, up, down, tone[1])
			_bar(c, x, wide, maxf(core, up * 0.62), maxf(core, down * 0.62), tone[2])
			_bar(c, x, wide, core, core, tone[3])
		x += STEP
		n += 1
	if b.big:
		_coil(c, long, b.thick * 0.5 + 3.5, now, tone, open, true)
	# 총구: 모여드는 고리와 렌즈 섬광
	if gone <= 0.0:
		var k := fmod(now * 7.0, 1.0)
		for i in 2:
			var q := fmod(k + i * 0.5, 1.0)
			var r := lerpf(half + 7.0, half + 1.0, q)
			for j in 14:
				var a := j * TAU / 14.0
				c.draw_rect(Rect2(3.0 + q * 3.0 + cos(a) * r * 0.32 - 0.5, sin(a) * r - 0.5, 1, 1), tone[2 if q > 0.4 else 1])
		var arm := roundf(half + 3.0 + 2.0 * _noise(3, tick))
		c.draw_rect(Rect2(1, -arm, 1, arm * 2.0 + 1.0), tone[2])
		c.draw_rect(Rect2(0, -roundf(half * 0.7), 3, roundf(half * 0.7) * 2.0 + 1.0), tone[3])
	c.draw_set_transform(Vector2.ZERO)


static func _bar(c: CanvasItem, x: float, wide: float, up: float, down: float, col: Color) -> void:
	var top := roundf(up)
	c.draw_rect(Rect2(x, -top, wide, top + maxf(1.0, roundf(down))), col)


## 광선을 감고 도는 입자 두 줄. front: 앞으로 나온 반쪽
static func _coil(c: CanvasItem, long: float, far: float, now: float, tone: Array, open: float, front: bool) -> void:
	for side in 2:
		var x := 6.0
		while x < long:
			var a := x * 0.075 - now * 24.0 + side * PI
			if (cos(a) > 0.0) == front:
				var s := 2.0 if front else 1.0
				c.draw_rect(Rect2(x, roundf(sin(a) * far * open), s, s), tone[3 if front and cos(a) > 0.6 else 2 if front else 1])
			x += 3.5


static func _noise(a: int, b: int) -> float:
	var h := (a * 374761393 + b * 668265263) & 0x7fffffff
	h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
	return float((h ^ (h >> 16)) & 1023) / 1023.0
