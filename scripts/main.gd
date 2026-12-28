extends Node
## 화면 전환: 메뉴 -> 한 판 -> 결과 -> 메뉴. Esc 일시정지, F11 전체화면.

var game: Game
var ui := CanvasLayer.new()
var root := Control.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	ui.layer = 50
	add_child(ui)
	root.size = Vector2(640, 360)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(root)
	show_menu()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and game and game.phase == "fight" and not get_tree().paused:
		pause()


func _unhandled_key_input(e: InputEvent) -> void:
	if not e.pressed or e.echo:
		return
	if e.keycode == KEY_F11:
		var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
	elif e.keycode == KEY_ESCAPE and game and game.phase != "over":
		if get_tree().paused:
			resume()
		else:
			pause()


func _drop_game() -> void:
	get_tree().paused = false
	if game:
		game.queue_free()
		game = null


func new_run() -> void:
	if not Save.run.is_empty():
		# 이어하던 판을 버려도 거기까지 번 골드는 준다
		var r := Save.run
		Save.run = {}
		Save.add_gold(Data.settle_total(Data.settle(int(r.night), int(r.kills), int(r.bosses), false, int(r.level))))
	start_run()


func start_run() -> void:
	Sfx.play("click")
	_drop_game()
	Ui.clear(root)
	game = Game.new()
	game.process_mode = Node.PROCESS_MODE_PAUSABLE
	game.run_ended.connect(show_result)
	add_child(game)


