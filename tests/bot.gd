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
	if near == null:
		i.move = signf(200.0 - p.x) if absf(200.0 - p.x) > 20.0 else 0.0
		return
	var d := near.x - p.x
	# 사람처럼 조준이 흔들리고, 가끔 손을 뗀다. 중갑은 다리부터 노린다
	var part := near.part_rect("legs" if near.type == "armor" else "body").get_center()
	i.aim = part + Vector2(0, randf_range(-26, 26) * absf(d) / 200.0)
	i.fire = absf(d) < 340.0 and randf() < 0.7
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
	for id in Data.WEAPON_ORDER:
		g.buy_with_cash("weapon", id)
	for id in ["knife", "bat"]:
		g.buy_with_cash("melee", id)
	for id in ["roll", "vest"]:
		g.buy_with_cash("gear", id)
	for round in 3:
		for i in g.offers.size():
			if not g.offers[i].is_empty():
				g.buy_offer(i)
		if g.dollars < 400 or not g.reroll():
			break
	# 비싼 총 두 자루를 든다
	var best := g.weapons.duplicate()
	best.sort_custom(func(a, b): return Data.WEAPONS[a].price > Data.WEAPONS[b].price)
	for i in mini(2, best.size()):
		g.set_slot(i, best[i])
