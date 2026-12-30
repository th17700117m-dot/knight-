extends Node
## 효과음, 좀비의 목소리, 주인공의 신음. 같은 소리가 한순간에 겹쳐 찢어지지 않게 간격을 둔다.
## 좀비 소리는 마리마다 내지 않고 crowd()가 종류마다 차례를 돌린다. 그래서 80마리여도 겹치는 수가 같다.

const IDS := ["pistol", "smg", "shotgun", "rifle", "sniper", "sniper2", "sniper_in", "sniper2_in", "bolt", "bolt2", "lmg", "bow", "flame", "laser", "reload", "ready",
	"hit", "head", "die", "explode", "coin", "gold", "buy", "deny", "nope", "hurt", "dash", "jump",
	"spit", "roar", "stomp", "night", "win", "lose", "click", "turret", "swing", "saw", "tesla", "breaker", "rpg", "radio", "clank", "acid", "evolve", "burst",
	"shield", "heart", "gasp", "step_road1", "step_road2", "step_road3", "step_subway1", "step_subway2", "step_subway3", "step_ward1", "step_ward2", "step_ward3",
	"intro_radio", "intro_water", "intro_step", "tink1", "tink2", "tink3", "tink4", "hull", "crate", "latch", "crate_open", "chain", "chain_snap", "combo", "shockwave"]
const MIN_GAP_MS := 35
## 파일마다 다른 크기를 맞추는 배수. 없으면 1
const GAIN := {"bolt": 1.4, "bolt2": 1.4, "night": 0.7, "tesla": 1.7, "saw": 1.5, "reload": 1.6, "click": 1.5, "radio": 1.4}

