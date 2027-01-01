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
var early: Array[String] = []  ## 순서를 건너뛰고 골드로 바로 연 무기
var ranks := {}  ## 능력치와 스킬을 산 등급 가운데 가장 높은 것
var rerolls := 0
var revived := false
var day_start := {}  ## 이 밤을 시작할 때의 상태. 싸우다 저장하면 이걸 남긴다

var player := Player.new()
var zombies: Array[Zombie] = []
var bullets: Array[Dictionary] = []
var blade := {}  ## 던진 카람빗 {p, v, far, gone, back, t, dmg, hit}
var around_cd := 0.0  ## 다음 좀비가 방패를 돌아가기까지
var ward_t := 0.0  ## 플라즈마 방패가 방금 막았다
var ward_pool := 0.0  ## 플라즈마 방패가 막아서 모은 피해 (0~1)
var dodge_t := 0.0  ## 굴러서 공격을 흘린 순간의 번쩍임
var ward_y := 0.0  ## 방패에서 맞은 자리(위아래)
var acids: Array[Dictionary] = []  ## 하늘로 쏜 산성 침. 표시된 자리에 떨어진다
var nades: Array[Dictionary] = []
var waves: Array[Dictionary] = []
var pickups: Array[Dictionary] = []
var to_spawn := 0  ## 이번 웨이브에 아직 안 나온 수
var plan: Array[int] = []  ## 아직 안 온 웨이브들의 마릿수
var wave := 0
var wave_n := 0
var final_t := 0.0  ## 마지막 밤 연출이 흐른 시간
var rest_t := 0.0  ## 다음 웨이브까지 쉬는 시간
var pack_left := 0  ## 지금 이어서 나오는 무리의 남은 수
var spawn_t := 0.0
var boss: Zombie = null
var pets: Array[String] = []
var pet_id := ""  ## 지금 데리고 다니는 펫
var pet: Pet = null
var ally_gun := ""  ## 생존자에게 쥐여 준 무기
var ally_melee := ""
var marked: Zombie = null  ## 부엉이가 표시한 적
var mark_t := 9.0  ## 표시한 뒤 지난 시간
var cash_left := 0.0  ## 1달러가 안 되는 나머지
var bars: Array[Dictionary] = []  ## 세워 둔 바리케이드 조각 {x, d, hp, flash}
var bar_max := 1.0
var wires: Array[Dictionary] = []  ## 깔아 둔 철조망 조각 {x, d}
var kit := {}  ## 아직 안 놓은 설치물의 수
var placing := ""  ## 놓을 자리를 고르는 설치물
var place_t := 0.0  ## 싸우는 중에 설치하느라 멈춰 있는 시간
var place_at := Vector2.ZERO
var spits: Array[Dictionary] = []  ## 앞으로 뱉은 산성 침
var mines: Array[Dictionary] = []  ## 바닥에 깐 지뢰 {x, d}
var bought: Array[String] = []  ## 오늘 아침에 산 소모품
var mag_cd := 0.0
var turret := Vector2.ZERO  ## 주인공 머리 위를 떠다니는 포탑의 자리
var turret_cd := 0.0
var turret_aim := 0.0
var turret_flash := 0.0

var aiming := -1  ## 지금 겨누는 액티브의 칸. -1이면 없음
var aim_armed := false  ## 누르고 있던 단추를 한 번 놓았는가
var actives: Array[Dictionary] = []  ## {id, cd} 가진 액티브 전부. 앞의 둘이 Q, E 칸이다. 등급은 ranks에 있다
var turning := -1  ## 쉬는 시간에 꾹 눌러 갈아 끼우는 칸 (0 = Q, 1 = E)
var turn_t := 0.0
var flare_t := 0.0
var flare_power := 0.0
var stim_t := 0.0
var stim_power := 0.0
var demo_cd := 0.0
var stance_t := 0.0
var stance_power := 0.0
var pools: Array[Dictionary] = []  ## 불타는 바닥 {at, t, dps}
var decoys: Array[Dictionary] = []  ## 유인 장치 {x, d, t, r}
var sentries: Array[Dictionary] = []  ## 고정 포탑 {x, d, t, cd, aim, flash, dmg}
var swept: Array[Zombie] = []  ## 방금 근접 공격에 맞은 적
var dog_gap := 0.0  ## 다음 개가 덮치기까지
var flyers: Array[Dictionary] = []  ## 헤비 브레이커에 맞아 날아가는 시체
var bombs: Array[Dictionary] = []  ## 떨어지는 폭탄 {to, t, dmg}
var guard_hit := 0.0  ## 보호막이 막 깨진 순간 1에서 줄어든다
var hunger := 0.0  ## 허기: 마지막으로 처치한 뒤 지난 시간
var guard := 0  ## 보호막이 오늘 밤 더 막아 줄 수
var safe_t := 0.0  ## 안 맞고 지난 시간
var hunt_n := 0
var hunt_t := 0.0
var swap_t := 0.0
var rampage_t := 0.0
var focus_on: Zombie = null  ## 집중 사격: 계속 맞히고 있는 적
var focus_n := 0
var focus_at := 0.0
var next_cut := false  ## 연속 베기: 다음 근접 공격이 더 세다
var heal_room := 0.0  ## 처치 회복을 지금 더 받을 수 있는 양
var dark_t := 0.0  ## 불이 꺼진 시간
var vials: Array[Dictionary] = []  ## 반쪽이 던진 약병 {from, d0, to, t, dmg}
var mists: Array[Dictionary] = []  ## 약병이 깨져 깔린 안개 {at, t, dmg, look, wait}
var shots: Array[Dictionary] = []  ## 적이 쏜 총알
var beams: Array[Dictionary] = []
var curses: Array[String] = []
var pact := Pact.new()  ## 계약이 몸에 남긴 것
var combos: Array[String] = []  ## 켜진 조합. 완성한 순서
var curse_day := -99  ## 마지막으로 계약이 진열된 날
var event := ""  ## 오늘 밤의 특수 규칙
var next_event := ""
var streak := 0  ## 안 맞고 이어 잡은 수
var armor_grades := true  ## 방어구 등급이 피해를 줄이는가. 다른 규칙만 따로 셀 때 끈다
var cars: Array[Dictionary] = []  ## 고릴라가 던진 차. to는 떨어질 바닥 위치
var hover: Zombie = null  ## 조준점이 올라간 좀비
var hover_part := ""

var input := {"move": 0.0, "move_y": 0.0, "run": false, "jump": false, "dash": false, "fire": false,
	"reload": false, "cancel": false, "q": false, "e": false, "aim": Vector2.ZERO}
var bot: Callable
var wait_release := true
var freeze := 0.0
var trauma := 0.0
var cam_kick := Vector2.ZERO
var cam_x := 320.0

var fx: Fx
var howl: Howl
var bar_marks: Bars
var backdrop := Backdrop.new()
const EYE_Y := 172.0  ## 화면 한가운데의 높이. 아래 칸이 바닥을 가리지 않을 만큼만 내려 본다
var camera: Camera2D
var hud: Hud
var lab: Lab = null  ## 연습장이면 있다
var shop: Shop


func _ready() -> void:
	add_child(backdrop)
	fx = Fx.new()
	fx.setup(self)
	var actors := Actors.new()
	actors.g = self
	for n in [fx.marks, fx.ground, fx.marks.wave, actors, fx, fx.marks.air]:
		Art.sharpen(n)
	add_child(fx.marks)
	add_child(FloorWarn.new(self))
	add_child(AimMark.new(self))
	add_child(fx.ground)
	add_child(fx.marks.wave)
	add_child(actors)
	add_child(fx)
	bar_marks = Bars.new(self)
	add_child(bar_marks)
	add_child(fx.glow)
	add_child(fx.marks.air)
	howl = Howl.new(self)
	add_child(howl)
	add_child(backdrop.rain)
	camera = Camera2D.new()
	camera.position = Vector2(cam_x, EYE_Y)
	add_child(camera)
	camera.make_current()
	hud = Hud.new()
	hud.g = self
	add_child(hud)
	shop = Shop.new()
	shop.g = self
	add_child(shop)
	Sfx.music.follow(self)
	player.hp = max_hp()
	player.ammo["pistol"] = mag_size("pistol")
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
	if e is InputEventKey and not e.pressed and turning >= 0 and e.physical_keycode == [KEY_Q, KEY_E][turning]:
		if turn_t < Data.TURN_HOLD:  # 짧게 누르면 그냥 쓴다
			input["q" if turning == 0 else "e"] = true
		turning = -1
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_TAB:
		skip()
		return
	if phase != "fight" and phase != "clear":
		return
	if e is InputEventKey and e.pressed and not e.echo:
		match e.physical_keycode:
			KEY_SPACE: input.jump = true
			KEY_CTRL: input.dash = true
			KEY_R: input.reload = true
			KEY_Q, KEY_E:
				if resting() and actives.size() > 2 and aiming < 0:
					turning = 0 if e.physical_keycode == KEY_Q else 1
					turn_t = 0.0
				else:
					input["q" if e.physical_keycode == KEY_Q else "e"] = true
			KEY_1, KEY_2: player.equip(slots[e.physical_keycode - KEY_1], self)
			KEY_3: player.draw_melee(self)
			KEY_4, KEY_5, KEY_6: pick_place(Data.PLACE_ORDER[e.physical_keycode - KEY_4])
	elif e is InputEventMouseButton and e.pressed:
		match e.button_index:
			MOUSE_BUTTON_RIGHT: input.cancel = true
			MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN: swap_weapon()


func swap_weapon() -> void:
	player.equip(slots[1 - slots.find(player.weapon)], self)


## 액티브 둘의 자리를 맞바꾼다. 0은 Q, 1은 E, 그 뒤는 가지고만 있는 것. 대기 시간은 스킬을 따라간다
func swap_actives(a: int, b: int) -> bool:
	if a == b or mini(a, b) < 0 or maxi(a, b) >= actives.size() or aiming >= 0:
		return false
	var was := actives[a]
	actives[a] = actives[b]
	actives[b] = was
	return true


## 쉬는 시간에 Q나 E를 꾹 누르고 있으면 가진 액티브가 차례로 그 칸에 들어온다
func _turn_slot(dt: float) -> void:
	if turning < 0:
		return
	if not resting() or actives.size() <= 2:
		turning = -1
		return
	var was := turn_t
	turn_t += dt
	if floori((turn_t - Data.TURN_HOLD) / Data.TURN_STEP) > floori((was - Data.TURN_HOLD) / Data.TURN_STEP):
		var next: Dictionary = actives.pop_at(2)
		actives.append(actives[turning])
		actives[turning] = next
		Sfx.play("ready", 0.7, 0.0)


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


## Tab. 연출을 넘기거나, 쉬는 시간이면 다음 웨이브를 바로 부른다
func skip() -> void:
	if phase == "final":
		if Save.seen_final:
			_final_begins()
	elif lab != null and phase == "fight":
		lab.open()
	elif hud.chapter_t > 0.0:
		hud.chapter_t = 0.0
	elif resting():
		aiming = -1
		placing = ""
		_next_wave()


# --- 진행 -------------------------------------------------------------

func tick(dt: float) -> void:
	var real := dt
	if freeze > 0.0:
		freeze -= dt
		dt *= 0.05
	if phase == "dying":
		dt *= 0.3
	if lab != null:
		dt *= lab.before()
	if phase == "fight" or phase == "clear" or phase == "dying":
		_world(dt)
		pact.tick(dt, self)
	_camera(real)
	for k in ["jump", "dash", "reload", "cancel", "q", "e"]:
		input[k] = false
	if phase == "final":
		final_t += real
		if final_t >= Data.FINAL_TITLE and hud.radio_t <= 0.0 and hud.radio_text == "":
			hud.radio(Data.RADIO[night], Data.FINAL_RADIO - Data.FINAL_TITLE)
		if final_t >= Data.FINAL_RADIO:
			_final_begins()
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
	ward_pool = 0.0
	event = next_event
	next_event = ""
	plan = Data.waves(night, int(Data.night_count(night) * (2.0 if event == "blood" else 1.0)))
	wave = 0
	wave_n = plan.size()
	to_spawn = 0
	rest_t = Data.FIRST_REST
	wait_release = true
	for a in actives:
		a.cd = 0.0
		a.used = 0
	flare_t = 0.0
	stim_t = 0.0
	stance_t = 0.0
	aiming = -1
	# 전날의 시체, 피, 파편, 날아가던 것이 다음 밤에 남지 않게 한다
	fx.reset()
	for list: Array in [pools, decoys, sentries, bombs, flyers, acids, nades, cars, shots, beams, waves, vials, mists]:
		list.clear()
	guard = int(perk_n("guard"))
	safe_t = 0.0
	hunt_n = 0
	hunger = 0.0
	hunt_t = 0.0
	swap_t = 0.0
	rampage_t = 0.0
	next_cut = false
	heal_room = Data.KILL_HEAL_ROOM
	player.opening = Data.OPENING_SHOTS
	marked = null
	var fell := pet != null and pet.id == pet_id and pet.state == "down"
	pet = Pet.make(pet_id, player) if pet_id != "" else null
	if fell:
		pet.state = "rise"
	bar_max = Data.BAR_HP / Data.PIECES * Data.hp_mult(night)
	bars.clear()
	mines.clear()
	wires.clear()
	spits.clear()
	placing = ""
	place_t = 0.0
	kit = {}
	for id: String in Data.PLACE_ORDER:
		if gear.has(id):
			kit[id] = Data.PIECES
	for id in weapons:
		player.ammo[id] = mag_size(id)
	player.reload_t = 0.0
	player.heat = 0.0
	player.overheated = false
	boss = null
	Sfx.play("night", 1.0, 0.0)
	if night == Data.LAST_NIGHT:
		_final_intro()
		return
	if Data.RADIO.has(night):
		var said = Data.RADIO[night]
		for line in said if said is Array else [said]:
			hud.radio(line)
	backdrop.set_stage(Data.stage(night))
	fx.marks.reset()  # 무대가 바뀐 다음이라야 새 벽에 맞춘다
	if night == 1:
		hud.chapter(Data.CHAPTER[0], Data.CHAPTER[1])
	if event != "":
		hud.banner("%d일째 밤: %s" % [night, Data.EVENTS[event].name], Data.EVENTS[event].desc, "", 3.0)
	else:
		hud.banner("%d일째 밤" % night, "??? 등장" if Data.is_boss_night(night) else Data.STAGES[Data.stage(night)])


## 마지막 밤은 바로 싸우지 않는다. 모두 멈춘 채 연출이 흐르고 나서 보스전이 열린다
func _final_intro() -> void:
	phase = "final"
	final_t = 0.0
	hud.quiet()
	backdrop.set_stage(Backdrop.LAB)
	fx.marks.reset()


func _final_begins() -> void:
	phase = "fight"
	Save.seen_final = true
	Save.save_game()
	hud.quiet()
	hud.lamp_t = 0.5
	_next_wave()
	boss.x = minf(cam_x + 200.0, Data.WORLD_W - 40.0)
	boss.d = player.d
	boss.cooldown = 1.6
	Sfx.play("ready", 1.0, 0.0)
	wait_release = true


func resting() -> bool:
	return phase == "fight" and rest_t > 0.0


func _next_wave() -> void:
	rest_t = 0.0
	wave += 1
	to_spawn = plan.pop_front()
	spawn_t = 0.0
	pack_left = 0
	var last := plan.is_empty()
	var sub := "%d마리" % to_spawn
	if last and Data.is_boss_night(night):
		boss = add_zombie("final" if night == Data.LAST_NIGHT else "boss", _spawn_x() + 20.0)
		boss.cooldown = 3.0
		sub = "%s 등장" % Data.BOSS_NAMES[night]
	if night < Data.LAST_NIGHT:
		hud.wave_banner("마지막 웨이브" if last else "%d웨이브" % wave, sub)
	Sfx.play("night", 0.6, 0.0)


