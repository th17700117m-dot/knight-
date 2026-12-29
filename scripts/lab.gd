class_name Lab
extends CanvasLayer
## 연습장: 무기, 장비, 스킬, 좀비, 보스, 밤을 골라 바로 확인한다. Tab으로 여닫고, 여는 동안 게임이 멈춘다

const TABS := ["무기", "장비", "스킬", "좀비", "보스", "밤"]
const BOX := Rect2(20, 10, 600, 340)
const FOES := ["walker", "runner", "dog", "monkey", "bomber", "armor", "spitter", "bird", "brute", "fused"]
## 보스 그림 -> [날, 단계, 되풀이시킬 수 있는 기술들]
const BOSSES := {
	"boss10": [10, 1, {"돌진": 1, "차 던지기": 2, "내려찍기": 3, "무리 부르기": 4}],
	"boss20": [20, 1, {"돌진": 1, "드릴 낙하": 2, "불 끄기": 3, "땅파기": 4, "무리 부르기": 5}],
	"final1": [30, 1, {}],
	"final2": [30, 2, {"메스 던지기": 1, "팔 휩쓸기": 2, "약병": 3, "덮치기": 4, "주사": 6, "돌진": 8}],
	"final3": [30, 3, {"돌진": 1, "땅 울리기": 2, "무리 부르기": 3}],
}
const PLACES := {"도시": 5, "지하철": 15, "병원": 25, "실험실": 30}
const COUNTS := [1, 3, 5, 10, 20]

var g: Game
var root := Control.new()
var tab := 0
var god := true
var quick := false  ## 쿨타임 없음
var slow := false
var still := false
var night_on := false  ## 진짜 밤이 흐르는 중. 아니면 좀비가 없어도 밤이 끝나지 않는다
var slot := 0
var foe := "walker"
var look := 0
var count := 1
var armed := false
var pins := {}
var half := false
var event := ""
var skills_at := 0.0
var tip: Label


func _ready() -> void:
	layer = 40
	process_mode = Node.PROCESS_MODE_ALWAYS
	root.size = Vector2(640, 360)
	root.visible = false
	add_child(root)
	Ui.center(self)
	get_window().size_changed.connect(Ui.center.bind(self))


func open() -> void:
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	root.visible = true
	Sfx.play("click")
	refresh()


func close() -> void:
	root.visible = false
	Ui.clear(root)
	get_tree().paused = false
	g.wait_release = true


func _input(e: InputEvent) -> void:
	if root.visible and e is InputEventKey and e.pressed and not e.echo and e.physical_keycode in [KEY_TAB, KEY_ESCAPE]:
		close()
		get_viewport().set_input_as_handled()


# --- 게임이 부르는 것 ---------------------------------------------------

## 매 순간의 규칙. 흐르는 시간의 배수를 돌려준다
func before() -> float:
	if quick:
		for a in g.actives:
			a.cd = 0.0
			a.used = 0
		g.player.dash_cd = 0.0
	return 0.3 if slow else 1.0


## 제자리에 세워 둔 좀비. 맞고 밀리고 넘어지는 것은 그대로다
func hold(z: Zombie, dt: float) -> void:
	var was := Vector2(z.x, z.d)
	var fast := z.speed
	z.speed = 0.0
	z.cooldown = 9.0
	z.tick(dt, g)
	z.speed = fast
	if z.state == "walk":
		z.d = was.y
		if absf(z.knock) < 1.0 and z.down <= 0.0:
			z.x = was.x


## 모두 지우고 조용한 상태로 돌아간다
func idle() -> void:
	night_on = false
	g.shop.close()
	g.phase = "fight"
	g.wave = 0
	g.wave_n = 0
	g.to_spawn = 0
	g.rest_t = 0.0
	g.plan.clear()
	g.zombies.clear()
	g.boss = null
	g.marked = null
	g.focus_on = null
	g.dark_t = 0.0
	g.pickups.clear()
	for list: Array in [g.pools, g.decoys, g.sentries, g.bombs, g.flyers, g.acids, g.nades, g.cars, g.shots, g.beams, g.waves, g.spits, g.bullets, g.vials, g.mists]:
		list.clear()
	g.fx.reset()
	g.hud.quiet()
	g.hud.chapter_t = 0.0
	g.player.hp = g.max_hp()
	fill()


## 고른 것이 바로 듣게 탄창과 체력을 다시 채운다
func fill() -> void:
	for id in g.weapons:
		g.player.ammo[id] = g.mag_size(id)
	g.player.reload_t = 0.0
	g.player.heat = 0.0
	g.player.overheated = false
	g.player.hp = g.max_hp()
	g.guard = int(g.perk_n("guard"))


