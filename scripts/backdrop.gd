class_name Backdrop
extends Node2D
## 배경 세 곳: 폐허 도시, 지하철, 격리 병원. 먼 그림일수록 천천히 움직인다. 왼쪽 벽과 바닥은 near 그림에 있다.

const LAMPS := [140, 390, 640, 890, 1140, 1390, 1640, 1890]  ## tools/gen_scenes.py 와 같은 자리
const SCENES := [
	[preload("res://art/city_far.png"), preload("res://art/city_mid.png"), preload("res://art/city_near.png")],
	[preload("res://art/subway_far.png"), preload("res://art/subway_mid.png"), preload("res://art/subway_near.png")],
	[preload("res://art/hospital_far.png"), null, preload("res://art/hospital_near.png")],
]
const FOLLOW := [0.75, 0.45]  ## 먼 그림과 중간 그림이 화면을 따라가는 정도

var stage := 0
var rain := Rain.new()
var layers: Array[Sprite2D] = []


func _ready() -> void:
	z_index = -10
	for i in 3:
		var s := Sprite2D.new()
		s.centered = false
		s.position.x = -100.0 if i == 2 else -70.0
		add_child(s)
		layers.append(s)


func set_stage(n: int) -> void:
	stage = n
	rain.visible = n == 0
	for i in 3:
		layers[i].texture = SCENES[n][i]
	queue_redraw()


func _process(_dt: float) -> void:
	var cam := get_viewport().get_camera_2d()
	if cam:
		for i in 2:
			layers[i].position.x = roundf((cam.position.x - 320.0) * FOLLOW[i]) - 70.0


func _draw() -> void:
	var skies := [
		[Color("0a0b14"), Color("0f111d"), Color("161827"), Color("211f30"), Color("2f2433")],
		[Color("0b0d10"), Color("0e1114"), Color("111519"), Color("14191c"), Color("171c1f")],
		[Color("0f1417"), Color("121a1d"), Color("152023"), Color("182427"), Color("1b282b")],
	]
	for i in 5:
		draw_rect(Rect2(-100, -40 + i * 68, Data.WORLD_W + 200, 70), skies[stage][i])


## 화면 전체에 내리는 비 (도시에서만)
class Rain extends Node2D:
	var drops: Array[Vector3] = []

	func _ready() -> void:
		for i in 70:
			drops.append(Vector3(randf() * 700.0, randf() * 360.0, randf_range(0.6, 1.0)))

	func _process(dt: float) -> void:
		for i in drops.size():
			var d := drops[i]
			d.y += 520.0 * d.z * dt
			d.x -= 90.0 * d.z * dt
			if d.y > 312.0:
				d = Vector3(randf() * 700.0, -20.0, d.z)
			drops[i] = d
		var cam := get_viewport().get_camera_2d()
		if cam:
			position = cam.position - Vector2(320, 180)
		queue_redraw()

	func _draw() -> void:
		for d in drops:
			draw_line(Vector2(d.x, d.y), Vector2(d.x - 2, d.y + 11.0 * d.z), Color(0.65, 0.72, 0.9, 0.2 * d.z), 1.0)
