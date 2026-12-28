class_name Zombie
extends RefCounted
## 좀비 한 마리. x는 좌우, d는 바닥의 깊이, y는 높이(땅에 서면 GROUND).
## 화면에는 (x, y + d)에 그려지고, 총알은 화면에 보이는 대로 맞는다.

var type: String
var info: Dictionary
var x: float
var y: float = Data.GROUND
var d := 0.0
var lane := randf_range(-20.0, 20.0)
var vy := 0.0
var knock := 0.0
var hp: float
var max_hp: float
var speed: float
var dmg: float
var w: float
var h: float
var face := 1
var flash := 0.0
var burn := 0.0
var burn_dps := 0.0
var burn_tick := 0.0
var state := "walk"
var timer := 0.0
var cooldown := 0.0
var anim := randf() * 10.0
var tint := randf()
var dead := false
var entered := false
var attack_no := 0
var leg_dmg := 0.0
var down := 0.0  ## 0보다 크면 넘어져 있다
var fall_dir := 1
var same_lane := false
var stage := 1  ## 최종 보스의 단계: 1 인간, 2 반쪽, 3 괴물
var aim := 0.0
var shots_left := 0
var dodge_cd := 0.0
var goal_d := 36.0
var roll_dir := Vector2.ZERO
var leap_from := Vector2.ZERO
var leap_to := Vector2.ZERO
var kind := 0  ## 보스가 나온 날. 기술이 다르다


static func make(id: String, px: float, night: int) -> Zombie:
	var z := Zombie.new()
	z.type = id
	z.info = Data.ZOMBIES[id]
	z.x = px
	z.d = randf_range(4.0, Data.DEPTH - 2.0)
	z.max_hp = z.info.hp * Data.hp_mult(night)
	z.hp = z.max_hp
	z.speed = z.info.speed * randf_range(0.85, 1.15)
	z.kind = night
	if id == "final":
		z._resize(12.0, 28.0)
	if id == "bird":
		z.y = Data.GROUND - 46.0
	z.dmg = z.info.dmg * Data.dmg_mult(night)
	z.w = z.info.w
	z.h = z.info.h
	return z


func _resize(nw: float, nh: float) -> void:
	info = info.duplicate()
	info.w = nw
	info.h = nh
	w = nw
	h = nh


func is_boss() -> bool:
	return type == "boss" or type == "final"


func enraged() -> bool:
	return type == "final" and stage == 3


## 구르는 중이거나 변신하는 중엔 안 맞는다
func immune() -> bool:
	return state == "roll" or state == "morph"


func rect() -> Rect2:
	return Rect2(x - w / 2.0, y + d - h, w, h)


func center() -> Vector2:
	return Vector2(x, y + d - h / 2.0)


## 총알이 맞은 높이로 부위를 가른다
func part_at(py: float) -> String:
	if down > 0.0:
		return "body"
	var k := (y + d - py) / h
	return "head" if k > Data.HEAD_FROM else ("legs" if k < Data.LEGS_TO else "body")


func topple(dir: int) -> void:
	down = Data.DOWN_TIME
	leg_dmg = 0.0
	fall_dir = dir
	state = "walk"
	w = float(info.h)
	h = float(info.w)


func _stand() -> void:
	down = 0.0
	w = info.w
	h = info.h
	cooldown = maxf(cooldown, 0.3)


func set_state(s: String, sec: float) -> void:
	state = s
	timer = sec


