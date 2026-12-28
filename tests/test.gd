extends Node
## 실행: godot --headless res://tests/test.tscn

const RUNS := 2

var fails := 0
var checks := 0


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		fails += 1
		printerr("실패: ", what)


func new_game(resume := false) -> Game:
	if not resume:
		Save.run = {}
	var g := Game.new()
	g.bot = func(): pass
	add_child(g)
	g.set_process(false)
	return g


func _ready() -> void:
	Save.path = "user://test_save.json"
	DirAccess.remove_absolute(Save.path)
	Save.load_game()
	_save_rules()
	_shop_rules()
	_combat_rules()
	_v2_rules()
	_v3_rules()
	_review_rules()
	_daily_rules()
	_cash_rules()
	_spear_rules()
	_rank_rules()
	_order_rules()
	_full_runs()
	for spare in ["", ".bak", ".tmp", ".broken"]:
		DirAccess.remove_absolute(Save.path + spare)
	print("검사 %d개, 실패 %d개" % [checks, fails])
	get_tree().quit(1 if fails else 0)


func _save_rules() -> void:
	Save.add_gold(100)
	check(Save.upgrade("atk") and Save.gold == 100 - Data.stat_cost(0), "스탯 강화가 골드를 쓴다")
	Save.load_game()
	check(Save.gold == 96 and Save.stats.atk == 1, "저장했다 불러오면 그대로다")
	var f := FileAccess.open(Save.path, FileAccess.WRITE)
	f.store_string("{깨짐")
	f.close()
	Save.load_game()
	check(Save.gold == 100 and Save.recovered and FileAccess.file_exists(Save.path + ".broken"), "깨진 저장은 예비 저장에서 되살린다")
	Save.add_gold(5)
	Save.load_game()
	check(Save.gold == 105 and not Save.recovered, "되살린 뒤 다시 저장하면 멀쩡하다")
	DirAccess.rename_absolute(Save.path, Save.path + ".tmp")
	Save.load_game()
	check(Save.gold == 105 and Save.recovered, "바꿔치기하다 꺼져도 기록이 남는다")
	for spare in ["", ".tmp", ".bak", ".broken"]:
		DirAccess.remove_absolute(Save.path + spare)
	Save.load_game()
	check(Save.gold == 0 and Save.stats.atk == 0, "저장이 하나도 없으면 새로 시작한다")
	Save.fps = 144
	for i in 3000:  # 오래 해도 파일이 안 커지고 숫자가 안 어긋난다
		Save.wins += 1
		Save.gold += 7
		if i % 100 == 0:
			Save.save_game()
	Save.save_game()
	Save.load_game()
	check(Save.wins == 3000 and Save.gold == 21000 and Save.fps == 144 and FileAccess.get_file_as_bytes(Save.path).size() < 2000, "오래 해도 기록이 그대로다")
	Save.fps = 60
	DirAccess.remove_absolute(Save.path + ".bak")
	f = FileAccess.open(Save.path, FileAccess.WRITE)
	f.store_string('{"gold": 50, "stats": {"atk": 2}, "run": {"night": 8, "kills": 100, "bosses": 0, "weapons": ["minigun"]}}')
	f.close()
	Save.load_game()
	check(Save.run.is_empty() and Save.gold > 50 and Save.stats.atk == 2, "옛 버전 저장은 골드와 스탯을 살린다")
	for spare in ["", ".bak"]:
		DirAccess.remove_absolute(Save.path + spare)
	Save.load_game()


func _shop_rules() -> void:
	var g := new_game()
	g.dollars = 10000
	Save.gold = 40
	check(g.buy_with_gold("weapon", "rifle") and Save.gold == 15, "골드는 진열에 없는 총도 산다")
	check(not g.buy_with_gold("weapon", "rifle"), "같은 무기를 두 번 못 산다")
	check(not g.buy_with_gold("weapon", "lmg") and Save.gold == 15, "골드가 모자라면 못 산다")
	check(g.slots == (["pistol", "rifle"] as Array[String]), "새로 산 총은 빈 칸에 끼워진다")
	check(g.set_slot(0, "rifle") and g.slots == (["rifle", "pistol"] as Array[String]), "같은 총을 고르면 두 칸을 맞바꾼다")
	check(not g.set_slot(0, "lmg"), "없는 총은 못 끼운다")
	g.night = 10
	check(not g.buy_heal(), "체력이 100%면 치료를 못 산다")
	g.player.hp = 50.0
	check(g.buy_heal() and g.player.hp == 55.0 and g.dollars == 9970, "치료는 5%씩, 10일째엔 30달러")
	check(Data.heal_price(20) > Data.heal_price(10), "날이 갈수록 치료가 비싸다")
	g.dollars = 10000
	g.player.hp = 100.0
	g.night = 1
	g.offers.assign([{"kind": "perk", "id": "hp", "tier": 5, "price": 520}, {"kind": "perk", "id": "dmg", "tier": 4, "price": 340},
		{"kind": "perk", "id": "boom", "tier": 3, "price": 99999}, {"kind": "perk", "id": "fire", "tier": 2, "price": 140}])
	var hp := g.max_hp()
	check(g.buy_offer(0) and g.max_hp() == hp + 72.0 and g.dollars == 9480, "신화 능력치는 6칸이 오른다")
	check(not g.buy_offer(0), "같은 카드를 두 번 못 산다")
	check(g.buy_offer(1) and g.perk("dmg") == 4.0, "전설 능력치는 4칸이 오른다")
	check(not g.buy_offer(2) and g.perk("boom") == 0.0, "달러가 모자라면 못 산다")
	for day in [1, 15, 30]:
		var c := Data.tier_chances(day)
		check(is_equal_approx(c.reduce(func(m, v): return m + v), 100.0), "%d일째 확률의 합은 100%%" % day)
		g.night = day
		for i in 300:
			g.roll_offers()
			check(g.offers.size() == 4 and range(4).all(func(k): return range(k).all(func(j): return g.offers[j].id != g.offers[k].id)), "물건 4개가 서로 다르다")
	check(Data.tier_chances(30)[5] > Data.tier_chances(10)[5], "날이 갈수록 신화가 잘 나온다")
	g.save_run()
	Save.load_game()
	var g3 := new_game(true)
	check(g3.phase == "shop" and g3.weapons == g.weapons and g3.perk("hp") == 6.0 and g3.offers.size() == 4 and g3.dollars == g.dollars, "저장한 판을 이어서 한다")
	g3.leave_shop()
	Save.load_game()
	check(Save.run.is_empty(), "밤이 시작되면 저장이 지워진다")
	g3.free()
	Save.run = {}
	g.free()
	var g2 := new_game()
	check(g2.weapons.size() == 1 and g2.perks.is_empty(), "산 물건은 다음 판에 안 남는다")
	check(Save.gold == 15, "골드는 다음 판에도 남는다")
	g2.free()
	check(Data.settle_total(Data.settle(20, 200, 2, false)) > Data.settle_total(Data.settle(5, 50, 0, false)), "오래 버틸수록 골드를 더 받는다")


