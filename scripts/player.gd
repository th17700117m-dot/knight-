class_name Player
extends RefCounted
## 플레이어의 움직임과 총. 입력은 g.input 에서만 읽는다(시험용 봇도 같은 길을 쓴다).

var x := Data.START_X
var y := Data.GROUND  ## 높이
var d := Data.DEPTH / 2.0  ## 바닥의 깊이
var vx := 0.0
var vy := 0.0
var push := 0.0
var hp: float
var face := 1
var aim := 0.0
var stab_at := Vector2.ZERO  ## 창으로 겨누는 곳
var anim := 0.0
var drawn := 1.0  ## 바꿔 든 총이 올라온 정도 (0~1)
var dropped := true  ## 이번 장전에서 빈 탄창을 떨어뜨렸는가
var turn := 0.0  ## 미니건 총열이 돈 정도
var whirl := 0.0  ## 총열이 도는 빠르기 (0~1)
var hot := 0.0  ## 총열이 달아오른 정도 (0~1)
var breath := 0.0  ## 숨 한 번의 어디쯤인가 (0~1)
var flash := 0.0
var iframe := 0.0
var dash_t := 0.0
var dash_cd := 0.0
var dash_dir := 1
var dash_dd := 0.0
var weapon := "pistol"
var ammo := {}
var fire_cd := 0.0
var next_shot := {}
var reload_t := 0.0
var reload_total := 1.0
var cut_t := 0.0  ## 장전을 끊고 손이 총으로 돌아가는 남은 시간
var cut_q := 0.0  ## 끊을 때 장전이 진행된 정도
var recoil := 0.0
var melee_out := false  ## 3번: 근접 무기를 들고 있다
var running := false
var moving := false
var wander := 0.0  ## 연사하는 총구가 지금 쏠린 쪽 (-1~1)
var bloom := 0.0  ## 연사로 벌어진 각도(도)
var burst := 0  ## 쉬지 않고 이어 쏜 발 수
var rest := 0.0
var melee_cd := 0.0
var swing := 0.0
var act := ""  ## 하고 있는 근접 동작 (moves.gd)
var act_from := 0.0  ## 모으던 자세에서 이어질 때의 첫 때
var pace := 1.0  ## 동작을 줄여 빨리 움직이는 정도
var strike_t := -1.0  ## 무기가 닿을 때까지 남은 시간. 0보다 작으면 없다
var strike := []  ## 모았다 놓은 공격이면 [종류, 모은 정도, 위력]
var swung := 9.0  ## 휘두르기 시작한 뒤 지난 시간
var tilt := 0.0  ## 장전하려고 총을 세운 정도
var shot_t := 9.0  ## 마지막으로 쏜 뒤 지난 시간
var racked := true  ## 쏜 뒤 펌프를 당겼는가
var loads := 0  ## 이어서 넣은 탄 수
var clicked := true  ## 이번 장전에서 넣는 소리가 났는가
var holster_t := 0.0
var heat := 0.0  ## 레이저 열기. 1이 되면 과열
var overheated := false
var ramp := 0.0  ## 계속 쏠수록 빨라지는 총: 0에서 1까지
var hand := 0  ## 쌍권총에서 이번에 쏠 손
var count := 0  ## 유탄 소총: 유탄까지 쏜 수
var volley := 0  ## 다연장 로켓: 이어서 나갈 로켓 수
var held := 0.0  ## 왼쪽 단추를 누르고 있은 시간
var tapped := false  ## 이번에 누른 동안 보통 공격이 나갔는가
var tap_t := 0.0  ## 쉬는 틈에 짧게 누른 것이 아직 살아 있는 시간
var owed := 0.0  ## 쉬는 틈에 놓아서 아직 못 내보낸 모으기
var lit := 0.0  ## 게이지가 다음 색으로 넘어가며 번쩍이는 시간
var fire_was := false
var charge := 0.0  ## 모은 정도: 0에서 1까지
var full := false  ## 다 모은 소리를 한 번만 내려고
var combo := false  ## 할버드의 다음 공격이 휘두르기인가
var swept := false  ## 지금 나가는 공격이 휘두르기인가
var slam := Vector2.ZERO  ## 지진 망치로 내리꽂는 중: 앞으로 나갈 거리, 떨어지기 시작한 높이. 0이면 아니다
var slam_t := 0.0
var lag := 0.0  ## 내리꽂은 뒤 움직이지 못하는 시간
var spin_t := 0.0  ## 휠윈드
var spin_all := 1.0  ## 이번 휠윈드의 길이
var spin_turns := 5.0  ## 이번 휠윈드가 도는 바퀴 수
var spin_face := 1
var spin_done := 0  ## 날이 지나가며 때린 반 바퀴의 수
var roll_safe := 0.0  ## 구르기의 무적이 남은 시간
var roll_face := 1
var spin_best := 1.0  ## 놓을 때의 게이지 위력
var opening := Data.OPENING_SHOTS  ## 첫 탄환: 장전한 뒤 아직 안 쏜 센 총알
var rolled_t := 0.0  ## 구른 뒤 센 공격이 이어지는 시간
var ambush := false  ## 기습 사격: 다음 총알은 치명타