func tick(dt: float, g: Game) -> void:
	flash = maxf(0.0, flash - dt)
	cooldown = maxf(0.0, cooldown - dt)
	timer = maxf(0.0, timer - dt)
	if burn > 0.0:
		burn -= dt
		burn_tick -= dt
		if burn_tick <= 0.0:
			burn_tick = 0.25
			g.fx.fire(center())
			g.damage_zombie(self, burn_dps * 0.25, 0.0, center(), {"dot": true})
			if dead:
				return
	knock = move_toward(knock, 0.0, 420.0 * dt)
	var slow := 1.0
	if g.gear.has("wire") and y >= Data.GROUND - 2.0:
		for wx: float in Data.WIRE_X:
			if absf(x - wx) < Data.WIRE_HALF:
				slow = Data.WIRE_SLOW
				g.damage_zombie(self, Data.WIRE_DPS * dt, 0.0, center(), {"dot": true, "quiet": true})
				if dead:
					return
	if down > 0.0:
		down -= dt
		if down <= 0.0:
			_stand()
	var p := g.player
	var dx := p.x - x
	var dist := absf(dx)
	if state == "walk" or state == "leap":
		face = 1 if dx >= 0.0 else -1
	var move := 0.0
	var reach := w / 2.0 + 13.0
	var dd := p.d - d
	if g.flare_t > 0.0:
		slow *= Data.FLARE_SLOW
	if state == "walk" and down <= 0.0 and not (type == "final" and stage == 1):
		# 멀리서는 흩어져 오고, 가까워지면 같은 줄로 파고든다
		var want := clampf(p.d + (lane if dist > 70.0 else 0.0), 0.0, Data.DEPTH)
		d = move_toward(d, want, maxf(speed, 26.0) * Data.DEPTH_SPEED * slow * dt)
	d = clampf(d, 0.0, Data.DEPTH)
	same_lane = absf(dd) < Data.LANE + (8.0 if is_boss() else 0.0)
	match "down" if down > 0.0 else type:
		"down":
			pass
		"spitter":
			move = _spitter(dist, g)
		"bomber":
			move = _bomber(dist, g)
		"bird":
			move = _bird(dist, dt, g)
		"final":
			dodge_cd = maxf(0.0, dodge_cd - dt)
			match "morph" if state == "morph" else str(stage):
				"morph": _morphing(g)
				"1": move = _human(dist, dt, g)
				"2": move = _half(dist, dt, g)
				"3": move = _boss(dist, dt, g)
		"boss":
			move = _boss(dist, dt, g)
		_:
			move = _melee(dist, reach, g)
	x += (move * slow + knock) * dt
	if type != "bird" and state != "air" and (y < Data.GROUND or vy < 0.0):
		vy += 700.0 * dt
		y = minf(Data.GROUND, y + vy * dt)
		if y >= Data.GROUND:
			vy = 0.0
	if x < Data.WORLD_W - 20.0:
		entered = true
	if entered:
		x = clampf(x, Data.WALL_X + w / 2.0, Data.WORLD_W - w / 2.0)
	anim += absf(move) * slow * dt * 0.16


func _melee(dist: float, reach: float, g: Game) -> float:
	match state:
		"walk":
			if dist < reach and same_lane and cooldown <= 0.0:
				set_state("windup", 0.32)
				return 0.0
			if (type == "runner" or type == "dog") and same_lane and dist < 85.0 and dist > 45.0 and cooldown <= 0.0 and y >= Data.GROUND:
				vy = -170.0
				cooldown = 1.4
				set_state("leap", 0.5)
			return face * speed if dist > reach * 0.6 else 0.0
		"leap":
			if dist < reach and same_lane and absf(g.player.y - y) < 24.0:
				g.hurt_player(dmg, x)
				set_state("walk", 0.0)
			elif timer <= 0.0:
				set_state("walk", 0.0)
			return face * speed * 1.7
		"windup":
			if timer <= 0.0:
				var hit_reach := reach + 5.0
				if dist < hit_reach and same_lane and g.player.y > Data.GROUND - h * 0.75:
					g.hurt_player(dmg, x)
				cooldown = 0.55
				set_state("walk", 0.0)
	return 0.0


func _spitter(dist: float, g: Game) -> float:
	if state == "windup":
		if timer <= 0.0:
			var from := Vector2(x + face * 6.0, y - h + 6.0)
			var time := clampf(dist / 190.0, 0.5, 1.1)
			var to := Vector2(g.player.x, g.player.y - 10.0)
			var v := (to - from) / time
			v.y -= 0.5 * Game.SPIT_GRAVITY * time
			g.spits.append({"p": from, "v": v, "d": d, "vd": (g.player.d - d) / time, "dmg": dmg})
			Sfx.play("spit", 0.7)
			cooldown = randf_range(2.0, 2.8)
			set_state("walk", 0.0)
		return 0.0
	if dist < 190.0 and cooldown <= 0.0 and entered:
		set_state("windup", 0.5)
		return 0.0
	if dist < 90.0:
		return -face * speed * 0.7
	return face * speed if dist > 160.0 else 0.0


func _bomber(dist: float, g: Game) -> float:
	if state == "windup":
		if timer <= 0.0:
			g.kill_zombie(self, {"fuse": true})
		return 0.0
	if dist < 30.0 and same_lane:
		set_state("windup", 0.65)
		return 0.0
	return face * speed


func _bird(dist: float, dt: float, g: Game) -> float:
	match state:
		"walk":
			y = move_toward(y, Data.GROUND - 46.0 + sin(anim * 2.0) * 4.0, 60.0 * dt)
			anim += dt * 6.0
			if dist < 75.0 and same_lane and cooldown <= 0.0:
				set_state("windup", 0.35)
			return face * speed if dist > 30.0 else 0.0
		"windup":
			if timer <= 0.0:
				set_state("dive", 0.8)
		"dive":
			y = move_toward(y, g.player.y - 12.0, 130.0 * dt)
			if dist < 11.0 and same_lane and absf(y - g.player.y + 12.0) < 14.0:
				g.hurt_player(dmg, x)
				timer = 0.0
			if timer <= 0.0:
				cooldown = 1.6
				set_state("walk", 0.0)
			return face * 150.0
	return 0.0


