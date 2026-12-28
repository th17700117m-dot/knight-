class_name Backdrop
extends Node2D
## 배경 세 곳: 폐허 도시, 지하철, 격리 병원. 먼 그림일수록 천천히 움직인다. 왼쪽 벽과 바닥은 near 그림에 있다.
## 불, 연기, 깜빡이는 간판, 번개, 흔들리는 줄처럼 움직이는 것은 여기서 그린다

const LAMPS := [140, 390, 640, 890, 1140, 1390, 1640, 1890]  ## tools/gen_scenes.py 와 같은 자리
## 하늘, 먼 곳, 중간, 가까운 곳
const SCENES := [
	[preload("res://art/city_sky.png"), preload("res://art/city_far.png"), preload("res://art/city_mid.png"), preload("res://art/city_near.png")],
	[null, preload("res://art/subway_far.png"), preload("res://art/subway_mid.png"), preload("res://art/subway_near.png")],
	[null, preload("res://art/hospital_far.png"), null, preload("res://art/hospital_near.png")],
]
const FRONTS := [preload("res://art/city_front.png"), null, null]
const FOLLOW := [0.9, 0.75, 0.45, 0.0]  ## 그림마다 화면을 따라가는 정도
const FIRE := Vector2(742, 188)  ## 불타는 차 (tools/scene_city.py 의 FIRE_X)
const SIGNS := [Rect2(166, 130, 165, 19), Rect2(598, 130, 131, 19), Rect2(1046, 130, 138, 19), Rect2(1472, 130, 159, 19)]  ## 불이 들어온 간판
const WIRES := [Vector2(455, 47), Vector2(968, 46), Vector2(1480, 48)]  ## 끊어져 늘어진 전선

var stage := 0
var rain := Rain.new()
var front := Sprite2D.new()  ## 화면 바로 앞을 스치는 흐릿한 물건
var live := Node2D.new()
var glow := Node2D.new()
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
		add_child(s)
		layers.append(s)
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
	front.centered = false
	front.position.y = 226.0
	front.modulate.a = 0.85


func set_stage(n: int) -> void:
	stage = n
	rain.visible = n == 0
	flame.visible = n == 0
	for i in 4:
		layers[i].texture = SCENES[n][i]
		layers[i].modulate = Color.WHITE
	front.texture = FRONTS[n]
	puffs.clear()
	queue_redraw()


func _process(dt: float) -> void:
	time += dt
	var cam := get_viewport().get_camera_2d()
	if cam:
		for i in 3:
			layers[i].position.x = roundf((cam.position.x - 320.0) * FOLLOW[i]) - 70.0
		front.position.x = roundf((cam.position.x - 320.0) * -0.35)
	if stage == 0:
		next_bolt -= dt
		if next_bolt <= 0.0:
			next_bolt = randf_range(11.0, 26.0)
			bolt = 0.45
		bolt = maxf(0.0, bolt - dt)
		var flash := 1.0 + 1.5 * bolt / 0.45 * (0.4 if fmod(bolt, 0.18) > 0.1 else 1.0) if bolt > 0.0 else 1.0
		for i in 3:
			layers[i].modulate = Color(flash, flash, flash * 1.06)
		if puffs.size() < 26 and randf() < dt * 9.0:
			puffs.append(Vector4(FIRE.x + randf_range(-20, 26), FIRE.y - 20.0, 0.0, randf_range(4.0, 8.0)))
		for i in puffs.size():
			puffs[i].x += (9.0 + puffs[i].z * 5.0) * dt
			puffs[i].y -= 26.0 * dt
			puffs[i].z += dt
		puffs = puffs.filter(func(p): return p.z < 5.0)
	live.queue_redraw()
	glow.queue_redraw()


## 이 간판이 지금 꺼져 있는가. 대부분 켜져 있다가 가끔 몇 번 깜빡인다
func _sign_off(i: int) -> bool:
	var t := fmod(time + i * 3.7, 7.0 + i * 1.9)
	return t < 1.1 and int(t * 17.0 + i) % 3 != 0


func _paint() -> void:
	if stage != 0:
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
	if stage != 0:
		return
	var k := 0.8 + 0.12 * sin(time * 11.0) + 0.08 * sin(time * 23.0)
	for i in 5:
		glow.draw_circle(FIRE + Vector2(0, 4), 30.0 + i * 21.0, Color(1.0, 0.42, 0.1, 0.045 * k))
	for i in 3:  # 젖은 길에 비친 불빛
		glow.draw_set_transform(Vector2(FIRE.x, 250), 0.0, Vector2(1.0, 0.36))
		glow.draw_circle(Vector2.ZERO, 34.0 + i * 24.0, Color(1.0, 0.4, 0.1, 0.05 * k))
	glow.draw_set_transform(Vector2.ZERO)


func _draw() -> void:
	var skies := [
		[Color("0a0b14"), Color("0f111d"), Color("161827"), Color("211f30"), Color("2f2433")],
		[Color("0b0d10"), Color("0e1114"), Color("111519"), Color("14191c"), Color("171c1f")],
		[Color("0f1417"), Color("121a1d"), Color("152023"), Color("182427"), Color("1b282b")],
	]
	for i in 5:
		draw_rect(Rect2(-100, -40 + i * 68, Data.WORLD_W + 200, 70), skies[stage][i])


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
