class_name Zombie
extends RefCounted
## 좀비 한 마리. x는 좌우, d는 바닥의 깊이, y는 높이(땅에 서면 GROUND).
## 화면에는 (x, y + d)에 그려지고, 총알은 화면에 보이는 대로 맞는다.

const PART_NAMES := ["head", "body", "legs"]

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
var opened := -1.0  ## 처음 다친 시각
var burn := 0.0
var burn_dps := 0.0
var burn_tick := 0.0
var chill_t := 0.0  ## 냉각탄: 남은 시간과 느려지는 비율
var chill := 0.0
var poison_t := 0.0
var bleed := 0.0  ## 아직 안 들어간 출혈 피해
var bleed_t := 0.0
var bleed_tick := 0.0
var stun_t := 0.0
var ice_t := 0.0  ## 얼어붙은 시간과 그동안 더 받는 피해
var brittle := 0.0
var slipped := -9.0
var push_room := Data.KNOCK_ROOM  ## 앞으로 밀릴 수 있는 거리. 조금씩 다시 찬다
var fling_v := 0.0  ## 배트에 맞아 날아가는 속도
var fling_dmg := 0.0
var bumped: Array = []
var lured := false  ## 유인 장치에 끌려가는 중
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
var fall_t := 9.0  ## 넘어지기 시작한 뒤 지난 시간
var crawl := false  ## 다리를 못 쓰게 되어 기어 다닌다
var arm := ""  ## 들고 나온 근접 무기
var bomb := false  ## 수류탄을 쥔 새
var mutant := false
var told := -9.0  ## "면역"을 마지막으로 띄운 시각
var same_lane := false
var stage := 1  ## 최종 보스의 단계: 1 인간, 2 반쪽, 3 괴물
var aim := 0.0
var shots_left := 0
var dodge_cd := 0.0
var goal_d := 36.0
var roll_dir := Vector2.ZERO
var leap_from := Vector2.ZERO
var leap_to := Vector2.ZERO
var strike := 0.0  ## 때리는 그림을 보여 줄 시간
var tall := 0.0  ## 서 있을 때의 키와 폭
var wide := 0.0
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
		z.y = Data.GROUND - Data.BIRD_UP
	z.dmg = z.info.dmg * Data.dmg_mult(night)
	z._fit()
	if id == "bird" and night >= 11 and randf() < Data.BOMBER_BIRD:
		z.mutant = true
		z.bomb = true
	elif id == "walker" and randf() < lerpf(Data.ARMED_FIRST, Data.ARMED_LAST, (night - 1) / float(Data.LAST_NIGHT - 1)):
		z.arm = Data.WALKER_ARMS.pick_random()
	elif id == "armor" and randf() < Data.ARMED_ARMOR:
		z.arm = Data.ARMOR_ARMS[z.row()]
	return z


## 어느 그림을 쓰는지. 맞는 자리도 같은 이름으로 찾는다
func sheet() -> String:
	if type == "boss":
		return "boss20" if kind == 20 else "boss10"
	if type == "final":
		return "final%d" % stage
	return type + "_low" if crawl else type


## 옷차림. 같은 종류라도 그림이 몇 줄 있다
func row() -> int:
	if type == "bird":
		return (Data.BIRD_LOOKS + (0 if bomb else 1)) if mutant else int(tint * Data.BIRD_LOOKS)
	return int(tint * Art.rows(sheet())) if type != "final" else 0


## 그림 칸: 0~7 걷기, 8 공격 준비, 9 공격, 10 누운 자세. 인간 보스는 8 서기, 9~12 구르기
func frame() -> int:
	if crawl:  # 0~3 넘어짐, 4~11 기기, 12 공격 준비, 13 공격
		if down > 0.0:
			return mini(int(fall_t / 0.11), 3)
		return 13 if strike > 0.0 else 12 if state == "windup" else 4 + posmod(int(anim / TAU * 8.0), 8)
	if type == "final" and stage == 1:
		if state == "roll":
			return 9 + posmod(int(anim / TAU * 8.0), 4)
		if state != "walk":
			return 8
	elif down > 0.0:
		return 10
	elif strike > 0.0 or state in ["leap", "air", "dive"]:
		return 9
	elif state == "windup" or state == "morph" or state.begins_with("pre_"):
		return 8
	return posmod(int(anim / TAU * 8.0), 8)


