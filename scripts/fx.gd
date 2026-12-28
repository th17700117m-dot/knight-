class_name Fx
extends Node2D
## 타격감 담당: 피, 탄피, 불꽃, 폭발, 피해 숫자, 총알 그리기. 바닥 핏자국은 계속 남는다.

const MAX_PARTS := 700
const MAX_STAINS := 700
const MAX_CORPSES := 26
const CORPSE_TIME := 14.0
const BLOOD := [Color("7a1620"), Color("981f2a"), Color("55101a")]
const CASINGS := {"pistol": Color("e0b050"), "smg": Color("e0b050"), "shotgun": Color("c8402f"),
	"rifle": Color("d8a040"), "sniper": Color("f0c860"), "lmg": Color("e0b050"), "rpg": Color("6a6f58")}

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
var corpses: Array[Dictionary] = []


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
	glow.draw.connect(_draw_glow)


func part(p: Vector2, v: Vector2, col: Color, size: float, life: float, opt := {}) -> void:
	if parts.size() >= MAX_PARTS:
		parts.pop_front()
	parts.append({"p": p, "v": v, "c": col, "s": size, "life": life, "max": life,
		"grav": opt.get("grav", 500.0), "stain": opt.get("stain", false),
		"bounce": opt.get("bounce", false), "drag": opt.get("drag", 0.0), "floor": opt.get("floor", Data.GROUND + Data.DEPTH * 0.5)})


func light(p: Vector2, r: float, col: Color, life: float) -> void:
	lights.append({"p": p, "r": r, "c": col, "life": life, "max": life})


func blood(at: Vector2, dir: Vector2, n: int, d: float) -> void:
	for i in n:
		var v := dir.rotated(randf_range(-0.6, 0.6)) * randf_range(40, 210) + Vector2(0, randf_range(-70, 10))
		part(at, v, BLOOD.pick_random(), randf_range(1, 3), 1.2, {"stain": true, "floor": Data.GROUND + d})


func gore(z: Zombie, dir: Vector2) -> void:
	var c := z.center()
	var n := int(16 + z.w * 0.9)
	blood(c, dir, n, z.d)
	var skin: Color = Actors.SKIN[z.type]
	for i in int(6 + z.w * 0.3):
		var v := dir * randf_range(20, 130) + Vector2(randf_range(-80, 80), randf_range(-190, -50))
		part(c + Vector2(randf_range(-4, 4), randf_range(-z.h * 0.4, z.h * 0.4)), v,
			skin if i % 2 == 0 else Actors.CLOTH[z.type], randf_range(3, 5), 2.6, {"bounce": true, "floor": Data.GROUND + z.d})


## 쓰러진 몸은 잠깐 바닥에 남는다
func corpse(z: Zombie, dir: int) -> void:
	if corpses.size() >= MAX_CORPSES:
		corpses.pop_front()
	if z.crawl:  # 엎드린 채로 죽는다
		corpses.append({"id": z.sheet(), "row": z.row(), "x": z.x, "y": z.y, "d": z.d, "face": z.face, "t": 1.0, "low": true})
		return
	corpses.append({"id": z.sheet(), "row": z.row(), "x": z.x, "y": z.y, "d": z.d, "face": z.face,
		"dir": z.fall_dir if z.down > 0.0 else dir, "h": z.tall, "t": 1.0 if z.down > 0.0 else 0.0})


func gore_player(p: Player) -> void:
	blood(p.pivot(), Vector2.UP, 26, p.d)


func casing(at: Vector2, face: int, weapon: String, floor_y: float) -> void:
	part(at, Vector2(-face * randf_range(30, 80), randf_range(-150, -90)), CASINGS[weapon],
		3.0 if weapon in ["shotgun", "sniper"] else 2.0, 5.0, {"bounce": true, "floor": floor_y})


func muzzle(at: Vector2, angle: float, power: float) -> void:
	light(at, 34.0 + power * 7.0, Color(1.0, 0.75, 0.35, 0.75), 0.06)
	for i in int(2 + power):
		part(at, Vector2.from_angle(angle + randf_range(-0.4, 0.4)) * randf_range(60, 240),
			[Color("fff2b0"), Color("ffb040")].pick_random(), randf_range(1, 3), 0.09, {"grav": 0.0})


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


const ACID := [Color("e0a8ff"), Color("b050f0"), Color("7a2cb8")]


