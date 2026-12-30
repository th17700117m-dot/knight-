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
const GIANT := preload("res://art/giant_fall.png")  ## tools/gen_giant.py. 거인마다 앞으로, 뒤로 16칸씩
const GIANT_PACE := [[0.05, 0.06, 0.09, 0.07, 0.09, 0.07, 0.09, 0.07, 0.2, 0.13, 0.08, 0.055, 0.05, 0.06, 0.07, 9.0], [0.05, 0.05, 0.09, 0.07, 0.08, 0.07, 0.065, 0.06, 0.05, 0.045, 0.06, 0.07, 0.06, 0.07, 0.08, 9.0]]
const TOPPLE := 0.42  ## 덩치가 통째로 넘어가는 시간
const JUNK_TIME := 3.2
var cracks: Array = []  ## 내리찍힌 바닥의 금 {at, t}
var junk: Array = []  ## 부서진 차의 큰 조각


## 사거리 끝에서 힘이 빠진 총알이 식으며 바닥으로 떨어진다
func spent(at: Vector2, v: Vector2) -> void:
	var to := v.normalized()
	for i in 3:
		part(at - to * i * 2.0, to * (120.0 - 18.0 * i) + Vector2(0, 14.0), [Color("ffe2a0"), Color("d08a3c"), Color("7a4a26")][i], 1.0, 0.3 - 0.05 * i, {"grav": 460.0, "drag": 2.5})


func part(p: Vector2, v: Vector2, col: Color, size: float, life: float, opt := {}) -> void:
	if parts.size() >= MAX_PARTS:
		parts.pop_front()
	parts.append({"p": p, "v": v, "c": col, "s": size, "life": life, "max": life,
		"grav": opt.get("grav", 500.0), "stain": opt.get("stain", false),
		"look": randi() % 8, "soft": col.a < 0.95 or opt.get("grav", 500.0) <= 0.0 and size >= 3.0, "bounce": opt.get("bounce", false), "drag": opt.get("drag", 0.0), "floor": opt.get("floor", Data.GROUND + Data.DEPTH * 0.5)})


## 새 밤: 전날의 흔적을 모두 지운다
func reset() -> void:
	for list: Array in [parts, cuts, bursts, splats, strikes, goos, drips, quakes, heaves, puffs, stomps, gouges, stones, brands, frosts, flakes, stains, scorches, gashes, coils, balls, hits, lights, rings, nums, ghosts, corpses, arrows, pieces, cracks, junk, flashes, brass]:
		list.clear()
	aids.clear()
	shocks.clear()
	mends.clear()
	mend_t = 0.0
	flare = {}
	rays.clear()
	wounds.clear()
	jets.clear()
	bits.clear()
	marks.blood.clear()


func light(p: Vector2, r: float, col: Color, life: float) -> void:
	lights.append({"p": p, "r": r, "c": col, "life": life, "max": life})


func blood(at: Vector2, dir: Vector2, n: int, d: float) -> void:
	for i in n:
		var v := dir.rotated(randf_range(-0.6, 0.6)) * randf_range(50, 230) + Vector2(0, randf_range(-80, 5))
		bits.drop(at, v, [0, 0, 1, 1, 2].pick_random(), Data.GROUND + d)


## 맞은 자리에서 튀는 피. 한 순간에 맞은 산탄은 합쳐서 세기를 정한다
var wounds := {}  ## 이번 틱에 맞은 좀비 -> {at, dir, head, d, dmg}
var jets: Array[Dictionary] = []  ## 굵은 상처에서 몇 번 솟구치는 피 {z, off, dir, t, n}


func bleed(z: Zombie, at: Vector2, dir: Vector2, head: bool, dmg: float) -> void:
	if wounds.has(z):
		wounds[z].dmg += dmg
		wounds[z].head = wounds[z].head or head
	else:
		wounds[z] = {"at": at, "dir": dir, "head": head, "d": z.d, "dmg": dmg}


## 0 스친 상처: 방울 두셋. 1 뚜렷한 상처: 짧은 줄기와 방울. 2 큰 상처: 굵은 줄기, 살점, 바닥에 길게 뿌려진 피
static func wound_size(dmg: float) -> int:
	return 0 if dmg < Data.WOUNDS[0] else 1 if dmg < Data.WOUNDS[1] else 2


func _wounds(dt: float) -> void:
	for z: Zombie in wounds:
		var w: Dictionary = wounds[z]
		var side := 1 if w.dir.x >= 0.0 else -1
		var y: float = Data.GROUND + w.d
		match wound_size(w.dmg):
			0:
				for i in 3 if w.head else 2:
					bits.drop(w.at, w.dir.rotated(randf_range(-0.5, 0.5)) * randf_range(40, 120) + Vector2(0, randf_range(-50, 0)), 0, y)
			1:
				bits.spurt(w.at, 0 if w.head else 3, side)
				blood(w.at, w.dir, 6 if w.head else 5, w.d)
			2:
				bits.spurt(w.at, 0, side)
				bits.spurt(w.at + Vector2(side * 4.0, -3.0), 1 if w.head else 3, side)
				blood(w.at, w.dir, 9, w.d)
				for i in 5:  # 뒤쪽 바닥으로 길게 뿌려진다
					bits.drop(w.at, Vector2(side * randf_range(130, 310), randf_range(-90, 30)), 1 + i % 2, y)
				if z.type != "bird" and not (z.armored() and not w.head):
					for i in 2:
						bits.bit(["meat", "meat", "skin", "bone"].pick_random(), w.at, Vector2(side * randf_range(60, 190), randf_range(-170, -50)), y, Color.WHITE if i else Actors.SKIN[z.type])
				if jets.size() < 12 and not z.dead:
					jets.append({"z": z, "off": w.at - Vector2(z.x, z.y), "dir": side, "t": 0.0, "n": 0})
	wounds.clear()
	for j in jets:
		j.t += dt
		if j.n < 3 and j.t > [0.1, 0.26, 0.46][j.n]:  # 심장이 뛸 때마다 약해지며 솟는다
			var at: Vector2 = Vector2(j.z.x, j.z.y) + j.off
			for i in 4 - j.n:
				bits.drop(at, Vector2(-j.dir * randf_range(20, 70), -randf_range(60, 130) / (1.0 + j.n * 0.5)), 1 if i == 0 else 0, Data.GROUND + j.z.d)
			j.n += 1
	jets = jets.filter(func(j): return j.n < 3 and not j.z.dead)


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
	if not z.nails.is_empty():
		c.nails = z.nails.map(func(n): return [n[0].x / 14.0, lerpf(n[1], PI / 2.0, 0.6), n[2]])
	corpses.append(c)
	var s: Dictionary = Hitbox.SETS[z.sheet()]
	if z.is_boss():
		c.dir = dir
		c.h = z.tall
		c.lie = s.lie
		c.vx = 0.0
		c.thud = 0.32
		if s.has("die"):  # 죽는 동작이 따로 있는 보스
			c.erase("dir")
			c.seq = range(int(s.dies)).map(func(i): return [s.die + i, z.face])
			c.pace = 0.06 if z.sheet() == "boss10" else 0.075
			c.thud = c.pace * {"boss20": 22.0, "boss10": 35.0}.get(z.sheet(), 18.0)
	elif z.type == "bird":  # 구르며 떨어지거나, 한쪽 날개로 돌거나, 날던 힘으로 처박힌다
		var kind: int = _fresh([0, 1, 2] if absf(c.vx) + absf(z.speed) > 40.0 else [0, 1])
		c.beast = [BIRD_DEAD, z.row() * 3 + kind, 8, 6, Vector2(88, 88), Vector2(44, 50), 0.05]
		c.vy = [-70.0, -95.0, 10.0][kind]
		c.vx = [dir * randf_range(20.0, 70.0), dir * randf_range(8.0, 26.0), z.face * randf_range(110.0, 170.0)][kind]
		for i in 8:
			part(z.center(), Vector2(randf_range(-60, 60), randf_range(-70, 10)), Actors.CLOTH.bird, 2.0, randf_range(0.8, 1.6), {"grav": 60.0, "drag": 2.5})
	elif z.type == "brute":  # 비틀거리다 무릎을 꿇고 엎어진다. 머리를 맞고 죽으면 뒤로 나자빠진다
		c.vx = 0.0
		c.giant = z.row() * 2 + int(opt.get("head", false) and dir != z.face)
		c.thud = 0.0
		for i in 12 if int(c.giant) % 2 == 0 else 10:
			c.thud += GIANT_PACE[int(c.giant) % 2][i]
	elif z.big():
		c.vx = 0.0
		# 앞으로 통나무처럼 넘어간다
		c.fall = z.face
		c.h = z.tall
		c.lie = s.lie
		c.thud = TOPPLE
	elif z.type == "dog":  # 옆으로 미끄러지기, 앞으로 엎어지기, 뒤로 나자빠지기
		var kind: int = _fresh([2, 2, 0] if opt.has("boom") else [1, 1, 0] if dir == z.face or absf(z.x - z.leap_from.x) < 1.0 else [0, 1, 2])
		c.beast = [DOG_DEAD, z.row() * 3 + kind, 0, 12, Vector2(104, 64), Vector2(52, 50), 0.048]
		c.vx = [dir * randf_range(20.0, 45.0), z.face * randf_range(95.0, 135.0), dir * randf_range(60.0, 90.0)][kind]
		c.vy = [-40.0, -55.0, -120.0][kind]
	elif z.type == "monkey":  # 구르기, 무너지기, 뒤로 날아가기, 기다가 멎기
		var kind: String = _fresh(["thrown", "tumble", "thrown"] if opt.has("boom") else ["tumble", "slump", "drag"] if dir == z.face else ["slump", "thrown", "drag", "tumble"])
		var n: int = s.tumbles if kind == "tumble" else s.dies
		c.seq = range(n).map(func(i): return [s[kind] + i, z.face])
		c.pace = {"tumble": 0.034, "slump": 0.045, "thrown": 0.04, "drag": 0.075}[kind]
		c.vx = {"tumble": c.vx, "slump": 0.0, "thrown": dir * randf_range(60.0, 110.0), "drag": 0.0}[kind]
		c.vy = -90.0 if kind == "tumble" else -60.0 if kind == "thrown" else 0.0
	elif z.crawl:  # 고개를 들었다 떨구거나, 한 번 더 손을 뻗다가 멎는다
		c.vx = 0.0
		var up: Array = range(s.wind).map(func(i): return s.attack + i) if randf() < 0.5 else [s.fall + 10, s.fall + 9, s.fall + 8, s.fall + 8, s.fall + 8]
		var back := up.duplicate()
		back.reverse()
		c.seq = (up + back + [s.dead]).map(func(i): return [i, z.face])
		c.pace = 0.045
		if opt.has("boom"):
			c.seq = [[s.dead, z.face]]
			c.vx = dir * randf_range(40.0, 90.0)
			c.vy = -randf_range(60.0, 110.0)
	else:
		c.id = z.type + "_low"
		s = Hitbox.SETS[c.id]
		var blown: bool = opt.has("chain")
		var behind := dir == z.face
		var kind := _dying(z, opt, behind)
		if blown:
			c.vx = dir * randf_range(90.0, 190.0)
			c.vy = -randf_range(120.0, 210.0)
		if z.down > 0.0:
			kind = "still_front" if z.fall_dir == z.face else "still_back"
		var turned := -z.face
		match kind:
			"back": c.seq = range(s.backs).map(func(i): return [s.back + i, z.face])
			"fold": c.seq = range(s.backs).map(func(i): return [s.fold + i, z.face])
			"front": c.seq = range(s.falls).map(func(i): return [s.fall + i, z.face]) + [[s.dead, z.face]]
			"spin": c.seq = range(4).map(func(i): return [s.back + i, z.face]) + range(2).map(func(i): return [s.fold + i, turned]) + range(2, s.falls).map(func(i): return [s.fall + i, turned]) + [[s.dead, turned]]
			"still_front": c.seq = [[s.dead, z.face]]
			"still_back": c.seq = [[s.back + s.backs - 1, z.face]]
			_:  # 따로 구운 죽는 모습 (tools/deaths.py)
				c.id = z.type + "_die"
				var at: Array = Hitbox.SETS[c.id][kind]
				c.seq = range(int(at[1])).map(func(i): return [at[0] + i, turned if kind == "twist" and i > 3 else z.face])
				c.pace = DIE_PACE.get(kind, 0.038)
				match kind:
					"roll", "tumble", "dive":
						c.vx = (dir if kind == "roll" else z.face) * randf_range(85.0, 140.0) * (1.4 if blown else 1.0)
						c.vy = minf(c.vy, -60.0)
					"knees", "sit", "burn", "jolt", "snap": c.vx *= 0.3


const DIE_PACE := {"knees": 0.042, "sit": 0.044, "burn": 0.052, "jolt": 0.04, "snap": 0.04, "plank": 0.042}
const DOG_DEAD := preload("res://art/dog_dead.png")  ## tools/gen_dog.py. 개마다 세 줄, 열두 칸
const BIRD_DEAD := preload("res://art/bird_dead.png")  ## tools/gen_bird.py. 새마다 세 줄, 떨어지는 여덟 칸과 닿은 뒤 여섯 칸
var last_kinds := []


## 바로 앞에 나온 두 모습은 피해서 고른다. 여럿이 한꺼번에 죽어도 똑같이 쓰러지지 않는다
func _fresh(list: Array) -> Variant:
	var left := list.filter(func(k): return not last_kinds.has(k))
	var out: Variant = (left if not left.is_empty() else list).pick_random()
	last_kinds.append(out)
	if last_kinds.size() > 2:
		last_kinds.pop_front()
	return out


## 어디를 무엇에 맞아 죽었는지에 따라 쓰러지는 모습을 고른다. behind: 등 뒤에서 맞았다
func _dying(z: Zombie, opt: Dictionary, behind: bool) -> String:
	if z.arms < 2 or not Hitbox.SETS.has(z.type + "_die"):  # 팔을 잃은 몸은 원래 있던 네 가지로 쓰러진다
		return "fold" if opt.has("dot") else "front" if behind else _fresh(["back", "fold", "spin"])
	var how: String = opt.get("how", "")
	if opt.has("chain") or opt.has("boom"):
		return _fresh(["front", "tumble", "dive"] if behind else ["flip", "roll", "flip", "back"])
	if how == "zap" or z.zap_t > 0.0 and not opt.has("dot"):
		return _fresh(["jolt", "jolt", "snap"])
	if opt.has("flame") or opt.has("dot") and z.burn > 0.0:
		return _fresh(["burn", "burn", "knees"])
	if opt.has("dot"):
		return _fresh(["knees", "sit", "fold"])
	if opt.get("head", false):
		return _fresh(["plank", "front", "snap"] if behind else ["snap", "snap", "plank", "back", "spin"])
	if opt.get("part", "") == "legs":
		return _fresh(["dive", "front", "dive"])
	if how == "blunt" or absf(z.knock) > 230.0:
		return _fresh(["dive", "front", "tumble"] if behind else ["roll", "sit", "back", "twist"])
	if how == "blade":
		return _fresh(["front", "twist", "plank"] if behind else ["twist", "spin", "knees", "twist"])
	if z.type == "runner" and absf(z.speed) > 0.0 and randf() < 0.45:  # 달리던 힘으로 구른다
		return _fresh(["tumble", "dive"])
	return _fresh(["front", "dive", "plank", "knees"] if behind else ["knees", "sit", "back", "fold", "spin", "twist"])


## 군체 좀비가 분열하기 전에 죽는다: 엉킨 몸이 찢어지며 엉켜 있던 사람들로 풀리고, 조금씩 늦게 하나씩 쓰러진다. 모두 이미 죽은 몸이다
func unravel(z: Zombie, opt := {}) -> void:
	var dir := 1.0 if opt.get("dir", Vector2.RIGHT).x >= 0.0 else -1.0
	var all := z.members()
	var n := all.size()
	var at := z.center()
	unseam(z)
	for i in 2:
		bits.spurt(at + Vector2(0, -8 + 16 * i), 2, 1 if i == 0 else -1, 1)
	for i in n:
		var one := Zombie.make("walker", z.x + (i - (n - 1) / 2.0) * 9.0, g.night)
		one.wear(all[i])
		one.d = clampf(z.d + [0.0, 9.0, -9.0, 15.0, -15.0][i], 0.0, Data.DEPTH)
		one.face = z.face if i % 3 != 2 else -z.face
		corpse(one, {"dir": Vector2(dir if i % 2 == 0 else -dir, 0)})
		var c: Dictionary = corpses[-1]
		c.vx = (i - (n - 1) / 2.0) * 58.0 + dir * 34.0
		c.vy = -randf_range(40.0, 95.0)
		c.wait = 0.16 + 0.13 * i  # 비틀거리며 서 있다가 차례로 넘어진다
		c.rise = [one.sheet(), int(Hitbox.SETS[one.sheet()].get("hurt", 0))]
		blood(at, Vector2(signf(c.vx), -0.3), 5, one.d)