const KICK := 0.7  ## 반동 1에 총이 밀리는 거리


func pivot() -> Vector2:
	return Vector2(x, y + d - 43.0)


func muzzle() -> Vector2:
	return muzzle_of(hand)


## which번째 총구의 자리. 그려진 총과 같은 자리, 같은 각도로 셈한다
func muzzle_of(which: int) -> Vector2:
	var m := Holds.muzzle(weapon, Holds.local(aim, face) + Holds.tug(weapon, rack()), which)
	return gun_at() + Vector2(m.x * face, m.y)


## 두 총구는 저마다 조준점을 겨눈다. 조준점이 아주 가까우면 심하게 꺾이지 않게 조금만 튼다
func aim_of(which: int, to: Vector2) -> float:
	if Hitbox.MUZZLES[weapon].size() < 2:
		return aim
	var m := muzzle_of(which)
	return aim + clampf(wrapf((to - m).angle() - aim, -PI, PI), -0.14, 0.14) * clampf((m.distance_to(to) - 12.0) / 30.0, 0.0, 1.0)


## 총을 받친 어깨. 쏘면 총구 반대쪽으로 밀렸다가 돌아온다
func gun_at() -> Vector2:
	return pivot() - Vector2.from_angle(aim) * recoil * KICK


## 창끝이 가리키는 방향
func stab() -> float:
	return Game.stab_angle(self, stab_at)


func rect() -> Rect2:
	return Rect2(x - 6.0, y + d - 58.0, 12.0, 58.0)


## 지금 쏘면 위아래로 이만큼(도) 흩어진다
func spread_now() -> float:
	return float(Data.WEAPONS[weapon].spread) + bloom


func on_ground() -> bool:
	return y >= Data.GROUND


## 그림 칸. 동작마다 몇 번째 칸부터인지는 Hitbox.SETS 에 있다
func frame() -> int:
	var s: Dictionary = Hitbox.SETS.hero
	if dash_t > 0.0:
		return s.roll + clampi(int((1.0 - dash_t / Data.PLAYER.dash_time) * s.rolls), 0, s.rolls - 1)
	if not on_ground():
		return s.jump + clampi(int(remap(vy, -Data.PLAYER.jump, Data.PLAYER.jump, 0.0, s.jumps)), 0, s.jumps - 1)
	if not moving:
		return s.idle + int(breath * s.idles) % int(s.idles)
	var k := posmod(int(anim / TAU * s.walk), s.walk)
	if vx * face < 0.0:  # 뒷걸음질
		k = s.walk - 1 - k
	return k + (s.run if running and vx * face >= 0.0 else 0)


