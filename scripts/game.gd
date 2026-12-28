class_name Game
extends Node2D
## 한 판의 진행: 밤(웨이브) -> 상점 -> 다음 밤. 모든 움직임은 tick()에서 돈다.

signal run_ended(result: Dictionary)

const SPIT_GRAVITY := 520.0

var night := 0
var phase := "fight"  # fight, clear, shop, dying, over
var phase_t := 0.0
var dollars := 0
var bosses := 0
var kills := 0
var time_played := 0.0
var weapons: Array[String] = ["pistol"]
var slots: Array[String] = ["pistol", ""]  ## 들고 나가는 총 두 자루
var gear: Array[String] = []
var melees: Array[String] = []
var melee_id := ""  ## 3번에 든 근접 무기
var perks := {}
var offers: Array[Dictionary] = []  ## {kind, id, tier, price}, 산 자리는 빈 사전
var tiers := {"pistol": 0}  ## 가진 무기의 등급
var ranks := {}  ## 능력치와 스킬을 산 등급 가운데 가장 높은 것
var rerolls := 0
var revived := false
var day_start := {}  ## 이 밤을 시작할 때의 상태. 싸우다 저장하면 이걸 남긴다

var player := Player.new()
var zombies: Array[Zombie] = []
var bullets: Array[Dictionary] = []
var spits: Array[Dictionary] = []
var nades: Array[Dictionary] = []
var waves: Array[Dictionary] = []
var pickups: Array[Dictionary] = []
var to_spawn := 0
var spawn_t := 0.0
var boss: Zombie = null
var pets: Array[String] = []
var pet_id := ""  ## 지금 데리고 다니는 펫
var pet: Pet = null
var ally_gun := ""  ## 생존자에게 쥐여 준 무기
var ally_melee := ""
var marked: Zombie = null  ## 부엉이가 표시한 적
var cash_left := 0.0  ## 1달러가 안 되는 나머지
var bar_hp := 0.0  ## 바리케이드에 남은 체력
var bar_max := 1.0
var bar_flash := 0.0
var mines: Array[Dictionary] = []  ## 바닥에 깐 지뢰 {x, d}
var bought: Array[String] = []  ## 오늘 아침에 산 소모품
var mag_cd := 0.0
var turret := Vector2.ZERO  ## 주인공 머리 위를 떠다니는 포탑의 자리
var turret_cd := 0.0
var turret_aim := 0.0
var turret_flash := 0.0

var actives: Array[Dictionary] = []  ## {id, level, cd} 최대 두 개 (Q, E)
var flare_t := 0.0
var demo_cd := 0.0
var dark_t := 0.0  ## 불이 꺼진 시간
var shots: Array[Dictionary] = []  ## 적이 쏜 총알
var beams: Array[Dictionary] = []
var curses: Array[String] = []
var event := ""  ## 오늘 밤의 특수 규칙
var next_event := ""
var streak := 0  ## 안 맞고 이어 잡은 수
var level := 0
var cars: Array[Dictionary] = []  ## 거구가 던진 차. to는 떨어질 바닥 위치
var hover: Zombie = null  ## 조준점이 올라간 좀비
var hover_part := ""

var input := {"move": 0.0, "move_y": 0.0, "run": false, "jump": false, "dash": false, "fire": false,
	"reload": false, "q": false, "e": false, "aim": Vector2.ZERO}
var bot: Callable
var wait_release := true
var freeze := 0.0
var trauma := 0.0
var cam_kick := Vector2.ZERO
var cam_x := 320.0

var fx: Fx
var backdrop := Backdrop.new()
var camera: Camera2D
var hud: Hud
var shop: Shop


func _ready() -> void:
	add_child(backdrop)
	fx = Fx.new()
	fx.setup(self)
	var actors := Actors.new()
	actors.g = self
	add_child(fx.ground)
	add_child(actors)
	add_child(fx)
	add_child(fx.glow)
	add_child(backdrop.rain)
	camera = Camera2D.new()
	camera.position = Vector2(cam_x, 180)
	add_child(camera)
	camera.make_current()
	hud = Hud.new()
	hud.g = self
	add_child(hud)
	shop = Shop.new()
	shop.g = self
	add_child(shop)
	player.hp = max_hp()
	player.ammo["pistol"] = mag_size("pistol")
	level = Save.level
	if Save.run.is_empty():
		start_night()
	else:
		_load_run(Save.run)


func _process(delta: float) -> void:
	if not bot.is_valid():
		_read_input()
	tick(minf(delta, 1.0 / 30.0))


func _read_input() -> void:
	var mouse := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
	if wait_release and not mouse:
		wait_release = false
	input.move = float(_key(KEY_D) or _key(KEY_RIGHT)) - float(_key(KEY_A) or _key(KEY_LEFT))
	input.move_y = float(_key(KEY_S) or _key(KEY_DOWN)) - float(_key(KEY_W) or _key(KEY_UP))
	input.run = _key(KEY_SHIFT)
	input.fire = mouse and not wait_release
	input.aim = get_global_mouse_position()


func _key(k: Key) -> bool:
	return Input.is_physical_key_pressed(k)


func _unhandled_input(e: InputEvent) -> void:
	if phase != "fight" and phase != "clear":
		return
	if e is InputEventKey and e.pressed and not e.echo:
		match e.physical_keycode:
			KEY_SPACE: input.jump = true
			KEY_CTRL: input.dash = true
			KEY_R: input.reload = true
			KEY_Q: input.q = true
			KEY_E: input.e = true
			KEY_1, KEY_2: player.equip(slots[e.physical_keycode - KEY_1], self)
			KEY_3: player.draw_melee(self)
	elif e is InputEventMouseButton and e.pressed:
		match e.button_index:
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN: swap_weapon()


func swap_weapon() -> void:
	player.equip(slots[1 - slots.find(player.weapon)], self)


## 산 총을 i번 칸에 끼운다. 이미 다른 칸에 있으면 두 칸을 맞바꾼다.
func set_slot(i: int, id: String) -> bool:
	if not weapons.has(id) or slots[i] == id:
		return false
	if slots[1 - i] == id:
		slots[1 - i] = slots[i]
	slots[i] = id
	if ally_gun == id:  # 생존자에게서 돌려받는다
		ally_gun = ""
	if not slots.has(player.weapon):
		player.weapon = id
	return true


# --- 진행 -------------------------------------------------------------

func tick(dt: float) -> void:
	var real := dt
	if freeze > 0.0:
		freeze -= dt
		dt *= 0.05
	if phase == "dying":
		dt *= 0.3
	if phase == "fight" or phase == "clear" or phase == "dying":
		_world(dt)
	_camera(real)
	for k in ["jump", "dash", "reload", "q", "e"]:
		input[k] = false
	if phase == "clear" or phase == "dying":
		phase_t -= real
		if phase_t <= 0.0:
			if phase == "dying":
				_end(false)
			elif night >= Data.LAST_NIGHT:
				_end(true)
			else:
				_open_shop()


