class_name Shop
extends CanvasLayer
## 밤 사이 상점. 살 때마다 화면을 통째로 다시 그린다.

var g: Game
var room := Hideout.new()  ## 뒤에 깔리는 은신처. 다시 그려도 남아서 등불이 끊기지 않는다
var root := Control.new()
## 왼쪽 목록: 이름, 종류, 물건들
const TABS := [["총기", "weapon", Data.WEAPON_ORDER], ["근접 무기", "melee", Data.MELEE_ORDER], ["장비", "gear", Data.GEAR_ORDER], ["동료", "pet", Data.PET_ORDER]]
const PER_PAGE := 4
var tab := 0
var page := 0
var arming := false  ## 생존자에게 무기를 주는 창이 열려 있다
var picked := -1  ## 자리를 바꾸려고 고른 액티브
var over_active := -1  ## 마우스가 올라간 액티브
var peek := -1  ## 성능을 보여 줄 줄. 시프트를 누른 채 마우스를 올린, 이미 산 무기 하나뿐이다
var scrolled := 0.0  ## 가진 것 목록을 내려 본 만큼
var found := ""  ## 방금 알아낸 조합
var waiting: Array[Callable] = []  ## 차례로 틀 연출. 부르면 ShopShow를 만들어 준다
var showing: ShopShow


func _ready() -> void:
	layer = 10
	add_child(room)
	root.size = Vector2(640, 360)
	add_child(root)
	visible = false
	Ui.center(self)
	get_window().size_changed.connect(func(): Ui.center(self))


func open() -> void:
	visible = true
	arming = false
	scrolled = 0.0
	found = ""
	refresh()
	if g.offers.any(func(o): return not o.is_empty() and int(o.tier) >= 4):
		Sfx.play("gold")


func close() -> void:
	visible = false
	waiting.clear()
	showing = null
	for c in get_children():
		if c is ShopShow or c is EvolveShow:
			c.queue_free()


func _try(ok: bool, gold := false) -> void:
	if ok:
		for id in g.discover():
			found = Data.SYNERGIES[id].name
			gold = true
		g.save_run()
	if ok:
		Sfx.play("gold" if gold else "buy", 1.0, 0.0)
	else:
		Pointer.nope()
	refresh()


## 사고 나서 연출을 붙인다. first: 산 물건의 연출을 만들어 준다. 새로 켜진 조합과 풀린 진화의 연출이 그 뒤를 잇는다
func _buy(act: Callable, first: Callable, gold := false) -> void:
	var had := g.combos.duplicate()
	var evos := _evos()
	var show: ShopShow = first.call()  # 사기 전의 모습 그대로
	var ok: bool = act.call()
	_try(ok, gold)
	if not ok:
		show.free()
		return
	if show is ShowWeapon:
		waiting.append(func(): return show)
	else:
		add_child(show)
	for id in g.combos:
		if not had.has(id):
			waiting.append(_combo_show.bind(id))
	var opened := _evos().filter(func(e): return not evos.has(e))
	if opened.size():
		waiting.append(_unlock_show.bind(opened))
	if show is ShowWeapon:
		_next()
	elif waiting.size():
		get_tree().create_timer(0.45).timeout.connect(_next)


func _next() -> void:
	if waiting.is_empty() or not visible or is_instance_valid(showing) and not showing.is_queued_for_deletion():
		return
	showing = waiting.pop_front().call()
	showing.done.connect(func(): _next.call_deferred())
	add_child(showing)


## 지금 진화 칸이 열린 무기들
func _evos() -> Array:
	var out := []
	for t in 2:
		for id in TABS[t][2]:
			if g.evo_open(TABS[t][1], id):
				out.append([t, id])
	return out


## 진화가 한꺼번에 풀리면 첫 쪽을 펴고 그 칸들을, 하나만 풀렸으면 그 칸만
func _unlock_show(opened: Array) -> ShopShow:
	var show := ShowUnlock.new()
	var list: Array = TABS[opened[0][0]][2]
	var at := 0 if opened.size() > 1 else list.find(opened[0][1])
	if tab != opened[0][0] or page != at / PER_PAGE:
		tab = opened[0][0]
		page = at / PER_PAGE
		refresh()
	for i in PER_PAGE:
		var n := page * PER_PAGE + i
		if n < list.size() and opened.has([tab, list[n]]):
			show.rows.append(Vector2(10, 49 + i * 70))
	return show


## 조합마다 어울리는 빛깔: 어두운, 보통, 밝은, 불티 색
const HUES := {
	"fire": [Color("5a1a08"), Color("ef7a24"), Color("fff0b0"), ShopShow.GOLD], "ice": [Color("12305c"), Color("58b4ea"), Color("effcff"), ShopShow.BLUE],
	"blood": [Color("3c0509"), Color("cc2a30"), Color("ffd8c4"), ShopShow.RED], "steel": [Color("3a2a10"), Color("d8a440"), Color("fff6cc"), ShopShow.GOLD],
}
const HUE_OF := {"inferno": "fire", "blaze": "fire", "carpet": "fire", "bait": "fire", "ice": "ice", "conduct": "ice", "battery": "ice", "vampire": "blood", "slaughter": "blood", "sepsis": "blood", "reaper": "blood", "retort": "blood"}