## 체력이 1/3 줄 때마다 다음 단계로 변한다
func morph(g: Game) -> void:
	stage += 1
	burn = 0.0
	y = Data.GROUND
	vy = 0.0
	set_state("morph", 2.0)
	g.hud.radio(Data.FINAL_LINES[stage - 2])
	g.shake(10.0)
	g.shots.clear()
	Sfx.play("roar")


func _morphing(g: Game) -> void:
	g.shake(2.0)
	if randf() < 0.4:
		g.fx.blood(center(), Vector2.UP.rotated(randf_range(-1.2, 1.2)), 3, d)
	if timer <= 0.0:
		if stage == 2:
			_resize(24.0, 40.0)
		else:
			_resize(44.0, 70.0)
		g.explode(Vector2(x, d), 60.0, 40.0, 0.0)
		cooldown = 0.6
		set_state("walk", 0.0)


## 수류탄이나 로켓이 가까우면 구르고, 조준당한 채 총을 맞고 있어도 가끔 구른다
func _dodge(dt: float, g: Game, chance: float, wait: float) -> bool:
	if dodge_cd > 0.0:
		return false
	var danger := g.nades.any(func(n): return n.t < 0.55 and Game.floor_dist(Vector2(n.p.x, n.d), x, d) < 80.0)
	danger = danger or g.bullets.any(func(b): return b.blast > 0.0 and b.p.distance_to(center()) < 120.0)
	if not danger and not (g.hover == self and g.input.fire and randf() < chance * dt):
		return false
	dodge_cd = wait
	var side := 1.0 if d < Data.DEPTH * 0.5 else -1.0
	roll_dir = Vector2(randf_range(0.4, 1.0) * (-1.0 if x > Data.WORLD_W - 180.0 else [-1.0, 1.0].pick_random()), side)
	set_state("roll", 0.3)
	Sfx.play("dash", 0.7)
	return true


func _rolling(dt: float) -> float:
	d = clampf(d + roll_dir.y * 130.0 * dt, 0.0, Data.DEPTH)
	if timer <= 0.0:
		set_state("walk", 0.0)
	return roll_dir.x * 300.0


## 1단계: 거리를 벌리고 소총을 끊어 쏜다
func _human(dist: float, dt: float, g: Game) -> float:
	var p := g.player
	if state != "roll" and _dodge(dt, g, 0.9, 1.1):
		return 0.0
	match state:
		"roll":
			return _rolling(dt)
		"walk":
			aim = (p.pivot() - gun_at()).angle()
			if absf(goal_d - d) < 2.0 or randf() < dt * 0.6:
				goal_d = randf_range(3.0, Data.DEPTH - 3.0)
			d = move_toward(d, goal_d, 48.0 * dt)
			if cooldown <= 0.0 and entered and dist < 380.0:
				set_state("aim", 0.5)
				return 0.0
			if dist < 170.0:
				# 구석에 몰리면 플레이어 뒤로 굴러 빠져나간다
				if x > Data.WORLD_W - 70.0 and dodge_cd <= 0.0:
					dodge_cd = 1.5
					roll_dir = Vector2(-1.0, 1.0 if d < Data.DEPTH * 0.5 else -1.0)
					set_state("roll", 0.55)
				return -face * 105.0
			return face * 80.0 if dist > 270.0 else 0.0
		"aim":
			if timer > 0.15:
				aim = (p.pivot() - gun_at()).angle()
			if timer <= 0.0:
				shots_left = 6
				set_state("burst", 0.0)
		"burst":
			if timer <= 0.0:
				timer = 0.09
				shots_left -= 1
				var a := aim + deg_to_rad(randf_range(-2.5, 2.5))
				var m := gun_at() + Vector2.from_angle(a) * 18.0
				g.shots.append({"p": m, "v": Vector2.from_angle(a) * 430.0, "life": 1.3, "dmg": dmg * 0.4})
				g.fx.muzzle(m, a, 2.0)
				Sfx.play("rifle", 0.8)
				if shots_left <= 0:
					cooldown = randf_range(0.9, 1.5)
					set_state("walk", 0.0)
	return 0.0


func gun_at() -> Vector2:
	return Vector2(x, y + d - 15.0)


