class_name Fx
extends Node2D
## 타격감 담당: 피, 탄피, 불꽃, 폭발, 피해 숫자, 총알 그리기. 바닥 핏자국은 계속 남는다.

const MAX_PARTS := 700
const MAX_STAINS := 700
const MAX_CORPSES := 26
const MAX_PIECES := 40
const CORPSE_TIME := 14.0
const DROP_TIME := 9.0
const BLOOD := [Color("7a1620"), Color("981f2a"), Color("55101a")]
const CASINGS := {"pistol": 0, "smg": 0, "rifle": 1, "lmg": 1}  ## 0 짧은 탄피, 1 긴 탄피

var g: Game
var ground := Node2D.new()
var glow := Node2D.new()
var light_tex: GradientTexture2D
var parts: Array[Dictionary] = []
var stains: Array[Dictionary] = []
var lights: Array[Dictionary] = []
var rings: Array[Dictionary] = []
var nums: Array[Dictionary] = []
var ghosts: Array[Dictionary] = []
const CAR := preload("res://art/car.png")
var corpses: Array[Dictionary] = []
var arrows: Array[Dictionary] = []
var pieces: Array[Dictionary] = []  ## 바닥에 구르는 팔과 무기
var bits := Gore.new(self)
var marks := Marks.new()  ## 발자국, 탄흔, 연기 따위


func setup(game: Game) -> void:
	g = game
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	glow.material = mat
	var grad := Gradient.new()
	grad.set_color(0, Color.WHITE)
	grad.set_color(1, Color.BLACK)
	light_tex = GradientTexture2D.new()
	light_tex.gradient = grad
	light_tex.fill = GradientTexture2D.FILL_RADIAL
	light_tex.fill_from = Vector2(0.5, 0.5)
	light_tex.fill_to = Vector2(1.0, 0.5)
	ground.draw.connect(_draw_ground)
	marks.setup(game)
	glow.draw.connect(_draw_glow)


const ASPHALT := [Color("121218"), Color("3a3a42"), Color("54545e"), Color("7c7c86")]
const TILE := [Color("1a1e22"), Color("6c7a7c"), Color("93a19f"), Color("c6d0ca")]
const CRACK_TIME := 4.0
const KNEE := 0.05  ## 거인이 쓰러질 때: 무릎이 꺾이는 한 칸, 넘어가는 시간
const TOPPLE := 0.42
const JUNK_TIME := 3.2
var cracks: Array = []  ## 내리찍힌 바닥의 금 {at, t}
var junk: Array = []  ## 부서진 차의 큰 조각


func part(p: Vector2, v: Vector2, col: Color, size: float, life: float, opt := {}) -> void:
	if parts.size() >= MAX_PARTS:
		parts.pop_front()
	parts.append({"p": p, "v": v, "c": col, "s": size, "life": life, "max": life,
		"grav": opt.get("grav", 500.0), "stain": opt.get("stain", false),
		"bounce": opt.get("bounce", false), "drag": opt.get("drag", 0.0), "floor": opt.get("floor", Data.GROUND + Data.DEPTH * 0.5)})


## 새 밤: 전날의 흔적을 모두 지운다
func reset() -> void:
	for list: Array in [parts, stains, lights, rings, nums, ghosts, corpses, arrows, pieces, cracks, junk, flashes, brass]:
		list.clear()
	bits.clear()
	marks.blood.clear()


func light(p: Vector2, r: float, col: Color, life: float) -> void:
	lights.append({"p": p, "r": r, "c": col, "life": life, "max": life})


func blood(at: Vector2, dir: Vector2, n: int, d: float) -> void:
	for i in n:
		var v := dir.rotated(randf_range(-0.6, 0.6)) * randf_range(50, 230) + Vector2(0, randf_range(-80, 5))
		bits.drop(at, v, [0, 0, 1, 1, 2].pick_random(), Data.GROUND + d)


## 맞은 자리에서 튀는 피. 총알이 가던 쪽으로 뿜는다
func bleed(at: Vector2, dir: Vector2, head: bool, d: float) -> void:
	blood(at, dir, 6 if head else 3, d)
	bits.spurt(at, 0 if head else 3, 1 if dir.x >= 0.0 else -1)


const FURRY := ["dog", "monkey"]


## 죽을 때: 맞은 부위와 원인에 따라 피와 조각이 다르게 튄다
func gore(z: Zombie, opt := {}) -> void:
	var dir: Vector2 = opt.get("dir", Vector2.UP)
	var head: bool = opt.get("part", "") == "head" or opt.get("head", false)
	var boom: bool = opt.has("boom") or opt.has("fuse")
	var side := 1 if dir.x >= 0.0 else -1
	var c := z.center()
	if head and z.down <= 0.0:
		c = z.part_rect("head").get_center()
	var big := clampf(z.w / 20.0, 0.7, 2.6)
	var y := Data.GROUND + z.d
	bits.spurt(c, 2 if boom else 1 if head else 0 if absf(dir.x) > 0.3 else 1, side, 2 if big > 1.8 else 0)
	blood(c, dir if not boom else Vector2.UP, int((9 if not boom else 13) * big), z.d)
	if absf(dir.x) > 0.3 and not boom:  # 뒤쪽 바닥으로 길게 뿌려진다
		for i in int(4 * big):
			bits.drop(c, Vector2(side * randf_range(120, 300), randf_range(-60, 40)), randi_range(1, 2), y)
	var skin: Color = Actors.SKIN[z.type]
	var cloth: Color = Actors.CLOTH[z.type]
	var mix: Array = ["meat", "meat", "cloth", "bone"]
	if z.type == "bird":
		mix = ["feather", "feather", "feather", "meat"]
	elif z.type in FURRY:
		mix = ["meat", "fur", "fur", "bone"]
	elif z.type == "armor":
		mix = ["metal", "metal", "cloth", "meat"]
	if head and z.type != "bird":
		mix = ["bone", "skin", "meat", "meat"]
	for i in int((5.0 if not boom else 8.0) * big):
		var kind: String = mix[i % mix.size()]
		var v := Vector2(randf_range(-70, 70) + dir.x * randf_range(30, 150), randf_range(-210, -70))
		if boom:
			v = Vector2(randf_range(-190, 190), randf_range(-290, -90))
		elif head:
			v = Vector2(randf_range(-60, 60) + dir.x * 60.0, randf_range(-260, -120))
		var tint := Color.WHITE
		if kind in ["cloth", "metal"]:
			tint = cloth.lightened(0.35)
		elif kind in ["skin", "fur", "feather"]:
			tint = skin.lightened(0.35)
		bits.bit(kind, c + Vector2(randf_range(-4, 4), randf_range(-z.h * 0.25, z.h * 0.25) if not head else 0.0), v, y, tint)