## 몸집을 그림에 맞춘다
func _fit() -> void:
	var p: Array = Hitbox.PARTS[sheet()][row()][0]
	tall = -p[0].position.y + (p[1].end.y if type == "bird" else 0.0)
	wide = p[1].size.x
	w = wide
	h = tall


func is_boss() -> bool:
	return type == "boss" or type == "final"


func enraged() -> bool:
	return type == "final" and stage == 3


## 중갑의 앞이 막혀 있는가. 넘어지거나 기면 등이 드러나 제대로 다친다
func armored() -> bool:
	return type == "armor" and down <= 0.0 and not crawl


func fireproof() -> bool:
	return type == "armor" and row() == Data.FIREMAN


## 다리를 맞으면 기게 되는 종류인가
func can_crawl() -> bool:
	return Art.SHEETS.has(type + "_low")


## 구르는 중이거나 변신하는 중엔 안 맞는다
func immune() -> bool:
	return state == "roll" or state == "morph"


func rect() -> Rect2:
	return Rect2(x - w / 2.0, y + d - h, w, h)


## 무기를 쥔 손의 화면 자리와 무기 각도
func hand() -> Vector3:
	var h: Vector3 = Hitbox.HANDS[type][row()][mini(frame(), 10)]
	return Vector3(x + h.x * face, y + d + h.y, h.z)


func center() -> Vector2:
	return part_rect("body").get_center()


## 지금 보이는 그림의 머리, 몸통, 다리 네모 (화면 자리). 누워 있으면 몸통 하나뿐이다
func parts() -> Array[Rect2]:
	if down > 0.0 and not crawl:
		return [rect()]
	var out: Array[Rect2] = []
	var list: Array = Hitbox.PARTS[sheet()][row()]
	for r: Rect2 in list[mini(frame(), list.size() - 1)]:
		var left := r.position.x if face > 0 else -r.end.x
		out.append(Rect2(Vector2(x + left, y + d + r.position.y), r.size))
	return out


func part_rect(name: String) -> Rect2:
	var list := parts()
	return list[0] if list.size() == 1 else list[PART_NAMES.find(name)]


## 점이 올라가 있는 부위. 없으면 빈 글자
func part_under(at: Vector2) -> String:
	var list := parts()
	for grow: float in [0.0, 1.5]:
		for i in list.size():
			if list[i].grow(grow).has_point(at):
				return "body" if list.size() == 1 else PART_NAMES[i]
	return ""


## 선분 a-b가 몸에 닿으면 [닿은 지점(0~1), 부위], 안 닿으면 빈 배열
func hit(a: Vector2, b: Vector2, grow := 0.0) -> Array:
	var far := maxf(w, h) + 24.0
	if maxf(a.x, b.x) < x - far or minf(a.x, b.x) > x + far:
		return []
	var list := parts()
	var first := -1.0
	var part := 0
	for i in list.size():
		var k := Game.segment_hit(a, b, list[i].grow(grow))
		if k >= 0.0 and (first < 0.0 or k < first):
			first = k
			part = i
	if first < 0.0:
		return []
	if list.size() == 1:
		return [first, "body"]
	# 비스듬한 총알은 옆 부위의 모서리를 먼저 스칠 수 있다. 가장 길게 뚫고 지나는 부위로 친다
	var dir := (b - a).normalized() * 400.0
	var best := 0.0
	for i in list.size():
		var through := Game.chord(a - dir, a + dir, list[i])
		if through > best:
			best = through
			part = i
	return [first, PART_NAMES[part]]


## 다리를 못 쓰게 됐다. 가던 쪽으로 엎어지고, 그 뒤로는 기어 온다
func cripple() -> void:
	crawl = true
	arm = ""
	down = Data.CRAWL_STUN
	fall_t = 0.0
	leg_dmg = 0.0
	speed *= Data.CRAWL_SPEED
	state = "walk"
	strike = 0.0
	w = Data.CRAWL_WIDE
	h = Data.CRAWL_TALL


func topple(dir: int) -> void:
	if crawl:  # 이미 엎어져 있다. 잠깐 멈추기만 한다
		down = 0.7
		state = "walk"
		return
	fall_t = 0.0
	down = Data.DOWN_TIME
	leg_dmg = 0.0
	fall_dir = dir
	state = "walk"
	w = tall
	h = maxf(wide, 13.0)


