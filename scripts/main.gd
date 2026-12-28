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
	get_window().size_changed.connect(_fit_window)
	_fit_window()
	show_menu()


## 보통 창은 빈틈없이 채운다. 아주 길쭉한 창만 옆이나 위아래를 비운다
func _fit_window() -> void:
	var w := get_window()
	var ratio := float(w.size.x) / maxf(1.0, w.size.y)
	w.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND if ratio > 1.55 and ratio < 1.98 else Window.CONTENT_SCALE_ASPECT_KEEP
	Ui.center(ui)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and game:
		game.quit_save()
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and game and game.phase in ["fight", "final"] and not get_tree().paused:
		pause()


func _unhandled_key_input(e: InputEvent) -> void:
	if not e.pressed or e.echo:
		return
	if e.keycode == KEY_F11:
		Save.toggle_full()
		Save.save_settings()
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
		Save.add_gold(Data.settle_total(Data.settle(int(r.night), int(r.kills), int(r.bosses), false)))
	start_run()


## 이어하면 싸우게 될 날
func _saved_day() -> int:
	return int(Save.run.night) + 1


func _ask_new() -> void:
	Sfx.play("click")
	Ui.panel(root, Ui.FULL, Color(0.02, 0.02, 0.025, 0.75), Color(0, 0, 0, 0)).mouse_filter = Control.MOUSE_FILTER_STOP
	_window(Rect2(200, 126, 240, 92), "새로 시작")
	Ui.button(root, Rect2(214, 168, 102, 32), "새로 시작", new_run, Ui.RED)
	Ui.button(root, Rect2(324, 168, 102, 32), "취소", show_menu)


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
	Ui.panel(root, Ui.FULL, Color(0.02, 0.02, 0.025, 0.72), Color(0, 0, 0, 0))
	_window(Rect2(100, 32, 440, 296), "일시정지")
	var map := PauseMap.new()
	map.day = game.night
	map.position = Vector2(110, 60)
	root.add_child(map)
	Ui.button(root, Rect2(334, 66, 194, 44), "계속하기", resume, Ui.HOT)
	Ui.button(root, Rect2(334, 118, 194, 28), "저장하고 나가기", func():
		if game.phase in ["fight", "final"]:
			game.save_day()
		show_menu(), Ui.TEXT, game.can_save())
	Ui.button(root, Rect2(334, 154, 194, 28), "포기하기", _ask_give_up, Ui.RED)
	Ui.settings(root, Vector2(169, 248), 24.0)


## 제목 띠가 위에 붙은 큰 창
func _window(r: Rect2, title: String) -> void:
	var p := Ui.panel(root, r)
	(p.get_theme_stylebox("panel") as Plate).gore = true
	Ui.panel(root, Rect2(r.position + Vector2(r.size.x / 2.0 - 62, 5), Vector2(124, 20)), Color("3a3f46"), Color("6a717c"))
	Ui.label(root, Rect2(r.position + Vector2(0, 5), Vector2(r.size.x, 20)), title, Ui.TEXT, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)


func _ask_give_up() -> void:
	Sfx.play("click")
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color(0.02, 0.02, 0.025, 0.72), Color(0, 0, 0, 0))
	_window(Rect2(200, 126, 240, 92), "포기하기")
	Ui.button(root, Rect2(214, 168, 102, 32), "포기하기", func():
		resume()
		game.give_up(), Ui.RED)
	Ui.button(root, Rect2(324, 168, 102, 32), "취소", pause)


func resume() -> void:
	Ui.clear(root)
	get_tree().paused = false
	if game:
		game.wait_release = true


