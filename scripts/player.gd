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
var anim := 0.0
var flash := 0.0
var iframe := 0.0
var dash_t := 0.0
var dash_cd := 0.0
var dash_dir := 1
var dash_dd := 0.0
var weapon := "pistol"
var ammo := {}
var fire_cd := 0.0
var reload_t := 0.0
var reload_total := 1.0
var recoil := 0.0
var melee_out := false  ## 3번: 근접 무기를 들고 있다
var rush_t := 0.0
var running := false
var bloom := 0.0  ## 연사로 벌어진 각도(도)
var rest := 0.0
var melee_cd := 0.0
var swing := 0.0
var holster_t := 0.0
var heat := 0.0  ## 레이저 열기. 1이 되면 과열
var overheated := false


func pivot() -> Vector2:
	return Vector2(x, y + d - 15.0)


func muzzle() -> Vector2:
	return pivot() + Vector2.from_angle(aim) * (float(Data.WEAPONS[weapon].len) + 5.0)


func rect() -> Rect2:
	return Rect2(x - 5.0, y + d - 26.0, 10.0, 26.0)


## 지금 쏘면 위아래로 이만큼(도) 흩어진다
func spread_now() -> float:
	return float(Data.WEAPONS[weapon].spread) + bloom


func on_ground() -> bool:
	return y >= Data.GROUND


func tick(dt: float, g: Game) -> void:
	flash = maxf(0.0, flash - dt)
	iframe = maxf(0.0, iframe - dt)
	dash_cd = maxf(0.0, dash_cd - dt)
	fire_cd = maxf(0.0, fire_cd - dt)
	melee_cd = maxf(0.0, melee_cd - dt)
	swing = maxf(0.0, swing - dt)
	rush_t = maxf(0.0, rush_t - dt)
	recoil = move_toward(recoil, 0.0, 45.0 * dt)
	push = move_toward(push, 0.0, 500.0 * dt)
	var inp := g.input
	var w: Dictionary = Data.WEAPONS[weapon]
	aim = (Vector2(inp.aim) - pivot()).angle()
	face = 1 if inp.aim.x >= x else -1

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
	vx = move_toward(vx, dir * speed, 900.0 * dt)
	if dash_t <= 0.0:
		d = clampf(d + inp.move_y * speed * Data.DEPTH_SPEED * dt, 0.0, Data.DEPTH)
	if inp.dash and g.gear.has("roll") and dash_cd <= 0.0:
		dash_cd = Data.PLAYER.dash_cd
		dash_t = Data.PLAYER.dash_time
		dash_dir = int(signf(dir)) if dir != 0.0 else (0 if inp.move_y != 0.0 else face)
		dash_dd = inp.move_y
		iframe = maxf(iframe, dash_t + 0.08)
		Sfx.play("dash", 0.8)
		g.fx.dust(Vector2(x, y + d), 6)
	if inp.jump and on_ground():
		vy = -Data.PLAYER.jump
		Sfx.play("jump", 0.7)
	if dash_t > 0.0:
		dash_t -= dt
		vx = dash_dir * Data.PLAYER.dash_speed
		vy = minf(vy, 0.0)
		d = clampf(d + dash_dd * Data.PLAYER.dash_speed * 0.5 * dt, 0.0, Data.DEPTH)
		g.fx.ghost(self)
	x = clampf(x + (vx + push) * dt, Data.WALL_X + 6.0, Data.WORLD_W - 40.0)
	if not on_ground() or vy < 0.0:
		vy += Data.PLAYER.gravity * dt
		y += vy * dt
		if y >= Data.GROUND:
			y = Data.GROUND
			vy = 0.0
			g.fx.dust(Vector2(x, y + d), 3)
	anim += maxf(absf(vx), absf(inp.move_y) * speed * 0.7) * dt * 0.13

	_cool(dt, g)
	if not melee_out and not running:
		if w.has("heat"):
			_laser(g, w)
		else:
			_gun(dt, g, w)
	if (inp.melee or (melee_out and inp.fire)) and not running and melee_cd <= 0.0:
		melee_cd = g.melee().cd
		swing = 0.16
		g.melee_hit()


