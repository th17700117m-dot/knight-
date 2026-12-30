class_name Music
extends Node
## 배경 음악. 게임을 켠 순간부터 끊기지 않고 흐르다가, 매 밤의 마지막 웨이브와 보스전에서 커진다.
## 곡은 게임에 들어 있지 않다. 실행 파일 옆 music/ 폴더의 첫 mp3나 ogg를 읽어 튼다. 없으면 아무 일도 없다.

const BUS := "음악"
const BASE_DB := 1.0  ## 음악 크기가 1일 때 고르게 만든 곡에 더하는 dB. 그래도 총소리보다 작다
const CALM := 0.38  ## 평소의 크기. 설정한 음악 크기에 대한 몫이고, 커질 때가 1이다
const HUSH := 0.1  ## 마지막 밤의 불이 꺼진 동안
const RISE := 3.0  ## 조용한 데서 가장 커지기까지 걸리는 초
const FALL := 5.0
const DUCK_RADIO := 5.0  ## 무전이 떠 있는 동안 줄이는 dB
## 큰 소리가 나면 잠깐 줄인다: [dB, 초]
const DUCK := {"explode": [4.0, 0.6], "burst": [3.0, 0.5], "roar": [4.0, 1.0], "stomp": [3.0, 0.4], "breaker": [4.0, 0.6], "rpg": [4.0, 0.5],
	"evolve": [6.0, 3.0], "win": [6.0, 1.0], "lose": [6.0, 1.0], "ape": [10.0, 2.0], "apehuff": [5.0, 0.6], "beat": [4.0, 0.9], "swell": [3.0, 0.9]}

var folder := ProjectSettings.globalize_path("res://music") if OS.has_feature("editor") else OS.get_executable_path().get_base_dir().path_join("music")
var game: Game = null
var stream: AudioStream = null
var on := false  ## 지금 틀고 있는가
var fade := 0.0  ## 지금 크기의 몫
var duck := 0.0  ## 지금 줄인 dB
var duck_to := 0.0
var duck_t := 0.0
var task := -1
var p := AudioStreamPlayer.new()


func _ready() -> void:
	Sfx.make_bus(BUS, "Master")
	# 조용한 앞부분과 큰 뒷부분의 차이를 좁히고, 튀는 끝을 막는다. 페이드는 그 뒤의 버스 크기로 한다
	var even := AudioEffectCompressor.new()
	even.threshold = -24.0
	even.ratio = 1.6
	even.attack_us = 2000.0
	even.release_ms = 900.0
	even.gain = 5.5
	var top := AudioEffectHardLimiter.new()
	top.ceiling_db = -12.0
	top.release = 0.2
	var at := AudioServer.get_bus_index(BUS)
	AudioServer.add_bus_effect(at, even)
	AudioServer.add_bus_effect(at, top)
	p.bus = BUS
	add_child(p)
	apply()
	fetch()


func _exit_tree() -> void:
	_join()


func _process(dt: float) -> void:
	tick(dt)


func follow(g: Game) -> void:
	game = g


## 큰 파일은 읽는 데 시간이 걸리니 뒤에서 읽어 둔다
func fetch() -> void:
	if stream == null and task < 0 and find(folder) != "":
		task = WorkerThreadPool.add_task(func(): stream = read(find(folder)))


func _join() -> void:
	if task >= 0:
		WorkerThreadPool.wait_for_task_completion(task)
		task = -1


## 폴더의 첫 곡. 없으면 빈 글자
static func find(dir: String) -> String:
	if not DirAccess.dir_exists_absolute(dir):
		return ""
	var all := Array(DirAccess.get_files_at(dir)).filter(func(f): return f.get_extension().to_lower() in ["mp3", "ogg"])
	all.sort()
	return dir.path_join(all[0]) if all.size() else ""


static func read(file: String) -> AudioStream:
	if file == "":
		return null
	var s: AudioStream = AudioStreamMP3.load_from_file(file) if file.get_extension().to_lower() == "mp3" else AudioStreamOggVorbis.load_from_file(file)
	if s == null or s.get_length() <= 0.0:
		return null
	s.loop = true
	return s


## 지금 음악이 커져야 하는가: 매 밤의 마지막 웨이브, 보스가 있는 동안
static func loud(g: Game) -> bool:
	return g != null and g.phase == "fight" and not g.resting() and g.wave >= 1 and (g.plan.is_empty() or g.boss != null)


## 효과음이 날 때마다 부른다. 큰 소리면 잠깐 비켜 준다
func dip(id: String) -> void:
	if DUCK.has(id):
		duck_to = maxf(duck_to, DUCK[id][0]) if duck_t > 0.0 else DUCK[id][0]
		duck_t = maxf(duck_t, DUCK[id][1])


func tick(dt: float) -> void:
	if not is_instance_valid(game):
		game = null
	if task >= 0 and WorkerThreadPool.is_task_completed(task):
		_join()
	if stream != null and task < 0:
		if not on:
			on = true
			p.stream = stream
			p.play()
		var to := HUSH if game != null and game.phase == "final" else 1.0 if loud(game) else CALM
		fade = move_toward(fade, to, dt / (RISE if to > fade else FALL if to > HUSH else 0.4))
	duck_t = maxf(0.0, duck_t - dt)
	var down := duck_to if duck_t > 0.0 else 0.0
	if game != null and game.hud != null and game.hud.radio_t > 0.0:
		down = maxf(down, DUCK_RADIO)
	duck = move_toward(duck, down, dt * (45.0 if down > duck else 7.0))
	if on:
		apply()


func _stop() -> void:
	on = false
	fade = 0.0
	p.stop()


func apply() -> void:
	var at := AudioServer.get_bus_index(BUS)
	AudioServer.set_bus_volume_db(at, BASE_DB - duck + linear_to_db(maxf(Save.music * fade, 0.0001)))
	AudioServer.set_bus_mute(at, Save.music <= 0.001)
