class_name Pact
extends RefCounted
## 맺은 계약이 몸에 남긴 것: 가슴을 뚫고 나온 유리 조각, 발목의 쇠공, 핏빛 눈, 달아오른 총, 살갗을 타는 번개, 빨려드는 피.
## 그림은 art/pact.png (tools/gen_pact.py)

const ART := preload("res://art/pact.png")
const ORDER := ["blood", "flesh", "bone", "frenzy", "jam", "over"]
const LEASH := 25.0

var bits: Array[Dictionary] = []  ## {p, v, t, life, look, g, home}
var ball := Vector2(-999, 0)  ## 바닥에 끌리는 쇠공 (x, d)
var roll := 0.0
var arc_t := 0.0
var loading := false
var steam := 0.0


static func card(age: float) -> Rect2:
	var i := int(age * 9.0) % 8
	return Rect2(i % 4 * 150, i / 4 * 71, 150, 71)


static func smear(age: float) -> Rect2:
	var i := int(age * 8.0) % 8
	return Rect2(i % 2 * 300, 144 + i / 2 * 20, 300, 20)


static func sign(id: String, step: int) -> Rect2:
	return Rect2(602 + step * 65, ORDER.find(id) * 65, 64, 64)


func _bit(at: Vector2, v: Vector2, life: float, look: int, fall := 320.0, home := false) -> void:
	if bits.size() < 90:
		bits.append({"p": at, "v": v, "t": 0.0, "life": life, "look": look, "g": fall, "home": home})


func _chest(p: Player) -> Vector2:
	var s: Vector4 = Hitbox.SPINE[mini(p.frame(), Hitbox.SPINE.size() - 1)]
	return Vector2(p.x + (lerpf(s.x, s.z, 0.25) + 1.5) * p.face, p.y + p.d + lerpf(s.y, s.w, 0.25))


func tick(dt: float, g: Game) -> void:
	var p := g.player
	var mid := _chest(p)
	for b in bits:
		b.t += dt
		if b.home:  # 처음엔 튀었다가 몸으로 빨려든다
			b.v = b.v.lerp((mid - b.p) * 9.0, minf(1.0, dt * 9.0))
		else:
			b.v.y += b.g * dt
		b.p += b.v * dt
	bits = bits.filter(func(b): return b.t < b.life and not (b.home and b.t > 0.15 and b.p.distance_to(mid) < 7.0))
	if g.curses.is_empty() or g.phase != "fight":
		return
	if g.curses.has("bone"):
		var heel := p.x - p.face * 4.0
		if ball.x < -900.0 or absf(ball.x - heel) > 200.0:
			ball = Vector2(heel - p.face * 18.0, p.d)
		var was := ball
		var gap := Vector2(ball.x - heel, ball.y - p.d)
		if gap.length() > LEASH:
			ball = Vector2(heel, p.d) + gap.normalized() * lerpf(gap.length(), LEASH, 1.0 - exp(-14.0 * dt))
		roll += (ball.x - was.x) / 7.0
		if absf(ball.x - was.x) > 0.4 and randf() < dt * 14.0:
			_bit(Vector2(ball.x, Data.GROUND + ball.y - 1.0), Vector2(randf_range(-25, 25), randf_range(-45, -15)), 0.22, 1, 260.0)
	if g.curses.has("flesh") and g.hunger > Data.HUNGER_WAIT and randf() < dt * 16.0:  # 굶주리면 살갗에서 피가 배어 떨어진다
		_bit(mid + Vector2(randf_range(-6, 6), randf_range(-12, 14)), Vector2(randf_range(-18, 18), randf_range(-30, 5)), 0.55, 0)
	if g.curses.has("jam"):
		if loading and p.reload_t <= 0.0:
			steam = 0.5
		loading = p.reload_t > 0.0
		steam = maxf(0.0, steam - dt)
		if not p.melee_out and p.dash_t <= 0.0 and randf() < dt * (46.0 if steam > 0.0 else 22.0 if p.rest < 0.15 else 4.0):
			var at := p.pivot().lerp(p.muzzle(), randf_range(0.35, 0.9))
			_bit(at, Vector2(randf_range(-22, 22), randf_range(-70, -25)), randf_range(0.25, 0.5), 1, -50.0)
	if g.curses.has("over"):
		arc_t -= dt
		if arc_t < -1.3:
			arc_t = 0.36