func start_night() -> void:
	day_start = _state("night")
	night += 1
	phase = "fight"
	event = next_event
	next_event = ""
	to_spawn = int(Data.night_count(night) * (1.0 + Data.LEVEL_COUNT * level) * (2.0 if event == "blood" else 1.0))
	spawn_t = 0.8
	wait_release = true
	for a in actives:
		a.cd = 0.0
	flare_t = 0.0
	marked = null
	pet = Pet.make(pet_id, player) if pet_id != "" else null
	bar_max = Data.BAR_HP * Data.hp_mult(night)
	bar_hp = bar_max if gear.has("barricade") else 0.0
	mines.clear()
	if gear.has("mine"):
		for mx: float in Data.MINE_X:
			mines.append({"x": mx, "d": randf_range(0.2, 0.8) * Data.DEPTH})
	for id in weapons:
		player.ammo[id] = mag_size(id)
	player.reload_t = 0.0
	player.heat = 0.0
	player.overheated = false
	boss = null
	Sfx.play("night", 1.0, 0.0)
	if Data.RADIO.has(night):
		hud.radio(Data.RADIO[night])
	backdrop.set_stage(Data.stage(night))
	if event != "":
		hud.banner("%d일째 밤: %s" % [night, Data.EVENTS[event].name], Data.EVENTS[event].desc)
	else:
		hud.banner("%d일째 밤" % night, "%s 등장" % Data.BOSS_NAMES[night] if Data.is_boss_night(night) else Data.STAGES[Data.stage(night)])
	if Data.is_boss_night(night):
		boss = add_zombie("final" if night == Data.LAST_NIGHT else "boss", Data.WORLD_W + 40.0)
		boss.cooldown = 3.0


func _world(dt: float) -> void:
	if phase != "dying":
		time_played += dt
		_find_hover()
		player.tick(dt, self)
		_actives(dt)
	_spawn(dt)
	for z: Zombie in zombies.duplicate():
		if not z.dead:
			z.tick(dt, self)
	_separate(dt)
	_bullets(dt)
	_turret(dt)
	if pet != null:
		pet.tick(dt, self)
	if marked != null and marked.dead:
		marked = null
	_traps(dt)
	_projectiles(dt)
	_pickups(dt)
	zombies = zombies.filter(func(z): return not z.dead)
	fx.tick(dt)
	if phase == "fight" and to_spawn <= 0 and zombies.is_empty():
		_clear_night()


func _spawn(dt: float) -> void:
	if phase != "fight" or to_spawn <= 0:
		return
	spawn_t -= dt
	if spawn_t > 0.0 or zombies.size() >= Data.MAX_ALIVE:
		return
	spawn_t = Data.spawn_gap(night) * randf_range(0.5, 1.5) * (0.55 if event == "blood" else 1.0)
	to_spawn -= 1
	add_zombie(pick_zombie(night), Data.WORLD_W + 25.0)


static func pick_zombie(n: int) -> String:
	var total := 0.0
	for id in Data.ZOMBIES:
		if n >= Data.ZOMBIES[id].from:
			total += Data.ZOMBIES[id].weight
	var r := randf() * total
	for id in Data.ZOMBIES:
		if n >= Data.ZOMBIES[id].from:
			r -= Data.ZOMBIES[id].weight
			if r <= 0.0:
				return id
	return "walker"


func add_zombie(id: String, px: float) -> Zombie:
	var z := Zombie.make(id, px, night)
	z.max_hp *= 1.0 + Data.LEVEL_HP * level
	z.hp = z.max_hp
	z.dmg *= 1.0 + Data.LEVEL_DMG * level
	zombies.append(z)
	return z


func _separate(dt: float) -> void:
	# 한 점에 겹쳐 서지 않게 바닥에서 서로 밀어낸다
	zombies.sort_custom(func(a, b): return a.x < b.x)
	for i in zombies.size():
		var a := zombies[i]
		for j in range(i + 1, zombies.size()):
			var b := zombies[j]
			if b.x - a.x > 17.0:
				break
			if a.is_boss() or b.is_boss() or absf(b.d - a.d) > 8.0:
				continue
			var s := 14.0 * dt
			var side := s if b.d >= a.d else -s
			a.d = clampf(a.d - side, 0.0, Data.DEPTH)
			b.d = clampf(b.d + side, 0.0, Data.DEPTH)
			a.x -= s * 0.6
			b.x += s * 0.6


## 조준점 아래에 있는 좀비 가운데 가장 앞쪽
func _find_hover() -> void:
	hover = null
	hover_part = ""
	for z in zombies:
		if hover != null and z.d <= hover.d:
			continue
		var part := z.part_under(input.aim)
		if part != "":
			hover = z
			hover_part = part


func _actives(dt: float) -> void:
	flare_t = maxf(0.0, flare_t - dt)
	demo_cd = maxf(0.0, demo_cd - dt)
	for i in actives.size():
		var a := actives[i]
		a.cd = maxf(0.0, a.cd - dt)
		if input["q" if i == 0 else "e"] and a.cd <= 0.0:
			a.cd = active_cd(a)
			_use(a.id, a.level)


func active_cd(a: Dictionary) -> float:
	return float(Data.ACTIVES[a.id].cd) * pow(0.8, int(a.level) - 1)


func _use(id: String, level: int) -> void:
	match id:
		"grenade":
			var n := (2 + level) * (2 if synergy("carpet") else 1)
			for i in n:
				var k := (i + 0.5) / n
				throw_grenade(player.x + player.face * lerpf(90.0, 270.0, k), randf_range(0.15, 0.85) * Data.DEPTH)
		"flare":
			flare_t = Data.FLARE_TIME + level - 1
			fx.light(Vector2(player.x + 80.0, 130.0), 520.0, Color(1.0, 0.35, 0.25, 0.8), flare_t)
			Sfx.play("rpg", 0.5)
		"quick":
			for s in slots:
				if s != "":
					player.ammo[s] = mag_size(s)
			player.reload_t = 0.0
			player.heat = 0.0
			player.overheated = false
			Sfx.play("ready")


func throw_grenade(to_x: float, to_d: float) -> void:
	var from := Vector2(player.x, player.y - 45.0)
	var to := Vector2(clampf(to_x, Data.WALL_X + 8.0, Data.WORLD_W - 45.0), Data.GROUND)
	var time := clampf(absf(to.x - from.x) / 260.0, 0.35, 0.85)
	var v := (to - from) / time
	v.y -= 0.5 * SPIT_GRAVITY * time
	nades.append({"p": from, "v": v, "d": player.d, "vd": (to_d - player.d) / time, "t": time + 0.12, "rot": 0.0})
	Sfx.play("dash", 0.6)


func _clear_night() -> void:
	phase = "clear"
	phase_t = 2.2
	dollars += night_cash()
	spits.clear()
	cars.clear()
	shots.clear()
	dark_t = 0.0
	waves.clear()
	for p in pickups:
		p.pull = p.pull or p.age < Data.CASH_LIFE
	Save.best_night = maxi(Save.best_night, night)
	Save.save_game()
	Sfx.play("win", 0.8, 0.0)
	hud.banner("%d일째 생존" % night, "구조까지 %d일" % (Data.LAST_NIGHT - night) if night < Data.LAST_NIGHT else "구조대는 없었다", "+%d$" % night_cash())


func _open_shop() -> void:
	for p in pickups:
		dollars += p.cash
	pickups.clear()
	phase = "shop"
	rerolls = 0
	# 소모품은 하룻밤 쓰고 없어진다. 안 쓴 구급상자만 남는다
	gear = gear.filter(func(id): return id == "medkit" or not Data.GEAR[id].has("daily"))
	bought.clear()
	roll_offers()
	if night + 1 >= Data.EVENT_FROM and not Data.is_boss_night(night + 1) and event == "" and randf() < Data.EVENT_CHANCE:
		next_event = Data.EVENTS.keys().pick_random()
	save_run()
	shop.open()