## 첫 웨이브는 맵 끝에서 걸어오고, 다음부터는 화면 바로 밖에서 온다
func _spawn_x() -> float:
	return minf(Data.WORLD_W + 25.0, cam_x + (Data.SPAWN_FAR if wave <= 1 else Data.SPAWN_NEAR))


func _world(dt: float) -> void:
	if phase != "dying":
		time_played += dt
		_find_hover()
		_aim_input()
		_place_input(dt)
		player.tick(dt, self)
		_actives(dt)
	_spawn(dt)
	for z: Zombie in zombies.duplicate():
		if z.dead:
			continue
		if lab != null and lab.still:
			lab.hold(z, dt)
		else:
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
	_skill_things(dt)
	_pickups(dt)
	zombies = zombies.filter(func(z): return not z.dead)
	fx.tick(dt)
	howl.tick(dt)
	bar_marks.tick(dt)
	Sfx.crowd(dt, self)
	if phase == "fight" and to_spawn <= 0 and zombies.is_empty() and rest_t <= 0.0 and (lab == null or lab.night_on):
		if plan.is_empty():
			_clear_night()
		else:
			rest_t = Data.WAVE_REST
			if perk("breath") > 0.0:
				heal(max_hp() * share("breath"))
				fx.word(player.pivot() - Vector2(0, 24), "+%d%%" % roundi(max_hp() * share("breath")), Color("7fe08a"))


func _spawn(dt: float) -> void:
	dog_gap = maxf(0.0, dog_gap - dt)
	if resting():
		rest_t -= dt
		if rest_t <= 0.0:
			_next_wave()
	if phase != "fight" or to_spawn <= 0:
		return
	spawn_t -= dt
	if spawn_t > 0.0 or zombies.size() >= Data.MAX_ALIVE:
		return
	# 몇 마리씩 무리 지어 나오고, 무리와 무리 사이에 틈이 있다
	if pack_left <= 0:
		pack_left = randi_range(3, 6)
	pack_left -= 1
	var gap := Data.spawn_gap(night) * (0.55 if event == "blood" else 1.0)
	spawn_t = gap * (randf_range(0.2, 0.5) if pack_left > 0 else randf_range(2.6, 4.0))
	to_spawn -= 1
	var id := pick_zombie(night, float(wave - 1) / maxf(1.0, wave_n - 1.0))
	for big: String in Data.BIGS:
		if night >= Data.BIGS[big][0] and randf() < Data.BIGS[big][1] and not zombies.any(func(z): return z.type == big):
			id = big
			break
	var one := add_zombie(id, _spawn_x())
	if id == "monkey":
		_monkeys(one)
		return
	# 개와 비둘기는 가끔 무리로 온다. 그날 나오는 수는 그대로다
	if to_spawn > 0 and randf() < Data.PACK and (id == "dog" or id == "bird" and one.row() == Data.PIGEON):
		for i in mini(to_spawn, randi_range(1, 2)):
			var pal := add_zombie(id, _spawn_x() + 20.0 + i * 24.0)
			to_spawn -= 1
			pal.mutant = false
			pal.bomb = false
			if id == "bird":
				pal.tint = one.tint
				pal._fit()
				pal.pick_alt()


## 원숭이는 두세 마리씩 온다. 도시에서는 앞쪽 가로등에 매달려 기다리기도 한다
func _monkeys(first: Zombie) -> void:
	var gang: Array[Zombie] = [first]
	for i in mini(to_spawn, randi_range(1, 2)):
		gang.append(add_zombie("monkey", _spawn_x() + 24.0 + i * 26.0))
		to_spawn -= 1
	if Data.stage(night) != 0:
		return
	for z in gang:
		for x: float in Backdrop.LAMPS:
			var at := x + 21.0
			if randf() < Data.PERCH and at > cam_x + 350.0 and not zombies.any(func(o): return o.state == "perch" and absf(o.x - at) < 60.0):
				z.perch(at)
				break


## late: 이번 웨이브가 그날 밤의 어디쯤인가(0~1). 뒤 웨이브일수록 특수 좀비가 많다
static func pick_zombie(n: int, late := 0.5) -> String:
	var weights := {}
	var total := 0.0
	for id in Data.ZOMBIES:
		if n >= Data.ZOMBIES[id].from:
			weights[id] = float(Data.ZOMBIES[id].weight) * (1.0 if id == "walker" else lerpf(0.7, 1.3, late))
			total += weights[id]
	var roll := randf() * total
	for id: String in weights:
		roll -= weights[id]
		if roll <= 0.0:
			return id
	return "walker"


## 거인의 주먹이 바닥을 친다
func slam(z: Zombie) -> void:
	var at: Vector2 = z.slam_at
	shake(8.0)
	Sfx.play("stomp")
	fx.stomp(at)
	for b in bars.duplicate():
		if floor_dist(at, b.x, b.d) < Data.SLAM_RADIUS + 12.0:
			hurt_barricade(bar_max * 0.5 + 1.0, b)
	if floor_dist(at, player.x, player.d) < Data.SLAM_RADIUS and player.y > Data.GROUND - 14.0:
		hurt_player(z.dmg, z.x, z)
	if pet != null and floor_dist(at, pet.x, pet.d) < Data.SLAM_RADIUS:
		pet.hurt(z.dmg, z.x, self)


## 군체 좀비가 터져 몸에 엉켜 있던 사람들이 산 좀비로 갈라져 나온다. 그날 나올 수에서 빼고, 군체의 달러는 나눠 가진다
func split_fused(z: Zombie) -> void:
	z.dead = true
	fx.unseam(z)
	Sfx.play("burst")
	shake(6.0)
	var all := z.members()
	var mid := (all.size() - 1) / 2.0
	for i in all.size():
		var one := add_zombie("walker", z.x + (i - mid) * 15.0)
		one.wear(all[i])
		one.d = clampf(z.d + [0.0, 11.0, -11.0, 5.0][i], 0.0, Data.DEPTH)
		one.y = Data.GROUND - (14.0 if z.row() < 6 else [14.0, 20.0, 58.0, 70.0][i])  # 사람 거인은 몸통과 어깨에서도 떨어진다
		one.entered = true
		one.bonus = float(z.info.cash) / all.size()
		one.vy = randf_range(-150.0, -90.0)
		one.fling_v = (i - mid) * 120.0
		one.topple(1 if i >= mid else -1)
		one.down = 1.05 + 0.16 * i
		to_spawn = maxi(0, to_spawn - 1)


func add_zombie(id: String, px: float) -> Zombie:
	var z := Zombie.make(id, px, night)
	z.hp = z.max_hp
	if z.bomb and zombies.any(func(o): return o.bomb):  # 수류탄 새는 한 번에 한 마리만
		z.bomb = false
		z.mutant = false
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
			if a.is_boss() or b.is_boss() or a.state in ["perch", "hurled"] or b.state in ["perch", "hurled"] or absf(b.d - a.d) > 8.0:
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
	stim_t = maxf(0.0, stim_t - dt)
	demo_cd = maxf(0.0, demo_cd - dt)
	stance_t = maxf(0.0, stance_t - dt)
	swap_t = maxf(0.0, swap_t - dt)
	rampage_t = maxf(0.0, rampage_t - dt)
	hunt_t = maxf(0.0, hunt_t - dt)
	if hunt_t <= 0.0:
		hunt_n = 0
	heal_room = minf(Data.KILL_HEAL_ROOM, heal_room + Data.KILL_HEAL * dt)
	safe_t += dt
	guard_hit = maxf(0.0, guard_hit - dt * 3.0)
	_hunger(dt)
	if safe_t >= Data.REGEN_WAIT and perk("regen") > 0.0 and player.hp < max_hp() * Data.REGEN_LINE:
		player.hp = minf(max_hp() * Data.REGEN_LINE, player.hp + perk_n("regen") * dt)
	_turn_slot(dt)
	for i in actives.size():
		var a := actives[i]
		a.cd = maxf(0.0, a.cd - dt)
		if i < 2 and input["q" if i == 0 else "e"]:
			if aiming == i:
				cancel_aim()
			elif a.cd <= 0.0:
				if not can_use(a):
					Sfx.play("deny")
				elif Data.ACTIVES[a.id].has("aimed"):  # 먼저 떨어질 자리를 보여 주고, 누르면 던진다
					placing = ""
					aiming = i
					aim_armed = false
					Sfx.play("click")
				else:
					_spend(a)


## 허기 계약. 쉬는 시간이거나 가까이에 적이 없으면 멈추고, 이것만으로는 안 죽는다
func _hunger(dt: float) -> void:
	if not curses.has("flesh") or phase != "fight" or resting() or not zombies.any(func(z): return z.entered and absf(z.x - player.x) < 420.0):
		return
	hunger += dt
	if hunger > Data.HUNGER_WAIT:
		player.hp = maxf(minf(player.hp, 1.0), player.hp - dt)
		Sfx.groan(0.0, true)


func _spend(a: Dictionary) -> void:
	a.cd = active_cd(a.id)
	pact.arc_t = 0.36
	a.used = int(a.get("used", 0)) + 1
	_use(a.id)


func cancel_aim() -> void:
	if aiming >= 0 or placing != "":
		Sfx.play("click", 0.6)
	aiming = -1
	placing = ""


# --- 설치 -------------------------------------------------------------

func pick_place(id: String) -> void:
	if placing == id:
		cancel_aim()
	elif int(kit.get(id, 0)) > 0 and phase == "fight" and place_t <= 0.0:
		aiming = -1
		placing = id
		aim_armed = false
		Sfx.play("click")


## 마우스가 가리키는 설치 자리의 한가운데 (x, 깊이). 주인공 가까이로 당긴 다음 네모 칸에 맞춘다
func place_spot() -> Vector2:
	var at: Vector2 = input.aim
	return snap(placing, Vector2(clampf(at.x, player.x - Data.PLACE_FAR, player.x + Data.PLACE_FAR), at.y - Data.GROUND))


static func snap(id: String, at: Vector2) -> Vector2:
	var n: Vector2i = Data.CELLS[id]
	var c := roundi((at.x - Data.WALL_X) / Data.CELL.x - n.x / 2.0)
	var r := clampi(roundi(at.y / Data.CELL.y - n.y / 2.0), 0, Data.CELL_ROWS - n.y)
	return Vector2(Data.WALL_X + (c + n.x / 2.0) * Data.CELL.x, (r + n.y / 2.0) * Data.CELL.y)


## 설치물이 차지하는 바닥 (x, 깊이)
static func spot_rect(id: String, at: Vector2) -> Rect2:
	var size := Vector2(Data.CELLS[id]) * Data.CELL
	return Rect2(at - size / 2.0, size)


func can_place(id: String, at: Vector2) -> bool:
	if at.x < Data.WALL_X + 30.0 or at.x > Data.WORLD_W - 60.0:
		return false
	var r := spot_rect(id, snap(id, at)).grow(-1.0)
	for other: Array in [["mine", mines], ["wire", wires], ["barricade", bars]]:
		for o: Dictionary in other[1]:
			if r.intersects(spot_rect(other[0], snap(other[0], Vector2(o.x, o.d)))):
				return false
	if id == "barricade" and r.grow_individual(8, 2, 8, 2).has_point(Vector2(player.x, player.d)):
		return false
	return zombies.all(func(z): return z.type == "bird" or not r.grow_individual(z.w / 2.0, 3, z.w / 2.0, 3).has_point(Vector2(z.x, z.d)))


func place(id: String, at: Vector2) -> bool:
	if int(kit.get(id, 0)) <= 0 or not can_place(id, at):
		return false
	kit[id] -= 1
	at = snap(id, at)
	match id:
		"mine":
			mines.append({"x": at.x, "d": at.y, "t": 0.0})
			fx.dig(at)
		"wire": wires.append({"x": at.x, "d": at.y})
		"barricade": bars.append({"x": at.x, "d": at.y, "hp": bar_max, "flash": 0.0})
	Sfx.play("clank" if id != "mine" else "ready", 0.8)
	fx.dust(Vector2(at.x, Data.GROUND + at.y), 6)
	return true


## 이 적이 가는 길(side)을 막고 선 가장 가까운 바리케이드 조각. 없으면 빈 묶음
func wall_ahead(z: Zombie, side: int, to_x: float) -> Dictionary:
	var best := {}
	var near := 100.0
	for b in bars:
		var ahead: float = (b.x - z.x) * side
		# 나란히 선 조각이면 몸 앞에 더 가까운 줄을 고른다. 아니면 두 조각 사이로 새어 나간다
		if ahead > -2.0 and (ahead < near - 0.5 or not best.is_empty() and absf(ahead - near) <= 0.5 and absf(b.d - z.d) < absf(best.d - z.d)) and (to_x - b.x) * side > 0.0 and absf(b.d - z.d) < Data.CELL.y + 4.0:
			near = ahead
			best = b
	return best


## 그 조각이 선 줄에서 가장 가까운 빈틈의 깊이. 다 막혔으면 -1
func wall_gap(b: Dictionary, d: float) -> float:
	var best := -1.0
	for r in Data.CELL_ROWS:
		var mid := (r + 0.5) * Data.CELL.y
		if bars.any(func(o): return absf(o.x - b.x) < 30.0 and absf(o.d - mid) < Data.CELL.y):
			continue
		if best < 0.0 or absf(mid - d) < absf(best - d):
			best = mid
	return best


## 설치할 자리를 고르는 동안의 왼쪽 단추. 쉬는 시간엔 바로 놓이고, 싸울 땐 1초 멈춰 선다
func _place_input(dt: float) -> void:
	if place_t > 0.0:
		input.fire = false
		input.move = 0.0
		input.move_y = 0.0
		input.jump = false
		if input.dash or input.cancel:
			place_t = 0.0
			cancel_aim()
			return
		place_t -= dt
		if place_t <= 0.0:
			_placed()
		return
	if placing == "":
		return
	if input.cancel or input.dash or phase != "fight":
		cancel_aim()
		return
	var press: bool = input.fire
	input.fire = false
	if not press:
		aim_armed = true
	elif aim_armed:
		aim_armed = false
		place_at = place_spot()
		if not can_place(placing, place_at):
			Sfx.play("deny")
		elif resting():
			_placed()
		else:
			place_t = Data.PLACE_TIME


func _placed() -> void:
	if not place(placing, place_at):
		Sfx.play("deny")
	if int(kit.get(placing, 0)) <= 0:
		placing = ""
		wait_release = true


## 스킬을 겨누는 동안의 왼쪽 단추는 총이 아니라 던지기다
func _aim_input() -> void:
	if aiming < 0:
		return
	if input.cancel or input.dash or aiming >= actives.size():
		cancel_aim()
		return
	var press: bool = input.fire
	input.fire = false
	if not press:
		aim_armed = true
	elif aim_armed:
		var a := actives[aiming]
		aiming = -1
		wait_release = true
		_spend(a)


func active_cd(id: String) -> float:
	return float(Data.ACTIVES[id].cd[rank(id)]) * (0.5 if curses.has("over") else 1.0)


## 응급 처치는 밤마다 정해진 수만큼만 쓴다. 허기 계약이 있으면 못 쓴다
func can_use(a: Dictionary) -> bool:
	return a.id != "aid" or aid_left(a) > 0 and player.hp < max_hp()


func aid_left(a: Dictionary) -> int:
	return int(Data.ACTIVES.aid.count[rank("aid")]) - int(a.get("used", 0))


