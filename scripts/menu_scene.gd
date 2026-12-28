class_name MenuScene
extends DotView
## 메뉴 뒤의 움직이는 그림: 비 오는 폐허의 밤, 옥상에 선 주인공의 뒷모습과 멀리 걷는 무리.
## 겹마다 조금씩 다르게 흔들려 깊이가 난다. 그림은 tools/gen_menu.py

const SKY := preload("res://art/menu_sky.png")
const CLOUD1 := preload("res://art/menu_cloud1.png")
const CLOUD2 := preload("res://art/menu_cloud2.png")
const FAR := preload("res://art/menu_far.png")
const MID := preload("res://art/menu_mid.png")
const STREET := preload("res://art/menu_street.png")
const WALKERS := preload("res://art/menu_walkers.png")
const ROOF := preload("res://art/menu_roof.png")
const HERO := preload("res://art/menu_hero.png")
const RIM := preload("res://art/menu_rim.png")
const VEIL := preload("res://art/menu_veil.png")
const CORNER := Vector2(-80, -40)  ## 배경 그림들의 왼쪽 위
const HERO_AT := Vector2(168, 92)  ## 주인공 그림의 왼쪽 위. 발은 (290, 318)
const HERO_SIZE := Vector2(210, 236)
const HERO_FRAMES := 10
## 깜빡이는 창과 간판 (gen_menu.py 가 찍어 준 자리)
const WINDOWS := [Rect2(218, 219, 6, 5), Rect2(302, 226, 6, 5), Rect2(381, 172, 5, 7), Rect2(405, 232, 5, 7), Rect2(588, 168, 5, 7), Rect2(163, 206, 6, 5)]
const SIGNS := [Rect2(-13, 198, 11, 20), Rect2(206, 223, 11, 20), Rect2(378, 196, 11, 20), Rect2(570, 194, 11, 20)]
const FIRES := [Vector3(369, 256, 1.0), Vector3(208, 262, 0.75), Vector3(484, 252, 0.7)]  ## 불난 곳 (x, y, 크기)
const LAMP := Vector2(434, 209)
const FLAME := [Color("ffe9a0"), Color("ffb040"), Color("f0701c"), Color("a8341a")]

var time := 0.0
var bolt := 0.0  ## 번개가 남은 시간
var next_bolt := 5.0
var path := PackedVector2Array()
var gait := 0.0  ## 자락이 날리는 박자
var crowd: Array[Dictionary] = []
var drops: Array[Vector3] = []  ## 비 (x, y, 가까움 0~1)
var rings: Array[Vector3] = []  ## 튄 자리 (x, y, 나이)
var puffs: Array[Dictionary] = []


func _init() -> void:
	super()
	var rng := RandomNumberGenerator.new()
	rng.seed = 30
	for i in 46:
		crowd.append({"x": rng.randf_range(-80, 720), "y": rng.randf_range(257, 288), "kind": rng.randi() % 6, "speed": rng.randf_range(2.0, 5.0),
			"dir": 1 if rng.randf() < 0.78 else -1, "step": rng.randf() * 8.0})
	crowd.sort_custom(func(a, b): return a.y < b.y)
	for i in 190:
		drops.append(Vector3(rng.randf_range(-60, 760), rng.randf_range(-40, 400), rng.randf()))
	drops.sort_custom(func(a, b): return a.z < b.z)


func _process(dt: float) -> void:
	time += dt
	gait += dt * (7.5 + 2.5 * sin(time * 0.7) + 1.5 * sin(time * 1.9))  # 바람이 세졌다 약해진다
	next_bolt -= dt
	if next_bolt <= 0.0:
		next_bolt = randf_range(7.0, 16.0)
		bolt = 0.55
		_fork()
	bolt = maxf(0.0, bolt - dt)
	for w in crowd:
		w.x += w.speed * w.dir * dt
		w.step += w.speed * 1.1 * dt
		if w.x > 725.0 or w.x < -85.0:
			w.x = -84.0 if w.dir > 0 else 724.0
	for i in drops.size():
		var d := drops[i]
		var v := lerpf(230.0, 560.0, d.z)
		d.y += v * dt
		d.x -= v * 0.2 * dt
		if d.y > 400.0:
			if d.z > 0.45:
				rings.append(Vector3(randf_range(-60, 700), randf_range(308.0, 398.0), 0.0))
			d = Vector3(randf_range(-60, 790), -52.0, d.z)
		drops[i] = d
	for i in rings.size():
		rings[i].z += dt
	rings = rings.filter(func(q): return q.z < 0.28)
	for i in FIRES.size():
		if randf() < dt * 5.0 and puffs.size() < 90:
			puffs.append({"at": Vector2(FIRES[i].x + randf_range(-5, 5), FIRES[i].y - 14.0 * FIRES[i].z), "t": 0.0, "r": randf_range(3.0, 5.5) * FIRES[i].z, "k": FIRES[i].z})
	for p in puffs:
		p.t += dt
		p.at += Vector2(-4.0 - p.t * 2.6, -19.0 * p.k) * dt
	puffs = puffs.filter(func(p): return p.t < 8.0)
	pen.queue_redraw()