## 상점에 들어올 때와 살 때마다 저장한다.
func save_run() -> void:
	Save.run = _state("shop")
	Save.save_game()


## 밤 도중에 나갈 때. 이어하면 그날의 처음부터 다시 한다
func save_day() -> void:
	Save.run = day_start.duplicate(true)
	Save.save_game()


func can_save() -> bool:
	return phase == "shop" or phase == "fight"


func _state(at: String) -> Dictionary:
	return {"version": Save.RUN_VERSION, "phase": at, "level": level, "curses": curses.duplicate(), "next_event": next_event, "streak": streak,
		"night": night, "dollars": dollars, "bosses": bosses, "kills": kills,
		"time": time_played, "weapons": weapons.duplicate(), "slots": slots.duplicate(), "gear": gear.duplicate(), "bought": bought.duplicate(), "melees": melees.duplicate(), "melee": melee_id, "pets": pets.duplicate(), "pet": pet_id, "ally_gun": ally_gun, "ally_melee": ally_melee, "perks": perks.duplicate(),
		"tiers": tiers.duplicate(), "ranks": ranks.duplicate(), "offers": offers.duplicate(true), "rerolls": rerolls, "revived": revived, "actives": actives.duplicate(true), "hp": player.hp, "weapon": player.weapon}


func _load_run(r: Dictionary) -> void:
	night = int(r.night)
	level = int(r.level)
	curses.assign(r.curses)
	next_event = r.next_event
	streak = int(r.streak)
	dollars = int(r.dollars)
	bosses = int(r.bosses)
	kills = int(r.kills)
	time_played = float(r.time)
	weapons.assign(r.weapons)
	slots.assign(r.slots)
	gear.assign(r.gear)
	melees.assign(r.get("melees", []))
	melee_id = r.get("melee", "")
	pets.assign(r.get("pets", []))
	pet_id = r.get("pet", "")
	ally_gun = r.get("ally_gun", "")
	ally_melee = r.get("ally_melee", "")
	if gear.has("axe"):  # 도끼가 장비였던 옛 저장
		gear.erase("axe")
		melees.append("axe")
		melee_id = "axe"
	bought.assign(r.get("bought", []))
	offers.assign(r.offers)
	for id in r.perks:
		perks[id] = float(r.perks[id])
	for id in r.tiers:
		tiers[id] = int(r.tiers[id])
	for id in r.get("ranks", {}):
		ranks[id] = int(r.ranks[id])
	rerolls = int(r.rerolls)
	revived = bool(r.revived)
	actives.assign(r.actives)
	for i in offers.size():  # 이제 진열에 안 나오는 물건이 옛 저장에 있으면 다시 뽑는다
		var o := offers[i]
		if o.get("kind", "") == "gear" and Data.GEAR[o.id].has("daily") or o.get("kind", "") == "perk" and Data.PERKS[o.id].has("off"):
			offers[i] = _roll_offer(offers.map(func(q): return q.get("id", "")))
	for id in weapons:
		player.ammo[id] = mag_size(id)
	player.weapon = r.weapon
	player.hp = minf(float(r.hp), max_hp())
	if r.get("phase", "shop") == "night":
		Save.run = {}
		Save.save_game()
		start_night()
		return
	phase = "shop"
	shop.open()


func leave_shop() -> void:
	shop.close()
	# 밤이 시작되면 저장을 지운다. 죽기 직전에 껐다 켜서 되돌리는 걸 막는다
	Save.run = {}
	Save.save_game()
	start_night()


func _end(won: bool) -> void:
	Save.runs += 1
	if won:
		Save.wins += 1
		Save.cleared = maxi(Save.cleared, level + 1)
		if level == Save.top_level and level < Data.MAX_LEVEL - 1:
			Save.top_level = level + 1
			Save.level = Save.top_level
	Save.run = {}
	var days := night if won or phase in ["clear", "shop"] else night - 1
	var rows := Data.settle(days, kills, bosses, won, level)
	Save.add_gold(Data.settle_total(rows))
	phase = "over"
	run_ended.emit({"won": won, "days": days, "rows": rows, "gold": Data.settle_total(rows), "time": time_played})


## 싸우던 중에 그만두면 죽은 것과 똑같이 정산한다
func give_up() -> void:
	shop.close()
	_end(false)


## 창을 닫을 때. 싸우던 날은 처음부터 이어지고, 이미 끝난 판은 정산한다
func quit_save() -> void:
	if phase == "dying":
		_end(false)
	elif phase == "clear" and night >= Data.LAST_NIGHT:
		_end(true)
	elif phase == "fight" or phase == "clear":
		save_day()


# --- 능력치 -----------------------------------------------------------

func perk(id: String) -> float:
	return perks.get(id, 0.0)


## 능력치 강화의 총합 (예: 공격력 0.35 = +35%)
func bonus(id: String) -> float:
	return perk(id) * float(Data.PERKS[id].unit)


func synergy(id: String) -> bool:
	return Data.SYNERGIES[id].need.all(has_part)


func has_part(id: String) -> bool:
	return perk(id) > 0.0 or actives.any(func(a): return a.id == id)


func max_hp() -> float:
	return (Data.PLAYER.hp + Save.stat("hp") + bonus("hp")) * (0.5 if curses.has("blood") else 1.0)


func move_speed() -> float:
	return Data.PLAYER.speed * (1.0 + Save.stat("speed")) * (1.0 + bonus("speed")) * (0.8 if curses.has("bone") else 1.0)


func crit_chance() -> float:
	return Save.stat("crit") + bonus("crit") + (0.25 if curses.has("bone") else 0.0)


func income_mult() -> float:
	return (Data.CROW_CASH if pet_id == "crow" else 1.0) * (1.0 + Save.stat("income")) * (1.0 + bonus("greed")) * (1.6 if curses.has("eye") else 1.0)


func night_cash() -> int:
	return int(round(Data.night_cash(night) * income_mult()))


## 0이면 보너스 없음, 0.6이면 달러 +60%
func streak_bonus() -> float:
	return minf(Data.STREAK_MAX, (streak / Data.STREAK_STEP) * Data.STREAK_GAIN)


func damage_mult() -> float:
	var v := (1.0 + Save.stat("atk")) * (1.0 + bonus("dmg"))
	if curses.has("blood"):
		v *= 1.5
	if player.hp < max_hp() * 0.5:
		v *= 1.0 + 0.6 * perk("rage")
	if player.x < Data.WALL_X + 70.0:
		v *= 1.0 + 0.4 * perk("wall")
	return v


func weapon_mult(id: String) -> float:
	return 1.0 + 0.2 * (int(tiers[id]) - int(Data.WEAPONS[id].tier))


func rate_mult() -> float:
	return 1.0 + bonus("rate")


func reload_mult() -> float:
	return 1.0 / (1.0 + Save.stat("reload")) / (1.0 + bonus("reload"))


func mag_size(id: String) -> int:
	return roundi(Data.WEAPONS[id].mag * (1.0 + bonus("mag")))


# --- 상점 규칙 ---------------------------------------------------------

func owns(kind: String, id: String) -> bool:
	return ({"weapon": weapons, "melee": melees, "pet": pets}.get(kind, gear) as Array).has(id)


func item(kind: String, id: String) -> Dictionary:
	return ({"weapon": Data.WEAPONS, "melee": Data.MELEE, "pet": Data.PETS}.get(kind, Data.GEAR) as Dictionary)[id]