func tick(dt: float, g: Game) -> void:
	flash = maxf(0.0, flash - dt)
	iframe = maxf(0.0, iframe - dt)
	roll_safe = maxf(0.0, roll_safe - dt)
	dash_cd = maxf(0.0, dash_cd - dt)
	# 0 아래로 남은 몫을 다음 발에서 갚는다. 그래야 FPS가 달라도 연사 속도가 같다
	fire_cd = maxf(-dt, fire_cd - dt)
	melee_cd = maxf(-dt, melee_cd - dt)
	swing = maxf(0.0, swing - dt)
	swung += dt
	_strike(dt, g)
	shot_t += dt
	drawn = minf(1.0, drawn + dt / Data.DRAW_TIME)
	var busy: bool = weapon == "lmg2" and not melee_out and not running and reload_t <= 0.0 and g.input.fire
	whirl = move_toward(whirl, 1.0 if busy else 0.0, dt * (5.0 if busy else 0.9))
	turn = fmod(turn + whirl * 34.0 * dt, 1.0)
	hot = clampf(hot + (dt / 5.0 if busy else -dt / 3.0), 0.0, 1.0)
	breath = fmod(breath + dt / Data.BREATH, 1.0)
	cut_t = maxf(0.0, cut_t - dt)
	tilt = move_toward(tilt, 1.0 if reload_t > 0.0 and not melee_out else 0.0, dt / 0.13)
	rolled_t = maxf(0.0, rolled_t - dt)
	recoil = move_toward(recoil, 0.0, 45.0 * dt)
	push = move_toward(push, 0.0, 500.0 * dt)
	var inp := g.input
	var w: Dictionary = Data.WEAPONS[weapon]
	stab_at = inp.aim
	face = 1 if inp.aim.x >= x else -1
	var to: Vector2 = inp.aim - pivot()
	aim = Holds.local(Holds.aim(weapon, Vector2(to.x * face, to.y)), face)

	var dir: float = inp.move
	var speed := g.move_speed()
	running = inp.run and dash_t <= 0.0 and (dir != 0.0 or inp.move_y != 0.0)
	rest += dt
	if rest > Data.KICK_REST:
		bloom = move_toward(bloom, 0.0, Data.KICK_RECOVER * dt)
	if running:
		speed *= Data.RUN_MULT
		reload_t = 0.0
	if w.has("slow") and inp.fire and not running and not melee_out and reload_t <= 0.0:
		speed *= w.slow
	if melee_out and inp.fire and not running:
		speed *= float(g.melee().get("slow", 1.0))
	if charge > 0.0:
		speed *= Data.CHARGE_SLOW
	if warding(g):
		speed *= Data.WARD_SLOW
	lag = maxf(0.0, lag - dt)
	if lag > 0.0:
		speed = 0.0
	vx = move_toward(vx, dir * speed, 900.0 * dt)
	if dash_t <= 0.0:
		d = clampf(d + inp.move_y * speed * Data.DEPTH_SPEED * dt, 0.0, Data.DEPTH)
	if inp.dash and g.gear.has("roll") and dash_cd <= 0.0 and slam == Vector2.ZERO and lag <= 0.0:
		dash_cd = Data.PLAYER.dash_cd
		dash_t = Data.PLAYER.dash_time
		dash_dir = int(signf(dir)) if dir != 0.0 else (0 if inp.move_y != 0.0 else face)
		dash_dd = inp.move_y
		iframe = maxf(iframe, dash_t + 0.08)
		roll_safe = dash_t + 0.08
		roll_face = dash_dir if dash_dir != 0 else face
		Sfx.play("dash", 0.8)
		g.fx.dust(Vector2(x, y + d), 6)
	if inp.jump and on_ground() and lag <= 0.0:
		vy = -Data.PLAYER.jump
		Sfx.play("jump", 0.7)
	if melee_out and g.melee().has("slam") and inp.fire and y < Data.GROUND - 16.0 and slam == Vector2.ZERO and dash_t <= 0.0:
		var leap := clampf(inp.aim.x - x, -170.0, 170.0)
		slam = Vector2(leap, y)
		slam_t = 0.0
		swung = 0.0
		strike_t = -1.0
	if slam != Vector2.ZERO:
		iframe = maxf(iframe, 0.12)
		var before := slam_t
		slam_t += dt
		if slam_t < Data.SLAM_HANG:  # 머리 위로 들고 잠깐 떠 있는다
			vx = slam.x * 0.6
			vy = -46.0 * (1.0 - slam_t / Data.SLAM_HANG)
		else:  # 천천히 시작해 점점 빠르게 꽂힌다
			if before < Data.SLAM_HANG:
				slam.y = y
				Sfx.play("dash", 0.9)
			var k := (slam_t - Data.SLAM_HANG) / Data.SLAM_DROP
			vx = slam.x * 2.4 * minf(k, 1.0)
			vy = maxf(40.0, 2.0 * (Data.GROUND - slam.y) * k / Data.SLAM_DROP)
			g.fx.ghost(self)
	elif dash_t > 0.0:
		dash_t -= dt
		if dash_t <= 0.0:
			rolled_t = Data.ROLLSHOT_TIME
			ambush = true
		vx = dash_dir * Data.PLAYER.dash_speed
		vy = minf(vy, 0.0)
		d = clampf(d + dash_dd * Data.PLAYER.dash_speed * 0.5 * dt, 0.0, Data.DEPTH)
		if int(dash_t / 0.06) != int((dash_t + dt) / 0.06):  # 뒤에 남는 흐린 잔상
			g.fx.ghost(self)
			g.fx.dust(Vector2(x - dash_dir * 6.0, y + d), 2)
	x = clampf(x + (vx + push) * dt, Data.WALL_X + 6.0, Data.WORLD_W - 40.0)
	if not on_ground() or vy < 0.0:
		y += vy * dt + 0.5 * Data.PLAYER.gravity * dt * dt
		vy += Data.PLAYER.gravity * dt
		if y >= Data.GROUND:
			y = Data.GROUND
			vy = 0.0
			g.fx.dust(Vector2(x, y + d), 3)
			if slam != Vector2.ZERO:
				slam = Vector2.ZERO
				_act(g.melee_id + "_land", 9.0)
				vx = 0.0
				lag = Data.SLAM_LAG
				swing = Data.SWING
				swung = 0.0
				melee_cd = Data.SLAM_LAG
				g.melee_slam()
	moving = absf(vx) > 8.0 or inp.move_y != 0.0
	var foot := int(anim / PI)
	anim += maxf(absf(vx), absf(inp.move_y) * speed * 0.7) * dt * TAU / (80.0 if running else 52.0)
	if int(anim / PI) != foot and moving and on_ground() and dash_t <= 0.0:
		Sfx.step(Data.stage(g.night), running)

	_charge(dt, g)
	if spin_t > 0.0:
		spin_t -= dt
		if not melee_out:
			spin_t = 0.0
		while melee_out and spin_done < int(spin_turns * 2.0) and spin_turn() >= spin_done * PI:  # 날이 지나가는 쪽이 맞는다
			g.whirl(spin_best, spin_face * (1 if spin_done % 2 == 0 else -1))
			spin_done += 1
	var firing: bool = inp.fire and not running and not melee_out and reload_t <= 0.0
	ramp = clampf(ramp + (dt / float(w.get("ramp_time", 1.0)) if firing and w.has("ramp") else -dt * 2.0), 0.0, 1.0)
	_cool(dt, g)
	if g.perk("holster") > 0.0:
		_holster(dt, g)
	if not racked and shot_t > rack_wait(w):  # 펌프를 당길 때 빈 탄피가 튀어나온다
		racked = true
		if not melee_out:
			g.fx.casing(pivot() + Vector2.from_angle(aim) * 13.0, face, weapon, Data.GROUND + d)
			if w.base == "sniper":
				Sfx.play("bolt2" if weapon.ends_with("2") else "bolt", 0.9, 0.03)
			else:
				Sfx.play("click", 0.8)
	if not melee_out and not running:
		if w.has("heat"):
			_laser(g, w)
		else:
			_gun(dt, g, w)
	var pressed: bool = inp.fire and not fire_was
	fire_was = inp.fire
	if melee_out and pressed and strike_t < 0.0 and melee_cd <= 0.0 and warding(g) and g.ward_pool >= Data.WARD_LEAST:
		melee_cd = 0.4  # 막아 모은 것을 방패로 밀어 터뜨린다
		swing = Data.SWING
		swung = 0.0
		_act("shield2", 9.0)
		strike = ["burst", 1.0, 1.0]
		strike_t = Fight.wait("shield2", pace)
	if melee_out and (inp.fire or tap_t > 0.0) and owed <= 0.0 and not running and melee_cd <= 0.0 and spin_t <= 0.0 and slam == Vector2.ZERO and not g.melee().has("ward") and g.blade.is_empty() and (held <= Data.TAP or not g.melee().has("charge")):
		tapped = true
		tap_t = 0.0
		melee_cd = minf(0.0, melee_cd) + float(g.melee().cd) / g.melee_rate()
		swept = g.melee().has("combo") and combo
		combo = not swept
		swing = Data.SWING
		swung = 0.0
		if g.melee().style == "saw":
			_act(g.melee_id + "_cut", 9.0)
			g.melee_hit()
		else:
			var move := g.melee_id + ("_sweep" if swept else "_turn" if Moves.LIST.has(g.melee_id + "_turn") else "")
			_act(move, float(g.melee().cd) / g.melee_rate())
			strike = []
			strike_t = Fight.wait(move, pace)