## 하늘에서 갈라져 내리는 번개
func _fork() -> void:
	path.clear()
	var at := Vector2([randf_range(205, 245), randf_range(335, 390)].pick_random(), -40)
	while at.y < 190.0:
		path.append(at)
		at += Vector2(randf_range(-9, 9), randf_range(5, 14))


## 번쩍임의 세기. 두 번 번쩍이고 잦아든다
func _flash() -> float:
	if bolt <= 0.0:
		return 0.0
	var t := 0.55 - bolt
	return 1.0 if t < 0.06 else 0.2 if t < 0.12 else 0.85 if t < 0.20 else 0.45 if t < 0.30 else 0.2 if t < 0.42 else 0.08


func _lit(k: float) -> Color:
	return Color(1.0 + k, 1.0 + k * 1.12, 1.0 + k * 1.2)


func _out(i: int, slow: float) -> bool:
	var t := fmod(time + i * 3.7, slow + i * 1.9)
	return t < 1.2 and int(t * 16.0 + i) % 3 != 0


func paint() -> void:
	var f := _flash()
	var sway := sin(time * 0.17) + 0.35 * sin(time * 0.41)
	var by := func(k: float) -> Vector2: return Vector2(roundf(sway * k), 0)
	pen.draw_texture(SKY, CORNER, _lit(f * 1.5))
	_cloud(CLOUD1, 3.0, _lit(f * 2.0))
	_cloud(CLOUD2, 7.0, _lit(f * 1.2))
	if f > 0.1 and path.size() > 2:
		for i in path.size() - 1:
			pen.draw_line(path[i], path[i + 1], Color(0.62, 0.78, 0.86, f), 3.0)
		for i in path.size() - 1:
			pen.draw_line(path[i], path[i + 1], Color(0.95, 1.0, 1.0, f), 1.0)
			if i % 5 == 3:
				pen.draw_line(path[i], path[i] + Vector2(13 if i % 2 else -14, 17), Color(0.72, 0.85, 0.9, f * 0.7), 1.0)
	pen.draw_texture(FAR, CORNER + by.call(-8.0), _lit(f * 1.1))
	if fmod(time, 2.4) < 0.9:  # 송신탑의 경고등
		pen.draw_rect(Rect2(Vector2(236, 51) + by.call(-8.0), Vector2(2, 2)), Color("d83a2a"))
	_mist(212.0, 26.0, Color("3d3c33"), 5.0)
	_smoke(0.72, 1)
	var m: Vector2 = by.call(-5.0)
	pen.draw_texture(MID, CORNER + m, _lit(f * 0.8))
	for i in WINDOWS.size():
		if _out(i, 5.0):
			pen.draw_rect(Rect2(WINDOWS[i].position + m, WINDOWS[i].size), Color("10171a"))
	for i in SIGNS.size():
		if _out(i + 3, 4.0):
			pen.draw_rect(Rect2(SIGNS[i].position + m, SIGNS[i].size), Color(0.03, 0.04, 0.05, 0.7))
	var s: Vector2 = by.call(-2.0)
	pen.draw_texture(STREET, CORNER + s, _lit(f * 0.7))
	_lamp(s)
	for i in FIRES.size():
		_glow(Vector2(FIRES[i].x, FIRES[i].y) + s, FIRES[i].z, i)
	for w in crowd:
		if w.y < 262.0:
			_walker(w, s, f)
	for i in FIRES.size():
		_flame(Vector2(FIRES[i].x, FIRES[i].y) + s, FIRES[i].z, i)
	for w in crowd:
		if w.y >= 262.0:
			_walker(w, s, f)
	_smoke(1.0, 0)
	_mist(274.0, 18.0, Color("343a38"), -9.0)
	_rain(0.0, 0.45)
	var r: Vector2 = by.call(2.0)
	pen.draw_texture(ROOF, CORNER + r, _lit(f * 0.6))
	for q in rings:
		var w := 1.0 + roundf(q.z * 14.0)
		var c := Color(0.62, 0.70, 0.72, 0.5 * (1.0 - q.z / 0.28))
		pen.draw_rect(Rect2(roundf(q.x) - w, roundf(q.y), 2, 1), c)
		pen.draw_rect(Rect2(roundf(q.x) + w - 1, roundf(q.y), 2, 1), c)
		if q.z < 0.09:
			pen.draw_rect(Rect2(roundf(q.x), roundf(q.y) - 3, 1, 2), c)
	# 주인공
	pen.draw_rect(Rect2(Vector2(262, 316) + r, Vector2(58, 3)), Color(0.02, 0.03, 0.03, 0.75))
	var cell := Rect2(Vector2(int(gait) % HERO_FRAMES * HERO_SIZE.x, 0), HERO_SIZE)
	pen.draw_texture_rect_region(HERO, Rect2(HERO_AT + r, HERO_SIZE), cell, _lit(f * 0.35))
	if f > 0.05:
		pen.draw_texture_rect_region(RIM, Rect2(HERO_AT + r, HERO_SIZE), cell, Color(1, 1, 1, f * 0.9))
	for i in 9:  # 어깨와 머리에 튀는 빗방울
		var t := int(time * 14.0) + i * 5
		if t % 3 == 0:
			var at: Vector2 = [Vector2(-27, 55), Vector2(-20, 51), Vector2(24, 53), Vector2(28, 57), Vector2(-5, 11), Vector2(6, 12), Vector2(-34, 80), Vector2(37, 82), Vector2(13, 48)][i]
			pen.draw_rect(Rect2(Vector2(290, 92) + r + at + Vector2(t % 4 - 2, -(t % 2)), Vector2(1, 1)), Color(0.72, 0.8, 0.8, 0.7))
	_rain(0.45, 1.01)
	pen.draw_texture(VEIL, CORNER)