func show_menu() -> void:
	_drop_game()
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color("0f1114"), Color("0f1114"))
	Ui.label(root, Rect2(24, 12, 270, 50), "30days", Ui.TEXT, Ui.BIG, 48)
	if Save.recovered:
		Ui.label(root, Rect2(26, 74, 270, 18), "깨진 기록을 예비 저장에서 되살렸다", Ui.RED)
	var saved := not Save.run.is_empty()
	Ui.button(root, Rect2(26, 98, 122, 28), "시작", _ask_new if saved else start_run, Ui.TEXT if saved else Ui.GOLD)
	Ui.button(root, Rect2(154, 98, 122, 28), "이어하기 (day %d)" % _saved_day() if saved else "이어하기", start_run, Ui.GOLD, saved)
	Ui.label(root, Rect2(26, 132, 270, 18), "클리어 %d번" % Save.wins, Ui.DIM)
	var keys := [["W A S D", "이동"], ["Shift", "달리기 (사격, 장전 불가)"], ["Space / Ctrl", "점프 / 구르기 (해금 시)"],
		["왼쪽 클릭", "공격"], ["1 / 2 / 3", "무기 1 / 무기 2 / 근접 무기"], ["4 / 5 / 6", "지뢰 / 철조망 / 바리케이드 설치"], ["R / Q, E", "장전 / 액티브 스킬"], ["Esc / F11", "일시정지 / 전체화면"]]
	for i in keys.size():
		Ui.label(root, Rect2(26, 176 + i * 17, 80, 16), keys[i][0], Ui.TEXT, Ui.FONT)
		Ui.label(root, Rect2(116, 176 + i * 17, 176, 16), keys[i][1], Ui.DIM, Ui.FONT)
	Ui.settings(root, Vector2(317, 297), 19.0)
	Ui.button(root, Rect2(26, 314, 122, 26), "조합 도감", show_codex)
	Ui.button(root, Rect2(154, 130, 122, 24), "좀비 도감", show_bestiary)
	Ui.button(root, Rect2(154, 314, 122, 26), "게임 종료", func(): get_tree().quit())

	Ui.panel(root, Rect2(316, 14, 304, 278))
	Ui.label(root, Rect2(328, 20, 180, 20), "스탯", Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(500, 20, 108, 20), "%dG" % Save.gold, Ui.GOLD, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_RIGHT)
	for i in Data.STAT_ORDER.size():
		_stat_row(46 + i * 40, Data.STAT_ORDER[i])


func show_codex() -> void:
	Sfx.play("click")
	Ui.clear(root)
	Ui.codex(root, show_menu)


func show_bestiary() -> void:
	Sfx.play("click")
	Ui.clear(root)
	Bestiary.open(root, show_menu)


func _stat_text(id: String, lv: int) -> String:
	var per := float(Data.STATS[id].per)
	return "%d%%" % roundi(Data.PLAYER.hp + per * lv) if id == "hp" else "+%d%%" % roundi(per * lv * 100.0)


func _stat_row(y: int, id: String) -> void:
	var it: Dictionary = Data.STATS[id]
	var lv: int = Save.stats[id]
	Ui.label(root, Rect2(328, y, 90, 16), it.name, Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(408, y, 104, 16), _stat_text(id, lv) + (" (최대)" if lv >= it.max else " → " + _stat_text(id, lv + 1)), Ui.GOLD if lv >= it.max else Ui.TEXT, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_RIGHT)
	for i in int(it.max):
		Ui.panel(root, Rect2(328 + i * 18, y + 19, 16, 8), Ui.GOLD if i < lv else Color("1b1d21"))
	var maxed: bool = lv >= it.max
	Ui.button(root, Rect2(536, y + 3, 72, 24), "최대" if maxed else "%dG" % Data.stat_cost(lv), func():
		Sfx.play("gold" if Save.upgrade(id) else "deny")
		show_menu(), Ui.GOLD, not maxed and Save.gold >= Data.stat_cost(lv))


func show_result(r: Dictionary) -> void:
	if r.won:
		Sfx.play("win", 1.0, 0.0)
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color(0.02, 0.02, 0.025, 0.8), Color(0, 0, 0, 0))
	(Ui.panel(root, Rect2(180, 40, 280, 280)).get_theme_stylebox("panel") as Plate).gore = true
	Ui.panel(root, Rect2(194, 48, 252, 36), Color("33291a") if r.won else Color("2a1114"), Color("8a6a2c") if r.won else Color("6a1c22"))
	Ui.label(root, Rect2(180, 49, 280, 34), "%s 완료" % Data.CHAPTER[0] if r.won else "YOU DIED", Ui.GOLD if r.won else Color("d8242c"), Ui.BIG, 24, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(root, Rect2(180, 84, 280, 16), "백신은 없었다. 그래도 살아남았다." if r.won else "%d분 %02d초 동안 싸웠다" % [int(r.time) / 60, int(r.time) % 60],
		Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_CENTER)
	var y := 104
	for row in r.rows:
		Slab.lay(root, Rect2(200, y + 1, 240, 16), 0.34)
		Ui.label(root, Rect2(206, y, 90, 18), row[0], Ui.DIM)
		Ui.label(root, Rect2(290, y, 70, 18), row[1], Ui.TEXT, Ui.FONT, 12, HORIZONTAL_ALIGNMENT_RIGHT)
		Ui.label(root, Rect2(364, y, 70, 18), "+%dG" % row[2], Ui.GOLD, Ui.FONT, 12, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 18
	Slab.lay(root, Rect2(200, 202, 240, 22), 0.5, Ui.GOLD)
	Ui.label(root, Rect2(210, 202, 100, 22), "받은 골드", Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(334, 202, 100, 22), "+%dG" % r.gold, Ui.GOLD, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_RIGHT)
	Ui.button(root, Rect2(206, 236, 228, 30), "메인화면", show_menu)
	Ui.button(root, Rect2(206, 274, 228, 30), "재도전", new_run, Ui.HOT)
