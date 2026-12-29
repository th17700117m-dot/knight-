class_name Backdrop
extends Node2D
## 배경 네 곳: 폐허 도시, 지하철, 격리 병원, 마지막 밤의 지하 실험실. 먼 그림일수록 천천히 움직인다.
## 왼쪽 벽과 바닥은 near 그림에 있다. 불, 연기, 깜빡이는 등, 번개, 물방울처럼 움직이는 것은 여기서 화면에 보이는 것만 그린다

const LAMPS := [140, 390, 640, 890, 1140, 1390, 1640, 1890]  ## tools/gen_scenes.py 와 같은 자리
## 하늘, 먼 곳, 중간, 가까운 곳
const SCENES := [
	[preload("res://art/city_sky.png"), preload("res://art/city_far.png"), preload("res://art/city_mid.png"), preload("res://art/city_near.png")],
	[null, preload("res://art/subway_far.png"), preload("res://art/subway_mid.png"), preload("res://art/subway_near.png")],
	[null, preload("res://art/hospital_far.png"), preload("res://art/hospital_mid.png"), preload("res://art/hospital_near.png")],
	[null, null, null, preload("res://art/lab_near.png")],
]
const FOLLOW := [[0.9, 0.75, 0.45, 0.0], [0.9, 0.5, 0.2, 0.0], [0.9, 0.6, 0.25, 0.0], [0.9, 0.6, 0.25, 0.0]]  ## 그림마다 화면을 따라가는 정도
const LAB := 3  ## 30일의 무대
const TOP := 100.0  ## 실내 그림이 y=0 위로 더 그려진 높이
## 켜졌다 꺼지는 등. 켜진 모습을 따로 그린 그림과 [가로 자리, 너비]
const LITS := [null, preload("res://art/subway_lit.png"), preload("res://art/hospital_lit.png"), preload("res://art/lab_lit.png")]
const LIT_AT := [[], [[480, 320], [1480, 320]], [[480, 320], [1480, 320]], [[280, 480], [1485, 310]]]
const DEAD := [[], [1140, 1390], [1390, 1890], LAMPS]  ## 꺼지거나 부서진 등
const BITS := preload("res://art/scene_bits.png")  ## 흔들리는 조각들 (tools/scene_kit.py 의 hanging)
const VEILS := [Rect2(0, 0, 72, 164), Rect2(76, 0, 72, 164)]
const DRIP := Rect2(156, 0, 16, 62)
const HAND := Rect2(176, 2, 18, 18)
const HOOK := Rect2(200, 50, 14, 76)
const CORD := Rect2(216, 50, 14, 76)
## 물방울 (x, 떨어지기 시작하는 y, 바닥 y)
const LEAKS := [[], [Vector3(180, 40, 232), Vector3(470, 86, 250), Vector3(905, 40, 262), Vector3(1118, 66, 246), Vector3(1186, 56, 268), Vector3(1208, 62, 284), Vector3(1262, 60, 256), Vector3(1586, 62, 240), Vector3(1930, 40, 270)],
	[Vector3(262, 38, 240), Vector3(700, 40, 262), Vector3(1052, 38, 236), Vector3(1420, 38, 272), Vector3(1760, 38, 250)],
	[Vector3(160, 42, 246), Vector3(505, 198, 226), Vector3(533, 194, 228), Vector3(880, 180, 232), Vector3(1010, 42, 258), Vector3(1312, 42, 240), Vector3(1700, 42, 270)]]
const BOARD := Rect2(452, 59, 102, 18)  ## 승강장 전광판
const SPARKS := [Vector2(1165, 58), Vector2(1292, 66)]
const SIGNAL := Vector2(1654, 98)
const PANES := [Rect2(446, 60, 106, 62), Rect2(584, 60, 106, 62), Rect2(1440, 58, 72, 66), Rect2(1610, 58, 72, 66)]  ## 깨진 창
const PULSES := [Rect2(1297, 135, 26, 17), Rect2(1537, 131, 26, 17)]  ## 심전도 화면
const BEACON := Vector2(1864, 54)
const TANKS := [742, 812, 952]
const TABLE := 520.0  ## 수술대
const FIRE := Vector2(742, 188)  ## 불타는 차 (tools/scene_city.py 의 FIRE_X)
const SIGNS := [Rect2(159, 130, 166, 19), Rect2(783, 130, 143, 19), Rect2(932, 130, 121, 19), Rect2(1341, 130, 136, 19), Rect2(1761, 130, 160, 19)]  ## 불이 들어온 간판
const WIRES := [Vector2(455, 47), Vector2(968, 46), Vector2(1480, 48)]  ## 끊어져 늘어진 전선