## 군체의 이음매가 찢어진다: 엉켜 있던 살과 창자가 양옆으로 튀고 바닥에 핏물이 번진다. 다치게 하지는 않는다
func unseam(z: Zombie) -> void:
	var at := z.center()
	var floor_y := Data.GROUND + z.d
	bits.spurt(at, 2, 1, 1)
	bits.spurt(at, 2, -1, 1)
	for i in 26:
		var a := randf() * TAU
		bits.drop(at + Vector2(cos(a), sin(a)) * 12.0, Vector2(cos(a), sin(a) * 0.7 - 0.35) * randf_range(50.0, 210.0), [0, 1, 1, 2].pick_random(), floor_y)
	meat(at, Vector2(0.0, -120.0), z.d, 11)
	for i in 9:
		_stain(Vector2(at.x + randf_range(-34.0, 34.0), floor_y + randf_range(-6.0, 6.0)), Color(0.32, 0.03, 0.05, 0.7), Vector2(randf_range(5, 18), randf_range(2, 5)))


## 살점과 뼛조각. v 쪽으로 흩어진다
func meat(at: Vector2, v: Vector2, d: float, n: int) -> void:
	for i in n:
		bits.bit(["meat", "meat", "bone", "skin", "cloth"][i % 5], at + Vector2(randf_range(-8, 8), randf_range(-14, 14)), v + Vector2(randf_range(-110.0, 110.0), randf_range(-140.0, 20.0)), Data.GROUND + d,
			[Color.WHITE, Color.WHITE, Color.WHITE, Color("d0a088"), Color("7a6a60")][i % 5])


## 폭발 좀비가 터진다: 불꽃 없이 검붉은 피와 살점이 사방으로 튄다
func burst(at: Vector2, r: float) -> void:
	var floor_y := Data.GROUND + at.y
	var mid := Vector2(at.x, floor_y - 26.0)
	var small := r < 50.0
	bursts.append({"at": mid.round(), "t": 0.0, "look": randi() % 2, "flip": [-1, 1].pick_random(), "small": small})
	if splats.size() >= 14:
		splats.pop_front()
	splats.append({"at": Vector2(at.x, floor_y).round(), "t": 0.0, "look": randi() % 3, "flip": [-1, 1].pick_random(), "small": small})
	for i in int(r * 0.7):
		var a := randf() * TAU
		bits.drop(mid, Vector2(cos(a), sin(a) * 0.75 - 0.3) * randf_range(60.0, r * 4.5), [0, 1, 1, 2, 2].pick_random(), floor_y)
	for i in int(r * 0.3):  # 살점과 뼛조각은 바닥에 튕겨 남는다
		bits.bit(["meat", "meat", "bone", "cloth", "skin"][i % 5], mid, Vector2(randf_range(-1.0, 1.0) * r * 3.4, randf_range(-310.0, -80.0)), floor_y, [Color.WHITE, Color.WHITE, Color.WHITE, Color("b08a70"), Color("d0a088")][i % 5])


const BURST := preload("res://art/burst.png")  ## tools/gen_burst.py
const BURST_PACE := 0.05
const SPLAT_TIME := 20.0
var bursts: Array[Dictionary] = []  ## 부푼 몸이 터지는 그림
var splats: Array[Dictionary] = []  ## 터진 자리의 얼룩


func _draw_bursts() -> void:
	for b in bursts:
		draw_set_transform(b.at, 0.0, Vector2(b.flip, 1))
		draw_texture_rect_region(BURST, Rect2(-88, -92, 176, 144), Rect2(mini(11, int(b.t / BURST_PACE)) * 176, (b.look + (2 if b.small else 0)) * 144, 176, 144))
	draw_set_transform(Vector2.ZERO)


## 바닥에 깔린다. 튀는 순간 가운데서 번져 나가고, 마르며 옅어진다
func _draw_splats() -> void:
	for b in splats:
		if b.t < b.get("late", 0.0):
			continue
		var step := mini(2 if b.small else 3, int((b.t - b.get("late", 0.0)) / b.get("slow", 0.16) * 4.0))
		ground.draw_set_transform(b.at, 0.0, Vector2(b.flip, 1))
		var dry := clampf(b.t / 6.0, 0.0, 1.0)
		ground.draw_texture_rect_region(BURST, Rect2(-88, -36, 176, 72), Rect2((b.look * 4 + step) * 176, 576, 176, 72), Color(1.0 - 0.3 * dry, 1.0 - 0.35 * dry, 1.0 - 0.3 * dry, clampf((SPLAT_TIME - b.t) / 5.0, 0.0, 1.0)))
	ground.draw_set_transform(Vector2.ZERO)


func gore_player(p: Player) -> void:
	var at := p.pivot() + Vector2(0, 8)
	bits.spurt(at, 1, -p.face, 1)
	blood(at, Vector2(-p.face, -0.7).normalized(), 9, p.d)
	if splats.size() >= 14:
		splats.pop_front()
	splats.append({"at": Vector2(p.x + p.face * 4.0, Data.GROUND + p.d + 1.0).round(), "t": 0.0, "late": 1.9, "slow": 2.4, "look": randi() % 3, "flip": p.face, "small": true})


## 총에서 떨어져 바닥을 구르는 탄창이나 큰 탄피
func litter(kind: String, at: Vector2, d: float, v: Vector2, face: int) -> void:
	var heavy := Data.HEAVY.has(kind)
	_piece({"drop": Hitbox.DROPS.find(kind), "x": at.x, "y": at.y - d, "d": d, "rot": randf_range(-0.5, 0.5), "face": face, "rest": 3.5 if heavy else 1.5, "heavy": heavy}, Vector2.ZERO)
	pieces[-1].v = v
	pieces[-1].spin = signf(v.x + 0.01) * randf_range(4.0, 8.0) * (0.5 if heavy else 1.6)
	if kind.begins_with("cell"):  # 다 쓴 전지는 떨어지며 불꽃을 튀긴다
		pieces[-1].live = 1.4


## 빈 탄피가 튀어나온다. 종류와 크기는 실제 탄을 따른다 (tools/gen_case.py)
func casing(at: Vector2, face: int, weapon: String, floor_y: float) -> void:
	if not Data.ROUNDS.has(weapon):
		return
	for kind: int in Data.ROUNDS[weapon]:
		var heft: float = Data.HEFT[kind]
		if brass.size() >= MAX_BRASS:
			brass.pop_front()
		# 총 뒤쪽 위로 튀어 어깨 너머로 떨어지고, 인물보다 먼저 그려 몸 뒤로 지나간다
		brass.append({"p": at, "v": Vector2(-face * randf_range(34, 105) * (1.12 - heft * 0.3), -randf_range(118, 178) * (1.08 - heft * 0.22)), "turn": randf() * 16.0, "spin": randf_range(20.0, 42.0) * -face * (1.1 - heft * 0.55),
			"roll": randf() * 6.0, "tip": randf_range(5.0, 13.0), "floor": floor_y + randf_range(-5, 7), "kind": kind, "t": 0.0, "hits": 0})


## 총구 화염. 번지는 빛 없이 도트 불꽃만 두 장면 번쩍인다. 정전인 밤에만 둘레가 비친다
func muzzle(at: Vector2, angle: float, power: float) -> void:
	if g.event == "dark":
		light(at, 34.0 + power * 7.0, Color(1.0, 0.75, 0.35, 0.75), 0.06)
	flashes.append({"p": at, "a": angle, "size": 0 if power < 2.5 else 1 if power < 6.0 else 2, "look": randi() % 4, "t": 0.0})
	if power >= 2.5:
		for i in int(1 + power * 0.4):
			part(at, Vector2.from_angle(angle + randf_range(-0.35, 0.35)) * randf_range(120, 260), Color("ffd050"), 1.0, 0.1, {"grav": 0.0})


## 테슬라 건의 총구: 화염 대신 코일 사이로 전기가 튄다
func coil(at: Vector2, angle: float, wide: float) -> void:
	if g.event == "dark":
		light(at, 40.0, Color(0.45, 0.75, 1.0, 0.75), 0.06)
	coils.append({"p": at, "a": angle, "wide": wide, "t": 0.0, "seed": randi() % 9999})


## 톱날이 닿은 자리. dir: 톱날 방향. 살이면 피와 살점이 날을 따라 이어서 뿜고, 쇠면 불꽃이 튄다
func sawed(at: Vector2, dir: Vector2, metal: bool, rough: bool) -> void:
	if metal:
		for i in (12 if rough else 8):
			part(at, (dir.rotated(randf_range(-0.5, 0.2)) * -1.0 if i % 3 == 0 else dir.rotated(randf_range(-0.9, 0.1))) * randf_range(90, 260), [Color("fff6c8"), Color("ffc040"), Color("ff7a20")][i % 3], 1.0, randf_range(0.12, 0.32), {"grav": 380.0})
		return
	for i in (13 if rough else 8):
		var way := dir.rotated(randf_range(-0.75, -0.15))
		part(at + dir * randf_range(-6, 4), way * randf_range(70, 230), [Color("c81c24"), Color("8a0c14"), Color("e8483c"), Color("5c0a12")][i % 4], [1.0, 2.0, 1.0, 3.0][i % 4], randf_range(0.25, 0.55), {"grav": 460.0})


## 방패가 몸에 부딪힌 자리: 각진 불꽃과 쇳조각
func clash(at: Vector2, face: int) -> void:
	hits.append({"p": at, "t": 0.0, "look": randi() % 2, "face": face})
	for i in 14:
		part(at + Vector2(0, randf_range(-12, 12)), Vector2(face * randf_range(40, 240), randf_range(-170, 60)), [Color("ffffff"), Color("ffd070"), Color("ff9a30"), Color("9aa6bc")][i % 4], 2.0 if i % 3 == 0 else 1.0, randf_range(0.16, 0.42), {"grav": 460.0})


## 섬광탄이 터진다
func dazzle(at: Vector2, r: float) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y)
	light(p - Vector2(0, 20), r * 2.0, Color(1.0, 1.0, 0.95, 0.8), 0.2)
	hits.append({"p": p - Vector2(0, 16), "t": 0.0, "flash": true})
	ring(p, r, Color("f6f4e4"), true)
	for i in 30:
		part(p - Vector2(0, 14), Vector2.from_angle(randf() * TAU) * randf_range(90, 330), [Color("ffffff"), Color("f2f0d8"), Color("c0ccd4")][i % 3], [1.0, 1.0, 2.0][i % 3], randf_range(0.2, 0.55), {"grav": 260.0, "drag": 2.0})
	for i in 7:
		puffs.append({"p": p + Vector2(randf_range(-10, 10), randf_range(-4, 4)), "v": Vector2(randf_range(-60, 60), randf_range(-16, 6)), "t": -0.08, "life": randf_range(0.6, 1.1), "r": 6.0, "c": Color(1.5, 1.6, 1.8)})


const CLASH_TIME := Spray.STAR_TIME
var hits: Array[Dictionary] = []


func _draw_clash() -> void:
	for h in hits:
		if h.has("flash"):
			Spray.flare(self, h.p, h.t / CLASH_TIME)
		elif h.has("a"):
			Spray.crush(self, h.p, h.t / CLASH_TIME, h.look, h.a)
		else:
			Spray.star(self, h.p, h.t / CLASH_TIME, h.look, h.face)


## 번개가 끝난 자리에서 흩어지는 전기
func zap_end(at: Vector2, big := false) -> void:
	if big:  # 맞은 자리에서 사방으로 튀고 바닥을 타고 흐른다
		for i in 7:
			var out := Vector2.from_angle(i * TAU / 7.0 + randf_range(-0.3, 0.3))
			g.zap(at, at + out * randf_range(14.0, 34.0), 1.4, randf_range(0.0, 0.06), 0.16)
		var low := Vector2(at.x, maxf(at.y, Data.GROUND + g.player.d - 2.0))
		for side in [-1.0, 1.0]:
			g.zap(low, low + Vector2(side * randf_range(40.0, 66.0), randf_range(-2.0, 5.0)), 1.6, 0.03, 0.24)
		for i in 14:
			part(at, Vector2.from_angle(randf() * TAU) * randf_range(60, 220), [Bolt.HOT, Bolt.SKY][i % 2], 1.0, randf_range(0.12, 0.35), {"grav": 260.0})
	for i in 5:
		part(at, Vector2(randf_range(-90, 90), randf_range(-120, 30)), [Bolt.HOT, Bolt.SKY, Bolt.BLUE][i % 3], 1.0, randf_range(0.12, 0.28), {"grav": 220.0})


const COIL_TIME := 0.09
var coils: Array[Dictionary] = []


## 번개, 코일의 전기, 감전된 몸
func _draw_bolts() -> void:
	for z: Zombie in g.zombies:
		if z.zap_t > 0.0:
			Bolt.crackle(self, z.part_rect("body").grow(4.0), 2 if not z.big() else 4, z.get_instance_id() % 9973, z.zap_t)
	for b in g.beams:
		if b.has("arc") and b.life <= b.show:
			Bolt.draw(self, b.a, b.b, b.wide, b.seed, b.show - b.life, b.life / b.show)
	for f in coils:
		var back := Vector2.from_angle(f.a)
		Bolt.crackle(self, Rect2(f.p - back * 8.0 - Vector2(7, 6), Vector2(14, 12)), 2 + int(f.wide / 2.0), f.seed, f.t)


const FLASH := preload("res://art/muzzle.png")  ## tools/gen_muzzle.py
const FLASH_TIME := 0.05
const MAX_BRASS := 90
const BRASS_TIME := 6.0
var flashes: Array[Dictionary] = []
var brass: Array[Dictionary] = []


func _brass(dt: float) -> void:
	for f in flashes:
		f.t += dt
	flashes = flashes.filter(func(f): return f.t < FLASH_TIME)
	for f in coils:
		f.t += dt
	coils = coils.filter(func(f): return f.t < COIL_TIME)
	for h in hits:
		h.t += dt
	for s in strikes:
		s.t += dt
	strikes = strikes.filter(func(s): return s.t < Status.STRIKE)
	hits = hits.filter(func(h): return h.t < CLASH_TIME)
	for b in balls:
		b.t += dt
	balls = balls.filter(func(b): return b.t < BALL_TIME)
	for c in brass:
		c.t += dt
		if c.hits > 2:
			if absf(c.v.x) > 3.0:  # 누운 채 조금 구르다 멈춘다
				c.p.x += c.v.x * dt
				c.v.x *= exp(-3.6 * dt)
			continue
		c.v.y += 600.0 * dt
		c.p += c.v * dt
		c.turn += c.spin * dt
		c.roll += c.tip * dt
		if c.p.y >= c.floor and c.v.y > 0.0:
			c.p.y = c.floor
			c.hits += 1
			var heft: float = Data.HEFT[c.kind]
			if c.hits < 3 and Data.TINKS[c.kind] != "":
				Sfx.play(Data.TINKS[c.kind], 1.0 if c.hits == 1 else 0.5, 0.1)
			c.v = Vector2(c.v.x * 0.62, -c.v.y * (0.4 - heft * 0.1))
			c.spin *= -0.7 if randf() < 0.4 else 0.8
			if c.hits > 2 or c.v.y > -26.0:
				c.hits = 3
				c.turn = [0.0, 1.0, 15.0, 8.0, 7.0, 9.0].pick_random()  # 누워서 멈춘다
				c.roll = 0.0
	brass = brass.filter(func(c): return c.t < BRASS_TIME)


const CASE := preload("res://art/casing.png")
const TIPS := [0, 1, 2, 2, 1, 0]  ## 앞뒤로 뒤집히며 보이는 기울기