func _combat_rules() -> void:
	check(Game.segment_hit(Vector2(0, 5), Vector2(100, 5), Rect2(40, 0, 10, 10)) == 0.4, "빠른 총알도 안 뚫고 지나간다")
	check(Game.segment_hit(Vector2(0, 50), Vector2(100, 50), Rect2(40, 0, 10, 10)) < 0.0, "빗나간 총알은 안 맞는다")
	var m := new_game()
	var near := m.add_zombie("walker", m.player.x + 25.0)
	near.d = m.player.d
	near.set_state("windup", 0.3)
	m.input.aim = Vector2(500, 280)
	m.player.draw_melee(m)
	check(not m.player.melee_out and m.melees.is_empty() and m.weapons == (["pistol"] as Array[String]), "권총만 들고 시작하고, 근접을 사기 전엔 3번이 안 먹는다")
	m._gain("melee", "bat", 1)
	m.player.draw_melee(m)
	m.input.fire = true
	m.tick(1.0 / 60.0)
	m.input.fire = false
	check(near.hp < near.max_hp and near.state == "walk" and near.knock > 0.0, "3번으로 근접을 들고 치면 밀쳐 내고 공격을 끊는다")
	near.hp = near.max_hp
	near.d = m.player.d + 40.0
	m.player.melee_cd = 0.0
	m.melee_hit()
	check(near.hp == near.max_hp, "깊이가 다르면 근접이 안 닿는다")
	m.input.move_y = -1.0
	for i in 200:
		m.player.hp = 100.0
		m.tick(1.0 / 60.0)
	check(m.player.d == 0.0 and m.player.y == Data.GROUND, "W로 안쪽 끝까지 걷고 더는 안 나간다")
	m.input.move_y = 0.0
	m.input.dash = true
	m.tick(1.0 / 60.0)
	check(m.player.dash_t <= 0.0, "구르기는 사기 전엔 안 된다")
	m._gain("gear", "roll", 1)
	m.input.dash = true
	m.tick(1.0 / 60.0)
	check(m.player.dash_t > 0.0, "사면 구를 수 있다")
	m.player.dash_t = 0.0
	m.player.melee_out = false
	m.player.ammo.pistol = 5
	m.player.start_reload(m)
	m.input.run = true
	m.input.move = 1.0
	m.input.fire = true
	for i in 60:
		m.tick(1.0 / 60.0)
	check(m.player.ammo.pistol == 5 and m.player.reload_t <= 0.0, "달리는 동안엔 쏘지도 장전하지도 못한다")
	m.input.run = false
	m.input.move = 0.0
	m.player.ammo.pistol = 12
	for i in 60:
		m.tick(1.0 / 60.0)
	var wide := m.player.bloom
	m.input.fire = false
	for i in 60:
		m.tick(1.0 / 60.0)
	check(wide > 3.0 and m.player.bloom == 0.0, "연사하면 벌어지고 쉬면 모인다")
	# 깊이가 다른 좀비를 비스듬히 쏴도 조준한 부위에 맞는다
	for part in ["head", "body", "legs"]:
		m.zombies.clear()
		m.bullets.clear()
		m.player.x = 200.0
		m.player.d = 70.0
		var t := m.add_zombie("walker", 330.0)
		t.d = 5.0
		t.face = -1
		m.input.aim = t.part_rect(part).get_center()
		m._find_hover()
		check(m.hover == t and m.hover_part == part, "조준한 부위를 알아본다: " + part)
		m.player.aim = (m.input.aim - m.player.pivot()).angle()
		m.add_bullet(m.player.pivot(), m.player.aim, Data.WEAPONS.pistol, 10.0)
		Save.stats.crit = 0
		for i in 30:
			m._bullets(1.0 / 60.0)
		var want: float = {"head": 16.0, "body": 10.0, "legs": 6.0}[part]
		check(is_equal_approx(t.max_hp - t.hp, want), "비스듬히 쏴도 조준한 부위에 맞는다: %s (%.1f)" % [part, t.max_hp - t.hp])
	m._gain("active", "grenade", 1)
	m._gain("active", "quick", 3)
	m._gain("active", "grenade", 1)
	check(m.actives.size() == 2 and m.active_level("grenade") == 2, "액티브는 두 칸이고 또 사면 단계가 오른다")
	m.input.q = true
	m.tick(1.0 / 60.0)
	check(m.nades.size() == 4 and m.actives[0].cd > 0.0, "Q로 수류탄을 던진다")
	m._gain("perk", "demo", 3)
	check(m.discover() == ["carpet"] and Save.codex.has("carpet") and m.discover().is_empty(), "만든 조합은 도감에 한 번 오른다")
	m.zombies.clear()
	m.player.reload_t = 0.0
	m.slots.assign(["pistol", "smg"])
	m.weapons.append("smg")
	m.player.ammo.smg = 0
	m.player.ammo.pistol = 5
	m.player.start_reload(m)
	m.swap_weapon()
	check(m.player.weapon == "smg" and m.player.ammo.pistol == 5, "무기를 바꾸면 장전이 취소된다")
	for i in 40:
		var s := m.add_zombie("walker", 0)
		s.x = Data.WORLD_W + 25.0
	for i in 60 * 30:
		m.player.hp = 100.0
		m.tick(1.0 / 60.0)
	check(m.zombies.all(func(q): return q.x >= Data.WALL_X), "좀비가 벽을 못 넘는다")
	m.free()
	var g := new_game()
	var z := g.add_zombie("walker", 800.0)
	var hp := z.hp
	g._bullet_hit({"dmg": 10.0, "v": Vector2(1, 0), "knock": 0.0, "blast": 0.0, "bounced": false, "turret": false, "last": false, "arrow": false, "flame": false}, z, z.center(), "head")
	check(is_equal_approx(hp - z.hp, 16.0), "머리는 1.6배")
	var shot := {"dmg": 20.0, "v": Vector2(1, 0), "knock": 0.0, "blast": 0.0, "bounced": false, "turret": false, "last": false, "arrow": false, "flame": false}
	var a := g.add_zombie("armor", 700.0)
	g._bullet_hit(shot, a, a.center(), "head")
	g._bullet_hit(shot, a, a.center(), "body")
	check(is_equal_approx(a.max_hp - a.hp, 3.2), "중갑은 머리와 몸통에 거의 안 다친다")
	for i in 2:
		g._bullet_hit(shot, a, a.center(), "legs")
	check(a.down > 0.0, "중갑도 다리를 쏘면 넘어진다")
	var before := a.hp
	g._bullet_hit(shot, a, a.center(), "body")
	check(is_equal_approx(before - a.hp, 30.0), "넘어진 중갑은 제대로 다친다")
	g.tick(0.02)
	for i in 200:
		a.tick(1.0 / 60.0, g)
	check(a.down <= 0.0 and a.h == a.tall, "넘어진 좀비는 다시 일어난다")
	g._gain("weapon", "shotgun", 1)
	g.player.ammo.shotgun = 0
	g.player.start_reload(g)
	g.player.reload_t = 0.01
	g.player.tick(0.02, g)
	check(g.player.ammo.shotgun == 1 and g.player.reload_t > 0.0, "샷건은 한 발씩 넣는다")
	g.input.fire = true
	g.player.tick(0.02, g)
	check(g.player.ammo.shotgun == 0, "샷건은 넣다 말고 쏠 수 있다")
	g.input.fire = false
	# 조합 효과를 전부 켠 채 폭발 연쇄가 멈추는지
	for id in Data.PERKS:
		g.perks[id] = Data.PERKS[id].get("max", 10.0)
	for i in 55:
		var b := g.add_zombie("bomber", 600.0 + i * 3)
		b.burn = 1.0
	g.explode(Vector2(650, 36), 80.0, 500.0)
	check(g.kills > 20, "연쇄 폭발이 퍼진다")
	for id in Data.WEAPON_ORDER:
		if not g.weapons.has(id):
			g._gain("weapon", id, 5)
		g.set_slot(0, id)
		g.player.equip(id, g)
		for t in 200:
			TestBot.play(g)
			g.input.fire = true
			g.tick(1.0 / 60.0)
			if t % 20 == 0:
				g.add_zombie(["walker", "runner", "spitter", "dog", "bird", "bomber", "armor"].pick_random(), minf(g.player.x + 150.0, 900.0))
			g.player.hp = 100.0
	g.free()