## 쓰러지는 모습과 바닥에 남는 몸. 맞은 방향과 자리, 무기에 따라 넘어지는 모습이 다르다
func corpse(z: Zombie, opt := {}) -> void:
	if corpses.size() >= MAX_CORPSES:
		corpses.pop_front()
	var dir: int = 1 if opt.get("dir", Vector2.RIGHT).x >= 0.0 else -1
	var c := {"id": z.sheet(), "lost": "_a%d" % z.arms if z.arms < 2 else "", "row": z.row(), "x": z.x, "y": z.y, "d": z.d, "face": z.face, "t": 0.0, "vx": clampf(z.knock * 0.7, -140.0, 140.0), "vy": 0.0, "seq": []}
	corpses.append(c)
	var s: Dictionary = Hitbox.SETS[z.sheet()]
	if z.is_boss():
		c.dir = dir
		c.h = z.tall
		c.lie = s.lie
		c.vx = 0.0
		c.thud = 0.32
		if z.sheet() == "boss10":  # 앞으로 고꾸라진다
			c.erase("dir")
			c.seq = range(4).map(func(i): return [s.smash + i, z.face]) + [[s.lie, z.face]]
			c.pace = 0.07
			c.thud = 0.28
	elif z.type == "bird":  # 빙글 돌며 떨어진다
		c.vy = -70.0
		c.vx = dir * randf_range(20.0, 70.0)
		c.spin = true
		for i in 8:
			part(z.center(), Vector2(randf_range(-60, 60), randf_range(-70, 10)), Actors.CLOTH.bird, 2.0, randf_range(0.8, 1.6), {"grav": 60.0, "drag": 2.5})
	elif z.big():
		c.vx = 0.0
		# 무릎이 꺾인 뒤 앞으로 통나무처럼 넘어간다
		c.fall = z.face
		c.h = z.tall
		c.lie = s.lie
		c.seq = range(6).map(func(i): return [s.kneel + i, z.face]) if z.type == "brute" else []
		c.thud = c.seq.size() * KNEE + TOPPLE
	elif z.type == "dog" or z.type == "monkey":
		for i in int(s.tumbles):
			c.seq.append([s.tumble + i, z.face])
		c.vy = -90.0
	elif z.crawl:
		c.seq = [[s.dead, z.face]]
		c.vx = 0.0
	else:
		c.id = z.type + "_low"
		s = Hitbox.SETS[c.id]
		var blown: bool = opt.has("chain")
		var behind := dir == z.face
		var kind: String = ["back", "back", "fold", "spin"].pick_random()
		if blown:
			kind = "back"
			c.vx = dir * randf_range(90.0, 190.0)
			c.vy = -randf_range(120.0, 210.0)
		elif opt.has("dot"):
			kind = "fold"
		elif behind:
			kind = "front"
		elif opt.get("head", false):
			kind = ["back", "back", "spin"].pick_random()
		if z.down > 0.0:
			kind = "still_front" if z.fall_dir == z.face else "still_back"
		if blown and behind:
			kind = "front"
		var turned := -z.face
		match kind:
			"back": c.seq = range(s.backs).map(func(i): return [s.back + i, z.face])
			"fold": c.seq = range(s.backs).map(func(i): return [s.fold + i, z.face])
			"front": c.seq = range(s.falls).map(func(i): return [s.fall + i, z.face]) + [[s.dead, z.face]]
			"spin": c.seq = range(4).map(func(i): return [s.back + i, z.face]) + range(2).map(func(i): return [s.fold + i, turned]) + range(2, s.falls).map(func(i): return [s.fall + i, turned]) + [[s.dead, turned]]
			"still_front": c.seq = [[s.dead, z.face]]
			"still_back": c.seq = [[s.back + s.backs - 1, z.face]]


## 혼합 좀비가 분열하기 전에 죽는다: 엉킨 몸이 찢어지며 일반 좀비 네댓으로 풀리고, 조금씩 늦게 하나씩 쓰러진다. 모두 이미 죽은 몸이다
func unravel(z: Zombie, opt := {}) -> void:
	var dir := 1.0 if opt.get("dir", Vector2.RIGHT).x >= 0.0 else -1.0
	var n := randi_range(4, 5)
	var at := z.center()
	for i in 2:
		bits.spurt(at + Vector2(0, -8 + 16 * i), 2, 1 if i == 0 else -1, 1)
	for i in n:
		var one := Zombie.make("walker", z.x + (i - (n - 1) / 2.0) * 9.0, g.night)
		one.d = clampf(z.d + [0.0, 9.0, -9.0, 15.0, -15.0][i], 0.0, Data.DEPTH)
		one.face = z.face if i % 3 != 2 else -z.face
		corpse(one, {"dir": Vector2(dir if i % 2 == 0 else -dir, 0)})
		var c: Dictionary = corpses[-1]
		c.vx = (i - (n - 1) / 2.0) * 58.0 + dir * 34.0
		c.vy = -randf_range(40.0, 95.0)
		c.wait = 0.16 + 0.13 * i  # 비틀거리며 서 있다가 차례로 넘어진다
		c.rise = [one.sheet(), int(Hitbox.SETS[one.sheet()].get("hurt", 0))]
		blood(at, Vector2(signf(c.vx), -0.3), 5, one.d)


## 폭발 좀비가 터진다: 불꽃 없이 검붉은 피와 살점이 사방으로 튄다
func burst(at: Vector2, r: float) -> void:
	var floor_y := Data.GROUND + at.y
	var mid := Vector2(at.x, floor_y - 26.0)
	rings.append({"p": Vector2(at.x, floor_y), "r": r, "life": 0.26, "max": 0.26, "c": Color("b01c24"), "flat": true})
	bits.spurt(mid, 2, 1, 2 if r > 60.0 else 0)
	bits.spurt(mid, 1, 1, 2 if r > 60.0 else 0)
	for i in int(r * 0.7):
		var a := randf() * TAU
		bits.drop(mid, Vector2(cos(a), sin(a) * 0.75 - 0.3) * randf_range(60.0, r * 4.5), [0, 1, 1, 2, 2].pick_random(), floor_y)
	for i in int(r * 0.3):  # 살점과 뼛조각은 바닥에 튕겨 남는다
		bits.bit(["meat", "meat", "bone", "cloth", "skin"][i % 5], mid, Vector2(randf_range(-1.0, 1.0) * r * 3.4, randf_range(-310.0, -80.0)), floor_y, [Color.WHITE, Color.WHITE, Color.WHITE, Color("b08a70"), Color("d0a088")][i % 5])
	for i in int(r * 0.4):
		var a := randf() * TAU
		var far := sqrt(randf()) * r * 0.95
		_stain(Vector2(at.x + cos(a) * far, floor_y + sin(a) * far * 0.45), Color(0.32, 0.03, 0.05, 0.7), Vector2(randf_range(4, 20), randf_range(2, 5)))


func gore_player(p: Player) -> void:
	blood(p.pivot(), Vector2.UP, 26, p.d)


## 총에서 떨어져 바닥을 구르는 탄창이나 큰 탄피
func litter(kind: String, at: Vector2, d: float, v: Vector2, face: int) -> void:
	var heavy := Data.HEAVY.has(kind)
	_piece({"drop": Hitbox.DROPS.find(kind), "x": at.x, "y": at.y - d, "d": d, "rot": randf_range(-0.5, 0.5), "face": face, "rest": 3.5 if heavy else 1.5, "heavy": heavy}, Vector2.ZERO)
	pieces[-1].v = v
	pieces[-1].spin = signf(v.x + 0.01) * randf_range(4.0, 8.0) * (0.5 if heavy else 1.6)
	if kind.begins_with("cell"):  # 다 쓴 전지는 떨어지며 불꽃을 튀긴다
		pieces[-1].live = 1.4


func casing(at: Vector2, face: int, weapon: String, floor_y: float) -> void:
	if Data.SHELLS.has(weapon):
		litter(Data.SHELLS[weapon], at, floor_y - Data.GROUND, Vector2(-face * randf_range(45, 95), randf_range(-170, -110)), face)
		return
	weapon = weapon.trim_suffix("2")
	if not CASINGS.has(weapon):
		return
	if brass.size() >= MAX_BRASS:
		brass.pop_front()
	# 총 앞쪽 위로 흩어져 튀어 얼굴 옆에 뭉치지 않고, 인물보다 먼저 그려 몸 뒤로 지나간다
	brass.append({"p": at, "v": Vector2(face * randf_range(22, 95), randf_range(-165, -75)), "turn": randf() * 16.0, "spin": randf_range(18.0, 40.0) * -face,
		"floor": floor_y + randf_range(-4, 5), "kind": CASINGS[weapon], "t": 0.0, "hits": 0})


## 총구 화염. 번지는 빛 없이 도트 불꽃만 두 장면 번쩍인다. 정전인 밤에만 둘레가 비친다
func muzzle(at: Vector2, angle: float, power: float) -> void:
	if g.event == "dark":
		light(at, 34.0 + power * 7.0, Color(1.0, 0.75, 0.35, 0.75), 0.06)
	flashes.append({"p": at, "a": angle, "size": 0 if power < 2.5 else 1 if power < 6.0 else 2, "look": randi() % 4, "t": 0.0})
	if power >= 2.5:
		for i in int(1 + power * 0.4):
			part(at, Vector2.from_angle(angle + randf_range(-0.35, 0.35)) * randf_range(120, 260), Color("ffd050"), 1.0, 0.1, {"grav": 0.0})


