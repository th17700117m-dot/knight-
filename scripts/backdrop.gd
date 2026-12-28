class_name Backdrop
extends Node2D
## 배경 세 곳: 폐허 도시, 지하철, 격리 병원. 왼쪽 끝의 벽도 여기서 그린다.

const LAMPS := [140, 390, 640, 890]
const CITY := [
	{"par": 0.75, "col": Color("191c2c"), "win": Color("2a2d42"), "min": 70, "max": 130, "seed": 3},
	{"par": 0.45, "col": Color("11131f"), "win": Color("5c4e38"), "min": 45, "max": 95, "seed": 8},
]

var stage := 0
var rain := Rain.new()
var far := Node2D.new()
var mid := Node2D.new()
var street := Node2D.new()


func _ready() -> void:
	z_index = -10
	far.draw.connect(_far)
	mid.draw.connect(_mid)
	street.draw.connect(_street)
	for n in [far, mid, street]:
		add_child(n)
	far.position.y = Data.GROUND - 296.0  # 멀리 있는 그림은 바닥 296 기준으로 그려져 있다
	mid.position.y = far.position.y


func set_stage(n: int) -> void:
	stage = n
	rain.visible = n == 0
	queue_redraw()
	for c in [far, mid, street]:
		c.queue_redraw()


func _process(_dt: float) -> void:
	var cam := get_viewport().get_camera_2d()
	if cam:
		far.position.x = roundf((cam.position.x - 320.0) * 0.75)
		mid.position.x = roundf((cam.position.x - 320.0) * 0.45)


func _rng(s: int) -> RandomNumberGenerator:
	var r := RandomNumberGenerator.new()
	r.seed = s
	return r


func _draw() -> void:
	var skies := [
		[Color("0a0b14"), Color("0f111d"), Color("161827"), Color("211f30"), Color("2f2433")],
		[Color("0b0d10"), Color("0e1114"), Color("111519"), Color("14191c"), Color("171c1f")],
		[Color("0f1417"), Color("121a1d"), Color("152023"), Color("182427"), Color("1b282b")],
	]
	for i in 5:
		draw_rect(Rect2(-100, -40 + i * 68, Data.WORLD_W + 200, 70), skies[stage][i])


func _far() -> void:
	match stage:
		0:
			var r := _rng(5)
			far.draw_rect(Rect2(470, 88, 26, 26), Color("a8a294"))
			far.draw_rect(Rect2(466, 92, 34, 18), Color("a8a294"))
			far.draw_rect(Rect2(476, 96, 6, 5), Color("8a8478"))
			for i in 9:
				far.draw_rect(Rect2(r.randi_range(0, 800), r.randi_range(80, 140), r.randi_range(60, 160), 5), Color(0.1, 0.11, 0.17, 0.8))
			_city(far, CITY[0])
		1:  # 터널 안쪽 아치
			for i in 9:
				var x := i * 120 - 40
				far.draw_rect(Rect2(x, 40, 96, 256), Color("090b0d"))
				far.draw_rect(Rect2(x, 40, 96, 4), Color("20272a"))
				far.draw_rect(Rect2(x + 96, 20, 24, 276), Color("161c1f"))
		2:  # 복도 유리창과 커튼
			for i in 8:
				var x := i * 130 - 20
				far.draw_rect(Rect2(x, 90, 92, 90), Color("0c1214"))
				far.draw_rect(Rect2(x + 4, 94, 40, 82), Color("223034"))
				far.draw_rect(Rect2(x + 48, 94, 40, 82), Color("1d2a2e"))
				if i % 3 == 1:
					far.draw_rect(Rect2(x + 14, 112, 10, 13), Color("3a1a1e"))
					far.draw_rect(Rect2(x + 16, 125, 3, 30), Color("3a1a1e"))


func _city(n: Node2D, l: Dictionary) -> void:
	var r := _rng(l.seed)
	var x := -40
	while x < 1100:
		var w := r.randi_range(34, 78)
		var h := r.randi_range(l.min, l.max)
		var y := 296 - h
		n.draw_rect(Rect2(x, y, w, h + 10), l.col)
		if r.randf() < 0.5:  # 무너진 옥상
			n.draw_rect(Rect2(x + w * 0.3, y - 8, w * 0.3, 8), l.col)
			n.draw_rect(Rect2(x + w * 0.4, y - 16, 2, 16), l.col)
		for wy in range(y + 8, 296 - 14, 12):
			for wx in range(x + 6, x + w - 8, 10):
				if r.randf() < 0.16:
					n.draw_rect(Rect2(wx, wy, 4, 5), l.win)
		x += w + r.randi_range(0, 8)


func _mid() -> void:
	match stage:
		0:
			_city(mid, CITY[1])
		1:  # 멈춘 열차
			mid.draw_rect(Rect2(60, 196, 620, 100), Color("262d33"))
			mid.draw_rect(Rect2(60, 196, 620, 6), Color("353e45"))
			mid.draw_rect(Rect2(60, 262, 620, 8), Color("5a2a28"))
			for i in 9:
				var x := 74 + i * 68
				if i % 3 == 2:
					mid.draw_rect(Rect2(x, 208, 40, 88), Color("12171a"))
				else:
					mid.draw_rect(Rect2(x, 212, 50, 34), Color("0d1114"))
					if i == 4:
						mid.draw_rect(Rect2(x + 8, 222, 12, 14), Color("4a1c20"))
		2:  # 침대와 링거대
			for i in 7:
				var x := 40 + i * 128
				mid.draw_rect(Rect2(x, 268, 58, 6), Color("4a5658"))
				mid.draw_rect(Rect2(x, 254, 3, 42), Color("38444a"))
				mid.draw_rect(Rect2(x + 55, 260, 3, 36), Color("38444a"))
				mid.draw_rect(Rect2(x + 4, 262, 50, 6), Color("7a8484") if i % 2 == 0 else Color("6a4444"))
				mid.draw_rect(Rect2(x + 72, 226, 2, 70), Color("38444a"))
				mid.draw_rect(Rect2(x + 68, 226, 8, 12), Color("51646a"))