func _use(id: String) -> void:
	var tier := rank(id)
	var count := int(Data.ACTIVES[id].count[tier])
	var power := float(Data.ACTIVES[id].power[tier]) / 100.0
	match id:
		"grenade":
			for at: Vector2 in aim_spots(id):
				_throw_at(at, {"dmg": power})
		"flare":
			flare_t = count
			flare_power = power
			fx.light_flare(player, flare_t)
			Sfx.play("rpg", 0.5)
		"stim":
			stim_t = count
			stim_power = power
			fx.rush(player)
			Sfx.play("ready")
		"stance":
			stance_t = count
			stance_power = power
			fx.ring(player.pivot(), 40.0, Color("9fd8ff"))
			Sfx.play("clank")
		"aid":
			heal(max_hp() * power)
			fx.patch(player)
			fx.word(player.pivot() - Vector2(0, 24), "+%d%%" % roundi(max_hp() * power), Color("7fe08a"))
			Sfx.play("buy")
		"molotov":
			_throw_at(aim_spots(id)[0], {"kind": "fire", "sec": count, "dmg": power})
		"flash":
			_throw_at(aim_spots(id)[0], {"kind": "flash", "sec": count, "r": aim_radius(id)})
		"decoy":
			_throw_at(aim_spots(id)[0], {"kind": "decoy", "sec": count, "r": aim_radius(id)})
		"strike":
			var spots := aim_spots(id)
			for i in spots.size():
				bombs.append({"to": spots[i], "t": Data.BOMB_WAIT + 0.7 * i / spots.size(), "dmg": power})
			Sfx.play("radio", 0.8)
			Sfx.play("dash")
		"sentry":
			for at: Vector2 in aim_spots(id):
				sentries.append({"x": at.x, "d": at.y, "t": float(count), "cd": 0.0, "aim": 0.0 if player.face > 0 else PI, "flash": 0.0, "dmg": power})
			Sfx.play("reload")
		"nitro":
			_throw_at(aim_spots(id)[0], {"kind": "ice", "sec": count, "more": power, "r": aim_radius(id)})
		"pulse":
			fx.pulse(player, Data.PULSE_RADIUS)
			shake(5.0)
			Sfx.play("tesla")
			for z: Zombie in zombies.duplicate():
				if not z.dead and floor_dist(Vector2(player.x, player.d), z.x, z.d) < Data.PULSE_RADIUS + z.w / 2.0:
					var side := 1.0 if z.x >= player.x else -1.0
					zap(player.pivot(), z.center(), 2.0)
					z.zap_t = 0.3
					z.stun(count)
					damage_zombie(z, Data.PULSE_DMG * power * damage_mult() * Data.hp_mult(night), side * 300.0, z.center(), {"dir": Vector2(side, -0.4)})


## 조준한 바닥 (x, 깊이). 너무 멀면 던질 수 있는 데까지
func _aim_floor(far: float) -> Vector2:
	var at: Vector2 = input.aim
	var depth := hover.d if hover != null else clampf(at.y - Data.GROUND, 0.0, Data.DEPTH) if at.y > Data.GROUND else player.d
	return Vector2(clampf(clampf(at.x, player.x - far, player.x + far), Data.WALL_X + 8.0, Data.WORLD_W - 45.0), depth)


## 겨눈 스킬이 떨어질 자리들 (x, 깊이). 미리 보여 주는 것과 실제로 떨어지는 것이 이 함수 하나로 정해진다
func aim_spots(id: String) -> Array[Vector2]:
	var mid := _aim_floor(Data.FAR.get(id, Data.THROW_FAR))
	var n := 1
	var step := 0.0
	match id:
		"grenade":
			n = int(Data.ACTIVES[id].count[rank(id)]) * (2 if synergy("carpet") else 1)
			step = minf(58.0, 330.0 / n)
		"strike":
			n = int(Data.ACTIVES[id].count[rank(id)])
			step = 62.0
		"sentry":
			n = 2 if synergy("battery") else 1
			step = 34.0
	var out: Array[Vector2] = []
	for i in n:
		var side := 0.0 if n == 1 else 13.0 if i % 2 else -13.0
		out.append(Vector2(clampf(mid.x + (i - (n - 1) / 2.0) * step, Data.WALL_X + 8.0, Data.WORLD_W - 30.0), clampf(mid.y + side, 0.0, Data.DEPTH)))
	return out


func aim_radius(id: String) -> float:
	match id:
		"grenade": return Data.GRENADE_RADIUS
		"strike": return Data.BOMB_RADIUS
		"molotov": return Data.FLAME_RADIUS
		"nitro": return Data.NITRO_RADIUS
		"sentry": return 14.0
	return float(Data.ACTIVES[id].power[rank(id)])


## 던진 것이 날아가는 시간과 처음 속도. at은 바닥 (x, 깊이)
func throw_path(at: Vector2) -> Dictionary:
	var from := Vector2(player.x, player.y - 45.0)
	var time := clampf(absf(at.x - from.x) / 260.0, 0.35, 0.85)
	var v := (Vector2(at.x, Data.GROUND) - from) / time
	v.y -= 0.5 * SPIT_GRAVITY * time
	return {"p": from, "v": v, "d": player.d, "vd": (at.y - player.d) / time, "t": time}


func _throw_at(at: Vector2, opt: Dictionary) -> void:
	nades.append(throw_path(at).merged({"rot": 0.0, "dmg": 1.0, "to": at, "exact": true}).merged(opt, true))
	Sfx.play("dash", 0.6)


## 바닥의 불, 유인 장치, 고정 포탑, 공습 폭탄
func _skill_things(dt: float) -> void:
	for p in pools:
		p.t -= dt
		if p.has("ice"):
			fx.icy(p.at, p.r, dt)
			for z in zombies:
				if not z.dead and z.type != "bird" and floor_dist(p.at, z.x, z.d) < p.r + z.w * 0.3:
					z.chill = maxf(z.chill if z.chill_t > 0.0 else 0.0, Data.ICE_SLOW * (0.4 if z.is_boss() else 1.0))
					z.chill_t = maxf(z.chill_t, 0.2)
			continue
		fx.burning(p, dt)
		for z in zombies:
			if not z.dead and z.type != "bird" and floor_dist(p.at, z.x, z.d) < float(p.get("r", Data.FLAME_RADIUS)) + z.w * 0.3:
				z.ignite(0.8, p.dps)
	pools = pools.filter(func(p): return p.t > 0.0)
	for c in decoys:
		c.t -= dt
	decoys = decoys.filter(func(c): return c.t > 0.0)
	for f in flyers:
		_fly(f, dt)
	flyers = flyers.filter(func(f): return not f.has("done"))
	for s in sentries:
		s.t -= dt
		s.cd = maxf(0.0, s.cd - dt)
		s.flash = maxf(0.0, s.flash - dt)
		_sentry(s)
	sentries = sentries.filter(func(s): return s.t > 0.0)
	for b in bombs.duplicate():
		b.t -= dt
		if b.t <= 0.0:
			bombs.erase(b)
			explode(b.to, Data.BOMB_RADIUS, Data.BOMB_DMG * b.dmg * damage_mult() * Data.hp_mult(night))


## 날아가는 시체: 처음 부딪힌 적이나 끝까지 날아간 자리에서 터진다
func _fly(f: Dictionary, dt: float) -> void:
	f.t += dt
	f.x += f.face * 520.0 * dt
	var hit := zombies.any(func(z): return not z.dead and absf(z.x - f.x) < 10.0 + z.w / 2.0 and absf(z.d - f.d) < 22.0 and (z.x - f.from) * f.face > 0.0)
	if hit or f.t > 0.42 or f.x > Data.WORLD_W - 20.0 or f.x < Data.WALL_X + 6.0:
		f.done = true
		explode(Vector2(f.x, f.d), 66.0, f.dmg, 0.0, {"fling": {"n": f.n + 1, "dmg": f.dmg}} if f.n < Data.FLING_MAX else {})


func _sentry(s: Dictionary) -> void:
	var from := Vector2(s.x, Data.GROUND + s.d - 25.0)
	var best: Zombie = null
	for z in zombies:
		if not z.dead and absf(z.x - s.x) < Data.SENTRY.range and (best == null or absf(z.x - s.x) < absf(best.x - s.x)):
			best = z
	if best == null:
		return
	s.aim = (best.part_rect("legs" if best.armored() else "body").get_center() - from).angle()
	if s.cd <= 0.0:
		s.cd = 1.0 / float(Data.SENTRY.rate)
		s.flash = 0.05
		add_bullet(from + Vector2.from_angle(s.aim) * 14.0, s.aim, {"base": "rifle", "speed": 760.0, "knock": 30.0, "life": 0.6, "pierce": 0},
			Data.SENTRY.dmg * s.dmg * Data.hp_mult(night), {"turret": true, "bounced": true})
		fx.casing(from, 1 if cos(s.aim) >= 0.0 else -1, "sentry", Data.GROUND + s.d)
		Sfx.play("turret", 0.9)


## z를 끌어당기는 유인 장치. 없으면 빈 사전
func lure(z: Zombie) -> Dictionary:
	if z.is_boss():
		return {}
	for c in decoys:
		if floor_dist(Vector2(c.x, c.d), z.x, z.d) < c.r:
			return c
	return {}


## 지금 효과가 이어지는 중인가 (조명탄, 전투 자극제)
func active_on(id: String) -> bool:
	return id == "flare" and flare_t > 0.0 or id == "stim" and stim_t > 0.0 or id == "stance" and stance_t > 0.0


func throw_grenade(to_x: float, to_d: float, power := 1.0) -> void:
	nades.append(throw_path(Vector2(clampf(to_x, Data.WALL_X + 8.0, Data.WORLD_W - 45.0), to_d)).merged({"rot": 0.0, "dmg": power}))
	nades[-1].t += 0.12
	Sfx.play("dash", 0.6)


func _clear_night() -> void:
	phase = "clear"
	phase_t = 2.2
	dollars += night_cash()
	acids.clear()
	spits.clear()
	cancel_aim()
	place_t = 0.0
	decoys.clear()
	nades = nades.filter(func(n): return not n.has("foe"))
	cars.clear()
	shots.clear()
	vials.clear()
	mists.clear()
	dark_t = 0.0
	waves.clear()
	for p in pickups:
		p.pull = p.pull or p.age < Data.CASH_LIFE
	Save.best_night = maxi(Save.best_night, night)
	Save.save_game()
	Sfx.play("win", 0.8, 0.0)
	hud.banner("%d일째 생존" % night, "D-%d" % (Data.LAST_NIGHT - night) if night < Data.LAST_NIGHT else "백신은 없었다", "+%d$" % night_cash())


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
	return phase in ["shop", "fight", "final"]


func _state(at: String) -> Dictionary:
	return {"version": Save.RUN_VERSION, "phase": at, "curses": curses.duplicate(), "combos": combos.duplicate(), "curse_day": curse_day, "next_event": next_event, "streak": streak,
		"night": night, "dollars": dollars, "bosses": bosses, "kills": kills,
		"time": time_played, "weapons": weapons.duplicate(), "slots": slots.duplicate(), "gear": gear.duplicate(), "bought": bought.duplicate(), "melees": melees.duplicate(), "melee": melee_id, "early": early.duplicate(), "pets": pets.duplicate(), "pet": pet_id, "ally_gun": ally_gun, "ally_melee": ally_melee, "perks": perks.duplicate(),
		"ranks": ranks.duplicate(), "offers": offers.duplicate(true), "rerolls": rerolls, "revived": revived, "actives": actives.duplicate(true), "hp": player.hp, "weapon": player.weapon}


func _load_run(r: Dictionary) -> void:
	night = int(r.night)
	var now := func(id): return Data.RENAMED.get(id, id)
	curses.assign(r.curses.map(now))
	curse_day = int(r.get("curse_day", -99))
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
	early.assign(r.get("early", []))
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
		perks[now.call(id)] = float(r.perks[id])
	for id in r.get("ranks", {}):
		ranks[now.call(id)] = int(r.ranks[id])
	rerolls = int(r.rerolls)
	revived = bool(r.revived)
	actives.assign(r.actives)
	for a in actives:
		a.id = now.call(a.id)
		if not ranks.has(a.id):  # 산 등급이 없던 옛 저장
			ranks[a.id] = clampi(int(a.get("level", 1)) - 1, 0, 5)
	combos.assign(r.get("combos", []).filter(func(id): return Data.SYNERGIES.has(id)))
	for i in offers.size():  # 이제 진열에 안 나오는 물건이 옛 저장에 있으면 다시 뽑는다
		var o := offers[i]
		if o.get("kind", "") in ["weapon", "melee", "gear", "pet"] or Data.RENAMED.has(o.get("id", "")) or o.get("kind", "") == "perk" and (Data.PERKS[o.id].has("off") or is_skill(o.id) and not useful(o.id)) or o.get("kind", "") == "active" and int(o.tier) != next_tier(o.id):
			offers[i] = _roll_offer(offers.map(func(q): return q.get("id", "")))
		elif o.get("kind", "") == "perk" and is_skill(o.id):  # 등급과 값은 지금 규칙으로
			offers[i] = _offer(o.id, 0).merged({"lock": true} if o.has("lock") else {})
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
	if lab != null:
		lab.idle()
		return
	Save.runs += 1
	if won:
		Save.wins += 1
	Save.run = {}
	var days := night if won or phase in ["clear", "shop"] else night - 1
	var rows := Data.settle(days, kills, bosses, won)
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


## 스킬 카드에 적힌 지금 단계의 수치. share는 %를 비율로 바꾼 것
func perk_n(id: String) -> float:
	return Data.perk_n(id, perk(id))


func share(id: String) -> float:
	return perk_n(id) / 100.0


## 켜진 조합인가. 한 판에 먼저 완성한 COMBO_MAX개까지만 켜진다
func synergy(id: String) -> bool:
	if not Data.SYNERGIES[id].need.all(has_part):
		combos.erase(id)  # 연습장에서는 재료를 도로 뺄 수 있다
		return false
	if not combos.has(id) and combos.size() < Data.COMBO_MAX:
		combos.append(id)
	return combos.has(id)


func has_part(id: String) -> bool:
	return (perk(id) > 0.0 or has_active(id)) and part_ready(id, rank(id))


## 조합의 재료는 영웅 등급부터 쳐준다. 영웅까지 안 오르는 스킬은 끝까지 올리면 된다
static func part_ready(id: String, tier: int) -> bool:
	var it: Dictionary = Data.PERKS.get(id, {})
	return tier >= (mini(Data.COMBO_TIER, int(it.tier) + int(it.max) - 1) if it.has("tier") else Data.COMBO_TIER)


func max_hp() -> float:
	return (Data.PLAYER.hp + Save.stat("hp") + bonus("hp")) * (0.5 if curses.has("blood") else 1.0) * (0.7 if curses.has("over") else 1.0)


## 기본 체력 100을 100%로 친다. 최대 체력이 늘면 110%, 120%로 올라간다
func hp_text() -> String:
	if player.hp <= 0.0:
		return "0%"
	return "%d%%" % (roundi(max_hp()) if player.hp >= max_hp() else maxi(1, floori(player.hp)))


func move_speed() -> float:
	return Data.PLAYER.speed * (1.0 + Save.stat("speed")) * (1.0 + bonus("speed")) * (0.8 if curses.has("bone") else 1.0) * stim_mult()


## 능력치 함수들은 stat(골드 스탯)과 shop(상점에서 산 것과 계약)을 끄고 부를 수 있다. 상점의 성능 표시가 같은 계산을 쓴다
func crit_chance(stat := true, shop := true) -> float:
	return (Save.stat("crit") if stat else 0.0) + (bonus("crit") + (0.25 if curses.has("bone") else 0.0) if shop else 0.0)


func income_mult() -> float:
	return (Data.CROW_CASH if pet_id == "crow" else 1.0) * (1.0 + Save.stat("income")) * (1.0 + bonus("greed"))


func night_cash() -> int:
	return int(round(Data.night_cash(night) * income_mult()))


## 0이면 보너스 없음, 0.6이면 달러 +60%
func streak_bonus() -> float:
	return minf(Data.STREAK_MAX, (streak / Data.STREAK_STEP) * Data.STREAK_GAIN)


## 언제나 붙는 공격력
func steady_damage(stat := true, shop := true) -> float:
	return (1.0 + Save.stat("atk") if stat else 1.0) * ((1.0 + bonus("dmg")) * (1.5 if curses.has("blood") else 1.0) if shop else 1.0)


func damage_mult() -> float:
	return steady_damage() * (1.0 + 0.6 * perk("rage") if player.hp < max_hp() * 0.5 else 1.0)


func crit_mult() -> float:
	return Data.CRIT_MULT + bonus("critdmg")


