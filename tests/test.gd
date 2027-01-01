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
	g.armor_grades = false
	add_child(g)
	g.set_process(false)
	return g


## 새로 나오는 좀비를 막는다
func _quiet(g: Game) -> void:
	g.plan.clear()
	g.rest_t = 0.0
	g.wave = 1
	g.to_spawn = 1
	g.spawn_t = 99999.0


func _ready() -> void:
	Save.path = "user://test_save_%d.json" % OS.get_process_id()
	Save.settings_path = "user://test_settings_%d.cfg" % OS.get_process_id()
	DirAccess.remove_absolute(Save.path)
	Save.load_game()
	# ONLY=_evo_rules,_wave_rules 처럼 고르면 그것만 돌린다. 여러 개를 나눠 한꺼번에 돌릴 때 쓴다
	var only := OS.get_environment("ONLY")
	for rule in ["_save_rules", "_shop_rules", "_combat_rules", "_v2_rules", "_v3_rules", "_review_rules", "_daily_rules", "_cash_rules", "_spear_rules", "_rank_rules", "_order_rules", "_skill_rules", "_foe_rules", "_stat_rules", "_sixty_rules", "_melee_evo_rules", "_evo_rules", "_guard_rules", "_wave_rules", "_beast_rules", "_sound_rules", "_full_runs", "_bestiary_rules", "_intro_rules", "_detail_rules", "_laser_rules", "_wound_rules", "_frame_rules", "_feel_rules", "_hold_rules", "_lab_rules", "_polish_rules", "_show_rules"]:
		if only == "" or only.split(",").has(rule):
			call(rule)
	for spare in ["", ".bak", ".tmp", ".broken"]:
		DirAccess.remove_absolute(Save.path + spare)
	print("검사 %d개, 실패 %d개" % [checks, fails])
	get_tree().quit(1 if fails else 0)


## 샷건을 장전하다 말고 쏴도 손이 한 칸에 멀리 튀지 않는다
func _cut_reload(id: String, wait: int) -> float:
	var g := new_game()
	_quiet(g)
	g.phase = "fight"
	var p := g.player
	g._gain("weapon", id)
	g.set_slot(0, id)
	p.weapon = id
	p.melee_out = false
	p.drawn = 1.0
	g.input.aim = p.pivot() + Vector2(200, 0)
	p.ammo[id] = 0
	var view := Actors.new()
	view.g = g
	var most := 0.0
	var last := Vector2.INF
	var n := 0
	for i in 160:
		if int(p.ammo[id]) >= 2:
			n += 1
		g.input.fire = n >= wait and n < wait + 3
		g.tick(1.0 / 60.0)
		var hand: Vector2 = view.gun_now(p, id)[2]
		if last != Vector2.INF and i > 20:
			most = maxf(most, hand.distance_to(last))
		last = hand
	view.free()
	g.free()
	return most


## 체력 막대, 울부짖음, 모아 보여 주는 피해 숫자, 액티브 이펙트, 의사의 변신
func _polish_rules() -> void:
	for id: String in ["shotgun", "shotgun2"]:
		for wait in [4, 8, 12, 16]:
			var most := _cut_reload(id, wait)
			check(most < 8.0, "%s 장전을 끊어도 손이 안 튄다 (%.1f)" % [id, most])
	var dt := 1.0 / 60.0
	var g := new_game()
	g.player.x = 300.0
	var z := _dummy(g, "walker", 520.0)
	z.hp = z.max_hp
	check(not Bars.seen(z, g), "안 다친 좀비에는 막대가 없다")
	# 잇달아 맞은 피해는 한 숫자로 합친다. 치명타는 따로 뜬다
	g.fx.nums.clear()
	for i in 6:
		g.fx.number(Vector2(500, 150), 10.0, false, false, false, false, 7)
	check(g.fx.nums.size() == 1 and g.fx.nums[0].t == "60", "산탄 여섯 발은 숫자 하나로 모인다")
	g.fx.number(Vector2(500, 150), 10.0, true, false, false, false, 7)
	g.fx.number(Vector2(500, 150), 10.0, false, false, false, false, 8)
	check(g.fx.nums.size() == 3, "치명타와 다른 몸의 숫자는 합치지 않는다")
	for boss in [["boss", 9], ["boss", 19]]:
		g.free()
		g = new_game()
		g.phase = "shop"
		g.night = boss[1]
		g.start_night()
		_quiet(g)
		z = g.add_zombie("boss", 700.0)
		z.entered = true
		check(not Bars.seen(z, g), "보스에는 작은 막대가 없다")
		var loud := false
		for i in 60 * 30:
			g.player.hp = 100.0
			if i == 600:
				z.hp = z.max_hp * 0.45
			g.tick(dt)
			loud = loud or g.howl.visible
		check(loud, "보스가 울부짖으면 고리가 퍼진다 %d" % boss[1])
	g.free()
	# 반쪽이 주사를 놓는 동안 머리를 맞으면 끊긴다. 몸을 맞으면 안 끊긴다
	for head in [false, true]:
		g = new_game()
		g.phase = "shop"
		g.night = 29
		g.start_night()
		_quiet(g)
		g.zombies.clear()
		z = g.add_zombie("final", 700.0)
		z.stage = 2
		z.entered = true
		z._fit()
		z.set_state("inject", 1.5)
		z.timer = 0.9
		g.damage_zombie(z, 10.0, 0.0, z.center(), {"head": head})
		check(z.sheet() == "final2" and z.state == ("reel" if head else "inject"), "주사는 머리를 맞아야 끊긴다 (%s, %s)" % [head, z.state])
		g.free()
	# 조명탄은 솟았다가 꺼지고, 응급 처치의 십자는 사라진다. 새 밤에는 남지 않는다
	g = new_game()
	_quiet(g)
	g.phase = "fight"
	g.fx.light_flare(g.player, 2.0)
	for i in 40:
		g.fx.tick(dt)
	check(g.fx.flare.has("at") and g.fx.flare.at.y < 90.0, "조명탄이 하늘에 뜬다")
	g.fx.patch(g.player)
	for i in 100:
		g.fx.tick(dt)
	check(g.fx.flare.is_empty() and g.fx.aids.is_empty(), "조명탄과 십자가 사라진다")
	g.free()


func _intro_rules() -> void:
	var words := ["2027년, 한강.", "대기업이 몰래 흘려보낸 산업폐수.", "일본에서 건너온 방사능 오염수.", "중국에서 건너온 외래종과 돌연변이들.",
		"한 병원이 몰래 버린 실험 폐기물.", "강물에 몸을 던진 수많은 사람들.", "끝내 건져 올리지 못한 시신들.", "그해 여름, 강바닥에서 모든 것이 뒤섞였다.",
		"최초의 그것은 한강에서 걸어 나왔다.", "9일 뒤, 서울 함락.", "31일 뒤, 대한민국 함락."]
	check(Intro.LINES == words, "시작 글 11줄이 정한 그대로다")
	check(Intro.LENGTH <= 25.0 and Intro.RADIO >= 3.0 and Intro.RADIO <= 4.0, "무전기는 3~4초, 글은 25초 안에 끝난다")
	for i in words.size():  # 자막 기준으로 1초에 12자
		check(Intro.hold(i) >= words[i].length() / 12.0, "읽을 시간이 있다: " + words[i])
	check(Intro.lines_at(Intro.TANGLE.x - 0.1).size() == Intro.PILE and Intro.lines_at(Intro.STARTS[Intro.PILE] - 0.1).is_empty()
		and Intro.lines_at(Intro.STARTS[Intro.PILE] + 0.5) == [Intro.PILE], "쌓인 줄이 사라진 뒤 '최초의 그것'만 뜬다")
	var tab := InputEventKey.new()
	tab.keycode = KEY_TAB
	tab.pressed = true
	var m: Node = load("res://main.tscn").instantiate()
	add_child(m)
	check(m.intro != null and m.root.get_child_count() == 0, "켜면 메뉴보다 연출이 먼저다")
	m.intro.advance(1.0)
	m.intro._input(tab)
	check(m.intro == null and m.root.get_child_count() > 0 and m.scene.visible, "Tab을 누르면 바로 메뉴다")
	m.scene.time = 50.0
	m.show_codex()
	m.show_menu()
	check(m.intro == null and m.scene.time == 50.0, "도감에서 돌아와도 연출이 없고 배경이 이어진다")
	for c in m.root.get_children():
		check(Rect2(0, 0, 640, 360).encloses(Rect2(c.position, c.size)), "메뉴가 화면 안에 있다: %s" % c)
	Save.run = {}
	m.start_run()
	check(m.game != null and not m.scene.visible, "판이 시작되면 배경을 멈춘다")
	m.show_menu()
	check(m.intro == null and m.game == null and m.scene.visible, "판에서 돌아올 때도 연출이 없다")
	remove_child(m)
	m.free()
	m = load("res://main.tscn").instantiate()
	add_child(m)
	m.intro.advance(Intro.RADIO + Intro.LENGTH - 0.1)
	check(m.intro != null, "끝까지 글이 떠 있다")
	m.intro.advance(0.2)
	check(m.intro == null and m.root.get_child_count() > 0, "다 보면 메뉴로 넘어간다")
	remove_child(m)
	m.free()


## 자국: 개수 제한, 사라짐, 밤이 바뀌면 지워짐. 싸움의 규칙에는 손대지 않는다
## 레이저가 그려진 총의 총구에서 시작하는가. 총마다 서기, 걷기, 달린 직후, 연사, 위아래 조준을 세 가지 FPS로 재서 1도트 안쪽이어야 한다
func _laser_rules() -> void:
	var worst := 0.0
	var count := 0
	var drawer := Actors.new()
	for id: String in Data.WEAPONS:
		var g := new_game()
		g.night = 2
		g.phase = "fight"
		_quiet(g)
		drawer.g = g
		var p := g.player
		var item: String = id + "_t0" if Hitbox.ITEMS.has(id + "_t0") else id
		var pic: Image = Art.info("items").tex.get_image()
		var q: PackedInt32Array = Art.info("items").cells
		var k: int = Hitbox.ITEMS.find(item) * 6
		for spot: Vector2 in Hitbox.MUZZLES[id]:
			# 그림에서 총구 높이의 맨 오른쪽 도트. 검은 윤곽 한 도트까지 센 값이라 총구는 그 안쪽 한 도트 언저리다
			var end := -99.0
			for y in [floori(spot.y * Cells.K) - 1, floori(spot.y * Cells.K), floori(spot.y * Cells.K) + 1]:
				var row: int = y + 40 * Cells.K - q[k + 5]
				for x in q[k + 2]:
					if row >= 0 and row < q[k + 3] and pic.get_pixel(q[k] + x, q[k + 1] + row).a > 0.5:
						end = maxf(end, (x + 1.0 + q[k + 4]) / Cells.K - 40.0 + 27.0)
			if not Data.WEAPONS[id].has("sink") and id != "pistol2":  # 쌍권총은 그림 한 장이 아니라 한 자루씩 따로 그린다
				check(spot.x > end - 1.7 and spot.x < end + 1.2, "%s: 총구 자리가 그림의 총 끝과 맞는다 (%.1f, %.1f)" % [id, end, spot.x])
		p.weapon = id
		g.slots[0] = id
		p.ammo[id] = 999
		var bad := 0.0
		for fps: float in [60.0, 100.0, 240.0]:
			for way in ["서기", "걷기", "달린 뒤", "연사"]:
				for up: float in [-0.9, 0.0, 0.7]:
					for face in [1, -1]:
						p.x = 320.0
						p.drawn = 1.0
						p.reload_t = 0.0
						p.tilt = 0.0
						p.ammo[id] = 999
						for i in int(fps * 0.35):
							var running: bool = way == "달린 뒤" and i < fps * 0.2
							g.input.merge({"move": float(face) if way != "서기" and way != "연사" else 0.0, "run": running, "fire": way == "연사", "aim": p.pivot() + Vector2(face, tan(up)) * 200.0}, true)
							p.tick(1.0 / fps, g)
							if p.running or p.tilt > 0.0 or p.drawn < 1.0:
								continue
							for n in Hitbox.MUZZLES[id].size():
								bad = maxf(bad, p.muzzle_of(n).distance_to(drawer.gun_tip(p, n)))
								count += 1
		check(bad <= 1.0, "%s: 레이저가 총구에서 시작한다 (%.3f)" % [id, bad])
		worst = maxf(worst, bad)
		g.free()
	drawer.free()
	print("레이저와 총구의 가장 큰 차이 %.3f도트, 잰 횟수 %d" % [worst, count])


## 체력이 낮을 때 화면 위아래의 피
func _wound_rules() -> void:
	var g := new_game()
	g.night = 2
	g.phase = "fight"
	_quiet(g)
	var w: Wounds = g.hud.wounds
	var at := func(share: float, sec := 2.0) -> float:
		g.player.hp = g.max_hp() * share
		for i in int(sec * 60):
			w.tick(1.0 / 60)
		return w.level
	check(at.call(0.5) == 0.0 and not w.visible, "체력이 넉넉하면 피가 없다")
	var a: float = at.call(0.3)
	var b: float = at.call(0.2)
	var c: float = at.call(0.1)
	check(a > 0.3 and b > a + 0.2 and c > b + 0.2, "30, 20, 10%%에서 점점 심해진다 (%.2f %.2f %.2f)" % [a, b, c])
	var d: float = at.call(0.6, 0.3)
	check(d > 0.0 and d < c, "회복하면 천천히 걷힌다")
	check(at.call(0.6, 4.0) == 0.0 and not w.visible, "다 걷힌다")
	at.call(0.1)
	g.phase = "shop"
	w.tick(0.1)
	check(not w.visible, "상점에는 나오지 않는다")
	g.free()


## 한창 싸우는 동안 그림에 없는 칸을 부르지 않는다
func _frame_rules() -> void:
	var g := new_game()
	g.night = 17
	g.phase = "fight"
	_quiet(g)
	g._gain("weapon", "lmg2")
	g.set_slot(0, "lmg2")
	g.player.equip("lmg2", g)
	var kinds := ["walker", "runner", "dog", "bird", "spitter", "armor", "bomber", "monkey", "fused", "brute"]
	var bad := {}
	for f in 2400:
		while g.zombies.size() < 40:
			g.add_zombie(kinds[(f + g.zombies.size()) % 10], g.cam_x + randf_range(0, 320)).entered = true
		g.player.hp = g.max_hp()
		TestBot.play(g)
		g.tick(1.0 / 60)
		for z in g.zombies:
			if (z.down <= 0.0 or z.crawl) and (z.frame() < 0 or z.frame() >= int(Art.info(z.skin()).cols)):
				bad[z.type + " " + z.state] = z.frame()
	check(bad.is_empty(), "없는 그림 칸을 부르지 않는다 %s" % bad)
	g.free()