func _v2_rules() -> void:
	var g := new_game()
	var p := g.player
	# 활은 중갑을 뚫는다
	g._gain("weapon", "bow", 1)
	var a := g.add_zombie("armor", 400.0)
	a.d = p.d
	g.add_bullet(Vector2(360, a.center().y), 0.0, Data.WEAPONS.bow, 20.0)
	for i in 10:
		g._bullets(1.0 / 60.0)
	check(is_equal_approx(a.max_hp - a.hp, 20.0), "화살은 중갑 몸통을 그대로 뚫는다")
	# 레이저는 줄에 선 놈을 다 맞히고 과열된다
	g.zombies.clear()
	g._gain("weapon", "laser", 4)
	g.player.equip("laser", g)
	for i in 3:
		var z := g.add_zombie("walker", 300.0 + i * 60)
		z.d = p.d
		z.max_hp = 99999.0
		z.hp = z.max_hp
	g.fire_laser(p.pivot(), 0.0, Data.WEAPONS.laser, 10.0)
	check(g.zombies.all(func(z): return z.hp < z.max_hp), "레이저는 한 줄을 전부 맞힌다")
	g.zombies.clear()
	g.wait_release = false
	g.input.aim = Vector2(500, 260)
	g.input.fire = true
	g.to_spawn = 1
	g.spawn_t = 999.0
	for i in 200:
		g.tick(1.0 / 60.0)
	check(p.overheated, "레이저를 계속 쏘면 과열된다")
	g.input.fire = false
	for i in 200:
		g.tick(1.0 / 60.0)
	check(not p.overheated and p.heat == 0.0, "다 식으면 다시 쏠 수 있다")
	# 화염방사기에 맞은 적은 불이 붙는다
	g.zombies.clear()
	g.add_zombie("armor", p.x + 60.0)
	g.zombies[0].d = p.d
	g.input.aim = g.zombies[0].center()
	g._gain("weapon", "flame", 2)
	g.player.equip("flame", g)
	g.input.fire = true
	for i in 90:
		g.tick(1.0 / 60.0)
	check(g.zombies.is_empty() or g.zombies[0].burn > 0.0, "화염방사기에 맞으면 불탄다")
	g.input.fire = false
	# 연속 처치
	g.streak = 23
	check(is_equal_approx(g.streak_bonus(), 0.12), "5마리마다 3%씩 오른다")
	p.iframe = 0.0
	g.hurt_player(5.0, 900.0)
	check(g.streak == 0, "맞으면 연속 처치가 끊긴다")
	# 저주
	var hp := g.max_hp()
	var dmg := g.damage_mult()
	g._gain("curse", "blood", 0)
	check(g.max_hp() == hp * 0.5 and is_equal_approx(g.damage_mult(), dmg * 1.5), "피의 계약은 체력 절반, 공격력 1.5배")
	g._gain("curse", "flesh", 0)
	g.dollars = 999
	p.hp = 1.0
	check(not g.buy_heal(), "살점 탐식은 치료를 막는다")
	# 피의 달
	g.night = 11
	g.next_event = "blood"
	g.zombies.clear()
	g.start_night()
	check(g.to_spawn == Data.night_count(12) * 2, "피의 달엔 좀비가 두 배")
	g.free()
	# 최종 보스 세 단계
	var f := new_game()
	f.night = 29
	f.zombies.clear()
	f.start_night()
	f.to_spawn = 0
	var b := f.boss
	check(b.stage == 1 and b.sheet() == "final1", "처음엔 사람이다")
	b.x = 600.0
	b.entered = true
	var shot_seen := false
	for i in 60 * 6:
		f.player.hp = 100.0
		f.tick(1.0 / 60.0)
		shot_seen = shot_seen or f.shots.size() > 0
	check(shot_seen, "1단계는 총을 쏜다")
	b.set_state("walk", 0.0)
	b.dodge_cd = 0.0
	f.nades.append({"p": Vector2(b.x, Data.GROUND), "v": Vector2.ZERO, "d": b.d, "vd": 0.0, "t": 0.5, "rot": 0.0})
	f.tick(1.0 / 60.0)
	check(b.state == "roll", "수류탄이 오면 구른다")
	for want in [2, 3]:
		b.set_state("walk", 0.0)
		f.damage_zombie(b, 999999.0, 0.0, b.center())
		check(not b.dead and b.stage == want and b.immune(), "한 방에 단계를 건너뛰지 않는다")
		for i in 60 * 8:
			f.player.hp = 100.0
			f.tick(1.0 / 60.0)
		check(b.sheet() == "final%d" % want and b.h > 65.0 and b.x >= Data.WALL_X, "%d단계 몸으로 싸운다" % want)
	b.set_state("walk", 0.0)
	f.damage_zombie(b, 999999.0, 0.0, b.center())
	check(b.dead, "3단계에서 죽는다")
	f.free()
	# 난이도 단계
	Save.level = 0
	Save.top_level = 0
	var w := new_game()
	w.night = 30
	w._end(true)
	check(Save.top_level == 1 and Save.level == 1, "깨면 다음 난이도가 열린다")
	w.free()
	var h := new_game()
	var tough := h.add_zombie("walker", 500.0)
	check(is_equal_approx(tough.max_hp, 40.0), "난이도가 오르면 좀비가 튼튼해진다")
	h.free()
	Save.level = 0
	Save.top_level = 0