func _draw_brass() -> void:
	for c in brass:
		if BRASS_TIME - c.t < 0.6 and int(c.t * 16.0) % 2:
			continue
		var dim := 0.72 if c.hits > 2 else 1.0
		var tilt: int = TIPS[posmod(int(c.roll), 6)]
		var at: Vector2 = (c.p - Vector2(8, 9)).round()
		if c.hits > 2 and Data.HEFT[c.kind] > 0.3:
			ground.draw_rect(Rect2(at.x + 5, roundf(c.p.y) + 1, 7, 1), Color(0, 0, 0, 0.4))
		ground.draw_texture_rect_region(CASE, Rect2(at, Vector2(16, 16)), Rect2((tilt * 16 + posmod(int(c.turn), 16)) * 16, c.kind * 16, 16, 16), Color(dim, dim, dim))


var strikes: Array[Dictionary] = []  ## 속성탄이 박힌 순간 {p, a, k, t}


## 속성탄이 살에 박혔다: 가장 나중에 얻은 것은 크게, 나머지는 부스러기만 튄다
func element(z: Zombie, at: Vector2, angle: float) -> void:
	var lead := Status.main(g)
	if lead == "":
		return
	if strikes.size() < Status.MAX_HITS and lead != "shock":
		strikes.append({"p": at, "a": angle, "k": Status.KINDS.find(lead), "t": 0.0})
	elif lead == "shock":
		zap_end(at)
	for id: String in Status.KINDS:
		if id != lead and g.perk(id) > 0.0 and parts.size() < MAX_PARTS - 80:
			var c: Array = {"fire": [Color("ff8a24"), Color("ffce54")], "cold": [Color("c6e8f6"), Color("8ec4e0")], "poison": [Color("a4dc24"), Color("5e9c14")], "bleed": [Color("ac262a"), Color("80161e")], "shock": [Color("9fe4ff"), Color("ffffff")]}[id]
			for i in 3:
				part(at, Vector2.from_angle(angle + randf_range(-1.1, 1.1)) * randf_range(30, 130), c[i % 2], 1.0, randf_range(0.2, 0.5), {"grav": -40.0 if id == "fire" else 340.0})


## 몸에 낀 서리가 깨져 떨어진다
func thaw(z: Zombie) -> void:
	for r in z.parts():
		for i in 7:
			var at: Vector2 = r.position + Vector2(randf(), randf()) * r.size
			part(at, Vector2(randf_range(-46, 46), randf_range(-70, 10)), [Color("f6fdff"), Color("c6e8f6"), Color("8ec4e0"), Color("588cb2")][i % 4], [2.0, 1.0, 1.0][i % 3], randf_range(0.5, 1.0), {"grav": 420.0, "bounce": true, "floor": Data.GROUND + z.d + randf_range(-3, 3)})


func _draw_strikes() -> void:
	for s in strikes:
		var left := cos(s.a) < 0.0
		draw_set_transform(s.p.round(), 0.0, Vector2(-1 if left else 1, 1))
		draw_texture_rect_region(Status.SHEET, Rect2(-14, -20, 40, 40), Rect2(int(s.t / Status.STRIKE * 7.0) * 40, 60 + s.k * 40, 40, 40))
	draw_set_transform(Vector2.ZERO)


func _draw_flashes() -> void:
	for f in flashes:
		draw_set_transform(f.p, f.a, Vector2(1, -1 if f.look > 1 and cos(f.a) < 0.0 else 1))
		draw_texture_rect_region(FLASH, Rect2(-4, -16, 48, 32), Rect2((f.look * 2 + int(f.t > 0.022)) * 48, f.size * 32, 48, 32))
	draw_set_transform(Vector2.ZERO)


## 총알. 앞은 밝고 뒤로 가늘어진다. row 0 보통, 1 불, 2 전기, 3 슬러그, 4 대물
func _tracer(b: Dictionary, row: int) -> void:
	if row == 0 and int(b.get("round", 0)) >= 0:  # 구경마다 길이와 굵기, 색이 다르다
		var tail := clampf(b.o.distance_to(b.p) + 4.0, 5.0, 40.0)
		draw_set_transform(b.p, b.v.angle())
		draw_texture_rect_region(CASE, Rect2(-tail, -4, tail + 4.0, 8), Rect2(46.0 - tail, 160 + int(b.get("round", 0)) * 8, tail + 4.0, 8))
		draw_set_transform(Vector2.ZERO)
		return
	var long := clampf(b.o.distance_to(b.p) + 4.0, 6.0, 28.0)
	draw_set_transform(b.p, b.v.angle())
	draw_texture_rect_region(FLASH, Rect2(-long, -4, long + 4.0, 8), Rect2(28.0 - long, 128 + row * 8, long + 4.0, 8))
	draw_set_transform(Vector2.ZERO)


## 슬러그 샷건의 가운데 납탄. 산탄보다 앞서 맨 위에 그린다
func _draw_slug(b: Dictionary) -> void:
	var past: float = b.from.distance_to(b.p)
	Spray.tail(self, Spray.SLUG, b.p + b.v.normalized() * minf(past, 7.0), b.v.angle(), 9.0, past - 8.0, g.time_played)
	thing([10, 13, 14][posmod(int(past / 14.0), 3)], b.p + b.v.normalized() * minf(past, 7.0), b.v.angle())


const THINGS := preload("res://art/things.png")  ## tools/gen_things.py. 물건마다 16방향
const NADES := {"fire": 1, "decoy": 2, "ice": 3, "flash": 4, "bird": 12}


## 던진 물건이나 탄두 하나. 돌아가는 각도를 16방향으로 끊어 도트가 흐트러지지 않는다
func thing(row: int, at: Vector2, angle: float, on: CanvasItem = self) -> void:
	on.draw_texture_rect_region(THINGS, Rect2(at.round() - Vector2(24, 24), Vector2(48, 48)), Rect2(posmod(roundi(-angle / TAU * 16.0), 16) * 48, row * 48, 48, 48))


## 날아가는 탄두. 불꽃과 한 줄로 이어지게 나아가는 각도 그대로 돌린다
func _shot(row: int, at: Vector2, angle: float) -> void:
	draw_set_transform(at.round(), angle, Vector2(1.0, -1.0 if cos(angle) < 0.0 else 1.0))
	draw_texture_rect_region(THINGS, Rect2(-24, -24, 48, 48), Rect2(0, row * 48, 48, 48))
	draw_set_transform(Vector2.ZERO)


const HALF := preload("res://art/half.png")  ## tools/gen_half.py


## 날아가는 메스와 끊어진 바람 자국
func _scalpel(s: Dictionary) -> void:
	var dir: Vector2 = s.v.normalized()
	Spray.tail(self, Spray.SCALPEL, s.p.round(), dir.angle(), 9.0, s.o.distance_to(s.p) - 9.0, g.time_played)
	draw_texture_rect_region(HALF, Rect2(s.p.round() - Vector2(12, 12), Vector2(24, 24)), Rect2(posmod(roundi(dir.angle() / TAU * 16.0), 16) * 24, 0, 24, 24))


## 약병이 깨진다: 유리 조각과 튀는 약
func glass(at: Vector2) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y)
	for i in 16:
		part(p + Vector2(randf_range(-4, 4), -3), Vector2(randf_range(-120, 120), randf_range(-170, -40)), [Color("e8b878"), Color("b87838"), Color("c8d4d8"), Color("7a4a26")][i % 4], 1.0 + float(i % 5 == 0), randf_range(0.35, 0.8), {"grav": 520.0, "bounce": true, "floor": p.y + randf_range(-5, 7)})


## 녹슨 빛 안개: 덩이마다 때를 달리해 피었다 진다. 몸을 반쯤 가린다
func _draw_mists() -> void:
	for m in g.mists:
		for i in 9:
			var life := 1.25 + 0.13 * (i * 5 % 4)
			var t := fmod(m.t + life - 0.11 * i, life)
			var born: float = m.t - t
			if m.t < 0.11 * i or born > Data.MIST_TIME - life * 0.8:
				continue
			var n := int(born / life) * 3 + i
			var a := float(n * 97 % 360) / 360.0 * TAU
			var far := Data.MIST_R * (0.25 + 0.6 * float(n * 53 % 100) / 100.0)
			var at := Vector2(m.at.x + cos(a) * far + t * 5.0 * (1 if n % 2 else -1), Data.GROUND + m.at.y + sin(a) * far * 0.36)
			draw_texture_rect_region(HALF, Rect2(at.round() - Vector2(24, 28), Vector2(48, 40)), Rect2(mini(7, int(t / life * 8.0)) * 48, 48 + (n + m.look) % 4 * 40, 48, 40))


## 탄두 뒤로 피어 흩어지는 연기 덩이. 분사구가 지나온 자리에 그대로 남아서 꺾어 날아도 길을 따라 이어진다. back: 분사구까지
func _wake(b: Dictionary, c: Color, back: float, n: int) -> void:
	const STEP := 7.0
	var way: Array = b.get_or_add("way", [])
	var dir: Vector2 = b.v.normalized()
	var tip: Vector2 = b.p - dir * minf(back, b.from.distance_to(b.p))
	if way.is_empty():
		way.append(b.from)
	while (way[-1] as Vector2).distance_to(tip) >= STEP and (tip - way[-1]).dot(dir) > 0.0:
		way.append(way[-1] + ((tip - way[-1]) as Vector2).normalized() * STEP)
	n = int(n * 7.0 / STEP)
	var lead: float = (way[-1] as Vector2).distance_to(tip)
	for i in range(maxi(1, way.size() - n), way.size()):
		var k := (lead + (way.size() - 1 - i) * STEP) / (n * STEP)
		var side := (way[i] - way[i - 1] as Vector2).normalized().orthogonal() * (posmod(i * 37, 5) - 2.0) * k * 1.8
		_cloud(self, way[i] + side - Vector2(0, k * k * 6.0), posmod(i, 4), mini(7, int(k * 7.6)), Color(c, 1.0))


## 흙먼지와 연기 덩이 한 칸. k: 0 막 생김 ~ 7 거의 흩어짐
func _cloud(on: CanvasItem, at: Vector2, look: int, k: int, c := Color.WHITE) -> void:
	on.draw_texture_rect_region(THINGS, Rect2(at.round() - Vector2(20, 21), Vector2(40, 32)), Rect2(k * 40, 720 + look * 32, 40, 32), c)


## 추진 불꽃
func _exhaust(b: Dictionary, back: float, ice: bool) -> void:
	Spray.tail(self, Spray.THRUST_ICE if ice else Spray.THRUST, b.p.round(), b.v.angle(), back - 1.0, 64.0, g.time_played)


## 그 둘레의 작은 산탄
func _draw_pellet(b: Dictionary) -> void:
	Spray.tail(self, Spray.PELLET, b.p, b.v.angle(), 1.0, b.from.distance_to(b.p), g.time_played + b.p.y)
	draw_set_transform(b.p, b.v.angle())
	draw_rect(Rect2(-2, -1.5, 3, 3), Color("0e0c14"))
	draw_rect(Rect2(-1, -1, 2, 2), Color("8a7a68"))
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
	if g.event == "dark":
		light(at, 26.0, Color(1.0, 0.45, 0.1, 0.35), 0.2)


const CUT_TIME := 0.16
const CUT := [Color("3c4454"), Color("7486a0"), Color("c4d0e0"), Color("ffffff")]
var cuts: Array[Dictionary] = []  ## 날아간 칼날이 살을 가른 초승달 {at, face, r, tilt, t, n}


func slash(at: Vector2, face: int, r: float) -> void:
	cuts.append({"at": at, "face": face, "r": r, "tilt": randf_range(-0.45, 0.45), "t": 0.0, "n": randi() % 6})


func _draw_cuts() -> void:
	for s in cuts:
		var k: float = s.t / CUT_TIME
		var outer := PackedVector2Array()
		var inner := PackedVector2Array()
		var hidden := []
		var first := lerpf(-1.5, 0.3, clampf(k * 2.2 - 1.0, 0.0, 1.0))
		var last := lerpf(-0.7, 1.3, clampf(k * 2.6, 0.0, 1.0))
		for i in 25:
			var q := i / 24.0
			var a := lerpf(first, last, q)
			var way := Vector2(cos(a), sin(a) * 0.82)
			outer.append(way * s.r)
			inner.append(way * s.r * (1.0 - 0.36 * sin(minf(1.0, q * 1.1) * PI * 0.7)))
			hidden.append(false)
		draw_set_transform(s.at.round() - Vector2(s.face * s.r * 0.55, 0).rotated(s.tilt), s.tilt, Vector2(s.face, 1))
		Swath.draw(self, "cut%d" % s.n, int(k * 9.0) + s.n * 100, outer, inner, hidden, CUT, 0.8, clampf(k * 1.6 - 0.6, 0.0, 1.0))
	draw_set_transform(Vector2.ZERO)


const BLUE := [Color("f0fcff"), Color("6ac8ff"), Color("2c62e8")]
const ACID := [Color("9658ba"), Color("622e84"), Color("3a1a52")]
const ACID_LINE := Color("14091c")
const ACID_SHINE := Color("dec4ec")


const GOO := preload("res://art/acid.png")  ## tools/gen_acid.py
const POOL_TIME := 3.4
var goos: Array[Dictionary] = []  ## 바닥에 터진 산성 침 {at, t, look, pool}
var slime_t := 0.0  ## 주인공 옷에 묻은 침이 남은 시간


## 산성 침이 바닥에 터진다. 왕관처럼 튀고, 웅덩이가 남아 거품을 내다가 마른다
func acid(at: Vector2) -> void:
	if goos.size() >= 12:
		goos.pop_front()
	goos.append({"at": Vector2(at.x, Data.GROUND + at.y).round(), "t": 0.0, "look": randi() % 6, "pool": true})


## 앞으로 뱉는 순간 입에서 튀는 침
func spew(at: Vector2, v: Vector2) -> void:
	for i in 9:
		_drop(at, v.normalized().rotated(randf_range(-0.45, 0.45)) * randf_range(60, 200), randf_range(0.8, 1.8))


## 침방울 하나. 빠를수록 길게 늘어진다
func _drop(at: Vector2, v: Vector2, r: float, floor_y := INF) -> void:
	if drips.size() >= 160:
		drips.pop_front()
	drips.append({"p": at, "v": v, "r": r, "t": 0.0, "life": randf_range(0.3, 0.6), "floor": floor_y})


var drips: Array[Dictionary] = []


func _goos(dt: float) -> void:
	for q in goos:
		q.t += dt
		if q.pool and q.t < POOL_TIME * 0.75 and randf() < dt * 7.0:  # 바닥이 녹으며 오르는 김
			marks._puff(q.at + Vector2(randf_range(-28, 28), randf_range(-9, 7)), Vector2(randf_range(-5, 5), randf_range(-24, -12)), Color(0.5, 0.4, 0.58, 0.55), randf_range(1.2, 2.6), randf_range(0.6, 1.1))
	goos = goos.filter(func(q): return q.t < (POOL_TIME if q.pool else 0.45))
	for q in drips:
		q.t += dt
		q.v.y += 520.0 * dt
		q.p += q.v * dt
		if q.p.y > q.floor:
			q.t = 9.0
	drips = drips.filter(func(q): return q.t < q.life)
	if slime_t > 0.0:
		slime_t -= dt
		var p := g.player
		if randf() < dt * 14.0:
			_drop(Vector2(p.x + randf_range(-6, 6), p.y + p.d - randf_range(16, 44)), Vector2(0, 10), randf_range(0.7, 1.2), p.y + p.d)
		if randf() < dt * 8.0:
			part(Vector2(p.x + randf_range(-7, 7), p.y + p.d - randf_range(24, 48)), Vector2(randf_range(-5, 5), -20.0), Color(0.78, 0.66, 0.9, 0.45), 1.0, 0.7, {"grav": -8.0})


## 바닥에 깔린 웅덩이
func _draw_pools() -> void:
	for q in goos:
		if q.pool and q.t > 0.06:
			var k: float = (q.t - 0.06) / (POOL_TIME - 0.06)
			var step := 0 if q.t < 0.12 else 1 + int(q.t * 5.0) % 4 if k < 0.62 else 5 + mini(2, int((k - 0.62) / 0.127))
			ground.draw_texture_rect_region(GOO, Rect2(q.at - Vector2(48, 22), Vector2(96, 44)), Rect2(step * 96, 160 + q.look % 3 * 44, 96, 44))