func weapon_price(id: String, tier: int) -> int:
	var w: Dictionary = Data.WEAPONS[id]
	return int(maxi(120, w.price) * (1.0 + 0.35 * (tier - int(w.tier))) / 10.0) * 10


## 골드는 진열을 무시하고 원하는 물건을 바로 산다. 산 물건은 이 판에서만 쓴다.
func buy_with_gold(kind: String, id: String) -> bool:
	if owns(kind, id) or not item(kind, id).has("gold") or not Save.spend_gold(item(kind, id).gold):
		return false
	_gain(kind, id, item(kind, id).tier)
	return true


## 소모품은 아침마다 종류별로 한 번. 남은 게 있으면 더 못 산다
func can_buy_daily(id: String) -> bool:
	return not bought.has(id) and not gear.has(id) and not (id == "medkit" and curses.has("flesh"))


func buy_daily(id: String) -> bool:
	var price := Data.daily_price(id, night)
	if not can_buy_daily(id) or dollars < price:
		return false
	dollars -= price
	gear.append(id)
	bought.append(id)
	return true


func _gain(kind: String, id: String, tier: int) -> void:
	if kind == "perk" or kind == "active":
		ranks[id] = maxi(tier, int(ranks.get(id, 0)))
	match kind:
		"weapon":
			var fresh := not weapons.has(id)
			tiers[id] = tier
			if fresh:
				weapons.append(id)
				var i := slots.find("")
				set_slot(i if i >= 0 else slots.find(player.weapon), id)
				player.weapon = id
			player.ammo[id] = mag_size(id)
		"gear":
			gear.append(id)
		"melee":
			melees.append(id)
			melee_id = id
		"pet":
			pets.append(id)
			call_pet(id)
		"perk":
			var add := 1.0 if Data.PERKS[id].has("tier") else float(Data.TIER_POWER[tier])
			perks[id] = minf(perk(id) + add, Data.PERKS[id].get("max", 999.0))
			if id == "hp":
				player.hp += add * float(Data.PERKS.hp.unit)
		"curse":
			curses.append(id)
			player.hp = minf(player.hp, max_hp())
		"active":
			for a in actives:
				if a.id == id:
					a.level = int(a.level) + 1
					return
			actives.append({"id": id, "level": 1, "cd": 0.0})


## 펫은 한 번에 하나만 나간다. 생존자를 부르면 놀고 있는 무기를 알아서 든다
func call_pet(id: String) -> void:
	pet_id = id
	ally_gun = ""
	ally_melee = ""
	if id != "survivor":
		return
	var best := ""
	for w in Data.WEAPON_ORDER:
		if weapons.has(w) and not slots.has(w):
			best = w
	ally_gun = best
	for m in Data.MELEE_ORDER:
		if melees.has(m) and m != melee_id:
			ally_melee = m


## 생존자에게 무기를 준다. 이미 든 걸 다시 고르면 돌려받는다. 내가 쓰는 무기는 못 준다
func give_ally(kind: String, id: String) -> bool:
	if pet_id != "survivor" or not owns(kind, id):
		return false
	if kind == "weapon":
		if slots.has(id):
			return false
		ally_gun = "" if ally_gun == id else id
	else:
		if melee_id == id:
			return false
		ally_melee = "" if ally_melee == id else id
	return true


## 목록에 쓰는 등급. 옛 저장엔 산 등급이 없어서, 스킬은 원래 등급으로 능력치는 일반으로 본다
func rank(id: String) -> int:
	var it: Dictionary = Data.PERKS[id] if Data.PERKS.has(id) else Data.ACTIVES[id]
	return int(ranks.get(id, it.get("tier", 0)))


func active_level(id: String) -> int:
	for a in actives:
		if a.id == id:
			return int(a.level)
	return 0


## 새로 완성된 조합을 도감에 올리고 그 이름을 돌려준다
func discover() -> Array:
	var found := Data.SYNERGIES.keys().filter(func(s): return synergy(s) and not Save.codex.has(s))
	if found.size():
		Save.codex.append_array(found)
		Save.save_game()
	return found


func roll_offers() -> void:
	offers.clear()
	var used := []
	for i in Data.OFFERS:
		var o := _roll_offer(used)
		used.append(o.get("id", ""))
		offers.append(o)
	var left := Data.CURSES.keys().filter(func(id): return not curses.has(id))
	if night >= Data.CURSE_FROM and left.size() and randf() < Data.CURSE_CHANCE:
		offers[-1] = {"kind": "curse", "id": left.pick_random(), "tier": 0, "price": 0}


func _roll_offer(used: Array) -> Dictionary:
	var tier := Data.roll_tier(night)
	var r := randf()
	var open := func(id): return not used.has(id)
	if r < 0.28:
		var list := Data.WEAPON_ORDER.filter(func(id):
			return open.call(id) and Data.WEAPONS[id].tier <= tier and int(tiers.get(id, -1)) < tier)
		if list.size():
			var id: String = list.pick_random()
			return {"kind": "weapon", "id": id, "tier": tier, "price": weapon_price(id, tier)}
	elif r < 0.42:
		var list := Data.ACTIVES.keys().filter(func(id):
			var lv := active_level(id)
			return open.call(id) and Data.ACTIVES[id].tier <= tier and lv < Data.ACTIVES[id].max and (lv > 0 or actives.size() < 2))
		if list.size():
			return {"kind": "active", "id": list.pick_random(), "tier": tier, "price": Data.TIER_PRICE[tier]}
	elif r < 0.51:
		var list := Data.MELEE_ORDER.filter(func(id):
			return open.call(id) and Data.MELEE[id].tier == tier and not melees.has(id))
		if list.size():
			var id: String = list.pick_random()
			return {"kind": "melee", "id": id, "tier": tier, "price": Data.MELEE[id].price}
	elif r < 0.57:
		var list := Data.PET_ORDER.filter(func(id):
			return open.call(id) and Data.PETS[id].tier == tier and not pets.has(id))
		if list.size():
			var id: String = list.pick_random()
			return {"kind": "pet", "id": id, "tier": tier, "price": Data.PETS[id].price}
	elif r < 0.66:
		var list := Data.GEAR_ORDER.filter(func(id):
			return open.call(id) and Data.GEAR[id].tier == tier and not Data.GEAR[id].has("daily") and not gear.has(id))
		if list.size():
			var id: String = list.pick_random()
			return {"kind": "gear", "id": id, "tier": tier, "price": Data.GEAR[id].price}
	var room := Data.PERKS.keys().filter(func(id): return open.call(id) and not Data.PERKS[id].has("off") and perk(id) < Data.PERKS[id].get("max", 999.0))
	var skills := room.filter(func(id): return Data.PERKS[id].get("tier", -1) == tier)
	var plain := room.filter(func(id): return not Data.PERKS[id].has("tier"))
	if skills.is_empty() and plain.is_empty():
		return {}
	var id: String = skills.pick_random() if skills.size() and (plain.is_empty() or randf() < 0.55) else plain.pick_random()
	return {"kind": "perk", "id": id, "tier": tier, "price": Data.TIER_PRICE[tier]}


func reroll_price() -> int:
	return Data.REROLL_PRICE * (rerolls + 1)


func reroll() -> bool:
	if dollars < reroll_price():
		return false
	dollars -= reroll_price()
	rerolls += 1
	roll_offers()
	return true