func _cloud(art: Texture2D, speed: float, tone: Color) -> void:
	var x := -fposmod(time * speed, 1024.0) + CORNER.x
	pen.draw_texture(art, Vector2(roundf(x), -40), tone)
	pen.draw_texture(art, Vector2(roundf(x) + 1024.0, -40), tone)


## 낮게 흐르는 안개. 도트 단위의 긴 띠를 겹친다
func _mist(y: float, tall: float, c: Color, speed: float) -> void:
	for i in 14:
		var long := 90.0 + (i * 53) % 110
		var x := fposmod(i * 197.0 + time * speed * (0.6 + i % 3 * 0.3), 980.0) - 170.0
		var at := y + float((i * 37) % 100) / 100.0 * tall
		pen.draw_rect(Rect2(roundf(x), roundf(at), long, 2 + i % 3), Color(c, 0.16))
		pen.draw_rect(Rect2(roundf(x) + 14, roundf(at) - 2, long * 0.6, 2), Color(c, 0.12))


func _smoke(tone: float, odd: int) -> void:
	for i in puffs.size():
		if i % 2 != odd:
			continue
		var p: Dictionary = puffs[i]
		var a: float = 0.30 * minf(1.0, p.t * 1.5) * (1.0 - p.t / 8.0)
		var at: Vector2 = p.at.round()
		var r: float = roundf(p.r + p.t * 2.7)
		pen.draw_circle(at, r, Color(0.06 * tone, 0.07 * tone, 0.075 * tone, a))
		if p.t < 1.6:  # 밑은 불빛을 받는다
			pen.draw_circle(at + Vector2(1, 1), roundf(r * 0.55), Color(0.42, 0.18, 0.07, a * (1.0 - p.t / 1.6)))
		else:
			pen.draw_circle(at + Vector2(-1, -2), roundf(r * 0.6), Color(0.17, 0.19, 0.19, a * 0.6))


