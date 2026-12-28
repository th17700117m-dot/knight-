class_name Shop
extends CanvasLayer
## 밤 사이 상점. 살 때마다 화면을 통째로 다시 그린다.

var g: Game
var root := Control.new()
var found := ""  ## 방금 알아낸 조합


func _ready() -> void:
	layer = 10
	root.size = Vector2(640, 360)
	add_child(root)
	visible = false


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
	Ui.panel(root, Rect2(0, 0, 640, 360), Color("12111e"), Color("12111e"))
	Ui.label(root, Rect2(10, 4, 220, 20), "%d일째 아침" % g.night, Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(380, 4, 120, 20), "$%d" % g.dollars, Ui.CASH, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_RIGHT)
	Ui.label(root, Rect2(510, 4, 120, 20), "%dG" % Save.gold, Ui.GOLD, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_RIGHT)

	Ui.label(root, Rect2(10, 26, 60, 16), "무기", Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(50, 26, 262, 16), "골드로는 아무거나 바로 산다 (이번 판만)", Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_RIGHT)
	var y := 43
	for id in Data.WEAPON_ORDER:
		_row(y, "weapon", id)
		y += 20
	Ui.label(root, Rect2(10, y, 60, 16), "장비", Ui.TEXT, Ui.BOLD)
	y += 17
	for id in Data.GEAR_ORDER:
		_row(y, "gear", id)
		y += 20

	Ui.label(root, Rect2(326, 26, 60, 16), "오늘 물건", Ui.TEXT, Ui.BOLD)
	_odds()
	for i in g.offers.size():
		_card(i)
	Ui.button(root, Rect2(326, 194, 150, 22), "다시 뽑기  $%d" % g.reroll_price(),
		func(): _try(g.reroll()), Ui.CASH, g.dollars >= g.reroll_price())
	var full := g.player.hp >= g.max_hp()
	Ui.button(root, Rect2(480, 194, 150, 22), "치료 못 함" if g.curses.has("flesh") else "체력 가득" if full else "치료 +%d  $%d" % [Data.HEAL_AMOUNT, Data.HEAL_PRICE],
		func(): _try(g.buy_heal()), Ui.CASH, not g.curses.has("flesh") and not full and g.dollars >= Data.HEAL_PRICE)
	_owned()
	var boss := Data.is_boss_night(g.night + 1)
	Ui.button(root, Rect2(326, 324, 304, 28), "%d일째 밤으로%s" % [g.night + 1, "  (%s)" % (Data.BOSS_NAMES[g.night + 1] if boss else Data.EVENTS[g.next_event].name) if boss or g.next_event != "" else ""],
		func(): g.leave_shop(), Ui.RED if boss or g.next_event != "" else Ui.TEXT)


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
	Ui.panel(root, Rect2(10, y, 304, 19), Color("26263c") if have else Ui.PANEL, Data.TIER_COLORS[tier] if have else Ui.LINE)
	Ui.label(root, Rect2(16, y, 66, 19), it.name, Data.TIER_COLORS[tier] if have else Ui.DIM, Ui.BOLD)
	Ui.label(root, Rect2(84, y, 122, 19), it.desc, Ui.DIM, Ui.SMALL, 10)
	if have and kind == "weapon":
		for i in 2:
			var on: bool = g.slots[i] == id
			Ui.button(root, Rect2(212 + i * 50, y + 2, 48, 15), "%d번 %s" % [i + 1, "듦" if on else "칸"],
				func(): _try(g.set_slot(i, id)), Ui.GOLD if on else Ui.TEXT, true, true)
	elif have:
		Ui.label(root, Rect2(210, y, 98, 19), "보유 중", Ui.TEXT, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_RIGHT)
	else:
		Ui.button(root, Rect2(262, y + 2, 48, 15), "%dG" % it.gold,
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
	var kind := "장비"
	var desc: String = it.desc
	var sold: bool = o.kind == "gear" and g.gear.has(id)
	if o.kind == "weapon":
		kind = "무기"
		var up := 20 * (tier - int(it.tier))
		if g.weapons.has(id):
			sold = int(g.tiers[id]) >= tier
			desc = "가진 총을 %s 등급으로 올린다. 기본보다 피해 +%d%%" % [Data.TIERS[tier], up]
		elif up > 0:
			desc += ". 피해 +%d%%" % up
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
	Ui.label(root, Rect2(332, 223, 292, 50), ", ".join(list) if list.size() else "아직 산 강화가 없다",
		Ui.TEXT, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_LEFT, true).clip_text = true
	var on := Data.SYNERGIES.keys().filter(func(s): return g.synergy(s)).map(func(s): return Data.SYNERGIES[s].name)
	var text := "켜진 조합: " + (", ".join(on) if on.size() else "없음")
	if found != "":
		text = "새 조합 발견! " + found
	Ui.label(root, Rect2(332, 276, 292, 26), text, Ui.GOLD if on.size() else Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_LEFT, true)
	Ui.label(root, Rect2(332, 303, 292, 14), "조합 도감 %d / %d (메뉴에서 볼 수 있다)" % [Save.codex.size(), Data.SYNERGIES.size()], Ui.DIM, Ui.SMALL, 10)