const FLASH := preload("res://art/muzzle.png")  ## tools/gen_muzzle.py
const FLASH_TIME := 0.05
const MAX_BRASS := 80
const BRASS_TIME := 5.0
var flashes: Array[Dictionary] = []
var brass: Array[Dictionary] = []


func _brass(dt: float) -> void:
	for f in flashes:
		f.t += dt
	flashes = flashes.filter(func(f): return f.t < FLASH_TIME)
	for c in brass:
		c.t += dt
		if c.hits > 1:
			continue
		c.v.y += 560.0 * dt
		c.p += c.v * dt
		c.turn += c.spin * dt
		if c.p.y >= c.floor and c.v.y > 0.0:
			c.p.y = c.floor
			c.hits += 1
			c.v = Vector2(c.v.x * 0.6, -c.v.y * 0.33)
			if c.hits > 1:
				c.turn = [0.0, 1.0, 15.0, 8.0, 7.0].pick_random()  # 누워서 멈춘다
	brass = brass.filter(func(c): return c.t < BRASS_TIME)


func _draw_brass() -> void:
	for c in brass:
		var a := clampf((BRASS_TIME - c.t) * 2.0, 0.0, 1.0)
		var dim := 0.75 if c.hits > 1 else 1.0
		ground.draw_texture_rect_region(FLASH, Rect2((c.p - Vector2(8, 9)).round(), Vector2(16, 16)), Rect2(posmod(int(c.turn), 16) * 16, 96 + c.kind * 16, 16, 16), Color(dim, dim, dim, a))


func _draw_flashes() -> void:
	for f in flashes:
		draw_set_transform(f.p, f.a, Vector2(1, -1 if f.look > 1 and cos(f.a) < 0.0 else 1))
		draw_texture_rect_region(FLASH, Rect2(-4, -16, 48, 32), Rect2((f.look * 2 + int(f.t > 0.022)) * 48, f.size * 32, 48, 32))
	draw_set_transform(Vector2.ZERO)


## 총알. 앞은 밝고 뒤로 가늘어진다. row 0 보통, 1 불, 2 전기, 3 슬러그, 4 대물
func _tracer(b: Dictionary, row: int) -> void:
	var long := clampf(b.o.distance_to(b.p) + 4.0, 6.0, 28.0)
	draw_set_transform(b.p, b.v.angle())
	draw_texture_rect_region(FLASH, Rect2(-long, -4, long + 4.0, 8), Rect2(28.0 - long, 128 + row * 8, long + 4.0, 8))
	draw_set_transform(Vector2.ZERO)


func spark(at: Vector2) -> void:
	for i in 3:
		part(at, Vector2(randf_range(-60, 60), randf_range(-110, -30)), Color("c8b890"), 1.0, 0.25)


func dust(at: Vector2, n: int) -> void:
	for i in n:
		part(at + Vector2(randf_range(-6, 6), -1), Vector2(randf_range(-50, 50), randf_range(-45, -8)),
			Color(0.55, 0.52, 0.6, 0.7), randf_range(1, 3), 0.4, {"grav": 40.0})


func fire(at: Vector2) -> void:
	for i in 3:
		part(at + Vector2(randf_range(-6, 6), randf_range(-8, 8)), Vector2(randf_range(-12, 12), randf_range(-70, -30)),
			[Color("ff9a30"), Color("ffd060"), Color("e04a20")].pick_random(), randf_range(1, 3), 0.4, {"grav": -60.0})
	light(at, 26.0, Color(1.0, 0.45, 0.1, 0.35), 0.2)


func slash(at: Vector2, face: int, r: float) -> void:
	for i in 14:
		var a := lerpf(-1.3, 0.9, i / 13.0)
		part(at + Vector2(cos(a) * r * face, sin(a) * r * 0.8), Vector2(face * 40.0, 20.0), Color("f0e0e0"), 3.0, 0.14, {"grav": 0.0})


const BLUE := [Color("f0fcff"), Color("6ac8ff"), Color("2c62e8")]
const ACID := [Color("e0a8ff"), Color("b050f0"), Color("7a2cb8")]


## 산성 침이 바닥에 터진다
func acid(at: Vector2) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y)
	light(p, 95.0, Color(0.7, 0.3, 1.0, 0.9), 0.35)
	for i in 34:
		var a := randf() * TAU
		part(p + Vector2(cos(a) * randf_range(0, 14), 0), Vector2(cos(a) * randf_range(20, 130), randf_range(-190, -30)), ACID.pick_random(), randf_range(2, 5), randf_range(0.3, 0.7), {"grav": 420.0, "floor": p.y + randf_range(-6, 6)})
	for i in 9:
		_stain(p + Vector2(randf_range(-24, 24), randf_range(-9, 9)), Color(0.42, 0.14, 0.62, 0.55), Vector2(randf_range(8, 20), randf_range(2, 4)))


## 앞으로 뱉는 순간 입에서 튀는 침
func spew(at: Vector2, v: Vector2) -> void:
	for i in 10:
		part(at, v.normalized().rotated(randf_range(-0.5, 0.5)) * randf_range(40, 170), ACID.pick_random(), randf_range(1, 3), randf_range(0.2, 0.45), {"grav": 420.0})


## 보호막 한 겹이 깨져 조각이 흩어진다
func shatter(p: Player, col: Color) -> void:
	var mid := p.pivot() + Vector2(0, 14)
	light(mid, 80.0, Color(col, 0.8), 0.25)
	for i in 26:
		var a := i / 26.0 * TAU
		var o := Vector2(cos(a) * 21.0, sin(a) * 36.0)
		part(mid + o, o.normalized() * randf_range(50, 170), col.lerp(Color.WHITE, randf() * 0.6), randf_range(1, 3), randf_range(0.25, 0.55), {"grav": 260.0})


## 바닥이나 벽에 박혀 잠깐 남는 화살
func stick(at: Vector2, angle: float, wall: bool) -> void:
	if arrows.size() >= 20:
		arrows.pop_front()
	arrows.append({"p": at, "rot": angle if wall else clampf(angle, 0.35, PI - 0.35), "t": 0.0})
	part(at, Vector2(0, -40), Color("8a7a68"), 2.0, 0.3)


## 플라즈마 방패에 맞아 공중에서 흩어지는 산성 침
func splash(at: Vector2) -> void:
	for i in 22:
		part(at, Vector2.from_angle(-PI / 2.0 + randf_range(-1.5, 1.5)) * randf_range(40, 170), ACID.pick_random() if i % 3 else Color("a8ecff"), randf_range(1, 3), 0.35, {"grav": 320.0})


## 바닥이 사방으로 갈라진 자국
func crack(at: Vector2, r: float) -> void:
	for i in 9:
		var a := i / 9.0 * TAU + randf_range(-0.2, 0.2)
		var p := at
		for k in 7:
			a += randf_range(-0.35, 0.35)
			var to := p + Vector2(cos(a), sin(a) * 0.36) * r / 7.0
			if to.y < Data.GROUND + 4.0 or to.y > Data.GROUND + Data.DEPTH:
				break
			for q in 5:
				_stain(p.lerp(to, q / 5.0), Color(0.04, 0.03, 0.05, 0.8), Vector2(3.5 - k * 0.35, 1.5))
			p = to


## 불이 안 통하는 적: 불꽃이 튕기고 "면역"이 뜬다
func no_burn(z: Zombie, at: Vector2) -> void:
	part(at, Vector2(randf_range(-40, 40), randf_range(-80, -20)), Color("9a9490"), 2.0, 0.3, {"grav": -30.0})
	if g.time_played - z.told > 0.7:
		z.told = g.time_played
		nums.append({"p": Vector2(z.x - 9, z.y + z.d - z.h - 4), "v": Vector2(0, -30), "t": "면역", "c": Color("e8d858"), "life": 0.6, "big": false})


## 들고 있던 무기를 떨어뜨린다
func drop(z: Zombie, v := Vector2.ZERO) -> void:
	if z.arm == "":
		return
	var hand := z.hand()
	_piece({"held": z.arm, "x": hand.x, "y": hand.y - z.d, "d": z.d, "rot": hand.z, "face": z.face, "rest": 2.0}, v * 0.5)
	z.arm = ""