func pause() -> void:
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Ui.clear(root)
	Ui.panel(root, Rect2(0, 0, 640, 360), Color(0.03, 0.02, 0.06, 0.7), Color(0, 0, 0, 0))
	Ui.panel(root, Rect2(220, 80, 200, 190))
	Ui.label(root, Rect2(220, 90, 200, 24), "잠깐 멈춤", Ui.TEXT, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.button(root, Rect2(240, 124, 160, 28), "계속하기", resume)
	var shopping: bool = game.phase == "shop"
	if shopping:
		Ui.button(root, Rect2(240, 160, 160, 28), "저장하고 나가기", show_menu)
	else:
		Ui.button(root, Rect2(240, 160, 160, 28), "포기하고 정산", func():
			resume()
			game.give_up(), Ui.RED)
	Ui.volume_row(root, Vector2(283, 200))
	Ui.label(root, Rect2(220, 236, 200, 20), "이 상점부터 이어서 할 수 있다" if shopping else "저장은 밤이 끝나야 된다", Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_CENTER)


func resume() -> void:
	Ui.clear(root)
	get_tree().paused = false
	if game:
		game.wait_release = true


func show_menu() -> void:
	_drop_game()
	Ui.clear(root)
	Ui.panel(root, Rect2(0, 0, 640, 360), Color("12111e"), Color("12111e"))
	Ui.label(root, Rect2(24, 12, 270, 50), "30days", Ui.TEXT, Ui.BOLD, 48)
	Ui.label(root, Rect2(26, 74, 260, 18), "구조대가 올 때까지 30일", Ui.RED)
	if Save.run.is_empty():
		Ui.button(root, Rect2(26, 106, 126, 36), "시작", start_run, Ui.GOLD)
		if Save.top_level > 0:
			Ui.button(root, Rect2(158, 106, 24, 36), "<", _pick_level.bind(-1), Ui.TEXT, Save.level > 0)
			Ui.label(root, Rect2(184, 106, 62, 36), "난이도 %d" % (Save.level + 1), Ui.RED if Save.level > 0 else Ui.TEXT, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
			Ui.button(root, Rect2(248, 106, 24, 36), ">", _pick_level.bind(1), Ui.TEXT, Save.level < Save.top_level)
		else:
			Ui.label(root, Rect2(160, 106, 150, 36), "30일을 깨면\n다음 난이도가 열린다", Ui.DIM, Ui.SMALL, 10)
	else:
		Ui.button(root, Rect2(26, 106, 126, 36), "이어하기 (%d일째)" % int(Save.run.night), start_run, Ui.GOLD)
		Ui.button(root, Rect2(158, 106, 110, 36), "새로 시작", new_run)
	var rec := "아직 기록이 없다"
	if Save.runs > 0 or Save.best_night > 0:
		rec = "최고 기록 %d일   클리어 %d번" % [Save.best_night, Save.wins]
	Ui.label(root, Rect2(26, 150, 260, 18), rec, Ui.DIM)
	var keys := [["W A S D", "이동 (위, 아래로도)"], ["Shift", "달리기 (사격, 장전 불가)"], ["Space / Ctrl", "점프 / 구르기 (사야 쓴다)"],
		["왼쪽 클릭", "공격"], ["오른쪽 클릭", "빠른 근접"], ["1, 2 / 3", "총 두 자루 / 근접"], ["R / Q, E", "장전 / 액티브 스킬"],
		["T", "조준선 켜고 끄기"], ["Esc / F11", "멈춤 / 전체화면"]]
	for i in keys.size():
		Ui.label(root, Rect2(26, 176 + i * 16, 80, 16), keys[i][0], Ui.TEXT, Ui.FONT)
		Ui.label(root, Rect2(110, 176 + i * 16, 180, 16), keys[i][1], Ui.DIM, Ui.FONT)
	Ui.volume_row(root, Vector2(48, 326))
	Ui.button(root, Rect2(156, 326, 60, 20), "조합 도감", show_codex)
	Ui.button(root, Rect2(222, 326, 50, 20), "끝내기", func(): get_tree().quit())

	Ui.panel(root, Rect2(316, 20, 304, 320))
	Ui.label(root, Rect2(328, 28, 180, 20), "영구 강화", Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(500, 28, 108, 20), "%dG" % Save.gold, Ui.GOLD, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_RIGHT)
	for i in Data.STAT_ORDER.size():
		_stat_row(56 + i * 42, Data.STAT_ORDER[i])
	Ui.label(root, Rect2(328, 312, 280, 20), "골드는 죽어도 남는다", Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_CENTER)


func _pick_level(step: int) -> void:
	Save.level = clampi(Save.level + step, 0, Save.top_level)
	Save.save_game()
	Sfx.play("click")
	show_menu()


## 만들어 본 조합만 보이고 나머지는 물음표다
func show_codex() -> void:
	Sfx.play("click")
	Ui.clear(root)
	Ui.panel(root, Rect2(0, 0, 640, 360), Color("12111e"), Color("12111e"))
	Ui.label(root, Rect2(40, 24, 300, 24), "조합 도감  %d / %d" % [Save.codex.size(), Data.SYNERGIES.size()], Ui.TEXT, Ui.BOLD)
	var y := 58
	for id in Data.SYNERGIES:
		var it: Dictionary = Data.SYNERGIES[id]
		var known: bool = Save.codex.has(id)
		Ui.panel(root, Rect2(40, y, 560, 36), Ui.PANEL, Ui.GOLD if known else Ui.LINE)
		var parts: Array = it.need.map(func(p): return (Data.PERKS[p] if Data.PERKS.has(p) else Data.ACTIVES[p]).name)
		Ui.label(root, Rect2(52, y, 110, 36), it.name if known else "???", Ui.GOLD if known else Ui.DIM, Ui.BOLD)
		Ui.label(root, Rect2(166, y, 190, 36), " + ".join(parts) if known else "??? + ???", Ui.TEXT if known else Ui.DIM)
		Ui.label(root, Rect2(360, y, 230, 36), it.desc if known else "", Ui.DIM, Ui.FONT, 12, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 42
	Ui.button(root, Rect2(240, 320, 160, 26), "돌아가기", show_menu)


func _stat_row(y: int, id: String) -> void:
	var it: Dictionary = Data.STATS[id]
	var lv: int = Save.stats[id]
	Ui.label(root, Rect2(328, y, 90, 16), it.name, Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(418, y, 100, 16), "한 칸에 " + it.text, Ui.DIM, Ui.SMALL, 10)
	for i in int(it.max):
		Ui.panel(root, Rect2(328 + i * 18, y + 19, 16, 8), Ui.GOLD if i < lv else Color("201f30"))
	var maxed: bool = lv >= it.max
	Ui.button(root, Rect2(536, y + 3, 72, 24), "최대" if maxed else "%dG" % Data.stat_cost(lv), func():
		Sfx.play("gold" if Save.upgrade(id) else "deny")
		show_menu(), Ui.GOLD, not maxed and Save.gold >= Data.stat_cost(lv))


func show_result(r: Dictionary) -> void:
	if r.won:
		Sfx.play("win", 1.0, 0.0)
	Ui.clear(root)
	Ui.panel(root, Rect2(0, 0, 640, 360), Color(0.03, 0.02, 0.06, 0.8), Color(0, 0, 0, 0))
	Ui.panel(root, Rect2(180, 40, 280, 280))
	Ui.label(root, Rect2(180, 50, 280, 34), "30일을 버텼다" if r.won else "YOU DIED", Ui.GOLD if r.won else Color("b81a20"), Ui.BOLD, 24, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(root, Rect2(180, 84, 280, 16), "구조대는 없었다. 그래도 살아남았다." if r.won else "%d분 %02d초 동안 싸웠다" % [int(r.time) / 60, int(r.time) % 60],
		Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_CENTER)
	var y := 104
	for row in r.rows:
		Ui.label(root, Rect2(206, y, 90, 18), row[0], Ui.DIM)
		Ui.label(root, Rect2(290, y, 70, 18), row[1], Ui.TEXT, Ui.FONT, 12, HORIZONTAL_ALIGNMENT_RIGHT)
		Ui.label(root, Rect2(364, y, 70, 18), "+%dG" % row[2], Ui.GOLD, Ui.FONT, 12, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 18
	Ui.panel(root, Rect2(206, 197, 228, 1), Ui.LINE)
	Ui.label(root, Rect2(206, 202, 100, 22), "받은 골드", Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(334, 202, 100, 22), "+%dG" % r.gold, Ui.GOLD, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_RIGHT)
	Ui.button(root, Rect2(206, 236, 228, 30), "강화하러 가기", show_menu, Ui.GOLD)
	Ui.button(root, Rect2(206, 274, 228, 30), "바로 다시", new_run)