var stage := 0
var rain := Rain.new()
var live := Node2D.new()
var glow := Node2D.new()
var lit := Node2D.new()  ## 켜진 등
var back := Node2D.new()  ## 창과 문 너머에서 움직이는 것
var left := 0.0  ## 지금 화면의 왼쪽 끝과 오른쪽 끝
var right := 640.0
var flame := ColorRect.new()
var layers: Array[Sprite2D] = []
var time := 0.0
var puffs: Array[Vector4] = []  ## 연기 (x, y, 나이, 크기)
var bolt := 0.0  ## 번개가 남은 시간
var next_bolt := 9.0


func _ready() -> void:
	z_index = -10
	for i in 4:
		var s := Sprite2D.new()
		s.centered = false
		s.position.x = -100.0 if i == 3 else -70.0
		Art.sharpen(s)
		add_child(s)
		layers.append(s)
		# 도시 그림은 y=0까지만 그려져 있어, 높은 화면에서는 맨 윗줄을 위로 늘여 잇는다
		var cap := Sprite2D.new()
		cap.centered = false
		cap.region_enabled = true
		cap.position.y = -TOP
		cap.scale.y = TOP
		s.add_child(cap)
		if i == 1:
			back.draw.connect(_paint_back)
			add_child(back)
	Art.sharpen(lit)
	lit.draw.connect(_paint_lit)
	add_child(lit)
	live.draw.connect(_paint)
	add_child(live)
	var burn := ShaderMaterial.new()
	burn.shader = preload("res://scripts/flame.gdshader")
	flame.material = burn
	flame.size = Vector2(76, 58)
	flame.position = FIRE - Vector2(38, 48)
	flame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(flame)
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	glow.material = add
	glow.draw.connect(_paint_glow)
	add_child(glow)


func set_stage(n: int) -> void:
	stage = n
	rain.visible = n == 0
	flame.visible = n == 0
	for i in 4:
		layers[i].texture = SCENES[n][i]
		layers[i].modulate = Color.WHITE
		layers[i].position.y = 0.0 if n == 0 else -TOP
		var cap: Sprite2D = layers[i].get_child(0)
		cap.visible = n == 0 and i < 3
		cap.texture = SCENES[n][i]
		if cap.visible:
			cap.region_rect = Rect2(0, 0, cap.texture.get_width(), 1)
	puffs.clear()
	queue_redraw()


func _process(dt: float) -> void:
	time += dt
	var cam := get_viewport().get_camera_2d()
	if cam:
		for i in 3:
			layers[i].position.x = (cam.position.x - 320.0) * FOLLOW[stage][i] - 70.0
		var half := get_viewport_rect().size.x / cam.zoom.x / 2.0
		left = cam.position.x - half
		right = cam.position.x + half
	if stage == 0 or stage == 2:
		next_bolt -= dt
		if next_bolt <= 0.0:
			next_bolt = randf_range(11.0, 26.0)
			bolt = 0.45
		bolt = maxf(0.0, bolt - dt)
		var flash := 1.0 + 1.5 * bolt / 0.45 * (0.4 if fmod(bolt, 0.18) > 0.1 else 1.0) if bolt > 0.0 else 1.0
		for i in 3:
			layers[i].modulate = Color(flash, flash, flash * 1.06)
	if stage == 0:
		if puffs.size() < 26 and randf() < dt * 9.0:
			puffs.append(Vector4(FIRE.x + randf_range(-20, 26), FIRE.y - 20.0, 0.0, randf_range(4.0, 8.0)))
		for i in puffs.size():
			puffs[i].x += (9.0 + puffs[i].z * 5.0) * dt
			puffs[i].y -= 26.0 * dt
			puffs[i].z += dt
		puffs = puffs.filter(func(p): return p.z < 5.0)
	else:
		back.queue_redraw()
		lit.queue_redraw()
	live.queue_redraw()
	glow.queue_redraw()