const BUS := "소리"
const HORDE := "좀비"  ## 신음이 모이는 버스. 위험을 알리는 소리가 나면 이것만 줄인다
const HUSH := 5.0  ## 그때 줄이는 dB
const HUSH_BY := ["swell", "beep", "beat", "ape", "apehuff", "roar"]
const EAR := 220.0  ## 화면 가운데에서 이만큼은 제 크기로 들린다
const HORDE_MAX := 5  ## 한꺼번에 들리는 신음의 수
const ALERT_MAX := 4  ## 위험을 알리는 소리는 자리가 따로 있다
const APART := 0.12  ## 신음과 신음 사이
const LEVEL := -14.0  ## 모든 좀비 목소리를 이 크기로 맞춘다 (tools/gen_loud.py 가 잰 값에서)
const LOUD := {"moan_m": [-18.4, -18.5, -18.9], "moan_f": [-18.4, -18.7, -18.9], "runner": [-17.7, -17.8, -17.2], "growl": [-17.9, -18.6, -18.7], "yelp": [-14.6, -14.2], "bark": [-18.7, -15.1, -18.3], "bomber": [-17.5, -17.5], "swell": [-11.3], "spitter": [-17.2, -17.2, -16.7], "armor": [-18.6, -17.6, -18.7], "firemask": [-16.8, -17.4], "brute": [-16.4, -16.3], "brutestep": [-16.5, -17.2], "fused": [-15.0, -16.0, -15.8], "monkey": [-18.5, -18.7, -18.5], "beat": [-13.3], "apehuff": [-10.6, -10.9, -10.1], "ape": [-11.2, -11.6], "pigeon": [-19.6, -19.0], "crow": [-19.4, -20.1], "eagle": [-14.4, -14.7], "beep": [-19.0]}
const SEAT_GAIN := 1.5  ## 좌우로 나누면 한쪽 크기가 반이 된다. 그 몫을 조금 돌려준다
## 종류마다: n 변형 수, vol 크기(1이면 LEVEL), max 동시에 나는 수, gap 다음 소리까지(많을 때, 한 마리일 때), far 들리는 거리, vary 음높이 변화, alert 위험을 알리는가
const VOICES := {
	"moan_m": {"n": 3, "vol": 1.0, "max": 2, "gap": [1.3, 4.5], "far": 680.0, "vary": 0.09},
	"moan_f": {"n": 3, "vol": 1.0, "max": 2, "gap": [1.6, 5.0], "far": 680.0, "vary": 0.08},
	"runner": {"n": 3, "vol": 1.0, "max": 2, "gap": [1.2, 1.9], "far": 640.0, "vary": 0.08},
	"growl": {"n": 3, "vol": 1.0, "max": 2, "gap": [1.4, 2.8], "far": 640.0, "vary": 0.08},
	"yelp": {"n": 2, "vol": 1.0, "max": 2, "gap": [9.0, 9.0], "far": 720.0, "vary": 0.06},
	"bark": {"n": 3, "vol": 1.0, "max": 2, "gap": [1.5, 3.2], "far": 720.0, "vary": 0.08},
	"bomber": {"n": 2, "vol": 1.15, "max": 1, "gap": [1.8, 2.8], "far": 680.0, "vary": 0.07, "alert": true},
	"swell": {"n": 1, "vol": 1.7, "max": 3, "gap": [0.1, 0.1], "far": 860.0, "vary": 0.03, "alert": true},
	"spitter": {"n": 3, "vol": 1.0, "max": 2, "gap": [2.4, 4.5], "far": 680.0, "vary": 0.08},
	"armor": {"n": 3, "vol": 1.0, "max": 2, "gap": [2.0, 4.0], "far": 680.0, "vary": 0.07},
	"firemask": {"n": 2, "vol": 1.0, "max": 1, "gap": [2.2, 3.4], "far": 640.0, "vary": 0.05},
	"brute": {"n": 2, "vol": 1.15, "max": 1, "gap": [4.0, 5.5], "far": 800.0, "vary": 0.05},
	"brutestep": {"n": 2, "vol": 0.75, "max": 2, "gap": [0.2, 0.2], "far": 800.0, "vary": 0.06},
	"fused": {"n": 3, "vol": 1.1, "max": 1, "gap": [3.2, 4.8], "far": 760.0, "vary": 0.06},
	"monkey": {"n": 3, "vol": 1.0, "max": 2, "gap": [1.8, 3.8], "far": 720.0, "vary": 0.1},
	"beat": {"n": 1, "vol": 1.5, "max": 1, "gap": [0.5, 0.5], "far": 1400.0, "vary": 0.03, "alert": true},
	"apehuff": {"n": 3, "vol": 1.6, "max": 1, "gap": [0.3, 0.3], "far": 1400.0, "vary": 0.04, "alert": true},
	"ape": {"n": 2, "vol": 2.2, "max": 1, "gap": [0.5, 0.5], "far": 1700.0, "vary": 0.03, "alert": true},
	"pigeon": {"n": 2, "vol": 1.0, "max": 2, "gap": [1.6, 3.0], "far": 680.0, "vary": 0.07},
	"crow": {"n": 2, "vol": 1.0, "max": 1, "gap": [3.0, 5.5], "far": 640.0, "vary": 0.06},
	"eagle": {"n": 2, "vol": 1.0, "max": 1, "gap": [3.5, 6.0], "far": 840.0, "vary": 0.05},
	"beep": {"n": 1, "vol": 0.9, "max": 1, "gap": [0.1, 0.1], "far": 1200.0, "vary": 0.0, "alert": true},
}
const WOMEN := {"walker": [2, 5, 6, 8]}  ## 여자 그림의 줄
const BARKERS := [0, 4]  ## 짖는 개: 셰퍼드, 리트리버. 나머지는 으르렁거린다
const DOG_PITCH := [1.0, 1.1, 0.8, 0.9, 1.06]  ## 셰퍼드, 도베르만, 불도그, 늑대개, 리트리버
const BEEP := [0.11, 0.95, 60.0, 620.0]  ## 폭탄 새가 삑 하는 사이: 가까울 때, 멀 때, 그 두 거리

