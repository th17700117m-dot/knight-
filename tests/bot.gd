class_name TestBot
extends RefCounted
## 사람 대신 게임을 해 보는 봇. 규칙이 끝까지 돌아가는지 확인하는 용도다.


static func play(g: Game) -> void:
	var p := g.player
	var near: Zombie = null
	for z in g.zombies:
		if near == null or absf(z.x - p.x) < absf(near.x - p.x):
			near = z
	var i := g.input
	i.fire = false
	i.move = 0.0
	i.move_y = 0.0
	for n in 3:  # 살 때마다 정해 둔 자리에 깐다
		g.place("mine", Vector2(Data.MINE_X[n], randf_range(0.2, 0.8) * Data.DEPTH))
		g.place("wire", Vector2(Data.WIRE_X, (n * 2 + 1) * Data.CELL.y))
		g.place("barricade", Vector2(Data.BAR_X, (n * 2 + 1) * Data.CELL.y))
	if near == null:
		i.move = signf(200.0 - p.x) if absf(200.0 - p.x) > 20.0 else 0.0
		return
	var d := near.x - p.x
	# 사람처럼 조준이 흔들리고, 가끔 손을 뗀다. 중갑은 다리부터 노린다
	var part := near.part_rect("legs" if near.type == "armor" else "body").get_center()
	i.aim = part + Vector2(0, randf_range(-26, 26) * absf(d) / 200.0)
	i.fire = absf(d) < 340.0 and randf() < 0.7
	if (g.melee() if p.melee_out else Data.WEAPONS[p.weapon]).has("charge"):  # 모으는 무기는 1초쯤 눌렀다 놓는다
		i.fire = absf(d) < 340.0 and fmod(g.time_played, 1.1) < 1.0
	# 장전 중에 붙으면 근접을 들고, 떨어지면 다시 총을 든다
	if absf(d) < 46.0 and p.reload_t > 0.0:
		p.draw_melee(g)
	elif absf(d) > 80.0 and p.melee_out:
		p.equip(p.weapon, g)
	i.q = g.zombies.size() > 5
	i.e = g.zombies.size() > 8 or p.reload_t > 0.0
	for k in g.actives.size():
		if g.actives[k].id == "aid":
			i["q" if k == 0 else "e"] = p.hp < g.max_hp() * 0.5
	if g.aiming >= 0:  # 겨눈 자리에 던진다
		i.q = false
		i.e = false
		i.fire = g.aim_armed
	for a in g.acids:
		if Game.floor_dist(a.to, p.x, p.d) < Data.ACID_RADIUS + 8.0 and a.t > 0.5:
			i.move = -1.0 if p.x > 120.0 else 1.0
	if absf(d) < 150.0:
		i.move = -signf(d)
		if p.x < Data.WALL_X + 30.0:  # 벽에 몰리면 굴러서 빠져나간다
			i.move = 1.0 if absf(d) < 40.0 else 0.0
		i.dash = absf(d) < 50.0
		i.move_y = signf(p.d - near.d) if absf(p.d - near.d) > 1.0 else 1.0
		if (p.d < 4.0 and i.move_y < 0.0) or (p.d > Data.DEPTH - 4.0 and i.move_y > 0.0):
			i.move_y = 0.0
	elif p.x < 250.0:
		i.move = 1.0
	if p.reload_t > 0.0 or (p.weapon == "laser" and p.overheated):
		var other: String = g.slots[1 - g.slots.find(p.weapon)]
		if other != "" and int(p.ammo[other]) > 0:
			g.swap_weapon()
	for s in g.shots:
		if absf(s.p.x - p.x) < 60.0:
			i.dash = true
			i.move_y = 1.0 if p.d < Data.DEPTH * 0.5 else -1.0
	for w in g.waves:
		if absf(w.x - p.x) < 34.0:
			i.jump = true


static func buy(g: Game) -> void:
	while g.player.hp < g.max_hp() * 0.8 and g.buy_heal():
		pass
	# 총을 순서대로 모으고, 남는 돈으로 능력치를 산다
	var had := g.dollars
	var guns: float = g.get_meta("guns", 0.0)
	var other: float = g.get_meta("other", 0.0)
	for id in Data.WEAPON_ORDER:
		g.buy_with_cash("weapon", id)
	for id in Data.WEAPON_ORDER:
		g.evolve("weapon", id, false)
	guns += had - g.dollars
	had = g.dollars
	for id in ["knife", "bat"]:
		g.buy_with_cash("melee", id)
	for id in ["roll", "vest"]:
		g.buy_with_cash("gear", id)
	# 번 돈의 60%는 총에 쓰려고 남겨 둔다
	for round in 3:
		for i in g.offers.size():
			if not g.offers[i].is_empty() and other + had - g.dollars + int(g.offers[i].price) < 0.4 * (guns + other + had):
				g.buy_offer(i)
		if g.dollars < 400 or other + had - g.dollars > 0.38 * (guns + other + had) or not g.reroll():
			break
	# 비싼 총 두 자루를 든다
	g.set_meta("guns", guns)
	g.set_meta("other", other + had - g.dollars)
	var best := g.weapons.duplicate()
	best.sort_custom(func(a, b): return _worth(a) > _worth(b))
	for i in mini(2, best.size()):
		g.set_slot(i, best[i])


static func _worth(id: String) -> int:
	var w: Dictionary = Data.WEAPONS[id]
	return int(w.price) + (3000 if w.has("evolved") else 0)