func _v3_rules() -> void:
	# 모든 그림에 부위가 있고, 위에서부터 머리, 몸통, 다리 순서다
	for id in Hitbox.PARTS:
		for p in Hitbox.PARTS[id]:
			check(p.size() == 3 and p.all(func(r): return r.size.x >= 2.0 and r.size.y >= 2.0), id + " 부위 크기")
			check(p[0].get_center().y < p[2].get_center().y, id + " 머리가 다리보다 위")
	# 상점 설명이 실제 성능과 맞는지
	for id in Data.WEAPONS:
		var w: Dictionary = Data.WEAPONS[id]
		check(id == "pistol" or w.has("shell") or w.reload > Data.WEAPONS.pistol.reload, id + "보다 권총 장전이 빠르다")
		check(id == "smg" or w.has("shell") or w.spread < Data.WEAPONS.smg.spread or w.has("flame"), id + "보다 기관단총이 퍼진다")
		check(id == "lmg" or w.reload < Data.WEAPONS.lmg.reload, id + "보다 경기관총 장전이 느리다")
	check(Data.falloff(Data.WEAPONS.rifle, 600.0) == 1.0, "돌격소총은 멀어도 피해가 그대로다")
	check(Data.falloff(Data.WEAPONS.shotgun, 50.0) == 1.0 and Data.falloff(Data.WEAPONS.shotgun, 210.0) == 0.5, "샷건은 가까울수록 아프다")
	for id in ["pistol", "rifle"]:
		var lost := []
		for dist in [100.0, 480.0]:
			var g := new_game()
			g.zombies.clear()
			g.add_zombie("walker", 900.0)
			var z: Zombie = g.zombies[0]
			z.hp = 9999.0
			Save.stats.crit = 0
			g.add_bullet(z.center() - Vector2(dist, 0), 0.0, Data.WEAPONS[id], 100.0)
			g._bullet_hit(g.bullets[0], z, z.center(), "body")
			lost.append(9999.0 - z.hp)
			g.free()
		check((is_equal_approx(lost[0], lost[1])) == (id == "rifle"), "%s 거리별 피해 %s" % [id, lost])
	# 근접 6종
	var hurt := {}
	for id in Data.MELEE_ORDER:
		var g := new_game()
		g._gain("melee", id, 0)
		g.player.x = 400.0
		for k in 5:
			var z := g.add_zombie("walker", 420.0 + k * 3.0)
			z.d = g.player.d
			z.max_hp = 9999.0
			z.hp = 9999.0
		g.input.aim = Vector2(700, 260)
		g.player.face = 1
		g.player.draw_melee(g)
		g.player.stab_at = Vector2(500, g.zombies[0].center().y)
		g.melee_hit()
		var hits := g.zombies.filter(func(z): return z.hp < 9999.0)
		check(hits.size() == mini(5, Data.MELEE[id].hits), id + " 한 번에 맞는 수")
		hurt[id] = 9999.0 - hits[0].hp
		g.phase = "fight"
		g.player.hp = 100.0
		g.player.iframe = 0.0
		g.hurt_player(20.0, 500.0)
		check(is_equal_approx(g.player.hp, 96.0 if id == "shield" else 80.0), id + " 정면 피해 %s" % g.player.hp)
		g.player.hp = 100.0
		g.player.iframe = 0.0
		g.hurt_player(20.0, 300.0)
		check(is_equal_approx(g.player.hp, 80.0), id + " 등 뒤 피해")
		var saved := g._state("shop")
		var g2 := new_game()
		g2._load_run(saved)
		check(g2.melee_id == id and g2.melees == g.melees, id + " 저장")
		g2.free()
		g.free()
	for id in hurt:
		check(id == "axe" or hurt[id] < hurt.axe, "도끼가 %s보다 세다" % id)
		check(id == "shield" or hurt[id] > hurt.shield, "방패가 %s보다 약하다" % id)
		check(id in ["knife", "saw"] or Data.MELEE[id].cd > Data.MELEE.knife.cd, "단검이 %s보다 빠르다" % id)
	var old := new_game()
	var was := old._state("shop")
	was.erase("melees")
	was.erase("melee")
	was.gear = ["axe", "wire"]
	old._load_run(was)
	check(old.melee_id == "axe" and old.gear == (["wire"] as Array[String]), "옛 저장의 도끼는 근접으로 옮긴다")
	old.free()
	# 자동 포탑은 주인공을 따라다닌다
	var tur := new_game()
	tur._gain("gear", "turret", 3)
	for at in [300.0, 1200.0]:
		tur.player.x = at
		for i in 90:
			tur.tick(1.0 / 60.0)
		check(absf(tur.turret.x - tur.player.x) < 25.0 and tur.turret.y < tur.player.y + tur.player.d - 60.0, "포탑이 머리 위에 있다")
	tur.zombies.clear()
	tur.add_zombie("walker", tur.player.x + 200.0)
	var target: Zombie = tur.zombies[0]
	for i in 60:
		tur.tick(1.0 / 60.0)
	check(target.dead or target.hp < target.max_hp, "포탑이 알아서 쏜다")
	tur.free()
	# 장비 8종
	var k := new_game()
	for id in ["barricade", "mine", "vest", "medkit", "mag"]:
		k._gain("gear", id, 1)
	k.phase = "shop"
	k.night = 0
	k.start_night()
	k.to_spawn = 0
	k.spawn_t = 999.0
	check(k.bar_hp == Data.BAR_HP and k.mines.size() == 3, "밤마다 바리케이드와 지뢰를 새로 놓는다")
	k.mines.clear()
	k.player.x = 200.0
	k.player.iframe = 0.0
	for id in ["walker", "runner", "dog", "armor", "spitter"]:
		k.add_zombie(id, 620.0)
	var worst := 9999.0
	for i in 60 * 5:
		k.tick(1.0 / 60.0)
		if k.bar_hp > 0.0:
			for z in k.zombies:
				worst = minf(worst, z.x)
	check(worst > Data.BAR_X and k.bar_hp < k.bar_max, "바리케이드가 막고 대신 맞는다 (%.0f, 체력 %.0f)" % [worst, k.bar_hp])
	for i in 60 * 60:
		if k.bar_hp > 0.0:
			k.tick(1.0 / 60.0)
	check(k.bar_hp <= 0.0, "바리케이드는 언젠가 부서진다")
	k.player.hp = 9999.0
	for i in 60 * 5:
		k.tick(1.0 / 60.0)
	check(k.zombies.filter(func(z): return z.type != "spitter").all(func(z): return z.x < Data.BAR_X), "부서지면 다시 온다")
	k.zombies.clear()
	k.bar_hp = 400.0
	var boss := k.add_zombie("boss", 600.0)
	for i in 60 * 8:
		k.tick(1.0 / 60.0)
	check(k.bar_hp <= 0.0, "보스는 바리케이드를 부수고 온다 (%.0f)" % boss.x)
	k.zombies.clear()
	k.waves.clear()
	k.cars.clear()
	k.mines.assign([{"x": 700.0, "d": 30.0}])
	var bomb := k.add_zombie("walker", 705.0)
	bomb.d = 30.0
	k.tick(1.0 / 60.0)
	check(k.mines.is_empty() and bomb.dead, "지뢰를 밟으면 터진다")
	k.player.hp = 40.0
	k.player.iframe = 0.0
	k.phase = "fight"
	k.hurt_player(20.0, 900.0)
	check(is_equal_approx(k.player.hp, 25.0 + 35.0) and not k.gear.has("medkit"), "조끼는 25%% 줄이고 구급상자는 35%% 채운다 (%.1f)" % k.player.hp)
	k.player.weapon = "pistol"
	var got := 0
	for i in 4000:
		k.player.ammo.pistol = 5
		k.mag_cd = 0.0
		k._refund()
		got += int(k.player.ammo.pistol) - 5
	check(got > 1000 and got < 1400, "전술 탄창은 30%% 확률 (%d)" % got)
	k.free()
	# 테슬라 건은 옮겨붙고, 브레이커는 한 놈만 가장 세게
	var e := new_game()
	for i in 6:
		e.add_zombie("walker", 500.0 + i * 40.0)
		e.zombies[-1].d = 30.0
		e.zombies[-1].hp = 9999.0
	e.add_bullet(e.zombies[0].center() - Vector2(30, 0), 0.0, Data.WEAPONS.tesla, 26.0)
	e._bullet_hit(e.bullets[-1], e.zombies[0], e.zombies[0].center(), "body")
	check(e.zombies.filter(func(z): return z.hp < 9999.0).size() == 4, "테슬라 건은 셋에게 더 옮겨붙는다")
	e.free()
	for id in Data.WEAPONS:
		var w: Dictionary = Data.WEAPONS[id]
		check(id == "breaker" or w.dmg * w.pellets < Data.WEAPONS.breaker.dmg, "브레이커가 %s보다 세다" % id)
	for id in Data.MELEE:
		check(id == "spear" or Data.MELEE[id].reach < Data.MELEE.spear.reach, "창이 %s보다 길다" % id)
	check(Data.WEAPON_ORDER.size() == 12 and Data.MELEE_ORDER.size() == 8 and Data.GEAR_ORDER.size() == 8, "총 12, 근접 8, 장비 8")
	for id in Data.WEAPON_ORDER + Data.MELEE_ORDER + Data.GEAR_ORDER:
		check(Hitbox.ICONS.has(id), id + " 그림")
	_pets()
	Save.stats.reload = 10
	var r := new_game()
	check(is_equal_approx(r.reload_mult(), 1.0 / 1.4), "장전 속도 +4%씩 10칸이면 1.4배")
	r.free()
	Save.stats.reload = 0
	# FPS가 달라도 결과가 같다
	var shots := []
	var walked := []
	var jumps := []
	var loads := []
	for fps: int in Save.FPS:
		var g := new_game()
		g.to_spawn = 1
		g.spawn_t = 999.0
		g.wait_release = false
		g._gain("weapon", "smg", 0)
		g._gain("weapon", "shotgun", 1)
		var p := g.player
		p.weapon = "smg"
		p.ammo.smg = 9999
		g.input.aim = Vector2(600, 200)
		g.input.fire = true
		for i in fps * 5:
			g.tick(1.0 / fps)
		shots.append(9999 - int(p.ammo.smg))
		g.input.fire = false
		var from := p.x
		g.input.move = 1.0
		for i in fps * 3:
			g.tick(1.0 / fps)
		walked.append(p.x - from)
		g.input.move = 0.0
		g.input.jump = true
		var top := 0.0
		for i in fps:
			g.tick(1.0 / fps)
			top = maxf(top, Data.GROUND - p.y)
		jumps.append(top)
		p.weapon = "shotgun"
		p.ammo.shotgun = 0
		p.start_reload(g)
		var t := 0.0
		while int(p.ammo.shotgun) < g.mag_size("shotgun") and t < 9.0:
			g.tick(1.0 / fps)
			t += 1.0 / fps
		loads.append(t)
		g.free()
	print("FPS별 5초 연사 %s, 3초 이동 %s, 점프 %s, 샷건 장전 %s" % [shots, walked, jumps, loads])
	check(shots.max() - shots.min() <= 1, "FPS가 달라도 연사 속도가 같다")
	check(walked.max() - walked.min() < 3.0, "FPS가 달라도 이동 속도가 같다")
	check(jumps.max() - jumps.min() < 1.5, "FPS가 달라도 점프 높이가 같다")
	check(loads.max() - loads.min() < 0.04, "FPS가 달라도 장전 시간이 같다")
	# 밤 도중에 저장하면 그날 처음 상태로 돌아간다
	var a := new_game()
	a.night = 11
	a.zombies.clear()
	a.dollars = 777
	a.player.hp = 63.0
	a._gain("weapon", "bow", 1)
	a.next_event = "fog"
	a.start_night()
	for i in 120:
		a.tick(1.0 / 60.0)
	a.dollars = 5000
	a.kills = 40
	a.player.hp = 9.0
	a._gain("perk", "leech", 2)
	check(a.can_save(), "싸우는 중에 저장할 수 있다")
	a.save_day()
	a.free()
	Save.load_game()
	check(int(Save.run.night) + 1 == 12, "이어하기에 뜨는 날짜가 싸우던 날이다")
	var b := new_game(true)
	check(b.phase == "fight" and b.night == 12 and b.event == "fog" and b.zombies.is_empty(), "이어하면 그날 밤 처음부터 시작한다")
	check(b.dollars == 777 and b.kills == 0 and b.player.hp == 63.0 and b.weapons.has("bow") and b.perks.is_empty(), "체력, 달러, 물건이 그날 시작 때로 돌아간다")
	check(Save.run.is_empty(), "이어하면 저장은 지워진다")
	b.phase = "dying"
	check(not b.can_save(), "죽는 중엔 저장으로 못 피한다")
	b.free()
	# 시간이 걸려서 온다
	seed(3)
	var c := new_game()
	c.input.aim = Vector2(500, 200)
	var t := 0.0
	while t < 60.0 and not c.zombies.any(func(z): return z.x < c.cam_x + 320.0):
		c.tick(1.0 / 60.0)
		t += 1.0 / 60.0
	print("첫 좀비가 화면에 보일 때까지 %.1f초" % t)
	check(t > 8.0 and t < 30.0, "첫 좀비가 오기까지 뜸이 있다")
	c.free()