## 쏜 뒤 펌프를 당기기까지. 공격 속도가 빠르면 그만큼 빨리 당긴다
func rack_wait(w: Dictionary) -> float:
	return (0.3 if Data.BOLTS.has(w.base) else 0.12) * minf(1.0, 1.5 / float(w.rate))


## 펌프를 당기는 중이면 1에서 0으로
func rack() -> float:
	var w: Dictionary = Data.WEAPONS[weapon]
	if not (w.has("shell") or Data.BOLTS.has(w.base)) or tilt > 0.5:
		return 0.0
	return clampf(1.0 - (shot_t - rack_wait(w)) / Holds.RACK, 0.0, 1.0) if shot_t > rack_wait(w) else 0.0


## 꾹 누르기. 누르는 순간 보통 공격이 나가고, 그대로 누르고 있으면 모았다가 놓을 때 나간다
func _charge(dt: float, g: Game) -> void:
	var c: Dictionary = (g.melee() if melee_out else Data.WEAPONS[weapon]).get("charge", {})
	lit = maxf(0.0, lit - dt)
	if c.is_empty() or running or dash_t > 0.0 or spin_t > 0.0 or melee_out and not g.blade.is_empty() or (not melee_out and (reload_t > 0.0 or int(ammo[weapon]) <= 0)):
		# 장전이나 구르기가 끝날 때까지 누르고 있었으면 바로 모으기 시작한다
		held = Data.TAP if g.input.fire and not c.is_empty() else 0.0
		tapped = true
		charge = 0.0
		owed = 0.0
		tap_t = 0.0
		return
	tap_t = maxf(0.0, tap_t - dt)
	if owed > 0.0 and _free():  # 쉬는 틈에 놓았으면 틈이 끝나자마자 나간다
		charge = owed
		owed = 0.0
		_release(g, c)
		charge = 0.0
	if not g.input.fire:
		if held > Data.CLICK and charge > 0.0:
			if _free():
				_release(g, c)
			else:
				owed = charge
		elif held > 0.0 and not tapped:
			tap_t = Data.TAP_KEEP
		held = 0.0
		charge = 0.0
		full = false
		tapped = false
		return
	held += dt
	if held <= Data.TAP:
		return
	var k := held / float(c.time)
	if c.has("sweet"):
		if k > 1.0 + Data.SWEET_HOLD / float(c.time):
			k = 0.75
	var was := grade() if charge > 0.0 else 0
	charge = clampf(k, 0.01, 1.0)
	if grade() > was:
		lit = 0.14
	if charge >= 1.0 and not full:
		full = true
		Sfx.play("ready")