func _stand() -> void:
	down = 0.0
	cooldown = maxf(cooldown, 0.3)
	if crawl:
		return
	w = wide
	h = tall


## 불은 겹치지 않는다. 더 센 불과 더 긴 시간만 남는다
func ignite(sec: float, dps: float, white := false) -> void:
	if fireproof():
		if not white:
			return
		dps *= Data.HALF_BURN  # 백린은 방화복도 태운다
	burn_dps = maxf(burn_dps, dps) if burn > 0.0 else dps
	burn = maxf(burn, sec)


## 맞아서 밀린다. 밀리는 거리는 깎인 체력의 비율에 비례하고, 여러 발이 한꺼번에 맞으면 거리가 더해진다
func shove(hurt: float, force: float) -> void:
	if force == 0.0 or hurt <= 0.0:
		return
	var v := Data.KNOCK * sqrt(minf(1.0, hurt / max_hp)) * minf(4.0, absf(force) / 100.0) / float(info.mass)
	var far := minf(v * v / (2.0 * Data.KNOCK_STOP), push_room)
	push_room -= far
	var side := signf(force)
	var total := maxf(0.0, knock * side)
	knock = side * minf(Data.KNOCK_MAX, sqrt(total * total + 2.0 * Data.KNOCK_STOP * far))


## 배트에 맞아 날아간다. 부딪힌 적도 다치고 넘어진다
func fling(v: float, hurt: float) -> void:
	fling_v = v / sqrt(float(info.mass))
	fling_dmg = hurt
	bumped = [self]
	if type != "bird":
		vy = -170.0
		if can_fall():
			topple(1 if v > 0.0 else -1)


func _flung(dt: float, g: Game) -> void:
	x += fling_v * dt
	fling_v = move_toward(fling_v, 0.0, 780.0 * dt)
	if absf(fling_v) < 90.0:
		fling_v = 0.0
		return
	for z: Zombie in g.zombies.duplicate():
		if not z.dead and not bumped.has(z) and absf(z.x - x) < 8.0 + (z.w + wide) / 2.0 and absf(z.d - d) < 20.0:
			bumped.append(z)
			g.damage_zombie(z, fling_dmg * 0.6, signf(fling_v) * 160.0, z.center(), {"dir": Vector2(signf(fling_v), -0.5)})
			if not z.dead and z.can_fall():
				z.topple(1 if fling_v > 0.0 else -1)


## 넘어뜨릴 수 있는가
func can_fall() -> bool:
	return not is_boss() and type != "bird" and down <= 0.0


## 기절. 보스에게는 안 통한다
func stun(sec: float) -> void:
	if is_boss():
		return
	stun_t = maxf(stun_t, sec)
	set_state("walk", 0.0)


## 얼어붙는다. 보스는 멈추지 않고 느려지기만 한다
func freeze(sec: float, more: float) -> void:
	ice_t = maxf(ice_t, sec)
	brittle = more
	if is_boss():
		chill_t = maxf(chill_t, sec)
		chill = 0.3
	stun(sec)


func set_state(s: String, sec: float) -> void:
	state = s
	timer = sec


