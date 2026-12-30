class_name Status
extends RefCounted
## 속성탄(소이, 냉각, 맹독, 출혈, 전격)의 꼬리, 맞는 순간, 몸에 남는 모습. 맞은 자리에서 시작해 온몸으로 번진다.
## 여러 개를 함께 가지면 가장 나중에 얻은 것이 크게, 나머지는 작게 나온다. 그림은 tools/gen_status.py

const SHEET := preload("res://art/status.png")
const KINDS := ["fire", "cold", "poison", "bleed", "shock"]
const STRIKE := 0.3  ## 맞는 순간의 그림이 이어지는 시간
const MAX_HITS := 14
const SPREAD := 0.7  ## 온몸으로 번지기까지
const BEAT := 0.86  ## 피가 솟는 심장 박자


## 가진 것 가운데 가장 나중에 얻은 속성. 없으면 빈 글자
static func main(g: Game) -> String:
	var out := ""
	for id: String in g.perks:
		if id in KINDS and g.perks[id] > 0:
			out = id
	return out


## 총알 꼬리. 큰 것 하나에, 나머지 속성은 부스러기로 섞인다
static func tail(c: CanvasItem, b: Dictionary, kind: String, now: float) -> void:
	var past: float = b.from.distance_to(b.p)
	var long := minf(43.0, past)
	if long < 6.0:
		return
	c.draw_set_transform(b.p.round(), b.v.angle())
	c.draw_texture_rect_region(SHEET, Rect2(-long, -6, long + 5.0, 12), Rect2(43.0 - long + int(now * 24.0) % 4 * 48, KINDS.find(kind) * 12, long + 5.0, 12))
	c.draw_set_transform(Vector2.ZERO)


## 맞은 자리를 몸에 새긴다. 자리는 몸 안의 비율로 적어 두어 걸어도 따라다닌다
static func touch(z: Zombie, kind: String, at: Vector2) -> void:
	if not z.marks.has(kind):
		var foot := Vector2(z.x, z.y + z.d)
		z.marks[kind] = [Vector2(clampf((at.x - foot.x) * z.face / maxf(z.w, 1.0), -0.35, 0.35), clampf((at.y - foot.y) / maxf(z.h, 1.0), -0.95, -0.1)), z.age]


static func on(z: Zombie, kind: String) -> bool:
	match kind:
		"fire": return z.burn > 0.0
		"cold": return z.chill_t > 0.0 or z.ice_t > 0.0
		"poison": return z.poison_t > 0.0
		"bleed": return z.bleed_t > 0.0
	return z.zap_t > 0.0