func _glow(at: Vector2, k: float, i: int) -> void:
	var a := (0.8 + 0.2 * sin(time * 9.0 + i * 2.0) * sin(time * 5.3 + i)) * 0.05
	for n in 4:
		pen.draw_circle(at + Vector2(0, -6), roundf((12.0 + n * 11.0) * k), Color(1.0, 0.45, 0.12, a))
	for n in 7:  # 젖은 길에 비친 불빛
		var w := (22.0 - n * 2.5) * k
		pen.draw_rect(Rect2((at + Vector2(-w / 2.0 + sin(time * 4.0 + n * 1.7) * 2.0, 4 + n * 3)).round(), Vector2(roundf(w), 1)), Color(1.0, 0.5, 0.15, a * 4.5))


## 세로 줄마다 높이가 다른 도트 불꽃
func _flame(at: Vector2, k: float, i: int) -> void:
	var beat := int(time * 12.0)
	var half := int(9.0 * k)
	for x in range(-half, half + 1):
		var edge := 1.0 - absf(x) / (half + 1.0)
		var n := fposmod(sin((x + beat * 0.9) * 12.9 + i * 7.0) * 437.5, 1.0) * 0.45 + 0.55 * (0.5 + 0.5 * sin(x * 0.9 + time * 9.0 + i))
		var tall := roundf((6.0 + 19.0 * n) * edge * k)
		var lean := roundf(-tall * 0.12)
		for c in 4:
			var part := roundf(tall * [0.32, 0.58, 0.82, 1.0][c])
			var low := 0.0 if c == 0 else roundf(tall * [0.32, 0.58, 0.82, 1.0][c - 1])
			if part > low:
				pen.draw_rect(Rect2(roundf(at.x) + x + (lean if c > 1 else 0.0), roundf(at.y) - part, 1, part - low), FLAME[c])
	for n in 4:  # 불티
		var t := fposmod(time * 0.5 + n * 0.29 + i * 0.13, 1.0)
		pen.draw_rect(Rect2((at + Vector2(sin(n * 5.0 + t * 6.0) * 8.0 - t * 16.0, -10.0 - t * 52.0)).round(), Vector2.ONE), Color(1.0, 0.68, 0.28, 1.0 - t))


## 하나 남은 가로등. 가끔 꺼졌다 켜진다
func _lamp(s: Vector2) -> void:
	if _out(1, 3.0):
		return
	var at := LAMP + s
	pen.draw_rect(Rect2(at + Vector2(-3, -1), Vector2(6, 2)), Color("f0d49a"))
	for n in 3:
		var w := 7.0 + n * 6.0
		pen.draw_colored_polygon(PackedVector2Array([at + Vector2(-2, 1), at + Vector2(3, 1), at + Vector2(w, 58), at + Vector2(-w, 58)]), Color(0.94, 0.8, 0.5, 0.055))
	pen.draw_rect(Rect2(at + Vector2(-17, 57), Vector2(34, 3)), Color(0.94, 0.8, 0.5, 0.10))


func _walker(w: Dictionary, s: Vector2, f: float) -> void:
	var near: float = (w.y - 257.0) / 31.0
	var tone := lerpf(0.66, 0.92, near) + f * 0.5
	for fire in FIRES:  # 불 가까이에서는 붉게 비친다
		if absf(w.x - fire.x) < 42.0:
			tone += 0.35 * (1.0 - absf(w.x - fire.x) / 42.0)
	var at := (Vector2(w.x, w.y) + s).round()
	pen.draw_rect(Rect2(at + Vector2(-4, 0), Vector2(9, 1)), Color(0.02, 0.03, 0.03, 0.6))
	pen.draw_texture_rect_region(WALKERS, Rect2(at - Vector2(7, 16), Vector2(16 * w.dir, 18)), Rect2(int(w.step) % 8 * 16, w.kind * 18, 16, 18), Color(tone, tone * 0.98, tone * 0.95))


## 멀리 있는 비는 짧고 옅고, 가까운 비는 길고 또렷하다
func _rain(from: float, to: float) -> void:
	for d in drops:
		if d.z < from or d.z >= to:
			continue
		var long := lerpf(4.0, 17.0, d.z)
		var at := Vector2(d.x, d.y).round()
		pen.draw_line(at, at + Vector2(-long * 0.2, long).round(), Color(0.62, 0.72, 0.76, lerpf(0.12, 0.34, d.z)), 1.0)