func _combo_show(id: String) -> ShopShow:
	var it: Dictionary = Data.SYNERGIES[id]
	var show := ShowCombo.new()
	for i in 2:
		var part: String = it.need[i]
		var card := Control.new()
		card.size = ShowCombo.CARD
		_face(card, {"kind": "perk" if Data.PERKS.has(part) else "active", "id": part, "tier": g.rank(part)}, true)
		show.cards.append(card)
		show.starts.append(Vector2([-110, 750][i], 290))
	var hue: Array = HUES[HUE_OF.get(id, "steel")]
	show.tones.assign(hue.slice(0, 3))
	show.tone = hue[3]
	var big := Control.new()
	big.size = ShowCombo.BIG
	big.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var r := Rect2(Vector2.ZERO, ShowCombo.BIG)
	Ui.panel(big, r.grow(3), Color(0.03, 0.025, 0.02), hue[1])
	Ui.panel(big, r, (hue[0] as Color).lerp(Color("14100c"), 0.45), hue[2])
	Ui.label(big, Rect2(0, 8, r.size.x, 14), "조합", (hue[1] as Color).lightened(0.25), Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(big, Rect2(0, 24, r.size.x, 24), it.name, hue[2], Ui.FONT, 16, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(big, Rect2(10, 53, r.size.x - 20, 28), it.desc, Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER, true)
	show.whole = big
	return show


func _weapon_show(kind: String, id: String, gold: bool) -> ShopShow:
	var show := ShowWeapon.new()
	show.id = id
	show.title = g.item(kind, id).name
	show.gold = gold
	return show


func _item_show(id: String, y: int, gold := false) -> ShopShow:
	var show := ShowItem.new()
	show.id = id
	show.at = Vector2(48, y + 33)
	if not gold:
		show.pay()
	return show


## 산 카드가 그대로 떠올라 가진 것 목록으로 들어간다
func _card_show(o: Dictionary, r: Rect2) -> ShopShow:
	if o.kind == "curse":
		var deal := ShowPact.new()
		deal.id = o.id
		deal.from = r
		deal.face = Control.new()
		deal.face.size = r.size
		_face(deal.face, o)
		return deal
	var show := ShowCard.new()
	show.from = r
	show.face = Control.new()
	show.face.size = r.size
	_face(show.face, o)
	show.tint = Data.TIER_COLORS[int(o.tier)]
	show.tone = [ShopShow.GOLD, ShopShow.GOLD, ShopShow.BLUE, ShopShow.BLUE, ShopShow.RED, ShopShow.GOLD][int(o.tier)]
	show.pay()
	return show


func refresh() -> void:
	peek = looked(root.get_local_mouse_position(), Input.is_key_pressed(KEY_SHIFT))
	Ui.clear(root)
	room.fit(g)
	room.visible = true
	Slab.lay(root, Rect2(4, 5, 78, 18), 0.6)
	Ui.label(root, Rect2(10, 4, 220, 20), "%d일째 아침" % g.night, Ui.TEXT, Ui.FONT)
	var gold := "%dG" % Save.gold
	var left := 630.0 - Ui.FONT.get_string_size(gold, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x
	Slab.lay(root, Rect2(left - 14.0 - Ui.FONT.get_string_size("%d$" % g.dollars, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x - 6.0, 5, 660, 18), 0.6)
	Ui.label(root, Rect2(left - 1, 4, 631 - left, 20), gold, Ui.GOLD, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	Ui.label(root, Rect2(left - 132, 4, 120, 20), "%d$" % g.dollars, Ui.CASH, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)

	for i in TABS.size():
		var on := tab == i
		var b := Ui.button(root, Rect2(10 + i * 77, 26, 73, 18), TABS[i][0], _turn.bind(i, 0), Ui.HOT if on else Ui.TEXT)
		Ui.skin(b, Ui.box(Color("3a3027"), Ui.HOT, 2) if on else Ui.box(Color(0.06, 0.065, 0.08, 0.78), Color(1, 1, 1, 0.1), 2))
	var list: Array = TABS[tab][2]
	var pages := ceili(list.size() / float(PER_PAGE))
	for i in mini(PER_PAGE, list.size() - page * PER_PAGE):
		_row(49 + i * 70, TABS[tab][1], list[page * PER_PAGE + i], i == peek)
	if pages > 1:
		Slab.lay(root, Rect2(196, 334, 118, 18), 0.6)
		Ui.arrow(root, Rect2(196, 333, 24, 19), -1, _turn.bind(tab, posmod(page - 1, pages)))
		Ui.label(root, Rect2(220, 333, 70, 19), "%d / %d" % [page + 1, pages], Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
		Ui.arrow(root, Rect2(290, 333, 24, 19), 1, _turn.bind(tab, posmod(page + 1, pages)))

	Ui.button(root, Rect2(10, 333, 130, 19), "조합 도감  %d / %d" % [Save.codex.size(), Data.SYNERGIES.size()], _codex)
	Ui.button(root, Rect2(143, 333, 50, 19), "좀비 도감", _bestiary, Ui.TEXT, true, true)

	Slab.lay(root, Rect2(322, 26, 312, 16), 0.6)
	Ui.label(root, Rect2(326, 26, 60, 16), "상점", Ui.TEXT, Ui.FONT)
	_odds()
	for i in g.offers.size():
		_card(i)
	Ui.button(root, Rect2(326, 194, 150, 22), "다시 뽑기  %d$" % g.reroll_price(),
		func(): _try(g.reroll()), Ui.CASH, g.dollars >= g.reroll_price())
	var full := g.player.hp >= g.max_hp()
	var hp := "체력 (%s)" % g.hp_text()
	var price := Data.heal_price(g.night)
	Ui.button(root, Rect2(480, 194, 150, 22), hp if full else "%s  %d$" % [hp, price],
		func(): _try(g.buy_heal()), Ui.CASH, not full and g.dollars >= price)
	_owned()
	var boss := Data.is_boss_night(g.night + 1)
	Ui.button(root, Rect2(326, 324, 304, 28), "%d일째 밤으로%s" % [g.night + 1, "  (%s)" % ("??? 등장" if boss else Data.EVENTS[g.next_event].name) if boss or g.next_event != "" else ""],
		func(): g.leave_shop(), Ui.RED if boss or g.next_event != "" else Ui.TEXT)
	if arming:
		_arm_window()


func _turn(to_tab: int, to_page: int) -> void:
	Sfx.play("click")
	tab = to_tab
	page = to_page
	refresh()


func _arm(open_it: bool) -> void:
	Sfx.play("click")
	arming = open_it
	refresh()


## 생존자 칸에 마우스를 올리면 지금 든 무기와 체력이 보이고, 누르면 무기를 고르는 창이 열린다
func _survivor_tip(r: Rect2) -> void:
	var tip := Control.new()
	tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tip.position = Vector2(r.end.x - 60, r.position.y - 56)
	tip.visible = false
	root.add_child(tip)
	Ui.panel(tip, Rect2(0, 0, 210, 54), Color("1c1f24"), Ui.GOLD)
	Ui.label(tip, Rect2(8, 5, 194, 14), "체력 %d / %d" % [Data.ALLY_HP, Data.ALLY_HP], Color("6fd08a"), Ui.FONT, Ui.SIZE)
	Ui.label(tip, Rect2(8, 20, 194, 14), "총기: " + _held("weapon"), Ui.TEXT, Ui.FONT, Ui.SIZE)
	Ui.label(tip, Rect2(8, 35, 194, 14), "근접 무기: " + _held("melee"), Ui.TEXT, Ui.FONT, Ui.SIZE)
	tip.z_index = 5
	var area := Control.new()
	area.position = r.position
	area.size = Vector2(252, r.size.y)
	area.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	root.add_child(area)
	area.mouse_entered.connect(func(): tip.visible = true)
	area.mouse_exited.connect(func(): tip.visible = false)
	area.gui_input.connect(func(e: InputEvent):
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			_arm.call_deferred(true))


func _held(kind: String) -> String:
	var id := g.ally_gun if kind == "weapon" else g.ally_melee
	return "없음" if id == "" else g.item(kind, id).name


func _icon(parent: Node, id: String, at: Vector2) -> TextureRect:
	var icon := TextureRect.new()
	icon.texture = Art.icon(id)
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.size = Art.ICON
	icon.position = at
	Art.sharpen(icon)
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(icon)
	return icon


func _arm_window() -> void:
	var shade := Ui.panel(root, Ui.FULL, Color(0.02, 0.02, 0.025, 0.75), Color(0, 0, 0, 0))
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	(Ui.panel(root, Rect2(60, 34, 520, 292)).get_theme_stylebox("panel") as Plate).gore = true
	Ui.label(root, Rect2(76, 42, 200, 18), "생존자에게 무기 주기", Ui.TEXT, Ui.FONT)
	Ui.panel(root, Rect2(76, 66, 96, 104), Color("33383e"), Color("4a5058"))
	var who := TextureRect.new()
	who.texture = Art.cut("survivor", Hitbox.SETS.survivor.bare + Hitbox.SETS.survivor.idle, Vector2(72, 72))
	who.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	who.size = Vector2(72, 72) * 1.2
	who.position = Vector2(81, 78)
	Art.sharpen(who)
	root.add_child(who)
	Ui.label(root, Rect2(76, 174, 96, 14), "체력 %d / %d" % [Data.ALLY_HP, Data.ALLY_HP], Color("6fd08a"), Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	for i in 2:
		var kind: String = ["weapon", "melee"][i]
		var id: String = [g.ally_gun, g.ally_melee][i]
		var y := 194 + i * 64
		Ui.panel(root, Rect2(76, y, 96, 60), Color("33383e") if id != "" else Color("1b1d21"), Ui.GOLD if id != "" else Ui.LINE)
		if id != "":
			_icon(root, id, Vector2(92, y - 2))
		Ui.label(root, Rect2(76, y + (45 if id != "" else 22), 96, 14), _held(kind) if id != "" else ["총기 없음", "근접 무기 없음"][i], Ui.TEXT if id != "" else Ui.DIM, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	var y := 66
	for part in [["총기", "weapon", Data.WEAPON_ORDER, g.ally_gun], ["근접 무기", "melee", Data.MELEE_ORDER, g.ally_melee]]:
		Ui.label(root, Rect2(188, y, 100, 14), part[0], Ui.TEXT, Ui.FONT)
		y += 18
		var have: Array = part[2].filter(func(id): return g.owns(part[1], id)).map(func(id): return g.current(part[1], id))
		if have.is_empty():
			Ui.label(root, Rect2(188, y, 300, 18), "없음", Ui.DIM, Ui.FONT, Ui.SIZE)
		for i in have.size():
			var id: String = have[i]
			var mine: bool = g.slots.has(id) if part[1] == "weapon" else g.melee_id == id
			var title: String = g.item(part[1], id).name + (" (주인공)" if mine else "")
			if _width(title) > 86.0:  # 긴 이름은 띄어쓰기를 줄여 칸에 맞춘다
				title = title.replace(" (주인공)", "(주인공)")
			var at := Vector2(188 + (i % 4) * 95, y + (i / 4) * 26)
			Ui.button(root, Rect2(at, Vector2(91, 22)), title, func():
				_try(g.give_ally(part[1], id)), Ui.GOLD if part[3] == id else Ui.TEXT, not mine, true)
		y += maxi(1, ceili(have.size() / 4.0)) * 26 + 8
	Ui.button(root, Rect2(490, 296, 76, 22), "닫기", _arm.bind(false), Ui.GOLD)


func _codex() -> void:
	Sfx.play("click")
	room.visible = false
	Ui.clear(root)
	Ui.codex(root, refresh)


func _bestiary() -> void:
	Sfx.play("click")
	room.visible = false
	Ui.clear(root)
	Bestiary.open(root, refresh)


## 오늘의 등급 확률
func _odds() -> void:
	var c := Data.tier_chances(g.night)
	for i in c.size():
		var x := 354 + i * 47
		var on: bool = c[i] > 0.0
		Ui.label(root, Rect2(x, 26, 24, 16), Data.TIERS[i], Data.TIER_COLORS[i] if on else (Data.TIER_COLORS[i] as Color).darkened(0.45), Ui.FONT, Ui.SIZE)
		Ui.label(root, Rect2(x + 18, 26, 27, 16), "%d%%" % roundi(c[i]), Ui.TEXT if on else Color("5e636b"))


## 마우스가 올라간 무기 줄 번호. 없으면 -1
func pointed(mouse: Vector2) -> int:
	if arming or TABS[tab][1] not in ["weapon", "melee"]:
		return -1
	for i in mini(PER_PAGE, TABS[tab][2].size() - page * PER_PAGE):
		if Rect2(10, 49 + i * 70, 304, 66).has_point(mouse):
			return i
	return -1


## 성능을 보여 줄 줄 번호. 산 무기만 보여 준다. 없으면 -1
func looked(mouse: Vector2, shift: bool) -> int:
	var i := pointed(mouse) if shift else -1
	return i if i >= 0 and g.owns(TABS[tab][1], TABS[tab][2][page * PER_PAGE + i]) else -1


func _row(y: int, kind: String, id: String, stats := false) -> void:
	var have := g.owns(kind, id)
	var evo := g.evo_open(kind, id)
	id = g.current(kind, id)
	var it := g.item(kind, id)
	var star := it.has("evolved")
	var locked := not have and not it.has("daily") and not g.unlocked(kind, id)
	var used := have and (g.slots.has(id) if kind == "weapon" else g.melee_id == id if kind == "melee" else g.pet_id == id if kind == "pet" else false)
	Slab.lay(root, Rect2(10, y, 304, 66), 0.42 if have else 0.58, Ui.HOT if used else Color("9aa1ab") if have else Color(0, 0, 0, 0))
	Slab.lay(root, Rect2(86, y + 2, 226, 62), 0.4)
	if stats:
		_stats(Vector2(88, y + 3), g.weapon_stats(kind, id))
	else:
		var up := 6 if evo or star else 0  # 아래에 진화 칸이 들어갈 자리
		Ui.label(root, Rect2(88, y + 9 - up, 170, 14), it.name, Ui.GOLD if star else Ui.TEXT if have else Color("a4a9b1"), Ui.FONT)
		if evo:
			_evo(y + 46, kind, id)
		Ui.label(root, Rect2(88, y + 26 - int(up * 1.5) - (4 if it.has("gain") else 0), 172, 30), it.desc, Ui.TEXT if have else Ui.DIM, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_LEFT, true)
		if it.has("gain"):
			_gain(Vector2(88, y + 36), it.gain)
	var shelf := Slab.lay(root, Rect2(14, y + 4, 68, 58), 0.88)
	if star:
		shelf.corner = Ui.GOLD
		shelf.tone = Color(0.13, 0.09, 0.035, 0.92)
	elif locked:  # 실루엣이 보이게 뒤를 조금 밝힌다
		shelf.tone = Color(0.2, 0.22, 0.26, 0.92)
	var art := ShopIcon.new()
	art.id = id
	art.locked = locked
	art.area = Rect2() if arming else Rect2(10, y, 304, 66)
	art.position = Vector2(16, y + 5)
	art.modulate = Color.WHITE if have or locked else Color(0.76, 0.76, 0.8)
	art.over = art.area.has_point(root.get_local_mouse_position())  # 다시 그릴 때 빛이 또 스치지 않는다
	art.lift = ShopIcon.RISE if art.over else 0.0
	root.add_child(art)
	if stats:
		Slab.lay(root, Rect2(14, y + 48, 68, 13), 0.7)
	if stats:  # 글이 다섯 줄이라 이름은 그림 위에 적는다
		Ui.label(root, Rect2(14, y + 47, 68, 14), it.name, Ui.GOLD if star else Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	if have and kind == "weapon":
		for i in 2:
			var on: bool = g.slots[i] == id
			Ui.button(root, Rect2(266, y + 12 + i * 22, 42, 19), "%d번" % (i + 1),
				func(): _try(g.set_slot(i, id)), Ui.HOT if on else Ui.TEXT, true, true)
	elif have and kind == "melee":
		var on := g.melee_id == id
		Ui.button(root, Rect2(266, y + 23, 42, 19), "장착 중" if on else "장착", func():
			g.melee_id = id
			if g.ally_melee == id:
				g.ally_melee = ""
			_try(true), Ui.HOT if on else Ui.TEXT, not on, true).add_theme_color_override("font_disabled_color", Ui.HOT.darkened(0.15))
	elif have and kind == "pet":
		var on := g.pet_id == id
		Ui.button(root, Rect2(266, y + (12 if id == "survivor" else 23), 42, 19), "출전 중" if on else "출전", func():
			g.call_pet(id)
			_try(true), Ui.HOT if on else Ui.TEXT, not on, true).add_theme_color_override("font_disabled_color", Ui.HOT.darkened(0.15))
		if id == "survivor":
			Ui.button(root, Rect2(266, y + 34, 42, 19), "무기", _arm.bind(true), Ui.TEXT, on, true)
			if on:
				_survivor_tip(Rect2(10, y, 304, 66))
	elif it.has("daily"):
		_daily(y, id)
	elif have:
		Ui.label(root, Rect2(210, y, 98, 66), "보유 중", Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	else:
		var open := g.unlocked(kind, id)
		var early := kind == "pet" and not g.pet_day(id)
		Ui.button(root, Rect2(260, y + 12, 48, 19), "   %d일째" % Data.PET_DAYS[Data.PET_ORDER.find(id)] if early else ("%d$" if open else "   %d$") % it.price,
			func(): _buy(func(): return g.buy_with_cash(kind, id), _weapon_show.bind(kind, id, false) if kind in ["weapon", "melee"] else _item_show.bind(id, y)), Ui.CASH, open and g.dollars >= it.price, true)
		if not open:
			_lock(Vector2(264, y + 17))
		Ui.button(root, Rect2(260, y + 34, 48, 19), "%dG" % it.gold,
			func(): _buy(func(): return g.buy_with_gold(kind, id), _weapon_show.bind(kind, id, true) if kind in ["weapon", "melee"] else _item_show.bind(id, y, true), true), Ui.GOLD, Save.gold >= it.gold, true)


## 진화해서 얻은 효과. 띄어쓰기에서 줄을 바꾸고, [ ] 안의 조작 키는 색을 달리한다
func _gain(at: Vector2, text: String) -> void:
	var line := [["진화효과: ", Color("c58bff")]]
	var used := _width(line[0][0])
	var key := false
	for word in text.split(" "):
		if used + _width(word) > 174.0:
			_line(root, at, line)
			at.y += 12
			line = []
			used = 0.0
		key = key or word.begins_with("[")
		line.append([word + " ", Ui.HOT if key else Ui.TEXT])
		key = key and not word.ends_with("]")
		used += _width(word + " ")
	_line(root, at, line)


## 진화 칸. 차례가 와야 자물쇠가 풀린다
func _evo(y: int, kind: String, id: String) -> void:
	var price: int = g.item(kind, id + "2").evo
	var turn := g.evo_turn(kind, id)
	Ui.label(root, Rect2(88, y, 30, 17), "진화", Ui.GOLD, Ui.FONT, Ui.SIZE)
	Ui.button(root, Rect2(116, y, 52, 17), ("%d$" if turn else "   %d$") % price, _evolve.bind(kind, id), Ui.CASH, turn and g.dollars >= price, true)
	if not turn:
		_lock(Vector2(120, y + 4))


func _evolve(kind: String, id: String) -> void:
	if not g.evolve(kind, id):
		Pointer.nope()
		return
	g.save_run()
	refresh()
	var show := EvolveShow.new()
	show.from = Hitbox.ICONS.find(id)
	show.to = Hitbox.ICONS.find(id + "2")
	show.title = g.item(kind, id + "2").name
	add_child(show)


## 시프트를 누르고 마우스를 올린 무기의 실제 성능. 최종값 = 기본 + 골드 스탯(노랑) + 상점(하늘색)
func _stats(at: Vector2, rows: Array) -> void:
	for s in rows:
		var fine := pow(10.0, s[4])
		# 화면에 적는 자리에서 먼저 반올림하고 빼야 합이 딱 맞는다
		var a := roundf(s[1] * fine)
		var b := roundf(s[2] * fine)
		var c := roundf(s[3] * fine)
		var line := [[s[0] + " ", Ui.DIM], [_num(c / fine) + s[5], Ui.TEXT]]
		if s[0] == "동시 타격" and c >= Data.NO_LIMIT:
			line.pop_back()
			_endless(at + Vector2(_width(line[0][0]) + 1.0, 4.0))
		if a != b or b != c:
			line.append([" = " + _num(a / fine), Ui.TEXT])
			for it in [[b - a, Ui.GOLD], [c - b, Color("73ccff")]]:
				if it[0] != 0.0:
					line.append([(" + " if it[0] > 0.0 else " - ") + _num(absf(it[0]) / fine), it[1]])
		if s.size() > 6:
			line.append(["   " + s[6].strip_edges() + " ", Ui.DIM])
			line.append([s[7], Ui.TEXT if s[7] == "x%s" % Data.CRIT_MULT else Color("73ccff")])
		_line(root, at, line)
		at.y += 12


## 뫼비우스의 띠. 글씨체에 없는 글자라 도트로 찍는다
func _endless(at: Vector2) -> void:
	const BAND := ["..##.....##..", ".#..#...#..#.", "#....#.#....#", "#.....#.....#", "#....#.#....#", ".#..#...#..#.", "..##.....##.."]
	var c := Control.new()
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.position = at
	root.add_child(c)
	c.draw.connect(func():
		for y in BAND.size():
			for x in BAND[y].length():
				if BAND[y][x] == "#":
					c.draw_rect(Rect2(x, y, 1, 1), Ui.TEXT))


static func _num(v: float) -> String:
	return str(snappedf(v, 0.01)).trim_suffix(".0")


func _input(e: InputEvent) -> void:
	if not visible or not room.visible:  # 도감을 보는 중에는 다시 그리지 않는다
		return
	var shift: bool = e is InputEventKey and e.keycode == KEY_SHIFT and not e.echo
	if shift and e.pressed:  # 안 산 무기 위에서는 누를 때 한 번만 "삑"
		var at := root.get_local_mouse_position()
		if pointed(at) >= 0 and looked(at, true) < 0:
			Pointer.nope()
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode in [KEY_Q, KEY_E]:
		var who := over_active if over_active >= 0 else picked
		if who >= 0:
			_seat(who, 0 if e.physical_keycode == KEY_Q else 1)
	if shift or e is InputEventMouseMotion:
		_look.call_deferred()


func _look() -> void:
	if room.visible and looked(root.get_local_mouse_position(), Input.is_key_pressed(KEY_SHIFT)) != peek:
		refresh()


## 앞의 물건을 아직 안 사서 잠긴 표시
func _lock(at: Vector2) -> void:
	for r in [Rect2(0, 4, 7, 5), Rect2(1, 0, 1, 4), Rect2(5, 0, 1, 4), Rect2(2, 0, 3, 1)]:
		var c := ColorRect.new()
		c.color = Color("858b95")
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.position = at + r.position
		c.size = r.size
		root.add_child(c)


## 소모품 칸: 달러로 사고, 사면 다음 아침까지 닫힌다
func _daily(y: int, id: String) -> void:
	Ui.label(root, Rect2(210, y + 9, 98, 14), "소모품", Ui.DIM, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	var price := Data.daily_price(id, g.night)
	var text := "%d$" % price
	if g.bought.has(id):
		text = "구매 완료"
	elif g.gear.has(id):
		text = "보유 중"
	elif not g.can_buy_daily(id):
		text = "불가"
	Ui.button(root, Rect2(260, y + 27, 48, 19), text, func(): _buy(func(): return g.buy_daily(id), _item_show.bind(id, y)), Ui.CASH, g.can_buy_daily(id) and g.dollars >= price, true)


## 위험한 거래: 공짜지만 대가가 있다
func _curse(r: Rect2, i: int, id: String) -> void:
	_curse_face(root, r, id)
	var x := r.position.x
	var y := r.position.y
	Ui.button(root, Rect2(x + 35, y + 49, 80, 16), "계약", func():
		var o := g.offers[i].duplicate()
		_buy(func(): return g.buy_offer(i), _card_show.bind(o, r)), Color("ff5a50"), true, true)
	_padlock(i, Rect2(x + 118, y + 48, 18, 18))


func _curse_face(on: Node, r: Rect2, id: String) -> void:
	var it: Dictionary = Data.CURSES[id]
	var art := GoreCard.new()
	on.add_child(art)
	art.position = r.position
	art.size = r.size
	var x := r.position.x
	var y := r.position.y
	var bad: String = "대신 " + it.bad
	var up := 5 if _width(bad) > r.size.x - 8.0 else 0  # 대가가 길면 위로 올리고 두 줄로 적는다
	Ui.label(on, Rect2(x, y + 9 - up, r.size.x, 14), it.name, Color("ff5a50"), Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(on, Rect2(x, y + 23 - up - up / 5, r.size.x, 12), it.good, Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(on, Rect2(x + 4, y + (27 if up else 35), r.size.x - 8, 22 if up else 12), bad, Color("e08a80"), Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER, up > 0).add_theme_constant_override("line_spacing", -2)


func _card(i: int) -> void:
	var r := Rect2(326 + (i % 2) * 154, 43 + (i / 2) * 75, 150, 71)
	var o := g.offers[i]
	if o.is_empty():
		Slab.lay(root, r, 0.5)
		Ui.label(root, r, "빈 자리", Color("7c828b"), Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
		return
	var id: String = o.id
	if o.kind == "curse":
		_curse(r, i, id)
		return
	var x := r.position.x
	var y := r.position.y
	var face := Control.new()
	face.mouse_filter = Control.MOUSE_FILTER_IGNORE
	face.position = r.position
	face.size = r.size
	root.add_child(face)
	_face(face, o)
	Ui.button(root, Rect2(x + 88, y + 48, 56, 19), "%d$" % o.price, func():
		var was := o.duplicate()
		_buy(func(): return g.buy_offer(i), _card_show.bind(was, r)), Ui.CASH, g.dollars >= int(o.price))
	_padlock(i, Rect2(x + 69, y + 48, 18, 19))


## 카드의 앞면. plain: 가진 것과 견주지 않고 그 카드만 보인다 (조합 연출)
func _face(on: Control, o: Dictionary, plain := false) -> void:
	var r := Rect2(0, 0, 150, 71)
	var id: String = o.id
	if o.kind == "curse":
		_curse_face(on, r, id)
		return
	var tier := int(o.tier)
	var col: Color = Data.TIER_COLORS[tier]
	var it: Dictionary = Data.PERKS[id] if o.kind == "perk" else Data.ACTIVES[id]
	var kind := "스킬" if it.has("tier") else "능력치"
	var desc := ""
	var owned := false
	if o.kind == "active":
		owned = not plain and g.has_active(id)
		kind = "액티브"
		desc = Data.active_desc(id, tier, g.rank(id) if owned else -1)
	else:
		owned = not plain and it.has("tier") and g.perk(id) > 0.0
		desc = Data.perk_desc(id, tier, 0 if plain else int(g.perk(id)))
	# 사면 조합이 완성되는 카드. 아직 모르는 조합이면 물음표만 보인다
	for s in Data.SYNERGIES if g.combos.size() < Data.COMBO_MAX and not plain else {}:
		var need: Array = Data.SYNERGIES[s].need
		if need.has(id) and Game.part_ready(id, maxi(tier, g.rank(id))) and not g.synergy(s) and need.all(func(p): return p == id or g.has_part(p)):
			kind = "조합: " + (Data.SYNERGIES[s].name if Save.codex.has(s) else "???")
	Ui.panel(on, r, Color(col.darkened(0.84), 0.9), Color(col, 0.75))
	var x := 0.0
	var y := 0.0
	Ui.label(on, Rect2(x + 8, y + 5, 90, 16), it.name, col, Ui.FONT)
	if owned:  # 이미 가진 스킬
		var w := Ui.FONT.get_string_size(it.name, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x
		Ui.label(on, Rect2(x + 9 + w, y + 5, 60, 16), "(업그레이드)", col, Ui.FONT, Ui.SIZE)
	Ui.label(on, Rect2(x + 82, y + 5, 60, 16), Data.TIERS[tier], col, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	Ui.label(on, Rect2(x + 8, y + 21, 136, 26), desc, Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_LEFT, true)
	Ui.label(on, Rect2(x + 8, y + 49, 74, 18), kind, Ui.GOLD if kind.begins_with("조합") else Ui.DIM, Ui.FONT, Ui.SIZE)


const LOCK_ON: Array[String] = [
	"...kkkkk...",
	"..kabbbck..",
	".kabkkkbck.",
	".kbk...kck.",
	".kbk...kck.",
	"kkkkkkkkkkk",
	"kdeeeeeeefk",
	"kefffkfffgk",
	"keffkkkffgk",
	"kfffkkkffgk",
	"kffffkfffgk",
	"kfffgkgffgk",
	"kfggggggghk",
	".kkkkkkkkk."]
const LOCK_OFF: Array[String] = [
	"......kkkkk",
	".....kabbbc",
	"....kabkkkb",
	"....kbk...k",
	"....kbk....",
	"....kbk....",
	"kkkkkkkkk..",
	"kdeeeeeefk.",
	"keffkkffgk.",
	"kfffkkffgk.",
	"kfffkkffgk.",
	"kffggggggk.",
	"kfgggggghk.",
	".kkkkkkkk.."]
const LOCK_TONES := {"k": Color("0b0c0f"), "a": Color("e9edf2"), "b": Color("a9b0ba"), "c": Color("6f7680")}
const LOCK_GOLD := {"d": Color("fff0a8"), "e": Color("ffd257"), "f": Color("d99a2b"), "g": Color("a3661c"), "h": Color("6e4115")}
const LOCK_IRON := {"d": Color("a4abb4"), "e": Color("858c96"), "f": Color("656c76"), "g": Color("4b515a"), "h": Color("363b43")}


## 카드의 자물쇠. 잠그면 노란 자물쇠가 걸리고, 열려 있으면 고리가 벌어진 쇠빛 자물쇠다
func _padlock(i: int, r: Rect2) -> void:
	var on: bool = g.offers[i].has("lock")
	var b := Ui.arrow(root, r, 0, func():
		if g.toggle_lock(i):
			Sfx.play("ready" if g.offers[i].has("lock") else "click", 0.9, 0.0)
			g.save_run()
		else:
			Pointer.nope()
		refresh.call_deferred())
	for c in b.draw.get_connections():
		b.draw.disconnect(c.callable)
	b.draw.connect(func():
		var art := LOCK_ON if on else LOCK_OFF
		var tones := LOCK_TONES.merged(LOCK_GOLD if on else LOCK_IRON)
		var at := ((b.size - Vector2(11, 14)) / 2.0).floor() + Vector2(0, -1 if b.is_hovered() else 0)
		for y in art.size():
			for x in art[y].length():
				if tones.has(art[y][x]):
					var col: Color = tones[art[y][x]]
					b.draw_rect(Rect2(at + Vector2(x, y), Vector2.ONE), col.lightened(0.25) if b.is_hovered() and art[y][x] != "k" else col))


## 지금 가진 것: 계약, 스킬, 능력치, 켜진 조합. 없는 줄은 안 나온다
func _owned() -> void:
	var back := Slab.lay(root, Rect2(326, 221, 304, 82), 0.68)
	var skills := []
	var stats := []
	for id in g.perks:
		var it: Dictionary = Data.PERKS[id]
		if it.has("tier"):
			skills.append(["%s (%s)" % [it.name, Data.TIERS[g.rank(id)]], Data.TIER_COLORS[g.rank(id)], g.rank(id)])
		else:
			stats.append([it.desc % roundi(it.show * g.perk(id)), Data.TIER_COLORS[g.rank(id)], g.rank(id)])
	skills.sort_custom(func(a, b): return a[2] > b[2])
	stats.sort_custom(func(a, b): return a[2] > b[2])
	var box := ScrollBox.lay(root, Rect2(326, 223, 302, 78), scrolled, func(at): scrolled = at)
	var y := 1
	if g.curses.size():
		y += _contracts(box, y)
	if g.actives.size():
		y += _hands(box.inside, y)
	if skills.size():
		y += _section(box.inside, y, "패시브", skills)
	if stats.size():
		y += _section(box.inside, y, "능력치", stats)
	if y == 1:
		Ui.label(box.inside, Rect2(6, 1, 288, 14), "업그레이드 목록 없음", Ui.TEXT, Ui.FONT, Ui.SIZE)
		y += 16
	box.fit(y)
	back.size.y = minf(82.0, y + 3.0)
	g.discover()
	var on: Array = g.combos.map(func(s): return [Data.SYNERGIES[s].name, Ui.GOLD])
	# 글자만큼만 가려서 쉬는 동료가 보이게 한다
	var line := "새 조합 발견! " + found if found != "" else "켜진 조합: 없음" if on.is_empty() else "켜진 조합 5 / 5       " + ", ".join(on.map(func(s): return s[0]))
	Slab.lay(root, Rect2(326, 303, minf(304.0, _width(line) + 14.0), 15), 0.8)
	if found != "":
		Ui.label(root, Rect2(332, 303, 292, 14), "새 조합 발견! " + found, Ui.GOLD, Ui.FONT, Ui.SIZE)
	elif on.is_empty():
		Ui.label(root, Rect2(332, 303, 292, 14), "켜진 조합: 없음", Ui.DIM, Ui.FONT, Ui.SIZE)
	else:
		var row := ScrollBox.lay(root, Rect2(326, 303, 302, 14), 0.0, Callable())
		row.fit(_section(row.inside, 0, "켜진 조합 %d / %d" % [on.size(), Data.COMBO_MAX], on, 82) - 2)


## 위험한 거래로 얻은 것은 핏빛 띠에 따로 적는다. 차지한 높이를 돌려준다
func _contracts(box: ScrollBox, y: int) -> int:
	var lines := [[]]
	var x := 44.0
	for id in g.curses:
		var w := _width(Data.CURSES[id].name)
		if x + w > 292.0:
			lines.append([])
			x = 44.0
		lines[-1].append([id, x, w])
		x += w + 12
	for i in lines.size():
		var band := BloodBand.new()
		band.position = Vector2(1, y - 2 + i * 15)
		band.size = Vector2(300, 20)
		band.mouse_filter = Control.MOUSE_FILTER_IGNORE
		box.inside.add_child(band)
	Ui.label(box.inside, Rect2(6, y, 40, 14), "계약", Color("ff8a78"), Ui.FONT, Ui.SIZE)
	for i in lines.size():
		for q in lines[i]:
			var it: Dictionary = Data.CURSES[q[0]]
			Ui.label(box.inside, Rect2(q[1], y + i * 15, q[2] + 2, 14), it.name, Color("ffd6c8"), Ui.FONT, Ui.SIZE)
			_tip(Rect2(q[1] - 3, y - 1 + i * 15, q[2] + 6, 16), [[[it.name, Color("ff5a50")]], [[it.good, Ui.TEXT]], [["대신 " + it.bad, Color("e08a80")]]], Color("ff5a50"), box)
	return lines.size() * 15 + 2


## 제목과 목록 한 덩이를 그리고 차지한 높이를 돌려준다
## 가진 액티브. 하나를 누르고 다른 하나를 누르면 자리가 바뀐다. 마우스를 올리고 Q나 E를 눌러도 된다
func _hands(parent: Node, y: int) -> int:
	Ui.label(parent, Rect2(6, y, 38, 14), "액티브", Ui.DIM, Ui.FONT, Ui.SIZE)
	var at := Vector2(44, y)
	for i in g.actives.size():
		var id: String = g.actives[i].id
		var key: String = ["Q", "E", ""][mini(i, 2)]
		var text := "%s (%s)" % [Data.ACTIVES[id].name, Data.TIERS[g.rank(id)]]
		var wide := _width(text) + (20.0 if key != "" else 10.0)
		if at.x + wide > 296.0:
			at = Vector2(44, at.y + 17)
		var b := Ui.button(parent, Rect2(at + Vector2(0, 0), Vector2(wide, 15)), "", _pick.bind(i), Data.TIER_COLORS[g.rank(id)], true, true)
		if picked == i:
			b.add_theme_stylebox_override("normal", b.get_theme_stylebox("hover"))
		b.mouse_entered.connect(func(): over_active = i)
		b.mouse_exited.connect(func(): over_active = -1 if over_active == i else over_active)
		b.draw.connect(func():
			var x := 5.0
			if key != "":  # 글쇠 모양의 작은 칸
				b.draw_rect(Rect2(3, 2, 11, 11), Color("0d0e11"))
				b.draw_rect(Rect2(4, 3, 9, 8), Ui.HOT)
				b.draw_rect(Rect2(4, 11, 9, 1), Color("8a5a24"))
				b.draw_string(Ui.FONT, Vector2(9.0 - _width(key) / 2.0, 10), key, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, Color("1a1410"))
				x = 16.0
			b.draw_string(Ui.FONT, Vector2(x, 11), text, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, Data.TIER_COLORS[g.rank(id)]))
		at.x += wide + 4.0
	return int(at.y) - y + 18


func _pick(i: int) -> void:
	if picked < 0:
		picked = i
		Sfx.play("click")
	elif picked == i:
		picked = -1
		Sfx.play("click", 0.6)
	else:
		_seat(picked, i)
		return
	refresh.call_deferred()


func _seat(a: int, b: int) -> void:
	picked = -1
	if g.swap_actives(a, b):
		Sfx.play("ready", 0.9, 0.0)
		g.save_run()
	refresh.call_deferred()


func _section(parent: Node, y: int, title: String, items: Array, indent := 38) -> int:
	Ui.label(parent, Rect2(6, y, indent, 14), title, Ui.DIM, Ui.FONT, Ui.SIZE)
	var lines := pack(items, 288.0 - indent)
	for i in lines.size():
		_line(parent, Vector2(6 + indent, y + i * 14), lines[i])
	return lines.size() * 14 + 2


static func _width(s: String) -> float:
	return Ui.FONT.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x


## 이름 가운데서 끊기지 않게 줄을 나눈다. 물건 하나는 [글, 색]
static func pack(items: Array, room: float) -> Array:
	var lines := [[]]
	var used := 0.0
	for i in items.size():
		var text: String = items[i][0] + (", " if i < items.size() - 1 else "")
		if used > 0.0 and used + _width(text.strip_edges()) > room:
			lines.append([])
			used = 0.0
		lines[-1].append([text, items[i][1]])
		used += _width(text)
	return lines


func _line(parent: Node, at: Vector2, line: Array) -> void:
	for it in line:
		var w := _width(it[0])
		Ui.label(parent, Rect2(at, Vector2(w + 2, 14)), it[0], it[1], Ui.FONT, Ui.SIZE)
		at.x += w


## r에 마우스를 올리면 위에 뜨는 설명
func _tip(r: Rect2, lines: Array, edge: Color, box: ScrollBox) -> void:
	var w := 0.0
	for s in lines:
		w = maxf(w, s.reduce(func(sum, it): return sum + _width(it[0]), 0.0))
	var size := Vector2(w + 16, lines.size() * 14 + 8)
	var tip := Ui.panel(root, Rect2(Vector2(clampf(box.position.x + r.position.x, 326, 630 - size.x), box.position.y - size.y - 3), size), Color("1c1f24"), edge)
	tip.z_index = 5
	tip.visible = false
	for i in lines.size():
		_line(tip, Vector2(8, 4 + i * 14), lines[i])
	var area := Control.new()
	area.position = r.position
	area.size = r.size
	area.mouse_filter = Control.MOUSE_FILTER_PASS  # 휠은 창이 받는다
	box.inside.add_child(area)
	area.mouse_entered.connect(func(): tip.visible = true)
	area.mouse_exited.connect(func(): tip.visible = false)
