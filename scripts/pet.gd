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
var sidling := false
var walking := false
var vel := Vector2.ZERO  ## 지금 움직이는 속도. 천천히 붙고 천천히 멈춘다
var act := ""  ## 가만히 있을 때 하는 짓
var act_t := 0.0
var act_len := 1.0
var spot := Vector2.ZERO  ## 부엉이가 앉은(앉을) 자리
var prey: Zombie = null  ## 부엉이가 덮치는 적
var struck_t := 9.0  ## 부엉이가 할퀸 뒤 지난 시간
var roost := Vector2.ZERO  ## 멧돼지가 어슬렁거릴 자리 (주인공에서 잰 거리)


static func make(kind: String, p: Player) -> Pet:
	var it := Pet.new()
	it.id = kind
	it.x = maxf(Data.WALL_X + 8.0, p.x - 40.0)
	it.d = p.d
	if kind == "crow":
		it.y = Data.GROUND - 96.0
		it.state = "fly"
	if kind == "owl":
		it.d = 0.0
		it.y = 20.0
		it.state = "home"
	return it


func flies() -> bool:
	return id == "owl" or id == "crow" and state != "stand"


func up() -> bool:
	return id == "survivor" and state != "down" and state != "rise"


func center() -> Vector2:
	return Vector2(x, y + d - 40.0)


func pivot() -> Vector2:
	return Vector2(x, y + d - 43.0)


## 그려진 총의 총구. 주인공과 같은 셈을 쓴다
func muzzle(gun: String) -> Vector2:
	var m := Holds.muzzle(gun, Holds.local(aim, face))
	return pivot() + Vector2(m.x * face, m.y)


func stab() -> float:
	return Game.stab_angle(self, stab_at)


func frame() -> int:
	var s: Dictionary = Hitbox.SETS[id]
	if id == "crow" or id == "owl":
		return _wing_frame(s)
	if act in ["sniff", "dig"] and not moving and state == "idle":
		return s[act] + int(act_t * 9.0) % int(s[act + "s"])
	if id != "survivor":
		return posmod(int(anim / 8.0 * s.walk), s.walk) if moving else s.idle + int(breath * s.idles) % int(s.idles)
	if state == "rise":  # 쓰러진 순서를 거꾸로 밟는다
		return s.kneel + clampi(int((1.0 - down_t / Data.ALLY_RISE) * s.kneels), 0, s.kneels - 1)
	if state == "down":
		var n := int(down_t * 16.0)
		return s.kneel + n if n < s.kneels else s.gasp + int((down_t - s.kneels / 16.0) * 5.0) % int(s.gasps)
	return posmod(int(anim / 8.0 * s.walk), s.walk) if moving else s.idle + int(breath * s.idles) % int(s.idles)


func tick(dt: float, g: Game) -> void:
	cd = maxf(0.0, cd - dt)
	flash = maxf(0.0, flash - dt)
	breath = fmod(breath + dt / Data.BREATH, 1.0)
	down_t = down_t + dt if state == "down" or state == "rise" else 0.0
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


func _wing_frame(s: Dictionary) -> int:
	if state == "stand":  # 땅에 내려앉은 까마귀
		var k := act_t / act_len
		match act:
			"tilt": return s.stand + (5 if k > 0.15 and k < 0.8 else 4)
			"peck": return s.stand + 7 + int(act_t * 9.0) % 4
			"preen": return s.stand + 11
		return s.stand + int(breath * 4.0) % 4
	if state == "perch":
		var k := act_t / act_len
		match act:
			"left": return s.perch + (5 if k > 0.12 and k < 0.88 else 4)
			"right": return s.perch + (7 if k > 0.12 and k < 0.88 else 6)
			"blink": return s.perch + (3 if k > 0.35 and k < 0.65 else 2)
			"ruffle": return s.perch + 8
		return s.perch + (1 if breath < 0.5 else 0)
	if id == "owl" and (state == "swoop" and prey != null and Vector2(x, y).distance_to(_scalp(prey)) < 62.0 or struck_t < 0.16):
		return s.strike + (0 if struck_t > 0.16 and Vector2(x, y).distance_to(_scalp(prey)) > 40.0 else 1 if struck_t > 0.16 else 2)
	if vel.y > 34.0 and vel.length() > 60.0 or act == "glide":  # 내려갈 때는 날개를 펴고 미끄러진다
		return s.glide + (0 if vel.y > 34.0 else 1)
	return posmod(int(anim * s.walk), s.walk)