func _seen(x: float, w := 0.0) -> bool:
	return x + w > left and x < right


## 이 자리의 천장 등이 지금 켜져 있는가. fx.gd 가 불빛을 얹을 때 묻는다
func lamp_on(x: int) -> bool:
	if DEAD[stage].has(x):
		return false
	if x == 640:
		return not (fmod(time, 5.0) < 0.5 and fmod(time, 0.12) < 0.06)
	if x == 1640 and stage != 0:  # 거의 나간 등
		var t := fmod(time, 6.3)
		return t > 1.7 and (t > 2.5 or int(t * 19.0) % 3 == 0) and not (t > 4.4 and t < 4.7 and int(t * 23.0) % 2 == 0)
	return true


## 수술등. 연출이 흐르는 동안에는 꺼져 있고, 싸움이 열릴 때 화면이 번쩍이는 것과 함께 켜진다
func surgical_on() -> bool:
	var g := get_parent() as Game
	if g:
		if g.phase == "final" or g.dark_t > 0.0:
			return false
		if g.hud.lamp_t > 0.0:
			return g.hud.lamp_t > 0.4 or g.hud.lamp_t < 0.3
	var t := fmod(time, 8.7)
	return not (t < 0.5 and int(t * 21.0) % 3 == 0)


## 이 간판이 지금 꺼져 있는가. 대부분 켜져 있다가 가끔 몇 번 깜빡인다
func _sign_off(i: int) -> bool:
	var t := fmod(time + i * 3.7, 7.0 + i * 1.9)
	return t < 1.1 and int(t * 17.0 + i) % 3 != 0


func _paint_lit() -> void:
	if stage == 0:
		return
	var on := [surgical_on(), _tube_on()] if stage == LAB else [lamp_on(640), lamp_on(1640)]
	var u := 0.0
	for i in 2:
		var x: float = LIT_AT[stage][i][0]
		var w: float = LIT_AT[stage][i][1]
		if on[i] and _seen(x, w):
			lit.draw_texture_rect_region(LITS[stage], Rect2(x, -TOP, w, 460), Rect2(u, 0, w, 460))
		u += w


func _tube_on() -> bool:
	var t := fmod(time + 2.0, 7.1)
	return t > 3.0 and int(t * 17.0) % 7 != 0


## 창밖의 비, 굴을 지나가는 그림자
func _paint_back() -> void:
	if stage == 1:
		var t := fmod(time, 13.0) / 3.4  # 가끔 하나씩, 때로 둘이 지나간다
		if t < 1.0:
			for k in 1 + int(time / 13.0) % 2:
				var x := layers[1].position.x + 1330.0 - t * 640.0 + k * 34.0
				var step: int = int(time * 6.0 + k) % 2
				back.draw_texture_rect_region(BITS, Rect2(roundf(x), 140 - step, 26, 44), Rect2(200 + step * 28, 0, 26, 44))
	elif stage == 2:
		for i in PANES.size():
			var p: Rect2 = PANES[i]
			if not _seen(p.position.x, p.size.x):
				continue
			for k in 13:
				var fall := fmod(time * (2.6 + k % 3 * 0.5) + k * 0.377 + i * 0.2, 1.0)
				var at := (p.position + Vector2(fmod(k * 37.7 + i * 13.0, p.size.x) + 8.0 - fall * 11.0, fall * (p.size.y + 12.0) - 10.0)).round()
				back.draw_line(at, at + Vector2(-2, 9), Color(0.6, 0.72, 0.9, 0.42), 1.0)