func go(day: int) -> void:
	g.night = clampi(day, 1, Data.LAST_NIGHT)
	g.backdrop.set_stage(Backdrop.LAB if g.night == Data.LAST_NIGHT else Data.stage(g.night))
	g.fx.marks.reset()


# --- 화면 -------------------------------------------------------------

func refresh() -> void:
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color(0.02, 0.02, 0.025, 0.55), Color(0, 0, 0, 0)).mouse_filter = Control.MOUSE_FILTER_STOP
	Ui.panel(root, BOX, Color(Ui.PANEL, 0.97))
	for i in TABS.size():
		_pick(root, Rect2(32 + i * 82, 18, 78, 20), TABS[i], tab == i, func(): tab = i)
	Ui.button(root, Rect2(548, 18, 60, 20), "닫기", close, Ui.RED)
	tip = Ui.label(root, Rect2(34, 300, 572, 16), "", Ui.DIM, Ui.FONT, Ui.SIZE)
	[_arms, _gear, _skills, _foes, _bosses, _nights][tab].call()
	Ui.panel(root, Rect2(32, 318, 576, 1), Ui.LINE)
	_pick(root, Rect2(32, 323, 76, 20), "무적", god, func(): god = not god)
	_pick(root, Rect2(112, 323, 100, 20), "쿨타임 없음", quick, func(): quick = not quick)
	_pick(root, Rect2(216, 323, 76, 20), "느리게", slow, func(): slow = not slow)
	_pick(root, Rect2(296, 323, 100, 20), "좀비 세워 두기", still, func(): still = not still)
	Ui.button(root, Rect2(508, 323, 100, 20), "전부 지우기", _do.bind(idle), Ui.RED)


func _do(what: Callable) -> void:
	Sfx.play("click")
	what.call()
	refresh()


## 켜고 끄는 단추. 켜져 있으면 주황이다
func _pick(to: Node, r: Rect2, text: String, on: bool, what: Callable, hint := "") -> Button:
	var b := Ui.button(to, r, text, _do.bind(what), Ui.HOT if on else Ui.TEXT, true, r.size.y < 20.0)
	if on:
		Ui.skin(b, Ui.box(Color("3a3027"), Ui.HOT, 0))
	if hint != "":
		b.mouse_entered.connect(func(): tip.text = hint)
		b.mouse_exited.connect(func(): tip.text = "")
	return b


func _head(at: Vector2, text: String, to: Node = root) -> void:
	Ui.label(to, Rect2(at, Vector2(300, 14)), text, Ui.DIM, Ui.FONT, Ui.SIZE)


func _grid(ids: Array, from: Vector2, cols: int, size: Vector2, text: Callable, on: Callable, what: Callable, hint := Callable()) -> void:
	for i in ids.size():
		var id: String = ids[i]
		_pick(root, Rect2(from + Vector2(i % cols, i / cols) * (size + Vector2(4, 4)), size), text.call(id), on.call(id), what.bind(id), hint.call(id) if hint.is_valid() else "")


func _arms() -> void:
	_head(Vector2(34, 46), "총기")
	for i in 2:
		_pick(root, Rect2(80 + i * 62, 43, 58, 18), "%d번 칸" % (i + 1), slot == i, func(): slot = i)
	var two := func(list: Array) -> Array: return list + list.map(func(id): return id + "2")
	_grid(two.call(Data.WEAPON_ORDER), Vector2(32, 66), 6, Vector2(92, 21), func(id): return Data.WEAPONS[id].name,
		func(id): return g.slots.has(id), _take, func(id): return Data.WEAPONS[id].desc)
	_head(Vector2(34, 172), "근접 무기")
	_grid(two.call(Data.MELEE_ORDER), Vector2(32, 190), 6, Vector2(92, 21), func(id): return Data.MELEE[id].name,
		func(id): return g.melee_id == id, _blade, func(id): return Data.MELEE[id].desc)


func _take(id: String) -> void:
	var old: String = g.slots[slot]
	if old == id:
		if slot == 1:  # 둘째 칸은 비울 수 있다
			g.slots[1] = ""
			g.weapons.erase(id)
			g.player.weapon = g.slots[0]
		return
	if not g.weapons.has(id):
		g.weapons.append(id)
	if g.slots[1 - slot] == id and old == "":
		return
	g.set_slot(slot, id)
	if old != "" and not g.slots.has(old):
		g.weapons.erase(old)
	fill()
	g.player.equip(id, g)