func _pets() -> void:
	var g := new_game()
	for id in Data.PET_ORDER:
		g._gain("pet", id, 1)
		check(g.pet_id == id, id + " 사면 바로 나온다")
	for id in ["rifle", "shotgun", "sniper"]:
		g._gain("weapon", id, 2)
	g._gain("melee", "bat", 1)
	g._gain("melee", "shield", 2)
	check(g.slots == (["pistol", "sniper"] as Array[String]), "총 두 칸 %s" % [g.slots])
	check(not g.give_ally("weapon", "sniper") and not g.give_ally("melee", "shield"), "내가 쓰는 무기는 못 준다")
	check(g.give_ally("weapon", "rifle") and g.give_ally("melee", "bat") and g.ally_gun == "rifle", "생존자에게 무기를 준다")
	var saved := g._state("shop")
	var copy := new_game()
	copy._load_run(JSON.parse_string(JSON.stringify(saved)))
	check(copy.pets.size() == 4 and copy.pet_id == "survivor" and copy.ally_gun == "rifle" and copy.ally_melee == "bat", "펫 저장")
	copy.free()
	check(g.set_slot(0, "rifle") and g.ally_gun == "", "내가 끼우면 돌려받는다")
	g.give_ally("weapon", "shotgun")
	g.give_ally("weapon", "shotgun")
	check(g.ally_gun == "", "다시 누르면 돌려받는다")
	# 생존자: 쏘고, 맞고, 무릎 꿇고, 다음 날 일어난다
	for gun: String in Data.WEAPON_ORDER:
		g.ally_gun = gun
		if not g.weapons.has(gun):
			g._gain("weapon", gun)
		g.ally_gun = gun
		g.phase = "shop"
		g.night = 0
		g.start_night()
		g.to_spawn = 0
		g.player.hp = 100.0
		g.zombies.clear()
		var z := g.add_zombie("walker", 430.0)
		z.hp = 9999.0
		z.max_hp = 9999.0
		z.d = g.pet.d
		z.entered = true
		for i in 100:
			g.tick(1.0 / 60.0)
		check(z.hp < 9999.0, "생존자가 %s로 쏜다" % gun)
	g.zombies.clear()
	g.pet.reload_t = 0.0
	var near := g.add_zombie("walker", g.pet.x + 30.0)
	near.d = g.pet.d
	near.entered = true
	g.pet._survivor(1.0 / 60.0, g)
	check(near.hp < near.max_hp and g.pet.swing > 0.0, "붙으면 근접으로 친다")
	g.pet.iframe = 0.0
	g.pet.hurt(9999.0, 900.0, g)
	check(not g.pet.up() and g.pet.frame() == 23, "체력이 다하면 무릎 꿇는다")
	g.phase = "shop"
	g.start_night()
	check(g.pet.up() and g.pet.hp == Data.ALLY_HP, "다음 날 다시 일어난다")
	# 까마귀
	g.call_pet("crow")
	check(is_equal_approx(g.income_mult(), 1.02), "까마귀는 달러 2%")
	# 멧돼지: 5마리엔 가만있고 6마리면 돌진한다. 피해만으로는 다 못 죽인다
	for n in [5, 6]:
		g.call_pet("boar")
		g.phase = "shop"
		g.night = 0
		g.start_night()
		g.to_spawn = 0
		g.zombies.clear()
		for i in n:
			var z := g.add_zombie("walker", 420.0 + i * 5.0)
			z.d = g.pet.d
		for i in 90:
			g.pet.tick(1.0 / 60.0, g)
		var fell := g.zombies.filter(func(z): return z.down > 0.0).size()
		check(fell == (n if n == 6 else 0) and g.zombies.all(func(z): return not z.dead), "멧돼지 %d마리 중 %d 넘어짐" % [n, fell])
	# 부엉이
	g.call_pet("owl")
	g.phase = "shop"
	g.start_night()
	g.to_spawn = 0
	g.zombies.clear()
	for id in ["walker", "bomber", "armor"]:
		g.add_zombie(id, 500.0).entered = true
	g.pet.tick(1.0 / 60.0, g)
	check(g.marked != null and g.marked.type == "bomber", "부엉이는 가장 위험한 적을 고른다")
	var before: float = g.marked.hp
	g.damage_zombie(g.marked, 10.0, 0.0, Vector2.ZERO)
	check(is_equal_approx(before - g.marked.hp, 11.5), "표시된 적은 피해 15% 더")
	g.free()