## 산성 침이 바닥에 터진다
func acid(at: Vector2) -> void:
	var p := Vector2(at.x, Data.GROUND + at.y)
	light(p, 95.0, Color(0.7, 0.3, 1.0, 0.9), 0.35)
	rings.append({"p": p, "r": Data.ACID_RADIUS, "life": 0.28, "max": 0.28, "c": Color("d090ff"), "flat": true})
	for i in 34:
		var a := randf() * TAU
		part(p + Vector2(cos(a) * randf_range(0, 14), 0), Vector2(cos(a) * randf_range(20, 130), randf_range(-190, -30)), ACID.pick_random(), randf_range(2, 5), randf_range(0.3, 0.7), {"grav": 420.0, "floor": p.y + randf_range(-6, 6)})
	for i in 9:
		_stain(p + Vector2(randf_range(-24, 24), randf_range(-9, 9)), Color(0.42, 0.14, 0.62, 0.55), Vector2(randf_range(8, 20), randf_range(2, 4)))


## 불이 안 통하는 적: 불꽃이 튕기고 "면역"이 뜬다
func no_burn(z: Zombie, at: Vector2) -> void:
	part(at, Vector2(randf_range(-40, 40), randf_range(-80, -20)), Color("9a9490"), 2.0, 0.3, {"grav": -30.0})
	if g.time_played - z.told > 0.7:
		z.told = g.time_played
		nums.append({"p": Vector2(z.x - 9, z.y + z.d - z.h - 4), "v": Vector2(0, -30), "t": "면역", "c": Color("e8d858"), "life": 0.6, "big": false})


## 들고 있던 무기를 떨어뜨린다
func drop(z: Zombie) -> void:
	if z.arm == "":
		return
	var hand := z.hand()
	if corpses.size() >= MAX_CORPSES:
		corpses.pop_front()
	corpses.append({"arm": z.arm, "x": hand.x, "y": hand.y - z.d, "d": z.d, "t": 0.0, "rot": hand.z, "face": z.face})
	z.arm = ""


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


## 액체 질소: 앞으로 하얀 냉기가 깔린다
func frost(p: Player) -> void:
	light(Vector2(p.x + p.face * 120.0, Data.GROUND + p.d - 20.0), 260.0, Color(0.5, 0.8, 1.0, 0.6), 0.5)
	for i in 110:
		var at := Vector2(p.x + p.face * randf_range(8, 40), Data.GROUND + randf() * Data.DEPTH - randf_range(0, 34))
		part(at, Vector2(p.face * randf_range(120, 620), randf_range(-24, 12)), [Color("eaf8ff"), Color("a8dcff"), Color("d0ecff", 0.7)].pick_random(), randf_range(2, 6), randf_range(0.35, 0.8), {"grav": 0.0, "drag": 1.6})
	for i in 12:
		_stain(Vector2(p.x + p.face * randf_range(20, Data.NITRO_RANGE), Data.GROUND + randf() * Data.DEPTH), Color(0.75, 0.9, 1.0, 0.25), Vector2(randf_range(14, 34), randf_range(2, 4)))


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
		stains.pop_front()
	stains.append({"r": Rect2((p - Vector2(size.x / 2.0, 0)).round(), size.round()), "c": col})


func tick(dt: float) -> void:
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
		c.t += dt
		c.y = minf(Data.GROUND, c.y + 260.0 * dt)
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
	ground.queue_redraw()
	glow.queue_redraw()
	queue_redraw()


func _draw_ground() -> void:
	for s in stains:
		ground.draw_rect(s.r, s.c)
	for c in corpses:
		var k := minf(1.0, c.t / 0.32)
		var tint := Color(0.72, 0.7, 0.74, clampf((CORPSE_TIME - c.t) / 2.0, 0.0, 1.0))
		var at := Vector2(c.x, c.y + c.d)
		if c.has("arm"):
			var fallen: bool = c.y >= Data.GROUND
			Art.draw_held(ground, c.arm, at + Vector2(0, -2), 0.12 if fallen else c.rot + c.t * 14.0, c.face, tint)
			continue
		if c.has("low"):
			Art.draw(ground, c.id, c.row, 14, at, c.face, 0.0, tint)
			continue
		var lying := 8 if c.id == "final1" else 10
		if c.id == "dog":  # 배를 보이고 눕는다
			Art.draw(ground, c.id, c.row, lying, at - Vector2(0, 24.0 * k), c.face, PI * k * c.dir, tint)
		else:
			Art.draw(ground, c.id, c.row, lying, at + Vector2(-c.dir * c.h * 0.4 * k, -5.0 * k), c.face, k * k * PI / 2.0 * c.dir, tint)