func buy_offer(i: int) -> bool:
	var o := offers[i]
	if o.is_empty() or dollars < int(o.price):
		return false
	# 진열된 뒤 골드로 같은 장비를 샀을 수 있다
	if o.kind == "active" and active_level(o.id) == 0 and actives.size() >= 2:
		return false  # 한 번에 두 장을 사서 칸이 찬 경우
	if o.kind in ["gear", "melee", "pet"] and owns(o.kind, o.id):
		return false
	if o.kind == "weapon" and int(tiers.get(o.id, -1)) >= int(o.tier):
		return false
	dollars -= int(o.price)
	_gain(o.kind, o.id, int(o.tier))
	offers[i] = {}
	return true


func buy_heal() -> bool:
	if curses.has("flesh") or dollars < Data.heal_price(night) or player.hp >= max_hp():
		return false
	dollars -= Data.heal_price(night)
	player.hp = minf(max_hp(), player.hp + max_hp() * Data.HEAL_SHARE)
	return true


# --- 전투 -------------------------------------------------------------

## 들고 있는 근접 무기. 아직 안 샀으면 비어 있다
func melee() -> Dictionary:
	return Data.MELEE.get(melee_id, {})


func melee_hit() -> void:
	var m := melee()
	var saw: bool = m.style == "saw"
	if melee_sweep(m, player, 1.0):
		shake(1.0 if saw else 4.0)
		if not saw:
			freeze = maxf(freeze, 0.04)


## 창을 쥔 자리
static func grip(who: RefCounted) -> Vector2:
	return who.pivot() + Vector2(Data.GRIP.x * who.face, Data.GRIP.y)


## 쥔 자리에서 at을 겨누는 각도. 보고 있는 쪽의 위아래 90도 안에서만 돈다
static func stab_angle(who: RefCounted, at: Vector2) -> float:
	var v := at - grip(who)
	v.x = maxf(0.0, v.x * who.face)
	var a := v.angle() if v.length() > 0.5 else 0.0
	return a if who.face > 0 else PI - a


## 창이 찌른 줄에 걸린 적. 총알처럼 화면에 보이는 대로 맞는다
func _stabbed(m: Dictionary, who: RefCounted) -> Array:
	var dir := Vector2.from_angle(who.stab())
	var from := grip(who) - dir * 8.0
	var to := from + dir * float(m.reach)
	var out := []
	for z in zombies:
		if not z.dead:
			var h := z.hit(from, to, 2.0)
			if not h.is_empty():
				out.append([z, h[0], h[1], from.lerp(to, h[0])])
	out.sort_custom(func(a, b): return a[1] < b[1])
	return out


## who(주인공이나 생존자)가 앞에 있는 적을 친다. 맞은 적이 있으면 true
func melee_sweep(m: Dictionary, who: RefCounted, power: float) -> bool:
	var saw: bool = m.style == "saw"
	Sfx.play("saw" if saw else "swing", 1.0 if who == player else 0.5)
	var near: Array[Zombie] = []
	var stabs := {}  # 창에 맞은 적 -> [부위, 맞은 자리]
	if m.style == "spear":
		for h in _stabbed(m, who):
			near.append(h[0])
			stabs[h[0]] = [h[2], h[3]]
	for z in zombies:
		if m.style == "spear":
			break
		var d: float = (z.x - who.x) * who.face
		if not z.dead and d >= (-m.reach if m.has("around") else -10.0) and d <= m.reach + z.w / 2.0 and absf(z.y - who.y) <= 80.0 and absf(z.d - who.d) <= Data.LANE + m.wide:
			near.append(z)
	if stabs.is_empty():
		near.sort_custom(func(a, b): return absf(a.x - who.x) < absf(b.x - who.x))
	for z: Zombie in near.slice(0, m.hits):
		var dmg: float = m.dmg * damage_mult() * power
		if z.down > 0.0:
			dmg *= (1.0 + 2.0 * perk("stomp")) * float(m.get("down", 1.0))
		hurt_legs(z, dmg, who.face)
		if z.type == "armor" and z.down <= 0.0 and not m.has("armor"):
			dmg *= 0.3
		var head: bool = stabs.has(z) and stabs[z][0] == "head" and z.type != "armor"
		if head:
			dmg *= Data.HEAD_MULT
		damage_zombie(z, dmg, who.face * m.knock, stabs[z][1] if stabs.has(z) else z.center(), {"dir": Vector2(who.face, -0.4).normalized(), "soft": saw, "head": head})
		if m.has("around") and not z.dead and not z.is_boss() and z.type != "bird" and z.down <= 0.0:
			z.topple(who.face)
		# 맞은 놈은 하던 공격이 끊긴다
		if not z.is_boss() and z.type != "bomber" and z.state == "windup":
			z.set_state("walk", 0.0)
			z.cooldown = maxf(z.cooldown, 0.4)
	return near.size() > 0


func add_bullet(from: Vector2, angle: float, w: Dictionary, dmg: float, opt := {}) -> void:
	bullets.append({"p": from, "o": from, "from": from, "stop": opt.get("stop", 99999.0), "v": Vector2.from_angle(angle) * float(w.speed),
		"dmg": dmg, "blast": float(w.get("blast", 0.0)), "knock": float(w.knock), "life": float(w.life),
		"pierce": int(w.pierce) + (0 if opt.has("bounced") else int(perk("pierce"))),
		"hit": opt.get("skip", []), "bounced": opt.has("bounced"), "turret": opt.has("turret"), "last": opt.has("last"),
		"arrow": w.has("arrow"), "flame": w.has("flame")})
	if w.has("fall"):
		bullets[-1].fall = w.fall
	if w.has("arc"):
		bullets[-1].arc = w.arc


## from에서 쏜 줄이 바닥이나 화면 끝에 닿는 곳
func ray_end(from: Vector2, angle: float) -> Vector2:
	var to := from + Vector2.from_angle(angle) * 640.0
	var floor_end := Data.GROUND + Data.DEPTH + 6.0
	if to.y > floor_end:
		to = from.lerp(to, clampf((floor_end - from.y) / (to.y - from.y), 0.0, 1.0))
	return to


## 레이저는 한 줄에 있는 놈을 전부 지진다
func fire_laser(from: Vector2, angle: float, w: Dictionary, dmg: float, ally := false) -> void:
	var dir := Vector2.from_angle(angle)
	var to := ray_end(from, angle)
	var b := {"dmg": dmg, "v": dir * float(w.speed), "knock": float(w.knock), "blast": 0.0, "bounced": false,
		"turret": ally, "last": false, "arrow": false, "flame": false, "beam": true}
	for z: Zombie in zombies.duplicate():
		if not z.dead:
			var h := z.hit(from, to, 3.0)
			if not h.is_empty():
				_bullet_hit(b, z, from.lerp(to, h[0]), h[1])
	from += dir * float(w.len)
	beams.append({"a": from, "b": to, "life": 0.08})
	fx.light(from, 40.0, Color(0.3, 0.9, 1.0, 0.7), 0.08)
	fx.light(to, 30.0, Color(0.3, 0.9, 1.0, 0.7), 0.08)