## 소모품: 아침마다 한 번씩만 사고 하룻밤 쓰면 없어진다
func _daily_rules() -> void:
	var g := new_game()
	g.gear.append("vest")
	g.night = 5
	g._open_shop()
	g.dollars = 5000
	for id in ["wire", "barricade", "mine", "medkit"]:
		check(g.buy_daily(id) and not g.buy_daily(id), "%s 은 하루에 한 번만 산다" % id)
	check(g.dollars == 5000 - Data.daily_price("wire", 5) - Data.daily_price("barricade", 5) - Data.daily_price("mine", 5) - Data.daily_price("medkit", 5), "소모품 값을 달러로 낸다")
	Save.gold = 999
	check(not g.buy_with_gold("gear", "wire") and Save.gold == 999, "소모품은 골드로 못 산다")
	g.save_run()
	Save.load_game()
	var b := new_game(true)
	check(b.phase == "shop" and b.bought.size() == 4 and not b.buy_daily("mine"), "이어하기로 같은 아침에 두 번 못 산다")
	b.leave_shop()
	check(b.mines.size() == 3 and b.bar_hp > 0.0 and b.gear.has("wire"), "산 밤에 설치된다")
	b.hurt_player(1.0, 900.0)
	b.save_day()
	Save.load_game()
	var c := new_game(true)
	check(c.phase == "fight" and c.mines.size() == 3 and c.bar_hp > 0.0 and c.gear.has("medkit"), "밤을 다시 시작하면 산 것도 그대로다")
	c._open_shop()
	check(c.gear == (["vest", "medkit"] as Array[String]) and c.bought.is_empty(), "다음 아침엔 안 쓴 구급상자만 남는다")
	c.dollars = 5000
	check(not c.buy_daily("medkit") and c.buy_daily("mine"), "구급상자는 하나까지, 나머지는 다시 살 수 있다")
	c.save_run()
	# v0.3 저장: bought가 없고, 진열에 옛 장비가 있다
	Save.run.erase("bought")
	Save.run.gear = ["wire", "medkit", "roll"]
	Save.run.offers[0] = {"kind": "gear", "id": "barricade", "tier": 3, "price": 650}
	Save.save_game()
	Save.load_game()
	var d := new_game(true)
	check(d.phase == "shop" and d.gear.size() == 3 and d.offers[0].kind in ["perk", "active", "curse"] and not d.can_buy_daily("wire"), "v0.3 저장이 이어진다")
	d.leave_shop()
	d._open_shop()
	check(d.gear == (["medkit", "roll"] as Array[String]) and d.can_buy_daily("wire"), "옛 저장의 철조망도 한 밤 쓰고 없어진다")
	for i in 300:
		d.night = 20
		d.roll_offers()
		if d.offers.any(func(o): return not o.get("kind", "perk") in ["perk", "active", "curse"]):
			check(false, "물건은 진열에 안 나온다")
			break
	for n in [g, b, c, d]:
		n.free()
	Save.run = {}