## 모은 것을 지금 내보낼 수 있는가
func _free() -> bool:
	return strike_t < 0.0 if melee_out else fire_cd <= 0.0


## 게이지 색: 0 빨강, 1 주황, 2 초록
func grade() -> int:
	return 2 if charge >= 1.0 else 1 if charge >= 0.5 else 0


func _release(g: Game, c: Dictionary) -> void:
	if not melee_out:
		_shoot(g, Data.WEAPONS[weapon], charge)
		return
	var best: float = Data.CHARGE_POWER[grade()]
	swing = Data.SWING
	swung = 0.0
	melee_cd = maxf(melee_cd, 0.3)
	match c.kind:
		"spin":
			spin_best = best
			spin_t = Data.SPIN_TIME * best
			spin_all = spin_t
			spin_turns = maxf(2.0, roundf(spin_t / Data.SPIN_LAP))
			spin_face = face
			spin_done = 0
			Sfx.play("roar", 0.3)
		_:
			var move := g.melee_id + ("_throw" if c.kind == "throw" else "_launch" if c.kind == "launch" else "")
			_act(move, 9.0, float(Moves.LIST[move].charge))
			strike = [] if c.kind == "wave" and charge < 1.0 else [c.kind, charge, best]  # 흑도는 덜 모으면 보통 베기다
			strike_t = Fight.wait(move, pace, act_from)
			melee_cd = maxf(melee_cd, strike_t + 0.25)


## 근접 동작을 시작한다. period: 다음 공격까지의 시간
func _act(move: String, period: float, from := 0.0) -> void:
	act = move
	act_from = from
	pace = Fight.pace(move, period)


## 휘두른 무기가 닿는 순간 때린다. 무기를 바꾸거나 달리면 헛친다
func _strike(dt: float, g: Game) -> void:
	if strike_t < 0.0:
		return
	strike_t -= dt
	if not melee_out or dash_t > 0.0:
		strike_t = -1.0
	elif strike_t <= 0.0:
		strike_t = -1.0
		if strike.is_empty():
			g.melee_hit()
		else:
			g.melee_release(strike[0], strike[1], strike[2])


## 휠윈드로 돈 각도. 느리게 시작해 빨라졌다가 느려지며 멈춘다
func spin_turn() -> float:
	var k := clampf(1.0 - spin_t / spin_all, 0.0, 1.0)
	return spin_turns * TAU * (k - 0.42 / TAU * sin(k * TAU))


## 도는 빠르기 (0~1)
func spin_speed() -> float:
	return (1.0 - 0.42 * cos(clampf(1.0 - spin_t / spin_all, 0.0, 1.0) * TAU)) / 1.42