## 받는 피해 비율. 여러 가지를 겹쳐도 한도 아래로는 안 내려간다
func taken_mult() -> float:
	return maxf(Data.TAKEN_MIN, (Data.VEST if gear.has("vest") else 1.0) * (1.0 - bonus("armor")) * (1.0 - stance_power if stance_t > 0.0 else 1.0) * (1.4 if curses.has("frenzy") else 1.0))


func melee_mult() -> float:
	return 1.0 + bonus("might")


func melee_reach(m: Dictionary) -> float:
	return float(m.reach) * (1.0 + share("wide"))


func ally_mult() -> float:
	return 1.0 + share("drill")


func steady_rate(shop := true) -> float:
	return (1.0 + bonus("rate")) * (1.4 if curses.has("frenzy") else 1.0) if shop else 1.0


func rate_mult() -> float:
	return minf(Data.RATE_MAX, steady_rate() * stim_mult() * (1.0 + minf(share("hunt"), hunt_n * Data.HUNT_STEP)) * (1.0 + share("swap") if swap_t > 0.0 else 1.0))


func melee_rate() -> float:
	return minf(Data.RATE_MAX, rate_mult() * (1.0 + share("rampage") if rampage_t > 0.0 else 1.0))


func stim_mult() -> float:
	return 1.0 + stim_power if stim_t > 0.0 else 1.0


func giant_mult(z: Zombie) -> float:
	return 1.0 + share("giant") if z.is_boss() or z.heavy() else 1.0


## 집중 사격. 샷건의 여러 발은 한 번으로 친다
func _focus_mult(z: Zombie) -> float:
	if perk("focus") <= 0.0:
		return 1.0
	if focus_on != z or time_played - focus_at > Data.FOCUS_TIME:
		focus_n = 0
	elif time_played - focus_at > 0.02:
		focus_n += 2 if synergy("zero") else 1
	focus_on = z
	focus_at = time_played
	return 1.0 + minf(share("focus"), focus_n * Data.FOCUS_STEP)


## 선제 사격. 샷건처럼 한 번에 여러 발 맞는 공격은 전부 첫 공격으로 친다
func first_mult(z: Zombie) -> float:
	return 1.0 + Data.FIRST_HIT * perk("first") if z.opened < 0.0 or time_played - z.opened < 0.04 else 1.0


func reload_mult(stat := true, shop := true) -> float:
	return 1.0 / (1.0 + Save.stat("reload") if stat else 1.0) / ((1.0 + bonus("reload")) * (1.6 if curses.has("jam") else 1.0) if shop else 1.0)


func mag_mult() -> float:
	return (1.0 + bonus("mag")) * (0.5 if curses.has("jam") else 1.0)


func mag_size(id: String) -> int:
	return maxi(1, roundi(Data.WEAPONS[id].mag * mag_mult()))


## 상점에 보여 주는 무기의 실제 성능. 줄마다 [이름, 기본값, 골드 스탯까지, 상점까지, 소수 자리, 단위]
func weapon_stats(kind: String, id: String) -> Array:
	var w := item(kind, id)
	var dmg := [w.dmg, w.dmg * steady_damage(true, false), w.dmg * steady_damage() * (melee_mult() if kind == "melee" else 1.0)]
	var rate: float = w.rate if kind == "weapon" else 1.0 / float(w.cd)
	var out := [["공격력"] + dmg + [1, " x %d발" % w.pellets if int(w.get("pellets", 1)) > 1 else ""],
		["공격 속도", rate, rate, rate * steady_rate(), 1, "/초"]]
	if w.has("ramp"):
		out[1].append_array(["최대", "%s" % snappedf(rate * steady_rate() * (1.0 + w.ramp), 0.1)])
	if kind == "melee":
		return out + [["공격 범위", w.reach / Data.METER, w.reach / Data.METER, melee_reach(w) / Data.METER, 1, "m"], ["동시 타격", w.hits, w.hits, w.hits, 0, "마리"]]
	out.append(["치명타 확률", 0.0, crit_chance(true, false) * 100.0, crit_chance() * 100.0, 0, "%"])
	out.append(["냉각" if w.has("heat") else "장전", w.reload, w.reload * reload_mult(true, false), w.reload * reload_mult(), 2, "초/발" if w.has("shell") else "초", "사거리", "%dm" % roundi(Data.gun_range(w) / Data.METER)])
	var crit := ["치명타", "x%s" % snappedf(crit_mult(), 0.01)]  # 줄이 모자라 마지막 줄에 같이 적는다
	if w.has("heat"):
		out.append(["연속 발사", 1.0 / w.heat / w.rate, 1.0 / w.heat / w.rate, mag_mult() / w.heat / w.rate / steady_rate(), 1, "초"] + crit)
	else:
		out.append(["탄창", w.mag, w.mag, mag_size(id), 0, "발"] + crit)
	return out


# --- 상점 규칙 ---------------------------------------------------------

func _list(kind: String) -> Array[String]:
	return weapons if kind == "weapon" else melees if kind == "melee" else pets if kind == "pet" else gear


## 진화한 무기를 가지고 있으면 원래 무기도 가진 것으로 친다
func owns(kind: String, id: String) -> bool:
	return _list(kind).has(id) or evolved(kind, id)


func evolved(kind: String, id: String) -> bool:
	return kind in ["weapon", "melee"] and _list(kind).has(id + "2")


## 원래 id로 지금 가진 무기를 찾는다 (진화했으면 진화한 id)
func current(kind: String, id: String) -> String:
	return id + "2" if evolved(kind, id) else id


## 진화 칸이 열렸는가. 전부 모으면 모든 무기에, 그 전에는 골드로 산 무기에만 열린다
func evo_open(kind: String, id: String) -> bool:
	return kind in ["weapon", "melee"] and owns(kind, id) and not evolved(kind, id) and (_order(kind).all(func(w): return owns(kind, w)) or early.has(id))


## 진화할 차례인가. 골드로 산 무기는 아무 때나, 나머지는 전부 모은 뒤 앞에서부터 차례대로. 진화는 달러로만 한다
func evo_turn(kind: String, id: String) -> bool:
	var order := _order(kind)
	return early.has(id) or order.all(func(w): return owns(kind, w)) and order.slice(0, order.find(id)).all(func(w): return evolved(kind, w) or early.has(w))


func evolve(kind: String, id: String) -> bool:
	if not evo_open(kind, id) or not evo_turn(kind, id):
		return false
	var price := int(item(kind, id + "2").evo)
	if dollars < price:
		return false
	dollars -= price
	_evolve(kind, id)
	return true


## 원래 무기의 자리를 진화한 무기가 그대로 이어받는다
func _evolve(kind: String, id: String) -> void:
	var to := id + "2"
	var list := _list(kind)
	list[list.find(id)] = to
	if kind == "weapon":
		if slots.has(id):
			slots[slots.find(id)] = to
		if player.weapon == id:
			player.weapon = to
			player.reload_t = 0.0
		player.ammo.erase(id)
		player.ammo[to] = mag_size(to)
		if ally_gun == id:
			ally_gun = to
	else:
		if melee_id == id:
			melee_id = to
		if ally_melee == id:
			ally_melee = to


func _order(kind: String) -> Array:
	return {"weapon": Data.WEAPON_ORDER, "melee": Data.MELEE_ORDER, "pet": Data.PET_ORDER}[kind]


func item(kind: String, id: String) -> Dictionary:
	return ({"weapon": Data.WEAPONS, "melee": Data.MELEE, "pet": Data.PETS}.get(kind, Data.GEAR) as Dictionary)[id]


## 달러로 사려면 목록에서 앞에 있는 걸 전부 가지고 있어야 한다. 장비는 순서가 없다
func unlocked(kind: String, id: String) -> bool:
	if kind == "gear":
		return true
	if kind == "pet" and not pet_day(id):
		return false
	var order := _order(kind)
	return order.slice(0, order.find(id)).all(func(before): return owns(kind, before))


## 동료를 달러로 살 수 있는 날이 됐는가. 연습장과 골드는 날짜를 안 가린다
func pet_day(id: String) -> bool:
	return lab != null or night >= Data.PET_DAYS[Data.PET_ORDER.find(id)]


func buy_with_cash(kind: String, id: String) -> bool:
	if owns(kind, id) or not item(kind, id).has("gold") or not unlocked(kind, id) or dollars < int(item(kind, id).price):
		return false
	dollars -= int(item(kind, id).price)
	_gain(kind, id)
	return true


## 골드는 순서를 무시하고 원하는 물건을 바로 산다. 산 물건은 이 판에서만 쓴다.
func buy_with_gold(kind: String, id: String) -> bool:
	if owns(kind, id) or not item(kind, id).has("gold") or not Save.spend_gold(item(kind, id).gold):
		return false
	if kind in ["weapon", "melee"]:
		early.append(id)
	_gain(kind, id)
	return true


## 소모품은 아침마다 종류별로 한 번. 남은 게 있으면 더 못 산다
func can_buy_daily(id: String) -> bool:
	return not bought.has(id) and not gear.has(id)


func buy_daily(id: String) -> bool:
	var price := Data.daily_price(id, night)
	if not can_buy_daily(id) or dollars < price:
		return false
	dollars -= price
	gear.append(id)
	bought.append(id)
	return true


func _gain(kind: String, id: String, tier := 0) -> void:
	if kind == "perk" or kind == "active":
		ranks[id] = maxi(tier, int(ranks.get(id, 0)))
	match kind:
		"weapon":
			var fresh := not weapons.has(id)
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
			pact.bits.clear()
			player.hp = minf(player.hp, max_hp())
		"active":
			if not has_active(id):
				actives.append({"id": id, "cd": 0.0})


## 부엉이가 발톱으로 머리를 할퀴어 표시한다. 걷던 놈은 고꾸라지고, 큰 놈은 움찔한다
func brand(z: Zombie, dir: int) -> void:
	marked = z
	mark_t = 0.0
	var at := z.part_rect("head").get_center()
	fx.blood(at, Vector2(dir, -0.4), 5, z.d)
	Sfx.play("hit", 0.7)
	if z.is_boss() or z.big() or z.type in ["armor", "brute", "fused"]:
		z.flinch(z.max_hp * 0.2, true)
	elif z.type in ["dog", "bird", "monkey"] or z.crawl or z.down > 0.0 or z.y < Data.GROUND - 1.0:
		z.knock = dir * 90.0
		z.flinch(z.max_hp * 0.2, true)
	else:
		z.topple(dir)


## 펫은 한 번에 하나만 나간다. 생존자를 부르면 놀고 있는 무기를 알아서 든다
func call_pet(id: String) -> void:
	pet_id = id
	ally_gun = ""
	ally_melee = ""
	if id != "survivor":
		return
	for w in Data.WEAPON_ORDER:
		var gun := current("weapon", w)
		if weapons.has(gun) and not slots.has(gun):
			ally_gun = gun
	for m in Data.MELEE_ORDER:
		var held := current("melee", m)
		if melees.has(held) and held != melee_id:
			ally_melee = held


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


## 목록에 쓰는 등급. 스킬은 원래 등급에서 한 단계마다 하나씩 오른다. 옛 저장엔 능력치를 산 등급이 없어서 일반으로 본다
func rank(id: String) -> int:
	if is_skill(id):
		return int(Data.PERKS[id].tier) + maxi(int(perk(id)) - 1, 0)
	return int(ranks.get(id, 0))


## 단계가 있는 패시브 스킬인가. 능력치와 액티브는 아니다
func is_skill(id: String) -> bool:
	return Data.PERKS.has(id) and Data.PERKS[id].has("tier")


func has_active(id: String) -> bool:
	return actives.any(func(a): return a.id == id)


## 다음에 살 등급. 액티브는 일반부터, 스킬은 원래 등급부터 한 등급씩만 오른다. 신화 다음은 6(안 나옴)
func next_tier(id: String) -> int:
	if is_skill(id):
		return int(Data.PERKS[id].tier) + int(perk(id))
	return rank(id) + 1 if has_active(id) else 0


## 새로 완성된 조합을 도감에 올리고 그 이름을 돌려준다
func discover() -> Array:
	var found := Data.SYNERGIES.keys().filter(func(s): return synergy(s) and not Save.codex.has(s))
	if found.size():
		Save.codex.append_array(found)
		Save.save_game()
	return found


## 계약은 아침에 처음 진열할 때만 뜰 수 있다. 다시 뽑기로는 안 나온다
func roll_offers(morning := true) -> void:
	var held := locked()  # 잠근 카드는 제자리에 남는다
	var kept: Dictionary = offers[held] if held >= 0 else {}
	offers.clear()
	var used := [kept.get("id", "")]
	var linked := _linked_offer()
	if linked.get("id", "") in used:
		linked = {}
	var room := Data.OFFERS - (1 if held >= 0 else 0)
	if linked.size():  # 한 장은 가진 것과 이어지는 카드로 채운다
		used.append(linked.id)
	for i in room - (1 if linked.size() else 0):
		var o := _roll_offer(used)
		used.append(o.get("id", ""))
		offers.append(o)
	if linked.size():
		offers.insert(randi() % (room - 1), linked)
	if held >= 0:
		offers.insert(held, kept)
	var left := Data.CURSES.keys().filter(func(id): return not curses.has(id) and not id in used)
	if morning and night >= Data.CURSE_FROM and night - curse_day > Data.CURSE_REST and left.size() and randf() < Data.CURSE_CHANCE:
		curse_day = night
		offers[-2 if held == Data.OFFERS - 1 else -1] = {"kind": "curse", "id": left.pick_random(), "tier": 0, "price": 0}


## 잠근 카드의 자리. 없으면 -1
func locked() -> int:
	return offers.find_custom(func(o): return o.has("lock"))


## 카드를 잠그거나 푼다. 한 번에 한 장이고, 풀기 전에는 다른 카드를 못 잠근다
func toggle_lock(i: int) -> bool:
	if offers[i].has("lock"):
		offers[i].erase("lock")
	elif offers[i].is_empty() or locked() >= 0:
		return false
	else:
		offers[i].lock = true
	return true


## 지금 사도 쓸모가 있는가. 다 채웠거나 필요한 물건이 없으면 안 나온다
func useful(id: String) -> bool:
	if Data.ACTIVES.has(id):
		return next_tier(id) < Data.TIERS.size()
	var it: Dictionary = Data.PERKS[id]
	if it.has("off") or perk(id) >= it.get("max", 999.0):
		return false
	match it.get("needs", ""):
		"melee": return melees.size() > 0
		"roll": return gear.has("roll")
		"ally": return gear.has("turret") or pets.has("boar") or pets.has("survivor")
	return true


## 가진 것과 이어지는 카드: 가진 스킬의 다음 단계나 조합의 남은 재료. 없으면 빈 사전
func _linked_offer() -> Dictionary:
	var tier := Data.roll_tier(night)
	var pool := []
	for id in Data.ACTIVES:
		if has_active(id):
			pool.append_array([id, id])
	for id in perks:
		if Data.PERKS[id].has("tier"):
			pool.append(id)
	for s in Data.SYNERGIES if combos.size() < Data.COMBO_MAX else {}:
		var need: Array = Data.SYNERGIES[s].need
		var missing := need.filter(func(p): return not has_part(p))
		if missing.size() == 1:
			pool.append_array([missing[0], missing[0]])
	# 스킬은 오늘 뜰 수 있는 등급까지만
	var top := Data.tier_chances(night).map(func(c): return c >= 2.0).rfind(true)
	pool = pool.filter(func(id): return useful(id) and (next_tier(id) <= tier if Data.ACTIVES.has(id) else not is_skill(id) or next_tier(id) <= top))
	return _offer(pool.pick_random(), tier) if pool.size() else {}


func _offer(id: String, tier: int) -> Dictionary:
	if Data.ACTIVES.has(id) or is_skill(id):
		tier = next_tier(id)
	return {"kind": "active" if Data.ACTIVES.has(id) else "perk", "id": id, "tier": tier, "price": Data.TIER_PRICE[tier]}