## 천천히 속도를 붙이고, 다 와 갈수록 줄인다. 움직인 거리를 돌려준다
func _stride(dt: float, gap: float, top: float) -> float:
	var want := signf(gap) * minf(top, sqrt(2.0 * 260.0 * absf(gap)))
	vel.x = move_toward(vel.x, want, (420.0 if absf(want) < absf(vel.x) else 260.0) * dt)
	var step := vel.x * dt
	x = clampf(x + step, Data.WALL_X + 8.0, Data.WORLD_W - 40.0)
	return absf(step)


## 새가 관성을 가지고 난다. 오르거나 속도를 낼 때 날개를 빨리 친다
func _fly(dt: float, to: Vector2, speed: float, turn := 5.0) -> void:
	var off := to - Vector2(x, y)
	var want := (off * 3.4).limit_length(speed)
	var before := vel
	vel += (want - vel) * (1.0 - exp(-turn * dt))
	x += vel.x * dt
	y += vel.y * dt
	if absf(vel.x) > 14.0:
		face = 1 if vel.x > 0.0 else -1
	var push := clampf((vel - before).length() / dt / 700.0, 0.0, 1.0) + clampf(-vel.y / 160.0, 0.0, 1.0)
	anim += dt * (2.1 + 1.7 * minf(push, 1.0))


## 새로 할 짓을 고른다
func _whim(list: Array, short: float, long: float) -> void:
	act = list.pick_random()
	act_t = 0.0
	act_len = randf_range(short, long)


## 까마귀: 가까운 땅에 내려앉아 있다가, 달러가 떨어지면 날아가 주인공에게 끌어온다
func _crow(dt: float, g: Game) -> void:
	var p := g.player
	act_t += dt
	var best := {}
	for c in g.pickups:
		if c.age > 0.35 and c.age < Data.CASH_LIFE and not c.pull and absf(c.p.x - p.x) < Data.CROW_RANGE:
			if best.is_empty() or absf(c.p.x - x) < absf(best.p.x - x):
				best = c
	var danger := g.zombies.any(func(z): return not z.dead and z.entered and absf(z.x - x) < 90.0)
	if state == "stand":
		moving = false
		vel = Vector2.ZERO
		if not best.is_empty() or danger or absf(p.x - x) > 130.0 or p.on_ground() and absf(p.x - x) < 14.0 and absf(p.d - d) < 12.0:
			state = "fly"
			act = ""
			act_t = 0.0
			vel = Vector2(signf(p.x - x) * 30.0, -150.0)
			g.fx.dust(Vector2(x, y + d), 3)
			return
		if act_t >= act_len:
			if act in ["", "still"]:
				_whim(["tilt", "peck", "tilt", "preen"], 0.7, 1.3)
			else:
				_whim(["still"], 0.8, 2.4)
			if randf() < 0.3:
				face = -face
		return
	if not best.is_empty():
		act_t = 0.0
		act = ""
		_fly(dt, best.p - Vector2(0, 8), 420.0, 9.0)
		d = move_toward(d, best.d, 160.0 * dt)
		for c in g.pickups:
			if c.age > 0.35 and c.age < Data.CASH_LIFE and Vector2(c.p.x - x, c.p.y - y).length() < 34.0:
				c.pull = true
		return
	if state == "land":
		var to := Vector2(clampf(p.x + goal, Data.WALL_X + 12.0, Data.WORLD_W - 40.0), Data.GROUND)
		_fly(dt, to, 170.0, 6.0)
		if danger or absf(p.vx) > 150.0:
			state = "fly"
			act_t = 0.0
		elif absf(x - to.x) < 6.0 and y > Data.GROUND - 3.0:
			y = Data.GROUND
			state = "stand"
			_whim(["still"], 0.6, 1.2)
		return
	# 주인공 머리 위를 느리게 맴돈다. 박자에 따라 날개를 멈추고 미끄러진다
	var lap := g.time_played * 0.9
	_fly(dt, Vector2(p.x - p.face * 20.0 + cos(lap) * 44.0, p.y - 92.0 + sin(lap * 2.0) * 9.0), 420.0, 3.2)
	act = "glide" if fmod(act_t, 2.6) > 1.5 and vel.length() < 150.0 and vel.y > -20.0 else ""
	d = move_toward(d, p.d, 60.0 * dt)
	if act_t > 3.0 and not danger and absf(p.vx) < 20.0 and p.on_ground() and absf(p.x - x) < 90.0:
		state = "land"
		goal = (-1.0 if p.face > 0 else 1.0) * randf_range(34.0, 60.0)


## 부엉이가 할퀼 머리
static func _scalp(z: Zombie) -> Vector2:
	return z.part_rect("head").get_center() + Vector2(0, -8)