const GROANS := 4
const AGONIES := 3
const GROAN_GAP := 0.4  ## 주인공의 신음 사이
const DOT_GAP := 1.5  ## 조금씩 계속 깎일 때
const BIG_HURT := 0.15  ## 최대 체력의 이만큼을 한 번에 잃으면 큰 신음. 작은 신음을 끊고 나온다
const HEART_BELOW := 0.1
const HEART_GAP := 0.92
const STEPS := ["step_road", "step_subway", "step_ward"]  ## 스테이지마다의 바닥

var streams := {}
var players: Array[AudioStreamPlayer] = []
var next := 0
var last := {}
var music: Music
var clock := 0.0  ## 싸우는 동안만 흐르는 시계. 목소리의 차례를 여기에 맞춘다
var voices: Array[Dictionary] = []  ## 목소리 자리 {p, alert, kind, until}
var due := {}  ## 종류마다 다음에 소리 낼 때
var said := {}  ## 종류마다 마지막 변형
var spoke := -9.0
var look_t := 0.0
var ear := 320.0
var hush_until := -9.0
var hush := 0.0
var brute_foot := 0
var beep_at := 0.0
var heart_t := 0.0
var mouth := AudioStreamPlayer.new()  ## 주인공의 입. 하나뿐이다
var mouth_at := -9.0
var mouth_until := -9.0
var mouth_big := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	make_bus(BUS, "Master")
	make_bus(HORDE, BUS)
	var top := AudioEffectHardLimiter.new()  # 총과 폭발이 겹쳐도 찢어지지 않는다
	top.ceiling_db = -1.0
	AudioServer.add_bus_effect(0, top)
	for id in IDS:
		streams[id] = load("res://sfx/%s.wav" % id)
	for kind: String in VOICES:
		for i in int(VOICES[kind].n):
			streams[_name(kind, i)] = load("res://sfx/%s.wav" % _name(kind, i))
	for i in GROANS:
		streams["groan%d" % (i + 1)] = load("res://sfx/groan%d.wav" % (i + 1))
	for i in AGONIES:
		streams["agony%d" % (i + 1)] = load("res://sfx/agony%d.wav" % (i + 1))
	for i in 20:
		var p := AudioStreamPlayer.new()
		p.bus = BUS
		add_child(p)
		players.append(p)
	for i in HORDE_MAX + ALERT_MAX:
		var p := AudioStreamPlayer2D.new()  # 좌우 자리만 맡긴다. 거리에 따른 크기는 _reach()로 정한다
		p.attenuation = 0.0
		p.max_distance = 100000.0
		p.panning_strength = 1.5
		p.bus = HORDE if i < HORDE_MAX else BUS
		add_child(p)
		voices.append({"p": p, "alert": i >= HORDE_MAX, "kind": "", "until": -9.0})
	mouth.bus = BUS
	add_child(mouth)
	var wind := AudioStreamPlayer.new()
	var loop: AudioStreamWAV = load("res://sfx/wind.wav")
	loop.loop_mode = AudioStreamWAV.LOOP_FORWARD
	loop.loop_end = int(loop.get_length() * loop.mix_rate)
	wind.stream = loop
	wind.volume_db = -8.0
	wind.bus = BUS
	add_child(wind)
	wind.play()
	music = Music.new()
	add_child(music)
	apply_volume()


static func make_bus(id: String, to: String) -> void:
	AudioServer.add_bus()
	AudioServer.set_bus_name(AudioServer.bus_count - 1, id)
	AudioServer.set_bus_send(AudioServer.bus_count - 1, to)


func apply_volume() -> void:
	var at := AudioServer.get_bus_index(BUS)
	AudioServer.set_bus_volume_db(at, linear_to_db(maxf(Save.volume, 0.0001)))
	AudioServer.set_bus_mute(at, Save.volume <= 0.001)
	music.apply()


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
	_loud(id, p.stream.get_length())


