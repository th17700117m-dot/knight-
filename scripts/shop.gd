class_name Shop
extends CanvasLayer
## 밤 사이 상점. 살 때마다 화면을 통째로 다시 그린다.

var g: Game
var root := Control.new()
## 왼쪽 목록: 이름, 종류, 물건들
const TABS := [["총", "weapon", Data.WEAPON_ORDER], ["근접", "melee", Data.MELEE_ORDER], ["장비", "gear", Data.GEAR_ORDER]]
const PER_PAGE := 4
var tab := 0
var page := 0
var found := ""  ## 방금 알아낸 조합


func _ready() -> void:
	layer = 10
	root.size = Vector2(640, 360)
	add_child(root)
	visible = false
	Ui.center(self)
	get_window().size_changed.connect(func(): Ui.center(self))


func open() -> void:
	visible = true
	found = ""
	refresh()
	if g.offers.any(func(o): return not o.is_empty() and int(o.tier) >= 4):
		Sfx.play("gold")


func close() -> void:
	visible = false


func _try(ok: bool, gold := false) -> void:
	if ok:
		for id in g.discover():
			found = Data.SYNERGIES[id].name
			gold = true
		g.save_run()
	Sfx.play(("gold" if gold else "buy") if ok else "deny", 1.0, 0.0)
	refresh()