## 진열에는 능력치, 스킬, 액티브만 나온다. 물건은 왼쪽 목록에서 직접 산다
func _roll_offer(used: Array) -> Dictionary:
	var tier := Data.roll_tier(night)
	var r := randf()
	var open := func(id): return not used.has(id) and useful(id)
	if r < 0.2:
		var list := Data.ACTIVES.keys().filter(func(id): return open.call(id) and next_tier(id) <= tier)
		if list.size():
			return _offer(list.pick_random(), tier)
	var room := Data.PERKS.keys().filter(open)
	var skills := room.filter(func(id): return is_skill(id) and next_tier(id) == tier)
	var plain := room.filter(func(id): return not Data.PERKS[id].has("tier"))
	if skills.is_empty() and plain.is_empty():
		return {}
	return _offer(skills.pick_random() if skills.size() and (plain.is_empty() or randf() < 0.65) else plain.pick_random(), tier)


func reroll_price() -> int:
	return Data.REROLL_PRICE * (rerolls + 1)


func reroll() -> bool:
	if dollars < reroll_price():
		return false
	dollars -= reroll_price()
	rerolls += 1
	roll_offers(false)
	return true


func buy_offer(i: int) -> bool:
	var o := offers[i]
	if o.is_empty() or dollars < int(o.price):
		return false
	dollars -= int(o.price)
	_gain(o.kind, o.id, int(o.tier))
	offers[i] = {}
	return true


func buy_heal() -> bool:
	if dollars < Data.heal_price(night) or player.hp >= max_hp():
		return false
	dollars -= Data.heal_price(night)
	player.hp = minf(max_hp(), player.hp + Data.HEAL)
	return true


# --- 전투 -------------------------------------------------------------

## 들고 있는 근접 무기. 아직 안 샀으면 비어 있다
func melee() -> Dictionary:
	return Data.MELEE.get(melee_id, {})


func melee_hit() -> void:
	var m := melee()
	if player.swept:
		m = m.merged(m.combo, true)
	var saw: bool = m.style == "saw"
	if melee_id == "axe2" and sin(player.stab()) > -0.5:  # 날이 바닥에 박힌다
		fx.chop(Vector2(player.x + player.face * 47.0, player.d), player.face)
		Sfx.play("stomp", 0.6)
		shake(5.0)
	if melee_sweep(m, player, 1.0):
		if not saw:
			shake(4.0)
		if not saw:
			freeze = maxf(freeze, 0.04)
		if m.has("quake"):
			_quake(m)


## 지진 망치: 맞지 않은 적 가운데 가장 가까운 몇이 뒤로 넘어진다
func _quake(m: Dictionary) -> void:
	shake(8.0)
	Sfx.play("stomp", 0.7)
	fx.dust_ring(Vector2(player.x + player.face * 44.0, Data.GROUND + player.d), 46.0, 14)
	var near := zombies.filter(func(z): return not z.dead and z.can_fall() and not swept.has(z) and absf(z.x - player.x) < 260.0)
	near.sort_custom(func(a, b): return absf(a.x - player.x) < absf(b.x - player.x))
	for z: Zombie in near.slice(0, m.quake):
		fx.heave(Vector2(z.x, Data.GROUND + z.d + 1.0), 0.0, 11.0, 1.0 if z.x >= player.x else -1.0)
		z.topple(1 if z.x >= player.x else -1)


## 흑도의 검기. 끝까지 모았을 때만, 겨눈 쪽으로 곧게 나간다
func slash_wave(m: Dictionary) -> void:
	var a := player.stab()
	add_bullet(player.pivot() + Vector2(0, 6.0) + Vector2.from_angle(a) * 20.0, a, {"speed": 430.0, "knock": 90.0, "life": 0.9, "pierce": 99},
		m.dmg * damage_mult() * melee_mult() * m.wave * 4.0, {"turret": true, "bounced": true})
	bullets[-1].slash = 2.2
	bullets[-1].lane = player.d
	bullets[-1].low = absf(sin(a)) < 0.16 and absf(Fx.slash_foot(bullets[-1]).y - Data.GROUND - player.d - 3.0) < 24.0  # 거의 곧게 겨누면 바닥을 긁으며 나간다


## 검기의 칼끝을 바닥에 붙인다. 내려 겨눠 바닥에 닿은 검기도 그때부터 바닥을 따라 긁는다
func _scrape(b: Dictionary, dt: float) -> void:
	var gap: float = Data.GROUND + float(b.lane) + 3.0 - Fx.slash_foot(b).y
	if gap <= 0.0 and absf(b.v.normalized().x) > 0.6:
		b.low = true
	b.cut = false
	if not b.low:
		return
	var flat := 0.0 if b.v.x > 0.0 else PI
	b.v = b.v.rotated(clampf(wrapf(flat - b.v.angle(), -PI, PI), -7.0 * dt, 7.0 * dt))
	gap = Data.GROUND + float(b.lane) + 3.0 - Fx.slash_foot(b).y
	b.p.y += clampf(gap, -260.0 * dt, 260.0 * dt)
	b.cut = absf(gap) < 5.0


## 꾹 눌렀다 놓은 근접 공격. best는 게이지 색에 따른 위력
func melee_release(kind: String, charge: float, best: float) -> void:
	var m := melee()
	match kind:
		"burst":
			ward_burst()
		"launch":
			Sfx.play("dash", 0.8)
			if melee_sweep(m.merged({"hits": 99, "knock": 0.0}, true), player, 2.4 * best):
				shake(9.0 * best)
				freeze = maxf(freeze, 0.09 * best)
				Sfx.play("stomp", 0.8)
				for z: Zombie in swept.slice(0, Data.LAUNCH_MAX):  # 가까운 순서로
					if not z.dead and not z.is_boss():
						z.fling(player.face * 620.0 * best)
		"wave":
			slash_wave(m)
			melee_sweep(m, player, 2.0)
			shake(8.0)
		"throw":
			var dir := Vector2.from_angle(player.aim)
			blade = {"p": player.pivot() + dir * 14.0, "v": dir, "far": 120.0 + 170.0 * charge, "gone": 0.0, "back": false, "t": 0.0,
				"dmg": m.dmg * damage_mult() * melee_mult() * 2.6 * best, "hit": []}
			Sfx.play("dash", 0.9)


## 던진 카람빗. 멀리 갔다가 손으로 돌아온다. 돌아올 때는 등을 베니 갑옷이 막지 못한다
func _fly_blade(dt: float) -> void:
	if blade.is_empty():
		return
	var from: Vector2 = blade.p
	blade.t += dt
	if blade.back:
		blade.p = from.move_toward(player.pivot() + Vector2(player.face * 12.0, 4.0), 620.0 * dt)
	else:
		blade.p = from + blade.v * 560.0 * dt
		blade.gone += 560.0 * dt
		if blade.gone >= blade.far or blade.p.y > Data.GROUND + Data.DEPTH or blade.p.x < Data.WALL_X:
			blade.back = true
			blade.hit = []
	fx.part(blade.p, Vector2.ZERO, Color(0.85, 0.9, 1.0, 0.6), 2.0, 0.18)
	for z: Zombie in zombies.duplicate():
		if z.dead or blade.hit.has(z):
			continue
		var h := z.hit(from, blade.p, 9.0)
		if h.is_empty():
			continue
		blade.hit.append(z)
		var dmg: float = blade.dmg * first_mult(z) * giant_mult(z) * (3.0 if z.down > 0.0 else 1.0)
		if z.armored() and not blade.back:
			dmg *= 0.3
		var dir := signf(blade.p.x - from.x)
		fx.slash(z.center(), int(dir) if dir != 0.0 else 1, 24.0)
		damage_zombie(z, dmg, 0.0, z.center(), {"dir": Vector2(dir, -0.4)})
		hud.mark_hit(false, z.dead)
		Sfx.play("swing", 1.2)
		_melee_kill(z)
	if blade.back and blade.p.distance_to(player.pivot()) < 18.0 or blade.t > 3.0:
		blade = {}
		Sfx.play("click")


## 플라즈마 방패 앞에 좀비가 쌓이면 그다음 좀비는 위나 아래로 돌아 뒤를 친다
func _go_around(dt: float) -> void:
	around_cd = maxf(0.0, around_cd - dt)
	if around_cd > 0.0 or not player.warding(self):
		return
	var near := zombies.filter(func(z): return not z.dead and z.flank == 0 and z.type in ["walker", "runner", "armor"] and z.down <= 0.0 \
		and (z.x - player.x) * player.face > 0.0 and absf(z.x - player.x) < 170.0)
	if near.size() <= Data.WARD_CROWD:
		return
	near.sort_custom(func(a, b): return absf(a.x - player.x) < absf(b.x - player.x))
	if absf(near[Data.WARD_CROWD - 1].x - player.x) > 90.0:  # 아직 다 붙지 않았다
		return
	var z: Zombie = near[Data.WARD_CROWD]
	z.flank = -1 if player.d > Data.DEPTH - 32.0 or player.d > 32.0 and z.d < player.d else 1
	around_cd = 0.7


## 지진 망치로 내리꽂았다. 둘레의 적이 모두 뒤로 넘어진다
func melee_slam() -> void:
	var m := melee()
	if not m.has("slam"):
		return
	var r: float = m.slam * (1.0 + share("wide"))
	var at := Vector2(player.x + player.face * 26.0, player.d)
	shake(13.0)
	freeze = maxf(freeze, 0.07)
	Sfx.play("stomp")
	Sfx.play("explode", 0.6)
	fx.split_ground(Vector2(at.x, Data.GROUND + at.y), r)
	for z: Zombie in zombies.duplicate():
		if z.dead or z.y < Data.GROUND - 50.0 or floor_dist(at, z.x, z.d) > r + z.w / 2.0:
			continue
		var dir := 1 if z.x >= player.x else -1
		if z.can_fall():
			fx.heave(Vector2(z.x - dir * 4.0, Data.GROUND + z.d + 1.0), 0.0, 13.0, dir)
			z.topple(dir)
		damage_zombie(z, m.dmg * damage_mult() * melee_mult() * 1.5 * first_mult(z) * giant_mult(z), dir * 120.0, z.center(), {"dir": Vector2(dir, -0.8)})
		_melee_kill(z)


## 플라즈마 방패가 at에서 오는 것을 막는가
func warded(at: Vector2) -> bool:
	if not player.warding(self):
		return false
	var v := at - player.pivot()
	return absf(Vector2.from_angle(player.stab()).angle_to(v)) <= Data.WARD_ANGLE


func _ward(at: Vector2, dmg: float) -> void:
	if melee().has("burst"):
		var was := ward_grade()
		ward_pool = minf(1.0, ward_pool + dmg / (max_hp() * Data.WARD_FULL))
		if ward_grade() > was:
			player.lit = 0.14
			Sfx.play("ready", 1.0 if ward_grade() == 2 else 0.6)
	if ward_t <= 0.0:
		Sfx.play("tesla", 0.45)
		Sfx.play("clank", 0.5)
	ward_t = 0.3
	ward_y = clampf((at - player.pivot()).rotated(-player.stab()).y * player.face, -24.0, 28.0)
	var hit := player.pivot() + (at - player.pivot()).limit_length(30.0)
	for i in 6:
		fx.part(hit, Vector2.from_angle(randf() * TAU) * randf_range(30, 120), Color("a8ecff"), randf_range(1, 2), 0.3)


func ward_grade() -> int:
	return 2 if ward_pool >= 1.0 else 1 if ward_pool >= 0.5 else 0


## 플라즈마 방패가 모은 것을 터뜨린다. 둘레의 적이 배트에 맞은 것처럼 바깥으로 날아간다
func ward_burst() -> void:
	var k := ward_grade()
	var r: float = Data.BURST_REACH[k] * (1.0 + share("wide"))
	var at := Vector2(player.x + player.face * 6.0, player.d)
	ward_pool = 0.0
	fx.shockwave(Vector2(at.x, Data.GROUND + at.y), k, r / float(Data.BURST_REACH[k]))
	shake([6.0, 10.0, 15.0][k])
	freeze = maxf(freeze, [0.04, 0.07, 0.11][k])
	Sfx.play("shockwave", [0.65, 0.85, 1.0][k])
	for z: Zombie in zombies.duplicate():
		if z.dead or floor_dist(at, z.x, z.d) > r + z.w / 2.0:
			continue
		var dir := 1 if z.x >= player.x else -1
		if not z.is_boss():
			z.fling(dir * Data.BURST_FLING[k])
		damage_zombie(z, float(melee().burst) * Data.BURST_DMG[k] * damage_mult() * melee_mult() * first_mult(z) * giant_mult(z), dir * 160.0, z.center(), {"dir": Vector2(dir, -0.6)})
		_melee_kill(z)
	acids = acids.filter(func(a): return acid_at(a).distance_to(player.pivot()) > r)
	for s in spits:
		if s.p.distance_to(player.pivot()) < r:
			s.gone = true


## 휠윈드의 날이 side 쪽을 지나간다
func whirl(best: float, side: int) -> void:
	var m := melee().merged({"around": true, "hits": 99, "wide": 26.0, "style": "swing", "knock": 260.0, "spin": true, "side": side}, true)
	if melee_sweep(m, player, best):
		shake(3.0)
		for z: Zombie in swept.slice(0, 6):  # 피는 날이 도는 쪽으로 뿌려진다
			for i in 7:
				fx.part(z.center() + Vector2(side * -4.0, randf_range(-6, 6)), Vector2(side * randf_range(-40, 90), randf_range(-60, 60) + 60.0), [Color("c81c24"), Color("8a0c14"), Color("e8483c")][i % 3], [1.0, 2.0][i % 2], randf_range(0.25, 0.5), {"grav": 420.0})


func _melee_kill(z: Zombie) -> void:
	if z.dead:
		kill_heal(perk_n("blade"))
		rampage_t = Data.RAMPAGE_TIME
		next_cut = true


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
func _stabbed(reach: float, who: RefCounted) -> Array:
	var dir := Vector2.from_angle(who.stab())
	var from := grip(who) - dir * 8.0
	var to := from + dir * reach
	var out := []
	for z in zombies:
		if not z.dead:
			var h := z.hit(from, to, 2.0)
			if not h.is_empty():
				out.append([z, h[0], "head" if h[1] == "arms" else h[1], from.lerp(to, h[0])])
	out.sort_custom(func(a, b): return a[1] < b[1])
	return out


## 겨눈 쪽에서 위아래로 80도 안에 몸의 어딘가가 걸리는가
func _in_arc(who: RefCounted, z: Zombie) -> bool:
	var from: Vector2 = who.pivot()
	var dir := Vector2.from_angle(who.stab())
	for r: Rect2 in z.parts():
		var v := from.clamp(r.position, r.end) - from
		if v.length() < 16.0 or absf(dir.angle_to(v)) < 1.4:
			return true
	return false


## 칼이나 방패가 닿은 자리: 뻗은 끝에서 가장 가까운 몸
func _pricked(z: Zombie, who: RefCounted, reach: float) -> Vector2:
	var tip := grip(who) + Vector2.from_angle(who.stab()) * reach
	var best := z.center()
	for r: Rect2 in z.parts():
		var at := tip.clamp(r.position, r.end)
		if at.distance_squared_to(tip) < best.distance_squared_to(tip):
			best = at
	return best