func _blade(id: String) -> void:
	g.player.melee_out = false
	g.player.charge = 0.0
	if g.melee_id == id:
		g.melee_id = ""
		g.melees.clear()
		return
	g.melees.assign([id])
	g.melee_id = id
	g.player.draw_melee(g)


func _gear() -> void:
	_head(Vector2(34, 46), "장비")
	_grid(Data.GEAR_ORDER, Vector2(32, 64), 4, Vector2(140, 22), func(id): return Data.GEAR[id].name, func(id): return g.gear.has(id), func(id):
		if g.gear.has(id):
			g.gear.erase(id)
			g.kit.erase(id)
		else:
			g.gear.append(id)
			if Data.PLACE_ORDER.has(id):
				g.kit[id] = 99
				g.bar_max = Data.BAR_HP / Data.PIECES * Data.hp_mult(g.night), func(id): return Data.GEAR[id].desc)
	_head(Vector2(34, 128), "동료")
	_grid(Data.PET_ORDER, Vector2(32, 146), 4, Vector2(140, 22), func(id): return Data.PETS[id].name, func(id): return g.pet_id == id, func(id):
		if g.pet_id == id:
			g.pet_id = ""
			g.pet = null
			return
		g.pet_id = id
		g.pet = Pet.make(id, g.player), func(id): return Data.PETS[id].desc)
	if g.pet_id != "survivor":
		return
	_head(Vector2(34, 182), "생존자의 무기")
	var guns := [""] + Data.WEAPONS.keys()
	var blades := [""] + Data.MELEE.keys()
	_turn(Rect2(32, 200, 200, 20), Data.WEAPONS[g.ally_gun].name if g.ally_gun != "" else "총기 없음", func(d): g.ally_gun = guns[posmod(guns.find(g.ally_gun) + d, guns.size())])
	_turn(Rect2(240, 200, 200, 20), Data.MELEE[g.ally_melee].name if g.ally_melee != "" else "근접 무기 없음", func(d): g.ally_melee = blades[posmod(blades.find(g.ally_melee) + d, blades.size())])