func _draw_goo() -> void:
	for q in goos:
		var n := int(q.t / 0.042)
		if n < 10:
			draw_texture_rect_region(GOO, Rect2(q.at - Vector2(64, 60), Vector2(128, 80)), Rect2(n * 128, q.look % 2 * 80, 128, 80))
	for q in drips:
		_bead(q.p, q.v, q.r * (1.0 - 0.4 * q.t / q.life))
	for a in g.acids:
		var p := g.acid_at(a)
		if p.y > -400.0:
			_glob(p, (Vector2.UP if a.t < 0.4 else Vector2.DOWN).angle(), a.t)
	for s in g.spits:
		draw_rect(Rect2(roundf(s.p.x) - 4, roundf(Data.GROUND + s.d) - 1, 8, 2), Color(0, 0, 0, 0.4))
		_jet(s)
	if slime_t > 0.0:  # 옷에 묻어 흘러내리는 침
		var p := g.player
		for i in 5:
			var low := fmod(i * 7.3 + (1.4 - slime_t) * 9.0, 16.0)
			_bead(Vector2(p.x + [-5, 2, 5, -2, 0][i], p.y + p.d - 46.0 + [0, 4, 9, 12, 2][i] + low), Vector2(0, 60), 1.4 * minf(1.0, slime_t * 2.0))


func _bead(p: Vector2, v: Vector2, r: float) -> void:
	var dir := v.normalized() if v != Vector2.ZERO else Vector2.DOWN
	var long := 1.0 + minf(2.4, v.length() / 90.0)
	_tear(p, dir, r, long)


## 앞은 둥글고 뒤로 갈수록 뾰족한 방울을 도트로 찍는다. 어두운 테, 몸, 윗면의 빛 세 겹이다
func _tear(p: Vector2, dir: Vector2, r: float, long: float) -> void:
	var mid := p.round()
	var back := (r + 1.0) * long
	var far := ceili(back + 1.0)
	for y in range(-far, far + 1):
		var x := -far
		while x <= far:
			var tone := _drop_tone(Vector2(x, y), dir, r, back)
			var end := x + 1
			while end <= far and _drop_tone(Vector2(end, y), dir, r, back) == tone:
				end += 1
			if tone > 0:
				draw_rect(Rect2(mid.x + x, mid.y + y, end - x, 1), [ACID_LINE, ACID[1], ACID[0], ACID_SHINE][tone - 1])
			x = end


static func _drop_tone(q: Vector2, dir: Vector2, r: float, back: float) -> int:
	var u := q.dot(dir)
	var v := absf(q.dot(dir.orthogonal()))
	var room := sqrt(maxf(0.0, (r + 1.0) * (r + 1.0) - u * u)) if u >= 0.0 else (r + 1.0) * (1.0 + u / maxf(back, 0.01))
	if v > room or room <= 0.0:
		return 0
	if room - v < 1.0 or u > r:
		return 1
	var lit := q.distance_to(Vector2(-0.3, -0.4) * r)
	return 4 if r > 2.0 and lit < r * 0.24 else 3 if lit < r * 0.62 else 2


## 앞으로 뱉은 침. 지나온 길을 따라 휘는 끈끈한 줄기다: 둥근 머리, 잘록한 목, 울컥거리는 마디, 끊어져 흩어지는 꼬리.
## 겹마다 도트 원을 이어 찍어 테, 그늘, 몸, 윗면의 빛 순서로 덮는다
func _jet(s: Dictionary) -> void:
	var back := minf(s.t, 0.2)
	var n := 22
	var spots := []
	for i in n + 1:
		var q := float(i) / n
		var u := back * q
		var at: Vector2 = s.p - s.v * u + Vector2(0, 0.5 * Game.SPIT_GRAVITY * u * u) + Vector2(0, s.d - s.vd * u)
		var side: Vector2 = (s.v as Vector2).normalized().orthogonal()
		at += side * sin(g.time_played * 26.0 - i * 0.7) * 1.6 * q
		var r := 4.4 * sqrt(maxf(0.0, 1.0 - pow(q / 0.16, 2.0) * 0.45)) if q < 0.16 else lerpf(3.0, 0.7, (q - 0.16) / 0.84) * (0.82 + 0.34 * sin(i * 1.15 - s.t * 34.0))
		if q > 0.55 and (i + int(s.t * 24.0)) % 4 < 2 + int(q > 0.8):  # 꼬리는 방울로 끊어진다
			continue
		spots.append([at, r])
	for layer in 4:
		for one: Array in spots:
			var r: float = one[1]
			match layer:
				0: _disc(one[0], r + 1.0, ACID_LINE)
				1: _disc(one[0], r, ACID[2])
				2: _disc(one[0] - Vector2(0, r * 0.22), r * 0.78, ACID[1])
				3: _disc(one[0] - Vector2(0, r * 0.46), r * 0.42, ACID[0])
	if spots.size():  # 머리에 맺힌 빛
		var head: Vector2 = (spots[0][0] as Vector2).round() + Vector2(-1, -3)
		draw_rect(Rect2(head, Vector2(2, 1)), ACID_SHINE)
		draw_rect(Rect2(head + Vector2(-1, 1), Vector2.ONE), ACID_SHINE)


## 도트로 찍은 원
func _disc(at: Vector2, r: float, c: Color) -> void:
	if r < 0.5:
		return
	var mid := at.round()
	var tall := int(r)
	for y in range(-tall, tall + 1):
		var half := roundf(sqrt(maxf(0.0, r * r - y * y)) - 0.15)
		draw_rect(Rect2(mid.x - half, mid.y + y, half * 2.0 + 1.0, 1), c)



## 보호막 한 겹이 깨져 조각이 흩어진다
func shatter(p: Player, col: Color) -> void:
	var mid := p.pivot() + Vector2(0, 14)
	light(mid, 80.0, Color(col, 0.8), 0.25)
	for i in 26:
		var a := i / 26.0 * TAU
		var o := Vector2(cos(a) * 21.0, sin(a) * 36.0)
		part(mid + o, o.normalized() * randf_range(50, 170), col.lerp(Color.WHITE, randf() * 0.6), randf_range(1, 3), randf_range(0.25, 0.55), {"grav": 260.0})


## 바닥이나 벽에 박혀 잠깐 남는 화살
func stick(at: Vector2, angle: float, wall: bool, big := 0) -> void:
	if arrows.size() >= 20:
		arrows.pop_front()
	arrows.append({"p": at, "rot": angle if wall else clampf(angle, 0.35, PI - 0.35), "t": 0.0})
	if big > 0:
		arrows[-1].nail = big
	part(at, Vector2(0, -40), Color("8a7a68"), 2.0, 0.3)


## 무언가에 맞아 흩어지는 산성 침
func splash(at: Vector2) -> void:
	for i in 20:
		_drop(at, Vector2.from_angle(-PI / 2.0 + randf_range(-1.7, 1.7)) * randf_range(50, 190), randf_range(0.8, 2.2))


const QUAKE := preload("res://art/quake.png")  ## tools/gen_quake.py
const QUAKE_TIME := 5.0
var quakes: Array[Dictionary] = []  ## 지진 망치가 찍은 자리 {at, t, look, end}
var heaves: Array[Dictionary] = []  ## 솟았다가 떨어지는 바닥 조각 {at, wait, t, h, wide, dir}
var puffs: Array[Dictionary] = []  ## 바닥에 깔려 퍼지는 흙먼지 {p, v, t, life, r}


## 지진 망치가 바닥에 꽂혔다: 바닥이 쪼개져 꺼지고, 금을 따라 조각이 차례로 솟고, 납작한 흙먼지 고리가 퍼진다
func split_ground(at: Vector2, r: float) -> void:
	for q in quakes:  # 겹쳐 찍으면 오래된 금이 먼저 사라진다
		q.end = minf(q.end, q.t + 0.5)
	quakes.append({"at": at.round(), "t": 0.0, "look": randi() % 3, "end": QUAKE_TIME})
	for i in 26:
		var a := i * 2.4 + randf_range(-0.2, 0.2)
		var far := r * sqrt((i + 1.0) / 26.0) * randf_range(0.8, 1.0)
		heave(at + Vector2(cos(a) * far, sin(a) * far * 0.42), 0.02 + far / r * 0.16, randf_range(7.0, 13.0) * (1.15 - far / r * 0.6), 1.0 if cos(a) > 0.0 else -1.0)
	dust_ring(at, r, 30)
	var tones: Array = TILE if g.backdrop.stage == Backdrop.LAB else ASPHALT
	for i in 34:
		var a := randf() * TAU
		part(at + Vector2(cos(a) * 12.0, sin(a) * 5.0), Vector2(cos(a) * randf_range(30, 190), randf_range(-240, -70)), tones[1 + i % 3], [1.0, 2.0, 1.0, 3.0][i % 4], randf_range(0.6, 1.2), {"bounce": true, "floor": at.y + sin(a) * 40.0 * randf()})


## 큰 도끼가 바닥을 찍은 자리: 날을 따라 바닥이 앞으로 갈라져 솟고 돌조각이 튄다
func chop(at: Vector2, face: int) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y + 3.0)
	for i in 4:
		heave(p + Vector2(face * (i * 9.0 - 5.0), (i % 2) * 3.0 - 1.0), i * 0.022, [6.0, 10.0, 7.5, 4.5][i], face)
	dust_ring(p, 34.0, 11)
	var tones: Array = TILE if g.backdrop.stage == Backdrop.LAB else ASPHALT
	for i in 16:
		part(p + Vector2(randf_range(-6, 14) * face, -2), Vector2(face * randf_range(-60, 150), randf_range(-210, -60)), tones[1 + i % 3], [1.0, 2.0, 1.0, 3.0][i % 4], randf_range(0.5, 0.9), {"bounce": true, "grav": 520.0, "floor": p.y + randf_range(-3, 8)})


func heave(at: Vector2, wait: float, h: float, dir: float) -> void:
	if at.y > Data.GROUND + 3.0 and at.y < Data.GROUND + Data.DEPTH + 4.0 and heaves.size() < 60:
		heaves.append({"at": at, "wait": wait, "t": 0.0, "h": h, "wide": randf_range(7.0, 13.0), "dir": dir})


func dust_ring(at: Vector2, r: float, n: int) -> void:
	for i in n:
		var a := (i + randf()) * TAU / n
		var out := Vector2(cos(a), sin(a) * 0.4)
		puffs.append({"p": at + out * 12.0, "v": out * r * randf_range(3.2, 4.6), "t": 0.0, "life": randf_range(0.4, 0.7), "r": randf_range(3.0, 6.5) * clampf(r / 80.0, 0.7, 1.3)})


## 울부짖음에 발밑의 먼지가 바깥으로 밀려난다. 앞쪽이 더 세다
func gust(at: Vector2, face: int, k := 1.0) -> void:
	for i in 16:
		var side := face if i % 4 != 0 else -face
		var out := randf_range(90.0, 210.0) * k * (1.0 if side == face else 0.5)
		puffs.append({"p": Vector2(at.x, Data.GROUND + at.y) + Vector2(side * randf_range(8.0, 30.0), randf_range(-8.0, 8.0)), "v": Vector2(side * out, randf_range(-14.0, 14.0)), "t": -randf_range(0.0, 0.12), "life": randf_range(0.45, 0.8), "r": randf_range(2.6, 5.2)})
	for i in 9:
		part(Vector2(at.x + face * randf_range(10.0, 50.0), Data.GROUND + at.y + randf_range(-6.0, 6.0)), Vector2(face * randf_range(60.0, 180.0), -randf_range(10.0, 50.0)), DIRT[i % 5], 1.0, randf_range(0.3, 0.55), {"grav": 220.0, "floor": Data.GROUND + at.y + randf_range(-6.0, 8.0)})


func _quakes(dt: float) -> void:
	for q in quakes:
		q.t += dt
	quakes = quakes.filter(func(q): return q.t < q.end)
	for h in heaves:
		if h.wait > 0.0:
			h.wait -= dt
		else:
			h.t += dt
	heaves = heaves.filter(func(h): return h.t < 0.42)
	for p in puffs:
		p.t += dt
		p.v *= exp(-4.6 * dt)
		p.p += p.v * dt + Vector2(0, -5.0 * dt)
	puffs = puffs.filter(func(p): return p.t < p.life)


func _draw_quakes() -> void:
	for q in quakes:
		var step := mini(4, int(q.t / 0.035))
		ground.draw_texture_rect_region(QUAKE, Rect2(q.at - Vector2(132, 52), Vector2(264, 104)), Rect2(step * 264, q.look * 104, 264, 104), Color(1, 1, 1, clampf((q.end - q.t) * 2.0, 0.0, 1.0)))
	for h in heaves:
		if h.wait <= 0.0:
			_slab_up(h.at, clampf(h.t / 0.42, 0.0, 0.99), int(h.wide) % 4, h.dir, ground)
	for p in puffs:
		if p.t < 0.0:
			continue
		_cloud(ground, p.p, int(p.life * 97.0) % 4, clampi(int(p.t / p.life * 6.5) + (0 if p.r > 5.0 else 1), 0, 7), p.get("c", Color.WHITE))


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
func burning(p: Dictionary, dt: float) -> void:
	var r: float = p.get("r", Data.FLAME_RADIUS)
	if randf() < dt * r * 0.35:  # 위로 날리는 불똥
		var o := Vector2.from_angle(randf() * TAU) * sqrt(randf()) * r
		part(Vector2(p.at.x + o.x, Data.GROUND + clampf(p.at.y + o.y * 0.45, 0.0, Data.DEPTH) - 8.0), Vector2(randf_range(-10, 10), randf_range(-60, -26)), [Color("ffd060"), Color("ff8a24")].pick_random(), 1.0, randf_range(0.3, 0.7), {"grav": -30.0})
	if g.event == "dark" and randf() < dt * 14.0:
		light(Vector2(p.at.x + randf_range(-r, r) * 0.5, Data.GROUND + p.at.y - 10.0), r * 1.4, Color(1.0, 0.5, 0.15, 0.4), 0.2)


const BLAST := preload("res://art/blast.png")  ## tools/gen_blast.py. 위는 불덩이 열두 장면, 아래는 바닥의 불꽃
const BALL_TIME := 0.62
var balls: Array[Dictionary] = []


## 탄두 화살, 유탄, 수류탄, 지뢰의 폭발: 부풀었다가 검은 연기로 흩어지는 불덩이
func fireball(at: Vector2, r: float) -> void:
	var mid := Vector2(at.x, Data.GROUND + at.y - 22.0)
	balls.append({"p": mid, "t": 0.0, "flip": [-1, 1].pick_random(), "big": r > 68.0})
	if g.event == "dark":
		light(mid, r * 2.4, Color(1.0, 0.6, 0.25, 1.0), 0.25)
	for i in (40 if r > 68.0 else 26):
		var a := randf() * TAU
		part(mid + Vector2.from_angle(a) * 10.0, Vector2.from_angle(a) * randf_range(60, 260) + Vector2(0, -50), [Color("ffd860"), Color("ff8a24"), Color("35313a"), Color("5a5258")][i % 4], 1.0 if i % 3 else 2.0, randf_range(0.3, 0.8), {"grav": 420.0, "drag": 1.0})
	scorch(at, r * 0.7)


## 바닥에서 타는 불. 납작한 타원 안에 불꽃이 저마다 일렁이고, 꺼질 때는 바깥부터 줄어든다
func _draw_fires() -> void:
	for p in g.pools:
		if p.has("ice"):
			continue
		var r: float = p.get("r", Data.FLAME_RADIUS)
		var life := clampf(p.t / minf(1.2, float(p.get("all", 4.0)) * 0.5), 0.0, 1.0) * clampf((float(p.get("all", 99.0)) - p.t) * 8.0, 0.2, 1.0)
		var rng := RandomNumberGenerator.new()
		rng.seed = int(p.at.x * 13.0 + p.at.y * 7.0)
		var spots := []
		for i in int(r * 0.55) + 4:
			var far := sqrt(rng.randf())
			var a := rng.randf() * TAU
			spots.append([sin(a) * far * r * 0.42, cos(a) * far * r, far, rng.randi() % 8, rng.randf_range(9.0, 14.0)])
		spots.sort_custom(func(m, n): return m[0] < n[0])
		for s: Array in spots:
			var y: float = Data.GROUND + p.at.y + s[0]
			if s[2] > life or y < Data.GROUND or y > Data.GROUND + Data.DEPTH + 6.0:
				continue
			var look := clampi(int(s[2] * 3.4 + (1.0 - life) * 2.0), 0, 3)
			var cell := look * 8 + (int(g.time_played * s[4]) + int(s[3])) % 8
			draw_texture_rect_region(BLAST, Rect2(Vector2(p.at.x + s[1] - 8.0, y - 25.0).round(), Vector2(16, 26)), Rect2(cell * 16, 192, 16, 26))
	for b in balls:
		var i := mini(11, int(b.t / BALL_TIME * 12.0))
		draw_set_transform(b.p.round(), 0.0, Vector2(b.flip, 1))
		if b.big:
			draw_texture_rect_region(BLAST, Rect2(-72, -84, 144, 144), Rect2(i % 6 * 144, 218 + i / 6 * 144, 144, 144))
		else:
			draw_texture_rect_region(BLAST, Rect2(-48, -56, 96, 96), Rect2(i % 6 * 96, i / 6 * 96, 96, 96))
		draw_set_transform(Vector2.ZERO)