## 안 주운 달러는 사라진다
func _cash_rules() -> void:
	var g := new_game()
	g.to_spawn = 99
	g.spawn_t = 999.0
	var z := g.add_zombie("walker", 1500.0)
	g._drop_cash(z, 10, 1)
	z.dead = true
	for i in int((Data.CASH_LIFE - 0.2) * 60):
		g._pickups(1.0 / 60.0)
	check(g.pickups.size() == 1 and g.dollars == 0, "12초까지는 바닥에 있다")
	g.player.x = 1480.0
	g._pickups(1.0 / 60.0)
	for i in 60:
		g._pickups(1.0 / 60.0)
	check(g.dollars == 10, "마지막 순간에 다가가도 주울 수 있다")
	g.player.x = 200.0
	g._drop_cash(z, 10, 1)
	for i in int((Data.CASH_LIFE + 0.1) * 60):
		g._pickups(1.0 / 60.0)
	g.player.x = 1500.0
	for i in 60:
		g._pickups(1.0 / 60.0)
	check(g.pickups.is_empty() and g.dollars == 10, "가라앉기 시작하면 못 줍고 사라진다")
	g.player.x = 200.0
	g._drop_cash(z, 10, 1)
	var before := g.dollars + g.night_cash()
	g._clear_night()
	g._open_shop()
	check(g.dollars == before + 10, "밤이 끝날 때 남은 달러는 들어온다")
	g.free()
	Save.run = {}


## 달러는 순서대로, 골드는 아무거나
func _order_rules() -> void:
	var g := new_game()
	g.night = 5
	g._open_shop()
	g.dollars = 100000
	Save.gold = 50
	for part in [["weapon", Data.WEAPON_ORDER, "smg", "bow"], ["melee", Data.MELEE_ORDER, "knife", "bat"], ["pet", Data.PET_ORDER, "crow", "boar"]]:
		var last: String = part[1][-1]
		check(not g.buy_with_cash(part[0], last) and not g.owns(part[0], last), "%s 은 앞의 것 없이 달러로 못 산다" % last)
		check(not g.buy_with_cash(part[0], part[3]) and g.buy_with_cash(part[0], part[2]) and g.buy_with_cash(part[0], part[3]), "%s 다음에 %s 이 열린다" % [part[2], part[3]])
	check(g.buy_with_gold("weapon", "laser") and Save.gold == 0, "골드는 순서를 무시한다")
	check(not g.unlocked("weapon", "rifle"), "골드로 뒤엣것을 사도 중간은 안 열린다")
	for id in Data.WEAPON_ORDER:
		g.buy_with_cash("weapon", id)
	check(g.weapons.size() == 12 and not g.buy_with_cash("weapon", "rifle"), "차례로 다 살 수 있고 두 번은 못 산다")
	check(g.buy_with_cash("gear", "turret") and not g.buy_with_cash("gear", "wire"), "장비는 순서가 없고 소모품은 따로 산다")
	for order in [Data.WEAPON_ORDER, Data.MELEE_ORDER, Data.PET_ORDER]:
		var all: Dictionary = {Data.WEAPON_ORDER: Data.WEAPONS, Data.MELEE_ORDER: Data.MELEE, Data.PET_ORDER: Data.PETS}[order]
		for i in range(1, order.size()):
			check(all[order[i]].price > all[order[i - 1]].price and all[order[i]].gold > all[order[i - 1]].gold, "%s 이 앞의 것보다 비싸다" % order[i])
	# v0.4 저장: 진열에 총이 있고 총에 등급이 있다
	g.save_run()
	Save.run.offers[1] = {"kind": "weapon", "id": "rifle", "tier": 5, "price": 1840}
	Save.run.tiers = {"pistol": 0, "smg": 5}
	Save.save_game()
	Save.load_game()
	var b := new_game(true)
	check(b.phase == "shop" and b.weapons.size() == 12 and b.offers[1].kind != "weapon", "v0.4 저장이 이어진다")
	g.free()
	b.free()
	Save.run = {}