## who(주인공이나 생존자)가 앞에 있는 적을 친다. 맞은 적이 있으면 true
func melee_sweep(m: Dictionary, who: RefCounted, power: float) -> bool:
	var saw: bool = m.style == "saw"
	var mine: bool = who == player
	var reach := melee_reach(m) if mine else float(m.reach)
	var wide: float = m.wide * (1.0 + share("wide") if mine else 1.0)
	if mine:
		swept.clear()
		power *= melee_mult() * (1.0 + share("rollshot") if player.rolled_t > 0.0 else 1.0) * (1.5 if next_cut and synergy("slaughter") else 1.0)
		next_cut = false
	Sfx.play("saw" if saw else "swing", 1.0 if who == player else 0.5)
	if mine and melee_id == "shield":  # 디딘 발과 방패 밑에서 이는 먼지
		var foot: float = who.y + who.d
		for i in 9:
			fx.part(Vector2(who.x + who.face * randf_range(-12.0, 30.0), foot - 1.0), Vector2(who.face * randf_range(-30.0, 90.0), randf_range(-42.0, -8.0)), Color(0.56, 0.52, 0.5, 0.65), randf_range(2.0, 4.0), randf_range(0.25, 0.5), {"grav": 30.0, "drag": 2.0})
	var near: Array[Zombie] = []
	var stabs := {}  # 창에 맞은 적 -> 맞은 자리
	if m.style == "spear":
		for h in _stabbed(reach, who):
			near.append(h[0])
			stabs[h[0]] = h[3]
	for z in zombies:
		if m.style == "spear":
			break
		var d: float = (z.x - who.x) * who.face
		if not z.dead and d >= (-reach if m.has("around") else -10.0 - 18.0 * absf(sin(who.stab()))) and d <= reach + z.w / 2.0 and absf(z.y - who.y) <= 80.0 and absf(z.d - who.d) <= Data.LANE + wide:
			if m.has("side") and (z.x - who.x) * m.side < 0.0:
				continue
			# 휘두르는 무기는 마우스가 가리키는 쪽에 있는 적만 맞는다
			if m.style == "swing" and not m.has("around") and not _in_arc(who, z):
				continue
			near.append(z)
	if stabs.is_empty():
		near.sort_custom(func(a, b): return absf(a.x - who.x) < absf(b.x - who.x))
	for z: Zombie in near.slice(0, m.hits):
		var dmg: float = m.dmg * damage_mult() * power * (first_mult(z) * giant_mult(z) if mine else 1.0)
		var out: float = signf(z.x - who.x) if m.has("spin") else float(who.face)
		if z.down > 0.0:
			dmg *= (1.0 + 2.0 * perk("stomp")) * float(m.get("down", 1.0))
		if z.armored() and not m.has("armor"):
			dmg *= 0.3
		damage_zombie(z, dmg, out * m.knock, stabs[z] if stabs.has(z) else _pricked(z, who, reach) if m.style == "thrust" else z.center(), {"dir": Vector2(who.face, -0.4).normalized(), "soft": saw, "how": "stab" if m.style in ["thrust", "spear"] else "blunt" if m.knock >= 200.0 else "blade"})
		if mine:
			swept.append(z)
			fx.marks.cut(melee_id, z.dead)
			if saw:
				z.jolt_t = 0.12
				fx.sawed(_pricked(z, who, reach * 0.8), Vector2.from_angle(who.stab()), z.armored(), melee_id == "saw2")
			if melee_id == "shield":
				var edge := Vector2(z.x - who.face * z.w * 0.35, clampf(z.center().y, who.pivot().y - 14.0, who.pivot().y + 22.0))
				fx.clash(edge, who.face)
				freeze = maxf(freeze, 0.06)
			hud.mark_hit(false, z.dead)
			_melee_kill(z)
		if m.has("around") and not m.has("spin") and not z.dead and not z.is_boss() and not z.big() and z.type != "bird" and z.down <= 0.0:
			z.topple(who.face)
		# 맞은 놈은 하던 공격이 끊긴다
		if not z.is_boss() and z.state == "windup":
			z.set_state("walk", 0.0)
			z.cooldown = maxf(z.cooldown, 0.4)
	return near.size() > 0


func add_bullet(from: Vector2, angle: float, w: Dictionary, dmg: float, opt := {}) -> void:
	bullets.append({"p": from, "o": from, "from": from, "stop": opt.get("stop", 99999.0), "v": Vector2.from_angle(angle) * float(w.speed),
		"dmg": dmg, "blast": float(w.get("blast", 0.0)), "knock": float(w.knock), "life": float(w.life), "span": float(w.life),
		"pierce": int(w.pierce) + (0 if opt.has("bounced") or w.has("arrow") else int(perk("pierce"))),
		"hit": opt.get("skip", []), "bounced": opt.has("bounced"), "turret": opt.has("turret"), "last": opt.has("last"),
		"arrow": w.has("arrow") or w.has("piercing"), "flame": w.has("flame")})
	if opt.has("crit"):
		bullets[-1].crit = true
	if w.has("arrow"):  # 화살은 빔류다. 속성, 도탄, 관통탄, 마지막 탄환, 조합이 안 붙는다
		bullets[-1].shaft = true
	for k in ["fall", "arc", "burst", "blue", "piercing", "armor_stop", "fling", "home", "ice", "sink", "bolt", "nail"]:
		if w.has(k):
			bullets[-1][k] = w[k]
	bullets[-1].round = int(Data.TRACERS.get(w.get("base", ""), 0))
	if w.has("slug"):
		bullets[-1].pellet = true


## 화살이 떨어질 바닥 높이(화면 y). 겨눈 적이나 바닥의 깊이를 따른다
func arrow_floor() -> float:
	return Data.GROUND + (maxf(player.d, hover.d) if hover != null else clampf(maxf(player.d, input.aim.y - Data.GROUND), 0.0, Data.DEPTH))


## 화살이 날아갈 길. 처음 맞는 적이나 바닥에서 끝난다
func arrow_path(from: Vector2, angle: float, w: Dictionary) -> PackedVector2Array:
	var out := PackedVector2Array([from])
	var v := Vector2.from_angle(angle) * float(w.speed)
	var bottom := arrow_floor()
	var p := from
	for i in int(float(w.life) * 60.0):
		v.y += float(w.sink) / 60.0
		var next := p + v / 60.0
		if next.y >= bottom:
			out.append(p.lerp(next, clampf((bottom - p.y) / maxf(0.001, next.y - p.y), 0.0, 1.0)))
			break
		var near := 2.0
		for z in zombies:
			if not z.dead:
				var h := z.hit(p, next, 1.5)
				if not h.is_empty():
					near = minf(near, h[0])
		if near <= 1.0:
			out.append(p.lerp(next, near))
			break
		p = next
		out.append(p)
		if p.x < Data.WALL_X or p.x > cam_x + 340.0:
			break
	return out


## 떨어지는 만큼 위로 겨눠 at을 맞히는 각도
static func lob_angle(from: Vector2, at: Vector2, w: Dictionary) -> float:
	var time := from.distance_to(at) / float(w.speed)
	return (at - Vector2(0, 0.5 * float(w.get("sink", 0.0)) * time * time) - from).angle()


## from에서 쏜 줄이 바닥이나 화면 끝에 닿는 곳
func ray_end(from: Vector2, angle: float) -> Vector2:
	var to := from + Vector2.from_angle(angle) * 640.0
	var floor_end := Data.GROUND + Data.DEPTH + 6.0
	if to.y > floor_end:
		to = from.lerp(to, clampf((floor_end - from.y) / (to.y - from.y), 0.0, 1.0))
	return to


## 레이저는 한 줄에 있는 놈을 전부 지진다
func fire_laser(from: Vector2, angle: float, w: Dictionary, dmg: float, ally := false, crit := false) -> void:
	var dir := Vector2.from_angle(angle)
	var to := ray_end(from, angle)
	var b := {"dmg": dmg, "v": dir * float(w.speed), "knock": float(w.knock), "blast": 0.0, "bounced": false,
		"turret": ally, "last": false, "arrow": false, "flame": false, "beam": true, "from": from}
	if crit:
		b.crit = true
	var seared := 0
	for z: Zombie in zombies.duplicate():
		if not z.dead:
			var h := z.hit(from, to, w.get("beam", 6.0) / 2.0)
			if not h.is_empty():
				if seared < 5:
					seared += 1
					fx.sear(from.lerp(to, h[0]), dir, w.has("beam"), z.armored())
				_bullet_hit(b, z, from.lerp(to, h[0]), "head" if h[1] == "arms" else h[1])
	from += dir * float(w.len)
	fx.ray("ally" if ally else "hero", from, to, w, 0.0 if ally else player.heat)
	if event == "dark":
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


## 유도 미사일: 얼어서 느려진 적 중 체력이 가장 높은 적, 없으면 조준점에 가장 가까운 적을 따라간다
func _home(b: Dictionary, dt: float) -> void:
	if b.home == null or b.home.dead:
		b.home = null
		for z in zombies:
			if not z.dead and z.entered and (b.home == null or _home_rank(z) > _home_rank(b.home)):
				b.home = z
		if b.home == null:
			b.home = null
			return
	var want: float = (b.home.center() - b.p).angle()
	b.v = b.v.rotated(clampf(wrapf(want - b.v.angle(), -PI, PI), -5.0 * dt, 5.0 * dt))
	b.stop = 99999.0


func _home_rank(z: Zombie) -> float:
	var iced := pools.any(func(p): return p.has("ice") and floor_dist(p.at, z.x, z.d) < p.r + z.w / 2.0)
	return 100000.0 + z.hp if iced or z.ice_t > 0.0 else -z.center().distance_to(input.aim)


func _bullets(dt: float) -> void:
	var keep: Array[Dictionary] = []
	var floor_end := Data.GROUND + Data.DEPTH + 6.0
	for b: Dictionary in bullets.duplicate():
		if b.has("home"):
			_home(b, dt)
		if b.has("shell"):
			b.v.y += 520.0 * dt
		if b.has("sink"):
			b.v.y += b.sink * dt
		if b.has("bolt"):  # 번개는 날아가지 않고 그 자리에서 끝까지 닿는다
			b.v = b.v.normalized() * float(b.span) * 1300.0 / dt
			b.life = 0.0
		if b.has("slash"):
			_scrape(b, dt)
		var a: Vector2 = b.p
		var e: Vector2 = a + b.v * dt
		if b.has("slash"):
			fx.slash_trail(b)
		var alive := true
		var bottom: float = b.get("floor", floor_end)
		if e.y >= bottom:
			var k := (bottom - a.y) / maxf(0.001, e.y - a.y)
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
			var hit := z.hit(a, e, 14.0 * b.slash if b.has("slash") else 1.5)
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
			if h[2] == "arms" and not b.has("slash") and not b.arrow and not b.has("armor_stop") and not b.flame:
				hurt_arms(z, b.dmg * (Data.falloff(b, b.from.distance_to(a.lerp(e, h[0]))) if b.has("fall") else 1.0), a.lerp(e, h[0]), b.v, not b.turret)
			else:
				if h[2] == "arms" and not b.flame and not b.has("slash"):  # 꿰뚫는 탄은 팔을 지나 머리에 박힌다
					hurt_arms(z, b.dmg, a.lerp(e, h[0]), b.v, false)
				_bullet_hit(b, z, a.lerp(e, h[0]), "head" if h[2] == "arms" else h[2])
			if z.heavy() and b.has("armor_stop") and b.hit.is_empty() or z.heavy() and b.get("armor_stop", 1) == 0:
				if not synergy("sabot"):  # 저격총은 중갑에서 멈추고, 대물 저격총은 첫 대상이 중갑일 때만 약해진다
					b.pierce = mini(b.pierce, int(b.armor_stop))
			if b.pierce <= 0:
				e = a.lerp(e, h[0])
				stopped = true
				if b.has("burst"):
					_burst(b, Vector2(e.x, z.d))
				break
			if b.has("shaft") or not (z.heavy() and synergy("sabot")):
				b.pierce -= 1
			b.hit = b.hit + [z]
			if synergy("train") and not b.has("shaft"):
				b.dmg *= 1.3
		if b.has("bolt"):
			zap(a, e, b.bolt)
			if stopped or not alive:
				fx.zap_end(e)
		if stopped:
			continue
		if b.flame and (not alive or b.life - dt <= 0.0):
			continue
		if not alive:
			if b.blast > 0.0:
				explode(Vector2(e.x, blast_d), b.blast, b.dmg, 0.0, {} if b.has("shell") else {"rocket": true})
				if b.has("ice"):
					pools.append({"at": Vector2(e.x, blast_d), "t": Data.ICE_TIME, "r": 78.0, "ice": true})
					fx.frost(Vector2(e.x, blast_d), 78.0)
			elif b.has("burst"):
				_burst(b, Vector2(e.x, blast_d))
				fx.stick(e, b.v.angle(), false)
			elif b.has("sink"):
				fx.stick(e, b.v.angle(), false)
			elif b.has("nail"):
				fx.spark(e)
				fx.stick(e, b.v.angle(), false, b.nail)
			else:
				fx.spark(e)
				fx.marks.hit_floor(e, b.v)
			continue
		if b.has("sink") and e.x < Data.WALL_X:
			if b.has("burst"):
				_burst(b, Vector2(Data.WALL_X, clampf(e.y - Data.GROUND, 0.0, Data.DEPTH)))
			fx.stick(Vector2(Data.WALL_X, e.y), b.v.angle(), true)
			continue
		b.o = a
		b.p = e
		b.life -= dt
		if b.life <= 0.0 and alive and not b.flame and not b.has("slash") and not b.has("bolt") and b.blast <= 0.0:
			fx.spent(e, b.v)
		if b.life > 0.0 and e.x > Data.WALL_X - 6.0 and e.x < Data.WORLD_W + 60.0:
			keep.append(b)
	# 맞는 도중 새로 생긴 총알(도탄)도 남긴다
	for b in bullets:
		if b.get("fresh", false):
			b.erase("fresh")
			keep.append(b)
	bullets = keep


## 탄두 화살이 박힌 자리에서 터지고, 바닥에 작은 불이 남는다
func _burst(b: Dictionary, at: Vector2) -> void:
	explode(at, b.burst, b.dmg * 0.6)
	pools.append({"at": at, "t": 2.6, "all": 2.6, "r": 26.0, "dps": b.dmg * 0.12})
	for z in zombies:
		if not z.dead and floor_dist(at, z.x, z.d) < b.burst + z.w / 2.0:
			z.ignite(3.0, b.dmg * 0.12)