func _draw() -> void:
	for h in ghosts:
		Art.draw(self, "hero", 0, h.frame, h.p, h.face, 0.0, Color(0.6, 0.8, 1.0, h.life * 2.2))
	for p in parts:
		var s: float = maxf(1.0, roundf(p.s))
		var c: Color = p.c
		if p.life < 0.3:
			c.a *= p.life / 0.3
		draw_rect(Rect2((p.p - Vector2(s, s) / 2.0).round(), Vector2(s, s)), c)
	for b in g.bullets:
		if b.flame:
			var k: float = 1.0 - b.life / 0.42
			var s := roundf(4.0 + k * 14.0)
			draw_rect(Rect2((b.p - Vector2(s, s) / 2.0).round(), Vector2(s, s)), Color([Color("fff0a0"), Color("ffa030"), Color("d8481c")][clampi(int(k * 3.0), 0, 2)], 0.85 - k * 0.4))
			continue
		if b.arrow:
			draw_set_transform(b.p.round(), b.v.angle())
			draw_rect(Rect2(-14, 0, 14, 1), Color("b08a5a"))
			draw_rect(Rect2(0, -1, 3, 3), Color("d8dce8"))
			draw_rect(Rect2(-15, -1, 3, 3), Color("c04a40"))
			draw_set_transform(Vector2.ZERO)
			continue
		if b.blast > 0.0:
			draw_set_transform(b.p.round(), b.v.angle())
			draw_rect(Rect2(-8, -2, 9, 4), Color("6a7450"))
			draw_rect(Rect2(1, -1, 3, 2), Color("c8402f"))
			draw_rect(Rect2(-16, -1, 8, 2), Color("ffb040"))
			draw_set_transform(Vector2.ZERO)
			continue
		var tail: Vector2 = b.p - b.v.normalized() * minf(b.o.distance_to(b.p) + 4.0, 26.0)
		var c := Color("9fe8ff") if b.turret or b.has("arc") else (Color("ff9a50") if g.perk("fire") > 0 else Color("ffe9a0"))
		draw_line(tail, b.p, Color(c, 0.45), 2.0)
		draw_line(tail.lerp(b.p, 0.5), b.p, c, 1.0 if b.turret else 2.0)
	for b in g.beams:
		if b.has("arc"):
			var pts := PackedVector2Array([b.a])
			for i in range(1, 6):
				pts.append(b.a.lerp(b.b, i / 6.0) + Vector2(randf_range(-7, 7), randf_range(-7, 7)))
			pts.append(b.b)
			draw_polyline(pts, Color(0.35, 0.7, 1.0, 0.5), 4.0)
			draw_polyline(pts, Color(0.85, 0.97, 1.0), 1.5)
			continue
		draw_line(b.a, b.b, Color(0.2, 0.75, 1.0, 0.35), 8.0)
		draw_line(b.a, b.b, Color(0.5, 0.95, 1.0, 0.8), 4.0)
		draw_line(b.a, b.b, Color.WHITE, 1.0)
	for s in g.shots:
		draw_line(s.p - s.v.normalized() * 12.0, s.p, Color("ff7a50"), 2.0)
	for a in g.acids:
		_mark(a.to, Data.ACID_RADIUS, a.t / Data.ACID_TIME, Color("c060ff"))
		# 하늘로 솟았다가 표시된 자리로 내리꽂힌다
		var land := Vector2(a.to.x, Data.GROUND + a.to.y)
		var up: float = a.t / 0.4
		var fall: float = (a.t - Data.ACID_TIME + 0.32) / 0.32
		if up < 1.0:
			_glob(a.from.lerp(Vector2(lerpf(a.from.x, a.to.x, 0.25), a.from.y - 330.0), up), Vector2.UP)
		elif fall > 0.0:
			_glob((land - Vector2(0, 330)).lerp(land, fall), Vector2.DOWN)
	for n in g.nades:
		if n.has("foe") and n.foe > 0.0:
			_mark(n.to, Data.BIRD_BLAST, 1.0 - n.t / Data.BIRD_FALL, Color("ff5040"))
		draw_rect(Rect2(roundf(n.p.x) - 3, roundf(Data.GROUND + n.d) - 1, 6, 2), Color(0, 0, 0, 0.4))
		draw_set_transform(Vector2(n.p.x, n.p.y + n.d).round(), n.rot)
		match n.get("kind", ""):
			"fire":  # 불붙은 천이 달린 병
				draw_rect(Rect2(-3, -2, 6, 7), Color("6a8a4a"))
				draw_rect(Rect2(-1, -6, 2, 4), Color("8aa860"))
				draw_rect(Rect2(-2, -9, 4, 4), Color("ffb040"))
				draw_rect(Rect2(-1, -8, 2, 2), Color("fff0a0"))
			"flash":
				draw_rect(Rect2(-2, -5, 4, 10), Color("8a90a4"))
				draw_rect(Rect2(-2, -2, 4, 2), Color("d8dce8"))
			_:
				draw_rect(Rect2(-3, -3, 6, 6), Color("4f7a3e"))
				draw_rect(Rect2(-1, -5, 3, 2), Color("d8d0c0"))
		draw_set_transform(Vector2.ZERO)
	for b in g.bombs:
		if b.t < Data.BOMB_WAIT:
			_mark(b.to, 40.0, 1.0 - b.t / Data.BOMB_WAIT, Color("ffc040"))
			var up: float = b.t / Data.BOMB_WAIT * 420.0
			draw_set_transform(Vector2(b.to.x - up * 0.25, Data.GROUND + b.to.y - up).round(), 0.25)
			draw_rect(Rect2(-4, -9, 8, 15), Color("4a5244"))
			draw_rect(Rect2(-4, -9, 3, 15), Color("6e7a64"))
			draw_rect(Rect2(-2, 6, 4, 3), Color("c8402f"))
			draw_rect(Rect2(-6, -14, 12, 5), Color("3a4036"))
			draw_set_transform(Vector2.ZERO)
	for c in g.cars:
		var land := Vector2(c.to.x, Data.GROUND + c.to.y)
		for i in 2:
			draw_rect(Rect2(land.x - 60 + i * 6, land.y - 11 + i * 3, 120 - i * 12, 22 - i * 6), Color(1.0, 0.25, 0.2, 0.18 + 0.12 * sin(c.t * 40.0)))
		var a: Vector2 = Vector2(c.from.x, c.from.y + c.d0)
		var at: Vector2 = a.lerp(land, c.t) - Vector2(0, sin(c.t * PI) * 80.0)
		Art.draw(self, "car", 0, 0, at, 1, c.t * 5.0)
	for w in g.waves:
		# 바닥 전체를 훑고 지나가니 점프로 넘어야 한다
		for i in 8:
			var x := roundf(w.x) + (i % 2) * 4 - 2
			var y := Data.GROUND + i * Data.DEPTH / 7.0
			draw_rect(Rect2(x - 10, y - 6, 20, 6), Color("a89a80"))
			draw_rect(Rect2(x - 5, y - 15, 10, 15), Color("d8caa8"))
	for r in rings:
		var k: float = 1.0 - r.life / r.max
		if r.has("flat"):
			draw_set_transform(r.p, 0.0, Vector2(1.0, 0.45))
		draw_arc(r.p if not r.has("flat") else Vector2.ZERO, r.r * (0.35 + 0.65 * k), 0, TAU, 28, Color(r.get("c", Color(1, 0.9, 0.7)), 1.0 - k), 3.0 * (1.0 - k) + 1.0)
		draw_set_transform(Vector2.ZERO)
	for n in nums:
		Ui.outlined(self, n.p.round(), n.t, n.c, Ui.BOLD if n.big else Ui.SMALL, 12 if n.big else 10)