func tick(dt: float, g: Game) -> void:
	flash = maxf(0.0, flash - dt)
	cooldown = maxf(0.0, cooldown - dt)
	timer = maxf(0.0, timer - dt)
	strike = maxf(0.0, strike - dt)
	fall_t += dt
	if burn > 0.0:
		var fast := dt * (2.0 if g.synergy("sepsis") else 1.0)
		burn -= fast
		burn_tick -= fast
		if burn_tick <= 0.0:
			burn_tick += 0.25
			g.fx.fire(center())
			g.damage_zombie(self, burn_dps * 0.25, 0.0, center(), {"dot": true})
			if dead:
				return
	if bleed_t > 0.0:
		var step := dt * (2.0 if g.synergy("sepsis") else 1.0)
		bleed_tick += step
		if bleed_tick >= 0.25 or bleed_t <= step:
			var out := bleed * minf(1.0, bleed_tick / bleed_t)
			bleed -= out
			bleed_t = maxf(0.0, bleed_t - bleed_tick)
			bleed_tick = 0.0
			g.fx.blood(center(), Vector2.UP, 1, d)
			g.damage_zombie(self, out, 0.0, center(), {"dot": true})
			if dead:
				return
	knock = move_toward(knock, 0.0, Data.KNOCK_STOP * dt)
	push_room = minf(Data.KNOCK_ROOM, push_room + Data.KNOCK_FILL * dt)
	if fling_v != 0.0:
		_flung(dt, g)
	chill_t = maxf(0.0, chill_t - dt)
	poison_t = maxf(0.0, poison_t - dt)
	ice_t = maxf(0.0, ice_t - dt)
	stun_t = maxf(0.0, stun_t - dt)
	var slow := 1.0 - chill if chill_t > 0.0 else 1.0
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
	var pull := g.lure(self) if state == "walk" and down <= 0.0 else {}
	lured = pull.size() > 0
	if (state == "walk" or state == "leap") and stun_t <= 0.0:
		face = 1 if dx >= 0.0 else -1
	var move := 0.0
	var reach := wide / 2.0 + 24.0 + (float(Data.FOE_ARMS[arm].far) if arm != "" else 0.0)
	var gap := 34.0 if crawl else wide / 2.0 + 8.0  # 바리케이드에 붙어 서는 거리
	var blocked := g.bar_hp > 0.0 and type != "bird" and x > Data.BAR_X
	var breaking := blocked and not is_boss() and x < Data.BAR_X + gap + 6.0 and state in ["walk", "windup"]
	# 주인공보다 앞에 생존자가 있으면 생존자부터 친다
	var prey: Pet = null
	if lured:
		breaking = false
	if not breaking and not lured and stun_t <= 0.0 and g.pet != null and g.pet.up() and type in ["walker", "runner", "dog", "armor"] and state in ["walk", "windup"]:
		var ax := g.pet.x - x
		if absf(ax) < reach and absf(ax) < dist and absf(g.pet.d - d) < Data.LANE + 6.0:
			prey = g.pet
			face = 1 if ax >= 0.0 else -1
			breaking = true
	if breaking and prey == null:
		face = -1
	var dd := p.d - d
	if g.flare_t > 0.0:
		slow *= 1.0 - g.flare_power
	if dist > Data.HURRY_DIST and state == "walk":
		slow *= Data.HURRY
	if lured:
		d = move_toward(d, pull.d, maxf(speed, 26.0) * Data.DEPTH_SPEED * slow * dt)
	elif state == "walk" and down <= 0.0 and stun_t <= 0.0 and not (type == "final" and stage == 1):
		# 멀리서는 흩어져 오고, 가까워지면 같은 줄로 파고든다
		var want := clampf(p.d + (lane if dist > 100.0 else 0.0), 0.0, Data.DEPTH)
		d = move_toward(d, want, maxf(speed, 26.0) * Data.DEPTH_SPEED * slow * dt)
	d = clampf(d, 0.0, Data.DEPTH)
	same_lane = absf(dd) < Data.LANE + (8.0 if is_boss() else 0.0)
	match "down" if down > 0.0 or stun_t > 0.0 else "lured" if lured else "break" if breaking else type:
		"down":
			pass
		"lured":
			var gap_x: float = pull.x - x
			face = 1 if gap_x >= 0.0 else -1
			move = face * speed if absf(gap_x) > 16.0 + absf(lane) * 0.6 else 0.0
			if type == "bird":
				anim += dt * 16.0
		"break":
			_break(g, prey)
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
	if blocked and x < Data.BAR_X + gap:
		if is_boss():
			if x < Data.BAR_X + gap * 0.5:
				g.hurt_barricade(99999.0)  # 보스는 그냥 부수고 지나간다
		else:
			x = Data.BAR_X + gap
			if state == "leap":
				set_state("walk", 0.0)
	if type != "bird" and state != "air" and (y < Data.GROUND or vy < 0.0):
		vy += 700.0 * dt
		y = minf(Data.GROUND, y + vy * dt)
		if y >= Data.GROUND:
			vy = 0.0
	if x < Data.WORLD_W - 20.0:
		entered = true
	if entered:
		x = clampf(x, Data.WALL_X + w / 2.0, Data.WORLD_W - w / 2.0)
	if type != "bird":
		anim += absf(move) * slow * dt * TAU / float(Art.SHEETS[sheet()].cycle)