## 매달린 조각을 가로로 얇게 잘라 아래로 갈수록 크게 흔든다
func _hang(cut: Rect2, at: Vector2, swing: float, speed: float, start: float, fold := 0.0) -> void:
	if not _seen(at.x - 12.0, cut.size.x + 24.0):
		return
	var y := 0.0
	while y < cut.size.y:
		var h := minf(4.0, cut.size.y - y)
		var k := y / cut.size.y
		var x := sin(time * speed + start - k * 0.7) * swing * k + sin(time * speed * 1.7 + y * 0.06) * fold * k
		live.draw_texture_rect_region(BITS, Rect2(roundf(at.x + x), at.y + y, cut.size.x, h), Rect2(cut.position.x, cut.position.y + y, cut.size.x, h))
		y += h


## 천장에서 떨어지는 물방울과 바닥에 번지는 물결
func _leaks() -> void:
	for i in LEAKS[stage].size():
		var d: Vector3 = LEAKS[stage][i]
		if not _seen(d.x - 9.0, 18.0):
			continue
		var t := fmod(time + i * 1.37, 1.9 + (i * 7 % 5) * 0.46)
		var fall := sqrt((d.z - d.y) / 260.0)
		var blood := stage == LAB and d.y > 100.0 and d.x < 600.0
		var c := Color("8a1c22") if blood else Color(0.7, 0.86, 0.9)
		if t < 0.5:  # 맺힌다
			live.draw_rect(Rect2(d.x, d.y, 1, 1 + int(t * 5.0)), Color(c, 0.8))
		elif t < 0.5 + fall:
			var y := d.y + (t - 0.5) * (t - 0.5) * 260.0
			live.draw_rect(Rect2(d.x, roundf(y), 1, 3), Color(c, 0.85))
		elif t < 1.0 + fall:
			var q := (t - 0.5 - fall) / 0.5
			var w := roundf(2.0 + q * 9.0)
			c.a = 0.6 * (1.0 - q)
			live.draw_rect(Rect2(d.x - w, d.z, 3, 1), c)
			live.draw_rect(Rect2(d.x + w - 2, d.z, 3, 1), c)
			live.draw_rect(Rect2(d.x - w * 0.5, d.z - roundf(w * 0.25), w, 1), c)
			live.draw_rect(Rect2(d.x - w * 0.5, d.z + roundf(w * 0.25), w, 1), c)
			if q < 0.3:
				live.draw_rect(Rect2(d.x - 2, d.z - 3, 1, 1), c)
				live.draw_rect(Rect2(d.x + 2, d.z - 4, 1, 1), c)


## 등 아래로 떠다니는 먼지
func _dust() -> void:
	var w := right - left + 20.0
	for i in 22:
		var x := left - 10.0 + fposmod(i * 71.3 + time * (2.0 + i % 4) + sin(time * 0.4 + i) * 5.0 - left, w)
		var y := 52.0 + fposmod(i * 47.9 + time * (1.5 + i % 3), 170.0)
		live.draw_rect(Rect2(roundf(x), roundf(y), 1, 1), Color(0.8, 0.88, 0.86, 0.13 + 0.1 * sin(time * 1.1 + i * 2.0)))


func _paint_subway() -> void:
	if _seen(BOARD.position.x, BOARD.size.x) and not (fmod(time, 4.6) < 0.7 and int(time * 15.0) % 3 != 0):
		var word: String = ["운행 중지", "점검 중"][int(time / 4.6) % 2]
		live.draw_string(Ui.TINY, BOARD.position + Vector2(int(time * 2.0) % 2 + 32, 13), word, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("ff8a2c"))
		live.draw_rect(Rect2(BOARD.position + Vector2(4, 5), Vector2(20, 8)), Color("6a2410"))
		live.draw_string(Ui.TINY, BOARD.position + Vector2(9, 13), "3-1", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("ffc060"))
	_hang(CORD, Vector2(1286, -8), 5.0, 1.1, 0.0)
	_hang(CORD, Vector2(702, -20), 3.0, 0.9, 2.0)
	for i in SPARKS.size():
		var t := _spark(i)
		if t < 0.0 or not _seen(SPARKS[i].x - 30.0, 60.0):
			continue
		for k in 9:
			var v := Vector2(sin(k * 5.1 + i) * 60.0, -34.0 + (k * 13) % 40)
			var at: Vector2 = (SPARKS[i] + v * t + Vector2(0, 170.0 * t * t)).round()
			live.draw_rect(Rect2(at, Vector2(1 + k % 2, 1)), Color(1.0, 0.86 - t * 0.6, 0.5 - t * 0.5, 1.0 - t / 0.75))