func _detail_rules() -> void:
	var g := new_game()
	g.night = 2
	g.phase = "fight"
	_quiet(g)
	var m := g.fx.marks
	var p := g.player
	p.x = 300.0
	g.cam_x = 320.0
	for i in 200:
		m._print(Vector2(200 + i, 280), 1, i % 5 == 0, i % 3 != 0, 1.0)
		m._puff(Vector2(300, 200), Vector2.ZERO, Color.WHITE, 2.0, 1.0)
		m._splash(Vector2(300, 260), 1.0)
	check(m.prints.size() == Marks.MAX_PRINTS, "발자국은 정한 수를 넘지 않는다")
	check(m.smoke.size() <= Marks.MAX_SMOKE and m.ripples.size() <= Marks.MAX_RIPPLES, "연기와 물결도 정한 수를 넘지 않는다")
	check(m.prints[0].end <= m.prints[-1].end, "먼저 지워질 발자국이 앞에 있다")
	for i in 60:
		m.tick(0.1)
	check(m.smoke.is_empty() and m.ripples.is_empty(), "연기와 물결은 곧 사라진다")
	check(m.prints.all(func(q): return q.blood), "젖은 발자국이 핏자국보다 먼저 마른다")
	for i in 220:
		m.tick(0.1)
	check(m.prints.is_empty(), "발자국은 시간이 지나면 사라진다")
	# 피를 밟으면 몇 걸음만 핏자국이 남는다. 좀비는 큰 놈만 남긴다
	for i in 12:
		g.fx._stain(Vector2(400.0, Data.GROUND + 6.0), Color("7a1620"), Vector2(20, 3))
	p.d = 5.0
	m.look_at = 0.0
	var small := g.add_zombie("walker", 330.0)
	var big := g.add_zombie("brute", 330.0)
	var blood := 0
	for i in 30:
		for who in [p, small, big]:
			who.d = 5.0
			who.x = 340.0 + i * 15.0
			who.anim = PI * (i + 1) + 0.1
		m._steps()
	blood = m.prints.filter(func(q): return q.blood and not q.big).size()
	check(blood > 0 and blood <= 9, "주인공은 피를 밟은 뒤 몇 걸음만 핏자국을 남긴다 (%d)" % blood)
	check(m.prints.any(func(q): return q.blood and q.big), "큰 좀비도 핏자국을 남긴다")
	check(m.feet.size() == 2, "작은 좀비는 발자국을 남기지 않는다")
	# 날에 묻은 피
	g.melee_id = "axe"
	check(m.smears().is_empty(), "깨끗한 날에는 피가 없다")
	for i in 6:
		m.cut("axe", false)
	check(m.smears().size() == 2 and m.smears(true).is_empty(), "여러 번 베면 날에 피가 묻는다")
	for i in 400:
		m._weapon(0.1)
	check(m.smears().is_empty(), "날의 피는 천천히 마른다")
	# 덧그리는 조각이 그림의 칸 수와 맞는다
	check(Marshalls.base64_to_raw(Wear.DATA.vest).size() / 12 == int(Cells.DATA.hero[0]), "조끼 조각이 몸의 칸마다 있다")
	for k in ["vest_fight", "blood1_back", "blood1_front", "blood2_back", "blood2_front"]:
		check(Marshalls.base64_to_raw(Wear.DATA[k]).size() / 12 == Moves.CELLS.hero.size() / Fight.CELL, "덧그리는 조각이 근접 동작의 칸마다 있다: " + k)
	# 밤이 바뀌면 지워진다
	m.cut("axe", true)
	g.start_night()
	check(m.prints.is_empty() and m.blades.is_empty() and m.smoke.is_empty(), "밤이 바뀌면 자국이 지워진다")
	g.free()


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
	for i in 3000:  # 오래 해도 파일이 안 커지고 숫자가 안 어긋난다
		Save.wins += 1
		Save.gold += 7
		if i % 100 == 0:
			Save.save_game()
	Save.save_game()
	Save.load_game()
	check(Save.wins == 3000 and Save.gold == 21000 and FileAccess.get_file_as_bytes(Save.path).size() < 2000, "오래 해도 기록이 그대로다")
	# 설정: 처음에는 창모드 1600 x 900, 60 FPS. 바꾼 것은 남고, 깨지면 처음 값으로 돌아간다
	var was := [Save.mode, Save.screen, Save.fps, Save.volume, Save.music]
	DirAccess.remove_absolute(Save.settings_path)
	Save.load_settings()
	check(Save.mode == Save.WINDOW and Save.SCREENS[Save.screen] == Vector2i(1600, 900) and Save.fps == 60, "처음 켜면 창모드 1600 x 900, 60 FPS다")
	Save.fps = 200
	Save.mode = 1
	Save.volume = 0.3
	Save.music = 0.2
	Save.save_settings()
	Save.fps = 60
	Save.music = 0.5
	Save.load_settings()
	check(Save.fps == 200 and Save.mode == 1 and is_equal_approx(Save.volume, 0.3) and is_equal_approx(Save.music, 0.2), "바꾼 설정이 다음에도 남는다")
	f = FileAccess.open(Save.settings_path, FileAccess.WRITE)
	f.store_string("[settings
fps=")
	f.close()
	Save.load_settings()
	check(Save.mode == Save.WINDOW and Save.fps == 60, "설정 파일이 깨지면 처음 값으로 켜진다")
	DirAccess.remove_absolute(Save.settings_path)
	f = FileAccess.open(Save.path, FileAccess.WRITE)
	f.store_string('{"gold": 115, "volume": 0.5, "fps": 240, "mode": 2, "screen": 3}')
	f.close()
	Save.load_settings()
	check(Save.fps == 60 and Save.mode == 2 and Save.screen == 3 and is_equal_approx(Save.volume, 0.5), "옛 버전의 설정을 이어받되 FPS는 60으로 시작한다")
	# 먼저 받은 v0.5가 240을 적어 둔 설정 파일
	var old_cfg := ConfigFile.new()
	for pair in [["volume", 0.4], ["music", 0.6], ["mode", 1], ["screen", 2], ["fps", 240]]:
		old_cfg.set_value("settings", pair[0], pair[1])
	old_cfg.save(Save.settings_path)
	Save.load_settings()
	check(Save.fps == 60 and Save.mode == 1 and Save.screen == 2 and is_equal_approx(Save.volume, 0.4) and is_equal_approx(Save.music, 0.6), "저장된 240도 한 번은 60으로 시작하고 나머지는 그대로다")
	Save.fps = 240
	Save.save_settings()
	Save.fps = 60
	Save.load_settings()
	check(Save.fps == 240, "그 뒤에 직접 고른 240은 남는다")
	Save.mode = was[0]
	Save.screen = was[1]
	Save.fps = was[2]
	Save.volume = was[3]
	Save.music = was[4]
	DirAccess.remove_absolute(Save.settings_path)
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


func _bestiary_rules() -> void:
	Save.beasts = {}
	var g := new_game()
	_quiet(g)
	var n := g.kills
	for tint: float in [0.0, 0.0, 0.999]:
		var z := g.add_zombie("walker", g.player.x + 200.0)
		z.tint = tint
		g.kill_zombie(z)
		g.kill_zombie(z)  # 이미 죽은 놈은 또 안 센다
	check(Bestiary.count("walker") == 3 and g.kills == n + 3, "처치하면 도감에 한 마리씩 적힌다")
	check(Bestiary.looks("walker") == [0, Art.rows("walker") - 1], "서로 다른 모습만 모인다")
	var low := g.add_zombie("runner", g.player.x + 200.0)
	low.tint = 0.999
	low.cripple()
	g.kill_zombie(low)
	check(Bestiary.count("runner") == 1 and Bestiary.looks("runner") == [Art.rows("runner") - 1], "기어 다녀도 같은 좀비로 친다")
	var bomb := g.add_zombie("bomber", g.player.x + 900.0)
	g.kill_zombie(bomb, {"fuse": true, "quiet_end": true})
	check(Bestiary.count("bomber") == 0, "스스로 터진 놈은 처치가 아니다")
	for day in [10, 20]:
		g.night = day
		g.kill_zombie(g.add_zombie("boss", g.player.x + 300.0))
	check(Bestiary.count("boss10") == 1 and Bestiary.count("boss20") == 1, "보스는 날마다 따로 적힌다")
	g.night = 30
	var last := g.add_zombie("final", g.player.x + 300.0)
	check(Bestiary.count("final1") == 0, "의사는 쓰러뜨리기 전까지 안 열린다")
	last.stage = 3
	g.kill_zombie(last)
	check(range(1, 4).all(func(i): return Bestiary.count("final%d" % i) == 1), "의사를 쓰러뜨리면 세 단계가 다 열린다")
	g.free()
	# 저장
	var was: Dictionary = Save.beasts.duplicate(true)
	Save.save_game()
	Save.beasts = {}
	Save.load_game()
	check(Save.beasts == was and Save.beasts.walker.looks[0] is int, "도감은 저장했다 불러와도 그대로다")
	Save.beasts["bird"] = {"n": 5, "looks": [4, 1, 3]}
	Save.beasts["fused"] = {"n": 5, "looks": [2, 0, 7]}
	check(Bestiary.looks("bird") == [3, 1] and Bestiary.rows("bird").size() == 4, "수류탄을 떨군 새는 따로 세지 않는다")
	check(Bestiary.FOES.keys().all(func(id): return Bestiary.KINDS[id].size() == Bestiary.rows(id).size()), "모든 모습에 이름이 있다")
	check(Bestiary.looks("fused") == [0, 6] and Bestiary.rows("fused").size() == 3, "사람을 뜯어 낸 군체는 따로 세지 않는다")
	Save.beasts.erase("bird")
	Save.beasts.erase("fused")
	Bestiary._add("walker", 0)
	check(Bestiary.count("walker") == 4 and Bestiary.looks("walker").size() == 2, "불러온 뒤에도 이어서 센다")
	var f := FileAccess.open(Save.path, FileAccess.WRITE)
	f.store_string('{"gold": 40, "wins": 2, "codex": ["inferno"]}')
	f.close()
	Save.load_game()
	check(Save.gold == 40 and Save.wins == 2 and Save.codex == ["inferno"] and Save.beasts.is_empty(), "도감이 없던 옛 저장도 읽힌다")
	f = FileAccess.open(Save.path, FileAccess.WRITE)
	f.store_string('{"gold": 41, "beasts": {"walker": {"n": 5, "looks": [0, 99, "x", -1]}, "ghost": {"n": 3}, "dog": 7, "bird": {"n": "a"}, "armor": {"n": 2}}}')
	f.close()
	Save.load_game()
	check(Save.gold == 41 and Save.beasts.keys() == ["walker", "armor"] and Bestiary.looks("walker") == [0] and Bestiary.looks("armor") == [], "이상한 기록은 거르고 읽는다")
	# 빠진 좀비가 없고, 적어 둔 숫자가 실제와 같다
	check(Data.ZOMBIES.keys().all(func(id): return id in ["boss", "final"] or Bestiary.FOES.has(id)) and Data.BOSS_CUT.keys() == Bestiary.BOSSES.keys(), "모든 좀비와 보스가 도감에 있다")
	check(Bestiary.FOES.armor[1].contains("%d%%" % roundi(100.0 - Data.ARMOR_MULT * 100.0)) and Bestiary.FOES.bomber[1].contains("%d초" % Data.FUSE), "도감의 숫자가 규칙과 같다")
	check(Bestiary.grade("armor") == "중갑  (피해 -30%)" and Bestiary.grade("runner") == "경갑" and Bestiary.grade("final2") == "피해 -20%", "방어구 등급을 그대로 보여 준다")
	var page := Control.new()
	add_child(page)
	for id: String in Bestiary.FOES.keys() + Bestiary.BOSSES.keys():
		Bestiary.picked = id
		Ui.clear(page)
		Bestiary.open(page, func(): pass)
	check(page.get_child_count() > 20, "모든 쪽이 열린다")
	page.free()
	Bestiary.picked = "walker"
	Save.beasts = {}
	Save.save_game()
	Save.load_game()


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
	for i in 15:
		m.tick(1.0 / 60.0)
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
	m._gain("active", "grenade", 0)
	m._gain("active", "stim", 3)
	m._gain("active", "grenade", 0)
	check(m.next_tier("grenade") == 1, "액티브는 한 등급씩")
	m.input.q = true
	m.tick(1.0 / 60.0)
	check(m.nades.is_empty() and m.aiming == 0, "Q를 누르면 겨눈다")
	m.tick(1.0 / 60.0)
	m.input.fire = true
	m.tick(1.0 / 60.0)
	m.input.fire = false
	check(m.nades.size() == 3 and m.actives[0].cd > 0.0, "눌러서 수류탄을 던진다")
	m._gain("perk", "demo", 3)
	check(m.discover().is_empty(), "수류탄이 일반이면 조합이 아니다")
	m.ranks.grenade = 3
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
	var was_fast := a.speed
	for i in 2:
		g._bullet_hit(shot, a, a.center(), "legs")
	check(a.down > 0.0, "중갑도 다리를 쏘면 넘어진다")
	var before := a.hp
	g._bullet_hit(shot, a, a.center(), "body")
	check(is_equal_approx(before - a.hp, 30.0), "넘어진 중갑은 제대로 다친다")
	check(a.crawl and a.parts().size() == 3, "다리를 쏘면 앞으로 엎어지고 머리가 남는다")
	g.tick(0.02)
	for i in 160:
		a.tick(1.0 / 60.0, g)
	check(a.down <= 0.0 and a.crawl and a.h < 30.0, "다리를 맞은 좀비는 기어 온다")
	a.hp = a.max_hp
	before = a.hp
	g._bullet_hit(shot, a, a.center(), "head")
	check(is_equal_approx(before - a.hp, 32.0), "기는 중갑은 머리도 제대로 맞는다 %f" % (before - a.hp))
	a.hp = a.max_hp
	var rising := 0
	for i in 420:
		a.tick(1.0 / 60.0, g)
		if a.rise_t > 0.0:
			rising += 1
			check(a.frame() >= Hitbox.SETS.armor_low.rise and a.frame() < Hitbox.SETS.armor_low.rise + Hitbox.SETS.armor_low.rises, "일어서는 그림")
	check(absi(rising - 60) < 4 and not a.crawl and a.h == a.tall and is_equal_approx(a.speed, was_fast), "몇 초 기다가 일어나 다시 걷는다 (%d, %.1f)" % [rising, a.speed])
	a.cripple()
	check(a.crawl and is_equal_approx(a.speed, was_fast * Data.CRAWL_SPEED), "또 넘어진다")
	var t2 := g.add_zombie("walker", 700.0)
	t2.topple(1)
	for i in 200:
		t2.tick(1.0 / 60.0, g)
	check(t2.down <= 0.0 and not t2.crawl and t2.h == t2.tall, "망치나 멧돼지에 넘어진 좀비는 일어난다")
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
	_quiet(g)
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
	check(g.zombies.is_empty() or g.zombies[0].burn > 0.0 or g.zombies[0].fireproof(), "화염방사기에 맞으면 불탄다")
	g.input.fire = false
	# 연속 처치
	g.streak = 23
	check(is_equal_approx(g.streak_bonus(), 0.08), "5마리마다 2%씩 오른다")
	p.iframe = 0.0
	g.hurt_player(5.0, 900.0)
	check(g.streak == 0, "맞으면 연속 처치가 끊긴다")
	# 저주
	var hp := g.max_hp()
	var dmg := g.damage_mult()
	g._gain("curse", "blood", 0)
	check(g.max_hp() == hp * 0.5 and is_equal_approx(g.damage_mult(), dmg * 1.5), "유리 심장은 체력 절반, 공격력 1.5배")
	g._gain("curse", "flesh", 0)
	g.dollars = 999
	p.hp = 1.0
	g.curses.erase("blood")
	check(g.buy_heal(), "허기여도 치료는 산다")
	# 피의 달
	g.night = 11
	g.next_event = "blood"
	g.zombies.clear()
	g.start_night()
	check(g.plan.reduce(func(a, b): return a + b) == Data.night_count(12) * 2 and g.plan.size() == 4, "피의 달엔 좀비가 두 배")
	g.free()
	# 최종 보스 세 단계
	var f := new_game()
	f.night = 29
	f.zombies.clear()
	f.start_night()
	check(f.phase == "final" and f.plan.size() == 1, "마지막 밤은 멈춘 채 연출로 시작한다")
	var still := f.player.x
	f.input.move = 1.0
	Save.seen_final = false
	f.skip()
	f.tick(1.0 / 30.0)
	check(f.phase == "final" and f.player.x == still, "처음엔 못 넘기고, 멈춘 동안 안 움직인다")
	Save.seen_final = true
	f.plan.assign([1])
	f.skip()
	check(f.phase == "fight" and f.boss != null and not f.resting(), "두 번째부터는 Tab으로 넘긴다")
	f.input.move = 0.0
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
	f.nades.append({"p": Vector2(b.x, Data.GROUND), "v": Vector2.ZERO, "d": b.d, "vd": 0.0, "t": 0.5, "rot": 0.0, "dmg": 1.0})
	f.tick(1.0 / 60.0)
	check(b.state == "roll", "수류탄이 오면 구른다")
	# 총을 몰아 맞아도 구르고, 구른 뒤 한동안은 다시 구르지 않는다
	var pelt := func(times: int, dmg: float, gap: int) -> int:
		f.nades.clear()
		b.set_state("walk", 0.0)
		b.x = 600.0
		b.cooldown = 99.0
		b.dodge_cd = 0.0
		b.press_cd = 0.0
		b.pressed = 0.0
		var n := 0
		for i in times:
			var was := b.state
			b.hp = b.max_hp
			f.damage_zombie(b, dmg, 0.0, b.center())
			for k in gap:
				f.player.hp = 100.0
				f.tick(1.0 / 60.0)
			n += int(b.state == "roll" and was != "roll")
		return n
	check(pelt.call(8, 1.0, 5) == 0, "몇 대로는 구르지 않는다")
	check(pelt.call(20, 1.0, 5) == 1, "짧은 사이 여러 대 맞으면 한 번 구른다")
	check(pelt.call(12, 1.0, 60) == 0, "띄엄띄엄 맞으면 구르지 않는다")
	check(pelt.call(1, b.max_hp / 3.0 * 0.09, 3) == 1, "아주 센 한 발에도 구른다")
	b.set_state("burst", 0.0)
	b.press_cd = 0.0
	b.pressed = 2.0
	b.shots_left = 3
	b.mag = 9
	b.dodge_cd = 0.0
	f.tick(1.0 / 60.0)
	check(b.state == "burst", "쏘던 것을 끊고 구르지는 않는다")
	b.cooldown = 0.0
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
	# 챕터를 깨면 클리어 횟수와 골드가 남는다
	var wins := Save.wins
	var gold := Save.gold
	var w := new_game()
	w.night = 30
	w._end(true)
	check(Save.wins == wins + 1 and Save.gold > gold, "챕터를 깨면 클리어 횟수와 골드가 늘어난다")
	w.free()


func _v3_rules() -> void:
	# 모든 그림에 부위가 있고, 위에서부터 머리, 몸통, 다리 순서다
	for id in Hitbox.PARTS:
		check(Hitbox.PARTS[id].size() == Art.rows(id) or id == "final1", id + " 그림 줄마다 부위가 있다")
		for row in Hitbox.PARTS[id]:
			for f in row.size():
				var p: Array = row[f]
				if id == "boss20" and f >= 60 and f < 138 or Hitbox.SETS.get(id, {}).has("die") and f >= int(Hitbox.SETS[id].die) or id == "runner" and f == 133:
					continue  # 땅속에 있거나, 거꾸로 떨어지거나, 이미 죽은 칸
				check(p.size() == 3 and p.all(func(r): return r.size.x >= 1.5 and r.size.y >= 1.5), id + " 부위 크기 %s" % [p])
				if id.ends_with("_low") and f >= 3:
					check(p[0].get_center().x > p[1].get_center().x and p[1].get_center().x > p[2].get_center().x, id + " 엎드리면 머리가 앞")
				elif id != "bird":
					check(p[0].get_center().y < p[2].get_center().y, id + " 머리가 다리보다 위")
	# 상점 설명이 실제 성능과 맞는지
	for id in Data.WEAPONS:
		var w: Dictionary = Data.WEAPONS[id]
		check(id == "pistol" or w.get("evolved", false) or w.has("shell") or w.reload > Data.WEAPONS.pistol.reload, id + "보다 권총 장전이 빠르다")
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
	_quiet(k)
	check(k.kit == {"mine": 3, "barricade": 3} and k.bars.is_empty(), "산 설치물은 손에 들고 시작한다")
	for n in 3:
		check(k.place("barricade", Vector2(Data.BAR_X, (n * 2 + 1) * Data.CELL.y)), "바리케이드 %d번째 조각을 놓는다" % (n + 1))
	check(not k.place("barricade", Vector2(300.0, 40.0)) and is_equal_approx(k.bar_max * 3.0, Data.BAR_HP), "바리케이드는 세 조각이고 체력을 나눠 가진다")
	k.mines.clear()
	k.player.x = 200.0
	k.player.iframe = 0.0
	for id in ["walker", "runner", "dog", "armor", "spitter"]:
		k.add_zombie(id, 620.0)
	var worst := 9999.0
	for i in 60 * 5:
		k.tick(1.0 / 60.0)
		if k.bars.size() == 3:
			for z in k.zombies:
				worst = minf(worst, z.x)
	check(worst > Data.BAR_X - 12.0 and k.bars.any(func(b): return b.hp < k.bar_max), "길을 다 막으면 부수려고 한다 (%.0f)" % worst)
	for i in 60 * 60:
		if k.bars.size() == 3:
			k.tick(1.0 / 60.0)
	check(k.bars.size() < 3, "바리케이드는 언젠가 부서진다")
	k.player.hp = 9999.0
	for i in 60 * 9:
		k.tick(1.0 / 60.0)
	check(k.zombies.filter(func(z): return z.type != "spitter").all(func(z): return z.x < Data.BAR_X), "빈 곳으로 돌아서 온다 (%s)" % [k.zombies.map(func(z): return [z.type, roundi(z.x), roundi(z.d), z.state])])
	# 두 조각만 놓으면 남은 틈으로 온다
	k.zombies.clear()
	k.bars.clear()
	k.kit.barricade = 2
	k.place("barricade", Vector2(Data.BAR_X, Data.CELL.y))
	k.place("barricade", Vector2(Data.BAR_X, 3.0 * Data.CELL.y))
	for n in 6:
		k.add_zombie("walker", 600.0 + n * 14.0).d = 8.0 + n * 15.0
	for i in 60 * 14:
		k.player.hp = 9999.0
		k.tick(1.0 / 60.0)
	check(k.zombies.all(func(z): return z.x < Data.BAR_X), "틈으로 몰려서 모두 지나온다 (%s)" % [k.zombies.map(func(z): return roundi(z.x))])
	k.zombies.clear()
	k.bars.clear()
	k.kit.barricade = 3
	for n in 3:
		k.place("barricade", Vector2(Data.BAR_X, (n * 2 + 1) * Data.CELL.y))
	# 두 조각의 경계에서도 더 가까운 줄이 막는다
	var edge := k.add_zombie("walker", Data.BAR_X + 40.0)
	for at in range(0, int(Data.DEPTH) + 1):
		edge.d = at
		var bar := k.wall_ahead(edge, -1, k.player.x)
		check(not bar.is_empty() and absf(bar.d - at) <= Data.CELL.y + 1.0, "빈틈없는 바리케이드는 어디서나 막는다 (%d)" % at)
	k.zombies.clear()
	var boss := k.add_zombie("boss", 600.0)
	for i in 60 * 8:
		k.tick(1.0 / 60.0)
	check(k.bars.size() < 3, "보스는 바리케이드를 부수고 온다 (%.0f)" % boss.x)
	k.bars.clear()
	k.zombies.clear()
	k.waves.clear()
	k.cars.clear()
	k.mines.assign([{"x": 700.0, "d": 30.0}])
	var bomb := k.add_zombie("walker", 705.0)
	bomb.d = 30.0
	k.tick(1.0 / 60.0)
	check(k.mines.size() == 1 and k.mines[0].has("press"), "밟으면 먼저 눌린다")
	for i in 40:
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
	for id in Data.GUNS:
		var w: Dictionary = Data.WEAPONS[id]
		check(id == "breaker" or w.dmg * w.pellets < Data.WEAPONS.breaker.dmg, "브레이커가 %s보다 세다" % id)
	for id in Data.BLADES:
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
		_quiet(g)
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
		_quiet(g)
		g.player.hp = 100.0
		g.zombies.clear()
		var z := g.add_zombie("walker", 430.0)
		z.hp = 9999.0
		z.max_hp = 9999.0
		z.d = g.pet.d
		z.entered = true
		for i in 400:
			g.tick(1.0 / 60.0)
		check(z.hp < 9999.0, "생존자가 %s로 쏜다" % gun)
	g.zombies.clear()
	g.pet.reload_t = 0.0
	var near := g.add_zombie("walker", g.pet.x + 30.0)
	near.d = g.pet.d
	near.entered = true
	for i in 45:
		near.x = g.pet.x + 30.0
		g.pet._survivor(1.0 / 60.0, g)
	check(near.hp < near.max_hp and g.pet.close, "붙으면 근접으로 친다")
	g.pet.iframe = 0.0
	g.pet.hurt(9999.0, 900.0, g)
	check(not g.pet.up() and g.pet.state == "down" and g.pet.frame() >= int(Hitbox.SETS.survivor.kneel), "체력이 다하면 무릎 꿇는다")
	g.phase = "shop"
	g.start_night()
	check(g.pet.state == "rise" and g.pet.hp == Data.ALLY_HP, "다음 날 체력이 다 찬다")
	for i in 60 * 4:
		g.pet.tick(1.0 / 60.0, g)
	check(g.pet.up(), "다음 날 다시 일어난다")
	# 까마귀
	g.call_pet("crow")
	check(is_equal_approx(g.income_mult(), 1.02), "까마귀는 달러 2%")
	# 멧돼지: 5마리엔 가만있고 6마리면 돌진한다. 피해만으로는 다 못 죽인다
	for n in [5, 6]:
		g.call_pet("boar")
		g.phase = "shop"
		g.night = 0
		g.start_night()
		_quiet(g)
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
	_quiet(g)
	g.zombies.clear()
	for id in ["walker", "bomber", "armor"]:
		g.add_zombie(id, 500.0).entered = true
	for i in 60 * 5:
		g.pet.tick(1.0 / 60.0, g)
		if g.marked != null:
			break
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
	check(b.kit == {"mine": 3, "wire": 3, "barricade": 3} and b.gear.has("wire"), "산 밤에 설치할 수 있다")
	b.hurt_player(1.0, 900.0)
	b.save_day()
	Save.load_game()
	var c := new_game(true)
	check(c.phase == "fight" and c.kit.size() == 3 and c.gear.has("medkit"), "밤을 다시 시작하면 산 것도 그대로다")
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
	_quiet(g)
	var z := g.add_zombie("walker", 1500.0)
	g._drop_cash(z, 10, 1)
	z.dead = true
	for i in int((Data.CASH_LIFE - 0.2) * 60):
		g._pickups(1.0 / 60.0)
	check(g.pickups.size() == 1 and g.dollars == 0, "8초까지는 바닥에 있다")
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


## 산성 침, 수류탄 새, 무기 든 좀비, 소방관, 다친 경찰
func _foe_rules() -> void:
	var g := new_game()
	g.night = 12
	g.phase = "fight"
	_quiet(g)
	var p := g.player
	p.x = 500.0
	# 침: 서 있으면 맞고 비키면 안 맞는다
	for stay in [true, false]:
		p.hp = 100.0
		p.iframe = 0.0
		p.x = 500.0
		var z := g.add_zombie("spitter", 700.0)
		g.spit_acid(z)
		z.dead = true
		check(g.acids.size() == 1 and g.acids[0].to == Vector2(500.0, p.d), "침은 선 자리를 노린다")
		if not stay:
			p.x += 60.0
		for i in 120:
			g._projectiles(1.0 / 60.0)
		check((p.hp < 100.0) == stay and g.acids.is_empty(), "침은 비키면 안 맞는다 (%s)" % stay)
	g.zombies.clear()
	for i in 12:
		var z := g.add_zombie("spitter", p.x + 200.0)
		z.entered = true
	var most := 0
	for i in 600:
		p.hp = 100.0
		g.tick(1.0 / 60.0)
		most = maxi(most, g.acids.size())
	check(most > 0 and most <= Data.ACID_MAX, "침은 한 번에 %d개까지 (%d)" % [Data.ACID_MAX, most])
	# 수류탄 새
	g.zombies.clear()
	g.acids.clear()
	for how in ["떨군다", "쏴 죽인다"]:
		g.nades.clear()
		p.hp = 100.0
		p.iframe = 0.0
		p.reload_t = 0.0
		var b := g.add_zombie("bird", p.x + 40.0)
		b.mutant = true
		b.bomb = true
		b.entered = true
		check(b.row() == 3, "수류탄을 쥔 그림")
		if how == "떨군다":
			for i in 130:
				b.tick(1.0 / 60.0, g)
				if not b.bomb:
					break
			check(not b.bomb and b.row() == 4 and g.nades.size() == 1 and g.nades[0].foe > 0.0, "수류탄을 떨군다")
			b.dead = true
		else:
			g.kill_zombie(b)
			check(g.nades.size() == 1 and g.nades[0].foe == 0.0, "죽이면 그 자리에 떨어진다")
		for i in 80:
			g._projectiles(1.0 / 60.0)
		check(g.nades.is_empty() and (p.hp < 100.0) == (how == "떨군다"), "새 수류탄: " + how)
	g.zombies.clear()
	var birds := 0
	for i in 3000:
		var b := g.add_zombie("bird", 900.0)
		birds += int(b.bomb)
		check(false, "수류탄 새는 한 마리만") if g.zombies.filter(func(o): return o.bomb).size() > 1 else null
		b.dead = true
		g.zombies.clear()
	check(birds > 200 and birds < 400, "수류탄 새는 약 10%% (%d/3000)" % birds)
	# 무기는 무장 좀비만 든다
	var armed := 0
	for i in 2000:
		var z := Zombie.make("armor", 900.0, 30)
		armed += int(z.arm != "")
		check(false, "무장 좀비의 무기") if z.arm != "" and z.arm != Data.ARMOR_ARMS[z.row()] else null
	check(absf(armed / 2000.0 - Data.ARMED_ARMOR) < 0.05, "무기 든 무장 좀비 %d/2000" % armed)
	for id: String in Lab.FOES:
		check(id == "armor" or range(60).all(func(_i): return Zombie.make(id, 900.0, 30).arm == ""), id + "은 무기를 들지 않는다")
	for id in Data.FOE_ARMS:
		check(Data.FOE_ARMS[id].far + 24.0 + 6.0 + 5.0 < Data.MELEE.knife.reach + 6.0, id + " 는 단검보다 짧다")
	# 소방관: 불은 안 통하고 총과 폭발은 통한다
	g.zombies.clear()
	for row in 3:
		var z := g.add_zombie("armor", 600.0)
		z.tint = (row + 0.5) / 3.0
		z.ignite(3.0, 10.0)
		g._bullet_hit({"dmg": 10.0, "v": Vector2(1, 0), "knock": 0.0, "blast": 0.0, "bounced": false, "turret": false, "last": false, "arrow": false, "flame": true}, z, z.center(), "legs")
		check((z.burn > 0.0) == (row != 1) and (z.hp < z.max_hp) == (row != 1), "불 면역은 소방관만 %d" % row)
		var had := z.hp
		g.explode(Vector2(z.x, z.d), 60.0, 40.0)
		check(z.hp < had, "폭발은 통한다")
		z.dead = true
	# 기는 놈은 점프로 넘는다
	g.zombies.clear()
	var c := g.add_zombie("walker", p.x + 25.0)
	c.d = p.d
	c.entered = true
	g.hurt_legs(c, 99999.0, 1.0, true)
	check(c.crawl, "다리를 맞으면 엎어져 긴다")
	for jump in [true, false]:
		p.hp = 100.0
		for i in 200:
			p.iframe = 0.0
			p.y = Data.GROUND - (12.0 if jump else 0.0)
			c.d = p.d
			c.tick(1.0 / 60.0, g)
		check((p.hp < 100.0) != jump, "기는 놈의 공격은 뛰면 안 맞는다 (%s)" % jump)
	p.y = Data.GROUND
	# 다친 경찰: 근접과 총을 번갈아 들지 않는다
	g.zombies.clear()
	for id in ["rifle"]:
		g._gain("weapon", id)
	g._gain("melee", "bat")
	g._gain("melee", "axe")
	g._gain("pet", "survivor")
	g.ally_gun = "rifle"
	g.ally_melee = "bat"
	g.pet = Pet.make("survivor", p)
	var foe := g.add_zombie("walker", g.pet.x + 200.0)
	foe.entered = true
	var swaps := 0
	for i in 240:
		foe.hp = 9999.0
		foe.max_hp = 9999.0
		foe.d = g.pet.d
		foe.x = g.pet.x + 58.0 + sin(i * 0.5) * 9.0
		var was := g.pet.close
		g.pet.tick(1.0 / 60.0, g)
		swaps += int(was != g.pet.close)
	check(swaps <= 1 and g.pet.close, "경계에서 무기를 계속 바꾸지 않는다 (%d)" % swaps)
	foe.x = g.pet.x + 160.0
	g.pet.tick(1.0 / 60.0, g)
	check(not g.pet.close, "멀어지면 다시 총")
	g.ally_melee = ""
	foe.x = g.pet.x + 30.0
	g.pet.tick(1.0 / 60.0, g)
	check(not g.pet.close, "근접 무기가 없으면 계속 총")
	foe.dead = true
	g.zombies.clear()
	p.x = 1400.0
	var t := 0.0
	while absf(g.pet.x - p.x) > 80.0 and t < 60.0:
		g.pet.tick(1.0 / 60.0, g)
		t += 1.0 / 60.0
	check(t < 25.0, "느려도 따라온다 (%.1f초)" % t)
	g.free()
	Save.run = {}


## 상점에 적힌 성능이 싸움에서 나오는 값과 같다
func _stat_rules() -> void:
	var g := new_game()
	g.night = 3
	g.event = ""
	Save.stats.merge({"atk": 4, "crit": 3, "reload": 6}, true)
	for id in Data.WEAPON_ORDER:
		g._gain("weapon", id)
	for id in Data.MELEE_ORDER:
		g._gain("melee", id)
	for step in 3:
		if step == 1:
			for id in ["dmg", "rate", "crit", "reload", "mag", "might", "critdmg", "wide"]:
				g._gain("perk", id, 3)
		elif step == 2:
			for id in ["blood", "bone", "frenzy", "jam", "over"]:
				g._gain("curse", id)
			g.player.hp = g.max_hp()
		for id in Data.WEAPON_ORDER:
			var s := {}
			for row in g.weapon_stats("weapon", id):
				s[row[0]] = row
			var p := g.player
			p.melee_out = false
			p.weapon = id
			p.ammo[id] = 5
			p.reload_t = 0.0
			p.fire_cd = 0.0
			p.heat = 0.0
			p.overheated = false
			g.bullets.clear()
			g.zombies.clear()
			g.input.aim = p.pivot() + Vector2(300, 0)
			p.aim = 0.0
			g.input.fire = true
			var w: Dictionary = Data.WEAPONS[id]
			if w.has("heat"):
				var z := g.add_zombie("walker", p.x + 100.0)
				z.d = p.d
				z.hp = 99999.0
				z.max_hp = 99999.0
				g.input.aim = z.center()
				p.aim = (z.center() - p.pivot()).angle()
				g.perks.crit = -9.0
				p._laser(g, w)
				g.perks.crit = 3.0 if step > 0 else 0.0
				check(absf(99999.0 - z.hp - s["공격력"][3]) < 0.05, "레이저 공격력 %f %f" % [99999.0 - z.hp, s["공격력"][3]])
			else:
				p._gun(0.0, g, w)
				check(g.bullets.size() == int(w.pellets) and is_equal_approx(g.bullets[0].dmg, s["공격력"][3]), id + " 공격력")
				p.start_reload(g)
				check(is_equal_approx(p.reload_t, s["장전"][3]), id + " 장전")
				check(g.mag_size(id) == s["탄창"][3], id + " 탄창")
				p.reload_t = 0.0
			check(is_equal_approx(1.0 / p.fire_cd, s["공격 속도"][3]), id + " 공격 속도")
			check(is_equal_approx(g.crit_chance() * 100.0, s["치명타 확률"][3]), id + " 치명타")
			check(s["공격력"][1] == w.dmg and is_equal_approx(s["공격력"][2], w.dmg * 1.2), id + " 골드 몫")
		g.input.fire = false
		for id in Data.MELEE_ORDER:
			var s := g.weapon_stats("melee", id)
			g.zombies.clear()
			var z := g.add_zombie("walker", g.player.x + 25.0)
			z.d = g.player.d
			z.hp = 99999.0
			z.max_hp = 99999.0
			g.melee_id = id
			g.player.melee_out = true
			g.input.aim = z.center()
			g.player.stab_at = z.center()
			g.player.face = 1
			g.melee_hit()
			check(absf(99999.0 - z.hp - s[0][3]) < 0.05, id + " 근접 공격력 %f %f" % [99999.0 - z.hp, s[0][3]])
	g.free()
	for id in Data.STAT_ORDER:
		Save.stats[id] = 0
	Save.run = {}


## 바뀐 스킬, 계약, 액티브 등급
func _skill_rules() -> void:
	var g := new_game()
	g.night = 5
	g.event = ""
	Save.stats.crit = 0
	var shot := {"dmg": 10.0, "v": Vector2(1, 0), "knock": 0.0, "blast": 0.0, "bounced": false, "turret": false, "last": false, "arrow": false, "flame": false}
	var hit := func(z: Zombie, flame := false):
		var had := z.hp
		shot.flame = flame
		g._bullet_hit(shot, z, z.center(), "body")
		return had - z.hp
	var fresh := func() -> Zombie:
		var z := g.add_zombie("walker", 500.0)
		z.max_hp = 1000.0
		z.hp = 1000.0
		return z
	g.perks.first = 1.0
	var z: Zombie = fresh.call()
	check(is_equal_approx(hit.call(z), 13.0) and is_equal_approx(hit.call(z), 13.0), "가득 찬 적은 한 번에 맞은 탄 전부 +30%")
	g.time_played += 1.0
	check(is_equal_approx(hit.call(z), 10.0), "다친 적에게는 선제 사격이 없다")
	g.perks.erase("first")
	# 처형인
	z.hp = 38.0
	hit.call(z)
	check(not z.dead, "처형인이 없으면 안 죽는다")
	g.perks.exec = 1.0
	hit.call(z)
	check(z.dead, "체력 3% 아래는 즉시 처치한다")
	var b := g.add_zombie("boss", 600.0)
	b.hp = b.max_hp * 0.02
	g.damage_zombie(b, 1.0, 0.0, b.center())
	check(not b.dead, "처형인은 보스에게 안 듣는다")
	g.perks.erase("exec")
	# 화염방사기와 소이탄
	z = fresh.call()
	hit.call(z, true)
	check(is_equal_approx(z.burn_dps, 30.0) and is_equal_approx(z.burn, 3.0), "화염방사기 불")
	for lv in [1, 2, 3]:
		g.perks.fire = float(lv)
		for dmg in [1.0, 10.0, 200.0]:
			z = fresh.call()
			shot.dmg = dmg
			hit.call(z, true)
			hit.call(z, true)
			check(is_equal_approx(z.burn_dps, dmg * 3.0) and is_equal_approx(z.burn, 3.0), "소이탄은 화염방사기에 안 붙는다")
	shot.dmg = 10.0
	g.perks.erase("fire")
	# 이중 사격
	g.perks.double = 5.0
	g.bullets.clear()
	g.player.ammo.pistol = 5
	g.player.fire_cd = 0.0
	g.player.reload_t = 0.0
	g.input.fire = true
	g.player._gun(0.0, g, Data.WEAPONS.pistol)
	g.input.fire = false
	check(g.bullets.size() == 2 and g.player.ammo.pistol == 4, "이중 사격은 탄 하나로 두 발")
	g.perks.erase("double")
	# 전투 자극제, 광기
	var rate := g.rate_mult()
	var speed := g.move_speed()
	g._gain("active", "stim", 0)
	g._use("stim")
	check(is_equal_approx(g.rate_mult(), rate * 1.2) and is_equal_approx(g.move_speed(), speed * 1.2) and is_equal_approx(g.stim_t, 5.0) and g.active_on("stim"), "일반 자극제 5초, +20%")
	g.ranks.stim = 5
	g._use("stim")
	check(is_equal_approx(g.rate_mult(), rate * 1.7) and is_equal_approx(g.stim_t, 8.0), "신화 자극제가 더 세다")
	g.stim_t = 0.0
	g._gain("curse", "frenzy")
	check(is_equal_approx(g.rate_mult(), rate * 1.4), "광기는 공격 속도 +40%")
	for id in Data.ACTIVES:
		var a: Dictionary = Data.ACTIVES[id]
		for i in range(1, 6):
			check(a.power[i] > a.power[i - 1] and a.count[i] >= a.count[i - 1] and a.cd[i] < a.cd[i - 1], id + " 등급이 높으면 더 세다")
	check(Data.active_desc("grenade", 0) == "조준한 넓은 범위에 수류탄 3개, 피해 100%" and Data.active_desc("grenade", 2, 1).contains("3 → 4개, 피해 130 → 150%"), "카드에 지금과 다음 수치가 나온다")
	check(Data.active_desc("decoy", 0).contains("5.2m 안") and Data.active_desc("flash", 1, 0).contains("2.5 → 2.8m"), "거리는 미터로 적는다")
	check(Data.PERKS.near.desc.begins_with("가까운 적에게 총기 피해") and Data.perk_desc("shove", 0, 0) == "총기 넉백 +100%", "스킬 설명은 짧게")
	check(Data.perk_desc("exec", 2, 0).contains("체력이 3%") and Data.perk_desc("exec", 2, 1).contains("3 → 5%"), "스킬 카드의 단계별 수치")
	# 시프트 성능표는 마우스를 올린 무기 한 줄만
	var shelf := Shop.new()
	shelf.g = new_game()
	check(shelf.looked(Vector2(100, 130), true) == -1, "안 산 총은 시프트를 눌러도 성능이 안 뜬다")
	shelf.g._gain("weapon", "smg")
	check(shelf.looked(Vector2(100, 130), true) == 1, "산 총은 뜬다")
	check(shelf.looked(Vector2(100, 60), true) == 0 and shelf.looked(Vector2(100, 60), false) == -1, "시프트를 누르고 올린 줄만")
	check(shelf.looked(Vector2(400, 60), true) == -1 and shelf.looked(Vector2(100, 117), true) == -1, "줄 밖과 줄 사이에서는 안 뜬다")
	shelf.tab = 2
	check(shelf.looked(Vector2(100, 60), true) == -1, "장비에는 성능표가 없다")
	shelf.tab = 1
	check(shelf.looked(Vector2(100, 60), true) == -1, "안 산 근접 무기도 안 뜬다")
	shelf.g._gain("melee", Data.MELEE_ORDER[0])
	check(shelf.looked(Vector2(100, 60), true) == 0, "산 근접 무기는 뜬다")
	shelf.g.free()
	shelf.room.free()
	shelf.root.free()
	shelf.free()
	# 안 되는 버튼: 누르면 한 번 울리고, 눌러도 아무 일이 없다
	var beeps := Pointer.count
	var pressed := [0]
	for on in [false, true]:
		var knob := Ui.button(self, Rect2(0, 0, 40, 20), "", func(): pressed[0] += 1, Ui.TEXT, on)
		var tap := InputEventMouseButton.new()
		tap.button_index = MOUSE_BUTTON_LEFT
		tap.pressed = true
		knob.gui_input.emit(tap)
		knob.free()
	check(Pointer.count == beeps + 1 and pressed[0] == 0, "막힌 버튼만 삑 소리가 난다")
	check(Pointer.sway(0.0) == 0.0 and absf(Pointer.sway(0.3)) > 1.0 and range(33).all(func(i): return absf(Pointer.sway(i / 100.0)) <= Pointer.REACH), "포인터는 좌우로 짧게 떨고 멈춘다")
	# 엎드린 일반 좀비: 팔 있는 그림이 통째로 담겨 몸이 두 번 그려지지 않는다
	for id in ["walker_low", "walker_low_a1", "walker_low_a0"]:
		check(Art.info(id).under == "", id + " 밑에 다른 몸을 깔지 않는다")
	# 달력의 날짜는 칸마다 하나씩
	check(PauseMap.date(8).x < PauseMap.date(9).x and PauseMap.date(8).y > PauseMap.date(7).y - 4.0 and PauseMap.date(30).y > PauseMap.date(22).y, "달력 자리")
	# 패시브 스킬도 단계마다 한 등급씩 오르고, 신화를 넘는 스킬은 없다
	var up := new_game()
	up.night = 29
	for id in Data.PERKS:
		if not up.is_skill(id):
			continue
		for step in int(Data.PERKS[id].max):
			var want: int = int(Data.PERKS[id].tier) + step
			var o := up._offer(id, 0)
			check(want < Data.TIERS.size() and o.kind == "perk" and o.tier == want and o.price == Data.TIER_PRICE[want], "%s %d단계는 %d등급" % [id, step + 1, want])
			up._gain("perk", id, o.tier)
			check(up.rank(id) == want, "%s 목록 색도 %d등급" % [id, want])
	up.free()
	up = new_game()
	up.night = 29
	up._gain("perk", "aimed", 1)
	var tiers := {}
	for i in 4000:
		var o := up._roll_offer([])
		if o.get("id", "") == "aimed":
			tiers[o.tier] = true
		o = up._linked_offer()
		if o.get("id", "") == "aimed":
			tiers[o.tier] = true
	check(tiers.keys() == [2], "정밀 사격을 가지면 희귀로만 뜬다")
	up.free()
	# 액티브는 한 등급씩만
	var q := new_game()
	q.night = 29
	var seen := {}
	for want in 6:
		for i in 30000:
			if i >= 3000 and seen.has(want):  # 높은 등급은 드물어 3000번 안에 안 뜰 때가 있다
				break
			var o := q._roll_offer([])
			if o.kind == "active" and o.id == "grenade":
				seen[o.tier] = true
				check(o.tier == want and o.price == Data.TIER_PRICE[want], "수류탄은 %d등급 차례에 %d등급만" % [want, o.tier]) if o.tier != want else null
		check(seen.has(want), "%d등급이 뜬다" % want)
		q._gain("active", "grenade", want)
	for i in 2000:
		check(false, "신화 다음은 없다") if q._roll_offer([]).get("id", "") == "grenade" else null
	check(q.actives.size() == 1 and q.rank("grenade") == 5, "칸은 하나만 쓴다")
	# 계약이 뜨는 횟수
	var total := 0
	for run in 2000:
		q.curse_day = -99
		var last := -99
		for day in range(1, 30):
			q.night = day
			q.roll_offers()
			if q.offers[-1].get("kind", "") == "curse":
				check(false, "계약 사이가 너무 가깝다") if day - last <= Data.CURSE_REST else null
				last = day
				total += 1
			q.roll_offers(false)
			if q.offers.any(func(o): return o.get("kind", "") == "curse"):
				check(false, "다시 뽑기로는 계약이 안 뜬다")
	print("계약: 30일에 평균 %.2f번" % (total / 2000.0))
	q.free()
	# 없어진 스킬과 계약을 가진 옛 저장
	g._open_shop()
	Save.run.perks = {"wall": 2.0, "exec": 1.0, "holster": 1.0, "dmg": 3.0}
	Save.run.ranks = {"wall": 1, "holster": 4, "quick": 4}
	Save.run.actives = [{"id": "quick", "level": 2, "cd": 0.0}]
	Save.run.curses = ["eye", "bone"]
	Save.run.offers = [{"kind": "perk", "id": "wall", "tier": 1, "price": 90}, {"kind": "perk", "id": "holster", "tier": 4, "price": 340}, {"kind": "active", "id": "quick", "tier": 3, "price": 220}, {"kind": "curse", "id": "eye", "tier": 0, "price": 0}]
	Save.save_game()
	Save.load_game()
	var o := new_game(true)
	check(o.perk("first") == 2.0 and o.has_active("stim") and o.rank("stim") == 4 and o.curses == ["frenzy", "bone"], "없어진 것은 새것으로 바뀐다")
	check(o.offers.all(func(q): return not Data.RENAMED.has(q.get("id", "")) and not (q.get("id", "") == "holster" and int(q.tier) == 4)) and o.shop.visible, "옛 진열도 다시 뽑는다")
	o.leave_shop()
	for i in 60:
		o.tick(1.0 / 30.0)
	g.free()
	o.free()
	Save.run = {}


## 달러는 순서대로, 골드는 아무거나
func _order_rules() -> void:
	var g := new_game()
	g.night = 10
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
	g._gain("curse", "frenzy", 0)
	g._open_shop()
	Save.load_game()
	var b := new_game(true)
	check(b.rank("grenade") == 5, "이어해도 등급이 남는다")
	Save.run.erase("ranks")
	var c := new_game(true)
	check(c.rank("grenade") == 0 and c.rank("rate") == 0 and c.shop.visible, "등급이 없는 옛 저장도 열린다")
	for n in [g, b, c]:
		n.free()
	Save.run = {}


## 창은 겨눈 쪽의 적만, 화면에 보이는 대로 맞는다
func _spear_rules() -> void:
	var g := new_game()
	g._gain("melee", "spear", 1)
	_quiet(g)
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
			check(is_equal_approx(9999.0 - z.hp, Data.MELEE.spear.dmg) and z.leg_dmg == 0.0, "창으로 %s 찌르기 (%d쪽): %.1f" % [part, side, 9999.0 - z.hp])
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
	# MODE=무적 처럼 하나만 고르면 셋을 나눠 함께 돌릴 수 있다
	for mode in ["맨몸", "스탯 최대", "무적"] if OS.get_environment("MODE") == "" else [OS.get_environment("MODE")]:
		var nights := []
		for run in RUNS:
			seed(run * 7 + 1)
			for id in Data.STAT_ORDER:
				Save.stats[id] = 0 if mode == "맨몸" else 10
			Save.gold = 0
			var g := new_game()
			var result := {}
			g.run_ended.connect(func(r): result.merge(r))
			var steps := 0
			var earned := 0
			var got := {}
			while result.is_empty() and steps < 30 * 60 * 100:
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


## 총알 하나를 z에 맞히고 들어간 피해를 돌려준다
func _hit(g: Game, z: Zombie, part := "body", more := {}) -> float:
	var b := {"dmg": 10.0, "v": Vector2(1, 0), "knock": 10.0, "blast": 0.0, "bounced": false, "turret": false, "last": false, "arrow": false, "flame": false, "from": z.center() - Vector2(200, 0)}
	b.merge(more, true)
	var had := z.hp
	g._bullet_hit(b, z, z.center(), part)
	return had - z.hp


## 조합의 재료를 켜질 만큼 올린다
func _forge(g: Game, combo: String) -> void:
	for id in Data.SYNERGIES[combo].need:
		if Data.ACTIVES.has(id):
			if not g.has_active(id):
				g._gain("active", id, 3)
			g.ranks[id] = 3
		else:
			g.perks[id] = maxf(g.perk(id), 1.0)
			g.ranks[id] = 3
			while not g.has_part(id):
				g.perks[id] += 1.0


func _dummy(g: Game, id := "walker", at := 700.0) -> Zombie:
	var z := g.add_zombie(id, at)
	z.d = 36.0
	z.arm = ""
	z.mutant = false
	z.bomb = false
	z.entered = true
	z.hp = 50000.0
	z.max_hp = 100000.0
	z.opened = 0.0
	g.time_played = maxf(g.time_played, 10.0)
	return z


## 방어구 등급, 고릴라, 원숭이, 거인, 군체 좀비
## 거인과 보스는 무엇에 맞아도 넘어지지 않는다. 넘어지는 그림이 없어 사라져 보인다
func _big_stays() -> void:
	var g := new_game()
	g.phase = "fight"
	g.spawn_t = 9999.0
	g.to_spawn = 5
	for type: String in ["brute", "fused", "boss", "final", "walker", "armor", "bomber", "spitter", "runner", "dog", "monkey", "bird"]:
		var gone := ""
		for id: String in Data.MELEE:
			g.zombies.clear()
			g.bullets.clear()
			g.player.x = 600.0
			g.player.d = 36.0
			g.melee_id = id
			g.player.melee_out = true
			var z := _dummy(g, type, 636.0)
			for i in 200:
				g.player.hp = 100.0
				g.input.fire = i % 130 > 6 and i % 130 < 100 or i % 130 < 3
				g.input.aim = z.center()
				g.tick(1.0 / 60.0)
				if i == 150:
					z.topple(1)
				if z.down > 0.0 and not z.crawl and not z.shy() and not Hitbox.SETS.has(z.type + "_low"):
					gone = id
			g.input.fire = false
		check(gone == "", "%s: 맞아도 그림이 사라지지 않는다 %s" % [type, gone])
	g.free()


func _beast_rules() -> void:
	_big_stays()
	var g := new_game()
	g.armor_grades = true
	g.phase = "shop"
	g.night = 16
	g.start_night()
	_quiet(g)
	g.spawn_t = 9999.0
	g.zombies.clear()
	for pair in [["runner", 1.0], ["walker", 0.9], ["armor", 0.7], ["brute", 0.7], ["fused", 0.7], ["monkey", 1.0]]:
		var z := _dummy(g, pair[0])
		var was := z.hp
		g.damage_zombie(z, 100.0, 0.0, z.center())
		_near(was - z.hp, 100.0 * pair[1], "%s 방어구" % pair[0])
		was = z.hp
		g.damage_zombie(z, 100.0, 0.0, z.center(), {"ap": true})
		_near(was - z.hp, 100.0, "%s 철갑탄은 방어구를 무시한다" % pair[0])
	g.zombies.clear()
	var run := func(sec: float) -> void:
		for i in int(sec * 60.0):
			g.player.hp = 100.0
			g.player.iframe = 0.0
			g.tick(1.0 / 60.0)
	# 거인: 내리찍기는 표시된 자리만, 점프하면 안 맞고, 바리케이드는 두 번에 부서진다
	g.player.x = 400.0
	g.player.d = 50.0
	var b := _dummy(g, "brute", 470.0)
	b.d = 50.0
	var slams := 0
	var last := ""
	for i in 60 * 14:
		g.player.hp = 100.0
		g.tick(1.0 / 60.0)
		b.x = maxf(b.x, 470.0)
		slams += int(last == "slam" and b.state != "slam")
		last = b.state
	check(slams >= 2, "거인이 바닥을 내리찍는다 (%d번)" % slams)
	b.set_state("walk", 0.0)
	b.slam_at = Vector2(400.0, 50.0)
	g.player.hp = 100.0
	g.player.iframe = 0.0
	g.player.y = Data.GROUND - 30.0
	g.slam(b)
	check(g.player.hp == 100.0, "뛰면 내리찍기를 피한다")
	g.player.y = Data.GROUND
	g.player.x = 400.0
	g.player.d = 50.0
	g.player.iframe = 0.0
	g.slam(b)
	check(g.player.hp < 100.0, "서 있으면 맞는다")
	g.player.x = 100.0
	b.cooldown = 99.0
	var sturdy := func(who: Zombie) -> bool:
		var from := who.x
		for i in 60:
			g.player.hp = 100.0
			g.hurt_legs(who, who.max_hp, 1.0, true)
			g.tick(1.0 / 60.0)
		return who.state == "walk" and who.down <= 0.0 and not who.crawl and from - who.x > who.speed * 0.9
	check(sturdy.call(b), "거인은 다리를 맞아도 그대로 걸어온다 (%s)" % b.state)
	var bx := b.x
	b.shove(b.max_hp, 400.0)
	b.fling(900.0)
	check(b.down <= 0.0, "거인은 안 넘어진다")
	g.zombies.clear()
	g.player.x = 200.0
	g.kit.barricade = 1
	check(g.place("barricade", Vector2(500.0, 50.0)), "바리케이드를 놓는다")
	b = _dummy(g, "brute", 545.0)
	b.d = g.bars[0].d
	b.lane = 0.0
	g.player.d = 50.0
	var hits := 0
	var hp: float = g.bars[0].hp
	for i in 60 * 12:
		g.tick(1.0 / 60.0)
		if g.bars.is_empty():
			hits += 1
			break
		if g.bars[0].hp < hp:
			hp = g.bars[0].hp
			hits += 1
	check(hits == 2, "거인은 바리케이드를 두 번에 부순다 (%d, %s, %.0f %.0f %s %.1f)" % [hits, g.bars, b.x, b.d, b.state, b.cooldown])
	g.bars.clear()
	g.zombies.clear()
	# 군체: 제 몸에서 사람을 뜯어 던진다. 던진 만큼 몸이 줄고, 떨어진 놈은 1초 누워 있다
	g.player.x = 300.0
	g.player.d = 50.0
	g.to_spawn = 10
	g.spawn_t = 9999.0
	var f := _dummy(g, "fused", 600.0)
	var whole: int = f.members().size()
	var w: Zombie = null
	var landed := -1.0
	for i in 60 * 8:
		g.player.hp = 100.0
		g.tick(1.0 / 60.0)
		for q: Zombie in g.zombies:
			if q.state == "hurled":
				w = q
		if w != null and w.down > 0.0:
			landed = w.x
			break
	check(w != null and g.zombies.size() == 2 and g.to_spawn == 9, "군체 좀비가 제 몸에서 뜯어 던진다")
	check(f.members().size() == whole - 1, "던진 만큼 몸이 준다")
	g.player.x = 300.0
	check(absf(landed - 300.0) < 45.0 and w != null and absf(w.down - 1.0) < 0.05, "주인공 가까이에 떨어져 1초 눕는다 (%.0f)" % landed)
	run.call(2.0)
	check(w != null and w.down <= 0.0 and w.state in ["walk", "windup"] and w.y == Data.GROUND, "다시 걸어온다 (%s)" % (w.state if w != null else ""))  # 가까이 떨어졌으면 벌써 때리려 든다
	var went := []
	for look in 3:  # 다리를 맞아도 제 빠르기로 온다. 지네는 더 빠르다
		g.zombies.clear()
		g.player.x = 60.0
		var c := _dummy(g, "fused", 900.0)
		c.tint = (look + 0.5) / 3.0
		c.speed = 13.0
		for i in 60:
			g.player.hp = 100.0
			g.hurt_legs(c, c.max_hp, 1.0, true)
			g.tick(1.0 / 60.0)
		went.append(900.0 - c.x)
		check(c.state == "walk" and c.down <= 0.0 and not c.crawl, "군체는 다리를 맞아도 그대로 걸어온다")
	check(went[1] > went[0] * 1.6 and absf(went[0] - went[2]) < 1.0, "지네 군체가 더 빠르다 %s" % [went])
	g.player.x = 300.0
	# 가까이 붙으면 터져서 무리가 되고, 그날 나올 수에서 빠진다
	g.zombies.clear()
	g.to_spawn = 10
	g.spawn_t = 9999.0
	f = _dummy(g, "fused", 385.0)
	for i in 60 * 12:
		g.player.hp = 100.0
		g.tick(1.0 / 60.0)
		if f.dead:
			break
	check(f.dead and g.zombies.size() >= 3 and g.to_spawn == 10 - g.zombies.size(), "터져서 무리가 된다 (%d, %d)" % [g.zombies.size(), g.to_spawn])
	g.zombies.clear()
	f = _dummy(g, "fused", 385.0)
	for i in 60 * 7:
		g.tick(1.0 / 60.0)
		if f.state == "tremble":
			break
	g.kill_zombie(f)
	g.tick(1.0 / 60.0)
	check(g.zombies.is_empty(), "떨 때 죽이면 무리가 안 나온다")
	# 원숭이: 달러를 훔쳐 물러났다가 다시 덤비고, 죽이면 그대로 돌려준다. 맵 밖으로 나가지 않는다
	g.player.x = 200.0
	g.pickups.assign([{"p": Vector2(560.0, Data.GROUND - 3.0), "d": 40.0, "v": Vector2.ZERO, "cash": 37, "pull": false, "age": 1.0}])
	var m := _dummy(g, "monkey", 640.0)
	for i in 60 * 5:
		g.player.hp = 100.0
		g.tick(1.0 / 60.0)
		if m.loot > 0:
			break
	check(m.loot == 37 and g.pickups.is_empty(), "원숭이가 달러를 줍는다 (%d)" % m.loot)
	var from := absf(m.x - g.player.x)
	run.call(0.6)
	check(m.flee > 0.0 and absf(m.x - g.player.x) != from, "주워서 물러난다")
	g.kill_zombie(m)
	check(g.pickups.any(func(c): return c.cash == 37), "잡으면 그대로 되찾는다")
	g.pickups.clear()
	g.zombies.clear()
	for at: float in [200.0, 1000.0, Data.WORLD_W - 60.0]:
		g.player.x = at
		m = _dummy(g, "monkey", at - 40.0 if at > 1500.0 else at + 60.0)
		m.loot = 20
		m.flee = Data.FLEE_TIME
		var far := 0.0
		var near := 9999.0
		var seen := {}
		for i in 60 * 12:
			g.player.hp = 100.0
			g.player.x = at
			g.tick(1.0 / 60.0)
			seen[m.state] = true
			far = maxf(far, absf(m.x - at))
			if seen.has("taunt"):
				near = minf(near, absf(m.x - at))
		check(not m.dead and far < 300.0 and far > 120.0, "훔친 원숭이는 화면 안에서 멈춘다 (%.0f)" % far)
		check(seen.has("taunt") and near < 60.0, "약을 올리고 다시 덤빈다 (%.0f)" % near)
		g.kill_zombie(m)
		check(g.pickups.any(func(c): return c.cash == 20), "다시 덤빌 때 잡아도 되찾는다")
		g.pickups.clear()
		g.zombies.clear()
	g.player.x = 200.0
	# 바리케이드와 철조망을 뛰어넘는다
	g.kit.barricade = 3
	g.kit.wire = 3
	for n in 3:
		g.place("barricade", Vector2(500.0, (n * 2 + 1) * Data.CELL.y))
		g.place("wire", Vector2(440.0, (n * 2 + 1) * Data.CELL.y))
	m = _dummy(g, "monkey", 640.0)
	hp = m.hp
	for i in 60 * 4:
		g.player.hp = 100.0
		g.tick(1.0 / 60.0)
		if m.x < 400.0:
			break
	check(m.x < 400.0 and g.bars.size() == 3 and hp - m.hp < 8.0, "원숭이는 바리케이드와 철조망을 뛰어넘는다 (%.0f, %.1f)" % [m.x, hp - m.hp])
	g.bars.clear()
	g.wires.clear()
	g.zombies.clear()
	# 가로등에 매달려 있다가 덮친다
	m = _dummy(g, "monkey", 700.0)
	m.perch(661.0)
	g.player.x = 200.0
	run.call(1.0)
	check(m.state == "perch" and m.x == 661.0 and m.y == Data.PERCH_HAND + 60.0, "가로등에 매달려 기다린다")
	g.player.x = 560.0
	run.call(1.5)
	check(m.state != "perch" and m.y >= Data.GROUND - 60.0, "가까이 가면 뛰어내린다")
	g.free()
	# 고릴라: 네 기술이 차례로 나오고, 체력이 절반 아래면 더 빨라진다
	g = new_game()
	g.phase = "shop"
	g.night = 9
	g.start_night()
	_quiet(g)
	g.spawn_t = 9999.0
	g.zombies.clear()
	g.player.x = 700.0
	var boss := g.add_zombie("boss", 1000.0)
	boss.entered = true
	boss.hp = 99999.0
	boss.max_hp = 99999.0
	var seen := {}
	for i in 60 * 26:
		g.player.hp = 100.0
		g.player.x = 700.0
		g.tick(1.0 / 60.0)
		seen[boss.state] = true
		boss.frame()
		if g.cars.size():
			seen["car"] = true
		if g.waves.size():
			seen["wave"] = true
	for s in ["pre_charge", "charge", "pre_throw", "pre_stomp", "pre_call", "car", "wave"]:
		check(seen.has(s), "고릴라가 %s 를 쓴다" % s)
	check(g.zombies.any(func(z): return z.type == "monkey"), "울부짖으면 원숭이가 온다")
	# 돌진은 바닥에 그린 길의 끝까지만 가고, 늦게 출발해 빨라졌다가 미끄러져 멎는다
	check(Zombie.charged(0.0) == 0.0 and absf(Zombie.charged(Zombie.CHARGE_TIME) - Zombie.CHARGE_FAR) < 0.01, "돌진 거리")
	check(Zombie.charged(0.1) < Zombie.charged(0.6) - Zombie.charged(0.5), "돌진은 점점 빨라진다")
	boss.x = 1200.0
	boss.d = 90.0
	boss.face = -1
	g.player.x = 300.0
	g.player.d = 5.0
	boss.set_state("charge", Zombie.CHARGE_TIME)
	var goal: float = boss.charge_path()[0] + boss.w / 2.0 + 14.0
	for i in 200:
		if boss.state != "charge":
			break
		g.tick(1.0 / 60.0)
	check(absf(boss.x - goal) < 6.0, "그린 길 끝에서 멎는다: %.1f, %.1f" % [boss.x, goal])
	g.free()
	# 모든 그림 칸이 자리표 안에 있다
	for id in ["monkey", "brute", "fused", "boss10"]:
		for r in Art.rows(id):
			check(Hitbox.PARTS[id][r].size() == int(Art.info(id).cols), "%s 자리 수" % id)


func _near(a: float, b: float, what: String) -> void:
	check(absf(a - b) < 0.02 * maxf(1.0, absf(b)), "%s: %.2f, 기대 %.2f" % [what, a, b])


## 상점 60종, 계약 6개, 조합 18개
func _sixty_rules() -> void:
	var stats := Data.PERKS.keys().filter(func(id): return not Data.PERKS[id].has("tier") and not Data.PERKS[id].has("off"))
	var skills := Data.PERKS.keys().filter(func(id): return Data.PERKS[id].has("tier"))
	check(stats.size() == 10 and skills.size() == 38 and Data.ACTIVES.size() == 12 and Data.CURSES.size() == 6 and Data.SYNERGIES.size() == 18, "10 + 38 + 12, 계약 6, 조합 18")
	for id in skills:
		check(not Data.PERKS[id].has("n") or Data.PERKS[id].n.size() == int(Data.PERKS[id].max), id + " 단계 수")
	for s in Data.SYNERGIES:
		check(Data.SYNERGIES[s].need.all(func(p): return Data.PERKS.has(p) or Data.ACTIVES.has(p)), s + " 재료")
	var names := {}
	for it in Data.PERKS.values() + Data.ACTIVES.values() + Data.CURSES.values() + Data.SYNERGIES.values():
		check(not names.has(it.name), "이름이 겹친다: " + it.name)
		names[it.name] = true
	var fresh := func() -> Game:
		var n := new_game()
		n.night = 1
		n.phase = "fight"
		_quiet(n)
		n.player.x = 500.0
		n.player.d = 36.0
		return n
	var dt := 1.0 / 60.0

	# 총 피해에 붙는 것들
	for row in [["critdmg", 3, {"crit": true}, "body", 25.0, 29.5], ["aimed", 0, {}, "head", 16.0, 20.0], ["giant", 0, {}, "body", 10.0, 10.0],
			["near", 0, {"from": Vector2(620, 240)}, "body", 10.0, 13.0], ["far", 0, {"from": Vector2(200, 240)}, "body", 10.0, 13.0], ["far", 0, {}, "body", 10.0, 10.0], ["near", 0, {}, "body", 10.0, 10.0]]:
		var g: Game = fresh.call()
		_near(_hit(g, _dummy(g), row[3], row[2]), row[4], row[0] + " 사기 전")
		g._gain("perk", row[0], row[1])
		_near(_hit(g, _dummy(g), row[3], row[2]), row[5], row[0] + " 산 뒤")
		_near(_hit(g, _dummy(g), row[3], row[2].merged({"turret": true})), row[4] if row[0] != "critdmg" else row[5], row[0] + " 동료 총알에는 안 붙는다")
		g.free()
	var g: Game = fresh.call()
	g._gain("perk", "giant")
	g._gain("perk", "ap")
	_near(_hit(g, _dummy(g, "armor")), 10.0 * 1.25 * 0.3, "철갑탄과 거물 사냥꾼")
	_near(_hit(g, _dummy(g, "boss")), 12.5, "보스에게 거물 사냥꾼")
	g._gain("perk", "pierce")
	_forge(g, "sabot")
	_near(_hit(g, _dummy(g, "armor")), 12.5, "완전 관통")
	g.free()

	g = fresh.call()
	g._gain("perk", "focus")
	var z := _dummy(g)
	var got := []
	for i in 9:
		g.time_played += 0.1
		got.append(_hit(g, z))
	_near(got[0], 10.0, "집중 사격 첫 발")
	_near(got[1], 10.5, "집중 사격 둘째 발")
	_near(got[8], 13.0, "집중 사격 최대")
	_near(_hit(g, _dummy(g)), 10.0, "다른 적을 쏘면 처음부터")
	g.free()

	g = fresh.call()
	g._gain("perk", "poison")
	g._gain("perk", "bleed", 2)
	z = _dummy(g)
	g.player.x = 60.0
	z.cooldown = 99.0
	_near(_hit(g, z), 11.5, "맹독탄")
	var had := z.hp
	for i in 200:
		z.tick(dt, g)
	check(not g.synergy("sepsis"), "재료가 희귀면 조합이 안 켜진다")
	g._gain("perk", "poison")
	check(not g.synergy("sepsis"), "하나만 영웅이어도 안 켜진다")
	g._gain("perk", "bleed")
	check(g.synergy("sepsis"), "패혈증")
	_near(had - z.hp, 2.0 * 1.15, "출혈은 20%가 다 들어간다")
	_hit(g, z)
	had = z.hp
	for i in 96:
		z.tick(dt, g)
	_near(had - z.hp, 3.5 * 1.22, "패혈증은 1.5초 만에 다 들어간다")
	g.free()

	g = fresh.call()
	g._gain("perk", "cold")
	z = _dummy(g, "walker", 900.0)
	_hit(g, z)
	z.lane = 0.0
	var from := z.x
	z.knock = 0.0
	z.chill_t = 99.0
	z.gait = 0
	for i in 600:  # 걸음마다 빨라졌다 느려졌다 하니 오래 걸려 본다
		z.tick(1.0 / 120.0, g)
	_near((from - z.x) / (z.speed * 5.0), 0.75, "냉각탄은 25% 느리게 한다")
	check(z.down <= 0.0, "느려지기만 한다")
	z.x = 900.0
	g._gain("perk", "shove")
	_forge(g, "ice")
	_hit(g, z)
	check(z.down > 0.0 and not z.crawl, "빙판: 넘어진다")
	z.down = 0.0
	_hit(g, z)
	check(z.down <= 0.0, "빙판은 5초에 한 번")
	_forge(g, "conduct")
	var other := _dummy(g, "walker", 930.0)
	had = other.hp
	_hit(g, z)
	check(other.hp < had and g.beams.size() > 0, "전도체는 무조건 옮겨붙는다")
	g.free()
	g = fresh.call()
	z = _dummy(g)
	_hit(g, z)
	var plain := z.knock
	g._gain("perk", "shove")
	z.knock = 0.0
	_hit(g, z)
	_near(z.knock, plain * 2.0, "충격탄")
	g._gain("perk", "shock")
	other = _dummy(g, "walker", 730.0)
	var arcs := 0
	for i in 3000:
		had = other.hp
		_hit(g, z)
		arcs += int(other.hp < had)
	check(absf(arcs / 3000.0 - 0.15) < 0.03, "전격탄 15%% (%d)" % arcs)
	g.free()

	# 쏘는 쪽에 붙는 것들
	g = fresh.call()
	var p := g.player
	g._gain("weapon", "rifle")
	g._gain("melee", "bat")
	g._gain("perk", "opening")
	p.ammo.rifle = 30
	p.opening = Data.OPENING_SHOTS
	g.input.aim = Vector2(900, 200)
	g.input.fire = true
	var dmgs := []
	for i in 7:
		p.fire_cd = 0.0
		g.bullets.clear()
		p._gun(0.0, g, Data.WEAPONS.rifle)
		dmgs.append(g.bullets[0].dmg)
	check(is_equal_approx(dmgs[4], 18.0 * 1.4) and is_equal_approx(dmgs[5], 18.0), "첫 탄환은 다섯 발까지 %s" % [dmgs])
	g.input.fire = false
	g._gain("gear", "roll")
	g._gain("perk", "rollshot")
	g._gain("perk", "near")
	_forge(g, "ambush")
	g.input.dash = true
	p.tick(dt, g)
	g.input.dash = false
	for i in 20:
		p.tick(dt, g)
	check(p.rolled_t > 0.0 and p.ambush, "구르고 나면 회피 사격")
	g.input.fire = true
	for want in [true, false]:
		p.fire_cd = 0.0
		p.reload_t = 0.0
		p.ammo.rifle = 9
		g.bullets.clear()
		p._gun(0.0, g, Data.WEAPONS.rifle)
		check(is_equal_approx(g.bullets[0].dmg, 18.0 * 1.8) and g.bullets[0].has("crit") == want, "기습 사격은 첫 발만 치명타")
	g.input.fire = false
	g._gain("perk", "swap")
	g.swap_t = 0.0
	_near(g.rate_mult(), 1.0, "바꾸기 전")
	p.equip("pistol", g)
	_near(g.rate_mult(), 1.3, "빠른 교체")
	g.swap_t = 0.0
	g._gain("perk", "hunt")
	for i in 9:
		g.kill_zombie(_dummy(g))
	_near(g.rate_mult(), 1.15, "사냥의 열기 한도")
	g._actives(3.1)
	_near(g.rate_mult(), 1.0, "3초 뒤 식는다")
	# 근접
	g._gain("perk", "might", 0)
	g._gain("perk", "wide")
	z = _dummy(g, "walker", p.x + 70.0)
	z.d = p.d
	had = z.hp
	p.face = 1
	p.rolled_t = 0.0
	g.melee_hit()
	_near(had - z.hp, 28.0 * 1.12, "완력, 넓게 베기로 멀리 닿는다")
	z.dead = true
	g._gain("perk", "blade")
	g._gain("perk", "rampage")
	p.hp = 50.0
	z = _dummy(g, "walker", p.x + 30.0)
	z.d = p.d
	z.hp = 1.0
	g.hunt_n = 0
	g.melee_hit()
	check(z.dead and is_equal_approx(p.hp, 53.0) and g.next_cut, "피의 칼날")
	_near(g.melee_rate(), 1.03 * 1.3, "무쌍")
	_forge(g, "slaughter")
	z = _dummy(g, "walker", p.x + 30.0)
	z.d = p.d
	had = z.hp
	g.melee_hit()
	_near(had - z.hp, 28.0 * 1.12 * 1.5, "연속 베기")
	check(not g.next_cut, "연속 베기는 한 번만")
	for i in 40:
		g.kill_heal(5.0)
	check(p.hp <= 53.0 + 15.1, "처치 회복은 한꺼번에 15까지")
	g.free()

	# 지키는 것들
	g = fresh.call()
	p = g.player
	g._gain("perk", "guard")
	g.start_night()
	g.zombies.clear()
	check(g.guard == 2, "보호막 2번")
	for i in 3:
		p.iframe = 0.0
		g.hurt_player(10.0, 600.0)
	check(is_equal_approx(p.hp, 90.0), "세 번째부터 다친다")
	g._gain("perk", "armor", 1)
	p.iframe = 0.0
	g.hurt_player(10.0, 600.0)
	check(is_equal_approx(p.hp, 90.0 - 10.0 * (1.0 - 0.045)), "보호구")
	g._gain("gear", "vest")
	g._gain("active", "stance", 0)
	g.perks.armor = 10.0
	g.ranks.stance = 5
	g._use("stance")
	check(is_equal_approx(g.taken_mult(), 0.1), "겹쳐도 10%는 받는다")
	g.stance_t = 0.0
	g.perks.erase("armor")
	g.gear.erase("vest")
	g._gain("perk", "thorns")
	z = _dummy(g, "walker", p.x + 20.0)
	had = z.hp
	p.iframe = 0.0
	g.hurt_player(10.0, z.x, z)
	_near(had - z.hp, 30.0, "가시 갑옷")
	_forge(g, "retort")
	p.iframe = 0.0
	g.hurt_player(10.0, z.x, z)
	check(z.down > 0.0, "반격 충격")
	z.dead = true
	g._gain("perk", "regen")
	p.hp = 40.0
	g.safe_t = 0.0
	g._actives(4.0)
	check(p.hp == 40.0, "아직 회복 안 한다")
	for i in 4000:
		g._actives(dt)
	check(is_equal_approx(p.hp, 60.0), "재생은 60%까지")
	g._gain("perk", "breath")
	p.hp = 50.0
	g.phase = "fight"
	g.zombies.clear()
	g.to_spawn = 0
	g.plan.assign([5])
	g.phase = "fight"
	g.rest_t = 0.0
	g.tick(1.0 / 60.0)
	check(g.resting() and absf(p.hp - 55.0) < 0.1, "숨 고르기는 웨이브마다 5%% (%.2f / %.1f / %s)" % [p.hp, g.max_hp(), g.rest_t])
	# 허기: 3초 동안 못 잡으면 1초에 1씩, 쉬는 동안엔 멈춘다
	g.curses.append("flesh")
	p.hp = 50.0
	for i in 60 * 5:
		g._hunger(1.0 / 60.0)
	check(p.hp == 50.0, "쉬는 동안엔 배고프지 않다")
	g.rest_t = 0.0
	_dummy(g, "walker", p.x + 200.0)
	for i in 60 * 5:
		g._hunger(1.0 / 60.0)
	check(absf(p.hp - 48.0) < 0.1, "3초 뒤부터 1초에 1 (%.2f)" % p.hp)
	for i in 60 * 90:
		g._hunger(1.0 / 60.0)
	check(p.hp == 1.0, "배고픔만으로는 안 죽는다")
	g.free()

	# 동료 훈련
	g = fresh.call()
	check(not g.useful("drill") and not g.useful("rollshot") and not g.useful("wide") and not g.useful("blade"), "쓸 데 없는 스킬은 안 뜬다")
	g._gain("gear", "turret")
	g._gain("gear", "roll")
	g._gain("melee", "knife")
	check(g.useful("drill") and g.useful("rollshot") and g.useful("wide") and g.useful("blade"), "쓸 데가 생기면 뜬다")
	_dummy(g)
	g._turret(0.01)
	var one: float = g.bullets[-1].dmg
	g._gain("perk", "drill")
	g.turret_cd = 0.0
	g._turret(0.01)
	_near(g.bullets[-1].dmg, one * 1.4, "동료 훈련")
	g.free()

	# 액티브
	for id in Data.ACTIVES:
		g = fresh.call()
		p = g.player
		p.hp = 50.0
		g._gain("active", id, 0)
		z = _dummy(g, "walker", 580.0)
		var far := _dummy(g, "walker", 1500.0)
		z.speed = 0.0 if id != "decoy" else z.speed
		g.input.aim = Vector2(580.0, Data.GROUND + 36.0)
		g.input.q = true
		had = z.hp
		g._actives(dt)
		g.input.q = false
		if Data.ACTIVES[id].has("aimed"):
			check(g.aiming == 0 and g.actives[0].cd == 0.0, id + " 먼저 겨눈다")
			g.input.fire = true
			g._aim_input()
			check(g.aiming == 0 and not g.input.fire, id + " 누르고 있던 단추로는 안 던진다")
			g._aim_input()
			g.input.cancel = true
			g._aim_input()
			check(g.aiming < 0 and g.actives[0].cd == 0.0, id + " 취소")
			g.input.cancel = false
			g.input.q = true
			g._actives(dt)
			g.input.q = false
			g._aim_input()
			g.input.fire = true
			g._aim_input()
			check(g.aiming < 0 and g.actives[0].cd > 0.0 and not g.input.fire and g.wait_release, id + " 눌러서 쓴다")
		for i in 200:
			p.iframe = 1.0
			g.tick(dt)
			if i == 60:
				match id:
					"molotov": check(g.pools.size() == 1 and z.burn > 0.0 and far.burn <= 0.0, "화염병")
					"decoy": check(z.lured and not far.lured and absf(z.x - 580.0) < 40.0, "유인 장치 %f" % z.x)
					"strike": check(g.bombs.size() > 0, "공습은 조금 뒤에 떨어진다")
					"sentry": check(g.sentries.size() == 1 and had > z.hp, "고정 포탑")
					"flash": check(z.stun_t > 0.0 and far.stun_t <= 0.0, "섬광탄")
					"nitro": check(z.ice_t > 0.0 and far.ice_t <= 0.0 and is_equal_approx(_hit(g, z), 12.0), "액체 질소")
					"stance": check(g.stance_t > 0.0 and is_equal_approx(g.taken_mult(), 0.4), "방어 태세")
					"aid": check(is_equal_approx(p.hp, 70.0) and g.aid_left(g.actives[0]) == 0 and not g.can_use(g.actives[0]), "응급 처치는 한 번")
					"pulse": check(had - z.hp > 40.0 and z.x > 580.0, "전기 충격")
		if id == "strike":
			check(g.bombs.is_empty() and z.hp < had, "공습 피해")
		check(g.actives[0].cd > 0.0, id + " 대기 시간")
		g.free()
	g = fresh.call()
	g._gain("active", "sentry")
	g._gain("active", "decoy")
	g._gain("curse", "over")
	_near(g.active_cd("sentry"), 14.0, "과부하")
	_near(g.max_hp(), 70.0, "과부하 체력")
	_forge(g, "battery")
	g._use("sentry")
	check(g.sentries.size() == 2, "이중 포탑")
	z = _dummy(g, "boss")
	z.stun(3)
	z.freeze(3, 0.2)
	check(z.stun_t <= 0.0 and g.lure(z).is_empty(), "보스는 기절도 유인도 안 된다")
	g.free()
	g = fresh.call()
	g._gain("active", "decoy")
	g._gain("active", "grenade")
	z = _dummy(g, "walker", 700.0)
	z.x = 700.0
	had = z.hp
	g.explode(Vector2(z.x, z.d), 60.0, 10.0)
	one = had - z.hp
	_forge(g, "bait")
	z.lured = true
	z.down = 0.0
	had = z.hp
	g.explode(Vector2(z.x, z.d), 60.0, 10.0)
	_near(had - z.hp, one * 2.0, "미끼 폭격")
	g.free()
	g = fresh.call()
	g._gain("active", "molotov")
	g._gain("perk", "fire")
	z = _dummy(g)
	z.ignite(3.0, 1.0)
	_forge(g, "blaze")
	_near(_hit(g, z), 13.0, "불바다")
	# 빔류와 화염방사기에는 속성이 안 붙는다. 썬더 캐논은 빔이 아니다
	for id in ["cold", "poison", "bleed", "shock"]:
		g.perks[id] = 3.0
	for more in [{"beam": true}, {"flame": true}, {"beam": true, "zap": true}, {}]:
		z = _dummy(g)
		var was := g.zombies.size()
		_hit(g, z, "body", more)
		var stuck := z.chill_t > 0.0 and z.poison_t > 0.0 and z.bleed > 0.0
		check(stuck == (more.is_empty() or more.has("zap")) and (z.burn > 0.0) == (stuck or more.has("flame")), "빔류의 속성 %s" % more)
		check(g.zombies.size() == was, "그대로")
	# 검기는 부위를 안 가린다
	z = _dummy(g)
	var bare := _hit(g, z, "body", {"slash": 2.2, "turret": true})
	_near(_hit(g, z, "head", {"slash": 2.2, "turret": true}), bare, "검기 머리")
	_near(_hit(g, z, "legs", {"slash": 2.2, "turret": true}), bare, "검기 다리")
	check(z.leg_dmg == 0.0, "검기는 다리를 못 꺾는다")
	for id in ["cold", "poison", "bleed", "shock"]:
		g.perks.erase(id)
	g.combos.clear()
	g._gain("perk", "aimed")
	g._gain("perk", "crit", 3)
	_forge(g, "keen")
	var crits := 0
	for i in 3000:
		z.burn = 0.0
		z.hp = 50000.0
		crits += int(_hit(g, z, "head") > 50.0)
	check(absf(crits / 3000.0 - 0.3) < 0.04, "급소 저격 (%d)" % crits)
	g._gain("curse", "jam")
	check(g.mag_size("pistol") == 6 and is_equal_approx(g.reload_mult(), 1.0 / 1.6) and g.mag_size("rpg") == 1, "폭주")
	# 겹쳤을 때의 한도
	for id in ["rate", "hunt", "swap"]:
		g.perks[id] = 10.0 if id == "rate" else 3.0
	g._gain("curse", "frenzy")
	g.hunt_n = 99
	g.swap_t = 1.0
	g.stim_t = 1.0
	g.stim_power = 0.7
	check(g.rate_mult() == Data.RATE_MAX, "공격 속도 한도")
	g.free()

	# 이어지는 카드
	g = fresh.call()
	g.night = 8
	check(g._linked_offer().is_empty(), "가진 게 없으면 이어지는 카드도 없다")
	g._gain("active", "grenade", 0)
	g._gain("perk", "fire", 2)
	for i in 400:
		g.curse_day = 8
		g.roll_offers()
		check(g.offers.size() == 4, "카드는 4장")
		check(g.offers.any(func(o): return o.id in ["grenade", "fire", "demo", "boom", "molotov", "decoy"]), "한 장은 이어지는 카드")
		var ids := g.offers.map(func(o): return o.id)
		check(ids.all(func(id): return ids.count(id) == 1), "같은 카드는 두 장 안 뜬다")
	# 잠근 카드는 다시 뽑아도, 다음 아침에도 제자리에 남는다. 한 장만 잠근다
	for spot in 4:
		g.roll_offers()
		check(g.toggle_lock(spot) and not g.toggle_lock((spot + 1) % 4) and g.locked() == spot, "한 장만 잠근다")
		var held: Dictionary = g.offers[spot].duplicate()
		for i in 60:
			g.curse_day = -99
			g.roll_offers(i % 2 == 0)
			check(g.offers.size() == 4 and g.offers[spot] == held and g.offers.count(held) == 1, "잠근 카드 %d" % spot)
			check(g.offers.filter(func(o): return o.get("id", "") == held.id).size() == 1, "잠근 카드와 같은 카드는 안 나온다")
		var back := new_game()
		back._load_run(JSON.parse_string(JSON.stringify(g._state("shop"))))
		check(back.locked() == spot and back.offers[spot].id == held.id, "이어 해도 잠겨 있다")
		back.free()
		check(g.toggle_lock(spot) and g.locked() == -1, "눌러서 푼다")
	# 액티브는 몇 개든 가진다. 앞의 둘이 Q, E이고 대기 시간은 스킬을 따라간다
	var many := new_game()
	for id in ["grenade", "stim", "flare", "molotov"]:
		many._gain("active", id, 0)
	many.actives[0].cd = 9.0
	check(many.actives.size() == 4 and many.swap_actives(0, 3) and many.actives[0].id == "molotov" and many.actives[3].cd == 9.0, "자리를 바꾼다")
	many.phase = "fight"
	many.rest_t = 9.0
	many.turning = 1
	many._actives(Data.TURN_HOLD * 0.5)
	check(many.actives[1].id == "stim", "짧게 누르면 안 바뀐다")
	many._actives(Data.TURN_HOLD)
	check(many.actives[1].id == "flare" and many.actives[3].id == "stim" and many.actives.size() == 4, "꾹 누르면 갈아 끼운다")
	many.rest_t = 0.0
	many._actives(1.0)
	check(many.turning == -1 and many.actives[1].id == "flare", "싸우는 중에는 못 바꾼다")
	# 사거리: 짧은 총부터 순서대로이고, 넘어가면 안 맞는다
	var far := ["flame", "flame2", "pistol", "pistol2", "smg", "smg2"].map(func(id): return Data.gun_range(Data.WEAPONS[id]))
	check(far[0] < far[1] and far[1] < far[2] and far[2] < far[3] and far[3] < far[5] and far[4] < Data.gun_range(Data.WEAPONS.lmg) and Data.gun_range(Data.WEAPONS.lmg) < Data.gun_range(Data.WEAPONS.rifle) and Data.gun_range(Data.WEAPONS.rifle) < Data.gun_range(Data.WEAPONS.sniper), "사거리 순서")
	for id in ["pistol", "smg", "rifle", "sniper"]:
		for past in [false, true]:
			many.zombies.clear()
			many.bullets.clear()
			var reach := Data.gun_range(Data.WEAPONS[id])
			var mark := _dummy(many, "walker", 200.0 + reach + (60.0 if past else -30.0))
			mark.hp = 9e5
			many.add_bullet(mark.center() - Vector2(mark.x - 200.0, 0), 0.0, Data.WEAPONS[id], 10.0)
			for i in 90:
				many._bullets(1.0 / 60.0)
			check((mark.hp < 9e5) != past, "%s 사거리 %.0f" % [id, reach])
	# 기관단총: 첫 발은 거의 곧고, 이어 쏘면 앞 발의 자리에서 이어서 흔들린다
	many._gain("weapon", "smg")
	many.player.weapon = "smg"
	many.player.bloom = 0.0
	var smg: Dictionary = Data.WEAPONS.smg
	var step := 0.0
	var wide := 0.0
	many.player.bloom = 13.0
	var last := many.player._shake(smg)
	for i in 400:
		var now := many.player._shake(smg)
		step += absf(now - last)
		wide += absf(now + deg_to_rad(13.0 * Data.CLIMB))
		last = now
	check(wide / 400.0 > deg_to_rad(4.0) and wide / 400.0 < deg_to_rad(10.0) and step < wide * 1.1, "총구가 이어서 흔들린다 (%.1f도, %.1f도)" % [rad_to_deg(wide / 400.0), rad_to_deg(step / 400.0)])
	# 맵마다 나오는 모습이 다르고, 빠지는 모습이 없다. 빠르기는 날마다 같다
	for id in Data.HOMES:
		check(Data.HOMES[id].size() == (Data.BIRD_LOOKS if id == "bird" else Bestiary.KINDS[id].size()), id + " 모습 수")
		var met := {}
		for day in range(1, 30):
			if not Data.HOMES[id].any(func(h): return Data.stage(h) == Data.stage(day)):
				continue  # 이 맵에 제 모습이 없는 종류는 아무거나 빌려 온다
			for look in Data.looks(id, day):
				met[look] = met.get(look, []) + [Data.stage(day)]
		for look in Data.HOMES[id].size():
			check(met.has(look) and met[look].min() == met[look].max(), "%s %d번 모습은 한 맵에서만 나온다" % [id, look])
		if id != "bird":
			for i in 40:
				var born := Zombie.make(id, 100.0, 22)
				check(Data.looks(id, 22).has(born.row() / (3 if id == "fused" else 1)), id + " 병원의 모습")
	check(Data.hp_mult(11) > Data.hp_mult(10) * 1.2 and Data.hp_mult(29) < 9.0 and Data.dmg_mult(29) > 3.0, "날마다 세진다")
	# 동료는 날짜가 되어야 달러로 산다. 골드는 상관없다
	many.dollars = 99999
	Save.gold = 9999
	for i in 4:
		var id: String = Data.PET_ORDER[i]
		many.night = Data.PET_DAYS[i] - 1
		check(not many.buy_with_cash("pet", id), id + " 아직 못 산다")
		many.night += 1
		check(many.buy_with_cash("pet", id), id + " 이제 산다")
	many.pets.clear()
	many.night = 1
	check(many.buy_with_gold("pet", "survivor"), "골드는 날짜를 안 가린다")
	many.free()
	# 조합은 먼저 완성한 다섯 개까지만 켜진다
	for id in Data.SYNERGIES:
		for need in Data.SYNERGIES[id].need:
			if Data.PERKS.has(need):
				g.perks[need] = float(Data.PERKS[need].get("max", 1.0))
				g.ranks[need] = 3
			elif g.has_active(need):
				g.ranks[need] = 3
		g.discover()
	var lit := g.combos.duplicate()
	check(lit.size() == 5 and Data.SYNERGIES.keys().filter(func(id): return g.synergy(id)).size() == 5, "조합은 다섯 개까지")
	var again := new_game()
	again._load_run(JSON.parse_string(JSON.stringify(g._state("shop"))))
	check(again.combos == lit, "이어 해도 같은 조합")
	again.free()
	g.free()
	g = fresh.call()
	g._gain("active", "grenade", 0)
	g._gain("perk", "fire", 2)
	g._gain("active", "aid", 0)
	g.night = 25
	var seen := {}
	for i in 600:
		g.roll_offers(false)
		for o in g.offers:
			if o.kind == "active":
				seen[o.id] = true
	check(seen.size() > 4, "둘을 가져도 다른 액티브가 나온다")
	g.free()
	Save.run = {}


## 무기 진화
## 근접 무기 진화의 새 능력
func _melee_evo_rules() -> void:
	var fresh := func(id: String) -> Game:
		Save.run = {}
		var g := new_game()
		g.night = 3
		g.phase = "fight"
		_quiet(g)
		g.player.x = 500.0
		g.player.d = 40.0
		g._gain("melee", id)
		g._evolve("melee", id)
		g.player.draw_melee(g)
		g.input.aim = Vector2(700, 200)
		return g
	var run := func(g: Game, n: int) -> void:
		for i in n:
			g.tick(1.0 / 60.0)
	# 플라즈마 방패: 겨눈 쪽만 막고, 막으면 피해도 연속 처치도 그대로다
	var g: Game = fresh.call("shield")
	g.streak = 20
	run.call(g, 2)
	g.hurt_player(30.0, 560.0)
	check(g.player.hp == g.max_hp() and g.streak == 20, "플라즈마 방패는 앞에서 온 피해를 없앤다")
	g.explode(Vector2(540.0, 40.0), 80.0, 0.0, 25.0)
	check(g.player.hp == g.max_hp(), "폭발도 막는다")
	g.hurt_player(30.0, 440.0)
	check(g.player.hp < g.max_hp(), "등 뒤는 못 막는다")
	for up in [true, false]:
		g.player.hp = g.max_hp()
		g.player.iframe = 0.0
		g.input.aim = Vector2(g.player.x + 4.0, 20.0) if up else Vector2(700, 230)
		g.acids.assign([{"from": Vector2(700, 180), "to": Vector2(g.player.x, g.player.d), "t": 0.0, "dmg": 20.0}])
		run.call(g, int(Data.ACID_TIME * 60.0) + 5)
		check((g.player.hp == g.max_hp()) == up, "산성 침은 하늘로 든 방패에만 막힌다")
	g.input.fire = true
	g.ward_pool = 0.0
	var z := _dummy(g, "walker", 525.0)
	z.speed = 0.0
	z.cooldown = 99.0
	var hp := z.hp
	run.call(g, 90)
	check(z.hp == hp, "모은 것이 없으면 플라즈마 방패로는 공격할 수 없다")
	# 막은 피해가 모이고, 클릭하면 한꺼번에 터져 나간다
	g.input.fire = false
	run.call(g, 5)
	g.ward_pool = 1.0
	check(g.ward_grade() == 2, "막은 피해가 다 모이면 3단계")
	g.input.fire = true
	run.call(g, 40)
	check(z.dead or z.hp < hp and z.x > 535.0, "충격파가 다치게 하고 밀어낸다 (%.0f, %.0f)" % [z.hp, z.x])
	check(g.ward_pool == 0.0, "충격파를 쓰면 모은 것이 사라진다")
	g.free()
	# 앞에 쌓이면 뒤로 돌아온다. 벽에 등을 붙여도 옆구리를 맞는다
	for at in [500.0, Data.WALL_X + 10.0]:
		g = fresh.call("shield")
		g.player.x = at
		g.input.aim = Vector2(at + 300.0, 200)
		for i in 9:
			var one := _dummy(g, "walker", at + 60.0 + i * 16.0)
			one.d = 40.0
		var behind := false
		for i in 900:
			g.tick(1.0 / 60.0)
			behind = behind or g.player.hp < g.max_hp()
		check(behind, "방패 앞이 막히면 돌아와서 때린다 (x %.0f)" % at)
		g.free()
	# 할버드: 찌르기, 휘두르기를 번갈아 한다
	g = fresh.call("spear")
	var order := []
	g.input.fire = true
	for i in 100:
		var before := g.player.swung
		g.tick(1.0 / 60.0)
		if g.player.swung < before:
			order.append(g.player.swept)
	check(order.slice(0, 3) == [false, true, false], "할버드는 찌르기와 휘두르기를 번갈아 한다 %s" % [order])
	g.free()
	# 카람빗: 날아가며 한 번, 돌아오며 한 번
	g = fresh.call("knife")
	z = _dummy(g, "walker", 620.0)
	z.speed = 0.0
	z.cooldown = 99.0
	z.hp = 9000.0
	g.input.aim = z.center()
	g.input.fire = true
	run.call(g, 70)
	g.input.fire = false
	var cuts := 0
	var flew := false
	for i in 132:
		var last := z.hp
		flew = flew or not g.blade.is_empty()
		z.x = 620.0
		g.tick(1.0 / 60.0)
		cuts += int(z.hp < last)
	check(flew, "모았다 놓으면 카람빗이 날아간다")
	check(cuts == 2 and g.blade.is_empty(), "갈 때와 올 때 한 번씩 베고 손으로 돌아온다 (%d번)" % cuts)
	g.free()
	# 철조망 배트: 직접 맞은 적만 날아간다
	g = fresh.call("bat")
	z = _dummy(g, "walker", 530.0)
	var far := _dummy(g, "walker", 640.0)
	for q in [z, far]:
		q.speed = 0.0
		q.cooldown = 99.0
		q.hp = 9000.0
		q.max_hp = 9000.0
	run.call(g, 1)
	g.melee_release("launch", 1.0, 1.0)
	run.call(g, 60)
	check(z.x > 640.0 and far.hp == 9000.0 and far.down <= 0.0, "날아간 적은 뒤의 적을 건드리지 않는다 (%.0f)" % z.x)
	g.free()
	# 지진 망치: 점프 공격
	g = fresh.call("hammer")
	var crowd: Array[Zombie] = []
	for i in 5:
		crowd.append(_dummy(g, "walker", 470.0 + i * 35.0))
		crowd[i].speed = 0.0
		crowd[i].cooldown = 99.0
		crowd[i].hp = 9000.0
		crowd[i].max_hp = 9000.0
	g.input.aim = Vector2(520, 230)
	g.input.jump = true
	run.call(g, 1)
	g.input.jump = false
	run.call(g, 12)
	g.input.fire = true
	run.call(g, 1)
	check(g.player.slam != Vector2.ZERO, "점프 중에 공격하면 내리꽂는다")
	g.input.fire = false
	run.call(g, 64)
	check(g.player.on_ground() and g.player.slam == Vector2.ZERO and crowd.all(func(q): return q.down > 0.0), "범위 안의 적이 모두 넘어진다 %s" % [crowd.map(func(q): return [q.x, q.down, q.hp])])
	g.free()
	# 저격총과 대물 저격총
	for step in 2:
		for armor_first in [true, false]:
			g = fresh.call("bat")
			g.night = 1
			g._gain("weapon", "sniper")
			if step == 1:
				g._evolve("weapon", "sniper")
			g.player.equip(g.current("weapon", "sniper"), g)
			var row: Array[Zombie] = []
			for i in 9:
				row.append(_dummy(g, "armor" if i == (0 if armor_first else 1) else "walker", 600.0 + i * 25.0))
				row[i].hp = 90000.0
			g.add_bullet(Vector2(560, row[0].center().y), 0.0, Data.WEAPONS[g.player.weapon], 10.0)
			for i in 30:
				g._bullets(1.0 / 60.0)
			var struck := row.filter(func(q): return q.hp < 90000.0).size()
			var want: int = [[1, 2], [3, 9]][step][0 if armor_first else 1]
			check(struck == want, "%s: 중갑이 %d번째일 때 %d명 관통 (기대 %d)" % [["저격총", "대물 저격총"][step], 1 if armor_first else 2, struck, want])
			g.free()
	Save.run = {}


## 상점 연출: 산 것 → 조합 → 진화 해금 순서로 뜨고, 넘길 수 있고, 가게를 나가면 남지 않는다
func _show_rules() -> void:
	Save.gold = 100
	var g := new_game()
	g.phase = "shop"
	g.night = 4
	g.dollars = 99999
	g._gain("perk", "fire", 0)
	g._gain("perk", "fire", 0)
	g.offers.assign([g._offer("boom", 0), g._offer("crit", 0), g._offer("rate", 0), {}])
	g.shop.open()
	var kinds := func(): return g.shop.get_children().filter(func(c): return c is ShopShow and not c.is_queued_for_deletion()).map(func(c): return c.get_script().get_global_name())
	var o := g.offers[0].duplicate()
	g.shop._buy(func(): return g.buy_offer(0), g.shop._card_show.bind(o, Rect2(326, 43, 150, 71)))
	check(kinds.call() == [&"ShowCard"] and g.shop.waiting.size() == 1 and g.synergy("inferno"), "카드 연출이 먼저, 조합은 기다린다")
	g.shop._next()
	check(kinds.call() == [&"ShowCard", &"ShowCombo"], "조합 연출")
	g.shop.showing.skip()
	check(g.shop.showing.t >= ShowCombo.BURST, "누르면 마무리로 건너뛴다")
	g.shop.showing.t += 1.0
	g.shop.showing.skip()
	check(g.shop.showing.is_queued_for_deletion(), "한 번 더 누르면 닫힌다")
	# 계약은 전용 연출이 뜨고, 누르면 차례로 넘어간다
	g.offers[3] = {"kind": "curse", "id": "bone", "tier": 0, "price": 0}
	g.shop._buy(func(): return g.buy_offer(3), g.shop._card_show.bind(g.offers[3].duplicate(), Rect2(480, 118, 150, 71)))
	var deal: Array = g.shop.get_children().filter(func(c): return c is ShowPact)
	check(deal.size() == 1 and g.curses == ["bone"], "계약 연출")
	for i in 3:
		deal[0].skip()
		deal[0]._process(0.01)
	check(deal[0].is_queued_for_deletion(), "세 번 누르면 닫힌다")
	g.shop._buy(func(): return false, g.shop._weapon_show.bind("weapon", "smg", false))
	check(not kinds.call().has(&"ShowWeapon") and g.shop.waiting.is_empty(), "못 사면 연출도 없다")
	for id in Data.MELEE_ORDER.slice(0, -1):
		g._gain("melee", id)
	g.shop._buy(func(): return g.buy_with_cash("melee", "saw"), g.shop._weapon_show.bind("melee", "saw", false))
	check(g.shop.showing is ShowWeapon and g.shop.waiting.size() == 1, "마지막 근접 무기를 사면 진화 해금이 뒤따른다")
	g.shop.showing.end()
	g.shop._next()
	check(g.shop.showing is ShowUnlock and g.shop.showing.rows.size() == 4 and g.shop.tab == 1 and g.shop.page == 0, "첫 쪽 네 칸의 사슬이 끊어진다")
	g.shop.showing.end()
	g.shop._buy(func(): return g.buy_with_gold("weapon", "breaker"), g.shop._weapon_show.bind("weapon", "breaker", true), true)
	g.shop.showing.end()
	g.shop._next()
	check(g.shop.showing is ShowUnlock and g.shop.showing.rows.size() == 1 and g.shop.showing.rows[0] == Vector2(10, 49) and g.shop.tab == 0 and g.shop.page == 2, "골드로 산 무기는 그 칸만")
	g.shop.close()
	check(kinds.call().is_empty() and g.shop.waiting.is_empty(), "나가면 연출도 끝난다")
	g.free()
	Save.run = {}
	Save.codex = []


func _evo_rules() -> void:
	Save.gold = 0
	var g := new_game()
	for kind in ["weapon", "melee"]:
		var order: Array = Data.WEAPON_ORDER if kind == "weapon" else Data.MELEE_ORDER
		for id in order:
			var one := g.item(kind, id)
			var two := g.item(kind, id + "2")
			check(one.base == id and two.base == id and two.evolved and one.name != two.name and two.has("gain") and not one.has("gain"), id + " 진화")
			check(two.dmg * (two.rate * (1.0 + float(two.get("ramp", 0.0))) / one.rate if kind == "weapon" else 1.0) > one.dmg or two.has("ward"), id + " 진화하면 더 세다")
			check(Hitbox.ITEMS.has(id + "2") and (kind == "weapon" or Holds.TRAILS.has(id + "2")) and Hitbox.ICONS.has(id + "2"), id + " 그림")
	# 달러: 전부 모은 뒤 앞에서부터
	g.dollars = 99999
	check(not g.evo_open("weapon", "pistol"), "다 모으기 전엔 진화 칸이 없다")
	for id in Data.WEAPON_ORDER:
		g.buy_with_cash("weapon", id)
	check(g.evo_open("weapon", "smg") and g.evo_turn("weapon", "pistol") and not g.evo_turn("weapon", "smg"), "권총부터")
	check(not g.evolve("weapon", "smg"), "순서를 못 건너뛴다")
	g.set_slot(0, "pistol")
	g.set_slot(1, "smg")
	g.player.weapon = "pistol"
	var had := g.dollars
	check(g.evolve("weapon", "pistol") and had - g.dollars == int(Data.WEAPONS.pistol2.evo), "권총 진화")
	check(g.weapons.has("pistol2") and not g.weapons.has("pistol") and g.slots[0] == "pistol2" and g.player.weapon == "pistol2" and g.player.ammo.pistol2 == 24, "자리를 이어받는다")
	check(g.owns("weapon", "pistol") and g.unlocked("weapon", "laser") and not g.buy_with_cash("weapon", "pistol") and not g.evolve("weapon", "pistol"), "한 번만 진화한다")
	check(g.evolve("weapon", "smg"), "둘째는 기관단총")
	g._gain("melee", "knife")
	g._gain("pet", "survivor")
	g.give_ally("weapon", "bow")
	check(g.ally_gun == "bow" and g.evolve("weapon", "bow") and g.ally_gun == "bow2", "동료가 든 무기도 바뀐다")
	g.phase = "shop"
	g.save_run()
	var c := Game.new()
	add_child(c)
	c.set_process(false)
	check(c.weapons.has("bow2") and c.ally_gun == "bow2" and c.slots == g.slots and c.player.ammo.has("pistol2"), "저장해도 진화가 남는다")
	c.free()
	g.free()
	Save.run = {}
	# 골드로 바로 연 레이저
	g = new_game()
	Save.gold = 1000
	g.dollars = 99999
	check(g.buy_with_gold("weapon", "laser") and g.early == ["laser"] and g.evo_open("weapon", "laser") and not g.evo_open("weapon", "pistol"), "골드로 연 것만 진화 칸이 열린다")
	Save.gold = 1000
	had = g.dollars
	check(g.evolve("weapon", "laser") and Save.gold == 1000 and had - g.dollars == int(Data.WEAPONS.laser2.evo), "골드로 산 무기는 순서와 상관없이 달러로 진화한다")
	check(g.buy_with_gold("melee", "bat") and g.evo_turn("melee", "bat") and not g.evo_open("melee", "knife"), "근접 무기도 같다")
	g.free()

	# 싸움: 진화한 무기를 전부 실제로 쏴 본다
	for kind in ["weapon", "melee"]:
		for id in Data.WEAPON_ORDER if kind == "weapon" else Data.MELEE_ORDER:
			var dealt := [0.0, 0.0]
			for n in 6 if id in ["lmg", "sniper", "laser"] else 2:  # 운을 많이 타는 총은 세 번을 더해 견준다
				var step := n % 2
				Save.run = {}
				g = new_game()
				g.night = 1
				g.phase = "fight"
				_quiet(g)
				var p := g.player
				p.x = 500.0
				p.d = 36.0
				if not g.owns(kind, id):
					g._gain(kind, id)
				if step == 1:
					g._evolve(kind, id)
				var list: Array[Zombie] = []
				for i in 4:
					var z := _dummy(g, "walker", 535.0 + i * 24.0 if kind == "melee" else 640.0 + i * 24.0)
					z.speed = 0.0
					z.tint = 0.1
					z.hp = 90000.0
					list.append(z)
				if kind == "melee":
					p.draw_melee(g)
				else:
					p.equip(g.current(kind, id), g)
				seed(hash(id) + n / 2)  # 두 무기를 같은 운으로 견준다
				g.input.fire = true
				for i in 420:
					p.iframe = 1.0
					g.input.aim = list[0].center()
					g.input.fire = not g.item(kind, g.current(kind, id)).has("charge") or i % 84 < 80
					for j in 4:
						list[j].x = 535.0 + j * 24.0 if kind == "melee" else 640.0 + j * 24.0
						list[j].fling_v = 0.0
					for z in list:
						z.knock = 0.0
						z.state = "walk"
						z.cooldown = 9.0
					g.tick(1.0 / 60.0)
				dealt[step] += list.reduce(func(sum, z): return sum + 90000.0 - z.hp, 0.0)
				g.free()
			check(dealt[1] > dealt[0] * 1.5 if id != "shield" else dealt[1] == 0.0, "%s 진화: 7초 피해 %d -> %d" % [id, dealt[0], dealt[1]])
			print("  %s 7초 피해 %d -> %d" % [id, dealt[0], dealt[1]])
	Save.run = {}
	Save.gold = 0


## 일반 좀비의 가드와 떨어지는 팔
func _guard_rules() -> void:
	var g := new_game()
	_quiet(g)
	g.player.x = 300.0
	var z := _dummy(g, "walker", 600.0)
	z.max_hp = 200.0
	z.hp = 200.0
	z.face = -1
	_hit(g, z, "head")
	check(z.guard_t > 0.0 and not z.guarding(), "머리를 맞고 살아 있으면 움찔한 다음 가드를 올린다")
	z.hurt_t = 0.0
	check(z.guarding() and z.skin() in ["walker_h2", "walker_g2"], "팔로 얼굴을 가린다")
	var head := z.part_rect("head").get_center()
	var far := head - Vector2(80, 0)
	check(z.hit(far, head, 1.5)[1] == "arms" and z.hit(Vector2(far.x, z.center().y), z.center(), 1.5)[1] == "body", "머리 앞은 팔이 막고 몸통은 열려 있다")
	check(z.hit(head + Vector2(80, 0), head, 1.5)[1] == "head", "뒤에서는 머리에 맞는다")
	var had := z.hp
	var shoot := func(dmg: float, id: String) -> void:
		g.bullets.clear()
		var at := z.part_rect("head").get_center()
		g.add_bullet(at - Vector2(30, 0), 0.0, Data.WEAPONS[id].merged({"sink": 0.0}, true), dmg, {"turret": true, "bounced": true})
		for i in 4:
			g._bullets(1.0 / 60.0)
	shoot.call(40.0, "rifle")
	check(z.hp == had and z.arm_dmg == 40.0 and z.arms == 2, "팔이 막으면 몸은 안 다친다")
	shoot.call(12.0, "rifle")
	check(z.hp == had and z.arms == 1 and g.fx.pieces.size() == 1, "체력의 25%를 맞으면 팔이 떨어진다")
	shoot.call(20.0, "sniper")
	check(z.hp < had and z.arm_dmg == 20.0, "꿰뚫는 탄은 팔을 지나 머리에 박힌다")
	z.hp = 200.0
	z.hurt_t = 0.0
	shoot.call(60.0, "rifle")
	check(z.arms == 0 and not z.guarding() and z.skin() == "walker_a0" and z.hit(far, head, 1.5)[1] == "head", "두 팔을 잃으면 못 가린다")
	z.set_state("windup", 0.3)
	check(z.att == 2, "팔이 없으면 문다")
	for i in 240:
		g.fx.tick(1.0 / 60.0)
	check(g.fx.pieces.all(func(c): return c.y == Data.GROUND - c.rest and c.v == Vector2.ZERO and absf(sin(c.rot)) < 0.05), "떨어진 팔은 튕기다 바닥에 눕는다")
	var other := _dummy(g, "runner", 700.0)
	_hit(g, other, "head")
	check(other.guard_t == 0.0, "다른 좀비는 가드를 안 한다")
	z = _dummy(g, "walker", 800.0)
	z.raise_guard()
	check(z.skin() == "walker_h2", "팔을 올리는 중간 그림")
	for i in int((Data.GUARD_TIME + 0.5) * 60.0) + 2:
		z.tick(1.0 / 60.0, g)
	check(not z.guarding(), "몇 초가 지나면 내린다")
	z.raise_guard()
	check(z.guarding(), "또 맞으면 또 올린다")
	# 위아래로만 옮겨도 발을 딛고, 옮기는 빠르기는 걸음의 절반을 안 넘는다
	z = _dummy(g, "walker", g.player.x + 20.0)
	z.cooldown = 99.0
	z.d = 90.0
	g.player.d = 10.0
	var at_anim := z.anim
	var quick := 0.0
	for i in 60:
		var was := z.d
		z.tick(1.0 / 60.0, g)
		quick = maxf(quick, absf(z.d - was) * 60.0)
	check(z.d < 80.0 and quick <= z.speed * 0.5 + 0.1 and absf(z.anim - at_anim) > 2.0 and z.still_t == 0.0, "위아래로 걸을 때 발을 딛는다 (%.1f, %.1f)" % [quick, z.anim - at_anim])
	g.free()
	# 침: 가까우면 앞으로, 멀면 하늘로
	g = new_game()
	_quiet(g)
	var p := g.player
	p.x = 300.0
	var s := _dummy(g, "spitter", 450.0)
	for i in 60:
		p.iframe = 9.0
		s.tick(1.0 / 60.0, g)
	check(g.spits.size() == 1 and g.acids.is_empty(), "가까우면 앞으로 뱉는다")
	p.iframe = 0.0
	p.hp = 100.0
	var tall := 0.0
	var start: float = g.spits[0].p.y
	while g.spits.size():
		tall = maxf(tall, start - g.spits[0].p.y)
		g._spits(1.0 / 60.0)
	check(p.hp < 100.0 and tall > 4.0, "포물선으로 날아와 맞는다 (%.0f)" % tall)
	s = _dummy(g, "spitter", 560.0)
	s.d = p.d
	g.zombies.assign([s])
	for i in 60:
		s.tick(1.0 / 60.0, g)
	check(g.spits.is_empty() and g.acids.size() == 1, "멀면 하늘로 쏜다")
	# 활: 즉발, 떨어지는 화살, 미리 보이는 길
	g.zombies.clear()
	g._gain("weapon", "bow")
	g._evolve("weapon", "bow")
	check(not Data.WEAPONS.bow.has("charge") and not Data.WEAPONS.bow2.has("charge"), "활은 모으지 않고 바로 쏜다")
	for id in ["bow", "bow2"]:
		var w: Dictionary = Data.WEAPONS[id]
		var from := Vector2(320.0, Data.GROUND)
		for far_at: float in [80.0, 250.0, 420.0]:
			var to := from + Vector2(far_at, -20.0)
			g.input.aim = to
			var a := Game.lob_angle(from, to, w)
			g.bullets.clear()
			g.add_bullet(from, a, w, 1.0)
			var miss := 999.0
			while g.bullets.size() and g.bullets[0].p.x < to.x + 20.0:
				var was: Vector2 = g.bullets[0].p
				g._bullets(1.0 / 60.0)
				if g.bullets.size():
					miss = minf(miss, Geometry2D.get_closest_point_to_segment(to, was, g.bullets[0].p).distance_to(to))
			check(miss < 9.0, "%s: %d 거리에서 겨눈 자리로 떨어진다 (%.1f)" % [id, far_at, miss])
	# 화살은 빔류다: 속성, 도탄, 관통탄, 마지막 탄환, 조합이 안 붙는다
	for id in ["cold", "poison", "bleed", "shock", "fire", "bounce", "pierce", "last", "opening", "aimed", "crit"]:
		g.perks[id] = 3.0
	g.bullets.clear()
	g.add_bullet(Vector2(320, 200), 0.0, Data.WEAPONS.bow, 10.0)
	check(g.bullets[0].pierce == int(Data.WEAPONS.bow.pierce), "화살의 관통은 그대로다")
	var hurt := _dummy(g)
	for i in 30:
		hurt.hp = hurt.max_hp
		g._bullet_hit(g.bullets[0], hurt, hurt.center(), "body")
	check(hurt.chill_t <= 0.0 and hurt.poison_t <= 0.0 and hurt.bleed <= 0.0 and hurt.burn <= 0.0 and hurt.zap_t <= 0.0 and g.bullets.size() == 1, "화살에는 속성이 안 붙는다")
	g.player.weapon = "bow"
	g.player.opening = 5
	check(is_equal_approx(g.player._shot_mult(g, true), 1.0), "화살에는 첫 탄환이 안 붙는다")
	g.free()


## 웨이브와 쉬는 시간, 직접 놓는 설치물
func _wave_rules() -> void:
	for n in range(1, 31):
		var total := Data.night_count(n)
		var list := Data.waves(n, total)
		check(list.reduce(func(a, b): return a + b) == total and list.size() == Data.wave_count(n), "%d일째: 나눠도 합은 그대로다 %s" % [n, list])
		for i in range(1, list.size()):
			check(list[i] >= list[i - 1], "뒤 웨이브가 더 크다")
	var g := new_game()
	check(g.resting() and g.wave == 0 and g.zombies.is_empty(), "밤은 잠깐의 준비로 시작한다")
	for i in int(Data.FIRST_REST * 60.0) + 3:
		g.tick(1.0 / 60.0)
	check(g.wave == 1 and g.plan.size() == 1 and g.to_spawn + g.zombies.size() == Data.waves(1, Data.night_count(1))[0], "첫 웨이브가 온다")
	g.to_spawn = 0
	g.zombies.clear()
	g.pickups.append({"p": Vector2(1200, 200), "d": 20.0, "v": Vector2.ZERO, "cash": 5, "pull": false, "age": 1.0})
	g.tick(1.0 / 60.0)
	check(g.resting() and g.phase == "fight", "웨이브를 다 잡으면 쉰다")
	for i in int(Data.WAVE_REST - 1.0) * 60:
		g.tick(1.0 / 60.0)
	check(g.resting() and g.pickups.is_empty(), "쉬는 동안에도 안 주운 돈은 사라진다")
	# 쉬는 동안엔 바로, 싸울 땐 1초 멈춰서 놓는다
	g.kit = {"mine": 3, "wire": 3, "barricade": 3}
	var p := g.player
	p.x = 400.0
	g.wait_release = false
	g.pick_place("mine")
	check(g.placing == "mine", "4번으로 지뢰를 고른다")
	g.input.aim = Vector2(900.0, Data.GROUND + 30.0)
	check(g.place_spot() == Game.snap("mine", Vector2(400.0 + Data.PLACE_FAR, 30.0)), "멀리 겨눠도 가까운 자리까지만")
	g.input.fire = false
	g.tick(1.0 / 60.0)
	g.input.fire = true
	g.tick(1.0 / 60.0)
	g.input.fire = true
	g.tick(1.0 / 60.0)
	check(g.mines.size() == 1 and g.kit.mine == 2 and g.bullets.is_empty(), "쉬는 시간엔 바로 놓인다")
	check(not g.can_place("mine", g.place_spot()), "같은 자리엔 못 놓는다")
	while g.resting():
		g.input.fire = false
		g.tick(1.0 / 60.0)
	check(g.wave == 2 and g.plan.is_empty(), "쉬는 시간이 끝나면 다음 웨이브")
	g.spawn_t = 999.0
	g.zombies.clear()
	g.pick_place("mine")
	g.pick_place("wire")
	g.input.aim = Vector2(p.x + 60.0, 250.0)
	g.tick(1.0 / 60.0)
	g.input.fire = true
	var at := p.x
	var took := 0
	while g.wires.is_empty() and took < 200:
		g.input.move = 1.0
		g.tick(1.0 / 60.0)
		took += 1
	check(took > 55 and took < 66 and absf(p.x - at) < 6.0, "싸울 땐 1초 멈춰서 놓는다 (%d, %.1f)" % [took, p.x - at])
	g.input.move = 0.0
	g.input.fire = false
	check(not g.can_place("barricade", Vector2(g.wires[0].x + 10.0, g.wires[0].d)) and g.can_place("barricade", Vector2(g.wires[0].x - 160.0, 40.0)), "철조망과 겹치지 않는다 (%s, %.0f %.0f)" % [g.wires, p.x, p.d])
	g.input.cancel = true
	g.tick(1.0 / 60.0)
	check(g.placing == "", "오른쪽 단추로 그만둔다")
	g.to_spawn = 0
	g.zombies.clear()
	g.tick(1.0 / 60.0)
	check(g.phase == "clear", "마지막 웨이브를 막으면 밤이 끝난다")
	g.free()
	# 보스는 마지막 웨이브에 온다
	g = new_game()
	g.night = 9
	g.phase = "shop"
	g.start_night()
	check(g.boss == null and g.plan.size() == 2, "보스 날은 보통 웨이브로 시작한다")
	g._next_wave()
	check(g.boss == null, "첫 웨이브엔 보스가 없다")
	g._next_wave()
	check(g.boss != null and g.wave == 2, "마지막 웨이브에 보스가 온다")
	g.free()


## 좀비 목소리, 주인공의 신음, 음악
func _sound_rules() -> void:
	var g := new_game()
	g.phase = "shop"
	g.night = 11
	g.start_night()
	_quiet(g)
	g.zombies.clear()
	# 80마리가 모든 종류로 몰려도 한꺼번에 나는 소리는 정해진 수를 안 넘는다
	for i in 80:
		var z := _dummy(g, ["walker", "runner", "dog", "bird", "spitter", "armor", "bomber", "monkey", "fused", "brute"][i % 10], g.cam_x + randf_range(-300.0, 300.0))
		z.tint = (i / 10 + 0.5) / 8.0  # 모습마다 목소리가 달라서 골고루 세운다
		z.bomb = i == 3
		z.mutant = i == 3
	var most := 0
	var starts := 0
	var over := false
	var heard := {}
	Sfx.due.clear()
	for i in 5400:  # 드문 새까지 차례가 돌아오게 넉넉히 듣는다
		var before := Sfx.spoke
		Sfx.crowd(1.0 / 60.0, g)
		starts += int(Sfx.spoke != before and i < 1800)
		most = maxi(most, Sfx.voices.reduce(func(n, s): return n + int(not s.alert and s.until > Sfx.clock), 0))
		for kind: String in Sfx.VOICES:
			var n: int = Sfx.talking(kind)
			over = over or n > int(Sfx.VOICES[kind].max)
			if n > 0:
				heard[kind] = true
	check(most <= Sfx.HORDE_MAX and most >= 3 and not over, "80마리여도 한꺼번에 나는 신음은 %d개까지 (%d)" % [Sfx.HORDE_MAX, most])
	check(starts < 30 * 7, "신음이 쉴 새 없이 쏟아지지 않는다 (30초에 %d번)" % starts)
	check(["moan_m", "moan_f", "runner", "growl", "bark", "bomber", "spitter", "armor", "firemask", "brute", "fused", "monkey", "pigeon", "crow", "eagle", "beep"].all(func(k): return heard.has(k)), "나온 종류는 모두 제 소리를 낸다 %s" % [heard.keys()])
	# 자리가 꽉 차도 위험을 알리는 소리는 난다. 나는 동안 신음이 작아진다
	for s in Sfx.voices:
		s.kind = "x"
		s.until = Sfx.clock + 5.0
	check(not Sfx.say("moan_m", g.cam_x) and Sfx.say("swell", g.cam_x), "폭발 좀비가 부푸는 소리는 신음에 안 밀린다")
	Sfx.crowd(0.2, g)
	check(AudioServer.get_bus_volume_db(AudioServer.get_bus_index(Sfx.HORDE)) < -4.5, "위험을 알리는 동안 신음이 작아진다")
	Sfx.clock += 10.0
	check(not Sfx.say("moan_m", g.cam_x + 900.0), "먼 신음은 안 들린다")
	check(Sfx.beep_gap(60.0) < 0.15 and Sfx.beep_gap(600.0) > 0.8 and Sfx.beep_gap(200.0) < Sfx.beep_gap(400.0), "폭탄 새는 가까울수록 빨리 삑삑거린다")
	Sfx.say("ape", g.cam_x - 300.0)
	var left: AudioStreamPlayer2D = Sfx.voices.filter(func(s): return s.kind == "ape")[0].p
	check(left.global_position.x < g.cam_x - 200.0 and left.panning_strength > 0.0, "왼쪽 소리는 왼쪽에서 난다")
	g.zombies.clear()

	# 맞는 소리: 한 번에 하나, 0.4초 간격, 큰 신음은 작은 신음을 끊는다
	Sfx.clock += 10.0
	check(Sfx.groan(0.05) and not Sfx.groan(0.05), "맞는 신음은 겹치지 않는다")
	Sfx.clock += 0.1
	check(Sfx.groan(0.3) and Sfx.mouth_big, "큰 피해는 작은 신음을 끊고 나온다")
	Sfx.clock += 0.1
	check(not Sfx.groan(0.3) and not Sfx.groan(0.05), "큰 신음은 끊기지 않는다")
	Sfx.clock += 10.0
	var times := []
	for i in 600:
		if Sfx.groan(0.05):
			times.append(Sfx.clock)
		Sfx.clock += 0.01
	check(range(1, times.size()).all(func(i): return times[i] - times[i - 1] >= 0.399) and times.size() > 8, "신음 사이는 0.4초 넘게 뜬다")
	Sfx.clock += 10.0
	times.clear()
	for i in 600:
		if Sfx.groan(0.0, true):
			times.append(Sfx.clock)
		Sfx.clock += 0.01
	check(times.size() == 4, "계속 깎이는 피해는 1.5초에 한 번 (%d)" % times.size())
	Sfx.clock += 10.0
	var was_at := Sfx.mouth_at
	g.phase = "fight"
	g.player.iframe = 0.0
	g.guard = 1
	Sfx.last.erase("shield")
	g.hurt_player(10.0, g.player.x + 50.0)
	check(Sfx.mouth_at == was_at and Sfx.last.has("shield"), "보호막이 막으면 신음 대신 보호막 소리")
	g.player.iframe = 0.0
	g.hurt_player(10.0, g.player.x + 50.0)
	check(Sfx.mouth_at > was_at, "맞으면 신음한다")
	# 심장은 체력 10% 아래에서 싸우는 동안에만
	var beats := func() -> bool:
		Sfx.last.erase("heart")
		Sfx.heart_t = 0.0
		Sfx.crowd(0.01, g)
		return Sfx.last.has("heart")
	g.player.hp = g.max_hp() * 0.2
	check(not beats.call(), "체력이 넉넉하면 심장 소리가 없다")
	g.player.hp = g.max_hp() * 0.1
	check(beats.call(), "체력 10%부터 심장이 뛴다")
	g.rest_t = 5.0
	check(not beats.call(), "쉬는 동안엔 심장 소리가 없다")
	g.rest_t = 0.0

	# 음악: 파일이 없으면 조용하고, 있으면 늘 흐르다가 마지막 웨이브와 보스전에 커진다
	var m := Sfx.music
	m._join()
	var before := [m.folder, m.stream, Save.music]
	var dir := OS.get_user_data_dir().path_join("test_music_%d" % OS.get_process_id())
	m.stream = null
	m.folder = dir
	m.follow(g)
	m.fetch()
	m.tick(0.1)
	check(Music.find(dir) == "" and Music.read("") == null and m.task < 0 and Music.loud(g) and not m.on, "음악 폴더가 없으면 아무 일도 없다")
	DirAccess.make_dir_recursive_absolute(dir)
	check(Music.find(dir) == "", "빈 폴더도 괜찮다")
	for id in ["b.mp3", "a.OGG", "0.txt"]:
		FileAccess.open(dir.path_join(id), FileAccess.WRITE).store_string("x")
	check(Music.find(dir) == dir.path_join("a.OGG"), "첫 mp3나 ogg를 고른다")
	for id in ["b.mp3", "a.OGG", "0.txt"]:
		DirAccess.remove_absolute(dir.path_join(id))
	# 시험용 곡: 소리 없는 mp3 조각을 이어 붙인다 (128kbps, 44.1kHz)
	var piece := PackedByteArray([0xFF, 0xFB, 0x90, 0xC4])
	piece.resize(417)
	var song := PackedByteArray()
	for i in 80:
		song.append_array(piece)
	FileAccess.open(dir.path_join("night.mp3"), FileAccess.WRITE).store_buffer(song)
	m.fetch()
	m._join()
	check(m.stream is AudioStreamMP3 and m.stream.loop and m.stream.get_length() > 1.5, "폴더의 곡을 읽어 이어서 튼다")
	m.follow(null)
	m.tick(0.1)
	check(m.on and m.fade > 0.0, "메인 화면에서도 음악이 흐른다")
	m.follow(g)
	g.plan.assign([5])
	m.tick(9.0)
	check(m.on and is_equal_approx(m.fade, Music.CALM), "보통 때는 낮게 흐른다")
	g.plan.clear()
	m.tick(0.1)
	check(m.fade > Music.CALM and m.fade < Music.CALM + 0.1, "마지막 웨이브에 서서히 커진다")
	m.tick(5.0)
	check(is_equal_approx(m.fade, 1.0), "설정한 크기까지 커진다")
	var bus := AudioServer.get_bus_index(Music.BUS)
	Save.music = 1.0
	m.duck = 0.0
	g.hud.radio_t = 0.0
	m.tick(0.01)
	var full := AudioServer.get_bus_volume_db(bus)
	Save.music = 0.5
	Sfx.apply_volume()
	check(absf(full - AudioServer.get_bus_volume_db(bus) - 6.02) < 0.1, "음악 크기 설정이 먹는다")
	m.dip("explode")
	m.tick(0.2)
	check(m.duck > 3.0, "큰 소리가 나면 음악이 비켜 준다")
	g.phase = "clear"
	m.tick(0.1)
	check(m.on and m.fade < 1.0 and m.fade > 0.9, "밤이 끝나면 천천히 낮아진다")
	m.tick(9.0)
	check(m.on and is_equal_approx(m.fade, Music.CALM), "상점에서도 끊기지 않는다")
	g.phase = "shop"
	g.night = Data.LAST_NIGHT - 1
	g.start_night()
	m.tick(1.0)
	check(g.phase == "final" and m.on and is_equal_approx(m.fade, Music.HUSH), "마지막 밤 불이 꺼지면 숨을 죽인다")
	g._final_begins()
	m.tick(4.0)
	check(is_equal_approx(m.fade, 1.0), "싸움이 시작되면 커진다")
	g.plan.assign([1])
	check(Music.loud(g), "보스가 있으면 음악이 커진다")
	m._stop()
	DirAccess.remove_absolute(dir.path_join("night.mp3"))
	DirAccess.remove_absolute(dir)
	Save.music = 0.3
	Save.save_settings()
	Save.music = 0.9
	Save.load_settings()
	check(is_equal_approx(Save.music, 0.3), "음악 크기가 저장된다")
	DirAccess.remove_absolute(Save.settings_path)
	m.folder = before[0]
	m.stream = before[1]
	Save.music = before[2]
	Sfx.apply_volume()
	Save.run = {}
	g.free()


## v0.5를 해 보고 나온 의견들
func _feel_rules() -> void:
	# 총구에서 곧게 나간 줄이 조준점을 지난다
	for id: String in Data.WEAPONS:
		for to in [Vector2(260, -30), Vector2(140, 60), Vector2(300, 5)]:
			var a := Holds.aim(id, to)
			var from := Vector2.ZERO
			for k in Hitbox.MUZZLES[id].size():
				from += Holds.muzzle(id, a, k) / Hitbox.MUZZLES[id].size()
			_near(1.0 + absf((to - from).dot(Vector2.from_angle(a).orthogonal())), 1.0, id + " 탄이 조준점을 지난다")
	# 설명은 두 줄을 넘지 않고, 이름은 칸에 다 들어간다
	for id: String in Data.WEAPONS:
		check(Ui.FONT.get_string_size(Data.WEAPONS[id].name, 0, -1, Ui.SIZE).x <= 78.0, id + " 이름이 칸에 들어간다")
	for id: String in Data.ACTIVES:
		check(Ui.FONT.get_string_size(Data.ACTIVES[id].name, 0, -1, Ui.SIZE).x <= 60.0, id + " 이름이 칸에 들어간다")
	for list: Dictionary in [Data.PERKS, Data.ACTIVES, Data.WEAPONS, Data.MELEE]:
		for id in list:
			var text := str(list[id].get("desc", ""))
			check(not "처치하면" in text and not "처치할 때" in text, "문구: " + text)
	var g := new_game()
	g.night = 4
	g.phase = "fight"
	_quiet(g)
	g.to_spawn = 1
	g.spawn_t = 9999.0
	g.zombies.clear()
	g.player.x = 200.0
	g.cam_x = 320.0
	# 걸음은 거리와 상관없이 늘 같다
	var gone := []
	for far in [400.0, 1200.0]:
		g.zombies.clear()
		var w := _dummy(g, "walker", g.player.x + far)
		w.d = g.player.d
		w.gait = 0
		w.anim = 0.0
		w.lane = 0.0
		w.speed = 30.0
		var was := w.x
		for i in 120:
			g.player.x = 200.0
			w.tick(1.0 / 60.0, g)
		gone.append(was - w.x)
	_near(gone[1], gone[0], "멀리 있는 좀비도 같은 빠르기로 걷는다")
	g.wave = 1
	check(g._spawn_x() > g.cam_x + 340.0, "첫 무리는 화면 밖에서 나온다")
	g.wave = 2
	check(g._spawn_x() > g.cam_x + 340.0, "다음 무리도 화면 밖에서 나온다")
	# 폭발 좀비는 무릎만 꿇는다
	g.zombies.clear()
	var b := _dummy(g, "bomber", 500.0)
	b.topple(1)
	check(b.down <= 0.0 and b.stun_t > 0.0 and b.knee_t > 0.0 and not b.can_fall(), "폭발 좀비는 무릎만 꿇는다")
	b.cripple()
	check(not b.crawl, "폭발 좀비는 기지 않는다")
	b.knee_t = -Data.KNEE_REST - 0.1
	b.stun_t = 0.0
	b.fuse = 0.5
	b.topple(1)
	check(b.knee_t < 0.0, "터지려는 중에는 무릎을 꿇지 않는다")
	# 기어 오는 침 좀비는 하늘로 쏘지 않는다
	g.zombies.clear()
	var s := _dummy(g, "spitter", 380.0)
	s.cripple()
	s.crawl_t = 99.0
	for i in 600:
		g.player.hp = 100.0
		s.x = maxf(s.x, 320.0)
		s.tick(1.0 / 60.0, g)
	check(g.acids.is_empty(), "기어 오는 침 좀비는 하늘로 쏘지 않는다")
	# 개는 움츠려 물러나고 원숭이는 뒤로 뛴다. 연달아 맞아도 묶이지 않는다
	for id in ["dog", "monkey"]:
		g.zombies.clear()
		var z := _dummy(g, id, 420.0)
		z.d = g.player.d
		z.topple(1)
		check(z.down > 0.0 and not z.crawl, id + " 넘어진 것으로 친다")
		var top := z.y
		var at := z.x
		for i in 70:
			g.player.hp = 100.0
			z.tick(1.0 / 60.0, g)
			top = minf(top, z.y)
			at = maxf(at, z.x)
			check(z.frame() >= 0 and z.frame() < int(Art.info(z.skin()).cols), id + " 그림 칸")
		check(at > 440.0, id + " 물러난다 %.0f" % at)
		check(top < Data.GROUND - 12.0 if id == "monkey" else top == Data.GROUND, id + " 높이")
		for i in 60:
			z.tick(1.0 / 60.0, g)
		check(z.down <= 0.0, id + " 다시 덤빈다")
		z.topple(1)
		check(z.down <= 0.0, id + " 바로 또 묶이지 않는다")
	# 거인은 쓰러지고, 피와 조각은 수가 정해져 있고, 새 밤에는 흔적이 없다
	g.kill_zombie(_dummy(g, "brute"), {})
	check(g.fx.corpses[-1].has("giant"), "거인 시체가 쓰러진다")
	var had := [g.kills, g.zombies.size(), g.fx.corpses.size()]
	g.kill_zombie(_dummy(g, "fused"), {})
	check(g.kills == had[0] + 1 and g.fx.corpses.size() >= had[2] + 4, "군체 좀비는 일반 좀비 시체로 나뉘고 한 마리로 친다")
	check(g.zombies.filter(func(z): return not z.dead).is_empty() or g.zombies.size() <= had[1] + 1, "나뉜 좀비는 살아 있지 않다")
	for i in 60:
		g.kill_zombie(_dummy(g, "walker"), {"dir": Vector2.RIGHT, "boom": i % 2 == 0, "chain": true})
	check(g.fx.bits.drops.size() <= Gore.MAX_DROPS and g.fx.bits.bits.size() <= Gore.MAX_BITS and g.fx.bits.spurts.size() <= Gore.MAX_SPURTS, "피와 조각의 상한")
	for i in 60:
		g.fx.tick(1.0 / 60.0)
	check(g.fx.bits.bits.any(func(q): return q.hits > 1), "조각이 바닥에 눕는다")
	g.phase = "shop"
	g.start_night()
	check(g.fx.corpses.is_empty() and g.fx.bits.bits.is_empty() and g.fx.stains.is_empty(), "새 밤에는 전날 흔적이 없다")
	# 뛸 때와 구를 때의 그림, 두 총의 조준선
	var hero: Dictionary = Hitbox.SETS.hero
	check(int(hero.kneel) + int(hero.kneels) == int(Art.info("hero").cols), "주인공 그림 칸")
	var p := g.player
	p.y = Data.GROUND - 20.0
	p.vy = 0.0
	check(p.frame() >= int(hero.jump) and p.frame() < int(hero.roll), "뛰는 동안 구르는 그림이 안 나온다")
	p.y = Data.GROUND
	p.weapon = "pistol2"
	p.face = 1
	for far in [60.0, 160.0, 300.0]:
		var spot := p.pivot() + Vector2(far, 12)
		p.aim = Holds.aim("pistol2", spot - p.pivot())
		for i in 2:
			var from := p.muzzle_of(i)
			var miss := absf((spot - from).dot(Vector2.from_angle(p.aim_of(i, spot)).orthogonal()))
			check(miss < (1.0 if far > 100.0 else 4.0), "두 총이 조준점에서 만난다 %.1f" % miss)
	for i in 41:
		for one in Holds.twin(0.1, i / 40.0):
			check(one[3].length() < 26.0, "손이 닿는 자리")
	# 탄두는 끼운 뒤에야 보인다
	for id in ["rpg", "rpg2"]:
		check(Holds.shown(id, true, 0.3) == id + "_empty" and Holds.shown(id, true, 0.8) == id, id + " 탄두")
		for i in 21:
			var pose := Holds.gun_pose(id, 0.2, 1.0, i / 20.0)
			check(pose[4] == "" or Hitbox.DROPS.has(pose[4]), id + " 손에 든 탄두")
	check(is_equal_approx(Holds.gun_pose("rpg", 0.2, 1.0, 1.0)[1], 0.2), "장전이 끝나면 다시 겨눈다")
	g.free()


## 꾹 누르기: 짧게 누르면 보통 공격, 길게 누르면 모으기. 쉬는 틈에 놓아도 씹히지 않는다
func _hold_rules() -> void:
	var dt := 1.0 / 60.0
	for id in ["tesla2", "knife2", "bat2", "axe2", "katana2"]:
		var gun: bool = id == "tesla2"
		var fresh := func() -> Game:
			var g := new_game()
			g.night = 3
			g.phase = "fight"
			_quiet(g)
			if gun:
				g.weapons.append(id)
				g.set_slot(0, id)
				g.player.weapon = id
				g.player.ammo[id] = g.mag_size(id)
			else:
				g.melees.append(id)
				g.melee_id = id
				g.player.melee_out = true
			g.input.aim = Vector2(500, 190)
			return g
		var run := func(g: Game, sec: float, fire: bool) -> void:
			for i in int(round(sec / dt)):
				g.input.fire = fire
				g.tick(dt)
		var info: Dictionary = (Data.WEAPONS if gun else Data.MELEE)[id]
		var g: Game = fresh.call()
		run.call(g, 0.1, true)
		check(g.player.charge == 0.0, id + ": 0.1초에는 게이지가 안 뜬다")
		run.call(g, 0.05, true)
		check(g.player.charge > 0.0, id + ": 0.15초면 게이지가 뜬다")
		run.call(g, info.charge.time - 0.15 + 0.03, true)
		check(g.player.grade() == 2, id + ": 누른 순간부터 센 시간에 다 찬다")
		g.queue_free()
		# 0.18초씩 연달아 눌러도 모은 공격이 섞이지 않는다
		g = fresh.call()
		var odd := 0
		for i in 12:
			run.call(g, 0.18, true)
			run.call(g, 0.05, false)
			odd += int(not g.player.strike.is_empty() or not g.blade.is_empty() or g.player.spin_t > 0.0 or g.player.owed > 0.0)
		check(odd == 0, id + ": 연달아 누르면 보통 공격만 나간다")
		g.queue_free()
		# 장전이나 구르기 내내 누르고 있었으면 바로 이어서 모은다
		g = fresh.call()
		g.gear.append("roll")
		run.call(g, 0.3, true)
		g.input.dash = true
		run.call(g, dt, true)
		check(g.player.dash_t > 0.0 and g.player.charge == 0.0, id + ": 구르면 모으기가 풀린다")
		run.call(g, Data.PLAYER.dash_time + 0.05, true)
		check(g.player.charge > 0.0, id + ": 구른 뒤 누르고 있으면 바로 모인다")
		g.queue_free()
	# 쏘고 쉬는 틈에 놓아도 틈이 끝나면 나간다
	var g := new_game()
	g.night = 3
	g.phase = "fight"
	_quiet(g)
	g.weapons.append("tesla2")
	g.set_slot(0, "tesla2")
	g.player.weapon = "tesla2"
	g.player.ammo["tesla2"] = 30
	g.input.aim = Vector2(500, 190)
	g.input.fire = true
	for i in 30:
		g.tick(dt)
	g.player.fire_cd = 0.2
	var before := int(g.player.ammo["tesla2"])
	g.input.fire = false
	g.tick(dt)
	check(int(g.player.ammo["tesla2"]) == before and g.player.owed > 0.0, "쉬는 틈에 놓은 것을 기억한다")
	for i in 15:
		g.tick(dt)
	check(int(g.player.ammo["tesla2"]) < before and g.player.owed == 0.0, "틈이 끝나면 나간다")
	# 짧게 누른 것도 마찬가지다
	before = int(g.player.ammo["tesla2"])
	g.player.fire_cd = 0.2
	g.input.fire = true
	for i in 3:
		g.tick(dt)
	g.input.fire = false
	for i in 15:
		g.tick(dt)
	check(int(g.player.ammo["tesla2"]) == before - 1, "쉬는 틈에 짧게 누른 것도 한 발 나간다")
	g.queue_free()


## 연습장: 고른 것이 그대로 듣고, 나가면 기록이 그대로다
func _lab_rules() -> void:
	Save.gold = 37
	Save.codex = []
	Save.beasts = {}
	Save.run = {"night": 7, "mark": true}
	Save.seen_final = false
	Save.save_game()
	var file := FileAccess.get_file_as_string(Save.path)
	Save.enter_lab()
	var g := new_game(true)
	var l := Lab.new()
	l.g = g
	g.lab = l
	g.add_child(l)
	l.idle()
	var dt := 1.0 / 60.0
	for t in Lab.TABS.size():
		l.tab = t
		l.refresh()
	for i in 200:
		g.tick(dt)
	check(g.phase == "fight" and not l.night_on, "좀비가 없어도 밤이 끝나지 않는다")
	for id: String in Data.WEAPONS:
		l.slot = 0
		l._take(id) if g.slots[0] != id else null
		check(g.slots[0] == id and g.player.weapon == id and int(g.player.ammo[id]) == g.mag_size(id), "연습장 총: " + id)
		g.input.aim = Vector2(500, 190)
		for i in 60:
			g.input.fire = i % 40 < 30
			g.tick(dt)
	for id: String in Data.MELEE:
		l._blade(id)
		check(g.melee_id == id and g.player.melee_out, "연습장 근접 무기: " + id)
		for i in 60:
			g.input.fire = i % 40 < 30
			g.tick(dt)
	g.input.fire = false
	for kind in ["능력치", "패시브", "액티브", "계약"]:
		var from: Dictionary = {"액티브": Data.ACTIVES, "계약": Data.CURSES}.get(kind, Data.PERKS)
		for id: String in from:
			if from == Data.PERKS and (from[id].has("off") or from[id].has("tier") != (kind == "패시브")):
				continue
			for n in range(1, l._most(kind, id) + 1):
				l._set_level(kind, id, n)
				check(l._have(kind, id) == n, "%s %s %d단계" % [kind, id, n])
				check(l._about(kind, id, n) != "", "설명이 있다: " + id)
				g.tick(dt)
			l._set_level(kind, id, 0)
			check(l._have(kind, id) == 0, "%s %s 끄기" % [kind, id])
	for id: String in Lab.FOES:
		for look in Lab.kinds(id):
			l.idle()
			l.foe = id
			l.look = look
			l.count = 5
			l.armed = true
			l._call_foes()
			check(g.zombies.all(func(z): return (z.arm != "") == (id == "armor")), id + " 무기 들기")
			check(g.zombies.size() == 5 and g.zombies.all(func(z): return z.type == id and z.row() == look * Art.rows(id) / Lab.kinds(id)), "%s 모습 %d을 부른다" % [id, look])
			l.still = true
			var at := g.zombies.map(func(z): return z.x)
			for i in 180:
				g.tick(dt)
			if id != "bomber" and id != "bird":
				check(range(5).all(func(i): return g.zombies.any(func(z): return absf(z.x - at[i]) < 8.0)), id + "을 세워 둔다")
			l.still = false
			for i in 60:
				g.tick(dt)
	for id: String in Lab.BOSSES:
		for n in [0] + Lab.BOSSES[id][2].values():
			l.pins[id] = n
			l._call_boss(id)
			check(g.boss != null and g.boss.sheet() == id and g.night == Lab.BOSSES[id][0], "보스를 부른다: " + id)
			var did := {}
			for i in 1500:
				g.tick(dt)
				if g.boss == null:
					break
				did[g.boss.state] = true
				if g.zombies.size() > 12:
					g.zombies = g.zombies.filter(func(z): return z.is_boss())
			var moves: Array = did.keys().filter(func(s): return (s.begins_with("pre_") or s in ["fan", "whip", "vial", "inject"]) and s != "pre_slash")
			if n > 0:
				check(moves.size() == 1, "%s 기술 %d만 되풀이한다: %s" % [id, n, moves])
			check(g.player.hp > 0.0 and g.phase == "fight", "무적이면 안 죽는다")
	for place in Lab.PLACES.values():
		l.go(place)
	l.go(8)
	l._night(false)
	check(g.night == 8 and l.night_on and g.plan.size() > 0, "그날 밤이 진짜로 시작된다")
	l.go(8)
	l._shop()
	check(g.phase == "shop" and g.night == 7 and g.offers.size() > 0, "그날 상점")
	g.leave_shop()
	check(g.night == 8 and g.phase == "fight", "상점을 나가면 그날 밤")
	l._night(true)
	check(g.phase == "final" and g.night == 30, "30일 시작 연출")
	g._final_begins()
	check(g.boss != null and g.boss.type == "final", "연출이 끝나면 의사가 나온다")
	l.idle()
	l.god = false
	g.hurt_player(99999.0, 300.0)
	for i in 400:
		g.tick(dt)
	check(g.phase == "fight" and g.player.hp > 0.0, "죽으면 연습장으로 돌아온다")
	g.quit_save()
	Save.add_gold(500)
	check(FileAccess.get_file_as_string(Save.path) == file, "연습장에서는 저장 파일이 안 바뀐다")
	g.queue_free()
	Save.leave_lab()
	check(Save.gold == 37 and Save.codex.is_empty() and Save.beasts.is_empty() and Save.run.has("mark") and not Save.seen_final, "나가면 기록이 그대로다")
	Save.run = {}
	Save.gold = 0
