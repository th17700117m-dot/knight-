class_name Pet
extends RefCounted
## 데리고 다니는 펫. 한 번에 하나만 나온다. 생존자만 총과 근접 무기를 들고 체력이 있다.

var id: String
var x := 0.0
var y := Data.GROUND
var d := 36.0
var face := 1
var anim := 0.0
var breath := 0.0
var down_t := 0.0  ## 무릎 꿇은 뒤 지난 시간
var moving := false
var state := "idle"  ## idle, charge(멧돼지), down(쓰러진 생존자)
var cd := 0.0
var goal := 0.0
var struck: Array = []
var hp: float = Data.ALLY_HP
var flash := 0.0
var iframe := 0.0
var aim := 0.0
var stab_at := Vector2.ZERO
var ammo := {}
var reload_t := 0.0
var fire_cd := 0.0
var melee_cd := 0.0
var swing := 0.0
var strike_face := 1  ## 휘두르기 시작할 때 보던 쪽
var strike_t := -1.0  ## 휘두른 무기가 닿을 때까지 남은 시간
var swung := 9.0
var tilt := 0.0
var reload_len := 1.0
var recoil := 0.0
var think := 0.0
var close := false  ## 적이 붙어 근접 무기를 꺼내 들었다
var walking := false


static func make(kind: String, p: Player) -> Pet:
	var it := Pet.new()
	it.id = kind
	it.x = maxf(Data.WALL_X + 8.0, p.x - 40.0)
	it.d = p.d
	if kind in ["crow", "owl"]:
		it.y = Data.GROUND - 96.0
	return it


func flies() -> bool:
	return id == "crow" or id == "owl"


func up() -> bool:
	return id == "survivor" and state != "down"


func center() -> Vector2:
	return Vector2(x, y + d - 40.0)


func pivot() -> Vector2:
	return Vector2(x, y + d - 43.0)


func stab() -> float:
	return Game.stab_angle(self, stab_at)


func frame() -> int:
	var s: Dictionary = Hitbox.SETS[id]
	if id != "survivor":
		return posmod(int(anim / 8.0 * s.walk), s.walk) if moving or flies() else s.idle + int(breath * s.idles) % int(s.idles)
	if state == "down":
		return s.kneel + clampi(int(down_t / 0.5 * s.kneels), 0, s.kneels - 1)
	return posmod(int(anim / 8.0 * s.walk), s.walk) if moving else s.idle + int(breath * s.idles) % int(s.idles)


func tick(dt: float, g: Game) -> void:
	cd = maxf(0.0, cd - dt)
	flash = maxf(0.0, flash - dt)
	breath = fmod(breath + dt / Data.BREATH, 1.0)
	down_t = down_t + dt if state == "down" else 0.0
	iframe = maxf(0.0, iframe - dt)
	swing = maxf(0.0, swing - dt)
	swung += dt
	tilt = move_toward(tilt, 1.0 if reload_t > 0.0 and not close else 0.0, dt / 0.15)
	recoil = move_toward(recoil, 0.0, 45.0 * dt)
	match id:
		"crow": _crow(dt, g)
		"owl": _owl(dt, g)
		"boar": _boar(dt, g)
		"survivor": _survivor(dt, g)


## 주인공 등 뒤 자리로 걸어간다
func _follow(dt: float, g: Game, behind: float, speed: float) -> void:
	var p := g.player
	var tx := clampf(p.x - p.face * behind, Data.WALL_X + 8.0, Data.WORLD_W - 40.0)
	var td := clampf(p.d + (14.0 if p.d < Data.DEPTH * 0.5 else -14.0), 0.0, Data.DEPTH)
	moving = absf(tx - x) > 4.0
	if moving:
		var step := speed * (1.8 if absf(tx - x) > 90.0 else 1.0)
		face = 1 if tx > x else -1
		x = move_toward(x, tx, step * dt)
		anim += step * dt / 6.5
	else:
		face = p.face
	d = move_toward(d, td, 40.0 * dt)


func _fly(dt: float, to: Vector2, speed: float) -> void:
	var at := Vector2(x, y)
	var next := at.lerp(to, 1.0 - exp(-4.0 * dt))
	next = at + (next - at).limit_length(speed * dt)
	if absf(next.x - x) > 12.0 * dt:
		face = 1 if next.x > x else -1
	x = next.x
	y = next.y
	anim += dt * 11.0