## 팔이 떨어져 맞은 쪽으로 빙글빙글 날아간다
func sever(z: Zombie, at: Vector2, v: Vector2) -> void:
	_piece({"row": z.row(), "x": at.x, "y": at.y - z.d, "d": z.d, "rot": randf() * TAU, "face": 1, "rest": 3.0, "wet": true}, v)
	blood(at, v.normalized(), 14, z.d)


func _piece(c: Dictionary, v: Vector2) -> void:
	if pieces.size() >= MAX_PIECES:
		pieces.pop_front()
	var dir := signf(v.x)
	c.t = 0.0
	c.v = Vector2(dir * randf_range(45.0, 130.0), -randf_range(130.0, 220.0)) if v != Vector2.ZERO else Vector2(randf_range(-20.0, 20.0), 0.0)
	c.spin = (dir if dir != 0.0 else 1.0) * randf_range(9.0, 16.0)
	c.kicked = -9.0
	pieces.append(c)


## 폭발에 바닥의 조각이 튀어 오른다
func blow(at: Vector2, r: float) -> void:
	for c in pieces:
		var v := Vector2(c.x - at.x, c.d - at.y)
		if v.length() < r:
			var k := 1.0 - v.length() / r
			c.v = Vector2(signf(v.x) * (60.0 + 220.0 * k), -(110.0 + 210.0 * k))
			c.spin = signf(v.x) * randf_range(10.0, 20.0)


## 조각 하나의 움직임: 떨어지고, 튕기고, 구르다 눕는다. 밟고 지나가면 발에 차인다
func _roll(c: Dictionary, dt: float) -> void:
	c.t += dt
	if c.has("live") and c.t < c.live and randf() < dt * 14.0:
		part(Vector2(c.x, c.y + c.d), Vector2(randf_range(-70, 70), randf_range(-90, -20)), Color("9ce8ff"), 1.0, 0.18)
	var ground_y: float = Data.GROUND - c.rest
	if c.y < ground_y or c.v.y < 0.0:
		c.v.y += 620.0 * dt
		c.rot += c.spin * dt
		if c.has("wet") and c.t < 1.5 and randf() < dt * 40.0:
			part(Vector2(c.x, c.y + c.d), Vector2(randf_range(-15, 15), 0), BLOOD.pick_random(), 2.0, 1.2, {"stain": true, "floor": Data.GROUND + c.d})
	c.y += c.v.y * dt
	if c.y >= ground_y:
		c.y = ground_y
		if c.v.y > 70.0:
			if c.has("drop"):
				Sfx.play("clank", 0.35 if c.heavy else 0.12, 0.25)
			c.v = Vector2(c.v.x * 0.65, -c.v.y * 0.38)
			c.spin *= 0.55
			if c.has("wet"):
				_stain(Vector2(c.x, Data.GROUND + c.d + 1.0), Color(0.3, 0.03, 0.05, 0.7), Vector2(randf_range(4, 9), randf_range(1, 3)))
		else:
			c.v.y = 0.0
			c.v.x = move_toward(c.v.x, 0.0, 260.0 * dt)
			# 가까운 쪽으로 넘어져 바닥에 눕는다
			var flat := roundf(c.rot / PI) * PI
			c.rot = move_toward(c.rot, flat, (3.0 + absf(c.v.x) * 0.1) * dt)
	c.x += c.v.x * dt
	if c.x < Data.WALL_X + 6.0 and c.v.x < 0.0:
		c.x = Data.WALL_X + 6.0
		c.v.x *= -0.5
	var p := g.player
	if c.v.y == 0.0 and c.t - c.kicked > 0.5 and p.on_ground() and absf(p.x - c.x) < 9.0 and absf(p.d - c.d) < 7.0 and absf(p.vx) > 20.0:
		c.kicked = c.t
		c.v = Vector2(signf(p.vx) * randf_range(50.0, 90.0), -randf_range(60.0, 100.0))
		c.spin = signf(p.vx) * randf_range(7.0, 12.0)


func ring(at: Vector2, r: float, col: Color, flat := false) -> void:
	rings.append({"p": at, "r": r, "life": 0.3, "max": 0.3, "c": col})
	if flat:
		rings[-1].flat = true


## 숫자 대신 짧은 말을 띄운다
func word(at: Vector2, text: String, col: Color) -> void:
	nums.append({"p": at, "v": Vector2(0, -32), "t": text, "c": col, "life": 0.7, "big": false})


## 화염병이 태우는 바닥. 불꽃이 바닥 전체에서 고르게 올라온다
func burning(at: Vector2, dt: float) -> void:
	var n := dt * 95.0
	for i in int(n) + int(randf() < fmod(n, 1.0)):
		var a := randf() * TAU
		var far := sqrt(randf()) * Data.FLAME_RADIUS
		var p := Vector2(at.x + cos(a) * far, Data.GROUND + clampf(at.y + sin(a) * far * 0.5, 0.0, Data.DEPTH))
		part(p, Vector2(randf_range(-8, 8), randf_range(-75, -30)), [Color("ff9a30"), Color("ffd060"), Color("e04a20"), Color("ffb040")].pick_random(), randf_range(2, 5), randf_range(0.25, 0.55), {"grav": -50.0})
	if randf() < dt * 14.0:
		light(Vector2(at.x + randf_range(-30, 30), Data.GROUND + at.y - 10.0), 85.0, Color(1.0, 0.5, 0.15, 0.4), 0.2)


## 얼어붙은 바닥
func icy(at: Vector2, r: float, dt: float) -> void:
	if randf() < dt * 26.0:
		var a := randf() * TAU
		var far := sqrt(randf()) * r
		part(Vector2(at.x + cos(a) * far, Data.GROUND + at.y + sin(a) * far * 0.5), Vector2(randf_range(-6, 6), randf_range(-22, -8)), Color("d8f2ff", 0.8), randf_range(1, 3), 0.7, {"grav": 0.0})


## 액체 질소가 깨지며 하얀 냉기가 퍼진다
func frost(at: Vector2, r: float) -> void:
	var mid := Vector2(at.x, Data.GROUND + at.y)
	light(mid, r * 2.2, Color(0.5, 0.8, 1.0, 0.7), 0.5)
	ring(mid, r, Color("c8f0ff"), true)
	for i in 100:
		var a := randf() * TAU
		var out := Vector2(cos(a), sin(a) * 0.5)
		part(mid + out * randf_range(0, 20), out * randf_range(60, 330) + Vector2(0, randf_range(-50, 0)), [Color("eaf8ff"), Color("a8dcff"), Color("d0ecff", 0.7)].pick_random(), randf_range(2, 6), randf_range(0.35, 0.8), {"grav": 0.0, "drag": 2.6})
	for i in 12:
		var a := randf() * TAU
		_stain(mid + Vector2(cos(a), sin(a) * 0.5) * randf_range(0, r), Color(0.75, 0.9, 1.0, 0.25), Vector2(randf_range(14, 34), randf_range(2, 4)))


func explosion(at: Vector2, r: float, d: float) -> void:
	light(at, r * 2.4, Color(1.0, 0.6, 0.25, 1.0), 0.28)
	rings.append({"p": at, "r": r, "life": 0.22, "max": 0.22})
	for i in 22:
		var v := Vector2.from_angle(randf() * TAU) * randf_range(20, r * 4.0)
		part(at, v, [Color("fff0b0"), Color("ffa030"), Color("e04a20"), Color("5a5060")].pick_random(),
			randf_range(2, 6), randf_range(0.2, 0.6), {"grav": -40.0, "drag": 5.0})
	_stain(Vector2(at.x, Data.GROUND + d - 2), Color(0.04, 0.03, 0.05, 0.6), Vector2(r * 0.8, 6))


