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
	if id == "bird":
		z.y = Data.GROUND - 46.0
	z.dmg = z.info.dmg * Data.dmg_mult(night)
	z.w = z.info.w
	z.h = z.info.h
	return z


func is_boss() -> bool:
	return type == "boss" or type == "final"


## 최종 보스는 체력이 절반 아래로 내려가면 거칠어진다
func enraged() -> bool:
	return type == "final" and hp < max_hp * 0.5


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
	if state == "walk" and down <= 0.0:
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
		"boss", "final":
			move = _boss(dist, dt, g)
		_:
			move = _melee(dist, reach, g)
	x += (move * slow + knock) * dt
	if type != "bird" and (y < Data.GROUND or vy < 0.0):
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


func _boss(dist: float, dt: float, g: Game) -> float:
	var rest := 0.45 if enraged() else 1.0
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