## 끝난 속성을 지운다. 냉각이 풀리면 매달린 얼음이 부서져 떨어진다
static func tick(z: Zombie, g: Game, dt: float) -> void:
	z.age += dt
	for kind: String in KINDS:
		if not z.marks.has(kind) and on(z, kind):
			touch(z, kind, z.center())
	for kind: String in z.marks.keys():
		if not on(z, kind):
			z.marks.erase(kind)
			if kind == "cold" and absf(z.x - g.cam_x) < 340.0:
				g.fx.thaw(z)
	if absf(z.x - g.cam_x) > 340.0 or z.marks.is_empty():
		return
	if z.marks.has("fire") and randf() < dt * 7.0:  # 불씨가 오르고 재가 떨어진다
		var at := z.center() + Vector2(randf_range(-0.4, 0.4) * z.w, randf_range(-0.5, 0.2) * z.h)
		if randf() < 0.6:
			g.fx.part(at, Vector2(randf_range(-14, 14), randf_range(-66, -26)), [Color("ffce54"), Color("ff8a24"), Color("ce3a18")].pick_random(), 1.0, randf_range(0.4, 0.9), {"grav": -26.0, "drag": 0.6})
		else:
			g.fx.part(at, Vector2(randf_range(-12, 12), randf_range(-6, 10)), [Color("26232a"), Color("3e383c")].pick_random(), 1.0, randf_range(0.6, 1.1), {"grav": 60.0, "floor": Data.GROUND + z.d})
	if z.marks.has("cold") and z.ice_t <= 0.0 and randf() < dt * 1.6:  # 흰 입김
		var mouth := z.part_rect("head").get_center() + Vector2(z.face * 5.0, 3.0)
		for i in 3:
			g.fx.part(mouth + Vector2(z.face * i, randf_range(-1, 1)), Vector2(z.face * randf_range(10, 24), randf_range(-13, -4)), Color(0.86, 0.94, 1.0, 0.55), [2.0, 1.0, 1.0][i], randf_range(0.5, 0.9), {"grav": -8.0, "drag": 1.8})
	if z.marks.has("bleed"):
		var beat := fmod(z.age - z.marks.bleed[1], BEAT)
		if beat < dt:  # 두근 할 때마다 바닥에 떨어지고, 걸은 자리에 줄이 남는다
			var at := spot(z, z.marks.bleed[0])
			var floor_y := Data.GROUND + z.d
			for i in 5:
				g.fx.bits.drop(at, Vector2(-z.face * randf_range(16, 74), randf_range(-86, -24)), [0, 0, 1].pick_random(), floor_y)
		elif randf() < dt * 9.0 and z.state == "walk":
			g.fx.bits.drop(Vector2(z.x + randf_range(-3, 3), Data.GROUND + z.d - 14.0), Vector2(0, 40), 0, Data.GROUND + z.d + randf_range(-2, 2))


## 몸 안의 비율로 적힌 자리를 화면 자리로 바꾼다. 누워 있으면 몸통에 붙인다
static func spot(z: Zombie, k: Vector2) -> Vector2:
	var list := z.parts()
	if list.size() == 1:
		var r := list[0]
		return r.get_center() + Vector2(k.x * r.size.x, (k.y + 0.5) * r.size.y * 0.5)
	var r: Rect2 = list[0] if k.y < -0.84 else list[1] if k.y < -0.42 else list[2]
	var from: float = -1.0 if k.y < -0.84 else -0.84 if k.y < -0.42 else -0.42
	var tall: float = 0.16 if k.y < -0.84 else 0.42
	return Vector2(r.get_center().x + k.x * z.face * r.size.x * 1.25, r.position.y + clampf((k.y - from) / tall, 0.12, 0.88) * r.size.y)


## 몸에 흩어진 자리 n개. 맞은 자리에서 가까운 것부터 온다
static func spots(z: Zombie, kind: String, n: int) -> Array:
	var hit: Array = z.marks[kind]
	var rng := RandomNumberGenerator.new()
	rng.seed = z.get_instance_id() * 13 + KINDS.find(kind)
	var out := [hit[0]]
	for i in n - 1:
		out.append(Vector2(rng.randf_range(-0.32, 0.32), -0.12 - 0.8 * fposmod(i * 0.618 + rng.randf_range(0.0, 0.2), 1.0)))
	out.sort_custom(func(a, b): return a.distance_squared_to(hit[0]) < b.distance_squared_to(hit[0]))
	return out.slice(0, 1 + int((n - 1) * clampf((z.age - hit[1]) / SPREAD, 0.0, 1.0)))


static func _put(c: CanvasItem, at: Vector2, src: Rect2, face := 1, tint := Color.WHITE, mid := Vector2(-1, -1)) -> void:
	c.draw_set_transform(at.round(), 0.0, Vector2(face, 1))
	c.draw_texture_rect_region(SHEET, Rect2(-(src.size / 2.0).floor() if mid.x < 0.0 else -mid, src.size), src, tint)
	c.draw_set_transform(Vector2.ZERO)