## 2단계: 베고, 돌진하고, 공중에서 덮친다
func _half(dist: float, dt: float, g: Game) -> float:
	var p := g.player
	if state == "walk" and _dodge(dt, g, 0.5, 1.8):
		return 0.0
	match state:
		"roll":
			return _rolling(dt)
		"walk":
			if dist < 40.0 and same_lane and cooldown <= 0.8:
				set_state("pre_slash", 0.3)
				return 0.0
			if cooldown <= 0.0:
				attack_no += 1
				if attack_no % 2 == 0:
					set_state("pre_charge", 0.45)
				else:
					set_state("pre_leap", 0.4)
				Sfx.play("roar", 0.5)
				return 0.0
			return face * 82.0 if dist > 26.0 else 0.0
		"pre_slash":
			if timer <= 0.0:
				Sfx.play("swing")
				g.fx.slash(center(), face, 44.0)
				if dist < 50.0 and same_lane and p.y > Data.GROUND - 26.0:
					g.hurt_player(dmg * 0.8, x)
				cooldown = 1.3
				set_state("walk", 0.0)
		"pre_charge":
			if timer <= 0.0:
				set_state("charge", 0.7)
		"charge":
			if dist < 24.0 and same_lane and p.y > Data.GROUND - 24.0:
				g.hurt_player(dmg, x)
			if timer <= 0.0:
				cooldown = 1.4
				set_state("walk", 0.0)
			return face * 340.0
		"pre_leap":
			if timer <= 0.0:
				leap_from = Vector2(x, d)
				leap_to = Vector2(p.x, p.d)
				set_state("air", 0.85)
				Sfx.play("jump")
		"air":
			# 절반까지는 플레이어를 따라가고, 그 뒤엔 떨어질 자리가 정해진다
			var k := 1.0 - timer / 0.85
			if k < 0.5:
				leap_to = Vector2(p.x, p.d)
			x = lerpf(leap_from.x, leap_to.x, k)
			d = lerpf(leap_from.y, leap_to.y, k)
			y = Data.GROUND - sin(k * PI) * 130.0
			if timer <= 0.0:
				y = Data.GROUND
				g.shake(8.0)
				g.fx.dust(Vector2(x, y + d), 16)
				Sfx.play("stomp")
				if Game.floor_dist(Vector2(x, d), p.x, p.d) < 42.0 and p.on_ground():
					g.hurt_player(dmg, x)
				cooldown = 1.5
				set_state("walk", 0.0)
	return 0.0


func _boss(dist: float, dt: float, g: Game) -> float:
	var rest := 0.55 if enraged() else 1.0
	match state:
		"walk":
			if cooldown <= 0.0 and entered:
				attack_no += 1
				Sfx.play("roar", 0.8)
				match attack_no % 3:
					1: set_state("pre_charge", 0.75)
					2: set_state({10: "pre_throw", 20: "pre_dark"}.get(kind, "pre_stomp"), 0.8)
					0: set_state("pre_call", 0.8)
				return 0.0
			if dist < w / 2.0 + 14.0 and same_lane and g.player.y > Data.GROUND - h * 0.7:
				g.hurt_player(dmg * 0.6, x)
			return face * speed * (1.7 if g.dark_t > 0.0 else 1.0)
		"pre_charge":
			if timer <= 0.0:
				set_state("charge", 1.0)
		"charge":
			g.shake(1.2)
			if randf() < dt * 30.0:
				g.fx.dust(Vector2(x, Data.GROUND + d), 2)
			if dist < w / 2.0 + 8.0 and same_lane and g.player.y > Data.GROUND - h * 0.7:
				g.hurt_player(dmg, x)
			if timer <= 0.0:
				cooldown = 2.2 * rest
				set_state("walk", 0.0)
			return face * (330.0 if enraged() else 270.0)
		"pre_stomp":
			if timer <= 0.0:
				g.shake(9.0)
				Sfx.play("stomp")
				g.fx.dust(Vector2(x, Data.GROUND + d), 16)
				for d in [-1, 1]:
					g.waves.append({"x": x + d * 16.0, "d": d, "life": 1.3, "dmg": dmg * 0.8, "hit": false})
				cooldown = 2.0 * rest
				set_state("walk", 0.0)
		"pre_throw":
			if timer <= 0.0:
				g.cars.append({"from": Vector2(x, y - h), "to": Vector2(g.player.x, g.player.d), "d0": d, "t": 0.0, "dmg": dmg})
				Sfx.play("dash")
				cooldown = 2.0
				set_state("walk", 0.0)
		"pre_dark":
			if timer <= 0.0:
				g.dark_t = 6.0
				Sfx.play("clank")
				cooldown = 0.8
				set_state("walk", 0.0)
		"pre_call":
			if timer <= 0.0:
				for i in 4:
					var side := Data.WORLD_W + 40.0
					g.add_zombie("armor" if enraged() and i == 0 else "runner", side + randf_range(-20, 20))
				cooldown = 2.4 * rest
				set_state("walk", 0.0)
	return 0.0
