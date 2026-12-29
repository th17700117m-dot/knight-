extends Node
## 판이 끝나도 남는 것: 골드, 영구 스탯, 기록. 소리와 화면 설정은 따로 저장한다

const SCREENS := [Vector2i(1280, 720), Vector2i(1600, 900), Vector2i(1920, 1080), Vector2i(2560, 1440), Vector2i(3840, 2160)]
const FPS := [60, 100, 144, 200, 240]
const RUN_VERSION := 2  ## 한 판의 저장 모양이 바뀌면 올린다

var path := "user://save.json"
## 설정은 판 기록과 따로 둔다. 엔진이 켜지면서 이 파일의 창 크기를 읽어서(project.godot의 project_settings_override)
## 창이 처음부터 고른 크기로 뜬다
var settings_path := "user://settings.cfg"
var gold := 0
var stats := {}
var best_night := 0
var wins := 0
var runs := 0
var volume := 0.5
var music := 0.5  ## 음악 크기. 효과음과 따로다
var fps := 60
const REV := 1  ## 설정 파일의 판. 저장된 FPS를 한 번 60으로 되돌릴 때 올린다
const MODES := ["전체화면", "전체화면(창)", "창모드"]
const WINDOW := 2
var mode := WINDOW  ## 화면 모드 (MODES의 몇 번째)
var screen := 1  ## 창일 때의 크기 (SCREENS의 몇 번째)
var recovered := false  ## 저장이 깨져서 예비 저장을 읽었다
var seen_final := false  ## 마지막 밤의 연출을 본 적이 있는가. 두 번째부터 건너뛸 수 있다
var codex := []  ## 한 번이라도 만들어 본 조합
var beasts := {}  ## 좀비 도감: 이름 -> {"n": 처치 수, "looks": 잡아 본 모습들}
var kept := {}  ## 연습장에 들어오기 전의 기록
var run := {}  ## 상점에서 멈춘 판. 비어 있으면 이어할 판이 없다


func _ready() -> void:
	load_game()
	load_settings()
	apply_fps()
	apply_screen()


## 수직동기화를 끄고 상한만 건다. 그래야 모니터 주사율보다 높은 값도 먹는다
func apply_fps() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = fps


func _fits(i: int) -> bool:
	var monitor := DisplayServer.screen_get_size()
	return SCREENS[i].x < monitor.x and SCREENS[i].y < monitor.y


## 전체화면은 늘 모니터 해상도 그대로다. 창은 고른 크기로 가운데에 띄운다
func apply_screen() -> void:
	if mode == WINDOW and not _fits(0):
		mode = 0
	if mode != WINDOW:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN if mode == 0 else DisplayServer.WINDOW_MODE_FULLSCREEN)
		return
	while not _fits(screen):
		screen -= 1
	var size: Vector2i = SCREENS[screen]
	if DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_WINDOWED and DisplayServer.window_get_size() == size:
		return  # 엔진이 이미 이 크기로 띄웠다
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	DisplayServer.window_set_size(size)
	DisplayServer.window_set_position(DisplayServer.screen_get_position() + (DisplayServer.screen_get_size() - size) / 2)


func screen_text() -> String:
	var size: Vector2i = SCREENS[screen] if mode == WINDOW else DisplayServer.screen_get_size()
	return "%d x %d" % [size.x, size.y]


## 해상도는 창모드에서만 고른다. 전체화면은 늘 모니터 해상도 그대로다
func step_screen(d: int) -> void:
	var to := clampi(screen + d, 0, SCREENS.size() - 1)
	if mode != WINDOW or not _fits(to):
		return
	screen = to
	apply_screen()


func step_mode(d: int) -> void:
	mode = clampi(mode + d, 0, MODES.size() - 1)
	apply_screen()


## F11: 창모드와 전체화면을 오간다
func toggle_full() -> void:
	mode = 0 if mode == WINDOW else WINDOW
	apply_screen()


## 설정 파일이 없으면 v0.4까지 쓰던 기록 파일 속 설정을 가져온다. 그것도 없으면 창모드, 1600 x 900, 60 FPS
func load_settings() -> void:
	var old := _read(path)
	var c := ConfigFile.new()
	var ok := c.load(settings_path) == OK and c.has_section("settings")
	var read := func(key: String, base):
		var v = c.get_value("settings", key, base) if ok else old.get(key, base)
		return v if v is float or v is int else base
	volume = clampf(float(read.call("volume", 0.5)), 0.0, 1.0)
	var was_full: bool = not ok and old.has("full") and old.full == true
	music = clampf(float(read.call("music", 0.5)), 0.0, 1.0)
	mode = clampi(int(read.call("mode", 0 if was_full else WINDOW)), 0, WINDOW)
	screen = clampi(int(read.call("screen", 1)), 0, SCREENS.size() - 1)
	fps = int(read.call("fps", 60))
	if not FPS.has(fps):
		fps = 60
	# 전에 저장된 240이 이어져도 새 버전을 처음 켤 때 한 번은 60으로 시작한다. 그 뒤에 고른 값은 남는다
	if int(c.get_value("settings", "rev", 0)) < REV:
		fps = 60
		save_settings()