func _seen(at: Vector2, g: Game) -> bool:
	return absf(at.x - g.cam_x) < 292.0


## 지금 화면 안에서 앉을 자리
func _roost(g: Game) -> Vector2:
	var all: Array = Data.PERCHES[g.backdrop.stage]
	var open := all.filter(func(q): return absf(q.x - g.cam_x) < 235.0)
	if open.is_empty():
		open = [all.reduce(func(a, b): return a if absf(a.x - g.cam_x) < absf(b.x - g.cam_x) else b)]
	open.sort_custom(func(a, b): return a.distance_to(Vector2(x, y)) < b.distance_to(Vector2(x, y)))
	return open[0]


## 부엉이: 높은 자리에 앉아 지켜보다가, 가장 위험한 적의 머리를 할퀴어 표시한다
func _owl(dt: float, g: Game) -> void:
	act_t += dt
	struck_t += dt
	think -= dt
	d = 0.0
	if not Data.PERCHES[g.backdrop.stage].has(spot):  # 장소가 바뀌었다
		spot = _roost(g)
		x = spot.x
		y = spot.y
		vel = Vector2.ZERO
		state = "perch"
	match state:
		"perch":
			vel = Vector2.ZERO
			face = 1
			if act_t >= act_len:
				if act in ["", "still"]:
					_whim(["blink", "left", "right", "blink", "ruffle"], 0.9, 1.8)
					if act == "blink":
						act_len = 0.32
				else:
					_whim(["still"], 0.6, 2.2)
			if think <= 0.0:
				think = 0.3
				prey = _worst(g)
				if prey != null:
					state = "swoop"
					vel = Vector2(signf(prey.x - x) * 60.0, 30.0)
					Sfx.play("dash", 0.4)
					return
			if not _seen(spot, g):
				spot = _roost(g)
				state = "home"
		"swoop":
			if prey == null or prey.dead or absf(prey.x - g.cam_x) > 330.0:
				prey = _worst(g)
				if prey == null:
					state = "home"
					spot = _roost(g)
					return
			var to := _scalp(prey)
			_fly(dt, to + Vector2(0, -0.22 * absf(to.x - x)), 470.0, 8.0)
			if Vector2(x, y).distance_to(to) < 16.0:
				struck_t = 0.0
				g.brand(prey, face)
				vel = Vector2(face * 130.0, -170.0)
				prey = null
				think = 3.0
				state = "home"
				spot = _roost(g)
		"home":
			if struck_t < 0.25:  # 할퀴고 솟아오른다
				x += vel.x * dt
				y += vel.y * dt
				anim += dt * 3.6
				return
			if not _seen(spot, g):
				spot = _roost(g)
			_fly(dt, spot, 300.0, 4.0)
			if Vector2(x, y).distance_to(spot) < 5.0:
				x = spot.x
				y = spot.y
				state = "perch"
				_whim(["ruffle"], 0.4, 0.5)


## 표시할 만한 가장 위험한 적. 이미 표시한 놈보다 훨씬 위험해야 새로 고른다
func _worst(g: Game) -> Zombie:
	var out: Zombie = null
	var top := -99.0
	var kept := g.marked != null and not g.marked.dead
	if kept:
		top = float(Data.THREAT[g.marked.type]) - absf(g.marked.x - g.player.x) / 400.0 + 1.0
	for z in g.zombies:
		if z.dead or not z.entered or z == g.marked or absf(z.x - g.cam_x) > 300.0:
			continue
		var s: float = Data.THREAT[z.type] - absf(z.x - g.player.x) / 400.0
		if s > top:
			top = s
			out = z
	return out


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
	_roam(dt, g)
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