## 곧 터질 자리. 안쪽 원이 다 차면 터진다. at은 바닥 위치(x, 깊이)
func _mark(at: Vector2, r: float, k: float, col: Color) -> void:
	draw_set_transform(Vector2(at.x, Data.GROUND + at.y).round(), 0.0, Vector2(1.0, 0.55))
	draw_circle(Vector2.ZERO, r, Color(col, 0.16))
	draw_circle(Vector2.ZERO, r * clampf(k, 0.0, 1.0), Color(col, 0.28))
	draw_arc(Vector2.ZERO, r, 0, TAU, 36, Color(col, 0.75 + 0.25 * sin(k * 40.0)), 2.0)
	draw_set_transform(Vector2.ZERO)


## 날아가는 산성 덩어리와 꼬리
func _glob(at: Vector2, dir: Vector2) -> void:
	for i in 7:
		var p := at - dir * i * 7.0
		var s := roundf(13.0 - i * 1.7)
		draw_rect(Rect2((p - Vector2(s, s) / 2.0).round(), Vector2(s, s)), Color(ACID[mini(2, i / 2)], 1.0 - i * 0.12))
	draw_rect(Rect2((at - Vector2(3, 3)).round(), Vector2(5, 5)), Color("f8e4ff"))


func _draw_glow() -> void:
	for l in lights:
		var k: float = l.life / l.max
		var c: Color = l.c
		c = Color(c.r * c.a * k, c.g * c.a * k, c.b * c.a * k)
		glow.draw_texture_rect(light_tex, Rect2(l.p - Vector2(l.r, l.r), Vector2(l.r, l.r) * 2.0), false, c)
	for x: int in Backdrop.LAMPS:
		var c: Color = [Color(0.24, 0.18, 0.09), Color(0.1, 0.17, 0.15), Color(0.13, 0.17, 0.2)][g.backdrop.stage]
		if x == 640 and fmod(g.time_played, 5.0) < 0.5 and fmod(g.time_played, 0.12) < 0.06:
			continue  # 고장 난 등이 깜빡인다
		glow.draw_texture_rect(light_tex, Rect2(x - 120, Data.GROUND - 190, 240, 300), false, c)
