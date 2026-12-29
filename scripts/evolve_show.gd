class_name EvolveShow
extends Control
## 무기가 진화하는 장면: 하얗게 달아올라 모습이 녹아 바뀌고, 빛이 터지면 새 무기가 나온다. 누르면 넘어간다.

const HEAT := 0.9  ## 하얗게 달아오르는 시간
const MELT := 1.0  ## 빛덩이가 돌며 뭉치는 시간
const BURST := HEAT + MELT
const END := BURST + 1.9

var from := 0
var to := 0
var title := ""
var t := 0.0
var sparks: Array[Dictionary] = []
var popped := false
var mask := {}  ## 그림 번호 -> 그 그림에서 칠해진 점들


func _ready() -> void:
	size = Vector2(640, 360)
	mouse_filter = Control.MOUSE_FILTER_STOP
	Art.sharpen(self)
	var sheet := Art.info("icons")
	var im: Image = sheet.tex.get_image()
	im.convert(Image.FORMAT_RGBA8)
	for id in [from, to]:
		var pts := PackedVector2Array()
		var q: PackedInt32Array = sheet.cells.slice(id * 6, id * 6 + 6)
		for y in range(0, q[3], Cells.K):
			for x in range(0, q[2], Cells.K):
				if im.get_pixel(q[0] + x, q[1] + y).a > 0.5:
					pts.append(Vector2(q[4] + x, q[5] + y) / Cells.K - Art.ICON / 2.0)
		mask[id] = pts
	Sfx.play("evolve", 1.0, 0.0)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed:
		if t < BURST:
			t = BURST
		else:
			queue_free()


func _process(dt: float) -> void:
	t += dt
	if t >= END:
		queue_free()
		return
	if t < BURST and randf() < dt * 60.0:  # 둘레의 빛이 무기로 모여든다
		var a := randf() * TAU
		sparks.append({"p": Vector2.from_angle(a) * randf_range(110, 170), "v": -Vector2.from_angle(a) * randf_range(90, 180), "life": 0.8, "in": true})
	if t >= BURST and not popped:
		popped = true
		sparks.clear()
		for i in 90:
			sparks.append({"p": Vector2.ZERO, "v": Vector2.from_angle(randf() * TAU) * randf_range(40, 330), "life": randf_range(0.5, 1.5), "in": false})
	for s in sparks:
		s.p += s.v * dt
		s.life -= dt
		if not s.in:
			s.v *= 1.0 - 1.8 * dt
	sparks = sparks.filter(func(s): return s.life > 0.0 and (not s.in or s.p.length() > 14.0))
	queue_redraw()


func _draw() -> void:
	var mid := Vector2(320, 160)
	draw_rect(Ui.FULL, Color(0.02, 0.015, 0.05, minf(0.92, t * 4.0) * clampf((END - t) * 4.0, 0.0, 1.0)))
	var fade := clampf((END - t) * 4.0, 0.0, 1.0)
	var glow := clampf(t / BURST, 0.0, 1.0) if t < BURST else maxf(0.0, 1.0 - (t - BURST) * 0.9)
	# 뒤에서 도는 빛줄기
	for i in 12:
		var a := i * TAU / 12.0 + t * 0.5
		var far := 60.0 + 190.0 * glow
		draw_colored_polygon(PackedVector2Array([mid, mid + Vector2.from_angle(a - 0.07) * far, mid + Vector2.from_angle(a + 0.07) * far]), Color(1.0, 0.86, 0.5, 0.16 * glow * fade))
	for i in 6:
		draw_circle(mid, 26.0 + i * 15.0 * glow, Color(1.0, 0.9, 0.65, 0.07 * glow * fade))
	var zoom := 3.0
	if t < HEAT:
		var shiver := Vector2(randf_range(-1, 1), randf_range(-1, 1)) * t * 2.0
		_icon(from, mid + shiver, zoom, Color.WHITE)
		_shape(mask[from], mid + shiver, zoom, Color(1, 1, 1, smoothstep(0.1, HEAT, t)))
	elif t < BURST:
		# 옛 모습의 점들이 흘러 새 모습의 자리로 옮겨 간다
		var k := smoothstep(0.0, 1.0, (t - HEAT) / MELT)
		var a: PackedVector2Array = mask[from]
		var b: PackedVector2Array = mask[to]
		var swirl := sin(k * PI)
		for i in range(0, maxi(a.size(), b.size())):
			var p := a[i * a.size() / maxi(a.size(), b.size())].lerp(b[i * b.size() / maxi(a.size(), b.size())], k)
			p = p.rotated(swirl * 0.5) * (1.0 - swirl * 0.35)
			draw_rect(Rect2((mid + p * zoom).round(), Vector2(zoom, zoom)), Color(1.0, 1.0, lerpf(1.0, 0.86, swirl)))
	else:
		var u := t - BURST
		var pop := 1.0 + 0.5 * exp(-u * 7.0)
		_icon(to, mid, zoom * pop, Color(1, 1, 1, fade))
		if u < 0.5:
			_shape(mask[to], mid, zoom * pop, Color(1, 1, 1, 1.0 - u * 2.0))
		draw_arc(mid, 30.0 + u * 420.0, 0, TAU, 64, Color(1.0, 0.92, 0.7, maxf(0.0, 0.8 - u * 1.3)), 6.0, true)
		if u < 0.22:
			draw_rect(Ui.FULL, Color(1.0, 0.98, 0.9, 0.85 * (1.0 - u / 0.22)))
		Ui.outlined(self, Vector2(320, 268 - 8.0 * exp(-u * 6.0)), title, Color(Ui.GOLD, fade * clampf(u * 5.0, 0.0, 1.0)), Ui.FONT, 20)
	for s in sparks:
		var c := Color(1.0, 0.95, 0.7, minf(1.0, s.life * 2.0) * fade)
		var p: Vector2 = (mid + s.p).round()
		draw_rect(Rect2(p - Vector2(2, 0), Vector2(5, 1)), c)
		draw_rect(Rect2(p - Vector2(0, 2), Vector2(1, 5)), c)


func _icon(i: int, at: Vector2, zoom: float, col: Color) -> void:
	draw_set_transform(at - Art.ICON / 2.0 * zoom, 0.0, Vector2(zoom, zoom))
	Art.stamp(self, "icons", 0, i, col)
	draw_set_transform(Vector2.ZERO)


func _shape(pts: PackedVector2Array, at: Vector2, zoom: float, col: Color) -> void:
	for p in pts:
		draw_rect(Rect2((at + p * zoom).round(), Vector2(ceilf(zoom), ceilf(zoom))), col)
