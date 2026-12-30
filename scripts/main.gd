extends Node
## 화면 전환: 메뉴 -> 한 판 -> 결과 -> 메뉴. Esc 일시정지, F11 전체화면.

const DIED := preload("res://art/died.png")

var game: Game
var ui := CanvasLayer.new()
var root := Control.new()
var scene := MenuScene.new()  ## 메뉴 뒤의 움직이는 그림. 메뉴를 다시 그려도 이어서 움직인다
var intro: Intro = null
var fade := ColorRect.new()  ## 메뉴가 밝아지는 동안의 검은 막


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(Pointer.new())
	ui.layer = 50
	add_child(ui)
	root.size = Vector2(640, 360)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	scene.run(false)
	ui.add_child(scene)
	ui.add_child(root)
	fade.color = Color.BLACK
	fade.position = Ui.FULL.position
	fade.size = Ui.FULL.size
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fade.visible = false
	ui.add_child(fade)
	get_window().size_changed.connect(_fit_window)
	_fit_window()
	intro = Intro.new()  # 켤 때 한 번뿐이다. 메뉴로 돌아올 때는 나오지 않는다
	intro.done.connect(_intro_done)
	ui.add_child(intro)


## 끝까지 봤으면 서서히, 건너뛰었으면 바로 밝아진다
func _intro_done(skipped: bool) -> void:
	show_menu()
	fade.visible = true
	fade.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_property(fade, "modulate:a", 0.0, 0.25 if skipped else 2.0)
	tw.tween_callback(fade.hide)


func _drop_intro() -> void:
	if intro:
		intro.queue_free()
		intro.hide()
		intro = null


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
	Save.leave_lab()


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
	_window(Rect2(200, 146, 240, 60))
	Ui.button(root, Rect2(214, 160, 102, 32), "새로 시작", new_run, Ui.RED)
	Ui.button(root, Rect2(324, 160, 102, 32), "취소", show_menu)


func start_run() -> void:
	Sfx.play("click")
	if game:
		_drop_game()
	_drop_intro()
	scene.run(false)
	Ui.clear(root)
	game = Game.new()
	game.process_mode = Node.PROCESS_MODE_PAUSABLE
	game.run_ended.connect(show_result)
	add_child(game)


## 연습장: 무기, 좀비, 보스, 밤을 따로 불러 본다. 여기서 한 일은 저장되지 않는다
func start_lab() -> void:
	_drop_game()
	Save.enter_lab()
	start_run()
	var lab := Lab.new()
	lab.g = game
	game.lab = lab
	game.add_child(lab)
	lab.idle()
	lab.open()


func pause() -> void:
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color(0.02, 0.02, 0.025, 0.72), Color(0, 0, 0, 0))
	_window(Rect2(100, 24, 440, 296), "일시정지")
	var map := PauseMap.new()
	map.day = game.night
	map.position = Vector2(110, 60)
	root.add_child(map)
	Ui.settings(root, Rect2(112, 244, 416, 66))
	# 버튼들은 지도와 같은 높이를 똑같이 나눠 쓴다
	var all := [["계속하기", resume, Ui.HOT, true], ["연습장 나가기", show_menu, Ui.RED, true]] if game.lab != null else [["계속하기", resume, Ui.HOT, true],
		["저장하고 나가기", _save_out, Ui.TEXT, game.can_save()], ["포기하기", _ask_give_up, Ui.RED, true]]
	var tall := 48.0
	var gap := 16.0
	var y := 60.0 + (176.0 - all.size() * (tall + gap) + gap) / 2.0
	for it in all:
		Ui.button(root, Rect2(334, y, 194, tall), it[0], it[1], it[2], it[3])
		y += tall + gap


func _save_out() -> void:
	if game.phase in ["fight", "final"]:
		game.save_day()
	show_menu()


## 큰 창. 제목을 주면 띠가 위에 붙는다
func _window(r: Rect2, title := "") -> void:
	var p := Ui.panel(root, r)
	(p.get_theme_stylebox("panel") as Plate).gore = true
	if title == "":
		return
	Ui.panel(root, Rect2(r.position + Vector2(r.size.x / 2.0 - 62, 5), Vector2(124, 20)), Color("3a3f46"), Color("6a717c"))
	Ui.label(root, Rect2(r.position + Vector2(0, 5), Vector2(r.size.x, 20)), title, Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)