## 불꽃이 튄 뒤 지난 시간. 튀지 않을 때는 -1
func _spark(i: int) -> float:
	var t := fmod(time + i * 2.9, 5.3 + i * 1.7)
	return t if t < 0.7 else fmod(t, 0.7) if t > 1.1 and t < 1.4 else -1.0


func _paint_hospital() -> void:
	for i in 2:
		_hang(DRIP, Vector2([1524.0, 1694.0][i], 128), 2.5, 1.3, i * 2.0)
	_hang(DRIP, Vector2(1282, 128), 2.0, 1.1, 1.0)
	_hang(VEILS[0], Vector2(1080, 47), 4.0, 0.8, 0.0, 1.6)
	_hang(VEILS[1], Vector2(1156, 47), 5.0, 0.75, 0.6, 1.8)
	_hang(VEILS[0], Vector2(1322, 47), 4.0, 0.85, 1.9, 1.6)
	if _seen(PULSES[0].position.x, 270.0):
		for i in 2:
			_pulse(PULSES[i], i)
	if _seen(720.0, 30.0):  # 문틈의 손
		var t := fmod(time, 9.0)
		var out: float = smoothstep(1.0, 2.2, t) - smoothstep(6.4, 6.7, t)
		if out > 0.0:
			var grip := 1.0 if t > 3.0 and fmod(t, 1.3) < 0.16 else 0.0
			var w := roundf(17.0 * out)
			live.draw_texture_rect_region(BITS, Rect2(726, 146 + grip, w, 18), Rect2(HAND.end.x - w, HAND.position.y, w, 18))
		if t > 2.6 and t < 6.2 and fmod(t, 2.1) > 0.12:
			live.draw_rect(Rect2(730, 122, 1, 1), Color("d8503c"))
			live.draw_rect(Rect2(734, 122, 1, 1), Color("d8503c"))
	if _seen(1840.0, 50.0) and int(time * 7.0) % 11 != 0:
		live.draw_string(Ui.TINY, Vector2(1859, 73), "B%d" % (1 + int(time / 5.0) % 2), HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("e84a34"))


## 심전도. 하나는 아직 뛰고, 하나는 멎었다가 가끔 튄다
func _pulse(at: Rect2, i: int) -> void:
	var head := int(time * 17.0) % 26
	var last := 0.0
	for x in 26:
		var age := (head - x + 26) % 26
		if age > 21:
			continue
		var beat := int(time * 17.0) - age
		var k := beat % 19
		var up: float = {4: -1.0, 6: 2.0, 7: -8.0, 8: 5.0, 9: -1.0, 12: -2.0}.get(k, 0.0)
		if i == 1 and (beat / 19) % 5 != 0:
			up = 0.0
		var y := at.position.y + 10.0 + up
		live.draw_rect(Rect2(at.position.x + x, minf(y, at.position.y + 10.0 + last), 1, maxf(1.0, absf(up - last))), Color(0.36, 1.0, 0.56, 1.0 - age / 24.0))
		last = up


func _paint_lab() -> void:
	for i in TANKS.size():
		if not _seen(TANKS[i] - 20.0, 40.0):
			continue
		for k in 9:  # 거품
			var t := fmod(time * (0.16 + k % 3 * 0.05) + k * 0.29 + i * 0.13, 1.0)
			var at := Vector2(TANKS[i] - 13.0 + (k * 11 + i * 5) % 27 + sin(time * 2.0 + k) * 1.5, 172.0 - t * 88.0).round()
			live.draw_rect(Rect2(at, Vector2.ONE * (1 + k % 2)), Color(0.72, 1.0, 0.8, 0.75))
	_hang(HOOK, Vector2(1322, 6), 4.0, 0.9, 0.0)
	_hang(HOOK, Vector2(1376, -14), 5.0, 0.8, 1.4)
	_hang(CORD, Vector2(676, 0), 4.0, 1.0, 0.7)
	if _seen(1790.0, 60.0):  # 무전기 바늘과 불
		var n := 0.5 + 0.5 * sin(time * 3.0) * sin(time * 7.3)
		live.draw_rect(Rect2(1794 + roundf(n * 20.0), 146, 1, 9), Color("ff5a30"))
		if fmod(time, 1.6) < 0.8:
			live.draw_rect(Rect2(1841, 143, 2, 2), Color("ff4030"))