## 선분 a-b가 네모에 처음 닿는 지점(0~1). 안 닿으면 -1.
static func segment_hit(a: Vector2, b: Vector2, r: Rect2) -> float:
	var t0 := 0.0
	var t1 := 1.0
	var d := b - a
	for i in 2:
		if absf(d[i]) < 0.0001:
			if a[i] < r.position[i] or a[i] > r.end[i]:
				return -1.0
		else:
			var u := (r.position[i] - a[i]) / d[i]
			var v := (r.end[i] - a[i]) / d[i]
			t0 = maxf(t0, minf(u, v))
			t1 = minf(t1, maxf(u, v))
	return t0 if t0 <= t1 else -1.0


## 선분이 네모 안을 지나는 길이
static func chord(a: Vector2, b: Vector2, r: Rect2) -> float:
	var k := segment_hit(a, b, r)
	return 0.0 if k < 0.0 else a.distance_to(b) * maxf(0.0, 1.0 - k - segment_hit(b, a, r))


func _bullets(dt: float) -> void:
	var keep: Array[Dictionary] = []
	var floor_end := Data.GROUND + Data.DEPTH + 6.0
	for b: Dictionary in bullets.duplicate():
		var a: Vector2 = b.p
		var e: Vector2 = a + b.v * dt
		var alive := true
		if e.y >= floor_end:
			var k := (floor_end - a.y) / maxf(0.001, e.y - a.y)
			e = a.lerp(e, clampf(k, 0.0, 1.0))
			alive = false
		var blast_d := clampf(e.y - Data.GROUND, 0.0, Data.DEPTH)
		if b.from.distance_to(e) >= b.stop:
			e = b.from + b.v.normalized() * b.stop
			blast_d = clampf(e.y - Data.GROUND, 0.0, Data.DEPTH)
			alive = false
		var hits := []
		for z in zombies:
			if z.dead or b.hit.has(z):
				continue
			var hit := z.hit(a, e, 1.5)
			if not hit.is_empty():
				hits.append([hit[0], z, hit[1]])
		hits.sort_custom(func(m, n): return m[0] < n[0])
		var stopped := false
		for h in hits:
			var z: Zombie = h[1]
			if z.dead:
				continue
			if b.blast > 0.0:
				e = a.lerp(e, h[0])
				blast_d = z.d
				alive = false
				break
			_bullet_hit(b, z, a.lerp(e, h[0]), h[2])
			if b.pierce <= 0:
				e = a.lerp(e, h[0])
				stopped = true
				break
			b.pierce -= 1
			b.hit = b.hit + [z]
			if synergy("train"):
				b.dmg *= 1.3
		if stopped:
			continue
		if b.flame and (not alive or b.life - dt <= 0.0):
			continue
		if not alive:
			if b.blast > 0.0:
				explode(Vector2(e.x, blast_d), b.blast, b.dmg)
			else:
				fx.spark(e)
			continue
		b.o = a
		b.p = e
		b.life -= dt
		if b.life > 0.0 and e.x > Data.WALL_X - 6.0 and e.x < Data.WORLD_W + 60.0:
			keep.append(b)
	# 맞는 도중 새로 생긴 총알(도탄)도 남긴다
	for b in bullets:
		if b.get("fresh", false):
			b.erase("fresh")
			keep.append(b)
	bullets = keep


func _bullet_hit(b: Dictionary, z: Zombie, at: Vector2, part: String) -> void:
	var dmg: float = b.dmg * (Data.falloff(b, b.from.distance_to(at)) if b.has("fall") else 1.0)
	var armored: bool = z.type == "armor" and z.down <= 0.0 and not b.arrow
	var head := part == "head" and not armored
	var crit: bool = randf() < crit_chance() or (b.bounced and not b.turret and synergy("pinball"))
	if crit:
		dmg *= 2.5
	if armored and part != "legs":
		dmg *= Data.ARMOR_MULT
	elif head:
		dmg *= Data.HEAD_MULT
	elif part == "legs":
		hurt_legs(z, dmg * (1.0 + 0.5 * perk("legs")), signf(b.v.x))
		dmg *= Data.LEGS_MULT * (1.0 + 0.5 * perk("legs"))
	elif z.down > 0.0:
		dmg *= Data.DOWN_MULT
	if b.flame:
		z.burn = 3.0
		z.burn_dps = maxf(z.burn_dps, b.dmg * 3.0)
	if perk("fire") > 0 and not b.turret:
		z.burn = 2.5
		z.burn_dps = 9.0 * perk("fire") * Data.hp_mult(night)
	damage_zombie(z, dmg, signf(b.v.x) * b.knock, at, {"head": head, "crit": crit,
		"block": armored and part != "legs", "dir": b.v.normalized(), "soft": b.has("beam") or b.flame})
	if head and not b.turret:
		_refund()
	if b.has("arc"):
		_arc(b, z, at)
	if z.dead and b.last and synergy("reaper") and player.reload_t > 0.0:
		player.ammo[player.weapon] = mag_size(player.weapon)
		player.reload_t = 0.0
		Sfx.play("ready")
	if not b.bounced and not b.turret and not b.flame and not b.has("beam") and randf() < 0.25 * perk("bounce"):
		var best: Zombie = null
		for o in zombies:
			if o != z and not o.dead and absf(o.x - z.x) < 130.0:
				if best == null or absf(o.x - z.x) < absf(best.x - z.x):
					best = o
		if best:
			var w: Dictionary = Data.WEAPONS[player.weapon]
			add_bullet(at, (best.center() - at).angle(), w, float(b.dmg) * 0.7, {"bounced": true, "skip": [z]})
			bullets[-1].pierce = 0
			bullets[-1].fresh = true


## 다리에 피해가 쌓이면 넘어진다. 보스는 안 넘어진다.
func hurt_legs(z: Zombie, dmg: float, dir: float) -> void:
	if z.is_boss() or z.type == "bird" or z.down > 0.0:
		return
	z.leg_dmg += dmg
	if z.leg_dmg >= z.max_hp * Data.LEG_SHARE:
		z.topple(1 if dir >= 0.0 else -1)
		fx.dust(Vector2(z.x, z.y + z.d), 8)
		Sfx.play("stomp", 0.35)


func damage_zombie(z: Zombie, dmg: float, knock: float, at: Vector2, opt := {}) -> void:
	if z.dead or z.immune():
		return
	if z == marked:
		dmg *= Data.MARK_MULT
	z.hp -= dmg
	if z.type == "final" and z.stage < 3:
		var line := z.max_hp * (3 - z.stage) / 3.0
		if z.hp <= line:
			z.hp = line
			z.morph(self)
			return
	z.knock = clampf(z.knock + knock / float(z.info.mass), -260.0, 260.0)
	if not opt.has("quiet"):
		if not opt.has("dot"):
			z.flash = 0.02 if opt.get("soft", false) else 0.07  # 계속 지지는 무기는 덜 번쩍인다
			if opt.get("block", false):
				fx.spark(at)
				Sfx.play("clank", 0.8)
			else:
				fx.blood(at, opt.get("dir", Vector2.UP), 9 if opt.get("head", false) else 5, z.d)
				Sfx.play("head" if opt.get("head", false) else "hit", 0.8)
		fx.number(at, dmg, opt.get("crit", false), opt.get("head", false), opt.has("dot"), opt.get("block", false))
	if z.hp <= 0.0:
		kill_zombie(z, opt)