## 산 등급이 저장되고, 등급이 없는 옛 저장도 열린다
func _rank_rules() -> void:
	var g := new_game()
	g.night = 5
	g._gain("active", "grenade", 5)
	g._gain("active", "grenade", 2)
	g._gain("perk", "rate", 0)
	check(g.rank("grenade") == 5 and g.rank("rate") == 0, "가장 높게 산 등급을 기억한다")
	g._gain("curse", "eye", 0)
	g._open_shop()
	Save.load_game()
	var b := new_game(true)
	check(b.rank("grenade") == 5, "이어해도 등급이 남는다")
	Save.run.erase("ranks")
	var c := new_game(true)
	check(c.rank("grenade") == 1 and c.rank("rate") == 0 and c.shop.visible, "등급이 없는 옛 저장도 열린다")
	for n in [g, b, c]:
		n.free()
	Save.run = {}


## 창은 겨눈 쪽의 적만, 화면에 보이는 대로 맞는다
func _spear_rules() -> void:
	var g := new_game()
	g._gain("melee", "spear", 1)
	g.to_spawn = 99
	g.spawn_t = 999.0
	g.player.x = 400.0
	g.player.draw_melee(g)
	for side in [1, -1]:
		for part in ["head", "body", "legs"]:
			g.zombies.clear()
			var z := g.add_zombie("walker", 400.0 + 55.0 * side)
			z.d = g.player.d
			z.face = -side
			z.hp = 9999.0
			z.max_hp = 9999.0
			g.input.aim = z.part_rect(part).get_center()
			g.player.tick(0.001, g)
			g.melee_hit()
			var want: float = Data.MELEE.spear.dmg * (Data.HEAD_MULT if part == "head" else 1.0)
			check(is_equal_approx(9999.0 - z.hp, want), "창으로 %s 찌르기 (%d쪽): %.1f" % [part, side, 9999.0 - z.hp])
	var far := g.add_zombie("walker", 455.0)
	far.d = g.player.d
	far.hp = 9999.0
	g.input.aim = Vector2(410.0, 20.0)
	g.player.tick(0.001, g)
	g.melee_hit()
	check(far.hp == 9999.0, "위를 겨누면 앞의 적이 안 맞는다")
	g.input.aim = g.player.pivot() + Vector2(-60, 0)
	g.player.tick(0.001, g)
	g.melee_hit()
	check(far.hp == 9999.0, "뒤를 찌르면 앞의 적이 안 맞는다")
	for i in 2000:
		g.night = 1 + i % 29
		if g._roll_offer([]).get("id", "") == "greed":
			check(false, "현상금은 상점에 안 나온다")
			break
	g.perks.greed = 2.0
	check(g.income_mult() > 1.15, "전에 산 현상금은 그대로 듣는다")
	g.free()
	Save.run = {}


## 코드를 다시 읽다 찾은 것들
func _review_rules() -> void:
	var g := new_game()
	g.player.equip(g.slots[1], g)
	g.swap_weapon()
	g.tick(0.016)
	check(g.player.weapon == "pistol", "빈 칸으로는 못 바꾼다")
	g.weapons = ["pistol", "breaker"]
	g.slots = ["pistol", "breaker"]
	g.player.ammo.breaker = 2
	g.player.equip("breaker", g)
	g.player.fire_cd = 1.0
	g.player.equip("pistol", g)
	g.player.equip("breaker", g)
	check(g.player.fire_cd > 0.9, "바꿔 들었다 돌아와도 더 빨리 못 쏜다")
	g.perks.holster = 1.0
	g.player.ammo.breaker = 0
	g.player.ammo.pistol = 0
	g.melees.append("knife")
	g.melee_id = "knife"
	g.player.draw_melee(g)
	for i in 300:
		g.player.tick(1.0 / 60.0, g)
	check(g.player.ammo.breaker == 2 and g.player.ammo.pistol == 12, "근접 무기를 들면 두 총이 다 장전된다")
	g.night = 4
	g.phase = "clear"
	g.quit_save()
	check(not Save.run.is_empty(), "밤이 끝나는 순간에 창을 닫아도 판이 남는다")
	g.phase = "dying"
	var before := Save.gold
	g.quit_save()
	check(Save.gold > before and Save.run.is_empty(), "죽는 중에 창을 닫아도 골드를 받는다")
	g.free()
	g = new_game()
	var got := []
	g.run_ended.connect(func(r): got.append(r.days))
	g.night = 4
	g._open_shop()
	g.give_up()
	check(got == [4] and not g.shop.visible, "상점에서 포기하면 버틴 날을 다 쳐준다")
	g.free()
	Save.run = {}


func _full_runs() -> void:
	# 약한 상태(그냥 봇)와 강한 상태(스탯 최대)로 여러 판을 끝까지 돌린다
	for mode in ["맨몸", "스탯 최대", "무적"]:
		var nights := []
		for run in RUNS:
			seed(run * 7 + 1)
			for id in Data.STAT_ORDER:
				Save.stats[id] = 0 if mode == "맨몸" else 10
			Save.gold = 0
			Save.level = 0
			var g := new_game()
			var result := {}
			g.run_ended.connect(func(r): result.merge(r))
			var steps := 0
			var earned := 0
			var got := {}
			while result.is_empty() and steps < 30 * 60 * 40:
				steps += 1
				if g.phase == "shop":
					TestBot.buy(g)
					for id in g.weapons:
						if not got.has(id):
							got[id] = g.night
					g.leave_shop()
				else:
					TestBot.play(g)
				if mode == "무적":
					g.player.hp = g.max_hp()
				var had := g.dollars
				g.tick(1.0 / 30.0)
				earned += g.dollars - had
			print("  번 달러 %d, 남은 달러 %d, 총을 산 날 %s" % [earned, g.dollars, got])
			check(not result.is_empty(), "%s 판이 끝난다 (밤 %d, 남은 %d)" % [mode, g.night, g.zombies.size()])
			if not result.is_empty():
				check(result.gold == Save.gold, "정산 골드와 저장 골드가 같다")
				nights.append("%s%d밤/%dG/%d초" % ["생존 " if result.won else "", result.days, result.gold, result.time])
				if mode == "무적":
					check(result.won and result.days == Data.LAST_NIGHT, "30밤을 버티면 이긴다")
			g.free()
		print(mode, ": ", ", ".join(nights))