func _gun(dt: float, g: Game, w: Dictionary) -> void:
	if g.perk("holster") > 0.0:
		_holster(dt, g)
	if reload_t > 0.0 and w.has("shell") and g.input.fire and int(ammo[weapon]) > 0:
		reload_t = 0.0  # 한 발씩 넣는 총은 넣다 말고 쏠 수 있다
	if reload_t > 0.0:
		reload_t -= dt
		if reload_t <= 0.0:
			if w.has("shell") and int(ammo[weapon]) + 1 < g.mag_size(weapon):
				ammo[weapon] = int(ammo[weapon]) + 1
				start_reload(g)
			else:
				ammo[weapon] = g.mag_size(weapon)
				Sfx.play("ready")
		return
	if int(ammo[weapon]) <= 0 or (g.input.reload and int(ammo[weapon]) < g.mag_size(weapon)):
		start_reload(g)
		return
	if not g.input.fire:
		return
	if fire_cd > 0.0:
		return
	fire_cd = 1.0 / (float(w.rate) * g.rate_mult())
	ammo[weapon] = int(ammo[weapon]) - 1
	var last: bool = ammo[weapon] == 0 and g.perk("last") > 0.0
	var dmg: float = w.dmg * g.damage_mult() * g.weapon_mult(weapon)
	if last:
		dmg *= 2.0 + g.perk("last")
	var m := muzzle()
	var opt := {"last": true} if last else {}
	if w.has("blast") and g.hover == null and g.input.aim.y > Data.GROUND:
		opt.stop = m.distance_to(g.input.aim)  # 바닥을 찍으면 그 자리에서 터진다
	for i in int(w.pellets):
		var a := aim + deg_to_rad(randf_range(-1.0, 1.0) * spread_now())
		g.add_bullet(m, a, w, dmg, opt)
	recoil = w.recoil
	bloom = minf(bloom + float(w.kick), w.kick_max)
	rest = 0.0
	push -= cos(aim) * float(w.recoil) * 5.0
	g.shake(w.shake)
	g.cam_kick -= Vector2.from_angle(aim) * float(w.recoil) * 0.5
	if not w.has("arrow"):
		g.fx.muzzle(m, aim, w.recoil)
	if Fx.CASINGS.has(weapon):
		g.fx.casing(pivot() + Vector2.from_angle(aim) * 4.0, face, weapon, Data.GROUND + d)
	Sfx.play(weapon)


## 레이저는 탄 대신 열이 쌓인다. 끝까지 달궈지면 다 식을 때까지 못 쏜다
func _laser(g: Game, w: Dictionary) -> void:
	if not g.input.fire or overheated or fire_cd > 0.0:
		return
	fire_cd = 1.0 / (float(w.rate) * g.rate_mult())
	heat += float(w.heat) / (1.0 + g.bonus("mag"))
	rest = 0.0
	recoil = w.recoil
	g.shake(w.shake)
	g.fire_laser(muzzle(), aim, w, w.dmg * g.damage_mult() * g.weapon_mult(weapon))
	Sfx.play("laser", 0.7)
	if heat >= 1.0:
		heat = 1.0
		overheated = true
		Sfx.play("deny")


func _cool(dt: float, g: Game) -> void:
	if heat <= 0.0 or (not overheated and rest < 0.25):
		return
	# 총을 바꿔 들면 천천히 식는다
	var speed := 1.0 if weapon == "laser" and not melee_out else 0.4
	heat = maxf(0.0, heat - dt * speed / (float(Data.WEAPONS.laser.reload) * g.reload_mult()))
	if heat <= 0.0 and overheated:
		overheated = false
		Sfx.play("ready")


func _holster(dt: float, g: Game) -> void:
	var other: String = g.slots[1 - g.slots.find(weapon)]
	if other == "" or int(ammo[other]) >= g.mag_size(other):
		holster_t = 0.0
		return
	holster_t += dt
	if holster_t >= Data.HOLSTER_TIME:
		holster_t = 0.0
		ammo[other] = g.mag_size(other)
		Sfx.play("ready", 0.6)


func start_reload(g: Game) -> void:
	reload_total = float(Data.WEAPONS[weapon].reload) * g.reload_mult() * (0.5 if rush_t > 0.0 else 1.0)
	reload_t = reload_total
	Sfx.play("reload")


func equip(id: String, g: Game) -> void:
	if (id == weapon and not melee_out) or not g.slots.has(id):
		return
	weapon = id
	melee_out = false
	reload_t = 0.0
	fire_cd = 0.15
	bloom = 0.0
	Sfx.play("click")


func draw_melee() -> void:
	if melee_out:
		return
	melee_out = true
	reload_t = 0.0
	Sfx.play("click")