func kill_zombie(z: Zombie, opt := {}) -> void:
	if z.dead:
		return
	z.dead = true
	var c := z.center()
	var fused: bool = opt.has("fuse")
	if not fused:
		kills += 1
		streak += 1
		# 1달러가 안 되는 몫은 모아 두었다가 다음에 준다
		cash_left += float(z.info.cash) * income_mult() * (1.0 + streak_bonus()) * (2.0 if event == "blood" else 1.0)
		var cash := int(cash_left + 0.0001)
		cash_left -= cash
		if curses.has("flesh"):
			heal(2.0)
		if opt.get("head", false) and perk("exec") > 0.0:
			player.rush_t = 3.0 * perk("exec")
		_drop_cash(z, cash, 8 if z.is_boss() else 1)
		if perk("leech") > 0:
			heal(4.0 if synergy("vampire") and opt.get("crit", false) else perk("leech"))
	fx.gore(z, opt.get("dir", Vector2.UP))
	if z.is_boss() or not (fused or opt.has("chain") or z.type in ["bomber", "bird"]):
		fx.corpse(z, 1 if opt.get("dir", Vector2.RIGHT).x >= 0.0 else -1)
	Sfx.play("die", 0.7)
	match z.type:
		"boss", "final":
			boss = null
			freeze = 0.35
			shake(14.0)
			Sfx.play("explode")
			bosses += 1
			dark_t = 0.0
			Sfx.play("gold")
			hud.toast("%s 처치" % Data.BOSS_NAMES.get(night, ""))
			if z.type == "final":
				# 주인이 죽으면 남은 놈들도 쓰러진다
				to_spawn = 0
				for o: Zombie in zombies.duplicate():
					kill_zombie(o, {"fuse": true, "chain": true, "quiet_end": true})
	if opt.has("quiet_end"):
		return
	if z.type == "bomber":
		explode(Vector2(z.x, z.d), 62.0, 55.0 * Data.hp_mult(night), z.dmg if fused else z.dmg * 0.6)
	elif not opt.has("chain") or randf() < 0.5:
		var inferno := synergy("inferno") and z.burn > 0.0
		if inferno or randf() < 0.18 * perk("boom"):
			explode(Vector2(z.x, z.d), 52.0 + 8.0 * perk("boom"), 28.0 * (1.0 + 0.4 * perk("boom")) * Data.hp_mult(night), 0.0)


## at은 바닥 위치(x, 깊이). player_dmg가 0이면 플레이어는 안 다친다
func explode(at: Vector2, radius: float, dmg: float, player_dmg := 0.0) -> void:
	fx.explosion(Vector2(at.x, Data.GROUND + at.y - 10.0), radius, at.y)
	shake(radius * 0.12)
	freeze = maxf(freeze, 0.035)
	Sfx.play("explode", 0.8)
	for z: Zombie in zombies.duplicate():
		if z.dead:
			continue
		var d := maxf(0.0, floor_dist(at, z.x, z.d) - z.w / 2.0)
		if d < radius:
			var dir := 1.0 if z.x >= at.x else -1.0
			var hit := dmg * (1.0 - 0.5 * d / radius)
			if z.type == "armor" and z.down <= 0.0:
				hit *= Data.ARMOR_BLAST
			hurt_legs(z, hit, dir)
			damage_zombie(z, hit, dir * 240.0, z.center(),
				{"chain": true, "dir": Vector2(dir, -0.6).normalized()})
	if player_dmg > 0.0 and absf(at.x - Data.BAR_X) < radius:
		hurt_barricade(player_dmg)
	if player_dmg > 0.0 and pet != null and floor_dist(at, pet.x, pet.d) < radius:
		pet.hurt(player_dmg, at.x, self)
	if player_dmg > 0.0 and floor_dist(at, player.x, player.d) < radius:
		hurt_player(player_dmg, at.x)


## 바닥 위의 거리. 깊이는 화면에서 눌려 보이니 늘려서 잰다.
static func floor_dist(at: Vector2, x: float, d: float) -> float:
	return Vector2(x - at.x, (d - at.y) * 1.5).length()


func hurt_player(dmg: float, from_x: float) -> void:
	if player.iframe > 0.0 or phase != "fight":
		return
	if streak >= 15:
		hud.toast("연속 처치 %d에서 끊김" % streak)
	streak = 0
	if player.melee_out and melee().has("block") and (from_x - player.x) * player.face >= 0.0:
		dmg *= 1.0 - float(melee().block)
		Sfx.play("clank")
	if gear.has("vest"):
		dmg *= Data.VEST
	player.hp -= dmg * (1.4 if curses.has("eye") else 1.0)
	if gear.has("medkit") and player.hp > 0.0 and player.hp < max_hp() * Data.KIT_BELOW:
		gear.erase("medkit")
		heal(max_hp() * Data.KIT_HEAL)
		hud.toast("구급상자를 썼다")
		Sfx.play("buy")
	player.iframe = Data.PLAYER.hurt_iframe
	player.flash = 0.12
	player.push += (1.0 if player.x >= from_x else -1.0) * 130.0
	shake(5.0)
	freeze = maxf(freeze, 0.05)
	hud.hurt = 1.0
	Sfx.play("hurt")
	fx.blood(player.pivot(), Vector2(signf(player.x - from_x), -0.5), 8, player.d)
	if perk("demo") > 0.0 and demo_cd <= 0.0:
		demo_cd = 1.5
		for i in int(perk("demo")) * (2 if synergy("carpet") else 1):
			throw_grenade(player.x + player.face * (55.0 + i * 30.0), player.d + randf_range(-14, 14))
	if player.hp <= 0.0 and perk("revive") > 0.0 and not revived:
		revived = true
		player.hp = max_hp() * 0.5
		player.iframe = 2.0
		explode(Vector2(player.x, player.d), 120.0, 60.0 * Data.hp_mult(night))
		hud.toast("아직 끝나지 않았다")
	if player.hp <= 0.0:
		player.hp = 0.0
		phase = "dying"
		phase_t = 2.6
		shake(12.0)
		fx.gore_player(player)
		Sfx.play("lose", 1.0, 0.0)


func heal(n: float) -> void:
	player.hp = minf(max_hp(), player.hp + n)


func _traps(dt: float) -> void:
	bar_flash = maxf(0.0, bar_flash - dt)
	mag_cd = maxf(0.0, mag_cd - dt)
	for m in mines.duplicate():
		for z in zombies:
			if not z.dead and z.type != "bird" and z.y >= Data.GROUND - 4.0 and absf(z.x - m.x) < 14.0 and absf(z.d - m.d) < 16.0:
				mines.erase(m)
				explode(Vector2(m.x, m.d), 78.0, Data.MINE_DMG * Data.hp_mult(night))
				break


func hurt_barricade(dmg: float) -> void:
	if bar_hp <= 0.0:
		return
	bar_hp -= dmg
	bar_flash = 0.06
	Sfx.play("stomp", 0.3)
	fx.dust(Vector2(Data.BAR_X, Data.GROUND + randf() * Data.DEPTH), 3)
	if bar_hp <= 0.0:
		hud.toast("바리케이드가 부서졌다")
		shake(5.0)
		for i in 5:
			fx.dust(Vector2(Data.BAR_X, Data.GROUND + i * 17.0), 8)


## 전술 탄창: 헤드샷이 탄약을 돌려준다. 레이저는 열이 식는다
func _refund() -> void:
	if not gear.has("mag") or mag_cd > 0.0 or randf() >= Data.MAG_CHANCE:
		return
	mag_cd = Data.MAG_WAIT
	var id := player.weapon
	if id == "laser":
		player.heat = maxf(0.0, player.heat - 0.1)
		return
	var full := mag_size(id)
	player.ammo[id] = mini(full, int(player.ammo[id]) + maxi(1, roundi(full * Data.MAG_SHARE)))
	if int(player.ammo[id]) >= full:
		player.reload_t = 0.0
	Sfx.play("ready", 0.6)