## 굵은 납탄이 박히는 자리
func thump(at: Vector2, angle: float) -> void:
	hits.append({"p": at, "t": 0.0, "look": randi() % 2, "a": angle})
	for i in 7:
		part(at, Vector2.from_angle(angle + PI + randf_range(-1.1, 1.1)) * randf_range(60, 190), [Color("dfe5ec"), Color("9aa3b0"), Color("5c6472")][i % 3], 1.0 + float(i % 3 == 0), randf_range(0.2, 0.45), {"grav": 420.0})


## 눈결정 세 가지. 가장 작은 여섯 갈래부터
const FLAKES := [
	["..#..", "#.#.#", ".###.", "#.#.#", "..#.."],
	["...#...", "#..#..#", ".#.#.#.", "..###..", ".#.#.#.", "#..#..#", "...#..."],
	["...#.#...", "....#....", "#...#...#", ".##.#.##.", "...###...", ".##.#.##.", "#...#...#", "....#....", "...#.#..."],
]
var flakes: Array[Dictionary] = []


func flake(at: Vector2, v: Vector2, life: float, kind := -1) -> void:
	if flakes.size() < 90:
		flakes.append({"p": at, "v": v, "t": 0.0, "life": life, "kind": kind if kind >= 0 else [0, 0, 1, 1, 2].pick_random(), "a": randf() * TAU, "spin": randf_range(-1.1, 1.1), "sway": randf() * TAU})


func _flakes(dt: float) -> void:
	for f in flakes:
		f.t += dt
		f.v.x *= exp(-2.4 * dt)
		f.v.y = lerpf(f.v.y, -13.0, 1.0 - exp(-2.4 * dt))
		f.p += (f.v + Vector2(cos(f.t * 2.6 + f.sway) * 7.0, 0)) * dt
	flakes = flakes.filter(func(f): return f.t < f.life)


func _draw_flakes() -> void:
	for f in flakes:
		var rows: Array = FLAKES[f.kind]
		var mid := rows.size() / 2.0
		draw_set_transform(f.p, f.a + f.spin * f.t, Vector2.ONE * 0.8)
		var a := clampf((f.life - f.t) * 2.5, 0.0, 1.0) * clampf(f.t * 6.0, 0.0, 1.0)
		for y in rows.size():
			for x in rows.size():
				if rows[y][x] == "#":
					var core := absf(x + 0.5 - mid) + absf(y + 0.5 - mid) < 2.0
					draw_rect(Rect2(x - mid, y - mid, 1, 1), Color(Color("ffffff") if core else Color("bfe8fb"), a))
	draw_set_transform(Vector2.ZERO)


const SLASH := preload("res://art/slash.png")  ## tools/gen_slash.py


## 검기가 지나간 길: 흩어지는 먹 조각과 바닥이 갈라진 칼자국
func slash_trail(b: Dictionary) -> void:
	var dir: Vector2 = b.v.normalized()
	for i in 2:
		var v := randf_range(-36.0, 36.0)
		part(b.p + dir.orthogonal() * v - dir * randf_range(10, 30), dir * randf_range(20, 120) + dir.orthogonal() * v * 0.6, [Color("120a14"), Color("5c0c1e"), Color("ce1e2c")].pick_random(), randf_range(1, 2), randf_range(0.15, 0.35), {"grav": 0.0, "drag": 3.0})
	if not b.get("cut", false):  # 칼끝이 바닥에 닿아 있을 때만 갈라진다
		return
	var foot := slash_foot(b)
	var way := 1.0 if dir.x > 0.0 else -1.0
	if not b.has("gash"):
		b.gash = {"x": foot.x, "y": Data.GROUND + float(b.lane) + 3.0, "way": way, "long": 0.0, "t": 0.0, "look": randi() % 2}
		if gashes.size() >= 6:
			gashes.pop_front()
		gashes.append(b.gash)
	b.gash.long = clampf((foot.x - float(b.gash.x)) * way + 9.0, 0.0, GASH.x)  # 이번 틱에 나아갈 만큼 앞서 연다
	b.gash.t = 0.0
	for i in 2:  # 칼끝에서 갈라지며 뒤로 튀는 바닥 조각
		part(Vector2(foot.x - way * randf_range(0.0, 5.0), float(b.gash.y)), Vector2(-way * randf_range(-15, 60), randf_range(-110, -35)), [Color("120a14"), Color("3a343c"), Color("6a6266")].pick_random(), [1.0, 2.0][i], randf_range(0.3, 0.6), {"floor": float(b.gash.y) + randf_range(-2.0, 6.0), "bounce": true})


## 검기의 아래쪽 칼끝이 있는 자리 (tools/gen_slash.py 의 그림에서 잰 값)
static func slash_foot(b: Dictionary) -> Vector2:
	var left: bool = b.v.x < 0.0
	return b.p + Vector2(SLASH_FOOT.x, -SLASH_FOOT.y if left else SLASH_FOOT.y).rotated(b.v.angle())


const SLASH_FOOT := Vector2(-28, 42)
const GASH_ART := preload("res://art/gash.png")  ## tools/gen_gash.py
const GASH := Vector2(440, 28)
const GASH_STEPS := [0.09, 0.28, 0.7, 2.3, 2.6, 2.9]  ## 단계마다 끝나는 때: 달아오름, 식음, 검은 자국, 끊기며 아묾
const GASH_TIP := 26.0  ## 갈라지고 있는 앞쪽 끝이 뾰족해지는 길이
var gashes: Array[Dictionary] = []  ## 검기가 바닥에 낸 칼자국 {x, y, way, long, t, look}


func _draw_gashes() -> void:
	for q in gashes:
		var step := 0
		while step < 5 and q.t > GASH_STEPS[step]:
			step += 1
		var long: float = roundf(q.long)
		var row: float = (int(q.look) * 6 + step) * GASH.y
		# 그림은 바닥에 박혀 있고 앞쪽 끝만 열린다. 끝은 위아래를 잘라 뾰족하게 만든다
		var tip := minf(GASH_TIP, roundf(long / 2.0))
		ground.draw_set_transform(Vector2(roundf(q.x), roundf(q.y) - 13.0), 0.0, Vector2(q.way, 1.0))
		ground.draw_texture_rect_region(GASH_ART, Rect2(0, 0, long - tip, GASH.y), Rect2(0, row, long - tip, GASH.y))
		for i in int(tip / 2.0):
			var half := ceilf(8.0 * pow(1.0 - i * 2.0 / tip, 0.8))
			var x := long - tip + i * 2.0
			ground.draw_texture_rect_region(GASH_ART, Rect2(x, 14.0 - half, 2, half * 2.0), Rect2(x, row + 14.0 - half, 2, half * 2.0))
	ground.draw_set_transform(Vector2.ZERO)


var rays := {}  ## 켜져 있는 광선. 쏘는 이마다 하나
var brands: Array[Dictionary] = []  ## 광선이 지진 바닥


## 광선을 켜거나 이어 간다. 켜져 있는 동안은 총구를 따라 움직인다
func ray(who: String, a: Vector2, b: Vector2, w: Dictionary, heat: float) -> void:
	var on: float = rays[who].on if rays.has(who) else 0.0
	rays[who] = {"a": a, "b": b, "thick": float(w.get("beam", 6.0)), "big": w.has("beam"), "heat": heat, "on": on, "idle": 0.0}


func _rays(dt: float) -> void:
	for m in brands:
		m.t += dt
	brands = brands.filter(func(m): return m.t < 2.2)
	for who in rays.keys():
		var b: Dictionary = rays[who]
		b.on += dt
		b.idle += dt
		if who == "ally" and g.pet != null and Data.WEAPONS.get(g.ally_gun, {}).has("heat"):  # 걸으면서 쏴도 빛줄기가 총구에 붙어 있다
			b.a = g.pet.muzzle(g.ally_gun)
		if b.idle > Ray.REST + Ray.FADE:
			rays.erase(who)
			continue
		var p := g.player
		if who == "hero" and Data.WEAPONS[p.weapon].has("heat") and not p.melee_out:
			b.a = p.muzzle()
			b.b = g.ray_end(p.muzzle(), p.aim)
			b.heat = p.heat
		if b.idle > Ray.REST:
			continue
		var tone := Ray.tones(b)
		var dir: Vector2 = (b.b - b.a).normalized()
		if randf() < dt * (75.0 if b.big else 40.0):  # 광선에서 떨어져 나오는 입자
			var side := 1.0 if randf() < 0.5 else -1.0
			var at: Vector2 = b.a + dir * randf_range(8.0, minf(420.0, b.a.distance_to(b.b))) + dir.orthogonal() * side * b.thick * 0.5
			part(at, dir * randf_range(20, 90) + dir.orthogonal() * side * randf_range(12, 42), tone[randi_range(1, 2)], 1.0, randf_range(0.15, 0.4), {"grav": -20.0, "drag": 2.0})
		var low := Data.GROUND + Data.DEPTH
		if b.b.y > low:  # 바닥에 닿은 끝
			if brands.is_empty() or brands[-1].p.distance_to(b.b) > 4.0:
				brands.append({"p": b.b, "t": 0.0, "r": 5.0 if b.big else 3.0})
			else:
				brands[-1].t = 0.0
			if randf() < dt * 60.0:
				part(b.b, Vector2(randf_range(-90, 90), randf_range(-150, -40)), tone[randi_range(2, 3)], 1.0, randf_range(0.15, 0.4), {"grav": 420.0, "floor": b.b.y + 2.0})


func _draw_brands() -> void:
	for m in brands:
		var k: float = m.t / 2.2
		var a := clampf((1.0 - k) * 3.0, 0.0, 1.0)
		Spray.brand(ground, m.p, m.r > 4.0, k * 1.15, a)


## 광선이 몸을 지진다: 불꽃이 사방으로 튀고 살이 타는 연기가 오른다
func sear(at: Vector2, dir: Vector2, big: bool, metal: bool) -> void:
	var tone: Array = Ray.VIOLET if big else Ray.CYAN
	for i in (7 if big else 5):
		var way := (-dir).rotated(randf_range(-1.4, 1.4)) if i % 3 > 0 else dir.rotated(randf_range(-0.5, 0.5))
		part(at, way * randf_range(60, 210), tone[2 + i % 2] if i % 3 > 0 or metal else Color("ff8a3c"), 1.0, randf_range(0.1, 0.3), {"grav": 300.0})
	if not metal:
		part(at + Vector2(randf_range(-3, 3), -3), Vector2(randf_range(-8, 8), randf_range(-34, -16)), Color(0.3, 0.27, 0.32, 0.6), randf_range(2, 3), randf_range(0.4, 0.8), {"grav": -30.0, "drag": 1.0})


## 얼어붙은 바닥
func icy(at: Vector2, r: float, dt: float) -> void:
	if randf() < dt * 9.0:
		var a := randf() * TAU
		var far := sqrt(randf()) * r * 0.95
		flake(Vector2(at.x + cos(a) * far, Data.GROUND + at.y + sin(a) * far * 0.5), Vector2(0, -4), randf_range(1.1, 1.8))


## 액체 질소가 깨지며 하얀 냉기가 퍼진다
func frost(at: Vector2, r: float) -> void:
	var mid := Vector2(at.x, Data.GROUND + at.y)
	if g.event == "dark":
		light(mid, r * 2.2, Color(0.5, 0.8, 1.0, 0.7), 0.5)
	if frosts.size() >= 6:
		frosts.pop_front()
	frosts.append({"at": mid.round(), "t": 0.0, "small": r < 90.0, "flip": [-1, 1].pick_random()})
	ring(mid, r, Color("c8f0ff"), true)
	for i in 16:  # 바닥을 타고 밀려나는 흰 냉기
		var out := Vector2.from_angle(i / 16.0 * TAU + randf_range(-0.12, 0.12)) * Vector2(1.0, 0.42)
		puffs.append({"p": mid + out * 8.0, "v": out * r * randf_range(2.2, 4.4), "t": -randf_range(0.0, 0.08), "life": randf_range(0.5, 0.95), "r": randf_range(3.0, 6.5), "c": Color(1.7, 2.1, 2.7)})
	for i in 24:
		var a := randf() * TAU
		var out := Vector2(cos(a), sin(a) * 0.5)
		part(mid + out * randf_range(0, 20), out * randf_range(60, 260) + Vector2(0, randf_range(-170, -40)), [Color("ecfcff"), Color("a9e0f4"), Color("5fb0d8")][i % 3], [1.0, 2.0, 1.0, 3.0][i % 4], randf_range(0.4, 0.9), {"grav": 420.0, "bounce": true, "floor": mid.y + randf_range(-8, 10)})
	for i in 16:
		var a := randf() * TAU
		var out := Vector2(cos(a), sin(a) * 0.5)
		flake(mid + out * randf_range(0, 20), out * randf_range(60, 260) + Vector2(0, randf_range(-60, 0)), randf_range(0.7, 1.4))


const FROST := preload("res://art/frost.png")  ## tools/gen_frost.py
const FROST_TIME := 1.45
var frosts: Array[Dictionary] = []  ## 바닥에서 솟는 얼음 가시


func _draw_frosts() -> void:
	for f in frosts:
		var k := int(f.t / 0.045) if f.t < 0.18 else 4 + int((f.t - 0.18) / 0.206) if f.t < 1.2 else 9 + int((f.t - 1.2) / 0.084)
		ground.draw_set_transform(f.at, 0.0, Vector2(f.flip, 1))
		ground.draw_texture_rect_region(FROST, Rect2(-120, -78, 240, 120), Rect2(mini(11, k) * 240, 120 if f.small else 0, 240, 120))
	ground.draw_set_transform(Vector2.ZERO)


## 조명탄: 하늘로 솟아 붉게 타며 천천히 내려온다. 불똥이 떨어지고 연기가 남는다
var flare := {}  ## {p, x, t, life, d}


func light_flare(p: Player, sec: float) -> void:
	flare = {"p": p.pivot() + Vector2(p.face * 6.0, -34.0), "x": p.x + p.face * 70.0, "t": 0.0, "life": sec}


func _flare_tick(dt: float) -> void:
	if flare.is_empty():
		return
	flare.t += dt
	var t: float = flare.t
	if t >= flare.life:
		flare = {}
		return
	var from: Vector2 = flare.p
	if t < 0.5:
		var k := 1.0 - pow(1.0 - t / 0.5, 2.0)
		flare.at = Vector2(lerpf(from.x, flare.x, k), lerpf(from.y, 62.0, k))
		part(flare.at, Vector2(randf_range(-10, 10), randf_range(4, 24)), [Color("ffb070"), Color("e03a20"), Color("fff0d0")].pick_random(), 1.0, randf_range(0.25, 0.5), {"grav": 60.0})
	else:
		flare.at = Vector2(flare.x + sin(t * 1.1) * 9.0, 62.0 + 34.0 * (t - 0.5) / maxf(0.5, flare.life - 0.5))
		if randf() < dt * 26.0:  # 떨어지는 불똥
			part(flare.at + Vector2(randf_range(-3, 3), 4), Vector2(randf_range(-16, 16), randf_range(10, 40)), [Color("fff0d0"), Color("ffa060"), Color("e03a20")].pick_random(), 1.0, randf_range(0.5, 1.2), {"grav": 90.0})
	if randf() < dt * 16.0:
		part(flare.at + Vector2(randf_range(-3, 3), -6), Vector2(randf_range(-6, 10), randf_range(-26, -12)), Color(0.62, 0.38, 0.36, 0.5), randf_range(3, 6), randf_range(0.7, 1.5), {"grav": -8.0, "drag": 0.6})
	if randf() < dt * 14.0 and t > 0.4:  # 붉은 빛이 일렁인다
		light(flare.at + Vector2(0, 60), 300.0, Color(1.0, 0.3, 0.2, randf_range(0.06, 0.11) * minf(1.0, flare.life - t)), 0.3)