## 처치한 적의 피가 몸으로 빨려 들어온다
func feed(from: Vector2) -> void:
	for i in 9:
		_bit(from + Vector2(randf_range(-6, 6), randf_range(-14, 10)), Vector2(randf_range(-90, 90), randf_range(-130, 10)), randf_range(0.6, 0.95), 0, 0.0, true)


## 맞으면 유리 심장이 깨져 튄다
func crack(p: Player) -> void:
	for i in 16:
		_bit(_chest(p), Vector2.from_angle(randf() * TAU) * randf_range(40, 170) + Vector2(0, -50), randf_range(0.35, 0.7), 2, 480.0)


func back(c: CanvasItem, g: Game) -> void:
	if not g.curses.has("bone") or ball.x < -900.0:
		return
	var p := g.player
	var a := Vector2(p.x - p.face * 3.0, p.y + p.d - 5.0)
	var b := Vector2(ball.x, Data.GROUND + ball.y - 4.0)
	c.draw_rect(Rect2((b + Vector2(-8, 2)).round(), Vector2(16, 3)), Color(0, 0, 0, 0.3))
	var slack := maxf(0.0, LEASH + 4.0 - a.distance_to(b)) * 0.25
	var n := 6
	for i in range(1, n):
		var u := float(i) / n
		var q := a.lerp(b, u) + Vector2(0, slack * sin(u * PI))
		q.y = minf(q.y, maxf(a.y, b.y) + 2.0)
		c.draw_set_transform(q, (b - a).angle())
		c.draw_texture_rect_region(ART, Rect2(-4, -3, 8, 6), Rect2(34 if i % 2 else 44, 232, 8, 6))
	c.draw_set_transform(b + Vector2(0, -3), snappedf(roll, PI / 8.0))
	c.draw_texture_rect_region(ART, Rect2(-8.5, -8.5, 17, 17), Rect2(0, 232, 17, 17))
	c.draw_set_transform(Vector2.ZERO)


func front(c: CanvasItem, g: Game) -> void:
	var p := g.player
	if p.dash_t <= 0.0 and p.spin_t <= 0.0 and g.phase == "fight":
		var chest := _chest(p)
		var now := g.time_played
		if g.curses.has("bone"):
			c.draw_texture_rect_region(ART, Rect2((Vector2(p.x - p.face * 3.0, p.y + p.d - 5.0) - Vector2(5.5, 4)).round(), Vector2(11, 8)), Rect2(20, 232, 11, 8))
		if g.curses.has("blood"):
			var beat := fmod(now, 1.0)
			var i := 1 if beat < 0.09 else 2 if beat < 0.18 else 1 if beat > 0.28 and beat < 0.36 else 3 if beat < 0.55 else 0
			c.draw_texture_rect_region(ART, Rect2((chest - Vector2(7.5, 7)).round(), Vector2(15, 14)), Rect2(70 + i * 16, 232, 15, 14))
		if g.curses.has("frenzy"):
			var s: Vector4 = Hitbox.SPINE[mini(p.frame(), Hitbox.SPINE.size() - 1)]
			var up := Vector2(s.x - s.z, s.y - s.w).normalized()
			var eye := Vector2(s.x, s.y) + up * 9.5 + Vector2(3.5, 0)
			c.draw_set_transform(Vector2(p.x + eye.x * p.face, p.y + p.d + eye.y).round(), 0.42 * p.face, Vector2(p.face, 1))
			c.draw_texture_rect_region(ART, Rect2(-16, -5, 20, 10), Rect2(140 + int(now * 14.0) % 6 * 21, 232, 20, 10))
			c.draw_set_transform(Vector2.ZERO)
		if g.curses.has("over") and arc_t > 0.0:
			var i := clampi(int((0.36 - arc_t) / 0.06), 0, 5)
			c.draw_texture_rect_region(ART, Rect2((Vector2(p.x, p.y + p.d - 30.0) - Vector2(22, 28)).round(), Vector2(44, 56)), Rect2(i * 45, 256, 44, 56))
	for b in bits:
		var i := int(b.t * 14.0) % 4 if b.look == 2 else 1 if b.home else clampi(int(b.t / b.life * 4.0) + int(b.look == 0), 0, 3)
		c.draw_texture_rect_region(ART, Rect2((b.p - Vector2(3.5, 3.5)).round(), Vector2(7, 7)), Rect2(270 + i * 8, 232 + b.look * 8, 7, 7))