## 앞을 막은 바리케이드부터 때린다
func _break(g: Game, prey: Pet) -> void:
	if state == "walk":
		if cooldown <= 0.0:
			set_state("windup", 0.65 if type == "bomber" else _wait())
	elif timer <= 0.0:
		if type == "bomber":
			g.kill_zombie(self, {"fuse": true})
			return
		if prey != null:
			prey.hurt(_power(), x, g)
		else:
			g.hurt_barricade(_power())
		cooldown = 0.55
		strike = 0.22
		set_state("walk", 0.0)


## 휘두르기까지 걸리는 시간과 한 대의 피해. 든 무기에 따라 다르다
func _wait() -> float:
	return Data.FOE_ARMS[arm].wait if arm != "" else 0.32


func _power() -> float:
	return dmg * float(Data.FOE_ARMS[arm].dmg) if arm != "" else dmg


func _melee(dist: float, reach: float, g: Game) -> float:
	match state:
		"walk":
			if dist < reach and same_lane and cooldown <= 0.0:
				set_state("windup", _wait())
				return 0.0
			if (type == "runner" and not crawl or type == "dog") and same_lane and dist < 125.0 and dist > 65.0 and cooldown <= 0.0 and y >= Data.GROUND:
				vy = -200.0
				cooldown = 1.4
				set_state("leap", 0.5)
			return face * speed if dist > reach * 0.6 else 0.0
		"leap":
			if dist < reach and same_lane and absf(g.player.y - y) < 32.0:
				g.hurt_player(dmg, x, self)
				set_state("walk", 0.0)
			elif timer <= 0.0:
				set_state("walk", 0.0)
			return face * speed * 1.7
		"windup":
			if timer <= 0.0:
				var hit_reach := reach + 5.0
				# 기는 놈은 발목을 노린다. 살짝만 뛰어도 피한다
				if dist < hit_reach and same_lane and g.player.y > Data.GROUND - (8.0 if crawl else 24.0):
					g.hurt_player(_power(), x, self)
				cooldown = 0.55
				strike = 0.22
				set_state("walk", 0.0)
	return 0.0


func _spitter(dist: float, g: Game) -> float:
	if state == "windup":
		if timer <= 0.0:
			cooldown = 0.6
			if g.acids.size() < Data.ACID_MAX:
				g.spit_acid(self)
				cooldown = randf_range(2.6, 3.6)
				strike = 0.45
			set_state("walk", 0.0)
		return 0.0
	if strike > 0.0:
		return 0.0
	if dist < 280.0 and cooldown <= 0.0 and entered:
		if g.acids.size() >= Data.ACID_MAX:
			cooldown = 0.5
		else:
			set_state("windup", 0.55)
		return 0.0
	if dist < 120.0:
		return -face * speed * 0.7
	return face * speed if dist > 220.0 else 0.0


func _bomber(dist: float, g: Game) -> float:
	if state == "windup":
		if timer <= 0.0:
			g.kill_zombie(self, {"fuse": true})
		return 0.0
	if dist < 40.0 and same_lane:
		set_state("windup", 0.65)
		return 0.0
	return face * speed


## 돌연변이 새: 머리 위로 날아와 쥐고 있던 수류탄을 떨군다. 떨군 뒤엔 다른 새처럼 덮친다
func _bombing(dist: float, dt: float, g: Game) -> float:
	y = move_toward(y, Data.GROUND - Data.BIRD_UP - 14.0 + sin(anim * 0.4) * 4.0, 80.0 * dt)
	anim += dt * 16.0
	if state == "windup":
		if timer <= 0.0:
			bomb = false
			g.drop_grenade(self, Vector2(g.player.x, g.player.d))
			cooldown = 2.5
			set_state("walk", 0.0)
		return 0.0
	if dist < 80.0 and entered and cooldown <= 0.0:
		set_state("windup", 0.45)
		return 0.0
	return face * speed * 1.1