## 총소리. 저격총은 진화와 장소(지하철, 병원은 울림이 길다)에 따라 소리가 다르다
func shot(id: String, base: String, indoor: bool, vol := 1.0) -> void:
	if base == "sniper":
		play(id + ("_in" if indoor else ""), vol, 0.025)
	else:
		play(base, vol)


## 큰 소리가 나면 음악과 신음이 비켜 준다
func _loud(id: String, sec: float) -> void:
	music.dip(id)
	if HUSH_BY.has(id):
		hush_until = maxf(hush_until, clock + sec)


# --- 좀비 --------------------------------------------------------------

static func _name(kind: String, i: int) -> String:
	return kind + (str(i + 1) if int(VOICES[kind].n) > 1 else "")


## 이 좀비가 평소에 내는 소리. 보스는 기술을 쓸 때만 운다
static func voice_of(z: Zombie) -> String:
	match z.type:
		"walker": return "moan_f" if WOMEN.walker.has(z.row()) else "moan_m"
		"dog": return "bark" if BARKERS.has(z.row()) else "growl"
		"bird": return "beep" if z.bomb else ["crow", "pigeon", "eagle"][z.row()] if z.row() < Data.BIRD_LOOKS else "crow"
		"armor": return "firemask" if z.row() == 1 else "armor"
		"boss": return {"pre_charge": "apehuff", "charge": "apehuff", "pre_throw": "apehuff", "pre_stomp": "apehuff"}.get(z.state, "ape") if z.sheet() == "boss10" else ""
	return z.type if VOICES.has(z.type) else ""


static func pitch_of(z: Zombie) -> float:
	return DOG_PITCH[z.row()] if z.type == "dog" else 1.0 if z.bomb or z.is_boss() else 0.93 + 0.14 * fmod(z.tint * 37.0, 1.0)


## 화면 가운데에서 멀수록 작다
func _reach(x: float, far: float) -> float:
	var k := clampf(1.0 - (absf(x - ear) - EAR) / (far - EAR), 0.0, 1.0)
	return k


## x 자리에서 소리를 낸다. 자리가 없거나 너무 멀면 안 난다
func say(kind: String, x: float, pitch := 1.0) -> bool:
	var v: Dictionary = VOICES[kind]
	var alert: bool = v.has("alert")
	var near := _reach(x, v.far)
	if near < 0.02 or talking(kind) >= int(v.max) or not alert and clock - spoke < APART:
		return false
	var seat := {}
	for s in voices:
		if s.alert == alert and s.until <= clock:
			seat = s
			break
	if seat.is_empty():
		if not alert:
			return false
		seat = voices[HORDE_MAX]  # 위험을 알리는 소리는 가장 먼저 끝날 것을 끊고라도 난다
		for s in voices:
			if s.alert and s.until < seat.until:
				seat = s
	var n := int(v.n)
	var i := randi() % n
	if n > 1 and i == int(said.get(kind, -1)):
		i = (i + 1) % n
	said[kind] = i
	var p: AudioStreamPlayer2D = seat.p
	p.stream = streams[_name(kind, i)]
	p.pitch_scale = pitch * randf_range(1.0 - v.vary, 1.0 + v.vary)
	p.volume_db = linear_to_db(float(v.vol) * near * SEAT_GAIN) + LEVEL - float(LOUD[kind][i])
	p.global_position = Vector2(x, Game.EYE_Y)
	p.play()
	seat.kind = kind
	seat.until = clock + p.stream.get_length() / p.pitch_scale
	if not alert:
		spoke = clock
	_loud(kind, p.stream.get_length())
	return true


## 지금 이 종류가 몇이나 소리 내고 있는가
func talking(kind: String) -> int:
	return voices.reduce(func(n, s): return n + int(s.kind == kind and s.until > clock), 0)


## 덮치기 직전처럼 정해진 때에 우는 소리
func cry(z: Zombie) -> void:
	var kind := voice_of(z)
	if kind != "" and say(kind, z.x, pitch_of(z)):
		due[kind] = clock + float(VOICES[kind].gap[1])