func save_settings() -> void:
	var c := ConfigFile.new()
	for key in ["volume", "music", "mode", "screen", "fps"]:
		c.set_value("settings", key, get(key))
	c.set_value("settings", "rev", REV)
	c.set_value("display", "window/size/mode", [4, 3, 0][mode])  # 전체화면, 전체화면(창), 창
	c.set_value("display", "window/size/window_width_override", SCREENS[screen].x)
	c.set_value("display", "window/size/window_height_override", SCREENS[screen].y)
	if c.save(settings_path + ".tmp") == OK:
		DirAccess.rename_absolute(settings_path + ".tmp", settings_path)


func _read(from: String) -> Dictionary:
	if not FileAccess.file_exists(from):
		return {}
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(from)) != OK or not json.data is Dictionary:
		return {}
	return json.data


func load_game() -> void:
	gold = 0
	stats = {}
	best_night = 0
	wins = 0
	runs = 0
	run = {}
	seen_final = false
	codex = []
	beasts = {}
	for id in Data.STAT_ORDER:
		stats[id] = 0
	recovered = false
	var d := _read(path)
	if d.is_empty():
		if FileAccess.file_exists(path):  # 깨진 저장 파일은 덮어쓰기 전에 따로 남겨 둔다
			DirAccess.copy_absolute(path, path + ".broken")
		# 바꿔치기하다 꺼졌으면 .tmp가 최신이고, 아니면 바로 전 저장(.bak)을 읽는다
		for spare: String in [path + ".tmp", path + ".bak"]:
			d = _read(spare)
			if not d.is_empty():
				recovered = true
				break
		if d.is_empty():
			return
	gold = maxi(0, int(d.get("gold", 0)))
	best_night = int(d.get("best_night", 0))
	wins = int(d.get("wins", 0))
	runs = int(d.get("runs", 0))
	seen_final = bool(d.get("seen_final", false))
	var c = d.get("codex", [])
	if c is Array:
		codex = c.filter(func(id): return Data.SYNERGIES.has(id))
	beasts = Bestiary.clean(d.get("beasts", {}))
	var r = d.get("run", {})
	if r is Dictionary and r.has("night"):
		if r.has("version") and int(r.version) == RUN_VERSION:
			run = r
		else:
			# 옛 버전에서 하던 판은 이어할 수 없으니 번 골드만 준다
			gold += Data.settle_total(Data.settle(int(r.night), int(r.get("kills", 0)), int(r.get("bosses", 0)), false))
	var s = d.get("stats", {})
	if s is Dictionary:
		for id in Data.STAT_ORDER:
			stats[id] = clampi(int(s.get(id, 0)), 0, Data.STATS[id].max)


## 연습장에 있는 동안은 아무것도 저장하지 않고, 나가면 골드와 기록이 들어오기 전으로 돌아간다
func enter_lab() -> void:
	kept = {"gold": gold, "stats": stats.duplicate(), "best_night": best_night, "wins": wins, "runs": runs, "run": run, "codex": codex.duplicate(),
		"beasts": beasts.duplicate(true), "seen_final": seen_final}
	gold = 9999
	run = {}
	seen_final = true


func leave_lab() -> void:
	for key in kept:
		set(key, kept[key])
	kept = {}


func save_game() -> void:
	if not kept.is_empty():
		return
	# 임시 파일에 다 쓰고 제대로 써졌는지 읽어 본 뒤에만 바꿔치기한다. 바로 전 저장은 .bak으로 남는다
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_error("저장 실패: %s" % error_string(FileAccess.get_open_error()))
		return
	f.store_string(JSON.stringify({
		"gold": gold, "stats": stats, "best_night": best_night,
		"wins": wins, "runs": runs, "run": run, "codex": codex, "beasts": beasts, "seen_final": seen_final,
	}, "\t"))
	f.close()
	if _read(tmp).is_empty():
		push_error("저장 실패: 디스크에 다 쓰지 못했다")
		DirAccess.remove_absolute(tmp)
		return
	if not _read(path).is_empty():
		DirAccess.rename_absolute(path, path + ".bak")
	DirAccess.rename_absolute(tmp, path)


func stat(id: String) -> float:
	return stats[id] * float(Data.STATS[id].per)


func add_gold(n: int) -> void:
	gold += n
	save_game()


func spend_gold(n: int) -> bool:
	if gold < n:
		return false
	gold -= n
	save_game()
	return true


func upgrade(id: String) -> bool:
	var lv: int = stats[id]
	if lv >= Data.STATS[id].max or gold < Data.stat_cost(lv):
		return false
	gold -= Data.stat_cost(lv)
	stats[id] = lv + 1
	save_game()
	return true
