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
	_full_runs()
	DirAccess.remove_absolute(Save.path)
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
	check(Save.gold == 0 and FileAccess.file_exists(Save.path + ".broken"), "깨진 저장은 따로 남기고 새로 시작한다")
	DirAccess.remove_absolute(Save.path + ".broken")
	f = FileAccess.open(Save.path, FileAccess.WRITE)
	f.store_string('{"gold": 50, "stats": {"atk": 2}, "run": {"night": 8, "kills": 100, "bosses": 0, "weapons": ["minigun"]}}')
	f.close()
	Save.load_game()
	check(Save.run.is_empty() and Save.gold > 50 and Save.stats.atk == 2, "옛 버전 저장은 골드와 스탯을 살린다")
	DirAccess.remove_absolute(Save.path)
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
	g.offers.assign([{"kind": "perk", "id": "hp", "tier": 5, "price": 520}, {"kind": "weapon", "id": "rifle", "tier": 4, "price": 900},
		{"kind": "gear", "id": "axe", "tier": 1, "price": 99999}, {"kind": "perk", "id": "fire", "tier": 2, "price": 140}])
	var hp := g.max_hp()
	check(g.buy_offer(0) and g.max_hp() == hp + 72.0 and g.dollars == 9480, "신화 능력치는 6칸이 오른다")
	check(not g.buy_offer(0), "같은 카드를 두 번 못 산다")
	check(g.buy_offer(1) and is_equal_approx(g.weapon_mult("rifle"), 1.4), "높은 등급 총이 나오면 가진 총이 강해진다")
	check(not g.buy_offer(2) and not g.gear.has("axe"), "달러가 모자라면 못 산다")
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
	check(g3.phase == "shop" and g3.weapons == g.weapons and g3.perk("hp") == 6.0 and g3.tiers.rifle == 4 and g3.offers.size() == 4 and g3.dollars == g.dollars, "저장한 판을 이어서 한다")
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
	m.player.reload_t = 1.0
	m.input.aim = Vector2(500, 280)
	m.input.melee = true
	m.tick(1.0 / 60.0)
	check(near.hp < near.max_hp and near.state == "walk" and near.knock > 0.0, "장전 중에도 근접으로 밀쳐 내고 공격을 끊는다")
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
		var t := m.add_zombie("walker", 290.0)
		t.d = 5.0
		var k: float = {"head": 0.85, "body": 0.5, "legs": 0.15}[part]
		m.input.aim = Vector2(t.x, t.y + t.d - t.h * k)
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
	m.tiers.smg = 0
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
	g._bullet_hit({"dmg": 10.0, "v": Vector2(1, 0), "knock": 0.0, "blast": 0.0, "bounced": false, "turret": false, "last": false, "arrow": false, "flame": false}, z, Vector2(800, z.y + z.d - z.h * 0.9))
	check(is_equal_approx(hp - z.hp, 16.0), "머리는 1.6배")
	var shot := {"dmg": 20.0, "v": Vector2(1, 0), "knock": 0.0, "blast": 0.0, "bounced": false, "turret": false, "last": false, "arrow": false, "flame": false}
	var a := g.add_zombie("armor", 700.0)
	g._bullet_hit(shot, a, Vector2(700, a.y + a.d - a.h * 0.9))
	g._bullet_hit(shot, a, Vector2(700, a.y + a.d - a.h * 0.5))
	check(is_equal_approx(a.max_hp - a.hp, 3.2), "중갑은 머리와 몸통에 거의 안 다친다")
	for i in 2:
		g._bullet_hit(shot, a, Vector2(700, a.y + a.d - 3.0))
	check(a.down > 0.0, "중갑도 다리를 쏘면 넘어진다")
	var before := a.hp
	g._bullet_hit(shot, a, a.center())
	check(is_equal_approx(before - a.hp, 30.0), "넘어진 중갑은 제대로 다친다")
	g.tick(0.02)
	for i in 200:
		a.tick(1.0 / 60.0, g)
	check(a.down <= 0.0 and a.h == 30.0, "넘어진 좀비는 다시 일어난다")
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
	g.add_bullet(Vector2(350, a.center().y), 0.0, Data.WEAPONS.bow, 20.0)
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
	# 화염방사기는 바닥에 불을 남긴다
	g._gain("weapon", "flame", 2)
	g.player.equip("flame", g)
	g.input.fire = true
	for i in 90:
		g.tick(1.0 / 60.0)
	check(g.fires.size() > 0, "화염방사기는 불을 남긴다")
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
	check(b.stage == 1 and b.h == 28.0, "처음엔 사람이다")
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
		check(b.h > 30.0 and b.x >= Data.WALL_X, "%d단계 몸으로 싸운다" % want)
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
			while result.is_empty() and steps < 30 * 60 * 40:
				steps += 1
				if g.phase == "shop":
					TestBot.buy(g)
					g.leave_shop()
				else:
					TestBot.play(g)
				if mode == "무적":
					g.player.hp = g.max_hp()
				g.tick(1.0 / 30.0)
			check(not result.is_empty(), "%s 판이 끝난다 (밤 %d, 남은 %d)" % [mode, g.night, g.zombies.size()])
			if not result.is_empty():
				check(result.gold == Save.gold, "정산 골드와 저장 골드가 같다")
				nights.append("%s%d밤/%dG/%d초" % ["생존 " if result.won else "", result.days, result.gold, result.time])
				if mode == "무적":
					check(result.won and result.days == Data.LAST_NIGHT, "30밤을 버티면 이긴다")
			g.free()
		print(mode, ": ", ", ".join(nights))