## 양쪽 화살표로 고르는 칸
func _turn(r: Rect2, text: String, what: Callable) -> void:
	Slab.lay(root, r, 0.4)
	Ui.arrow(root, Rect2(r.position, Vector2(24, r.size.y)), -1, _do.bind(what.bind(-1)))
	Ui.label(root, r, text, Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.arrow(root, Rect2(r.end - Vector2(24, r.size.y), Vector2(24, r.size.y)), 1, _do.bind(what.bind(1)))


func _skills() -> void:
	var box := ScrollBox.lay(root, Rect2(32, 44, 576, 254), skills_at, func(at): skills_at = at)
	var to := box.inside
	to.size = Vector2(576, 2000)
	var y := 0.0
	var stats := Data.PERKS.keys().filter(func(id): return not Data.PERKS[id].has("tier") and not Data.PERKS[id].has("off"))
	var skills := Data.PERKS.keys().filter(func(id): return Data.PERKS[id].has("tier") and not Data.PERKS[id].has("off"))
	skills.sort_custom(func(a, b): return int(Data.PERKS[a].tier) < int(Data.PERKS[b].tier))
	for part in [["능력치", stats], ["패시브", skills], ["액티브", Data.ACTIVES.keys()], ["계약", Data.CURSES.keys()]]:
		_head(Vector2(2, y), part[0], to)
		y += 17.0
		for i in part[1].size():
			_level(to, Rect2(i % 3 * 190, y + i / 3 * 19, 184, 17), part[0], part[1][i])
		y += ceilf(part[1].size() / 3.0) * 19.0 + 5.0
	box.fit(y)


func _most(kind: String, id: String) -> int:
	return 1 if kind == "계약" else 6 if kind == "액티브" else mini(6 - int(Data.PERKS[id].tier), int(Data.PERKS[id].get("max", 6))) if kind == "패시브" else int(Data.PERKS[id].get("max", 20.0))


func _have(kind: String, id: String) -> int:
	return int(g.curses.has(id)) if kind == "계약" else (g.rank(id) + 1 if g.has_active(id) else 0) if kind == "액티브" else int(g.perk(id))


## 이름과 지금 단계. 화살표로 올리고 내린다
func _level(to: Node, r: Rect2, kind: String, id: String) -> void:
	var n := _have(kind, id)
	var info: Dictionary = Data.CURSES[id] if kind == "계약" else Data.ACTIVES[id] if kind == "액티브" else Data.PERKS[id]
	var row := Slab.lay(to, r, 0.55 if n > 0 else 0.25)
	row.mouse_filter = Control.MOUSE_FILTER_PASS
	Ui.label(to, Rect2(r.position + Vector2(6, 0), Vector2(120, r.size.y)), info.name, Ui.HOT if n > 0 else Ui.TEXT, Ui.FONT, Ui.SIZE)
	Ui.label(to, Rect2(r.end - Vector2(44, r.size.y), Vector2(24, r.size.y)), str(n), Ui.HOT if n > 0 else Ui.DIM, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	var most := _most(kind, id)
	Ui.arrow(to, Rect2(r.end - Vector2(62, r.size.y), Vector2(20, r.size.y)), -1, _do.bind(_set_level.bind(kind, id, n - 1))).disabled = n <= 0
	Ui.arrow(to, Rect2(r.end - Vector2(22, r.size.y), Vector2(20, r.size.y)), 1, _do.bind(_set_level.bind(kind, id, n + 1))).disabled = n >= most
	row.mouse_entered.connect(func(): tip.text = _about(kind, id, maxi(1, n)))
	row.mouse_exited.connect(func(): tip.text = "")


func _about(kind: String, id: String, n: int) -> String:
	if kind == "계약":
		return "%s. %s" % [Data.CURSES[id].good, Data.CURSES[id].bad]
	if kind == "액티브":
		return Data.active_desc(id, n - 1)
	if kind == "능력치":
		return Data.PERKS[id].desc % roundi(float(Data.PERKS[id].show) * n)
	return Data.PERKS[id].desc.replace("{n}", str(Data.perk_n(id, n)).trim_suffix(".0")) if Data.PERKS[id].has("n") else Data.PERKS[id].desc


func _set_level(kind: String, id: String, n: int) -> void:
	match kind:
		"계약":
			if n > 0:
				g.curses.append(id)
			else:
				g.curses.erase(id)
		"액티브":
			if n <= 0:
				g.actives = g.actives.filter(func(a): return a.id != id)
				g.ranks.erase(id)
			else:
				g.ranks[id] = n - 1
				if not g.has_active(id):
					if g.actives.size() >= 2:  # 두 칸이 다 찼으면 먼저 넣은 것이 빠진다
						g.ranks.erase(g.actives[0].id)
						g.actives.pop_front()
					g.actives.append({"id": id, "cd": 0.0})
		_:
			if n <= 0:
				g.perks.erase(id)
			else:
				g.perks[id] = float(n)
	fill()


func _foes() -> void:
	_grid(FOES, Vector2(32, 46), 5, Vector2(111, 22), func(id): return Bestiary.entry(id)[0], func(id): return foe == id, func(id):
		foe = id
		look = 0)
	var looks := kinds(foe)
	Ui.panel(root, Rect2(32, 104, 150, 176), Color("14161a"))
	var pic := Control.new()
	pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pic.position = Vector2(107, 262)
	Art.sharpen(pic)
	var twice := 1.0 if foe in ["brute", "fused"] else 2.0
	pic.scale = Vector2(twice, twice)
	root.add_child(pic)
	pic.draw.connect(func(): Art.draw(pic, foe, look * Art.rows(foe) / kinds(foe), 0, Vector2(0, -40) if foe == "bird" else Vector2.ZERO))
	_turn(Rect2(196, 112, 200, 22), "모습 %d / %d" % [look + 1, looks], func(d): look = posmod(look + d, looks))
	_turn(Rect2(196, 142, 200, 22), "%d마리" % count, func(d): count = COUNTS[clampi(COUNTS.find(count) + d, 0, COUNTS.size() - 1)])
	if foe in ["walker", "armor"]:
		_pick(root, Rect2(196, 172, 200, 22), "무기 들기", armed, func(): armed = not armed)
	Ui.button(root, Rect2(196, 246, 200, 34), "부르기", _do.bind(_call_foes), Ui.GOLD)


## 고를 수 있는 모습의 수. 군체는 그림 줄이 몸에 남은 사람 수까지 나눠 담고 있다
static func kinds(id: String) -> int:
	return 3 if id == "fused" else Art.rows(id)


func _ahead() -> float:
	var side := 1.0 if g.player.x < Data.WORLD_W - 420.0 else -1.0
	return g.player.x + side * 190.0


func _call_foes() -> void:
	for i in count:
		var z := g.add_zombie(foe, _ahead() + (i % 7) * 26.0 + randf_range(-6.0, 6.0))
		z.entered = true
		z.d = 50.0 if count == 1 else clampf(12.0 + fmod(i * 37.0, 80.0), 4.0, Data.DEPTH - 2.0)
		z.arm = ""
		if foe == "bird":
			z.mutant = look >= Data.BIRD_LOOKS
			z.bomb = look == Data.BIRD_LOOKS
			z.tint = (look + 0.5) / Data.BIRD_LOOKS
		else:
			z.tint = (look + 0.5) / kinds(foe)
		if armed and foe == "walker" and Data.EMPTY_HANDS.has(look):
			z.arm = Data.WALKER_ARMS.pick_random()
		elif armed and foe == "armor":
			z.arm = Data.ARMOR_ARMS[look]
		z._fit()
		if foe == "bird":
			z.pick_alt()


func _bosses() -> void:
	var y := 48
	for id: String in BOSSES:
		var info: Array = BOSSES[id]
		Slab.lay(root, Rect2(32, y, 576, 40), 0.35)
		Ui.label(root, Rect2(42, y, 110, 40), Bestiary.entry(id)[0], Ui.TEXT, Ui.FONT)
		Ui.button(root, Rect2(152, y + 8, 70, 24), "부르기", _do.bind(_call_boss.bind(id)), Ui.GOLD)
		var x := 236
		if info[2].size():
			for name_: String in ["전부"] + info[2].keys():
				var n: int = info[2].get(name_, 0)
				_pick(root, Rect2(x, y + 9, 70, 22), name_, int(pins.get(id, 0)) == n, func():
					pins[id] = n
					if g.boss != null and g.boss.sheet() == id:
						g.boss.pin = n)
				x += 74
		y += 46
	_pick(root, Rect2(32, 278, 120, 20), "체력 절반", half, func(): half = not half)


func _call_boss(id: String) -> void:
	var info: Array = BOSSES[id]
	idle()
	go(info[0])
	var z := g.add_zombie("final" if id.begins_with("final") else "boss", _ahead() + 40.0)
	z.entered = true
	z.d = g.player.d
	z.cooldown = 1.5
	z.pin = int(pins.get(id, 0))
	z.stage = info[1]
	z.hp = z.max_hp * (1.0 - (z.stage - 1) / 3.0)
	if half:
		z.hp = z.max_hp * 0.45 if z.type == "boss" else z.hp - z.max_hp / 6.0
	z._fit()
	g.boss = z


func _nights() -> void:
	_head(Vector2(34, 46), "장소")
	var here := g.backdrop.stage
	_grid(PLACES.keys(), Vector2(32, 64), 4, Vector2(140, 22), func(id): return id, func(id): return PLACES.keys().find(id) == here, func(id): go(PLACES[id]))
	_head(Vector2(34, 100), "날짜")
	_turn(Rect2(32, 118, 140, 22), "%d일" % g.night, func(d): go(g.night + d))
	_turn(Rect2(176, 118, 140, 22), "5일씩", func(d): go(g.night + d * 5))
	_head(Vector2(34, 154), "특수한 밤")
	_grid([""] + Data.EVENTS.keys(), Vector2(32, 172), 4, Vector2(140, 22), func(id): return "없음" if id == "" else Data.EVENTS[id].name, func(id): return event == id, func(id):
		event = id
		g.event = id)
	_head(Vector2(34, 208), "바로 보기")
	Ui.button(root, Rect2(32, 226, 140, 26), "그날 상점", _leave.bind(_shop))
	Ui.button(root, Rect2(176, 226, 140, 26), "그날 밤", _leave.bind(_night.bind(false)))
	Ui.button(root, Rect2(320, 226, 140, 26), "그날 무전", _leave.bind(_say), Ui.TEXT, Data.RADIO.has(g.night))
	Ui.button(root, Rect2(464, 226, 140, 26), "30일 시작", _leave.bind(_night.bind(true)), Ui.RED)


func _leave(what: Callable) -> void:
	Sfx.play("click")
	close()
	what.call()


## 그날 밤을 앞둔 아침의 상점. 나가면 그날 밤이 진짜로 시작된다
func _shop() -> void:
	var day := g.night
	idle()
	g.night = day - 1
	g.dollars = 99999
	g.event = ""
	g.next_event = event
	g._open_shop()
	night_on = true


func _night(last: bool) -> void:
	var day := Data.LAST_NIGHT if last else g.night
	idle()
	g.night = day - 1
	g.next_event = "" if Data.is_boss_night(day) else event
	night_on = true
	g.start_night()


func _say() -> void:
	g.hud.quiet()
	var said = Data.RADIO[g.night]
	for line in said if said is Array else [said]:
		g.hud.radio(line)