## 자극제: 주사를 놓은 순간 열이 퍼지고, 도는 동안 몸에서 붉은 김이 오른다
func rush(p: Player) -> void:
	rings.append({"p": Vector2(p.x, Data.GROUND + p.d), "r": 34.0, "life": 0.35, "max": 0.35, "c": Color("ff6a48"), "flat": true})
	for i in 40:
		_steam(p)


func _steam(p: Player) -> void:
	var c: Color = [Color("ff5a3c"), Color("d8281c"), Color("ffb070")].pick_random()
	part(Vector2(p.x + randf_range(-9, 9), p.y + p.d - randf_range(6, 56)), Vector2(p.vx * 0.2 + randf_range(-6, 6), randf_range(-62, -26)), c, [1.0, 1.0, 2.0].pick_random(), randf_range(0.3, 0.75), {"grav": -30.0})


## 응급 처치: 붕대가 풀리고 붉은 십자가 떠오른다
func patch(p: Player) -> void:
	aids.append({"p": p.pivot() + Vector2(0, -2), "t": 0.0})
	for i in 14:
		part(p.pivot() + Vector2(randf_range(-9, 9), randf_range(-14, 18)), Vector2(randf_range(-22, 22), randf_range(-60, -18)), [Color("f2ece0"), Color("d83a34"), Color("c8bca8")][i % 3], 1.0 + float(i % 4 == 0), randf_range(0.4, 0.8), {"grav": 60.0})


var aids: Array[Dictionary] = []

const MEND_TIME := 1.5
const MEND := [Color("0e3a2a"), Color("1f8a58"), Color("4fdc8c"), Color("c8ffdc")]  ## 맑은 초록. 독의 형광 초록과 다르다
const CROSSES := [["..23..", "..23..", "222233", "122222", "..12..", "..11.."], [".23.", "2233", "1222", ".12."], [".2.", "223", ".1."]]
var mends: Array[Dictionary] = []  ## 구급상자로 피어오르는 초록 십자가 {off, wait, t, size, sway, back}
var mend_t := 0.0  ## 주인공이 초록으로 물든 정도


## 구급상자: 작은 초록 십자가들이 발밑에서부터 몸을 감고 피어오른다
func mend(_who: Player) -> void:
	mend_t = 1.0
	for i in 13:
		var a := i * 2.4
		mends.append({"off": Vector2(cos(a) * randf_range(10.0, 18.0), -4.0 - i * 2.9 - randf_range(0.0, 5.0)), "wait": i * 0.05, "t": 0.0, "size": [0, 1, 1, 2][i % 4], "sway": randf() * TAU, "back": sin(a) < 0.0})


## 몸 앞뒤로 나눠 그린다. 십자가는 떠오르며 작아지다가 사라진다
func draw_mends(c: CanvasItem, back: bool) -> void:
	for m in mends:
		if m.back != back or m.wait > 0.0:
			continue
		var k: float = m.t / MEND_TIME
		var size: int = clampi(m.size + int(k > 0.62) + int(k > 0.84), 0, 2) if k > 0.1 else 2
		if k > 0.84 and int(m.t * 24.0) % 2:
			continue
		var rows: Array = CROSSES[size]
		var at: Vector2 = (Vector2(g.player.x, g.player.y + g.player.d) + m.off + Vector2(sin(m.sway + m.t * 4.0) * 2.5, -30.0 * (1.0 - pow(1.0 - k, 1.6))) - Vector2(rows.size(), rows.size()) / 2.0).round()
		for y in rows.size():
			for x in rows.size():
				if rows[y][x] != ".":
					c.draw_rect(Rect2(at + Vector2(x - 1, y - 1), Vector2(3, 3)), MEND[0])
		for y in rows.size():
			for x in rows.size():
				if rows[y][x] != ".":
					c.draw_rect(Rect2(at + Vector2(x, y), Vector2.ONE), MEND[int(rows[y][x])])


func _draw_aids() -> void:
	for a in aids:
		var k: float = a.t / 0.9
		if k < 0.45:
			Spray.prop(self, "tape", (a.p + Vector2(-4, -3 - k * 10.0)).round())
		for i in 5:
			var q := k * 1.5 - i * 0.12
			if q > 0.0 and q < 1.0:
				Spray.prop(self, "cross", (a.p + Vector2([-13, 9, -3, 14, -17][i] - 3.0 + sin(q * 5.0 + i) * 2.0, [6, 0, -8, 12, 16][i] - 30.0 * q)).round(), Color(1, 1, 1, 1.0 if q < 0.7 else 0.5))


const SHOCK_ART := preload("res://art/shock.png")  ## tools/gen_shock.py
const SHOCK_PACE := 0.042
static var _shock_cells := {}
var shocks: Array[Dictionary] = []  ## 플라즈마 방패의 충격파 {at, k, zoom, t}


## k: 모은 단계 (0~2)
func shockwave(at: Vector2, k: int, zoom: float) -> void:
	shocks.append({"at": at.round(), "k": k, "zoom": zoom, "t": 0.0})
	var r: float = Data.BURST_REACH[k] * zoom
	light(at + Vector2(0, -30), r * 0.5, Color("2a6ea0"), 0.16)
	dust_ring(at, r * 0.8, 8 + 6 * k)
	for i in 5 + 4 * k:  # 바닥을 기는 번개
		var out := Vector2.from_angle(randf() * TAU) * Vector2(1.0, 0.3)
		g.zap(at + out * r * 0.25, at + out * r * randf_range(0.6, 0.95), [2.0, 1.4][i % 2], randf_range(0.0, 0.1), randf_range(0.14, 0.26))


func _draw_shock(on: CanvasItem, kind: String) -> void:
	for s in shocks:
		var id: String = kind + str(s.k)
		if not _shock_cells.has(id):
			_shock_cells[id] = Art.unpack(ShockCells.DATA[id][2])
		var q: PackedInt32Array = _shock_cells[id]
		var c := mini(ShockCells.FRAMES - 1, int(s.t / SHOCK_PACE)) * 6
		if q[c + 2] == 0:
			continue
		var foot := Vector2(ShockCells.DATA[id][0], ShockCells.DATA[id][1])
		on.draw_set_transform(s.at, 0.0, Vector2.ONE * float(s.zoom))
		on.draw_texture_rect_region(SHOCK_ART, Rect2(Vector2(q[c + 4], q[c + 5]) - foot, Vector2(q[c + 2], q[c + 3])), Rect2(q[c], q[c + 1], q[c + 2], q[c + 3]))
		on.draw_set_transform(Vector2.ZERO)


## 전기 충격: 몸에서 사방으로 번개가 뻗고 바닥을 타고 고리가 퍼진다
func pulse(p: Player, r: float) -> void:
	var foot := Vector2(p.x, Data.GROUND + p.d)
	ring(foot, r, Color("8fe0ff"), true)
	rings.append({"p": foot, "r": r * 0.72, "life": 0.4, "max": 0.4, "c": Color("e8fbff"), "flat": true})
	for i in 12:  # 바닥을 기는 번개
		var out := Vector2.from_angle(i / 12.0 * TAU + randf_range(-0.16, 0.16)) * Vector2(1.0, 0.4)
		g.zap(foot + out * 8.0, foot + out * r * randf_range(0.72, 1.0), [2.2, 1.4, 1.8][i % 3], randf_range(0.0, 0.05), randf_range(0.2, 0.34))
	for i in 5:  # 몸 위로 튀는 번개
		var out := Vector2.from_angle(-PI / 2.0 + (i - 2) * 0.55 + randf_range(-0.2, 0.2))
		g.zap(p.pivot(), p.pivot() + out * randf_range(34.0, 62.0), 1.6, randf_range(0.0, 0.08), 0.2)
	for i in 34:
		var a := randf() * TAU
		part(foot + Vector2(cos(a), sin(a) * 0.4) * randf_range(10.0, r * 0.9), Vector2(cos(a) * 60.0, randf_range(-150, -30)), [Bolt.HOT, Bolt.SKY, Bolt.BLUE][i % 3], 1.0, randf_range(0.2, 0.5), {"grav": 300.0})


func explosion(at: Vector2, r: float, d: float) -> void:
	fireball(Vector2(at.x, d), r)
	scorch(Vector2(at.x, d), r)


const SCORCH := preload("res://art/scorch.png")  ## tools/gen_scorch.py. 가로는 모양, 세로는 크기
const SCORCH_TIME := 16.0
const NAIL := preload("res://art/nail.png")  ## 못 끝이 (60, 8). 윗줄은 브레이커의 낡은 못, 아랫줄은 헤비 브레이커의 새 못
var scorches: Array[Dictionary] = []  ## 터진 자리의 그을음 {at, size, look, t}


## 그을리고 깨진 바닥. 같은 자리에 또 터지면 겹치지 않고 새것으로 바뀐다
func scorch(at: Vector2, r: float) -> void:
	var size := 0 if r < 48.0 else 1 if r < 76.0 else 2
	for s in scorches:
		if g.floor_dist(s.at, at.x, at.y) < r * 0.45:
			if size >= s.size:
				s.merge({"size": size, "look": randi() % 4}, true)
			s.t = 0.0
			return
	if scorches.size() >= 24:
		scorches.pop_front()
	scorches.append({"at": at, "size": size, "look": randi() % 4, "t": 0.0})


func _scorch_tick(dt: float) -> void:
	for s in scorches:
		s.t += dt
		if s.t < 3.0 and randf() < dt * 9.0 * (1.0 - s.t / 3.0):  # 연기 한 줄기와 꺼져 가는 불씨
			var p := Vector2(s.at.x + randf_range(-5, 5), Data.GROUND + s.at.y - 1.0)
			part(p, Vector2(randf_range(-5, 5), randf_range(-26, -14)), Color(0.3, 0.29, 0.31, 0.45), randf_range(2, 4), randf_range(0.6, 1.1), {"grav": -12.0, "drag": 0.6})
			if randf() < 0.6:
				part(p + Vector2(randf_range(-14, 14), 0), Vector2(randf_range(-8, 8), randf_range(-30, -8)), [Color("ffb040"), Color("e8501c")].pick_random(), 1.0, randf_range(0.3, 0.7), {"grav": -10.0})
	scorches = scorches.filter(func(s): return s.t < SCORCH_TIME)


## 박힌 못이나 날아가는 못. at: 못 끝
static func nail(c: CanvasItem, at: Vector2, angle: float, big: bool, tint := Color.WHITE, flip := 1) -> void:
	c.draw_set_transform(at, angle, Vector2(1, flip))
	c.draw_texture_rect_region(NAIL, Rect2(-60.5, -8.5, 64, 17), Rect2(0, 17 if big else 0, 64, 17), tint)
	c.draw_set_transform(Vector2.ZERO)


func number(at: Vector2, dmg: float, crit: bool, head: bool, dot: bool, block := false, who := 0) -> void:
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
	if who:  # 산탄이나 연사로 같은 몸에 잇달아 들어간 피해는 한 숫자로 합쳐 겹치지 않게 한다
		for n in nums:
			if n.get("who", 0) == who and n.c == col and n.age < 0.3:
				n.sum += dmg
				n.t = str(maxi(1, int(round(n.sum)))) + ("!" if crit else "")
				n.life = maxf(n.life, 0.42)
				return
	var spot := at + Vector2(randf_range(-6, 6), -10)
	for n in nums:  # 같은 몸의 다른 숫자와 포개지면 옆으로 비킨다
		if who and n.get("who", 0) == who and n.p.distance_to(spot) < 13.0:
			spot.x = n.p.x + 9.0 + 5.0 * String(n.t).length()
	nums.append({"p": spot, "v": Vector2(randf_range(-14, 14), -55), "who": who, "sum": dmg, "age": 0.0,
		"t": str(maxi(1, int(round(dmg)))) + ("!" if crit else ""), "c": col, "life": 0.55, "big": crit})


func ghost(p: Player) -> void:
	ghosts.append({"p": Vector2(p.x, p.y + p.d), "frame": p.frame(), "face": p.roll_face if p.dash_t > 0.0 else p.face, "life": 0.16})


func _stain(p: Vector2, col: Color, size: Vector2) -> void:
	if stains.size() >= MAX_STAINS:
		var old: Dictionary = stains.pop_front()
		marks.stained(old.r, old.c, -1)
	stains.append({"r": Rect2((p - Vector2(size.x / 2.0, 0)).round(), size.round()), "c": col, "look": randi() % 8, "red": col.r > 0.25 and col.g < 0.1 and col.b < 0.2})
	marks.stained(stains[-1].r, col, 1)


func tick(dt: float) -> void:
	for c in cuts:
		c.t += dt
	cuts = cuts.filter(func(c): return c.t < CUT_TIME)
	for b in bursts:
		b.t += dt
	bursts = bursts.filter(func(b): return b.t < BURST_PACE * 12.0)
	for b in splats:
		b.t += dt
	for f in frosts:
		f.t += dt
	for s in shocks:
		s.t += dt
	shocks = shocks.filter(func(s): return s.t < SHOCK_PACE * ShockCells.FRAMES)
	for a in aids:
		a.t += dt
	aids = aids.filter(func(a): return a.t < 0.9)
	mend_t = maxf(0.0, mend_t - dt / 1.1)
	for m in mends:
		if m.wait > 0.0:
			m.wait -= dt
		else:
			m.t += dt
	mends = mends.filter(func(m): return m.t < MEND_TIME)
	_flare_tick(dt)
	if g.stim_t > 0.0 and randf() < dt * 60.0:
		_steam(g.player)
	for q in gashes:
		q.t += dt
	gashes = gashes.filter(func(q): return q.t < GASH_STEPS[5])
	frosts = frosts.filter(func(f): return f.t < FROST_TIME)
	splats = splats.filter(func(b): return b.t < SPLAT_TIME)
	_junk(dt)
	_sparks(dt)
	_wounds(dt)
	bits.tick(dt)
	_brass(dt)
	_scorch_tick(dt)
	_flakes(dt)
	_rays(dt)
	_quakes(dt)
	_stones(dt)
	_goos(dt)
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
		n.age = n.get("age", 0.0) + dt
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
	_draw_splats()
	_draw_frosts()
	_draw_quakes()
	_draw_shock(ground, "floor")
	_draw_craters()
	_draw_gouges()
	_draw_pools()
	_draw_brands()
	_draw_gashes()
	for s in scorches:
		var box := Vector2(140, 64)
		ground.draw_texture_rect_region(SCORCH, Rect2((Vector2(s.at.x, Data.GROUND + s.at.y) - box / 2.0).round(), box), Rect2(Vector2(s.look, s.size) * box, box), Color(1, 1, 1, clampf((SCORCH_TIME - s.t) / 5.0, 0.0, 1.0)))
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
		if c.has("giant"):
			var pace: Array = GIANT_PACE[int(c.giant) % 2]
			var n := 0
			var left: float = c.t
			while n < 15 and left >= pace[n]:
				left -= pace[n]
				n += 1
			ground.draw_set_transform(at.round(), 0.0, Vector2(c.face, 1))
			ground.draw_texture_rect_region(GIANT, Rect2(-156, -168, 312, 172), Rect2(n % 8 * 312, (int(c.giant) * 2 + n / 8) * 172, 312, 172), tint)
			ground.draw_set_transform(Vector2.ZERO)
		elif c.has("dir"):
			Art.draw(ground, c.id, c.row, c.lie, at + Vector2(-c.dir * c.h * 0.4 * k, -5.0 * k), c.face, k * k * PI / 2.0 * c.dir, tint)
		elif c.get("wait", 0.0) > 0.0:
			Art.draw(ground, c.rise[0], c.row, c.rise[1] + (0 if c.wait > 0.2 else 1), at, c.face, 0.0, tint)
		elif c.has("fall"):
			var q := clampf(c.t / TOPPLE, 0.0, 1.0)
			var turn := q * q
			var hop := sin(clampf((c.t - TOPPLE) / 0.16, 0.0, 1.0) * PI) * 2.0  # 닿고 한 번 들썩인다
			Art.draw(ground, c.id, c.row, c.lie, (at + Vector2(-c.fall * c.h * 0.35 * turn, -c.h * 0.14 * turn - hop)).round(), c.face, turn * PI / 2.0 * c.fall, tint)
		elif c.has("beast"):  # [그림, 줄, 떨어지는 칸 수, 닿은 뒤 칸 수, 칸의 크기, 발 자리, 한 칸의 시간]
			var q: Array = c.beast
			var n: int
			if q[2] > 0 and c.y < Data.GROUND and not c.has("land"):
				n = int(c.t / q[6]) % int(q[2])
			else:
				if not c.has("land"):
					c.land = c.t if q[2] > 0 else 0.0
				n = int(q[2]) + mini(int((c.t - c.land) / q[6]), q[3] - 1)
			ground.draw_set_transform(at.round(), 0.0, Vector2(c.face, 1))
			ground.draw_texture_rect_region(q[0], Rect2(-q[5], q[4]), Rect2(Vector2(n, q[1]) * q[4], q[4]), tint)
			ground.draw_set_transform(Vector2.ZERO)
		else:
			var step: Array = c.seq[mini(int(c.t / float(c.get("pace", 0.034))), c.seq.size() - 1)]
			Art.draw(ground, c.id + c.lost, c.row, step[0], at, step[1], 0.0, tint)
		for n in c.get("nails", []):  # 시체에 박힌 채 남은 못
			nail(ground, at + Vector2(n[0] * 7.0, minf(-6.0, -34.0 * (1.0 - c.t / 0.3))), n[1], n[2], tint)

	for c in pieces:
		if c.y >= Data.GROUND - c.rest:
			_draw_piece(ground, c)


	for a in arrows:
		var fade := clampf(8.0 - a.t, 0.0, 1.0)
		var turn: float = a.rot + sin(a.t * 60.0) * 0.12 * maxf(0.0, 1.0 - a.t * 5.0)
		if a.has("nail"):
			nail(ground, a.p + Vector2.from_angle(turn) * 5.0, turn, a.nail > 1, Color(1, 1, 1, fade))
			continue
		Holds.arrow(ground, a.p + Vector2.from_angle(turn) * 4.0, turn, 1, false, 1.0, Color(1, 1, 1, fade), 1.0)