## 지금 그릴 근접 동작 [동작, 때, 덧칸]. 덧칸이 0이면 숨 쉬는 칸, 1이면 뛰는 칸
func stance(g: Game) -> Array:
	var id := g.melee_id
	var m: Dictionary = Moves.LIST[id]
	if slam != Vector2.ZERO:
		return [id + "_air", clampf(slam_t / Data.SLAM_HANG * 0.5, 0.0, 0.5) if slam_t < Data.SLAM_HANG else clampf(0.5 + 0.5 * (slam_t - Data.SLAM_HANG) / Data.SLAM_DROP, 0.5, 0.99), -1]
	var busy := act.get_slice("_", 0) == id
	if busy and act.ends_with("_cut"):
		if swung < 0.15:
			return [act, fmod(g.time_played * 18.0, 1.0), -1]
	elif busy:
		var t := Fight.at(act, swung, pace, act_from)
		if t < 1.0:
			return [act, t, -1]
	if running:
		return [id, 0.0, 1.0]
	if charge > 0.0:
		var c: Dictionary = g.melee().charge
		var move := id + ("_throw" if c.kind == "throw" else "_launch" if c.kind == "launch" else "_coil" if c.kind == "spin" else "")
		return [move, float(Moves.LIST[move].charge) * minf(1.0, charge * (1.6 if c.kind == "wave" else 3.0)), -1]
	if id == "knife2" and not g.blade.is_empty():
		return ["knife2_bare", 0.0, -1]
	if id == "shield2" and g.ward_t > 0.0:
		return [id, 1.0 - g.ward_t / 0.3, -1]
	if id.begins_with("saw"):
		return [id, fmod(g.time_played * 11.0, 0.5), -1]
	return [id, 0.0, -1 if moving else minf(breath, 0.999)]


## 플라즈마 방패를 들고 있는가. 달리는 동안에는 내린다
func warding(g: Game) -> bool:
	return melee_out and g.melee().has("ward") and not running and dash_t <= 0.0


func _gun(dt: float, g: Game, w: Dictionary) -> void:
	if reload_t > 0.0 and w.has("shell") and g.input.fire and int(ammo[weapon]) > 0:
		cut_q = 1.0 - reload_t / reload_total  # 손이 있던 자리에서 총으로 돌아간다
		cut_t = Holds.CUT
		reload_t = 0.0  # 한 발씩 넣는 총은 넣다 말고 쏠 수 있다
	if reload_t > 0.0:
		reload_t -= dt
		if not dropped and reload_t < reload_total * 0.88:
			_eject(g)
		if not clicked and reload_t < reload_total * (1.0 - Holds.SEAT if w.base == "rpg" else 1.0 - Holds.GRAB if weapon == "pistol2" else 0.1 if w.has("shell") else 0.24):  # 탄이 들어가는 순간
			clicked = true
			Sfx.play("reload")
		if reload_t <= 0.0:
			if w.has("shell") and int(ammo[weapon]) + 1 < g.mag_size(weapon):
				ammo[weapon] = int(ammo[weapon]) + 1
				var late := reload_t
				start_reload(g)
				loads += 1
				reload_t += late
			else:
				ammo[weapon] = g.mag_size(weapon)
				opening = Data.OPENING_SHOTS
				Sfx.play("ready")
				if w.has("shell"):  # 다 넣고 펌프를 한 번 당긴다
					shot_t = rack_wait(w) - 0.065  # 총을 눕히는 대로 바로
					racked = true
		return
	if int(ammo[weapon]) <= 0 or (g.input.reload and int(ammo[weapon]) < g.mag_size(weapon)):
		loads = 0
		start_reload(g)
		return
	if not g.input.fire and volley == 0 and tap_t <= 0.0:
		return
	if fire_cd > 0.0 or w.has("charge") and (held > Data.TAP or owed > 0.0):
		return
	tapped = true
	tap_t = 0.0
	_shoot(g, w)


