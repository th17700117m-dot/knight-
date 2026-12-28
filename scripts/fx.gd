class_name Fx
extends Node2D
## 타격감 담당: 피, 탄피, 불꽃, 폭발, 피해 숫자, 총알 그리기. 바닥 핏자국은 계속 남는다.

const MAX_PARTS := 700
const MAX_STAINS := 500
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
	var n := int(8 + z.w * 0.8)
	blood(c, dir, n, z.d)
	var skin: Color = Actors.SKIN[z.type]
	for i in int(4 + z.w * 0.3):
		var v := dir * randf_range(20, 130) + Vector2(randf_range(-80, 80), randf_range(-190, -50))
		part(c + Vector2(randf_range(-4, 4), randf_range(-z.h * 0.4, z.h * 0.4)), v,
			skin if i % 2 == 0 else Actors.CLOTH[z.type], randf_range(3, 5), 2.6, {"bounce": true, "floor": Data.GROUND + z.d})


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


func splat(at: Vector2) -> void:
	for i in 7:
		part(at, Vector2(randf_range(-60, 60), randf_range(-100, -20)), Color("9ed04a"), 2.0, 0.4)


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
	ghosts.append({"x": p.x, "y": p.y + p.d, "life": 0.16})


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
	for f in g.fires:
		for i in 5:
			var h := 4.0 + 5.0 * absf(sin(f.t * 9.0 + i * 1.9 + f.x)) * minf(1.0, f.t)
			ground.draw_rect(Rect2(roundf(f.x) - 13 + i * 5, roundf(Data.GROUND + f.d - h), 5, roundf(h)), Color("e0581c") if i % 2 == 0 else Color("ffb040"))


func _draw() -> void:
	for h in ghosts:
		draw_rect(Rect2(roundf(h.x) - 5, roundf(h.y) - 26, 10, 26), Color(0.5, 0.75, 1.0, h.life * 2.2))
	for p in parts:
		var s: float = maxf(1.0, roundf(p.s))
		var c: Color = p.c
		if p.life < 0.3:
			c.a *= p.life / 0.3
		draw_rect(Rect2((p.p - Vector2(s, s) / 2.0).round(), Vector2(s, s)), c)
	for b in g.bullets:
		if b.flame:
			var k: float = 1.0 - b.life / 0.42
			var s := roundf(3.0 + k * 9.0)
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
		var c := Color("9fe8ff") if b.turret else (Color("ff9a50") if g.perk("fire") > 0 else Color("ffe9a0"))
		draw_line(tail, b.p, Color(c, 0.45), 2.0)
		draw_line(tail.lerp(b.p, 0.5), b.p, c, 1.0 if b.turret else 2.0)
	for b in g.beams:
		draw_line(b.a, b.b, Color(0.2, 0.75, 1.0, 0.35), 8.0)
		draw_line(b.a, b.b, Color(0.5, 0.95, 1.0, 0.8), 4.0)
		draw_line(b.a, b.b, Color.WHITE, 1.0)
	for s in g.shots:
		draw_line(s.p - s.v.normalized() * 12.0, s.p, Color("ff7a50"), 2.0)
	for s in g.spits:
		var at := Vector2(s.p.x, s.p.y + s.d)
		draw_rect(Rect2(roundf(s.p.x) - 3, roundf(Data.GROUND + s.d) - 1, 6, 2), Color(0, 0, 0, 0.4))
		draw_rect(Rect2((at - Vector2(3, 3)).round(), Vector2(6, 6)), Color("6f9a2c"))
		draw_rect(Rect2((at - Vector2(2, 2)).round(), Vector2(3, 3)), Color("c6f06a"))
	for n in g.nades:
		draw_rect(Rect2(roundf(n.p.x) - 3, roundf(Data.GROUND + n.d) - 1, 6, 2), Color(0, 0, 0, 0.4))
		draw_set_transform(Vector2(n.p.x, n.p.y + n.d).round(), n.rot)
		draw_rect(Rect2(-3, -3, 6, 6), Color("4f7a3e"))
		draw_rect(Rect2(-1, -5, 3, 2), Color("d8d0c0"))
		draw_set_transform(Vector2.ZERO)
	for c in g.cars:
		var land := Vector2(c.to.x, Data.GROUND + c.to.y)
		for i in 2:
			draw_rect(Rect2(land.x - 34 + i * 4, land.y - 9 + i * 2, 68 - i * 8, 18 - i * 4), Color(1.0, 0.25, 0.2, 0.18 + 0.12 * sin(c.t * 40.0)))
		var a: Vector2 = Vector2(c.from.x, c.from.y + c.d0)
		var at: Vector2 = a.lerp(land, c.t) - Vector2(0, sin(c.t * PI) * 90.0)
		draw_set_transform(at.round(), c.t * 5.0)
		draw_rect(Rect2(-24, -8, 48, 12), Color("5a3a38"))
		draw_rect(Rect2(-13, -17, 26, 10), Color("4a3032"))
		draw_rect(Rect2(-10, -15, 9, 7), Color("20222c"))
		for k in [-17, 9]:
			draw_rect(Rect2(k, 1, 8, 7), Color("121219"))
		draw_set_transform(Vector2.ZERO)
	for w in g.waves:
		# 바닥 전체를 훑고 지나가니 점프로 넘어야 한다
		for i in 8:
			var x := roundf(w.x) + (i % 2) * 4 - 2
			var y := Data.GROUND + i * Data.DEPTH / 7.0
			draw_rect(Rect2(x - 7, y - 5, 14, 5), Color("a89a80"))
			draw_rect(Rect2(x - 4, y - 11, 8, 11), Color("d8caa8"))
	for r in rings:
		var k: float = 1.0 - r.life / r.max
		draw_arc(r.p, r.r * (0.35 + 0.65 * k), 0, TAU, 28, Color(1, 0.9, 0.7, 1.0 - k), 3.0 * (1.0 - k) + 1.0)
	for n in nums:
		Ui.outlined(self, n.p.round(), n.t, n.c, Ui.BOLD if n.big else Ui.SMALL, 12 if n.big else 10)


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
		glow.draw_texture_rect(light_tex, Rect2(x - 80, Data.GROUND - 130, 160, 190), false, c)