func number(at: Vector2, dmg: float, crit: bool, head: bool, dot: bool, block := false) -> void:
	if dot and nums.size() > 25 or nums.size() > 60:
		return
	var col := Color("fff4e0")
	if crit:
		col = Color("ff6a50")
	elif head:
		col = Color("ffd84a")
	elif block:
		col = Color("8088a0")
	elif dot:
		col = Color("ff9a40")
	nums.append({"p": at + Vector2(randf_range(-6, 6), -10), "v": Vector2(randf_range(-14, 14), -55),
		"t": str(maxi(1, int(round(dmg)))) + ("!" if crit else ""), "c": col, "life": 0.55, "big": crit})


func ghost(p: Player) -> void:
	ghosts.append({"p": Vector2(p.x, p.y + p.d), "frame": p.frame(), "face": p.face, "life": 0.16})


func _stain(p: Vector2, col: Color, size: Vector2) -> void:
	if stains.size() >= MAX_STAINS:
		var old: Dictionary = stains.pop_front()
		marks.stained(old.r, old.c, -1)
	stains.append({"r": Rect2((p - Vector2(size.x / 2.0, 0)).round(), size.round()), "c": col, "look": randi() % 8, "red": col.r > 0.25 and col.g < 0.1 and col.b < 0.2})
	marks.stained(stains[-1].r, col, 1)


func tick(dt: float) -> void:
	_junk(dt)
	_sparks(dt)
	bits.tick(dt)
	_brass(dt)
	for p in parts:
		p.life -= dt
		p.v.y += p.grav * dt
		if p.drag > 0.0:
			p.v *= maxf(0.0, 1.0 - p.drag * dt)
		p.p += p.v * dt
		if p.p.y >= p.floor and p.grav > 0.0:
			if p.stain:
				var c: Color = p.c
				_stain(Vector2(p.p.x, p.floor + randf_range(-3, 4)), Color(c.darkened(0.25), 0.75), Vector2(randf_range(2, 5), randf_range(1, 2)))
				p.life = 0.0
			elif p.bounce:
				p.p.y = p.floor
				p.v = Vector2(p.v.x * 0.5, -p.v.y * 0.35 if p.v.y > 40.0 else 0.0)
			else:
				p.p.y = p.floor
				p.v = Vector2.ZERO
	for c in corpses:
		if c.get("wait", 0.0) > 0.0:
			c.wait -= dt
		else:
			c.t += dt
		if c.has("thud") and c.t >= c.thud:
			_thud(c)
		c.vy += 620.0 * dt
		if c.y >= Data.GROUND and c.vy >= 0.0:
			c.y = Data.GROUND
			c.vy = 0.0
			c.vx = move_toward(c.vx, 0.0, 420.0 * dt)
		else:
			c.y = minf(Data.GROUND, c.y + c.vy * dt)
		c.x = clampf(c.x + c.vx * dt, Data.WALL_X + 20.0, Data.WORLD_W + 40.0)
	for c in pieces:
		_roll(c, dt)
	for a in arrows:
		a.t += dt
	arrows = arrows.filter(func(a): return a.t < 8.0)
	pieces = pieces.filter(func(c): return c.t < (DROP_TIME if c.has("drop") else CORPSE_TIME))
	corpses = corpses.filter(func(c): return c.t < CORPSE_TIME)
	parts = parts.filter(func(p): return p.life > 0.0)
	for n in nums:
		n.life -= dt
		n.v.y += 90.0 * dt
		n.p += n.v * dt
	nums = nums.filter(func(n): return n.life > 0.0)
	for list: Array in [lights, rings, ghosts]:
		for i in range(list.size() - 1, -1, -1):
			list[i].life -= dt
			if list[i].life <= 0.0:
				list.remove_at(i)
	marks.tick(dt)
	ground.queue_redraw()
	glow.queue_redraw()
	queue_redraw()


func _draw_ground() -> void:
	for s in stains:
		if s.red:
			Gore.splat(ground, s)
		else:
			ground.draw_rect(s.r, s.c)
	bits.draw_bits(ground, true)
	_draw_brass()
	for c in corpses:
		var k := minf(1.0, c.t / 0.32)
		var tint := Color(0.72, 0.7, 0.74, clampf((CORPSE_TIME - c.t) / 2.0, 0.0, 1.0))
		var at := Vector2(c.x, c.y + c.d)
		if c.has("dir"):
			Art.draw(ground, c.id, c.row, c.lie, at + Vector2(-c.dir * c.h * 0.4 * k, -5.0 * k), c.face, k * k * PI / 2.0 * c.dir, tint)
		elif c.get("wait", 0.0) > 0.0:
			Art.draw(ground, c.rise[0], c.row, c.rise[1] + (0 if c.wait > 0.2 else 1), at, c.face, 0.0, tint)
		elif c.has("fall"):
			var bend: float = c.seq.size() * KNEE
			if c.t < bend:
				Art.draw(ground, c.id, c.row, c.seq[int(c.t / KNEE)][0], at, c.face, 0.0, tint)
			else:
				var q := clampf((c.t - bend) / TOPPLE, 0.0, 1.0)
				var turn := lerpf(0.45 if bend > 0.0 else 0.0, 1.0, q * q)
				var hop := sin(clampf((c.t - bend - TOPPLE) / 0.16, 0.0, 1.0) * PI) * 2.0  # 닿고 한 번 들썩인다
				Art.draw(ground, c.id, c.row, c.lie, (at + Vector2(-c.fall * c.h * 0.35 * turn, -c.h * 0.14 * turn - hop)).round(), c.face, turn * PI / 2.0 * c.fall, tint)
		elif c.has("spin"):
			var s: Dictionary = Hitbox.SETS.bird
			Art.draw(ground, c.id, c.row, s.lie if c.y >= Data.GROUND else s.tumble + int(c.t / 0.4 * s.tumbles) % int(s.tumbles), at, c.face, 0.0, tint)
		else:
			var step: Array = c.seq[mini(int(c.t / float(c.get("pace", 0.034))), c.seq.size() - 1)]
			Art.draw(ground, c.id + c.lost, c.row, step[0], at, step[1], 0.0, tint)


	for c in pieces:
		if c.y >= Data.GROUND - c.rest:
			_draw_piece(ground, c)


	for a in arrows:
		var fade := clampf(8.0 - a.t, 0.0, 1.0)
		ground.draw_set_transform(a.p, a.rot + sin(a.t * 60.0) * 0.12 * maxf(0.0, 1.0 - a.t * 5.0))
		ground.draw_rect(Rect2(-14, 0, 14, 1), Color(Color("b08a5a"), fade))
		ground.draw_rect(Rect2(-15, -1, 3, 3), Color(Color("c04a40"), fade))
	ground.draw_set_transform(Vector2.ZERO)


const FLAME := preload("res://art/flame.png")  ## tools/gen_flame.py
const FLAME_CELL := 40.0
const HOT := [Color(0.1, 0.08, 0.09, 0.62), Color("c8321a"), Color("ff8a24"), Color("fff0a4")]  ## 연기, 빨강, 주황, 노랑
const WHITE_HOT := [Color(0.2, 0.24, 0.3, 0.5), Color("2f63d8"), Color("7cd0ff"), Color("f4fdff")]
const PUFFS := 3  ## 불 한 발을 몇 덩이로 이어 그리는가


func _puff_at(layer: int, column: int, at: Vector2, c: Color) -> void:
	draw_texture_rect_region(FLAME, Rect2((at - Vector2.ONE * FLAME_CELL / 2.0).round(), Vector2.ONE * FLAME_CELL), Rect2(Vector2(column, layer) * FLAME_CELL, Vector2.ONE * FLAME_CELL), c)