func _shoot(g: Game, w: Dictionary, power := 0.0) -> void:
	hand = 1 - hand
	fire_cd = minf(0.0, fire_cd) + 1.0 / (float(w.rate) * g.rate_mult() * (1.0 + float(w.get("ramp", 0.0)) * ramp))
	ammo[weapon] = int(ammo[weapon]) - 1
	if w.has("volley"):  # 세 발이 짧은 간격으로 이어진다
		volley = (volley + 1) % int(w.volley)
		if volley > 0 and int(ammo[weapon]) > 0:
			fire_cd = 0.4
		else:
			volley = 0
	var last: bool = ammo[weapon] == 0 and g.perk("last") > 0.0 and not w.has("arrow")
	var dmg: float = w.dmg * g.damage_mult() * _shot_mult(g, w.has("arrow"))
	if power > 0.0:
		ammo[weapon] = maxi(0, int(ammo[weapon]) - int(4.0 * power))
		if power >= 1.0:
			_kickback(g, w)
			g.storm(muzzle() - Vector2.from_angle(aim) * float(w.len), aim, w, dmg * Data.THUNDER)
			return
		w = w.merged({"arc": w.arc + int(power * 5.0), "bolt": w.bolt + 3.0 * power}, true)
		dmg *= 1.0 + (Data.THUNDER * 0.6 - 1.0) * power
	if w.has("volley"):  # 첫 발은 바닥을 얼리고, 더 강한 둘째 발은 적을 따라간다
		w = w.merged({"ice": true} if volley == 1 else {"home": null}, true)
		dmg *= 0.6 if volley == 1 else 1.4
	if last:
		dmg *= 2.0 + g.perk("last")
	var m := muzzle()
	var opt := {"last": true} if last else {}
	if _ambush(g):
		opt.crit = true
	if w.has("blast") and g.hover == null and g.input.aim.y > Data.GROUND:
		opt.stop = m.distance_to(g.input.aim)  # 바닥을 찍으면 그 자리에서 터진다
	# 총구보다 가까이 붙은 놈도 맞게, 그럴 땐 어깨에서부터 날아간다
	if g.zombies.any(func(z): return not z.hit(pivot(), m, 1.5).is_empty()):
		m = pivot()
	for shot in 2 if randf() < Data.DOUBLE_SHOT * g.perk("double") else 1:
		for i in int(w.pellets):
			var a := aim_of(hand, g.input.aim) + (_shake(w) if int(w.pellets) == 1 and not w.has("flame") else deg_to_rad(randf_range(-1.0, 1.0) * spread_now()))
			if w.has("slug") and i == 0:  # 부채꼴 한가운데로 곧게 나가는 큰 탄환
				g.add_bullet(m - Vector2.from_angle(aim) * 14.0 * shot, aim, w, dmg * float(w.slug), opt)
				g.bullets[-1].life *= 2.0
				g.bullets[-1].erase("fall")
				g.bullets[-1].big = true
				continue
			if w.has("slug"):  # 산탄은 가운데 탄환을 비켜 퍼진다
				a += deg_to_rad(2.2) * (1.0 if wrapf(a - aim, -PI, PI) > 0.0 else -1.0)
			g.add_bullet(m - Vector2.from_angle(aim) * 14.0 * shot, a, w, dmg, opt)  # 덤은 바로 뒤를 따라간다
			if w.has("sink"):
				g.bullets[-1].floor = g.arrow_floor()
	if w.has("grenade"):
		count += 1
		if count % int(w.grenade) == 0:
			# 총열 아래에서 나가 포물선으로 떨어지는 둥근 유탄
			g.add_bullet(m + Vector2(0, 4), aim, {"speed": 400.0, "knock": 0.0, "life": 2.5, "pierce": 0, "blast": 62.0}, dmg * 5.0, {"bounced": true})
			g.bullets[-1].shell = true
			g.bullets[-1].v.y -= 90.0
			g.bullets[-1].floor = Data.GROUND + d
			Sfx.play("rpg", 0.6)
	_kickback(g, w)
	if not w.has("arrow"):
		if w.has("flame"):  # 불을 뿜는 총은 불줄기가 총구에서 바로 이어진다
			pass
		elif w.has("bolt"):
			g.fx.coil(muzzle(), aim, float(w.bolt))
		else:
			g.fx.muzzle(muzzle(), aim, w.recoil)
	shot_t = 0.0
	racked = not (w.has("shell") or Data.BOLTS.has(w.base))
	if racked:
		g.fx.casing(pivot() + Vector2.from_angle(aim) * 13.0, face, weapon, Data.GROUND + d)
	Sfx.shot(weapon, w.base, Data.stage(g.night) > 0)


## 한 발이 빗나가는 각도. 첫 발은 거의 곧고, 연사하면 총구가 들리면서 앞 발의 자리에서 이어 흔들린다
func _shake(w: Dictionary) -> float:
	wander = clampf(wander * 0.72 + randfn(0.0, 0.42), -1.15, 1.15)
	var off := float(w.spread) * (0.45 * randf_range(-1.0, 1.0) + 0.55 * wander) + bloom * (wander * Data.WANDER + randf_range(-0.2, 0.2))
	return deg_to_rad(off - (bloom * Data.CLIMB) * (1.0 if cos(aim) >= 0.0 else -1.0))


func _kickback(g: Game, w: Dictionary) -> void:
	recoil = w.recoil
	burst = 1 if rest > 0.25 else burst + 1
	if burst > int(w.get("steady", 0)):
		bloom = minf(bloom + float(w.kick), w.kick_max)
	rest = 0.0
	push -= cos(aim) * float(w.recoil) * 5.0
	g.shake(w.shake)
	g.cam_kick -= Vector2.from_angle(aim) * float(w.recoil) * 0.5


## 첫 탄환과 회피 사격. 쏠 때마다 장전하는 활에는 첫 탄환이 안 붙는다
func _shot_mult(g: Game, arrow := false) -> float:
	var out := (1.0 + g.share("opening") if opening > 0 and not arrow else 1.0) * (1.0 + g.share("rollshot") if rolled_t > 0.0 else 1.0)
	opening -= 1
	return out


func _ambush(g: Game) -> bool:
	var yes := ambush and rolled_t > 0.0 and g.synergy("ambush")
	ambush = false
	return yes