const HOT := [Color(0.1, 0.08, 0.09, 0.62), Color("c8321a"), Color("ff8a24"), Color("fff0a4")]  ## 연기, 빨강, 주황, 노랑
const WHITE_HOT := [Color(0.84, 0.88, 0.94, 0.7), Color("5b8fdc"), Color("bfe3ff"), Color("f8feff")]
const FUME := [Color("77829a"), Color("b0bacb"), Color("e2e9f2")]  ## 백린이 타며 남기는 짙은 흰 연기: 그늘, 가운데, 빛 받은 쪽
var fumes: Array[Dictionary] = []
const PLUME := preload("res://art/plume.png")  ## 너덜한 덩이. 가로는 반지름 1~20 x 모양 4, 아랫줄은 구멍 난 것. tools/gen_flame.py
const PLUME_CELL := 48.0
const PLUME_SIZES := 20
const PLUME_STEP := 3.5  ## 줄기를 따라 덩이를 찍는 간격


func _blob(at: Vector2, r: float, look: int, torn: bool, c: Color) -> void:
	blob(self, at, r, look, torn, c)


static func blob(on: CanvasItem, at: Vector2, r: float, look: int, torn: bool, c: Color) -> void:
	if r < 0.6:
		return
	var column := (look % 4) * PLUME_SIZES + clampi(roundi(r), 1, PLUME_SIZES) - 1
	on.draw_texture_rect_region(PLUME, Rect2((at - Vector2.ONE * PLUME_CELL / 2.0).round(), Vector2.ONE * PLUME_CELL), Rect2(Vector2(column, 1 if torn else 0) * PLUME_CELL, Vector2.ONE * PLUME_CELL), c)



## 총구를 떠난 때마다 다른 -1~1의 결. 같은 불은 날아가는 내내 같은 값이라 결이 불을 따라 흐른다
static func _grain(born: float, quick: float) -> float:
	return sin(born * quick) * 0.6 + sin(born * quick * 2.37 + 1.7) * 0.4


## 불 한 자리. [자리, 나이 몫, 옆 방향, 떠난 때, 파란가]
func _flame_at(b: Dictionary, t: float) -> Array:
	var k := clampf((b.span - b.life) / b.span, 0.0, 1.0)
	return [b.p, k, b.v.normalized().orthogonal(), t - (b.span - b.life), b.has("blue")]


## 흰 연기. 겹마다 한 번에 그려 뭉게뭉게한 한 덩이로 보인다. 피어오르며 커졌다가 구멍이 나며 사라진다
func _draw_fumes() -> void:
	for layer in 3:
		for f in fumes:
			var k: float = f.t / f.life
			var r: float = f.r * (0.55 + 0.75 * sqrt(k)) * (1.0 - 0.7 * smoothstep(0.65, 1.0, k))
			_blob(f.p + [Vector2(0, 1), Vector2(-1, -1), Vector2(-2, -3)][layer], r * [1.0, 0.84, 0.52][layer], f.look + layer, k > 0.5, Color(FUME[layer], 0.9))


## 뿜는 불. 총구부터 끝까지 앞뒤 불을 이어 한 줄기로 찍는다. 굵기와 색이 나이를 따라 조금씩 바뀌어 이음매가 없다
func _draw_flames() -> void:
	var t := g.time_played
	var spots := []  # [자리, 겹마다의 반지름 다섯, 모양, 파란가, 찢어졌는가]
	var chain := []
	for b in g.bullets:
		if not b.flame:
			continue
		var now := _flame_at(b, t)
		if not chain.is_empty() and (absf(chain[-1][3] - now[3]) > 0.13 or chain[-1][4] != now[4]):
			_stream(chain, spots)
			chain = []
		chain.append(now)
	var p := g.player
	var gun: Dictionary = Data.WEAPONS[p.weapon]
	if gun.has("flame") and p.shot_t < 0.07 and p.reload_t <= 0.0 and not p.melee_out:  # 갓 나온 불을 총구에 잇는다
		var out := Vector2.from_angle(p.aim)
		if not chain.is_empty() and (absf(chain[-1][3] - t) > 0.13 or chain[-1][4] != gun.has("blue")):
			_stream(chain, spots)
			chain = []
		if chain.is_empty():
			chain.append([p.muzzle() + out * 14.0, 0.07, out.orthogonal(), t - 0.035, gun.has("blue")])
		chain.append([p.muzzle(), 0.0, out.orthogonal(), t, gun.has("blue")])
	_stream(chain, spots)
	for layer in 5:
		for s in spots:
			var r: float = s[1][layer]
			var tone: Color = (WHITE_HOT if s[3] else HOT)[mini(layer, 3)]
			if layer == 4:
				tone = Color("ffffff") if s[3] else Color("fffbe2")
			_blob(s[0] - Vector2(0, 7.0 if layer == 0 else 0.0), r, s[2] + layer, s[4] and layer < 2, tone)


## 한 줄기. 탄마다 퍼진 자리를 그대로 이으면 번개처럼 꺾이므로, 가운데 줄기는 앞뒤를 고르게 펴서 긋고 제자리의 불은 줄기에 붙은 덩이로 찍는다
func _stream(chain: Array, spots: Array) -> void:
	if chain.is_empty():
		return
	var spine := chain.map(func(c): return c[0])
	for turn in 5:
		var was := spine.duplicate()
		for i in range(1, was.size() - 1):
			spine[i] = (was[i - 1] + was[i] * 2.0 + was[i + 1]) / 4.0
		if was.size() > 2:  # 맨 끝이 혼자 삐죽 나가지 않게 앞선 흐름을 따른다
			spine[0] = (was[0] + (was[1] as Vector2) * 2.0 - was[2]) / 2.0
	for i in chain.size():
		var a: Array = chain[i]
		var k: float = a[1]
		var here := [spine[i], k, a[2], a[3], a[4]]
		if i + 1 < chain.size():
			var b: Array = chain[i + 1]
			_flow(here, [spine[i + 1], b[1], b[2], b[3], b[4]], spots)
		else:
			_flow(here, here, spots)
		if k > 0.12:  # 옆으로 퍼진 불. 줄기에서 돋아난 것처럼 줄기 쪽부터 두 덩이로 잇는다
			var r := (2.6 + 14.5 * pow(k, 0.9)) * (1.0 - 0.75 * smoothstep(0.76, 1.0, k))
			var off: Vector2 = ((a[0] as Vector2) - spine[i]).limit_length(r * 1.25)
			for n in 2:
				var q: float = r * [0.78, 0.6][n] * (1.0 + 0.25 * _grain(a[3], 77.0))
				spots.append([spine[i] + off * [0.5, 1.0][n] - Vector2(0, 10.0 * k * k), [q * smoothstep(0.6, 0.9, k), q, q * (0.72 - 0.3 * k), q * (0.46 - 0.62 * k), 0.0], int(absf(a[3]) * 60.0) + n, a[4], k > 0.72])


func _flow(a: Array, b: Array, spots: Array) -> void:
	var steps := maxi(1, ceili((a[0] as Vector2).distance_to(b[0]) / PLUME_STEP))
	for i in steps:
		var f := float(i) / steps
		var k: float = lerpf(a[1], b[1], f)
		var born: float = lerpf(a[3], b[3], f)
		var side: Vector2 = (a[2] as Vector2).lerp(b[2], f)
		var swell := 1.0 + _grain(born, 41.0) * 0.34 * minf(1.0, k * 2.5)  # 뭉게뭉게한 굵기
		var dying := smoothstep(0.76, 1.0, k)
		var r := (2.6 + 14.5 * pow(k, 0.9)) * swell * (1.0 - 0.75 * dying)
		var at: Vector2 = (a[0] as Vector2).lerp(b[0], f) + side * _grain(born, 17.0) * 6.0 * k - Vector2(0, 10.0 * k * k)
		var split := _grain(born + 5.0, 67.0)  # 심지는 멀어질수록 이 결을 따라 끊어진다
		var look := int(absf(born) * 60.0)
		spots.append([at, [r * smoothstep(0.55, 0.85, k), r, r * (0.8 - 0.34 * k), r * (0.62 - 0.62 * k) + split * 6.5 * k - 9.0 * smoothstep(0.62, 0.95, k), r * (0.4 - 0.75 * k)], look, a[4], k > 0.72])
		if k > 0.16 and k < 0.9 and i % 2 == 0:  # 옆으로 말려 나오는 혀. 줄기에 반쯤 묻혀 있어 따로 놀지 않는다
			var curl := sin(born * 58.0 + k * 5.0)
			var lick := r * (0.34 + 0.2 * _grain(born, 90.0))
			spots.append([at + side * curl * r * 0.8 - Vector2(0, 3.0 * k), [0.0, lick, lick * 0.55, 0.0, 0.0], look + 1, a[4], k > 0.72])


## 불길에서 튀는 불씨와 빛
func _sparks(dt: float) -> void:
	for f in fumes:
		f.t += dt
		f.v.x *= exp(-2.2 * dt)
		f.p += f.v * dt
	fumes = fumes.filter(func(f): return f.t < f.life)
	for b in g.bullets:
		if not b.flame:
			continue
		var blue: bool = b.has("blue")
		if randf() < dt * 7.0:
			part(b.p + Vector2(randf_range(-6, 6), randf_range(-6, 6)), b.v * randf_range(0.15, 0.5) + Vector2(randf_range(-30, 30), randf_range(-90, -20)), (WHITE_HOT if blue else HOT)[randi_range(2, 3)], [1.0, 1.0, 2.0].pick_random(), randf_range(0.3, 0.8), {"grav": -30.0, "drag": 1.6})
		var old: float = 1.0 - b.life / b.span
		if blue and old > 0.45 and randf() < dt * 13.0 and fumes.size() < 46:
			fumes.append({"p": b.p + Vector2(randf_range(-7, 7), randf_range(-10, 3)), "v": b.v * randf_range(0.1, 0.24) + Vector2(0, randf_range(-30, -16)), "t": 0.0, "life": randf_range(0.7, 1.25), "r": randf_range(8.0, 13.0), "look": randi() % 4})
		if g.event == "dark" and randf() < dt * 5.0:
			light(b.p, 58.0, Color(0.4, 0.7, 1.0, 0.4) if blue else Color(1.0, 0.5, 0.15, 0.4), 0.16)


## 큰 몸이 바닥에 닿았다
func _thud(c: Dictionary) -> void:
	c.erase("thud")
	g.shake(5.0)
	Sfx.play("stomp", 0.6)
	var far: float = c.get("h", 60.0) * 0.5
	for i in 5:
		dust(Vector2(c.x + randf_range(-far, far), Data.GROUND + c.d), 4)
	if c.has("giant"):  # 무거운 몸이 눌리며 먼지와 피가 옆으로 퍼진다
		var at := Vector2(c.x + c.face * (40.0 if int(c.giant) % 2 == 0 else -44.0), Data.GROUND + c.d)
		dust_ring(at, 58.0, 22)
		for i in 26:
			var side := 1.0 if i % 2 else -1.0
			bits.drop(at + Vector2(side * randf_range(10, 40), -8), Vector2(side * randf_range(30, 190), randf_range(-110, -20)), [0, 1, 1, 2][i % 4], at.y + randf_range(-10, 10))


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
		Spray.bit(self, p.p, s, p.look, c, p.soft)
	_draw_flakes()
	bits.draw_air(self)
	_draw_fumes()
	_draw_flames()
	_draw_strikes()
	_draw_cuts()
	var element_ := Status.main(g)
	for b in g.bullets:
		if b.has("slash"):  # 흑도가 날린 베기
			var fade := clampf(b.life * 6.0, 0.0, 1.0)
			var at: Vector2 = b.p
			draw_set_transform(at, b.v.angle(), Vector2(1.0, 1.0 if b.v.x >= 0.0 else -1.0))
			var look := int(g.time_played * 18.0) % 4
			for n in [2, 1, 0]:  # 뒤에 남는 두 겹의 잔상
				draw_texture_rect_region(SLASH, Rect2(-60 - n * 17, -48, 72, 96), Rect2(posmod(look + n, 4) * 72, n * 96, 72, 96), Color(1, 1, 1, fade))
			draw_set_transform(Vector2.ZERO)
			continue
		if b.flame:  # 불길은 _draw_flames 가 한꺼번에 그린다
			continue
		if b.has("shell"):  # 유탄
			_shot(5, b.p, b.v.angle())
			_wake(b, Color("9a948c"), 7.0, 5)
			continue
		if b.has("bolt"):
			continue
		if b.has("nail"):
			Spray.tail(self, Spray.NAIL if b.nail > 1 else Spray.SPIKE, b.p, b.v.angle(), 22.0 if b.nail > 1 else 17.0, b.from.distance_to(b.p) - 15.0, g.time_played)
			nail(self, b.p, b.v.angle(), b.nail > 1)
			continue
		if b.arrow and b.has("piercing"):  # 대물 저격총
			_tracer(b, 4)
			continue
		if b.arrow:
			var age: float = 1.0 + b.from.distance_to(b.p) / 700.0
			Holds.arrow(self, b.p, b.v.angle(), 1, b.has("burst"), 1.0, Color.WHITE, age)
			continue
		if b.has("home") or b.has("ice"):  # 유도 미사일
			_wake(b, Color("d8ecfa") * 1.2 if b.has("ice") else Color("c8c2bc") * 1.15, 13.0, 9)
			_exhaust(b, 11.0, b.has("ice"))
			_shot(8 if b.has("ice") else 7, b.p, b.v.angle())
			continue
		if b.blast > 0.0:
			_wake(b, Color("c8c2bc") * 1.15, 16.0, 10)
			_exhaust(b, 14.0, false)
			_shot(6, b.p, b.v.angle())
			continue
		if b.has("big"):
			continue
		if b.has("pellet"):
			_draw_pellet(b)
			continue
		if not b.turret and element_ != "":
			Status.tail(self, b, element_, g.time_played)
		else:
			_tracer(b, 0)
	_draw_flashes()
	_draw_fires()
	_draw_shock(self, "dome")
	_draw_bolts()
	_draw_clash()
	for b in g.bullets:
		if b.has("big"):
			_draw_slug(b)
	for who in rays:
		Ray.draw(self, rays[who], g.time_played, Vector2(g.cam_x - 330.0, g.cam_x + 330.0))
	_draw_bursts()
	_draw_aids()
	if flare.has("at"):
		Spray.burning(self, flare.at, g.time_played)
	for v in g.vials:
		var at := Game.vial_at(v)
		draw_texture_rect_region(HALF, Rect2(at.round() - Vector2(12, 12), Vector2(24, 24)), Rect2(posmod(int(v.t * 26.0), 16) * 24, 24, 24, 24))
	for s in g.shots:
		if s.has("blade"):
			_scalpel(s)
			continue
		s.round = 4  # 의사의 총알은 붉다
		_tracer(s, 0)
	_draw_goo()
	_draw_mists()
	if not g.blade.is_empty():
		Spray.whirl(self, g.blade.p, g.blade.t)
		Art.draw(self, "items", 0, Hitbox.ITEMS.find("knife2"), g.blade.p + Vector2.from_angle(g.blade.t * 16.0) * 2.0, 1, g.blade.t * 16.0)
	for n in g.nades:
		draw_rect(Rect2(roundf(n.p.x) - 3, roundf(Data.GROUND + n.d) - 1, 6, 2), Color(0, 0, 0, 0.4))
		thing(NADES.get(n.get("kind", ""), 0), Vector2(n.p.x, n.p.y + n.d), n.rot)
	for b in g.bombs:
		if b.t < Data.BOMB_WAIT:
			var up: float = b.t / Data.BOMB_WAIT * 420.0
			thing(9, Vector2(b.to.x - up * 0.25, Data.GROUND + b.to.y - up - 14.0), PI / 2.0 - 0.25)
	_draw_junk()
	_draw_stones()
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
		Spray.ring(self, r.p, r.r * (0.35 + 0.65 * (1.0 - pow(1.0 - k, 1.8))), 0.45 if r.has("flat") else 1.0, k, r.get("c", Color(1, 0.9, 0.7)), int(r.r * 7.0 + r.p.x))
	for n in nums:
		Ui.outlined(self, n.p.round(), n.t, n.c, Ui.FONT, Ui.SIZE)