## 까마귀: 멀리 떨어진 달러까지 날아가 주인공에게 끌어온다
func _crow(dt: float, g: Game) -> void:
	var p := g.player
	var best := {}
	for c in g.pickups:
		if c.age > 0.35 and c.age < Data.CASH_LIFE and not c.pull and absf(c.p.x - p.x) < Data.CROW_RANGE:
			if best.is_empty() or absf(c.p.x - x) < absf(best.p.x - x):
				best = c
	if best.is_empty():
		_fly(dt, Vector2(p.x + p.face * 26.0, p.y - 100.0), 420.0)
		d = move_toward(d, p.d, 60.0 * dt)
		return
	_fly(dt, best.p - Vector2(0, 8), 420.0)
	d = move_toward(d, best.d, 160.0 * dt)
	for c in g.pickups:
		if c.age > 0.35 and c.age < Data.CASH_LIFE and Vector2(c.p.x - x, c.p.y - y).length() < 34.0:
			c.pull = true


## 부엉이: 가장 위험한 적을 골라 표시한다
func _owl(dt: float, g: Game) -> void:
	var p := g.player
	_fly(dt, Vector2(p.x + p.face * 26.0, p.y - 100.0), 420.0)
	d = move_toward(d, p.d, 60.0 * dt)
	think -= dt
	if think > 0.0 and g.marked != null and not g.marked.dead:
		return
	think = 0.6
	g.marked = null
	var top := -1.0
	for z in g.zombies:
		if z.dead or not z.entered:
			continue
		# 가까울수록 위험하다. 이미 표시한 놈은 조금 더 붙잡아 둔다
		var s: float = Data.THREAT[z.type] - absf(z.x - p.x) / 400.0
		if s > top or g.marked == null:
			top = s
			g.marked = z


## 멧돼지: 뭉친 무리로 돌진해 넘어뜨린다
func _boar(dt: float, g: Game) -> void:
	if state == "charge":
		moving = true
		x = clampf(x + face * 430.0 * dt, Data.WALL_X + 8.0, Data.WORLD_W - 30.0)
		anim += dt * 26.0
		if randf() < dt * 30.0:
			g.fx.dust(Vector2(x - face * 14.0, Data.GROUND + d), 1)
		for z: Zombie in g.zombies.duplicate():
			if z.dead or struck.has(z) or z.type == "bird" or absf(z.x - x) > 24.0 + z.w / 2.0 or z.y < Data.GROUND - 20.0:
				continue
			struck.append(z)
			g.shake(3.0)
			g.damage_zombie(z, Data.BOAR_DMG * g.ally_mult() * Data.hp_mult(g.night), face * 150.0, z.center(), {"dir": Vector2(face, -0.6).normalized()})
			if not z.dead and not z.is_boss() and z.down <= 0.0:
				z.topple(face)
		if (goal - x) * face <= 0.0 or x >= Data.WORLD_W - 31.0 or x <= Data.WALL_X + 9.0:
			state = "idle"
		return
	_follow(dt, g, 46.0, 130.0)
	if cd > 0.0 or g.phase != "fight":
		return
	var pack := _pack(g)
	if pack.is_empty():
		return
	cd = Data.BOAR_CD
	state = "charge"
	struck = []
	face = 1 if pack.x > x else -1
	goal = pack.x + face * 90.0
	d = clampf(pack.d, 0.0, Data.DEPTH)
	Sfx.play("roar", 0.35)


## 화면 안에서 좁은 곳에 가장 많이 뭉친 자리
func _pack(g: Game) -> Dictionary:
	var near := g.zombies.filter(func(z): return not z.dead and z.down <= 0.0 and z.type != "bird" and absf(z.x - g.player.x) < 330.0)
	var out := {}
	var most := Data.BOAR_PACK - 1
	for a in near:
		var group := near.filter(func(z): return absf(z.x - a.x) < 45.0)
		if group.size() > most:
			most = group.size()
			out = {"x": a.x, "d": a.d}
	return out


## 다리를 절며 따라온다. 자리를 잡으면 주인공이 꽤 멀어질 때까지 그 자리에서 엄호한다
func _limp(dt: float, g: Game) -> void:
	var p := g.player
	var tx := clampf(p.x - 52.0, Data.WALL_X + 8.0, Data.WORLD_W - 40.0)
	var gap := absf(tx - x)
	walking = gap > (6.0 if walking else 70.0)
	moving = walking
	if walking:
		var step := g.move_speed() * Data.ALLY_SPEED * (1.35 if gap > 220.0 else 1.0)
		face = 1 if tx > x else -1
		x = move_toward(x, tx, step * dt)
		anim += step * dt / 5.0
	else:
		face = p.face
	var td := clampf(p.d + (14.0 if p.d < Data.DEPTH * 0.5 else -14.0), 0.0, Data.DEPTH)
	d = move_toward(d, td, 26.0 * dt)