func _paint() -> void:
	if stage != 0:
		_dust()
		_leaks()
		[_paint_subway, _paint_hospital, _paint_lab][stage - 1].call()
		return
	for p in puffs:
		var a := 0.42 * minf(1.0, p.z * 2.0) * (1.0 - p.z / 5.0)
		live.draw_circle(Vector2(p.x, p.y).round(), roundf(p.w + p.z * 4.0), Color(0.07, 0.065, 0.085, a))
	for i in SIGNS.size():
		if _sign_off(i):
			live.draw_rect(SIGNS[i], Color(0.03, 0.03, 0.06, 0.62))
	for i in WIRES.size():
		var last: Vector2 = WIRES[i]
		for k in 9:  # 바람에 흔들리는 끊어진 줄
			var to: Vector2 = WIRES[i] + Vector2(sin(time * 1.3 + i + k * 0.22) * k * k * 0.16, k * 6.0)
			live.draw_line(last.round(), to.round(), Color("121218"), 1.0)
			last = to
	for i in 7:  # 불티
		var t := fmod(time * 0.55 + i * 0.37, 1.0)
		live.draw_rect(Rect2((FIRE + Vector2(sin(i * 5.0 + t * 5.0) * 17.0 + t * 14.0, -14.0 - t * 74.0)).round(), Vector2.ONE), Color(1.0, 0.7, 0.3, 1.0 - t))


func _paint_glow() -> void:
	if stage == 1:
		for i in SPARKS.size():
			if _spark(i) >= 0.0 and _spark(i) < 0.3:
				_halo(SPARKS[i], 96.0, Color(0.7, 0.85, 1.0, 0.5))
		if fmod(time, 1.4) < 0.8:
			_halo(SIGNAL, 48.0, Color(1.0, 0.16, 0.08, 0.36))
			glow.draw_rect(Rect2(SIGNAL - Vector2(3, 3), Vector2(6, 6)), Color(1.0, 0.3, 0.2, 0.9))
	elif stage == 2:
		if _seen(BEACON.x - 230.0, 460.0):  # 도는 비상등
			var turn := time * 3.4
			var wide := cos(turn)
			_halo(BEACON, 48.0, Color(1.0, 0.14, 0.08, 0.3 + 0.6 * absf(sin(turn))))
			for k in 2:
				var far := BEACON + Vector2(wide * (210.0 if k == 0 else -210.0), 66.0)
				var side := 16.0 + 30.0 * (1.0 - absf(wide))
				var a := 0.13 * (1.0 if (sin(turn) > 0.0) == (k == 0) else 0.45)
				for q in 4:  # 멀어질수록 계단지며 옅어진다
					var near := BEACON.lerp(far, q / 4.0)
					var next := BEACON.lerp(far, (q + 1) / 4.0)
					var up := Vector2(0, side / 4.0)
					glow.draw_colored_polygon(PackedVector2Array([near - up * q, next - up * (q + 1), next + up * (q + 1), near + up * (q + 0.02)]), Color(1.0, 0.12, 0.06, a * (1.3 - q * 0.36)))
				glow.draw_texture_rect_region(BITS, Rect2(far.x - 96.0, 214, 192, 80), Rect2(256, 0, 96, 96), Color(1.0, 0.1, 0.06, a * 2.6))
	elif stage == LAB:
		for i in TANKS.size():
			if _seen(TANKS[i] - 50.0, 100.0):
				_halo(Vector2(TANKS[i], 130), 96.0, Color(0.2, 0.8, 0.42, 0.16 + 0.06 * sin(time * 1.3 + i * 2.0)))
		if surgical_on() and _seen(TABLE - 90.0, 180.0):  # 수술등이 떨구는 빛기둥
			glow.draw_colored_polygon(PackedVector2Array([Vector2(TABLE - 66, 76), Vector2(TABLE + 66, 76), Vector2(TABLE + 96, 212), Vector2(TABLE - 96, 212)]), Color(0.8, 0.95, 0.9, 0.05))
			glow.draw_colored_polygon(PackedVector2Array([Vector2(TABLE - 58, 76), Vector2(TABLE - 8, 76), Vector2(TABLE + 40, 212), Vector2(TABLE - 60, 212)]), Color(0.8, 0.95, 0.9, 0.05))
	if stage != 0:
		return
	var k := 0.8 + 0.12 * sin(time * 11.0) + 0.08 * sin(time * 23.0)
	for i in 5:
		glow.draw_circle(FIRE + Vector2(0, 4), 30.0 + i * 21.0, Color(1.0, 0.42, 0.1, 0.045 * k))
	for i in 3:  # 젖은 길에 비친 불빛
		glow.draw_set_transform(Vector2(FIRE.x, 250), 0.0, Vector2(1.0, 0.36))
		glow.draw_circle(Vector2.ZERO, 34.0 + i * 24.0, Color(1.0, 0.4, 0.1, 0.05 * k))
	glow.draw_set_transform(Vector2.ZERO)