func refresh() -> void:
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color("12111e"), Color("12111e"))
	Ui.label(root, Rect2(10, 4, 220, 20), "%d일째 아침" % g.night, Ui.TEXT, Ui.BOLD)
	var gold := "G%d" % Save.gold
	var left := 630.0 - Ui.BOLD.get_string_size(gold, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x
	Ui.label(root, Rect2(left - 1, 4, 631 - left, 20), gold, Ui.GOLD, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_RIGHT)
	Ui.label(root, Rect2(left - 132, 4, 120, 20), "$%d" % g.dollars, Ui.CASH, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_RIGHT)

	for i in TABS.size():
		var on := tab == i
		if on:
			Ui.panel(root, Rect2(10 + i * 102, 26, 100, 18), Color("3d3a60"), Ui.GOLD)
		Ui.button(root, Rect2(10 + i * 102, 26, 100, 18), TABS[i][0], _turn.bind(i, 0), Ui.GOLD if on else Ui.DIM)
	var list: Array = TABS[tab][2]
	var pages := ceili(list.size() / float(PER_PAGE))
	for i in mini(PER_PAGE, list.size() - page * PER_PAGE):
		_row(49 + i * 70, TABS[tab][1], list[page * PER_PAGE + i])
	if pages > 1:
		Ui.button(root, Rect2(196, 333, 24, 19), "<", _turn.bind(tab, posmod(page - 1, pages)))
		Ui.label(root, Rect2(220, 333, 70, 19), "%d / %d" % [page + 1, pages], Ui.TEXT, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
		Ui.button(root, Rect2(290, 333, 24, 19), ">", _turn.bind(tab, posmod(page + 1, pages)))

	Ui.button(root, Rect2(10, 333, 130, 19), "조합 도감  %d / %d" % [Save.codex.size(), Data.SYNERGIES.size()], _codex)

	Ui.label(root, Rect2(326, 26, 60, 16), "상점", Ui.TEXT, Ui.BOLD)
	_odds()
	for i in g.offers.size():
		_card(i)
	Ui.button(root, Rect2(326, 194, 150, 22), "다시 뽑기  $%d" % g.reroll_price(),
		func(): _try(g.reroll()), Ui.CASH, g.dollars >= g.reroll_price())
	var full := g.player.hp >= g.max_hp()
	var hp := "체력 (%d%%)" % (100 if full else clampi(roundi(g.player.hp / g.max_hp() * 100.0), 1, 99))
	var price := Data.heal_price(g.night)
	Ui.button(root, Rect2(480, 194, 150, 22), hp if full else hp + "  치료 불가" if g.curses.has("flesh") else "%s  $%d" % [hp, price],
		func(): _try(g.buy_heal()), Ui.CASH, not g.curses.has("flesh") and not full and g.dollars >= price)
	_owned()
	var boss := Data.is_boss_night(g.night + 1)
	Ui.button(root, Rect2(326, 324, 304, 28), "%d일째 밤으로%s" % [g.night + 1, "  (%s)" % (Data.BOSS_NAMES[g.night + 1] if boss else Data.EVENTS[g.next_event].name) if boss or g.next_event != "" else ""],
		func(): g.leave_shop(), Ui.RED if boss or g.next_event != "" else Ui.TEXT)


func _turn(to_tab: int, to_page: int) -> void:
	Sfx.play("click")
	tab = to_tab
	page = to_page
	refresh()


func _codex() -> void:
	Sfx.play("click")
	Ui.clear(root)
	Ui.codex(root, refresh)


## 오늘의 등급 확률
func _odds() -> void:
	var c := Data.tier_chances(g.night)
	for i in c.size():
		Ui.label(root, Rect2(414 + i * 36, 26, 36, 16), "%d%%" % roundi(c[i]),
			Data.TIER_COLORS[i] if c[i] > 0.0 else Color("3b3956"), Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_RIGHT)


func _row(y: int, kind: String, id: String) -> void:
	var it := g.item(kind, id)
	var have := g.owns(kind, id)
	var tier: int = g.tiers[id] if have and kind == "weapon" else it.tier
	Ui.panel(root, Rect2(10, y, 304, 66), Color("26263c") if have else Ui.PANEL, Data.TIER_COLORS[tier] if have else Ui.LINE)
	Ui.label(root, Rect2(88, y + 9, 170, 14), it.name, Data.TIER_COLORS[tier] if have else Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(88, y + 26, 172, 30), it.desc, Ui.TEXT if have else Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_LEFT, true)
	Ui.panel(root, Rect2(14, y + 4, 68, 58), Color("3a3954"), Color("4a4866"))
	var icon := TextureRect.new()
	icon.texture = AtlasTexture.new()
	icon.texture.atlas = preload("res://art/icons.png")
	icon.texture.region = Rect2(Hitbox.ICONS.find(id) * 64, 0, 64, 56)
	icon.position = Vector2(16, y + 5)
	icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	icon.modulate = Color.WHITE if have else Color(0.72, 0.72, 0.8)
	root.add_child(icon)
	if have and kind == "weapon":
		for i in 2:
			var on: bool = g.slots[i] == id
			Ui.button(root, Rect2(266, y + 12 + i * 22, 42, 19), "%d번" % (i + 1),
				func(): _try(g.set_slot(i, id)), Ui.GOLD if on else Ui.TEXT, true, true)
	elif have and kind == "melee":
		var on := g.melee_id == id
		Ui.button(root, Rect2(266, y + 23, 42, 19), "장착 중" if on else "장착", func():
			g.melee_id = id
			_try(true), Ui.GOLD if on else Ui.TEXT, not on, true)
	elif have:
		Ui.label(root, Rect2(210, y, 98, 66), "보유 중", Ui.TEXT, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_RIGHT)
	else:
		Ui.button(root, Rect2(266, y + 23, 42, 19), "G%d" % it.gold,
			func(): _try(g.buy_with_gold(kind, id), true), Ui.GOLD, Save.gold >= it.gold, true)


## 위험한 거래: 공짜지만 대가가 있다
func _curse(r: Rect2, i: int, id: String) -> void:
	var it: Dictionary = Data.CURSES[id]
	var art := GoreCard.new()
	root.add_child(art)
	art.position = r.position
	art.size = r.size
	var x := r.position.x
	var y := r.position.y
	Ui.label(root, Rect2(x, y + 9, r.size.x, 14), it.name, Color("ff5a50"), Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(root, Rect2(x, y + 23, r.size.x, 12), it.good, Ui.TEXT, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(root, Rect2(x, y + 35, r.size.x, 12), "대신 " + it.bad, Color("e08a80"), Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.button(root, Rect2(x + 35, y + 49, 80, 16), "받아들인다", func():
		_try(g.buy_offer(i))
		Sfx.play("roar")
		var splash := GoreCard.new()
		splash.burst = true
		splash.size = Vector2(640, 360)
		add_child(splash), Color("ff5a50"), true, true)


func _card(i: int) -> void:
	var r := Rect2(326 + (i % 2) * 154, 43 + (i / 2) * 75, 150, 71)
	var o := g.offers[i]
	if o.is_empty():
		Ui.panel(root, r, Color("161524"), Color("24223a"))
		Ui.label(root, r, "빈 자리", Color("4a4764"), Ui.FONT, 12, HORIZONTAL_ALIGNMENT_CENTER)
		return
	var id: String = o.id
	if o.kind == "curse":
		_curse(r, i, id)
		return
	var tier := int(o.tier)
	var col: Color = Data.TIER_COLORS[tier]
	var it: Dictionary = Data.PERKS[id] if o.kind == "perk" else (Data.ACTIVES[id] if o.kind == "active" else g.item(o.kind, id))
	var kind := "근접" if o.kind == "melee" else "장비"
	var desc: String = it.desc
	var sold: bool = o.kind in ["gear", "melee"] and g.owns(o.kind, id)
	if o.kind == "weapon":
		kind = "총"
		var up := 20 * (tier - int(it.tier))
		if g.weapons.has(id):
			sold = int(g.tiers[id]) >= tier
			desc = "가진 총을 %s 등급으로 올린다" % Data.TIERS[tier]
			kind = "공격력 +%d%%" % up
		elif up > 0:
			kind = "공격력 +%d%%" % up
	elif o.kind == "perk":
		kind = "스킬" if it.has("tier") else "능력치"
		if not it.has("tier"):
			desc = it.desc % roundi(it.show * Data.TIER_POWER[tier])
	elif o.kind == "active":
		var lv := g.active_level(id)
		kind = "액티브" if lv == 0 else "액티브 %d단계" % (lv + 1)
		sold = lv == 0 and g.actives.size() >= 2
	# 사면 조합이 완성되는 카드. 아직 모르는 조합이면 물음표만 보인다
	for s in Data.SYNERGIES:
		var need: Array = Data.SYNERGIES[s].need
		if need.has(id) and not g.synergy(s) and need.all(func(p): return p == id or g.has_part(p)):
			kind = "조합 " + (Data.SYNERGIES[s].name if Save.codex.has(s) else "???")
	Ui.panel(root, r, col.darkened(0.82), col)
	var x := r.position.x
	var y := r.position.y
	Ui.label(root, Rect2(x + 6, y + 3, 90, 16), it.name, col, Ui.BOLD)
	Ui.label(root, Rect2(x + 84, y + 3, 60, 16), Data.TIERS[tier], col, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_RIGHT)
	Ui.label(root, Rect2(x + 6, y + 20, 138, 26), desc, Ui.TEXT, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_LEFT, true)
	Ui.label(root, Rect2(x + 6, y + 49, 76, 18), kind, Ui.GOLD if kind.begins_with("조합") else Ui.DIM, Ui.SMALL, 10)
	Ui.button(root, Rect2(x + 84, y + 48, 60, 19), ("칸 없음" if o.kind == "active" else "보유 중") if sold else "$%d" % o.price,
		func(): _try(g.buy_offer(i)), Ui.CASH, not sold and g.dollars >= int(o.price))


func _owned() -> void:
	Ui.panel(root, Rect2(326, 220, 304, 100))
	var list := PackedStringArray()
	for c in g.curses:
		list.append(Data.CURSES[c].name)
	for a in g.actives:
		list.append("%s %d단계" % [Data.ACTIVES[a.id].name, a.level])
	for id in g.perks:
		var it: Dictionary = Data.PERKS[id]
		list.append("%s %d단계" % [it.name, g.perk(id)] if it.has("tier") else it.desc % roundi(it.show * g.perk(id)))
	Ui.label(root, Rect2(332, 224, 292, 60), ", ".join(list) if list.size() else "업그레이드 목록 없음",
		Ui.TEXT, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_LEFT, true).clip_text = true
	var on := Data.SYNERGIES.keys().filter(func(s): return g.synergy(s)).map(func(s): return Data.SYNERGIES[s].name)
	var text := "켜진 조합: " + (", ".join(on) if on.size() else "없음")
	if found != "":
		text = "새 조합 발견! " + found
	Ui.label(root, Rect2(332, 288, 292, 26), text, Ui.GOLD if on.size() else Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_LEFT, true)
