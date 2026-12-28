extends Node
## 판이 끝나도 남는 것: 골드, 영구 스탯, 기록, 소리 크기

const RUN_VERSION := 2  ## 한 판의 저장 모양이 바뀌면 올린다

var path := "user://save.json"
var gold := 0
var stats := {}
var best_night := 0
var wins := 0
var runs := 0
var volume := 0.7
var aim_line := true
var level := 0  ## 고른 난이도 (0부터)
var top_level := 0  ## 열린 난이도
var codex := []  ## 한 번이라도 만들어 본 조합
var run := {}  ## 상점에서 멈춘 판. 비어 있으면 이어할 판이 없다


func _ready() -> void:
	load_game()


func load_game() -> void:
	gold = 0
	stats = {}
	best_night = 0
	wins = 0
	runs = 0
	level = 0
	top_level = 0
	run = {}
	codex = []
	for id in Data.STAT_ORDER:
		stats[id] = 0
	if not FileAccess.file_exists(path):
		return
	var d = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not d is Dictionary:
		# 깨진 저장 파일은 덮어쓰기 전에 따로 남겨 둔다
		DirAccess.copy_absolute(path, path + ".broken")
		return
	gold = maxi(0, int(d.get("gold", 0)))
	best_night = int(d.get("best_night", 0))
	wins = int(d.get("wins", 0))
	runs = int(d.get("runs", 0))
	volume = clampf(float(d.get("volume", 0.7)), 0.0, 1.0)
	aim_line = bool(d.get("aim_line", true))
	top_level = clampi(int(d.get("top_level", mini(wins, 1))), 0, Data.MAX_LEVEL - 1)
	level = clampi(int(d.get("level", 0)), 0, top_level)
	var c = d.get("codex", [])
	if c is Array:
		codex = c.filter(func(id): return Data.SYNERGIES.has(id))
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


func save_game() -> void:
	# 임시 파일에 다 쓴 뒤 바꿔치기해서, 쓰는 도중 꺼져도 기존 저장이 남는다
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_error("저장 실패: %s" % error_string(FileAccess.get_open_error()))
		return
	f.store_string(JSON.stringify({
		"gold": gold, "stats": stats, "best_night": best_night,
		"wins": wins, "runs": runs, "volume": volume, "run": run, "codex": codex, "aim_line": aim_line,
		"level": level, "top_level": top_level,
	}, "\t"))
	f.close()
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