## 뿜는 불과 몸에 붙은 불. 겹마다 한 번에 그려야 덩이의 경계가 안 보이고 한 줄기로 이어진다
func _draw_flames() -> void:
	var puffs := []
	var t := g.time_played
	for b in g.bullets:
		if not b.flame:
			continue
		var side: Vector2 = b.v.normalized().orthogonal()
		var seed_ := absf(b.from.x * 3.7 + b.v.y * 1.3 + b.v.x)
		for i in PUFFS:
			var age: float = b.span - b.life - i * 0.0155
			if age < 0.0:
				continue
			var k := clampf(age / b.span, 0.0, 1.0)
			var at: Vector2 = b.p - b.v * i * 0.0155 + side * sin(t * 15.0 - age * 24.0 + seed_ * 0.02) * 6.0 * k - Vector2(0, 9.0 * k * k)
			if i == 1 and k > 0.3:  # 멀어질수록 옆으로 번져 두툼해진다
				var out: Vector2 = side * (9.0 if int(seed_) % 2 == 0 else -9.0) * k - Vector2(0, 5.0 * k)
				puffs.append([at + out, (int(seed_ + 1 + t * 11.0) % 4) * 8 + mini(7, int(k * 7.0)), WHITE_HOT if b.has("blue") else HOT])
			puffs.append([at, (int(seed_ + i * 3 + t * 14.0) % 4) * 8 + mini(7, int(k * 8.0)), WHITE_HOT if b.has("blue") else HOT])
	for layer in 4:
		for q in puffs:
			_puff_at(layer, q[1], q[0], q[2][layer])
	var lit := []
	for z in g.zombies:
		if z.burn > 0.0 and not z.dead and absf(z.x - g.cam_x) < 350.0:
			lit.append(z)
	for layer in 3:
		for z: Zombie in lit:
			var n := posmod(z.get_instance_id(), 97)
			for i in (2 if z.crawl or lit.size() > 30 else 3):
				var at := Vector2(z.x + [-0.22, 0.24, 0.02][i] * z.w, z.y + z.d - z.h * [0.3, 0.42, 0.72][i] - 12.0)
				_puff_at(4 + layer, ((n + i) % 4) * 8 + int(t * 13.0 + n + i * 3) % 8, at, HOT[1 + layer])


## 불길에서 튀는 불씨와 빛
func _sparks(dt: float) -> void:
	for b in g.bullets:
		if not b.flame:
			continue
		var blue: bool = b.has("blue")
		if randf() < dt * 7.0:
			part(b.p + Vector2(randf_range(-6, 6), randf_range(-6, 6)), b.v * randf_range(0.15, 0.5) + Vector2(randf_range(-30, 30), randf_range(-90, -20)), (WHITE_HOT if blue else HOT)[randi_range(2, 3)], [1.0, 1.0, 2.0].pick_random(), randf_range(0.3, 0.8), {"grav": -30.0, "drag": 1.6})
		if randf() < dt * 5.0:
			light(b.p, 58.0, Color(0.4, 0.7, 1.0, 0.4) if blue else Color(1.0, 0.5, 0.15, 0.4), 0.16)


## 큰 몸이 바닥에 닿았다
func _thud(c: Dictionary) -> void:
	c.erase("thud")
	g.shake(5.0)
	Sfx.play("stomp", 0.6)
	var far: float = c.get("h", 60.0) * 0.5
	for i in 5:
		dust(Vector2(c.x + randf_range(-far, far), Data.GROUND + c.d), 4)


func _draw_piece(on: CanvasItem, c: Dictionary) -> void:
	var tint := Color(0.85, 0.83, 0.86, clampf((CORPSE_TIME - c.t) / 2.0, 0.0, 1.0))
	var at := Vector2(c.x, c.y + c.d)
	if c.has("drop"):
		Art.draw(on, "drops", 0, c.drop, at, c.face, c.rot, Color(tint, clampf((DROP_TIME - c.t) / 1.5, 0.0, 1.0)))
	elif c.has("held"):
		Art.draw_held(on, c.held, at, c.rot, c.face, tint)
	else:
		Art.draw(on, "arms", c.row, posmod(roundi((rad_to_deg(c.rot) + 180.0) / 15.0), 24), at, 1, 0.0, tint)