func _survivor(dt: float, g: Game) -> void:
	if state == "down":
		moving = false
		return
	_limp(dt, g)
	fire_cd = maxf(-dt, fire_cd - dt)
	melee_cd = maxf(0.0, melee_cd - dt)
	if strike_t >= 0.0:
		strike_t -= dt
		if strike_t < 0.0 and g.ally_melee != "":
			face = strike_face
			g.melee_sweep(Data.MELEE[g.ally_melee], self, Data.ALLY_POWER * g.ally_mult())
	var near: Zombie = null
	for z in g.zombies:
		if not z.dead and z.entered and (near == null or absf(z.x - x) < absf(near.x - x)):
			near = z
	if near == null:
		stab_at = pivot() + Vector2(face * 100.0, 20.0)
		close = false
		_reload(dt, g)
		return
	face = 1 if near.x >= x else -1
	var m: Dictionary = Data.MELEE.get(g.ally_melee, {})
	var dist := absf(near.x - x)
	stab_at = near.center()
	# 붙으면 근접 무기를 꺼내고, 넉넉히 떨어져야 다시 총을 든다
	var far := float(m.get("reach", 0.0)) + near.w / 2.0
	close = not m.is_empty() and dist < far + (40.0 if close else 12.0) and absf(near.d - d) < Data.DEPTH * 0.6
	if close:
		if melee_cd <= 0.0 and dist < far and absf(near.d - d) < Data.LANE + float(m.wide):
			melee_cd = float(m.cd) * 1.3
			swing = Data.SWING
			swung = 0.0
			if m.style == "saw":
				g.melee_sweep(m, self, Data.ALLY_POWER * g.ally_mult())
			else:
				strike_t = Fight.wait(g.ally_melee, 1.0)
				strike_face = face
		return
	if _reload(dt, g):
		return
	var w: Dictionary = Data.WEAPONS[g.ally_gun]
	if dist > minf(Data.ALLY_RANGE, 9999.0 if w.has("heat") else float(w.speed) * float(w.life) * 0.9):  # 불꽃이나 산탄이 닿는 데까지
		return
	var part := near.part_rect("legs" if near.type == "armor" else "body").get_center()
	aim = Game.lob_angle(pivot(), part, w)
	if fire_cd > 0.0:
		return
	fire_cd = minf(0.0, fire_cd) + 1.6 / float(w.rate)
	ammo[g.ally_gun] = int(ammo[g.ally_gun]) - 1
	recoil = w.recoil
	var a := aim + deg_to_rad(randf_range(-1.0, 1.0))
	var dmg: float = w.dmg * g.damage_mult() * Data.ALLY_POWER * g.ally_mult()
	var from := pivot() + Vector2.from_angle(aim) * minf(float(w.len), dist * 0.5)
	if w.has("heat"):
		g.fire_laser(pivot(), a, w, dmg, true)
	else:
		for i in int(w.pellets):
			g.add_bullet(from, a + deg_to_rad(randf_range(-1.0, 1.0) * float(w.spread) * Data.ALLY_SPREAD), w, dmg, {"turret": true, "bounced": true})
			g.bullets[-1].erase("fall")
			g.bullets[-1].floor = Data.GROUND + maxf(d, near.d)
		if not w.has("arrow"):
			g.fx.muzzle(from, aim, float(w.recoil) * 0.6)
	Sfx.play(w.base, 0.45)


## 장전 중이거나 총이 없으면 true
func _reload(dt: float, g: Game) -> bool:
	if g.ally_gun == "":
		return true
	var w: Dictionary = Data.WEAPONS[g.ally_gun]
	var full := 30 if w.has("heat") else int(w.mag)
	if not ammo.has(g.ally_gun):
		ammo[g.ally_gun] = full
	if reload_t > 0.0:
		reload_t -= dt
		if reload_t <= 0.0:
			ammo[g.ally_gun] = full
	elif int(ammo[g.ally_gun]) <= 0:
		reload_t = float(w.reload) * (full if w.has("shell") else 1) * 1.3
		reload_len = float(w.reload) * 1.3
	return reload_t > 0.0


func hurt(dmg: float, from_x: float, g: Game) -> void:
	if not up() or iframe > 0.0:
		return
	var m: Dictionary = Data.MELEE.get(g.ally_melee, {})
	if m.has("block") and (from_x - x) * face >= 0.0:
		dmg *= 1.0 - float(m.block)
	hp -= dmg
	flash = 0.1
	iframe = 0.5
	g.fx.blood(center(), Vector2(signf(x - from_x), -0.5), 6, d)
	Sfx.play("hurt", 0.5)
	if hp <= 0.0:
		hp = 0.0
		state = "down"
		g.hud.toast("생존자가 쓰러졌다")