func _street() -> void:
	var gy := Data.GROUND
	var r := _rng(21)
	var w := Data.WORLD_W + 200
	var top: Color = [Color("454554"), Color("565a50"), Color("6a7876")][stage]
	var body: Color = [Color("262633"), Color("24282a"), Color("2c3638")][stage]
	var low: Color = [Color("1b1b26"), Color("15181a"), Color("1e2628")][stage]
	match stage:
		0:
			for i in 18:  # 부서진 울타리
				var x := i * 56 + 50
				if r.randf() < 0.75:
					street.draw_rect(Rect2(x, gy - 26, 3, 26), Color("23242f"))
					street.draw_rect(Rect2(x, gy - 22, 56 if r.randf() < 0.7 else 24, 2), Color("23242f"))
			for c in [330, 760]:  # 버려진 차
				street.draw_rect(Rect2(c, gy - 16, 58, 12), Color("2f2b33"))
				street.draw_rect(Rect2(c + 12, gy - 26, 30, 10), Color("28252c"))
				street.draw_rect(Rect2(c + 15, gy - 24, 11, 7), Color("14151c"))
				for k in [8, 42]:
					street.draw_rect(Rect2(c + k, gy - 7, 9, 7), Color("101017"))
		1:
			for i in 5:  # 승강장 기둥
				var x := i * 210 + 100
				street.draw_rect(Rect2(x, 0, 18, gy), Color("2b3235"))
				street.draw_rect(Rect2(x, 0, 3, gy), Color("3a4347"))
				street.draw_rect(Rect2(x, gy - 60, 18, 8), Color("6a5a30"))
		2:
			street.draw_rect(Rect2(-100, gy - 40, w, 4), Color("3a4a4c"))
			for i in 5:  # 격리 비닐
				var x := i * 220 + 160
				street.draw_rect(Rect2(x, 70, 3, gy - 70), Color("2e3a3d"))
				street.draw_rect(Rect2(x + 3, 74, 34, gy - 84), Color(0.55, 0.7, 0.7, 0.07))
	for x: int in LAMPS:
		if stage == 0:
			street.draw_rect(Rect2(x - 1, gy - 78, 3, 78), Color("2a2b38"))
			street.draw_rect(Rect2(x - 7, gy - 80, 15, 3), Color("2a2b38"))
			street.draw_rect(Rect2(x - 5, gy - 77, 11, 2), Color("d8c090"))
		else:
			street.draw_rect(Rect2(x - 1, 0, 2, gy - 96), Color("20282a"))
			street.draw_rect(Rect2(x - 18, gy - 96, 36, 3), Color("a8c0b8"))
	street.draw_rect(Rect2(-100, gy, w, 120), body)
	street.draw_rect(Rect2(-100, gy, w, 2), top)
	street.draw_rect(Rect2(-100, gy + 16, w, 110), low)
	street.draw_rect(Rect2(-100, gy + Data.DEPTH + 8, w, 60), low.darkened(0.45))
	street.draw_rect(Rect2(-100, gy + Data.DEPTH + 8, w, 2), body)
	if stage == 0:
		for i in 26:
			street.draw_rect(Rect2(i * 48 - 60, gy + 44, 24, 2), Color("4a4638"))
	elif stage == 1:
		street.draw_rect(Rect2(-100, gy + 5, w, 3), Color("6a5a30"))
	else:
		for i in 26:
			street.draw_rect(Rect2(i * 44 - 60, gy + 2, 1, 76), Color("222c2e"))
	for i in 70:
		street.draw_rect(Rect2(r.randi_range(-60, 1060), gy + r.randi_range(4, 74), r.randi_range(1, 4), 1), Color(1, 1, 1, 0.07))
	_wall()


func _wall() -> void:
	var top := Data.GROUND - 70.0
	var tall := 70.0 + Data.DEPTH + 8.0
	var x := Data.WALL_X - 4.0
	var c := Color("34343f")
	street.draw_rect(Rect2(-100, top, x + 100, tall), c)
	for row in int(tall / 8.0) + 1:
		var y := top + row * 8
		street.draw_rect(Rect2(-100, y, x + 100, 1), c.darkened(0.3))
		for k in 3:
			street.draw_rect(Rect2(k * 14 + (7 if row % 2 == 1 else 0), y, 1, minf(8, top + tall - y)), c.darkened(0.3))
	street.draw_rect(Rect2(-100, top - 3, x + 103, 4), c.lightened(0.15))
	street.draw_rect(Rect2(x - 3, top, 3, tall), c.lightened(0.08))
	for i in 5:
		street.draw_rect(Rect2(x - 14 + i * 3, top + 60 + i * 5, 6, 3), Color("4a1a1e"))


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
