extends Node
## 효과음. 같은 소리가 한순간에 겹쳐 찢어지지 않게 간격을 둔다.

const IDS := ["pistol", "smg", "shotgun", "rifle", "sniper", "lmg", "bow", "flame", "laser", "reload", "ready",
	"hit", "head", "die", "explode", "coin", "gold", "buy", "deny", "hurt", "dash", "jump",
	"spit", "roar", "stomp", "night", "win", "lose", "click", "turret", "swing", "saw", "tesla", "breaker", "rpg", "radio", "clank", "acid", "evolve", "burst",
	"intro_radio", "intro_water", "intro_step"]
const MIN_GAP_MS := 35
## 파일마다 다른 크기를 맞추는 배수. 없으면 1
const GAIN := {"night": 0.7, "tesla": 1.7, "saw": 1.5, "reload": 1.6, "click": 1.5, "radio": 1.4}

var streams := {}
var players: Array[AudioStreamPlayer] = []
var next := 0
var last := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for id in IDS:
		streams[id] = load("res://sfx/%s.wav" % id)
	for i in 20:
		var p := AudioStreamPlayer.new()
		add_child(p)
		players.append(p)
	var wind := AudioStreamPlayer.new()
	var loop: AudioStreamWAV = load("res://sfx/wind.wav")
	loop.loop_mode = AudioStreamWAV.LOOP_FORWARD
	loop.loop_end = int(loop.get_length() * loop.mix_rate)
	wind.stream = loop
	wind.volume_db = -8.0
	add_child(wind)
	wind.play()
	apply_volume()


func apply_volume() -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(Save.volume, 0.0001)))
	AudioServer.set_bus_mute(0, Save.volume <= 0.001)


func play(id: String, vol := 1.0, vary := 0.08) -> void:
	var now := Time.get_ticks_msec()
	if now - int(last.get(id, -1000)) < MIN_GAP_MS:
		return
	last[id] = now
	var p := players[next]
	next = (next + 1) % players.size()
	p.stream = streams[id]
	p.volume_db = linear_to_db(vol * float(GAIN.get(id, 1.0)))
	p.pitch_scale = randf_range(1.0 - vary, 1.0 + vary)
	p.play()