## 맞고 물러나며 지르는 소리
func cry_out(z: Zombie) -> void:
	if z.type == "dog":
		say("yelp", z.x, pitch_of(z))
	else:
		cry(z)


## 매 순간 한 번. 종류마다 차례가 되면 가까운 놈 하나를 골라 소리 낸다
func crowd(dt: float, g: Game) -> void:
	clock += dt
	ear = g.cam_x
	hush = move_toward(hush, HUSH if clock < hush_until else 0.0, dt * (60.0 if clock < hush_until else 14.0))
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index(HORDE), -hush)
	_heart(dt, g)
	look_t -= dt
	if look_t > 0.0:
		return
	look_t = 0.05
	var many := {}
	var pick := {}
	var best := {}
	for z in g.zombies:
		if z.dead or z.is_boss():
			continue
		var kind := voice_of(z)
		var far := absf(z.x - ear)
		if kind == "" or far > float(VOICES[kind].far):
			continue
		many[kind] = int(many.get(kind, 0)) + 1
		var score := randf() * (80.0 + far)
		if score < float(best.get(kind, INF)):
			best[kind] = score
			pick[kind] = z
		if z.type == "brute":
			var foot := int(z.anim / PI)
			if foot != brute_foot:
				brute_foot = foot
				say("brutestep", z.x)
	for kind: String in due.keys():
		if not many.has(kind):
			due.erase(kind)
	for kind: String in pick:
		var z: Zombie = pick[kind]
		var gap: Array = VOICES[kind].gap
		if kind == "beep":
			if clock >= beep_at and say(kind, z.x):
				beep_at = clock + beep_gap(absf(z.x - g.player.x))
			continue
		if not due.has(kind):  # 처음 나타나면 곧 소리를 낸다
			due[kind] = clock + randf_range(0.1, float(gap[0]))
		if clock < float(due[kind]):
			continue
		if say(kind, z.x, pitch_of(z)):
			due[kind] = clock + lerpf(gap[1], gap[0], clampf((many[kind] - 1) / 8.0, 0.0, 1.0)) * randf_range(0.8, 1.25)
		else:
			due[kind] = clock + randf_range(0.1, 0.3)


static func beep_gap(dist: float) -> float:
	return remap(clampf(dist, BEEP[2], BEEP[3]), BEEP[2], BEEP[3], BEEP[0], BEEP[1])


# --- 주인공 -------------------------------------------------------------

## 맞는 신음. share: 최대 체력에서 잃은 몫, slow: 조금씩 계속 깎이는 피해
func groan(share: float, slow := false) -> bool:
	var big := share >= BIG_HURT
	var free := clock >= mouth_until and clock - mouth_at >= (DOT_GAP if slow else GROAN_GAP)
	if not free and not (big and not mouth_big):
		return false
	var kind := "agony" if big else "groan"
	var n := AGONIES if big else GROANS
	var i := (int(said.get(kind, 0)) + randi_range(1, n - 1)) % n  # 같은 소리가 잇달아 안 난다
	said[kind] = i
	mouth.stream = streams["%s%d" % [kind, i + 1]]
	mouth.pitch_scale = randf_range(0.96, 1.04)
	mouth.volume_db = linear_to_db(1.2 if big else 1.0)
	mouth.play()
	mouth_at = clock
	mouth_until = clock + mouth.stream.get_length() / mouth.pitch_scale
	mouth_big = big
	return true


## 죽기 직전이면 심장이 뛴다. 싸우는 동안에만
func _heart(dt: float, g: Game) -> void:
	heart_t = maxf(0.0, heart_t - dt)
	if g.phase != "fight" or g.resting() or g.player.hp <= 0.0 or g.player.hp > g.max_hp() * HEART_BELOW:
		return
	if heart_t <= 0.0:
		heart_t = HEART_GAP
		play("heart", 0.8, 0.0)


func step(stage: int, run: bool) -> void:
	play("%s%d" % [STEPS[stage], randi_range(1, 3)], 0.5 if run else 0.32, 0.07)