## 주인공 둘레를 제 마음대로 어슬렁거리며 냄새를 맡고 땅을 판다. 멀어지면 뛰어온다
func _roam(dt: float, g: Game) -> void:
	var p := g.player
	act_t += dt
	var gap := p.x - x
	var near := g.zombies.any(func(z): return not z.dead and z.entered and absf(z.x - x) < 170.0)
	if absf(gap) > (60.0 if act == "chase" else 135.0):
		act = "chase"
	elif act == "chase":
		_whim(["still"], 0.4, 0.9)
	if act == "chase":
		_trot(dt, gap - signf(gap) * 40.0, 300.0 if absf(gap) > 240.0 else 175.0)
		d = move_toward(d, clampf(p.d + (14.0 if p.d < Data.DEPTH * 0.5 else -14.0), 0.0, Data.DEPTH), 40.0 * dt)
		return
	if act == "walk":
		var left := p.x + roost.x - x
		_trot(dt, left, 52.0)
		d = move_toward(d, roost.y, 18.0 * dt)
		if absf(left) < 3.0 or act_t > 4.0:
			_whim(["sniff", "dig", "still", "sniff"], 1.2, 2.4)
		return
	_trot(dt, 0.0, 52.0)
	if near:  # 적 쪽을 보고 앞발로 땅을 긁는다
		var foe: Zombie = null
		for z in g.zombies:
			if not z.dead and z.entered and (foe == null or absf(z.x - x) < absf(foe.x - x)):
				foe = z
		face = 1 if foe.x > x else -1
		if act != "dig":
			_whim(["dig"], 1.0, 1.6)
	if act == "dig" and randf() < dt * 7.0:
		g.fx.dust(Vector2(x + face * 13.0, Data.GROUND + d), 1)
	if act_t >= act_len:
		if act == "still" or randf() < 0.5:
			act = "walk"
			act_t = 0.0
			roost = Vector2(randf_range(-95.0, 80.0), clampf(p.d + randf_range(-26.0, 26.0), 0.0, Data.DEPTH))
			if absf(roost.x) < 26.0:
				roost.x = -40.0
		else:
			_whim(["still", "sniff"], 0.7, 1.6)


func _trot(dt: float, gap: float, top: float) -> void:
	var step := _stride(dt, gap, top)
	moving = absf(vel.x) > 6.0
	if moving:
		face = 1 if vel.x > 0.0 else -1
		anim += step / 6.5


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
		var step := _stride(dt, tx - x, g.move_speed() * Data.ALLY_SPEED * (1.35 if gap > 220.0 else 1.0))
		face = 1 if tx > x else -1
		anim += step / 5.0
		act_t = 0.0
	else:  # 자리를 잡으면 앞을 보다가 이따금 뒤를 살핀다
		vel.x = 0.0
		act_t += dt
		face = p.face if fmod(act_t, 5.2) < 3.8 else -p.face
	var td := clampf(p.d + (14.0 if p.d < Data.DEPTH * 0.5 else -14.0), 0.0, Data.DEPTH)
	sidling = absf(td - d) > (0.5 if sidling else 9.0) or walking
	if sidling:  # 위아래로 옮길 때도 발을 딛는다
		var was := d
		d = move_toward(d, td, 26.0 * dt)
		if not walking and d != was:
			moving = true
			anim += absf(d - was) * Data.DEPTH_STRIDE / 5.0


func _survivor(dt: float, g: Game) -> void:
	if state == "rise" and down_t >= Data.ALLY_RISE:
		state = "idle"
	if not up():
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
	if w.has("sink"):
		aim = Game.lob_angle(pivot(), part, w)
	else:  # 총구에서 나간 줄이 노린 곳을 지나게 겨눈다
		var to := part - pivot()
		var turn := Holds.aim(g.ally_gun, Vector2(to.x * face, to.y))
		aim = turn if face > 0 else PI - turn
	if fire_cd > 0.0:
		return
	fire_cd = minf(0.0, fire_cd) + 1.6 / float(w.rate)
	ammo[g.ally_gun] = int(ammo[g.ally_gun]) - 1
	recoil = w.recoil
	var a := aim + deg_to_rad(randf_range(-1.0, 1.0))
	var dmg: float = w.dmg * g.damage_mult() * Data.ALLY_POWER * g.ally_mult()
	var tip := muzzle(g.ally_gun)
	var from := tip if not g.zombies.any(func(z): return not z.dead and not z.hit(pivot(), tip, 1.5).is_empty()) else pivot()  # 총구보다 가까이 붙은 놈도 맞는다
	if w.has("heat"):
		g.fire_laser(tip - Vector2.from_angle(a) * float(w.len), a, w, dmg, true)
	else:
		for i in int(w.pellets):
			g.add_bullet(from, a + deg_to_rad(randf_range(-1.0, 1.0) * float(w.spread) * Data.ALLY_SPREAD), w, dmg, {"turret": true, "bounced": true})
			g.bullets[-1].erase("fall")
			g.bullets[-1].floor = Data.GROUND + maxf(d, near.d)
		if not w.has("arrow") and not w.has("flame"):
			if w.has("bolt"):
				g.fx.coil(tip, aim, float(w.bolt))
			else:
				g.fx.muzzle(tip, aim, float(w.recoil) * 0.6)
			g.fx.casing(pivot() + Vector2.from_angle(aim) * 13.0, face, g.ally_gun, Data.GROUND + d)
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
	Sfx.play("groan%d" % randi_range(1, 4), 0.55)
	if hp <= 0.0:
		hp = 0.0
		state = "down"
		g.hud.toast("생존자가 쓰러졌다")