func _bullet_hit(b: Dictionary, z: Zombie, at: Vector2, part: String) -> void:
	if b.has("slash"):  # 검기도 근접 공격이라 부위를 안 가린다
		part = "body"
	if b.flame and z.fireproof() and not b.has("blue"):  # 소방관에게는 불이 안 통한다
		fx.no_burn(z, at)
		return
	var dmg: float = b.dmg * (Data.falloff(b, b.from.distance_to(at)) if b.has("fall") else 1.0)
	if b.has("blue") and z.fireproof():
		dmg *= Data.HALF_BURN
	var armored: bool = z.armored() and not b.arrow
	var head := part == "head" and not armored
	var mine: bool = not b.turret  # 포탑과 동료의 총알에는 스킬이 안 붙는다
	var direct: bool = mine and not b.has("arced")  # 옮겨붙은 전기는 피해만 준다
	if mine:
		dmg *= first_mult(z) * giant_mult(z)
	if direct:
		var dist: float = b.get("from", at).distance_to(at)
		dmg *= (1.0 + share("near") if dist < Data.NEAR_DIST else 1.0 + share("far") if dist > Data.FAR_DIST else 1.0) * _focus_mult(z)
	var chance := crit_chance() * (2.0 if head and mine and not b.has("shaft") and (b.has("zap") or not b.has("beam")) and synergy("keen") else 1.0)
	var crit: bool = randf() < chance or b.has("crit") or (b.bounced and mine and synergy("pinball"))
	if crit:
		dmg *= crit_mult()
	var through := armored and mine and perk("ap") > 0.0
	if armored and part != "legs":
		dmg *= (1.0 if synergy("sabot") else share("ap")) if through else Data.ARMOR_MULT
	elif head:
		dmg *= Data.HEAD_MULT * (1.0 + share("aimed") if mine else 1.0)
	elif part == "legs":
		hurt_legs(z, dmg * (1.0 + 0.5 * perk("legs")), signf(b.v.x), true)
		dmg *= Data.LEGS_MULT * (1.0 + 0.5 * perk("legs"))
	elif z.down > 0.0:
		dmg *= Data.DOWN_MULT
	var raw: bool = b.flame or b.has("shaft") or b.has("beam") and not b.has("zap")  # 빔류와 화살에는 속성이 안 붙는다
	var arc_all := z.chill_t > 0.0 and synergy("conduct")
	if direct and not raw:
		_afflict(z, dmg, at)
		if not b.has("beam"):
			fx.element(z, at, b.v.angle())
	var fire := 0.0 if b.turret or raw else perk("fire")
	var fire_dps := Data.FIRE_DPS * fire * Data.hp_mult(night)
	if b.has("burst"):
		z.ignite(3.0, maxf(b.dmg * 0.12, fire_dps))
	if b.flame:
		z.ignite(3.0, b.dmg * 3.0 * b.get("blue", 1.0), b.has("blue"))
	elif fire > 0.0:
		z.ignite(Data.FIRE_TIME, fire_dps)
	if z.burn > 0.0:
		Status.touch(z, "fire", at)
	if b.has("big"):
		fx.thump(at, b.v.angle())
	if b.has("nail"):
		if z.nails.size() > 2:
			z.nails.pop_front()
		z.nails.append([at - Vector2(z.x, z.y + z.d) + b.v.normalized() * 9.0, b.v.angle(), b.nail > 1])
	damage_zombie(z, dmg, signf(b.v.x) * b.knock * (1.0 + share("shove") if direct else 1.0), at, {"head": head, "part": part, "crit": crit,
		"block": armored and part != "legs" and not through, "dir": b.v.normalized(), "soft": b.has("beam") or b.flame}.merged({"flame": true} if b.flame else {}).merged({"how": "zap"} if b.has("arc") or b.has("zap") or b.has("arced") else {}).merged({"fling": {"n": 1, "dmg": b.dmg * 0.5}} if b.has("fling") else {}).merged({"ap": true} if mine and perk("ap") > 0.0 else {}))
	if mine:
		hud.mark_hit(head, z.dead)
	if head and not b.turret:
		_refund()
	if b.has("arc") or b.has("zap"):
		z.zap_t = 0.28
	if b.has("arc"):
		_arc(b, z, at)
	elif direct and not raw and perk("shock") > 0.0 and (arc_all or randf() < share("shock")):
		var spark := b.duplicate()
		spark.arc = 2
		spark.dmg *= 0.6
		z.zap_t = 0.28
		_arc(spark, z, at)
	if z.dead and b.last and synergy("reaper") and player.reload_t > 0.0:
		player.ammo[player.weapon] = mag_size(player.weapon)
		player.reload_t = 0.0
		Sfx.play("ready")
	if not b.bounced and not b.turret and not b.flame and not b.has("shaft") and not b.has("beam") and randf() < 0.25 * perk("bounce"):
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


## 얼굴을 가린 팔이 대신 맞는다. 몸은 안 다치지만 많이 맞은 팔은 떨어져 나간다
func hurt_arms(z: Zombie, dmg: float, at: Vector2, v: Vector2, mine: bool) -> void:
	if z.dead or z.arms <= 0:
		return
	var crit := mine and randf() < crit_chance()
	dmg *= (crit_mult() if crit else 1.0) * (first_mult(z) * giant_mult(z) if mine else 1.0)
	z.arm_dmg += dmg
	if z.flash_wait <= 0.0:
		z.flash_wait = 0.17
		z.flash = 0.05
	fx.blood(at, v.normalized(), 4, z.d)
	fx.number(at, dmg, crit, false, false, false, z.get_instance_id())
	Sfx.play("hit", 0.7)
	if mine:
		hud.mark_hit(false, false)
	if z.arm_dmg >= z.max_hp * Data.ARM_SHARE:
		z.arm_dmg = 0.0
		if z.arms == 2:
			fx.drop(z, v)  # 무기를 쥔 팔이 먼저 떨어진다
		z.arms -= 1
		fx.sever(z, at, v)
		Sfx.play("head", 0.9)


## 총알에 맞은 적에게 붙는 냉각, 맹독, 출혈
func _afflict(z: Zombie, dmg: float, at := Vector2.INF) -> void:
	at = z.center() if at == Vector2.INF else at
	if perk("cold") > 0.0:
		if z.chill_t > 0.0 and synergy("ice") and z.can_fall() and time_played - z.slipped > 5.0:
			z.slipped = time_played
			z.topple(1 if z.x >= player.x else -1)
		z.chill_t = Data.CHILL_TIME
		Status.touch(z, "cold", at)
		z.chill = share("cold") * (0.4 if z.is_boss() else 1.0)
	if perk("poison") > 0.0:
		z.poison_t = Data.POISON_TIME
		Status.touch(z, "poison", at)
	if perk("bleed") > 0.0:
		z.bleed += dmg * share("bleed")
		z.bleed_t = Data.BLEED_TIME
		Status.touch(z, "bleed", at)


## 다리에 피해가 쌓이면 넘어진다. 총에 맞아 넘어지면(shot) 앞으로 엎어져 기어 온다. 보스, 거인, 군체는 다리를 맞아도 그대로 걸어온다.
func hurt_legs(z: Zombie, dmg: float, dir: float, shot := false) -> void:
	if z.is_boss() or z.big() or z.type == "bird" or z.down > 0.0 or z.crawl or z.type in ["bomber", "dog", "monkey"] and not z.can_fall():
		return
	z.leg_dmg += dmg
	if z.leg_dmg >= z.max_hp * Data.LEG_SHARE:
		if shot and z.can_crawl():
			fx.drop(z)
			z.cripple()
		else:
			z.topple(1 if dir >= 0.0 else -1)
		fx.dust(Vector2(z.x, z.y + z.d), 8)
		Sfx.play("stomp", 0.35)


func damage_zombie(z: Zombie, dmg: float, knock: float, at: Vector2, opt := {}) -> void:
	if z.dead or z.immune():
		return
	if z == marked:
		dmg *= Data.MARK_MULT
	if armor_grades and not opt.has("ap"):  # 철갑탄은 방어구를 무시한다
		dmg *= 1.0 - z.grade_cut()
	if z.poison_t > 0.0:
		dmg *= 1.0 + share("poison")
	if z.ice_t > 0.0:
		dmg *= 1.0 + z.brittle
	if z.burn > 0.0 and synergy("blaze"):
		dmg *= 1.3
	if z.opened < 0.0:
		z.opened = time_played
	if z.bar_t <= 0.0:
		z.bar_lost = z.hp
	z.hp -= dmg
	z.bar_t = Bars.SHOW
	if z.hp < z.max_hp * Data.EXEC_BELOW[int(perk("exec"))] and not z.is_boss():
		z.hp = 0.0
	if opt.has("fling") and z.hp < z.max_hp * Data.FLING_LINE and not z.is_boss():
		z.hp = 0.0
	if z.type == "final" and z.stage < 3:
		var line := z.max_hp * (3 - z.stage) / 3.0
		if z.hp <= line:
			z.hp = line
			z.morph(self)
			return
	if z.type == "final" and z.stage == 1 and not opt.has("dot"):
		z.press(dmg, time_played)
	z.shove(dmg, knock)
	if not opt.has("quiet"):
		if not opt.has("dot"):
			if not opt.get("block", false):
				z.flinch(dmg, opt.get("head", false))
			if z.flash_wait <= 0.0:  # 연사에 맞는 동안 내내 하얗게 떠 있지 않게 한다
				z.flash_wait = 0.02 if opt.has("flame") else 0.17
				z.flash = 0.0 if opt.has("flame") else 0.02 if opt.get("soft", false) else 0.07  # 계속 지지는 무기는 덜 번쩍이고, 불은 불꽃이 대신한다
			if opt.get("block", false):
				fx.spark(at)
				Sfx.play("clank", 0.8)
			else:
				fx.bleed(z, at, opt.get("dir", Vector2.UP), opt.get("head", false), dmg)
				Sfx.play("head" if opt.get("head", false) else "hit", 0.8)
		fx.number(at, dmg, opt.get("crit", false), opt.get("head", false), opt.has("dot"), opt.get("block", false), z.get_instance_id())
	if z.hp <= 0.0:
		kill_zombie(z, opt)
	elif opt.get("head", false):
		z.raise_guard()


func kill_zombie(z: Zombie, opt := {}) -> void:
	if z.dead:
		return
	z.dead = true
	var c := z.center()
	var fused: bool = opt.has("fuse")
	if not fused:
		kills += 1
		Bestiary.note(z)
		streak += 1
		hunt_n += 1
		hunt_t = Data.HUNT_TIME
		# 1달러가 안 되는 몫은 모아 두었다가 다음에 준다
		cash_left += (float(z.info.cash) + z.bonus) * income_mult() * (1.0 + streak_bonus()) * (2.0 if event == "blood" else 1.0)
		var cash := int(cash_left + 0.0001)
		cash_left -= cash
		hunger = 0.0
		if curses.has("flesh"):
			kill_heal(2.0)
			pact.feed(z.center())
		_drop_cash(z, cash, 8 if z.is_boss() else 1)
		if perk("leech") > 0:
			kill_heal(4.0 if synergy("vampire") and opt.get("crit", false) else perk("leech"))
	if z.loot > 0:  # 훔쳐 간 달러를 그대로 떨군다
		_drop_cash(z, z.loot, 1)
	if z.bomb:  # 쥐고 있던 수류탄이 떨어져 아래의 좀비들이 맞는다
		drop_grenade(z, Vector2(z.x, z.d), false)
	fx.drop(z)
	fx.gore(z, opt)
	if opt.has("fling") and not z.is_boss():
		flyers.append({"id": z.sheet(), "row": z.row(), "x": z.x, "from": z.x, "d": z.d, "face": 1 if z.x >= player.x else -1, "t": 0.0, "n": opt.fling.n, "dmg": opt.fling.dmg, "low": z.crawl})
	elif z.type == "fused":
		fx.unravel(z, opt)
		Sfx.play("burst", 0.7)
	elif z.type != "bomber":
		fx.corpse(z, opt)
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
		# 부푸는 중에 머리나 다리를 맞아 죽으면 바람이 빠지고, 몸통을 맞으면 그 자리에서 크게 터진다
		var weak: bool = z.fuse > 0.0 and opt.get("part", "body") != "body"
		var full := fused or z.fuse > 0.0 and not weak
		explode(Vector2(z.x, z.d), 38.0 if weak else Data.BURST_RADIUS if full else 56.0, (18.0 if weak else 60.0 if full else 45.0) * Data.hp_mult(night),
			z.dmg * (0.25 if weak else 1.0 if full else 0.6), {"gore": true})
	elif not opt.has("chain") or randf() < 0.5:
		var inferno := synergy("inferno") and z.burn > 0.0
		if inferno or randf() < 0.18 * perk("boom"):
			explode(Vector2(z.x, z.d), 52.0 + 8.0 * perk("boom"), 28.0 * (1.0 + 0.4 * perk("boom")) * Data.hp_mult(night), 0.0)


## at은 바닥 위치(x, 깊이). player_dmg가 0이면 플레이어는 안 다친다
func explode(at: Vector2, radius: float, dmg: float, player_dmg := 0.0, extra := {}) -> void:
	if extra.has("gore"):
		fx.burst(at, radius)
		Sfx.play("burst", 0.6 + radius / 175.0)
	elif not extra.has("rocket"):
		fx.fireball(at, radius)
		Sfx.play("explode", 0.7 if radius < 68.0 else 0.8)
	else:
		fx.explosion(Vector2(at.x, Data.GROUND + at.y - 10.0), radius, at.y)
		Sfx.play("explode", 0.8)
	shake(radius * 0.12)
	freeze = maxf(freeze, 0.035)
	fx.blow(at, radius)
	for z: Zombie in zombies.duplicate():
		if z.dead:
			continue
		var d := maxf(0.0, floor_dist(at, z.x, z.d) - z.w / 2.0)
		if d < radius:
			var dir := 1.0 if z.x >= at.x else -1.0
			var hit := dmg * (1.0 - 0.5 * d / radius) * giant_mult(z)
			if z.lured and synergy("bait"):
				hit *= 2.0
			if z.armored():
				hit *= Data.ARMOR_BLAST
			hurt_legs(z, hit, dir)
			damage_zombie(z, hit, dir * 240.0, z.center(),
				{"chain": true, "boom": true, "dir": Vector2(dir, -0.6).normalized()}.merged(extra))
	if player_dmg > 0.0:
		for b: Dictionary in bars.duplicate():
			if floor_dist(at, b.x, b.d) < radius:
				hurt_barricade(player_dmg, b)
	if player_dmg > 0.0 and pet != null and floor_dist(at, pet.x, pet.d) < radius:
		pet.hurt(player_dmg, at.x, self)
	if player_dmg > 0.0 and floor_dist(at, player.x, player.d) < radius:
		hurt_player(player_dmg, at.x)


## 바닥 위의 거리. 깊이는 화면에서 눌려 보이니 늘려서 잰다.
static func floor_dist(at: Vector2, x: float, d: float) -> float:
	return Vector2(x - at.x, (d - at.y) * 1.5).length()


## above: 머리 위에서 떨어진 것. 방패를 위로 들어야 막는다
func hurt_player(dmg: float, from_x: float, by: Zombie = null, above := false) -> void:
	if player.iframe > 0.0 or phase != "fight":
		if player.roll_safe > 0.0:  # 굴러서 피했다
			dodge_t = 0.09
		return
	var source: Vector2 = by.center() if by != null else Vector2(from_x, player.pivot().y)
	if above:
		source = player.pivot() + Vector2(0, -30)
	if warded(source):
		_ward(source, dmg)
		return
	if player.spin_t > 0.0 and by != null:  # 휠윈드를 도는 동안엔 아무도 못 붙는다
		by.shove(by.max_hp * 0.3, signf(by.x - player.x) * 200.0)
		Sfx.play("clank", 0.6)
		return
	if guard > 0:
		guard -= 1
		player.iframe = Data.PLAYER.hurt_iframe
		fx.shatter(player, Data.GUARD_COLORS[mini(guard, 3)])
		guard_hit = 1.0
		Sfx.play("shield")
		return
	safe_t = 0.0
	if streak >= 15:
		hud.toast("연속 처치 %d에서 끊김" % streak)
	streak = 0
	if player.melee_out and melee().has("block") and not melee().has("ward") and (from_x - player.x) * player.face >= 0.0:
		dmg *= 1.0 - float(melee().block)
		Sfx.play("clank")
	if by != null and not by.dead and perk("thorns") > 0.0:
		damage_zombie(by, dmg * share("thorns"), signf(by.x - player.x) * 60.0, by.center(), {"dir": Vector2(signf(by.x - player.x), -0.4)})
	if synergy("retort"):
		for z in zombies:
			if not z.dead and z.can_fall() and floor_dist(Vector2(player.x, player.d), z.x, z.d) < 90.0:
				z.topple(1 if z.x >= player.x else -1)
	dmg *= taken_mult()
	if lab != null and lab.god:
		dmg = 0.0
	player.hp -= dmg
	if gear.has("medkit") and player.hp > 0.0 and player.hp < max_hp() * Data.KIT_BELOW:
		gear.erase("medkit")
		heal(max_hp() * Data.KIT_HEAL)
		hud.toast("구급상자를 썼다")
		fx.mend(player)
		Sfx.play("buy")
	player.iframe = Data.PLAYER.hurt_iframe
	player.flash = 0.12
	player.push += (1.0 if player.x >= from_x else -1.0) * 130.0
	shake(5.0)
	freeze = maxf(freeze, 0.05)
	hud.hurt = 1.0
	Sfx.groan(dmg / max_hp())
	fx.blood(player.pivot(), Vector2(signf(player.x - from_x), -0.5), 8, player.d)
	if curses.has("blood"):
		pact.crack(player)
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
		phase_t = Data.DYING
		shake(12.0)
		fx.gore_player(player)
		Sfx.play("lose", 1.0, 0.0)


func heal(n: float) -> void:
	player.hp = minf(max_hp(), player.hp + n)


## 처치해서 얻는 회복. 한꺼번에 많이 잡아도 1초에 차는 양에 한도가 있다
func kill_heal(n: float) -> void:
	n = minf(n, heal_room)
	heal_room -= n
	heal(n)