## 전기가 가까운 적으로 옮겨 다닌다
func _arc(b: Dictionary, z: Zombie, at: Vector2) -> void:
	var done := [z]
	var next := b.duplicate()
	next.erase("arc")
	next.beam = true
	for i in int(b.arc):
		var best: Zombie = null
		for o in zombies:
			if not o.dead and not done.has(o) and o.center().distance_to(at) < 120.0:
				if best == null or o.center().distance_to(at) < best.center().distance_to(at):
					best = o
		if best == null:
			return
		done.append(best)
		next.dmg *= 0.75
		beams.append({"a": at, "b": best.center(), "life": 0.1, "arc": true})
		at = best.center()
		_bullet_hit(next, best, at, "body")


## 포탑은 주인공 머리 위, 등 쪽에 떠서 조금 늦게 따라온다
func _turret(dt: float) -> void:
	var home := Vector2(player.x - player.face * 15.0, player.y + player.d - 82.0)
	turret = home if turret.distance_to(home) > 300.0 else turret.lerp(home, 1.0 - exp(-7.0 * dt))
	turret_flash = maxf(0.0, turret_flash - dt)
	if not gear.has("turret"):
		return
	turret_cd -= dt
	var from := turret + Vector2(0, 6)
	var best: Zombie = null
	for z in zombies:
		if not z.dead and absf(z.x - from.x) < Data.TURRET.range:
			if best == null or absf(z.x - from.x) < absf(best.x - from.x):
				best = z
	if best == null:
		turret_aim = 0.0 if player.face > 0 else PI
		return
	turret_aim = (best.center() - from).angle()
	if turret_cd <= 0.0:
		turret_cd = 1.0 / Data.TURRET.rate
		turret_flash = 0.05
		add_bullet(from + Vector2.from_angle(turret_aim) * 12.0, turret_aim,
			{"speed": 700.0, "knock": 20.0, "life": 0.5, "pierce": 0},
			Data.TURRET.dmg * Data.hp_mult(night), {"turret": true, "bounced": true})
		Sfx.play("turret", 0.7)


func _projectiles(dt: float) -> void:
	for s in spits:
		s.v.y += SPIT_GRAVITY * dt
		s.p += s.v * dt
		s.d += s.vd * dt
		if absf(s.d - player.d) < 10.0 and absf(s.p.x - player.x) < 10.0 and s.p.y > player.y - 58.0 and s.p.y < player.y + 2.0:
			hurt_player(s.dmg, s.p.x - s.v.x)
			s.p.y = 9999.0
		elif s.p.y >= Data.GROUND:
			fx.splat(Vector2(s.p.x, Data.GROUND + s.d))
			s.p.y = 9999.0
	spits = spits.filter(func(s): return s.p.y < 9000.0)
	for n in nades:
		n.v.y += SPIT_GRAVITY * dt
		n.p += n.v * dt
		n.d = clampf(n.d + n.vd * dt, 0.0, Data.DEPTH)
		n.rot += dt * 12.0
		n.t -= dt
		if n.p.y >= Data.GROUND - 2.0:
			n.p.y = Data.GROUND - 2.0
			n.v = Vector2(n.v.x * 0.4, -n.v.y * 0.3)
			n.vd *= 0.4
		if n.t <= 0.0:
			explode(Vector2(n.p.x, n.d), Data.GRENADE_RADIUS, Data.GRENADE_DMG * damage_mult() * Data.hp_mult(night))
	nades = nades.filter(func(n): return n.t > 0.0)
	dark_t = maxf(0.0, dark_t - dt)
	for s in shots:
		var next: Vector2 = s.p + s.v * dt
		s.life -= dt
		if player.iframe <= 0.0 and segment_hit(s.p, next, player.rect()) >= 0.0:
			hurt_player(s.dmg, s.p.x - s.v.x)
			s.life = 0.0
		s.p = next
	shots = shots.filter(func(s): return s.life > 0.0 and s.p.x > Data.WALL_X)
	for b in beams:
		b.life -= dt
	beams = beams.filter(func(b): return b.life > 0.0)
	for c in cars:
		c.t += dt / 1.1
		if c.t >= 1.0:
			explode(c.to, 66.0, 40.0, c.dmg)
	cars = cars.filter(func(c): return c.t < 1.0)
	for w in waves:
		w.x += w.d * 190.0 * dt
		w.life -= dt
		if not w.hit and absf(player.x - w.x) < 10.0 and player.y > Data.GROUND - 12.0 and player.iframe <= 0.0:
			w.hit = true
			hurt_player(w.dmg, w.x - w.d)
	waves = waves.filter(func(w): return w.life > 0.0)


func _drop_cash(z: Zombie, total: int, pieces: int) -> void:
	for i in pieces:
		var c := total / pieces + (total % pieces if i == 0 else 0)
		pickups.append({"p": Vector2(z.x, z.y - z.h / 2.0), "d": z.d, "v": Vector2(randf_range(-60, 60), randf_range(-150, -80)),
			"cash": c, "pull": false, "age": 0.0})


func _pickups(dt: float) -> void:
	for c in pickups:
		c.age += dt
		var to := Vector3(player.x - c.p.x, player.y - 26.0 - c.p.y, player.d - c.d)
		if c.age > 0.35 and c.age < Data.CASH_LIFE and to.length() < (Data.CROW_PICKUP if pet_id == "crow" else Data.PICKUP_RANGE):
			c.pull = true  # 한 번 끌려오기 시작한 돈은 안 사라진다
		if c.age > 0.35 and c.pull:
			var step := to.normalized() * minf(to.length(), (240.0 + c.age * 60.0) * dt)
			c.p += Vector2(step.x, step.y)
			c.d += step.z
			if to.length() < 10.0:
				dollars += c.cash
				c.cash = 0
				Sfx.play("coin", 0.8)
		else:
			c.v.y += 520.0 * dt
			c.p += c.v * dt
			if c.p.y > Data.GROUND - 3.0:
				c.p.y = Data.GROUND - 3.0
				c.v = Vector2(c.v.x * 0.5, -c.v.y * 0.4 if c.v.y > 50.0 else 0.0)
			c.p.x = clampf(c.p.x, Data.WALL_X + 8.0, Data.WORLD_W - 45.0)
	pickups = pickups.filter(func(c): return c.cash > 0 and (c.pull or c.age < Data.CASH_LIFE + Data.CASH_SINK))


# --- 카메라 ------------------------------------------------------------

func shake(n: float) -> void:
	trauma = minf(14.0, maxf(trauma, n))


func _camera(dt: float) -> void:
	trauma = move_toward(trauma, 0.0, (8.0 + trauma * 5.0) * dt)
	cam_kick = cam_kick.lerp(Vector2.ZERO, minf(1.0, 14.0 * dt))
	var lead := clampf((input.aim.x - player.x) * 0.28, -90.0, 90.0)
	cam_x = lerpf(cam_x, player.x + lead, minf(1.0, 7.0 * dt))
	cam_x = clampf(cam_x, 320.0, Data.WORLD_W - 320.0)
	var jitter := Vector2(randf_range(-1, 1), randf_range(-1, 1)) * trauma * 0.6
	camera.position = (Vector2(cam_x, 180.0) + cam_kick + jitter).round()