## 몸 위에 그린다
static func draw(c: CanvasItem, z: Zombie, g: Game) -> void:
	if z.marks.is_empty() or absf(z.x - g.cam_x) > 360.0:
		return
	var lead := main(g)
	var many := clampf(sqrt(z.w * z.h / 1300.0), 0.7, 2.2)
	for kind: String in z.marks:
		var big := kind == lead or z.marks.size() == 1
		var n := maxi(1, roundi((5.0 if big else 2.0) * many))
		var age: float = z.age - z.marks[kind][1]
		match kind:
			"fire":
				var i := 0
				for k: Vector2 in spots(z, kind, n):
					_put(c, spot(z, k), Rect2(144 + i % 4 * 12, 316, 12, 10))
					i += 1
				flames(c, z, g, big, age)
			"cold":
				var i := 0
				for k: Vector2 in spots(z, kind, n):
					var at := spot(z, k)
					_put(c, at, Rect2(i % 6 * 16, 220, 16, 14))
					if big and i % 2 == 0 and z.down <= 0.0:  # 팔꿈치와 옷단에 매달린 고드름
						_put(c, at + Vector2(3, 4), Rect2(96 + (i + z.row()) % 6 * 8, 220, 8, 12), 1, Color.WHITE, Vector2(4, 0))
					i += 1
			"poison":
				var i := 0
				for k: Vector2 in spots(z, kind, maxi(1, n - 2)):
					var step := clampi(int((age - i * 0.12) * 6.0), 0, 3)
					_put(c, spot(z, k), Rect2(step * 20, 236 + (i + z.row()) % 4 * 20, 20, 20))
					i += 1
				i = 0
				for k: Vector2 in spots(z, kind, n):  # 물집이 차올랐다 터진다
					var t := fmod(age * 0.9 + i * 0.37, 1.35)
					if age > 0.25 and t < 1.0:
						_put(c, spot(z, k) + Vector2((i * 5) % 7 - 3, (i * 3) % 5 - 2), Rect2(int(t * 6.0) * 9, 316, 9, 9))
					i += 1
				if big and z.down <= 0.0 and age > 0.4:
					var r := z.part_rect("head")
					_put(c, Vector2(r.get_center().x + z.face * r.size.x * 0.24, r.position.y + r.size.y * 0.72), Rect2(64 + int(age * 7.0) % 6 * 12, 316, 12, 18), z.face, Color.WHITE, Vector2(6, 2))
			"bleed":
				var beat := fmod(age, BEAT) / 0.52
				if beat < 1.0:
					_put(c, spot(z, z.marks.bleed[0]), Rect2(int(beat * 8.0) * 32, 336 + posmod(z.get_instance_id(), 2) * 28, 32, 28), -z.face, Color.WHITE, Vector2(4, 14))


## 옷과 살을 타고 오르는 불꽃. 크고 작은 혀가 저마다 일렁인다. 뒤쪽 것부터 그려 겹친다
static func flames(c: CanvasItem, z: Zombie, g: Game, big: bool, age: float) -> void:
	var many := clampf(sqrt(z.w * z.h / 1300.0), 0.7, 3.4)
	var n := maxi(2, roundi((8.0 if big or g.perk("fire") <= 0.0 else 4.0) * many * (0.6 if g.zombies.size() > 30 else 1.0)))
	var list := spots(z, "fire", n)
	var no := posmod(z.get_instance_id(), 97)
	for i in range(list.size() - 1, -1, -1):
		var at := spot(z, list[i]) + Vector2((no + i * 7) % 7 - 3, 3)
		var look := (i * 5 + no) % 3 if i < list.size() - 2 else 2 + i % 2  # 막 옮겨붙은 자리는 작다
		var cell := look * 8 + posmod(int(g.time_played * (11.0 + i % 4)) + i * 3, 8)
		c.draw_texture_rect_region(Fx.BLAST, Rect2((at - Vector2(8, 25)).round(), Vector2(16, 26)), Rect2(cell * 16, 192, 16, 26))
