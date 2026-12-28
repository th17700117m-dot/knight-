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
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and game and game.phase == "fight" and not get_tree().paused:
		pause()


func _unhandled_key_input(e: InputEvent) -> void:
	if not e.pressed or e.echo:
		return
	if e.keycode == KEY_F11:
		Save.toggle_full()
		Save.save_game()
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


## 이어하면 싸우게 될 날
func _saved_day() -> int:
	return int(Save.run.night) + 1


func _ask_new() -> void:
	Sfx.play("click")
	Ui.panel(root, Ui.FULL, Color(0.03, 0.02, 0.06, 0.75), Color(0, 0, 0, 0)).mouse_filter = Control.MOUSE_FILTER_STOP
	Ui.panel(root, Rect2(180, 110, 280, 130))
	Ui.label(root, Rect2(180, 122, 280, 20), "저장된 day %d 기록이 지워진다" % _saved_day(), Ui.TEXT, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(root, Rect2(180, 144, 280, 20), "거기까지 번 골드는 받는다", Ui.DIM, Ui.FONT, 12, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.button(root, Rect2(200, 184, 116, 30), "새로 시작", new_run, Ui.RED)
	Ui.button(root, Rect2(324, 184, 116, 30), "취소", show_menu)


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
	Ui.panel(root, Ui.FULL, Color(0.03, 0.02, 0.06, 0.7), Color(0, 0, 0, 0))
	Ui.panel(root, Rect2(156, 80, 328, 196))
	Ui.label(root, Rect2(180, 90, 280, 24), "일시정지", Ui.TEXT, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.button(root, Rect2(200, 122, 240, 28), "계속하기", resume)
	Ui.button(root, Rect2(200, 158, 116, 28), "저장하고 나가기", func():
		if game.phase == "fight":
			game.save_day()
		show_menu(), Ui.TEXT, game.can_save())
	Ui.button(root, Rect2(324, 158, 116, 28), "포기하기", _ask_give_up, Ui.RED)
	Ui.settings(root, Vector2(169, 198))
	Ui.label(root, Rect2(180, 249, 280, 20), "이 상점부터 이어서 한다" if game.phase == "shop" else "저장하면 day %d 처음부터 이어서 한다" % game.night, Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_CENTER)


func _ask_give_up() -> void:
	Sfx.play("click")
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color(0.03, 0.02, 0.06, 0.7), Color(0, 0, 0, 0))
	Ui.panel(root, Rect2(170, 110, 300, 116))
	Ui.label(root, Rect2(180, 122, 280, 20), "이 판을 여기서 끝낸다", Ui.TEXT, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.label(root, Rect2(180, 144, 280, 18), "여기까지 번 골드는 받는다", Ui.DIM, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_CENTER)
	Ui.button(root, Rect2(200, 178, 116, 28), "포기하기", func():
		resume()
		game.give_up(), Ui.RED)
	Ui.button(root, Rect2(324, 178, 116, 28), "취소", pause)


func resume() -> void:
	Ui.clear(root)
	get_tree().paused = false
	if game:
		game.wait_release = true


func show_menu() -> void:
	_drop_game()
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color("12111e"), Color("12111e"))
	Ui.label(root, Rect2(24, 12, 270, 50), "30days", Ui.TEXT, Ui.BIG, 48)
	Ui.label(root, Rect2(26, 74, 270, 18), "깨진 기록을 예비 저장에서 되살렸다" if Save.recovered else "구조대가 올 때까지 30일", Ui.RED)
	var saved := not Save.run.is_empty()
	Ui.button(root, Rect2(26, 98, 86, 28), "시작", _ask_new if saved else start_run, Ui.TEXT if saved else Ui.GOLD)
	Ui.button(root, Rect2(118, 98, 158, 28), "이어하기 (day %d)" % _saved_day() if saved else "이어하기", start_run, Ui.GOLD, saved)
	if Save.top_level > 0:
		Ui.button(root, Rect2(26, 131, 20, 20), "<", _pick_level.bind(-1), Ui.TEXT, Save.level > 0)
		Ui.label(root, Rect2(48, 131, 62, 20), "난이도 %d" % (Save.level + 1), Ui.RED if Save.level > 0 else Ui.TEXT, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
		Ui.button(root, Rect2(112, 131, 20, 20), ">", _pick_level.bind(1), Ui.TEXT, Save.level < Save.top_level)
	else:
		Ui.label(root, Rect2(26, 131, 250, 20), "30일을 깨면 다음 난이도가 열린다", Ui.DIM)
	var rec := "클리어 %d번" % Save.wins
	if Save.cleared > 0:
		rec += " (최고 난이도 %d단계)" % Save.cleared
	Ui.label(root, Rect2(26, 153, 270, 18), rec, Ui.DIM)
	var keys := [["W A S D", "이동"], ["Shift", "달리기 (사격, 장전 불가)"], ["Space / Ctrl", "점프 / 구르기 (해금 시)"],
		["왼쪽 클릭", "공격"], ["1 / 2 / 3", "무기 1 / 무기 2 / 근접"], ["R / Q, E", "장전 / 액티브 스킬"], ["Esc / F11", "일시정지 / 전체화면"]]
	for i in keys.size():
		Ui.label(root, Rect2(26, 180 + i * 17, 80, 16), keys[i][0], Ui.TEXT, Ui.FONT)
		Ui.label(root, Rect2(116, 180 + i * 17, 176, 16), keys[i][1], Ui.DIM, Ui.FONT)
	Ui.settings(root, Vector2(317, 302))
	Ui.button(root, Rect2(26, 314, 118, 26), "조합 도감", show_codex)
	Ui.button(root, Rect2(158, 314, 118, 26), "게임 종료", func(): get_tree().quit())

	Ui.panel(root, Rect2(316, 14, 304, 278))
	Ui.label(root, Rect2(328, 20, 180, 20), "스탯", Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(500, 20, 108, 20), "%dG" % Save.gold, Ui.GOLD, Ui.BOLD, 12, HORIZONTAL_ALIGNMENT_RIGHT)
	for i in Data.STAT_ORDER.size():
		_stat_row(46 + i * 40, Data.STAT_ORDER[i])


func _pick_level(step: int) -> void:
	Save.level = clampi(Save.level + step, 0, Save.top_level)
	Save.save_game()
	Sfx.play("click")
	show_menu()


func show_codex() -> void:
	Sfx.play("click")
	Ui.clear(root)
	Ui.codex(root, show_menu)


func _stat_text(id: String, lv: int) -> String:
	var per := float(Data.STATS[id].per)
	return str(roundi(Data.PLAYER.hp + per * lv)) if id == "hp" else "+%d%%" % roundi(per * lv * 100.0)


func _stat_row(y: int, id: String) -> void:
	var it: Dictionary = Data.STATS[id]
	var lv: int = Save.stats[id]
	Ui.label(root, Rect2(328, y, 90, 16), it.name, Ui.TEXT, Ui.BOLD)
	Ui.label(root, Rect2(408, y, 104, 16), _stat_text(id, lv) + (" (최대)" if lv >= it.max else " → " + _stat_text(id, lv + 1)), Ui.GOLD if lv >= it.max else Ui.TEXT, Ui.SMALL, 10, HORIZONTAL_ALIGNMENT_RIGHT)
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
	Ui.panel(root, Ui.FULL, Color(0.03, 0.02, 0.06, 0.8), Color(0, 0, 0, 0))
	Ui.panel(root, Rect2(180, 40, 280, 280))
	Ui.label(root, Rect2(180, 50, 280, 34), "30일을 버텼다" if r.won else "YOU DIED", Ui.GOLD if r.won else Color("b81a20"), Ui.BIG, 24, HORIZONTAL_ALIGNMENT_CENTER)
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
	Ui.button(root, Rect2(206, 236, 228, 30), "메인화면", show_menu, Ui.GOLD)
	Ui.button(root, Rect2(206, 274, 228, 30), "재도전", new_run)