## 바닥을 뒤집으며 밀려오는 물결. 솟은 높이가 뛰어넘어야 하는 높이다
func _ridge(w: Dictionary) -> void:
	var mat := 4 if g.backdrop.stage > 0 else 0
	for i in 6:
		var y := roundf(Data.GROUND + 9.0 + i * (Data.DEPTH - 6.0) / 5.0)
		var shift := float(posmod(i * 13, 24))
		var head := floorf((w.x * w.d + shift) / 24.0)
		for back in range(4, -2, -1):  # 솟는 자리는 바닥에 못 박혀 있고, 물결이 지나가는 만큼 솟았다 무너진다
			var spot := (head - back) * 24.0 - shift
			var age: float = (w.x * w.d - spot + 18.0) / 9.0
			var no := int(head - back)
			if age < 0.0 or age >= 7.0 or (int(age) in [0, 6] and posmod(no * 5 + i * 3, 7) < 4):
				continue
			var k := int(age) if w.life > 0.25 else maxi(int(age), 6 - int(w.life / 0.09))
			draw_set_transform(Vector2(spot * w.d, y), 0.0, Vector2(w.d, 1.0))
			draw_texture_rect_region(RIDGE, Rect2(-24, -34, 48, 40), Rect2(k * 48, (mat + posmod(no * 7 + i * 3, 4)) * 40, 48, 40))
	draw_set_transform(Vector2.ZERO)


const RIDGE := preload("res://art/ridge.png")  ## tools/gen_ridge.py


## 땅에서 삐죽 솟는 작은 조각. k: 0~1 솟았다 가라앉는 차례
func _slab_up(at: Vector2, k: float, look: int, dir: float, c: CanvasItem = self) -> void:
	var mat := 4 if g.backdrop.stage > 0 else 0
	c.draw_set_transform(at.round(), 0.0, Vector2(dir, 1.0))
	c.draw_texture_rect_region(THINGS, Rect2(-12, -18, 24, 22), Rect2(mini(4, int(k * 5.0)) * 24, 848 + (mat + look) * 22, 24, 22))
	c.draw_set_transform(Vector2.ZERO)


## 보스의 주먹이나 땅 울림: 바닥이 쪼개져 꺼지고 돌이 튀고, 먼지가 양옆으로 두 겹 밀려 나간다
func quake(at: Vector2) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y)
	for q in quakes:
		q.end = minf(q.end, q.t + 0.8)
	quakes.append({"at": p.round(), "t": 0.0, "look": randi() % 3, "end": QUAKE_TIME})
	light(p, 120.0, Color(1.0, 0.8, 0.55, 0.45), 0.14)
	stomps.append({"at": p.round(), "t": 0.0, "look": -1, "off": 0.0})
	stomps.append({"at": p.round(), "t": -0.05, "look": -1, "off": 34.0})
	scatter(p, 30, 44.0, 1.25)


const STOMP := preload("res://art/stomp.png")  ## tools/gen_stomp.py
const STOMP_CELL := Vector2(136, 60)
const STOMP_TIME := 7.0
var stomps: Array[Dictionary] = []  ## 거인이 찍은 자리 {at, t, look, off}. look 이 -1 이면 먼지만
var stones: Array[Dictionary] = []  ## 튀어 오른 돌조각 {p, v, floor, kind, rot, spin, t, life}


## 거인의 주먹이 바닥에 박혔다: 판이 꺼지고, 돌이 튀고, 낮은 먼지가 양옆으로 구른다
func stomp(at: Vector2) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y).round()
	for q in stomps:  # 겹쳐 찍히면 오래된 자리가 먼저 사라진다
		if q.at.distance_to(p) < 70.0 and not q.has("small"):
			q.t = maxf(q.t, STOMP_TIME - 0.6)
	stomps.append({"at": p, "t": 0.0, "look": randi() % 3, "off": 0.0})
	scatter(p, 22, 30.0, 1.0)


## 땅 밑을 파고 지나가는 자리: 금이 가고 잔돌이 들썩인다
func burrow(at: Vector2, hard := 0.6) -> void:
	var p := Vector2(at.x + randf_range(-3, 3), Data.GROUND + at.y + randf_range(-3, 3)).round()
	stomps.append({"at": p, "t": STOMP_TIME - 3.4, "look": randi() % 3, "off": 0.0, "small": true})
	scatter(p, 4, 12.0, hard)


const DIRT := [Color("2e241e"), Color("463629"), Color("6a5642"), Color("8a7256"), Color("a8906c")]


## 지뢰를 묻으며 퍼낸 흙
func dig(at: Vector2) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y)
	for i in 26:
		var side := randf_range(-1.0, 1.0)
		part(p + Vector2(side * 7.0, randf_range(-3, 1)), Vector2(side * randf_range(18, 62), -randf_range(40, 135)), DIRT[i % 5], 1.0 if i % 4 else 2.0, randf_range(0.35, 0.8), {"grav": 460.0, "floor": p.y + randf_range(-5, 6)})


const GRIT := [Color("1f2526"), Color("39423f"), Color("57625d"), Color("7b8780"), Color("a4aea4")]  ## 실내 바닥의 부스러기


## 큰 발이 땅을 박찬 자리: 흙덩이가 한쪽으로 튀고 먼지가 낮게 밀린다
func clods(at: Vector2, side: int, n: int, hard: float) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y)
	for i in n:
		part(p + Vector2(randf_range(-7, 7), randf_range(-4, 2)), Vector2(side * randf_range(20, 150), -randf_range(50, 170)) * hard, (DIRT if g.backdrop.stage == 0 else GRIT)[1 + i % 4], [2.0, 1.0, 3.0, 1.0, 2.0][i % 5], randf_range(0.35, 0.7), {"grav": 520.0, "bounce": true, "floor": p.y + randf_range(-6, 7)})
	for i in 1 + n / 3:
		puffs.append({"p": p + Vector2(randf_range(-9, 9), randf_range(-4, 5)), "v": Vector2(side * randf_range(20, 130), randf_range(-12, 4)) * hard, "t": 0.0, "life": randf_range(0.4, 0.75), "r": randf_range(4.0, 7.0) * hard})
	if n > 4:
		scatter(p, 2, 8.0, 0.55 * hard)


const GOUGE_TIME := 6.0
const GOUGE := [Color("14100f"), Color("241d1a"), Color("7d705f")]  ## 파인 속, 가장자리, 일어난 턱
const EMBER := [Color("fff6d0"), Color("ffd070"), Color("ff9a30"), Color("c8501c")]
var gouges: Array[Dictionary] = []  ## 뼈 손톱이 할퀸 바닥 {at, face, long, t, seed}


## 뼈 손톱이 바닥을 찍고 끌린다: 불꽃이 튀고 세 줄로 파인다
func claws(at: Vector2, face: int, long: float) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y).round()
	if gouges.size() > 24:
		gouges.pop_front()
	gouges.append({"at": p, "face": face, "long": long, "t": 0.0, "seed": randi() % 97})
	for i in 11:
		var hot := i % 4
		part(p + Vector2(randf_range(-6, 6), randf_range(-5, 3)), Vector2(-face * randf_range(30, 190), -randf_range(20, 150)), EMBER[hot], 2.0 if hot < 2 else 1.0, randf_range(0.16, 0.42), {"grav": 420.0, "bounce": true, "floor": p.y + randf_range(-4, 6)})
	light(p + Vector2(0, -6), 34.0, Color(1.0, 0.7, 0.35, 0.5), 0.1)


## 손톱 셋이 판 홈. 가운데가 두껍고 끝이 뾰족하며 군데군데 끊긴다
func _draw_gouges() -> void:
	for s in gouges:
		var a := clampf((GOUGE_TIME - s.t) / 1.5, 0.0, 1.0)
		var long: float = minf(s.long, 6.0 + s.t * 300.0)
		for k in 3:
			var reach := int(long * [0.8, 1.0, 0.68][k])
			for i in reach:
				if (i * 7 + k * 5 + s.seed) % 13 == 0:
					continue
				var u := float(i) / reach
				var thick := 1 + int(2.4 * sin(pow(u, 0.7) * PI))
				var q := Vector2(s.at.x - s.face * i, s.at.y - 5 + k * 4 + int(u * (k - 1) * 2.0))
				ground.draw_rect(Rect2(q, Vector2(1, thick)), Color(GOUGE[0 if u < 0.7 else 1], a))
				if thick > 1 and (i + k) % 3 != 0:
					ground.draw_rect(Rect2(q + Vector2(0, thick), Vector2.ONE), Color(GOUGE[2], a * 0.7))


## 땅속에서 터졌다: 흙기둥이 곧게 솟고 바닥이 패인다
func erupt(at: Vector2) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y)
	stomps.append({"at": p.round(), "t": 0.0, "look": randi() % 3, "off": 0.0})
	scatter(p, 16, 16.0, 1.15)
	for i in 70:
		var side := randf_range(-1.0, 1.0)
		var up := randf_range(120, 430)
		part(p + Vector2(side * 9.0, -2), Vector2(side * up * 0.24, -up), DIRT[i % 5], [1.0, 2.0, 1.0, 3.0][i % 4], randf_range(0.6, 1.3), {"grav": 640.0, "floor": p.y + randf_range(-9, 11)})


## 천장에서 떨어지는 먼지와 부스러기
func ceiling_dust() -> void:
	var at := Vector2(g.camera.position.x + randf_range(-320.0, 320.0), randf_range(34.0, 52.0))
	var floor_y := Data.GROUND + randf_range(0.0, Data.DEPTH)
	for i in randi_range(3, 7):
		part(at + Vector2(randf_range(-7, 7), 0), Vector2(randf_range(-6, 6), randf_range(10, 50)), [Color("8a938e"), Color("6a736f"), Color("a9b0a6")].pick_random(), randf_range(0.7, 1.5), randf_range(0.7, 1.3), {"grav": randf_range(110.0, 240.0), "floor": floor_y})
	if randf() < 0.3:
		scatter(Vector2(at.x, floor_y), 1, 3.0, 0.3)


## 바닥 재질 색의 돌조각을 흩뿌린다. 큰 것은 낮게, 잔 것은 높이 튄다
func scatter(at: Vector2, n: int, wide: float, hard: float) -> void:
	for i in n:
		if stones.size() > 130:
			return
		var kind: int = [5, 3, 4, 1, 5, 2, 4, 5, 0, 3, 4][i % 11]
		var side := randf_range(-1.0, 1.0)
		var light_ := 0.62 + kind * 0.09
		stones.append({"p": at + Vector2(side * wide, randf_range(-3, 1)), "v": Vector2(side * randf_range(50, 170) + randf_range(-20, 20), -randf_range(120, 290) * light_) * hard, "floor": at.y + randf_range(-13, 15), "kind": kind, "rot": randf() * 16.0, "spin": randf_range(-26, 26), "t": 0.0, "life": randf_range(2.6, 5.0) if kind < 4 else randf_range(1.2, 2.6)})


func _stones(dt: float) -> void:
	for q in stomps:
		q.t += dt
	for q in gouges:
		q.t += dt
	gouges = gouges.filter(func(q): return q.t < GOUGE_TIME)
	stomps = stomps.filter(func(q): return q.t < (STOMP_TIME if q.look >= 0 else 1.0))
	for s in stones:
		s.t += dt
		s.v.y += 780.0 * dt
		s.p += s.v * dt
		s.rot += s.spin * dt
		if s.p.y > s.floor:
			s.p.y = s.floor
			var hard: bool = s.v.y > 70.0
			s.v = Vector2(s.v.x * (0.55 if hard else 0.0), -s.v.y * 0.34 if hard else 0.0)
			s.spin = s.spin * 0.6 if hard else 0.0
	stones = stones.filter(func(s): return s.t < s.life)


## 무대마다 바닥 색이 다르다: 도로, 지하철 타일, 병원, 실험실
const FLOOR_TINT := [Color(0.66, 0.66, 0.72), Color(0.74, 0.84, 0.82), Color(0.84, 0.92, 0.9), Color(0.95, 1.0, 1.0)]
const CRATER_TINT := [Color(0.44, 0.42, 0.46), Color(0.7, 0.76, 0.74), Color(0.9, 0.94, 0.92), Color.WHITE]
const DUST_TINT := [Color(0.8, 0.79, 0.82), Color(0.78, 0.86, 0.84), Color(0.92, 0.97, 0.95), Color(1.0, 1.02, 1.02)]


func _draw_craters() -> void:
	for q in stomps:
		if q.look >= 0:
			var step := 0 if q.has("small") else mini(3, int(q.t / 0.035))
			ground.draw_texture_rect_region(STOMP, Rect2(q.at - STOMP_CELL / 2.0, STOMP_CELL), Rect2(Vector2(step, q.look) * STOMP_CELL, STOMP_CELL), Color(CRATER_TINT[g.backdrop.stage], clampf((STOMP_TIME - q.t) * 1.2, 0.0, 1.0)))
	for s in stones:
		if s.kind < 4:  # 바닥에 떨어지는 그늘
			var w: float = [9.0, 8.0, 6.0, 4.0][s.kind]
			ground.draw_rect(Rect2(roundf(s.p.x - w / 2.0), roundf(s.floor), w, 1), Color(0, 0, 0, clampf(0.45 - (s.floor - s.p.y) / 120.0, 0.1, 0.45)))


func _draw_stones() -> void:
	var tint: Color = FLOOR_TINT[g.backdrop.stage]
	for s in stones:
		if s.life - s.t < 0.5 and int(s.t * 14.0) % 2:
			continue
		var at: Vector2 = (s.p - Vector2(8, 10)).round()
		draw_texture_rect_region(STOMP, Rect2(at, Vector2(16, 16)), Rect2(posmod(int(s.rot), 16) * 16, 300 + s.kind * 16, 16, 16), tint)
	for q in stomps:
		if q.t < 0.0 or q.has("small"):
			continue
		var f := int(q.t / 0.036) if q.t < 0.18 else 5 + int((q.t - 0.18) / 0.062)
		if f < 14:
			for side in [-1.0, 1.0]:
				draw_set_transform(q.at + Vector2(side * q.off, 5.0), 0.0, Vector2(side, 1.0))
				draw_texture_rect_region(STOMP, Rect2(Vector2(2, -54), STOMP_CELL), Rect2(Vector2(f % 7, 3 + f / 7) * STOMP_CELL, STOMP_CELL), DUST_TINT[g.backdrop.stage])
	draw_set_transform(Vector2.ZERO)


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
		Spray.junk(self, int(q.kind), q.p - Vector2(0, 6), q.rot, Color(1, 1, 1, a))


## 날아가는 산성 덩어리
func _glob(at: Vector2, angle: float, t: float) -> void:
	draw_set_transform(at, angle, Vector2(1, -1 if absf(angle) > PI / 2.0 else 1))
	draw_texture_rect_region(GOO, Rect2(-36, -12, 48, 24), Rect2(int(t * 16.0) % 6 * 48, 292, 48, 24))
	draw_set_transform(Vector2.ZERO)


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