## 계단진 불빛
func _halo(at: Vector2, r: float, c: Color) -> void:
	glow.draw_texture_rect_region(BITS, Rect2((at - Vector2(r, r)).round(), Vector2(r, r) * 2.0), Rect2(256, 0, 96, 96), c)


func _draw() -> void:
	if stage != 0:  # 실내 그림 위아래로 남는 자리
		draw_rect(Rect2(-220, -300, Data.WORLD_W + 440, 210), Color("06080a"))
		draw_rect(Rect2(-220, 350, Data.WORLD_W + 440, 300), Color("0c0c12"))
		return
	var sky := [Color("0a0b14"), Color("0f111d"), Color("161827"), Color("211f30"), Color("2f2433")]
	for i in 5:
		draw_rect(Rect2(-100, -40 + i * 68, Data.WORLD_W + 200, 70), sky[i])


## 화면 전체에 내리는 비와 길에 튀는 물 (도시에서만)
class Rain extends Node2D:
	var drops: Array[Vector3] = []
	var rings: Array[Vector3] = []  ## 튄 자리 (x, y, 나이). 세계 좌표

	func _ready() -> void:
		for i in 70:
			drops.append(Vector3(randf() * 700.0, randf() * 360.0, randf_range(0.6, 1.0)))

	func _process(dt: float) -> void:
		if not visible:
			return
		var cam := get_viewport().get_camera_2d()
		if cam:
			position = cam.position - Vector2(320, 180)
		for i in drops.size():
			var d := drops[i]
			d.y += 520.0 * d.z * dt
			d.x -= 90.0 * d.z * dt
			if d.y > 312.0:
				rings.append(Vector3(position.x + randf() * 640.0, randf_range(236.0, 314.0), 0.0))
				d = Vector3(randf() * 700.0, -20.0, d.z)
			drops[i] = d
		for i in rings.size():
			rings[i].z += dt
		rings = rings.filter(func(q): return q.z < 0.3)
		queue_redraw()

	func _draw() -> void:
		for d in drops:
			draw_line(Vector2(d.x, d.y), Vector2(d.x - 2, d.y + 11.0 * d.z), Color(0.65, 0.72, 0.9, 0.2 * d.z), 1.0)
		for q in rings:
			var at := Vector2(q.x - position.x, q.y).round()
			var w := 1.0 + roundf(q.z * 16.0)
			var c := Color(0.7, 0.78, 0.95, 0.34 * (1.0 - q.z / 0.3))
			draw_rect(Rect2(at.x - w, at.y, 2, 1), c)
			draw_rect(Rect2(at.x + w - 1, at.y, 2, 1), c)
			if q.z < 0.1:
				draw_rect(Rect2(at.x, at.y - 3, 1, 2), c)