func _ask_give_up() -> void:
	Sfx.play("click")
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color(0.02, 0.02, 0.025, 0.72), Color(0, 0, 0, 0))
	_window(Rect2(200, 146, 240, 60))
	Ui.button(root, Rect2(214, 160, 102, 32), "포기하기", func():
		resume()
		game.give_up(), Ui.RED)
	Ui.button(root, Rect2(324, 160, 102, 32), "취소", pause)


func resume() -> void:
	Ui.clear(root)
	get_tree().paused = false
	if game:
		game.wait_release = true


func show_menu() -> void:
	_drop_game()
	_drop_intro()
	scene.run(true)
	Ui.clear(root)
	var name_ := TextureRect.new()
	name_.texture = preload("res://art/menu_title.png")
	name_.position = Vector2(16, 8)
	name_.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Art.sharpen(name_)
	root.add_child(name_)
	var saved := not Save.run.is_empty()
	Ui.button(root, Rect2(22, 92, 156, 27), "시작", _ask_new if saved else start_run, Ui.TEXT if saved else Ui.GOLD)
	Ui.button(root, Rect2(22, 123, 156, 27), "이어하기 (day %d)" % _saved_day() if saved else "이어하기", start_run, Ui.GOLD, saved)
	Ui.button(root, Rect2(22, 154, 76, 24), "조합 도감", show_codex)
	if has_method("show_bestiary"):
		Ui.button(root, Rect2(102, 154, 76, 24), "좀비 도감", Callable(self, "show_bestiary"))
	Ui.button(root, Rect2(22, 182, 76, 24), "연습장", start_lab)
	Ui.button(root, Rect2(102, 182, 76, 24), "게임 종료", func(): get_tree().quit())
	Ui.label(root, Rect2(24, 209, 150, 16), "클리어 %d번" % Save.wins, Ui.DIM)
	if Save.recovered:
		Ui.label(root, Rect2(200, 8, 200, 16), "예비 저장으로 되살림", Ui.RED, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	# 한 글자 키는 같은 폭의 자리에 놓아 위아래 줄의 글자와 빗금이 맞는다
	var keys := [["W/A/S/D", "이동"], ["Shift", "달리기"], ["Space/Ctrl", "점프 / 구르기"], ["클릭/R", "공격 / 장전"],
		["1/2/3", "무기 / 무기 / 근접"], ["4/5/6", "지뢰 / 철조망 / 바리케이드"], ["Q/E", "스킬"], ["Esc/F11", "일시정지 / 전체화면"]]
	for i in keys.size():
		var x := 22.0
		var y := 231 + i * 15
		var part: PackedStringArray = keys[i][0].split("/")
		for k in part.size():
			var one := part[k].length() == 1 and part[0].length() == 1
			var w := 10.0 if one else ceilf(Ui.FONT.get_string_size(part[k], HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x)
			Ui.label(root, Rect2(x, y, w, 15), part[k], Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER if one else HORIZONTAL_ALIGNMENT_LEFT)
			x += w
			if k < part.size() - 1:
				Ui.label(root, Rect2(x, y, 10, 15), "/", Color("a9aeb6"), Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
				x += 10.0
		Ui.label(root, Rect2(106, y, 164, 15), keys[i][1], Color("a9aeb6"), Ui.FONT)

	Ui.panel(root, Rect2(410, 12, 216, 270), Color(Ui.PANEL, 0.84))
	Ui.label(root, Rect2(422, 18, 80, 20), "스탯", Ui.TEXT, Ui.FONT)
	Ui.label(root, Rect2(506, 18, 108, 20), "%dG" % Save.gold, Ui.GOLD, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	for i in Data.STAT_ORDER.size():
		_stat_row(41 + i * 39, Data.STAT_ORDER[i])
	Ui.panel(root, Rect2(318, 288, 308, 64), Color(Ui.PANEL, 0.7), Color(Ui.LINE, 0.6))
	Ui.settings(root, Rect2(323, 293, 298, 54), 3.0)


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
	Ui.label(root, Rect2(422, y, 60, 16), it.name, Ui.TEXT, Ui.FONT)
	Ui.label(root, Rect2(474, y, 78, 16), _stat_text(id, lv) + ("" if lv >= it.max else " → " + _stat_text(id, lv + 1)), Ui.GOLD if lv >= it.max else Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	var pips := Control.new()
	pips.position = Vector2(422, y + 20)
	pips.size = Vector2(130, 6)
	pips.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pips.draw.connect(_pips.bind(pips, lv, int(it.max)))
	root.add_child(pips)
	var maxed: bool = lv >= it.max
	Ui.button(root, Rect2(558, y + 3, 58, 24), "최대" if maxed else "%dG" % Data.stat_cost(lv), func():
		Sfx.play("gold" if Save.upgrade(id) else "deny")
		show_menu(), Ui.GOLD, not maxed and Save.gold >= Data.stat_cost(lv))


## 산 만큼 금색으로 차는 얇은 칸들. 다음에 살 칸은 테두리만 조금 밝다
func _pips(c: Control, lv: int, n: int) -> void:
	var wide := c.size.x / (n + (n - 1) / 3.0)
	for i in n:
		var r := Rect2(i * wide * 4.0 / 3.0, 0, wide, c.size.y)
		var line := Color("8c6a24") if i < lv else Color("7a7f88") if i == lv else Color("363b42")
		for k in 2:  # 모서리만 한 도트 깎인 칸과 그 안
			var q := r.grow(-k * 0.667)
			var col := line if k == 0 else Color("15171a") if i >= lv else Color("e0aa3c")
			c.draw_rect(Rect2(q.position + Vector2(0.667, 0), q.size - Vector2(1.333, 0)), col)
			c.draw_rect(Rect2(q.position + Vector2(0, 0.667), q.size - Vector2(0, 1.333)), col)
		if i < lv:
			c.draw_rect(Rect2(r.position + Vector2(1.333, 0.667), Vector2(r.size.x - 2.667, 1.0)), Color("ffe08a"))
			c.draw_rect(Rect2(r.position + Vector2(1.333, r.size.y - 1.667), Vector2(r.size.x - 2.667, 1.0)), Color("a8741e"))


func show_result(r: Dictionary) -> void:
	if r.won:
		Sfx.play("win", 1.0, 0.0)
	Ui.clear(root)
	Ui.panel(root, Ui.FULL, Color(0.02, 0.02, 0.025, 0.8), Color(0, 0, 0, 0))
	# 보너스 줄이 없으면 그만큼 창이 줄어든다
	var tall: int = 182 + r.rows.size() * 18
	var box := Control.new()
	box.position = Vector2(180, (360 - tall) / 2)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(box)
	(Ui.panel(box, Rect2(0, 0, 280, tall)).get_theme_stylebox("panel") as Plate).gore = true
	Ui.panel(box, Rect2(14, 9, 252, 38), Color("33291a") if r.won else Color("2a1114"), Color("8a6a2c") if r.won else Color("6a1c22"))
	if r.won:
		Ui.label(box, Rect2(0, 11, 280, 34), "%s 완료" % Data.CHAPTER[0], Ui.GOLD, Ui.FONT, 16, HORIZONTAL_ALIGNMENT_CENTER)
	else:
		var died := TextureRect.new()
		died.texture = DIED
		died.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		died.size = DIED.get_size() / 2.0
		died.position = Vector2(140.0 - roundf(died.size.x / 2.0), 13)
		died.mouse_filter = Control.MOUSE_FILTER_IGNORE
		died.z_index = 1
		box.add_child(died)
	Ui.label(box, Rect2(0, 50, 280, 16), "백신은 없었다. 그래도 살아남았다." if r.won else "%d분 %02d초 동안 싸웠다" % [int(r.time) / 60, int(r.time) % 60],
		Ui.DIM, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	var y := 67
	for row in r.rows:
		Slab.lay(box, Rect2(20, y, 240, 16), 0.34)
		Ui.label(box, Rect2(26, y + 1, 90, 18), row[0], Ui.DIM)
		Ui.label(box, Rect2(110, y + 1, 70, 18), row[1], Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
		Ui.label(box, Rect2(184, y + 1, 70, 18), "+%dG" % row[2], Ui.GOLD, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 18
	y += 6
	Slab.lay(box, Rect2(20, y, 240, 22), 0.5, Ui.GOLD)
	Ui.label(box, Rect2(30, y + 1, 100, 22), "받은 골드", Ui.TEXT, Ui.FONT)
	Ui.label(box, Rect2(154, y + 1, 100, 22), "+%dG" % r.gold, Ui.GOLD, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	Ui.button(box, Rect2(26, y + 32, 228, 30), "메인화면", show_menu)
	Ui.button(box, Rect2(26, y + 68, 228, 30), "재도전", new_run, Ui.HOT)