func _draw() -> void:
	for c in pieces:
		if c.y < Data.GROUND - c.rest:
			_draw_piece(self, c)
	for h in ghosts:
		Art.draw(self, "hero", 0, h.frame, h.p, h.face, 0.0, Color(0.6, 0.8, 1.0, h.life * 2.2))
	for p in parts:
		var s: float = maxf(1.0, roundf(p.s))
		var c: Color = p.c
		if p.life < 0.3:
			c.a *= p.life / 0.3
		draw_rect(Rect2(p.p - Vector2(s, s) / 2.0, Vector2(s, s)), c)
	bits.draw_air(self)
	_draw_flames()
	for b in g.bullets:
		if b.has("slash"):  # 흑도가 날린 베기
			var side := signf(b.v.x)
			draw_set_transform(b.p, 0.0, Vector2(side, 1.0))
			var fade := clampf(b.life * 5.0, 0.0, 1.0)
			var edge := PackedVector2Array()  # 얇은 초승달: 가운데만 두껍고 양 끝은 뾰족하다
			var back := PackedVector2Array()
			for i in 17:
				var a := lerpf(-1.2, 1.2, i / 16.0)
				var at := Vector2(-20.0 + cos(a) * 30.0, sin(a) * 30.0)
				edge.append(at * b.slash)
				back.append((at - Vector2(0.4 + 7.0 * cos(a / 1.2 * PI / 2.0), 0)) * b.slash)
			back.reverse()
			draw_colored_polygon(edge + back, Color(0.04, 0.03, 0.06, 0.92 * fade))
			draw_polyline(edge, Color(0.95, 0.93, 1.0, fade), 1.0)
			draw_set_transform(Vector2.ZERO)
			continue
		if b.flame:  # 불길은 _draw_flames 가 한꺼번에 그린다
			continue
		if b.has("shell"):  # 유탄
			draw_set_transform(b.p, b.v.angle())
			draw_circle(Vector2(0, 0), 4.0, Color("14101c"))
			draw_circle(Vector2(0, 0), 3.0, Color("6e7450"))
			draw_rect(Rect2(-4, -3, 3, 6), Color("b89a50"))
			draw_rect(Rect2(0, -2, 2, 1), Color("c4c89a"))
			draw_set_transform(Vector2.ZERO)
			continue
		if b.arrow and b.has("piercing"):  # 대물 저격총
			_tracer(b, 4)
			continue
		if b.arrow:
			draw_set_transform(b.p, b.v.angle())
			if b.has("burst"):
				for i in 5:
					var s := roundf(8.0 - i * 1.3)
					draw_rect(Rect2(-i * 5 - s / 2.0, -s / 2.0 + randf_range(-1, 1), s, s), Color([Color("fff0a0"), Color("ffb040"), Color("ff8a30"), Color("e04a20"), Color("a03018")][i], 0.85))
			draw_rect(Rect2(-14, 0, 14, 1), Color("b08a5a"))
			draw_rect(Rect2(0, -1, 3, 3), Color("d8dce8"))
			draw_rect(Rect2(-15, -1, 3, 3), Color("c04a40"))
			draw_set_transform(Vector2.ZERO)
			continue
		if b.has("home") or b.has("ice"):  # 유도 미사일
			draw_set_transform(b.p, b.v.angle())
			var tip := Color("a8e4ff") if b.has("ice") else Color("ff6a40")
			draw_rect(Rect2(-9, -2, 14, 4), Color("c8ccd4"))
			draw_rect(Rect2(-9, 1, 14, 1), Color("7a8090"))
			draw_rect(Rect2(5, -1, 4, 2), tip)
			draw_rect(Rect2(-9, -4, 4, 8), Color("5a6070"))
			draw_rect(Rect2(-15 - randi() % 5, -1, 8, 2), Color("bfeaff") if b.has("ice") else Color("ffc060"))
			draw_set_transform(Vector2.ZERO)
			continue
		if b.blast > 0.0:
			draw_set_transform(b.p, b.v.angle())
			draw_rect(Rect2(-8, -2, 9, 4), Color("6a7450"))
			draw_rect(Rect2(1, -1, 3, 2), Color("c8402f"))
			draw_rect(Rect2(-16, -1, 8, 2), Color("ffb040"))
			draw_set_transform(Vector2.ZERO)
			continue
		_tracer(b, 3 if b.has("big") else 2 if b.turret or b.has("arc") else 1 if g.perk("fire") > 0 else 0)
	_draw_flashes()
	for b in g.beams:
		if b.has("arc") and b.has("thick"):  # 굵은 번개
			var pts := PackedVector2Array([b.a])
			var n := maxi(4, int(b.a.distance_to(b.b) / 26.0))
			for i in range(1, n):
				pts.append(b.a.lerp(b.b, i / float(n)) + Vector2(randf_range(-9, 9), randf_range(-11, 11)))
			pts.append(b.b)
			draw_polyline(pts, Color(0.25, 0.55, 1.0, 0.4), b.thick * 1.8)
			draw_polyline(pts, Color(0.6, 0.88, 1.0, 0.9), b.thick * 0.7)
			draw_polyline(pts, Color.WHITE, 2.0)
			continue
		if b.has("arc"):
			var pts := PackedVector2Array([b.a])
			for i in range(1, 6):
				pts.append(b.a.lerp(b.b, i / 6.0) + Vector2(randf_range(-7, 7), randf_range(-7, 7)))
			pts.append(b.b)
			draw_polyline(pts, Color(0.35, 0.7, 1.0, 0.5), 4.0)
			draw_polyline(pts, Color(0.85, 0.97, 1.0), 1.5)
			continue
		if b.has("thick"):  # 입자포
			draw_line(b.a, b.b, Color(0.5, 0.2, 1.0, 0.35), b.thick * 1.7)
			draw_line(b.a, b.b, Color(0.72, 0.5, 1.0, 0.85), b.thick)
			draw_line(b.a, b.b, Color(0.98, 0.94, 1.0), b.thick * 0.4)
			continue
		draw_line(b.a, b.b, Color(0.2, 0.75, 1.0, 0.35), 8.0)
		draw_line(b.a, b.b, Color(0.5, 0.95, 1.0, 0.8), 4.0)
		draw_line(b.a, b.b, Color.WHITE, 1.0)
	for s in g.shots:
		draw_line(s.p - s.v.normalized() * 12.0, s.p, Color("ff7a50"), 2.0)
	for a in g.acids:
		# 하늘로 솟았다가 표시된 자리로 내리꽂힌다
		var p := g.acid_at(a)
		if p.y > -400.0:
			_glob(p, Vector2.UP if a.t < 0.4 else Vector2.DOWN)
	for s in g.spits:
		draw_rect(Rect2(roundf(s.p.x) - 4, roundf(Data.GROUND + s.d) - 1, 8, 2), Color(0, 0, 0, 0.4))
		_glob(s.p + Vector2(0, s.d), s.v.normalized(), 0.75)
	if not g.blade.is_empty():
		Art.draw(self, "items", 0, Hitbox.ITEMS.find("knife2"), g.blade.p + Vector2.from_angle(g.blade.t * 16.0) * 2.0, 1, g.blade.t * 16.0)
		draw_arc(g.blade.p, 11.0, g.blade.t * 30.0, g.blade.t * 30.0 + 2.6, 10, Color(0.9, 0.94, 1.0, 0.7), 2.0)
		draw_arc(g.blade.p, 11.0, g.blade.t * 30.0 + PI, g.blade.t * 30.0 + PI + 2.2, 10, Color(0.9, 0.94, 1.0, 0.4), 1.0)
	for n in g.nades:
		draw_rect(Rect2(roundf(n.p.x) - 3, roundf(Data.GROUND + n.d) - 1, 6, 2), Color(0, 0, 0, 0.4))
		draw_set_transform(Vector2(n.p.x, n.p.y + n.d), n.rot)
		match n.get("kind", ""):
			"fire":  # 불붙은 천이 달린 병
				draw_rect(Rect2(-3, -2, 6, 7), Color("6a8a4a"))
				draw_rect(Rect2(-1, -6, 2, 4), Color("8aa860"))
				draw_rect(Rect2(-2, -9, 4, 4), Color("ffb040"))
				draw_rect(Rect2(-1, -8, 2, 2), Color("fff0a0"))
			"decoy":
				draw_rect(Rect2(-5, -4, 10, 8), Color("5a6272"))
				draw_rect(Rect2(-2, -6, 4, 2), Color("ff5040"))
			"ice":
				draw_rect(Rect2(-3, -6, 6, 12), Color("a8dcff"))
				draw_rect(Rect2(-3, -6, 2, 12), Color("eaf8ff"))
				draw_rect(Rect2(-1, -8, 3, 2), Color("5a6070"))
			"flash":
				draw_rect(Rect2(-2, -5, 4, 10), Color("8a90a4"))
				draw_rect(Rect2(-2, -2, 4, 2), Color("d8dce8"))
			_:
				draw_rect(Rect2(-3, -3, 6, 6), Color("4f7a3e"))
				draw_rect(Rect2(-1, -5, 3, 2), Color("d8d0c0"))
		draw_set_transform(Vector2.ZERO)
	for b in g.bombs:
		if b.t < Data.BOMB_WAIT:
			var up: float = b.t / Data.BOMB_WAIT * 420.0
			draw_set_transform(Vector2(b.to.x - up * 0.25, Data.GROUND + b.to.y - up).round(), 0.25)
			draw_rect(Rect2(-4, -9, 8, 15), Color("4a5244"))
			draw_rect(Rect2(-4, -9, 3, 15), Color("6e7a64"))
			draw_rect(Rect2(-2, 6, 4, 3), Color("c8402f"))
			draw_rect(Rect2(-6, -14, 12, 5), Color("3a4036"))
			draw_set_transform(Vector2.ZERO)
	_draw_junk()
	for c in g.cars:
		var land := Vector2(c.to.x, Data.GROUND + c.to.y)
		var a: Vector2 = Vector2(c.from.x, c.from.y + c.d0)
		var at: Vector2 = a.lerp(land, c.t) - Vector2(0, sin(c.t * PI) * 80.0)
		# 무거워서 한 바퀴를 채 못 돈다. 끝으로 갈수록 코부터 떨어진다
		draw_set_transform(at.round(), c.get("spin", 1) * lerpf(-0.15, 2.7, c.t * c.t * 0.4 + c.t * 0.6))
		draw_texture(CAR, Vector2(-67, -30))
		draw_set_transform(Vector2.ZERO)
	for f in g.flyers:
		Art.draw(self, f.id, f.row, Hitbox.SETS[f.id].lie, Vector2(f.x, Data.GROUND + f.d - 22.0 - sin(minf(1.0, f.t / 0.42) * PI) * 16.0), 1, f.t * 17.0 * f.face, Color(1.5, 0.9, 0.7))
	for w in g.waves:
		_ridge(w)
	for r in rings:
		var k: float = 1.0 - r.life / r.max
		if r.has("flat"):
			draw_set_transform(r.p, 0.0, Vector2(1.0, 0.45))
		draw_arc(r.p if not r.has("flat") else Vector2.ZERO, r.r * (0.35 + 0.65 * k), 0, TAU, 28, Color(r.get("c", Color(1, 0.9, 0.7)), 1.0 - k), 3.0 * (1.0 - k) + 1.0)
		draw_set_transform(Vector2.ZERO)
	for n in nums:
		Ui.outlined(self, n.p.round(), n.t, n.c, Ui.BOLD if n.big else Ui.SMALL, 12 if n.big else 10)


## 바닥을 뒤집으며 밀려오는 물결. 솟은 높이가 뛰어넘어야 하는 높이다
func _ridge(w: Dictionary) -> void:
	var tones: Array = TILE if g.backdrop.stage == Backdrop.LAB else ASPHALT
	var fade := clampf(w.life / 0.25, 0.0, 1.0)
	var beat := int(w.x / 7.0)
	for i in 10:
		var y := roundf(Data.GROUND + 4.0 + i * (Data.DEPTH + 4.0) / 9.0)
		for back in [2, 1, 0]:  # 지나간 자리는 가라앉는다
			var n := posmod(i * 37 + (beat - back) * 11, 17)
			var h := roundf((15.0 - back * 5.0 - n % 5) * fade)
			if h < 3.0:
				continue
			var wide := 8.0 + n % 6
			var x := roundf(w.x - w.d * back * 11.0 + n % 9 - 4)
			_slab_up(Vector2(x, y), h, wide, w.d, tones)