## 레이저는 탄 대신 열이 쌓인다. 끝까지 달궈지면 다 식을 때까지 못 쏜다
func _laser(g: Game, w: Dictionary) -> void:
	if not g.input.fire or overheated or fire_cd > 0.0:
		return
	fire_cd = minf(0.0, fire_cd) + 1.0 / (float(w.rate) * g.rate_mult())
	heat += float(w.heat) / g.mag_mult()
	rest = 0.0
	recoil = w.recoil
	g.shake(w.shake)
	g.fire_laser(muzzle() - Vector2.from_angle(aim) * float(w.len), aim, w, w.dmg * g.damage_mult() * _shot_mult(g) * (2.0 if randf() < Data.DOUBLE_SHOT * g.perk("double") else 1.0), false, _ambush(g))
	Sfx.play("laser", 0.7)
	if heat >= 1.0:
		heat = 1.0
		overheated = true
		Sfx.play("deny")


func _cool(dt: float, g: Game) -> void:
	if heat <= 0.0 or (not overheated and rest < 0.25):
		return
	# 총을 바꿔 들면 천천히 식는다
	var speed := 1.0 if Data.WEAPONS[weapon].has("heat") and not melee_out else 0.4
	heat = maxf(0.0, heat - dt * speed / (float(Data.WEAPONS.laser.reload) * g.reload_mult()))
	if heat <= 0.0 and Data.WEAPONS[weapon].has("heat"):
		opening = Data.OPENING_SHOTS
	if heat <= 0.0 and overheated:
		overheated = false
		Sfx.play("ready")


func _holster(dt: float, g: Game) -> void:
	# 손에 안 든 총. 근접 무기를 들고 있으면 두 자루 다 해당된다
	var away := g.slots.filter(func(id): return id != "" and (melee_out or id != weapon) and int(ammo[id]) < g.mag_size(id))
	if away.is_empty():
		holster_t = 0.0
		return
	holster_t += dt
	if holster_t >= Data.HOLSTER_TIME:
		holster_t = 0.0
		for id in away:
			ammo[id] = g.mag_size(id)
		Sfx.play("ready", 0.6)


## 빈 탄창이 총에서 빠져 떨어진다
func _eject(g: Game) -> void:
	dropped = true
	var a := Holds.local(aim, face)
	if weapon == "pistol2":  # 탄창이 아니라 총을 통째로 버린다
		var two := Holds.twin(a, Holds.TOSS - 0.001)
		for i in 2:
			var at: Vector2 = pivot() + Vector2(two[i][0].x * face, two[i][0].y)
			g.fx.litter("twin%d" % (i + 1), at, d, Vector2(face * [95.0, -60.0][i] + vx * 0.4, [-150.0, -95.0][i]), face)
			g.fx.pieces[-1].rot = two[i][1] * face
			g.fx.pieces[-1].spin = face * [-13.0, 11.0][i]
		return
	var list: Array = Data.DROPS.get(weapon, [])
	for i in list.size():
		var at := Holds.hip(weapon, a) + Holds.port(weapon).rotated(a)
		at = pivot() + Vector2((at.x + i * 4.0) * face, at.y)
		g.fx.litter(list[i], at, d, Vector2(face * randf_range(-28.0, 34.0) + vx * 0.4, randf_range(-20.0, 25.0)), face)
	if weapon == "rpg":  # 뒤로 빠지는 연기
		g.fx.dust(pivot() - Vector2.from_angle(aim) * 14.0, 7)


func start_reload(g: Game) -> void:
	volley = 0
	reload_total = float(Data.WEAPONS[weapon].reload) * g.reload_mult()
	reload_t = reload_total
	clicked = false
	dropped = false


func equip(id: String, g: Game) -> void:
	if id == "" or (id == weapon and not melee_out) or not g.slots.has(id):
		return
	# 총마다 다음 발까지 남은 시간을 기억한다. 바꿔 들었다 돌아와도 더 빨리 못 쏜다
	next_shot[weapon] = g.time_played + fire_cd
	g.cancel_aim()
	weapon = id
	drawn = 0.0
	melee_out = false
	reload_t = 0.0
	fire_cd = maxf(0.15, float(next_shot.get(id, 0.0)) - g.time_played)
	bloom = 0.0
	ramp = 0.0
	volley = 0
	opening = 0  # 바꿔 들기만 해서는 안 채워진다
	g.swap_t = Data.SWAP_TIME
	Sfx.play("click")


func draw_melee(g: Game) -> void:
	if melee_out or g.melee_id == "":
		return
	melee_out = true
	reload_t = 0.0
	g.cancel_aim()
	g.swap_t = Data.SWAP_TIME
	Sfx.play("click")