func _bird(dist: float, dt: float, g: Game) -> float:
	if bomb:
		return _bombing(dist, dt, g)
	match state:
		"walk":
			y = move_toward(y, Data.GROUND - Data.BIRD_UP + sin(anim * 0.4) * 5.0, 80.0 * dt)
			anim += dt * 16.0
			if dist < 105.0 and same_lane and cooldown <= 0.0:
				set_state("windup", 0.35)
			return face * speed if dist > 30.0 else 0.0
		"windup":
			if timer <= 0.0:
				set_state("dive", 0.8)
		"dive":
			y = move_toward(y, g.player.y - 38.0, 150.0 * dt)
			if dist < 16.0 and same_lane and absf(y - g.player.y + 38.0) < 22.0:
				g.hurt_player(dmg, x, self)
				timer = 0.0
			if timer <= 0.0:
				cooldown = 1.6
				set_state("walk", 0.0)
			return face * 185.0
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
		_fit()
		g.explode(Vector2(x, d), 80.0, 40.0, 0.0)
		cooldown = 0.6
		set_state("walk", 0.0)


## 수류탄이나 로켓이 가까우면 구르고, 조준당한 채 총을 맞고 있어도 가끔 구른다
func _dodge(dt: float, g: Game, chance: float, wait: float) -> bool:
	if dodge_cd > 0.0:
		return false
	var danger := g.nades.any(func(n): return n.t < 0.55 and Game.floor_dist(Vector2(n.p.x, n.d), x, d) < 95.0)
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
	anim += dt * 10.0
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
				var m := gun_at() + Vector2.from_angle(a) * 36.0
				g.shots.append({"p": m, "v": Vector2.from_angle(a) * 430.0, "life": 1.3, "dmg": dmg * 0.4})
				g.fx.muzzle(m, a, 2.0)
				Sfx.play("rifle", 0.8)
				if shots_left <= 0:
					cooldown = randf_range(0.9, 1.5)
					set_state("walk", 0.0)
	return 0.0


func gun_at() -> Vector2:
	return Vector2(x, y + d - 43.0)


## 2단계: 베고, 돌진하고, 공중에서 덮친다
func _half(dist: float, dt: float, g: Game) -> float:
	var p := g.player
	if state == "walk" and _dodge(dt, g, 0.5, 1.8):
		return 0.0
	match state:
		"roll":
			return _rolling(dt)
		"walk":
			if dist < 56.0 and same_lane and cooldown <= 0.8:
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
			return face * 82.0 if dist > 40.0 else 0.0
		"pre_slash":
			if timer <= 0.0:
				Sfx.play("swing")
				strike = 0.25
				g.fx.slash(center(), face, 58.0)
				if dist < 66.0 and same_lane and p.y > Data.GROUND - 26.0:
					g.hurt_player(dmg * 0.8, x, self)
				cooldown = 1.3
				set_state("walk", 0.0)
		"pre_charge":
			if timer <= 0.0:
				set_state("charge", 0.7)
		"charge":
			if dist < 32.0 and same_lane and p.y > Data.GROUND - 24.0:
				g.hurt_player(dmg, x, self)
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
				if Game.floor_dist(Vector2(x, d), p.x, p.d) < 52.0 and p.on_ground():
					g.hurt_player(dmg, x, self)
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
			if dist < w / 2.0 + 20.0 and same_lane and g.player.y > Data.GROUND - 40.0:
				g.hurt_player(dmg * 0.6, x, self)
			return face * speed * (1.7 if g.dark_t > 0.0 else 1.0)
		"pre_charge":
			if timer <= 0.0:
				set_state("charge", 1.0)
		"charge":
			g.shake(1.2)
			if randf() < dt * 30.0:
				g.fx.dust(Vector2(x, Data.GROUND + d), 2)
			if dist < w / 2.0 + 14.0 and same_lane and g.player.y > Data.GROUND - 40.0:
				g.hurt_player(dmg, x, self)
			if timer <= 0.0:
				cooldown = 2.2 * rest
				set_state("walk", 0.0)
			return face * (370.0 if enraged() else 310.0)
		"pre_stomp":
			if timer <= 0.0:
				g.shake(9.0)
				Sfx.play("stomp")
				g.fx.dust(Vector2(x, Data.GROUND + d), 16)
				for d in [-1, 1]:
					g.waves.append({"x": x + d * 16.0, "d": d, "life": 1.3, "dmg": dmg * 0.8, "hit": false})
				cooldown = 2.0 * rest
				strike = 0.35
				set_state("walk", 0.0)
		"pre_throw":
			if timer <= 0.0:
				g.cars.append({"from": Vector2(x, y - h), "to": Vector2(g.player.x, g.player.d), "d0": d, "t": 0.0, "dmg": dmg})
				Sfx.play("dash")
				cooldown = 2.0
				strike = 0.35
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