## 땅에서 비스듬히 솟은 조각 하나. 한 칸씩 쌓아 도트로 깎는다
func _slab_up(at: Vector2, h: float, wide: float, dir: float, tones: Array) -> void:
	for pass_no in 2:
		var row := 0.0
		while row < h:
			var k := row / h
			var half := roundf(lerpf(1.0, wide * 0.5, sqrt(k)))
			var mid := roundf(at.x + dir * (1.0 - k) * 5.0)
			var y := at.y - h + row
			if pass_no == 0:
				draw_rect(Rect2(mid - half - 1.0, y - 1.0, half * 2.0 + 2.0, 3.0), tones[0])
			else:
				draw_rect(Rect2(mid - half, y, half * 2.0, 1.0), tones[1])
				draw_rect(Rect2(mid + (0.0 if dir > 0.0 else -half), y, half, 1.0), tones[2])
				draw_rect(Rect2(mid + (half - 1.0 if dir > 0.0 else -half), y, 1.0, 1.0), tones[3])
			row += 1.0


## 주먹이 박힌 자리: 금이 가고 아스팔트가 튄다
func quake(at: Vector2) -> void:
	cracks.append({"at": at, "t": 0.0})
	var p := Vector2(at.x, Data.GROUND + at.y)
	light(p, 120.0, Color(1.0, 0.8, 0.55, 0.6), 0.18)
	for i in 26:
		var side := randf_range(-1.0, 1.0)
		part(p + Vector2(side * 26.0, -2), Vector2(side * randf_range(60, 190), randf_range(-260, -90)), ASPHALT[1 + i % 3], [2.0, 3.0, 4.0, 6.0][i % 4], randf_range(0.9, 1.7), {"bounce": true, "floor": p.y + randf_range(-10, 10)})
	for i in 30:
		var side := -1.0 if i % 2 else 1.0
		part(p + Vector2(side * randf_range(4, 40), randf_range(-6, 4)), Vector2(side * randf_range(40, 230), randf_range(-60, -6)), Color(0.5, 0.47, 0.45, randf_range(0.4, 0.75)), randf_range(3, 6), randf_range(0.4, 0.8), {"grav": -20.0, "drag": 3.0})


## 던진 차가 박살 난다: 문짝, 바퀴, 유리, 검은 연기
func wreck(at: Vector2) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y)
	cracks.append({"at": at, "t": 0.0})
	for i in 5:
		junk.append({"p": p + Vector2(randf_range(-30, 30), -16), "v": Vector2([-150, 135, -70, 85, 10][i] * randf_range(0.8, 1.2), randf_range(-290, -170)), "kind": [0, 0, 1, 1, 2][i], "rot": randf() * TAU, "spin": randf_range(-12, 12), "floor": p.y + randf_range(-10, 10), "t": 0.0})
	for i in 34:
		part(p + Vector2(randf_range(-40, 40), randf_range(-24, -4)), Vector2(randf_range(-190, 190), randf_range(-240, -40)), [Color("dff2f8"), Color("9fc4d4"), Color("6c92a4")][i % 3], 2.0 if i % 3 == 0 else 1.0, randf_range(0.8, 1.8), {"bounce": true, "floor": p.y + randf_range(-12, 12)})
	for i in 16:
		part(p + Vector2(randf_range(-26, 26), randf_range(-14, 0)), Vector2(randf_range(-18, 18), randf_range(-70, -24)), Color(0.12, 0.11, 0.13, randf_range(0.5, 0.8)), randf_range(4, 8), randf_range(0.7, 1.6), {"grav": -26.0, "drag": 0.8})


func _junk(dt: float) -> void:
	for w in g.waves:  # 물결 뒤로 이는 먼지
		if randf() < dt * 70.0:
			var at := Vector2(w.x - w.d * randf_range(4, 26), Data.GROUND + randf() * Data.DEPTH)
			part(at, Vector2(-w.d * randf_range(5, 30), randf_range(-46, -12)), Color(0.5, 0.47, 0.45, randf_range(0.3, 0.6)), randf_range(2, 5), randf_range(0.35, 0.7), {"grav": -14.0, "drag": 2.0})
	for c in cracks:
		c.t += dt
	cracks = cracks.filter(func(c): return c.t < CRACK_TIME)
	for q in junk:
		q.t += dt
		q.v.y += 620.0 * dt
		q.p += q.v * dt
		q.rot += q.spin * dt
		if q.p.y > q.floor:
			q.p.y = q.floor
			var hard: bool = absf(q.v.y) > 60.0
			q.v = Vector2(q.v.x * (0.9 if q.kind == 1 else 0.5), -q.v.y * 0.36 if hard else 0.0)
			q.spin = q.v.x / 6.0 if q.kind == 1 else q.spin * 0.5 if hard else 0.0
	junk = junk.filter(func(q): return q.t < JUNK_TIME)


## 차에서 떨어져 나온 조각: 0 문짝, 1 바퀴, 2 보닛
func _draw_junk() -> void:
	for q in junk:
		var a := clampf((JUNK_TIME - q.t) / 0.5, 0.0, 1.0)
		draw_rect(Rect2(roundf(q.p.x) - 7, q.floor - 1, 14, 2), Color(0, 0, 0, 0.35 * a))
		draw_set_transform((q.p - Vector2(0, 5)).round(), snappedf(q.rot, PI / 8.0))
		match int(q.kind):
			0:
				draw_rect(Rect2(-9, -7, 18, 14), Color(0.05, 0.05, 0.07, a))
				draw_rect(Rect2(-8, -6, 16, 12), Color(0.4, 0.29, 0.23, a))
				draw_rect(Rect2(-6, -5, 11, 5), Color(0.1, 0.13, 0.17, a))
				draw_rect(Rect2(-8, 4, 16, 2), Color(0.27, 0.19, 0.16, a))
				draw_rect(Rect2(3, 1, 3, 1), Color(0.75, 0.76, 0.78, a))
			1:
				for y in [[-6, 4], [-5, 8], [-4, 10], [-3, 12], [2, 12], [3, 10], [4, 8], [5, 4]]:
					draw_rect(Rect2(-y[1] / 2.0, y[0], y[1], 5 if y[0] == -3 else 1), Color(0.08, 0.08, 0.1, a))
				draw_rect(Rect2(-2, -2, 4, 4), Color(0.55, 0.56, 0.58, a))
				draw_rect(Rect2(-1, -4, 2, 8), Color(0.38, 0.39, 0.42, a))
			2:
				draw_rect(Rect2(-12, -4, 24, 8), Color(0.05, 0.05, 0.07, a))
				draw_rect(Rect2(-11, -3, 22, 6), Color(0.44, 0.32, 0.25, a))
				draw_rect(Rect2(-11, -3, 22, 2), Color(0.58, 0.44, 0.35, a))
				draw_rect(Rect2(2, 0, 5, 3), Color(0.5, 0.29, 0.18, a))
	draw_set_transform(Vector2.ZERO)


## 날아가는 산성 덩어리와 꼬리
func _glob(at: Vector2, dir: Vector2, big := 1.0) -> void:
	for i in 7:
		var p := at - dir * i * 7.0 * big
		var s := maxf(1.0, roundf((13.0 - i * 1.7) * big))
		draw_rect(Rect2((p - Vector2(s, s) / 2.0).round(), Vector2(s, s)), Color(ACID[mini(2, i / 2)], 1.0 - i * 0.12))
	draw_rect(Rect2((at - Vector2(3, 3)).round(), Vector2(5, 5)), Color("f8e4ff"))


func _draw_glow() -> void:
	for l in lights:
		var k: float = l.life / l.max
		var c: Color = l.c
		c = Color(c.r * c.a * k, c.g * c.a * k, c.b * c.a * k)
		glow.draw_texture_rect(light_tex, Rect2(l.p - Vector2(l.r, l.r), Vector2(l.r, l.r) * 2.0), false, c)
	for x: int in Backdrop.LAMPS:
		if not g.backdrop.lamp_on(x):
			continue  # 고장 난 등이 깜빡인다
		var c: Color = [Color(0.24, 0.18, 0.09), Color(0.1, 0.17, 0.15), Color(0.13, 0.17, 0.2)][g.backdrop.stage]
		glow.draw_texture_rect(light_tex, Rect2(x - 120, Data.GROUND - 190, 240, 300), false, c)