func _traps(dt: float) -> void:
	for b in bars:
		b.flash = maxf(0.0, b.flash - dt)
	mag_cd = maxf(0.0, mag_cd - dt)
	for m in mines.duplicate():
		m.t = m.get("t", 0.0) + dt
		if m.has("press"):
			m.press -= dt
			if m.press <= 0.0:
				mines.erase(m)
				fx.erupt(Vector2(m.x, m.d))
				explode(Vector2(m.x, m.d), 78.0, Data.MINE_DMG * Data.hp_mult(night))
			continue
		for z in zombies:
			if not z.dead and z.type != "bird" and z.y >= Data.GROUND - 4.0 and absf(z.x - m.x) < 14.0 and absf(z.d - m.d) < 16.0:
				m.press = Data.MINE_PRESS
				Sfx.play("ready", 0.7)
				break


func hurt_barricade(dmg: float, b: Dictionary) -> void:
	if b.hp <= 0.0:
		return
	b.hp -= dmg
	b.flash = 0.06
	Sfx.play("stomp", 0.3)
	fx.dust(Vector2(b.x, Data.GROUND + b.d + randf_range(-12, 12)), 3)
	if b.hp <= 0.0:
		bars.erase(b)
		if bars.is_empty():
			hud.toast("바리케이드가 부서졌다")
		shake(3.0)
		for i in 3:
			fx.dust(Vector2(b.x, Data.GROUND + b.d + (i - 1) * 12.0), 8)


## 전술 탄창: 헤드샷이 탄약을 돌려준다. 레이저는 열이 식는다
func _refund() -> void:
	if not gear.has("mag") or mag_cd > 0.0 or randf() >= Data.MAG_CHANCE:
		return
	mag_cd = Data.MAG_WAIT
	var id := player.weapon
	if Data.WEAPONS[id].has("heat"):
		player.heat = maxf(0.0, player.heat - 0.1)
		return
	var full := mag_size(id)
	player.ammo[id] = mini(full, int(player.ammo[id]) + maxi(1, roundi(full * Data.MAG_SHARE)))
	if int(player.ammo[id]) >= full:
		player.reload_t = 0.0
	Sfx.play("ready", 0.6)


## 썬더 캐논을 다 모았을 때: 굵은 번개가 한 줄을 뚫고, 맞은 적마다 옆으로 옮겨붙으며 잠깐 기절시킨다
func storm(from: Vector2, angle: float, w: Dictionary, dmg: float) -> void:
	var dir := Vector2.from_angle(angle)
	var to := ray_end(from, angle)
	var b := {"dmg": dmg, "v": dir * 900.0, "knock": 120.0, "blast": 0.0, "bounced": false, "turret": false, "last": false,
		"arrow": false, "flame": false, "beam": true, "zap": true, "from": from}
	for z: Zombie in zombies.duplicate():
		if z.dead:
			continue
		var h := z.hit(from, to, 8.0)
		if h.is_empty():
			continue
		var at := from.lerp(to, h[0])
		_bullet_hit(b, z, at, h[1])
		fx.zap_end(at, true)
		z.stun(0.5)
		var spark := b.duplicate()
		spark.arc = 2
		spark.dmg = dmg * 0.35
		_arc(spark, z, at)
	from += dir * float(w.len)
	zap(from, to, 1.6, 0.0, 0.38)
	zap(from, to, 2.0, 0.0, 0.34)
	zap(from, to, 5.0, 0.0, 0.32)
	fx.coil(from, angle, 12.0)
	fx.zap_end(to, true)
	if event == "dark":
		fx.light(from, 120.0, Color(0.5, 0.85, 1.0, 1.0), 0.25)
	shake(9.0)
	Sfx.play("tesla", 1.3)
	Sfx.play("explode", 0.5)


## 번개 한 줄기를 그려 둔다. wait: 옮겨붙은 차례만큼 늦게 보인다
func zap(a: Vector2, b: Vector2, wide: float, wait := 0.0, show := 0.13) -> void:
	beams.append({"a": a, "b": b, "life": show + wait, "show": show, "arc": true, "wide": wide, "seed": randi() % 99999})


## 전기가 가까운 적으로 옮겨 다닌다
func _arc(b: Dictionary, z: Zombie, at: Vector2) -> void:
	var done := [z]
	var next := b.duplicate()
	next.erase("arc")
	next.beam = true
	next.arced = true
	next.zap = true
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
		zap(at, best.center(), maxf(1.0, float(b.get("bolt", 2.0)) - 0.5 * (i + 1)), 0.035 * (i + 1))
		at = best.center()
		_bullet_hit(next, best, at, "body")


## 포탑은 주인공 머리 위, 등 쪽에 떠서 조금 늦게 따라온다
func _turret(dt: float) -> void:
	var home := Vector2(player.x - player.face * 15.0, player.y + player.d - (106.0 if player.charge > 0.0 else 88.0))
	turret = home if turret.distance_to(home) > 300.0 else turret.lerp(home, 1.0 - exp(-7.0 * dt))
	turret_flash = maxf(0.0, turret_flash - dt)
	if not gear.has("turret"):
		return
	turret_cd -= dt
	var from := turret + Vector2(0, 11)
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
		turret_flash = 0.09
		fx.casing(from + Vector2(0, -3), 1 if cos(turret_aim) > 0.0 else -1, "drone", Data.GROUND + player.d)
		var tip := from + Vector2.from_angle(turret_aim) * minf(30.0, from.distance_to(best.center()) * 0.5)
		fx.muzzle(tip, turret_aim, 2.0)
		add_bullet(tip, turret_aim,
			{"base": "rifle", "speed": 700.0, "knock": 20.0, "life": 0.5, "pierce": 0},
			Data.TURRET.dmg * ally_mult() * Data.hp_mult(night), {"turret": true, "bounced": true})
		Sfx.play("turret", 0.7)


## 산성 침: 지금 주인공이 선 자리를 노린다
func spit_acid(z: Zombie) -> void:
	acids.append({"from": Vector2(z.x + z.face * 4.0, z.y + z.d - (24.0 if z.crawl else 66.0)), "to": Vector2(player.x, player.d), "t": 0.0, "dmg": z.dmg * 1.4})
	Sfx.play("spit", 0.9)


## 앞으로 뱉는 침. 낮은 포물선을 그리며 빠르게 날아온다
func spit_front(z: Zombie) -> void:
	var from := Vector2(z.x + z.face * 9.0, z.y - (18.0 if z.crawl else 60.0))
	var foe: RefCounted = pet if pet != null and pet.up() and absf(pet.x - z.x) < absf(player.x - z.x) else player
	var time := clampf(absf(foe.x - from.x) / Data.SPIT_SPEED, 0.25, 0.8)
	var v := (Vector2(foe.x, foe.y - 38.0) - from) / time
	v.y -= 0.5 * SPIT_GRAVITY * time
	spits.append({"p": from, "v": v, "d": z.d, "vd": (foe.d - z.d) / time, "t": 0.0, "dmg": z.dmg * 1.1})
	fx.spew(from + Vector2(0, z.d), v)
	Sfx.play("spit", 1.0)


func _spits(dt: float) -> void:
	for s in spits:
		s.t += dt
		s.v.y += SPIT_GRAVITY * dt
		s.p += s.v * dt
		s.d = clampf(s.d + s.vd * dt, 0.0, Data.DEPTH)
		var at := Vector2(s.p.x, s.p.y + s.d)
		if s.p.distance_to(Vector2(player.x, player.y - 34.0)) < 34.0 and warded(at):
			_ward(at, s.dmg)
			s.gone = true
		elif absf(s.p.x - player.x) < 11.0 and absf(s.d - player.d) < Data.LANE and s.p.y > player.y - 62.0 and s.p.y < player.y and player.iframe <= 0.0:
			hurt_player(s.dmg, s.p.x - signf(s.v.x) * 20.0)
			fx.slime_t = 1.4
			s.gone = true
		elif pet != null and pet.up() and absf(s.p.x - pet.x) < 11.0 and absf(s.d - pet.d) < Data.LANE and s.p.y > pet.y - 60.0:
			pet.hurt(s.dmg, s.p.x - signf(s.v.x) * 20.0, self)
			s.gone = true
		elif s.p.y > Data.GROUND - 44.0 and not _bar_near(s).is_empty():
			hurt_barricade(s.dmg, _bar_near(s))
			s.gone = true
		elif s.p.y >= Data.GROUND or s.p.x < Data.WALL_X:
			s.gone = true
		if s.has("gone"):
			fx.splash(at)
			Sfx.play("acid", 0.45)
	spits = spits.filter(func(s): return not s.has("gone"))


## 약병은 포물선으로 날아가 깨지고, 그 자리에 독한 안개가 남는다
func _mists(dt: float) -> void:
	for v in vials:
		v.t += dt / Data.VIAL_TIME
		if v.t >= 1.0:
			mists.append({"at": v.to, "t": 0.0, "dmg": v.dmg, "look": randi() % 4, "wait": 0.0})
			fx.glass(v.to)
			Sfx.play("acid", 0.7)
	vials = vials.filter(func(v): return v.t < 1.0)
	for m in mists:
		m.t += dt
		m.wait -= dt
		if m.t > 0.35 and m.t < Data.MIST_TIME - 0.5 and m.wait <= 0.0 and phase == "fight" and floor_dist(m.at, player.x, player.d) < Data.MIST_R:
			m.wait = 0.6
			if player.iframe <= 0.0:
				hurt_player(m.dmg * 0.22, m.at.x)
	mists = mists.filter(func(m): return m.t < Data.MIST_TIME)


static func vial_at(v: Dictionary) -> Vector2:
	var a := Vector2(v.from.x, v.from.y + v.d0)
	var b := Vector2(v.to.x, Data.GROUND + v.to.y - 2.0)
	return a.lerp(b, v.t) - Vector2(0, sin(v.t * PI) * 74.0)


## 날아가는 침이 부딪힌 바리케이드 조각
func _bar_near(s: Dictionary) -> Dictionary:
	for b in bars:
		if absf(s.p.x - b.x) < 10.0 and absf(s.d - b.d) < Data.CELL.y + 2.0 and s.v.x * (player.x - b.x) > 0.0:
			return b
	return {}


## 하늘로 솟았다가 표시된 자리로 내리꽂히는 침의 화면 자리. 하늘 밖에 있으면 아주 먼 곳이다
func acid_at(a: Dictionary) -> Vector2:
	var land := Vector2(a.to.x, Data.GROUND + a.to.y)
	var up: float = a.t / 0.4
	var fall: float = (a.t - Data.ACID_TIME + 0.32) / 0.32
	if up < 1.0:
		return a.from.lerp(Vector2(lerpf(a.from.x, a.to.x, 0.25), a.from.y - 330.0), up)
	return (land - Vector2(0, 330)).lerp(land, fall) if fall > 0.0 else Vector2(0, -9999)


func _acid_lands(a: Dictionary) -> void:
	var to: Vector2 = a.to
	fx.acid(to)
	Sfx.play("acid", 0.8)
	if floor_dist(to, player.x, player.d) < Data.ACID_RADIUS and player.y > Data.GROUND - 40.0:
		hurt_player(a.dmg, to.x, null, true)
		fx.slime_t = 1.4
	if pet != null and floor_dist(to, pet.x, pet.d) < Data.ACID_RADIUS:
		pet.hurt(a.dmg, to.x, self)
	for b in bars.duplicate():
		if floor_dist(to, b.x, b.d) < Data.ACID_RADIUS:
			hurt_barricade(a.dmg, b)


## 새가 쥐고 있던 수류탄. hostile이면 주인공도 다친다
func drop_grenade(z: Zombie, to: Vector2, hostile := true) -> void:
	var from := Vector2(z.x, z.y + 12.0)
	var time := sqrt(2.0 * maxf(1.0, Data.GROUND - from.y) / SPIT_GRAVITY)
	nades.append({"p": from, "v": Vector2((to.x - from.x) / time, 0.0), "d": z.d, "vd": (to.y - z.d) / time, "t": time + 0.55, "rot": 0.0, "dmg": 1.0,
		"kind": "bird", "foe": z.dmg * 2.4 if hostile else 0.0, "to": to})


func _projectiles(dt: float) -> void:
	for a in acids:
		a.t += dt
		var p := acid_at(a)
		if a.t > Data.ACID_TIME - 0.32 and p.distance_to(player.pivot()) < 44.0 and warded(p):
			_ward(p, max_hp() * 0.1)
			fx.splash(p)
			a.t = 99.0
			a.gone = true
		elif a.t >= Data.ACID_TIME:
			_acid_lands(a)
	acids = acids.filter(func(a): return a.t < Data.ACID_TIME)
	_spits(dt)
	_fly_blade(dt)
	_go_around(dt)
	ward_t = maxf(0.0, ward_t - dt)
	dodge_t = maxf(0.0, dodge_t - dt)
	mark_t += dt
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
			var at: Vector2 = n.to if n.has("exact") else Vector2(n.p.x, n.d)
			if n.get("kind", "") == "fire":
				pools.append({"at": at, "t": float(n.sec), "all": float(n.sec), "dps": Data.FLAME_POOL * n.dmg * Data.hp_mult(night)})
				fx.explosion(Vector2(at.x, Data.GROUND + at.y - 6.0), 40.0, at.y)
				Sfx.play("explode", 0.45)
			elif n.get("kind", "") == "decoy":
				decoys.append({"x": at.x, "d": at.y, "t": float(n.sec), "r": n.r})
				Sfx.play("radio", 0.8)
			elif n.get("kind", "") == "ice":
				fx.frost(at, n.r)
				Sfx.play("flame", 1.6)
				Sfx.play("explode", 0.3)
				for z in zombies:
					if not z.dead and floor_dist(at, z.x, z.d) < n.r + z.w / 2.0:
						z.freeze(n.sec, n.more)
			elif n.get("kind", "") == "flash":
				fx.dazzle(at, n.r)
				Sfx.play("explode", 0.5)
				Sfx.play("ready")
				for z in zombies:
					if not z.dead and floor_dist(at, z.x, z.d) < n.r + z.w / 2.0:
						z.stun(n.sec)
			elif n.has("foe"):
				explode(Vector2(n.p.x, n.d), Data.BIRD_BLAST, Data.GRENADE_DMG * 0.5 * Data.hp_mult(night), n.foe)
			else:
				explode(at, Data.GRENADE_RADIUS, Data.GRENADE_DMG * n.dmg * damage_mult() * Data.hp_mult(night))
	nades = nades.filter(func(n): return n.t > 0.0)
	dark_t = maxf(0.0, dark_t - dt)
	for s in shots:
		var next: Vector2 = s.p + s.v * dt
		s.life -= dt
		var k := segment_hit(s.p, next, player.rect())
		if k >= 0.0 and phase == "fight":
			if player.iframe <= 0.0:
				var was := player.hp
				hurt_player(s.dmg, s.p.x - s.v.x)
				s.life = 0.0
				if player.hp < was:  # 살에 맞았다
					fx.blood(s.p.lerp(next, k), s.v.normalized(), 6, player.d)
			elif player.roll_safe > 0.0:  # 굴러서 피했다
				dodge_t = 0.09
		elif next.x <= Data.WALL_X + 2.0:
			fx.spark(Vector2(Data.WALL_X + 2.0, next.y))
		s.p = next
	shots = shots.filter(func(s): return s.life > 0.0 and s.p.x > Data.WALL_X)
	_mists(dt)
	for b in beams:
		b.life -= dt
	beams = beams.filter(func(b): return b.life > 0.0)
	for c in cars:
		c.t += dt / 1.1
		if c.t >= 1.0:
			explode(c.to, Data.CAR_BLAST, 40.0, c.dmg)
			Sfx.play("clank", 1.0)
			shake(11.0)
			fx.wreck(c.to)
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
	camera.position = Vector2(cam_x, EYE_Y - hud.tall / 2.0) + cam_kick + jitter
